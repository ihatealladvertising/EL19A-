"""Offline tests for the EL19A green/yellow live probe module.

Run from the worktree root:
    python -m unittest tests.test_el19a_live_probe -v
"""

import unittest

from tools import el19a_security_bypass as sb
from tools.el19a_flash import live_probe


class FakeMemory:
    """Byte map with default zero, address reads recorded."""

    def __init__(self):
        self.bytes = {}
        self.reads = []

    def put(self, addr, data):
        for i, b in enumerate(bytes(data)):
            self.bytes[addr + i] = b

    def put_u32(self, addr, value):
        self.put(addr, value.to_bytes(4, "big"))

    def put_u16(self, addr, value):
        self.put(addr, value.to_bytes(2, "big"))

    def read(self, address, length):
        self.reads.append((address, length))
        return bytes(self.bytes.get(address + i, 0) for i in range(length))


class FakeExchange:
    """Scripted exchange. Each script item is bytes or callable(req, memory)."""

    def __init__(self, memory, script=None):
        self.memory = memory
        self.script = list(script or [])
        self.requests = []

    def exchange(self, request, timeout_ms=1000):
        req = bytes(request)
        self.requests.append(req)
        if not self.script:
            raise AssertionError("unexpected request: %s" % req.hex().upper())
        item = self.script.pop(0)
        if callable(item):
            return item(req, self.memory)
        return item


def _base_memory(gate_word=0x2000, gate=0, mirror=0, attempts=0):
    mem = FakeMemory()
    mem.put_u32(0xFFFF8440, 0)          # U32 diag state
    mem.put_u32(0xFFFF8448, 0)          # expected key
    mem.put_u32(0xFFFF844C, attempts)   # attempts / block index
    mem.put_u32(0xFFFF821C, 0)          # message state
    mem.put_u16(0xFFFF8230, gate_word)  # sub_33FE gate word
    mem.put(0xFFFF82E0, bytes((0x02,)))  # bit1 set
    mem.put(0xFFFF827D, bytes((gate,)))
    mem.put(0xFFFF83D3, bytes((mirror,)))
    mem.put_u32(0xFFFF85FC, 0x0000264C)
    mem.put_u32(0xFFFF8500, 0x0000264C)
    mem.put(0x005FE0, (0x124DCA1B).to_bytes(4, "big"))
    mem.put(0x013A98, b"8CMCKRN5")
    mem.put(0x008204, b"1EL19A00000" * 2)
    mem.put(0x004FD2, b"SH705822N\x00" + b"\x00" * 6)
    return mem


def _set_u32(mem, addr, value):
    mem.put_u32(addr, value)


class GreenProbeTests(unittest.TestCase):
    def test_green_decodes_reads_without_exchange(self):
        mem = _base_memory(gate_word=0x2000, gate=1, mirror=0, attempts=1)
        _set_u32(mem, 0xFFFF8440, 2)
        mem.put(0xFFFF82E0, bytes((0x00,)))
        mem.put(0xFFFF83AD, bytes((0x08,)))
        _set_u32(mem, 0xFFFF85FC, 0x00004B34)
        mem.put(0xFFFF1810, bytes.fromhex("D001402B00090000DEADBEEF"))
        mem.put(0xFFFF1800, bytes((0xFF,)))
        report = live_probe.run_green(mem.read)
        self.assertTrue(report["ok"], report["errors"])
        self.assertEqual(len(report["reads"]), len(live_probe.GREEN_READS))
        d = report["decoded"]
        self.assertEqual(d["state_8440"], 2)
        self.assertEqual(d["attempts_844C"], 1)
        self.assertFalse(d["bit1_82E0_set"])
        self.assertEqual(d["gate_827D"], 1)
        self.assertTrue(d["sub_33FE_40"])
        self.assertTrue(d["dispatch_bits_set"])
        self.assertTrue(d["gate_83AD_bit3_set"])
        self.assertTrue(d["vector_85FC_is_4B34"])
        self.assertEqual(d["rom_scode"], 0x124DCA1B)
        self.assertEqual(d["rom_fid_ascii"], "8CMCKRN5")
        self.assertEqual(d["rom_part_split"], ("1EL19A00000", "1EL19A00000"))
        self.assertTrue(d["staging"]["ram_1810"]["trampoline_prefix"])
        self.assertFalse(d["staging"]["ram_1820"]["nonzero"])
        self.assertNotIn("ram_scans", report)

    def test_green_scan_finds_4b34_pointer(self):
        mem = _base_memory()
        _set_u32(mem, 0xFFFF85FC, 0x00004B34)
        mem.put(0xFFFF1200, b"\x00\x00\x4b\x34\x11\x22")
        report = live_probe.run_green(mem.read, scan_ram=True)
        self.assertTrue(report["ok"], report["errors"])
        hits = {s["label"]: s["hits"] for s in report["ram_scans"]}
        all_hits = [h for v in hits.values() for h in v]
        self.assertIn("0xFFFF85FC", all_hits)
        self.assertIn("0xFFFF1200", all_hits)

    def test_green_short_read_marks_error(self):
        mem = _base_memory()

        def short_read(address, length):
            if address == 0xFFFF8440:
                return b"\x00\x00"
            return mem.read(address, length)

        report = live_probe.run_green(short_read)
        self.assertFalse(report["ok"])
        self.assertIn("ram_state_8440", report["errors"])


class YellowProbeTests(unittest.TestCase):
    def test_yellow_happy_path(self):
        mem = _base_memory()
        seed = 0x12345678
        key, kb = sb.key_for_seed(seed)

        def respond_seed(req, m):
            self.assertEqual(req, live_probe._wrap_frame(b"\x27\x01", True))
            _set_u32(m, 0x27, 0)  # no-op
            _set_u32(m, 0xFFFF8440, 1)
            return b"\x67\x01" + seed.to_bytes(4, "big")

        def respond_key(req, m):
            self.assertEqual(req[:6], b"\x27\x02" + kb)
            _set_u32(m, 0xFFFF8440, 2)
            m.put(0xFFFF82E0, bytes((0x00,)))
            return b"\x67\x02"

        def respond_gate_read(req, m):
            self.assertEqual(req, live_probe._wrap_frame(b"\x31\x82\x01", True))
            return b"\x71\x82\x00\x00"

        def respond_gate_arm(req, m):
            self.assertEqual(req, live_probe._wrap_frame(b"\x31\x82\x00", True))
            m.put(0xFFFF827D, bytes((2,)))
            return b"\x71\x82\x00\x02"

        ex = FakeExchange(mem, [respond_seed, respond_key, respond_gate_read,
                                respond_gate_arm])
        result = live_probe.run_yellow(ex.exchange, mem.read, arm_gate=True,
                                       probe_unestablished=False, gate_settle_s=0)
        self.assertTrue(result["ok"], result.get("stop_reason"))
        self.assertFalse(result["stopped"])
        ids = [s["id"] for s in result["steps"]]
        self.assertEqual(ids, ["y1_seed", "y2_key", "y3_gate_read", "y4_gate_arm"])
        self.assertEqual(len(ex.requests), 4)
        y1 = result["steps"][0]
        self.assertEqual(y1["seed"], "0x%08X" % seed)
        self.assertEqual(y1["key"], "0x%08X" % key)
        y2 = result["steps"][1]
        self.assertEqual(y2["status"], "ok")
        self.assertIn("bit1_82E0", y2["note"])
        final = result["final"]["decoded"]
        self.assertEqual(final["state_8440"], 2)
        self.assertFalse(final["bit1_82E0_set"])

    def test_yellow_no_crc_plain_frame(self):
        mem = _base_memory(gate_word=0)
        ex = FakeExchange(mem, [b"\x67\x01\x12\x34\x56\x78"])
        result = live_probe.run_yellow(ex.exchange, mem.read, crc=False,
                                       with_key=False)
        self.assertTrue(result["ok"], result.get("stop_reason"))
        self.assertEqual(ex.requests[0], b"\x27\x01")

    def test_yellow_stops_on_nrc36_no_retry(self):
        mem = _base_memory()
        ex = FakeExchange(mem, [b"\x7F\x27\x36"])
        result = live_probe.run_yellow(ex.exchange, mem.read)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stopped"])
        self.assertIn("0x36", result["stop_reason"])
        self.assertEqual(len(ex.requests), 1)
        self.assertEqual(result["steps"][0]["status"], "negative")

    def test_yellow_skips_when_attempt_counter_ge_2(self):
        mem = _base_memory(gate_word=0, attempts=2)

        def fail_exchange(req, timeout_ms=1000):
            raise AssertionError("no frame may be sent when attempts >= 2")

        result = live_probe.run_yellow(fail_exchange, mem.read)
        self.assertTrue(result["ok"])
        self.assertFalse(result["stopped"])
        statuses = {s["id"]: s["status"] for s in result["steps"]}
        self.assertEqual(statuses["y1_seed"], "skipped")
        self.assertEqual(statuses["y2_key"], "skipped")
        self.assertIn(">=2", result["steps"][0]["note"])

    def test_yellow_bad_key_stops_single_attempt(self):
        mem = _base_memory()

        def seed_then_fail(req, m):
            if req[:2] == b"\x27\x01":
                _set_u32(m, 0xFFFF8440, 1)
                return b"\x67\x01\x12\x34\x56\x78"
            return b"\x7F\x27\x35"

        ex = FakeExchange(mem, [seed_then_fail, seed_then_fail])
        result = live_probe.run_yellow(ex.exchange, mem.read)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stopped"])
        self.assertIn("0x35", result["stop_reason"])
        # one 27 01 + one 27 02, no retry and no gate probe
        self.assertEqual(len(ex.requests), 2)
        self.assertEqual([s["id"] for s in result["steps"]],
                         ["y1_seed", "y2_key"])

    def test_yellow_gate_probe_skipped_when_gate_is_2(self):
        mem = _base_memory(gate=2, mirror=0)
        ex = FakeExchange(mem, [b"\x67\x01\x12\x34\x56\x78"])
        result = live_probe.run_yellow(ex.exchange, mem.read, with_key=False)
        self.assertTrue(result["ok"], result.get("stop_reason"))
        self.assertEqual(len(ex.requests), 1)
        y3 = next(s for s in result["steps"] if s["id"] == "y3_gate_read")
        self.assertEqual(y3["status"], "skipped")
        self.assertIn("gate byte", y3["note"])
        self.assertNotIn(b"\x31\x82\x01", [r[:3] for r in ex.requests])

    def test_yellow_positive_10_85_stops_before_31_81(self):
        mem = _base_memory(gate_word=0)
        ex = FakeExchange(mem, [b"\x67\x01\x12\x34\x56\x78", b"\x50\x85"])
        result = live_probe.run_yellow(ex.exchange, mem.read, with_key=False,
                                       probe_unestablished=True)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stopped"])
        self.assertEqual(len(ex.requests), 2)
        y5 = next(s for s in result["steps"] if s["id"] == "y5_10_85")
        self.assertEqual(y5["status"], "positive_surprise")

    def test_plan_constants_are_classified(self):
        self.assertTrue(live_probe.RED_TESTS)
        self.assertTrue(all(t["risk"] == live_probe.RISK_RED for t in live_probe.RED_TESTS))
        self.assertTrue(all(t["risk"] == live_probe.RISK_YELLOW for t in live_probe.YELLOW_PLAN))
        preview = live_probe.yellow_preview()
        self.assertIn("green_reads", preview)
        self.assertIn("hard_stop_rules", preview)


if __name__ == "__main__":
    unittest.main()
