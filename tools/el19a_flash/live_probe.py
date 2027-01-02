"""Safe live probe logic for EL19A f501 (green / yellow only).

Scope
-----
This module plans and runs *limited* live diagnostics for the remaining static
blockers in ``EVIDENCE/EL19A_SECURITY_STATIC_EVIDENCE_MAP.md``. It never does
flash operations and has no red-stage code.

Risk classes
------------
GREEN  Read-only SID 0x23 memory reads (no ECU state change). Uses the
       existing WO90386 reader transport through an injected read callable.
YELLOW Small, gated state changes with explicit preconditions and hard stop
       rules: one 0x27 seed request, one 0x27 key attempt, read/arm of the
       0x31 82 gate, and optional negative probes for 10 85 / 31 81.
RED    Not implemented here: 34 80 writes, 36 blocks, 37 / BF arming,
       34 83 kernel call, RAM kernel staging, 0x4B34 entry, erase.

No hardware is opened at import time. All transport and memory access is
injected, so the same code runs in offline tests.
"""

from __future__ import annotations

import struct
import time

try:  # package import (tests, python -m)
    from .. import el19a_security_bypass as sb
except ImportError:  # script import (tools/ on sys.path)
    import el19a_security_bypass as sb

from . import rom_image

RISK_GREEN = "green"
RISK_YELLOW = "yellow"
RISK_RED = "red"

# (name, address, size, group, label)
GREEN_READS = [
    # ROM identity and anchors (also proves the 0x23 read path and target).
    ("rom_reset", 0x000000, 8, "rom", "reset SP/PC vector"),
    ("rom_scode", 0x005FE0, 4, "rom", "SCode word 0x124DCA1B"),
    ("rom_part", 0x008204, 22, "rom", "part number 1EL19A00000 x2"),
    ("rom_8CD3", 0x008CD3, 1, "rom", "ROM gate for sub_B0C1A / loc_697F4"),
    ("rom_8F22", 0x008F22, 2, "rom", "ROM compare word for U8[FFFF858A]"),
    ("rom_87C8", 0x0087C8, 1, "rom", "ROM gate for sub_B0C1A"),
    ("rom_94C6", 0x0094C6, 2, "rom", "ROM compare word for U16[FFFFB36E]"),
    ("rom_chip", 0x004FD2, 16, "rom", "chip marker SH705822N"),
    ("rom_fid", 0x013A98, 8, "rom", "FID ASCII 8CMCKRN5"),
    ("rom_vector_trapa62", 0x0200FC, 4, "rom", "VBR 0x20004 vector for TRAPA #0x3E"),
    # Security / state block.
    ("ram_state_8440", 0xFFFF8440, 4, "state", "U32 diag state"),
    ("ram_flags_8444", 0xFFFF8444, 2, "state", "U8 flags 8444/8445"),
    ("ram_key_8448", 0xFFFF8448, 4, "state", "U32 expected 0x27 key"),
    ("ram_attempts_844C", 0xFFFF844C, 4, "state", "U32 0x27 attempt counter / U16 block index"),
    ("ram_expected_word_8454", 0xFFFF8454, 2, "state", "U16 expected checksum word"),
    ("ram_msg_state_821C", 0xFFFF821C, 4, "state", "U32 message state (overlap at 821C..821F)"),
    ("ram_gate_word_8230", 0xFFFF8230, 2, "state", "U16 transport gate word (sub_33FE >>7)"),
    ("ram_bit1_82E0", 0xFFFF82E0, 1, "state", "U8 bit1 kernel gate flag"),
    ("ram_gate_827D", 0xFFFF827D, 1, "state", "U8 digest gate byte"),
    ("ram_gate_mirror_83D3", 0xFFFF83D3, 1, "state", "U8 gate mirror"),
    ("ram_gate_83AD", 0xFFFF83AD, 1, "state", "U8 34 80 gate (bit3)"),
    ("ram_seed_src", 0xFFFFB310, 4, "state", "U32 seed source FFFFB2E0+0x30"),
    ("ram_len_8500", 0xFFFF8500, 4, "state", "U32 digest length / RAM table start"),
    ("ram_vec_85fc", 0xFFFF85FC, 4, "state", "U32 RAM TRAPA #0x3E vector slot"),
    ("ram_mirror_8560", 0xFFFF8560, 4, "state", "U32 Path B length source"),
    ("ram_digest_ab4c", 0xFFFFAB4C, 20, "state", "20-byte stored digest at FFFF8500+len"),
    ("ram_gate_858A", 0xFFFF858A, 1, "gate", "U8 gate compared to ROM[0x8F22]"),
    ("ram_gate_99F1", 0xFFFF99F1, 1, "gate", "U8 busy gate (bit7) for loc_30C08"),
    ("ram_gate_860D", 0xFFFF860D, 1, "gate", "U8 gate (FFFF8602+0xB) bit5"),
    ("ram_gate_1D48", 0xFFFF1D48, 1, "gate", "U8 gate (FFFF1D12+0x36)"),
    ("ram_word_B36E", 0xFFFFB36E, 2, "gate", "U16 word compared to ROM[0x94C6]"),
    # Staging and RAM code entry candidates.
    ("ram_1800", 0xFFFF1800, 1, "staging", "handshake byte written by 0x4B34"),
    ("ram_1810", 0xFFFF1810, 12, "staging", "RAM entry called by 0x4C74"),
    ("ram_1820", 0xFFFF1820, 12, "staging", "RAM entry called by 0x4BB0"),
    ("ram_1830", 0xFFFF1830, 16, "staging", "free staging padding"),
    ("ram_1000", 0xFFFF1000, 8, "staging", "RAM entry region used by 0x4B34"),
    ("ram_1010", 0xFFFF1010, 12, "staging", "RAM entry called at 0x4CBC/4CD4/4CFC"),
    ("ram_1020", 0xFFFF1020, 12, "staging", "RAM entry called at 0x4C28"),
    ("ram_8478", 0xFFFF8478, 16, "staging", "U32[0x13B00] kernel entry / decode buffer"),
]

GREEN_READ_MAP = {spec[0]: spec for spec in GREEN_READS}

SNAPSHOT_NAMES = [
    "ram_state_8440", "ram_flags_8444", "ram_key_8448", "ram_attempts_844C",
    "ram_expected_word_8454", "ram_msg_state_821C", "ram_gate_word_8230",
    "ram_bit1_82E0", "ram_gate_827D", "ram_gate_mirror_83D3", "ram_gate_83AD",
    "ram_seed_src", "ram_len_8500", "ram_vec_85fc", "ram_mirror_8560",
    "ram_digest_ab4c", "ram_gate_858A", "ram_gate_99F1", "ram_gate_860D",
    "ram_gate_1D48", "ram_word_B36E",
]

SCAN_WINDOWS = [
    (0xFFFF8500, 0xFFFFBD00, "34 80 write window / RAM vector area"),
    (0xFFFF1000, 0xFFFF1848, "staging region and 0x4B34 outbound entries"),
]
SCAN_PATTERN = b"\x00\x00\x4b\x34"  # 32-bit big-endian pointer 0x00004B34
SCAN_CHUNK = 0x100
TRAMPOLINE_PREFIX = "D001402B0009"

YELLOW_PLAN = [
    {"id": "y1_seed", "risk": RISK_YELLOW, "title": "27 01 request seed",
     "gates": "attempt counter U32[FFFF844C] < 2",
     "blocker": "seed source U32[FFFFB310], 0x27 state, 6.6.3 path"},
    {"id": "y2_key", "risk": RISK_YELLOW,
     "title": "27 02 send computed key (one attempt only)",
     "gates": "Y1 returned seed, fresh U32[FFFF8440]==1, attempts < 2",
     "blocker": "offline key model live check, state 2, U8[FFFF82E0] bit1 clear 6.7.1"},
    {"id": "y3_gate_read", "risk": RISK_YELLOW, "title": "31 82 01 read digest gate",
     "gates": "sub_33FE()==0x40, gate word dispatch bits, gate byte != 2, mirror != 2",
     "blocker": "6.3 arming chain, gate reading, U32[FFFF85FC]"},
    {"id": "y4_gate_arm", "risk": RISK_YELLOW,
     "title": "31 82 00 arm digest gate (optional --arm-gate)",
     "gates": "same as y3, gate byte != 1",
     "blocker": "6.1/6.2/6.3 gate 1 -> 2 or 8, digest length and stored digest"},
    {"id": "y5_10_85", "risk": RISK_YELLOW,
     "title": "10 85 negative probe (optional --probe-unestablished)",
     "gates": "last step, one frame, no follow-up",
     "blocker": "S0 10 85 UNESTABLISHED; expected NRC 0x12"},
    {"id": "y6_31_81", "risk": RISK_YELLOW,
     "title": "31 81 negative probe (optional --probe-unestablished)",
     "gates": "last step, one frame, no follow-up",
     "blocker": "S2 31 81 UNESTABLISHED; expected NRC 0x12"},
]

RED_TESTS = [
    {"id": "r1_34_80_write", "risk": RISK_RED, "title": "34 80 RAM write with real data",
     "why": "writes RAM window, can advance state 2->3 and call sub_31070 clear loops"},
    {"id": "r2_36_block", "risk": RISK_RED, "title": "36 block transfer",
     "why": "writes decoded 32 B blocks at FFFF8478 and advances transfer state"},
    {"id": "r3_37_bf_arm", "risk": RISK_RED, "title": "37 checksum word and BF 01 arm",
     "why": "moves state to 4/5; state 5 + bit1 lets sub_31070 jsr FFFF8478"},
    {"id": "r4_34_83_kernel", "risk": RISK_RED, "title": "34 83 finalize / kernel call",
     "why": "calls uncontrolled RAM entry FFFF8478 (unprovisioned; crash risk)"},
    {"id": "r5_ram_staging", "risk": RISK_RED, "title": "RAM kernel staging (FFFF1800/1810/1820)",
     "why": "writes live RAM code entries and can run on 0x4B34"},
    {"id": "r6_4b34_entry", "risk": RISK_RED, "title": "0x4B34 entry or U32[FFFF85FC]=0x4B34",
     "why": "flash hardware primitive; drives FFFFE800..07 and calls RAM entries"},
    {"id": "r7_erase_31_81", "risk": RISK_RED, "title": "31 81 erase with parameters or after positive probe",
     "why": "no erase routine is established; live flash control is unproven"},
    {"id": "r8_34_82_transfer", "risk": RISK_RED, "title": "34 82 transfer / NCS block dialect",
     "why": "f501 34 82 handler is NOT ESTABLISHED"},
    {"id": "r9_key_second_fail", "risk": RISK_RED, "title": "second bad 27 02 key attempt",
     "why": "counter reaches 2 -> NRC 0x36 and transport state 7 hard halt sub_31354"},
    {"id": "r10_flash_regs", "risk": RISK_RED, "title": "any write to FFFFE800..07 or flash address range",
     "why": "flash control / erase / program changes ECU ROM"},
    {"id": "r11_positive_10_85_followup", "risk": RISK_RED,
     "title": "any request after an unexpected positive 10 85 response",
     "why": "session behavior unknown; stop, power cycle, review evidence first"},
]


class ProbeError(RuntimeError):
    """Base error for probe logic."""


class ProbeStop(ProbeError):
    """Hard stop: do not send any more frames."""


def _nrc_text(nrc):
    if nrc is None:
        return "(none)"
    return "0x%02X" % nrc


def _wrap_frame(body, crc):
    body = bytes(body)
    if not crc:
        return body
    return body + struct.pack("<H", (~sb.nis_crc16(body)) & 0xFFFF)


def _read_specs(read_memory, specs):
    reads = {}
    for name, addr, size, group, label in specs:
        entry = {"address": "0x%08X" % addr, "size": size, "group": group, "label": label}
        try:
            data = bytes(read_memory(addr, size))
            if len(data) != size:
                entry.update(status="short", hex=data.hex().upper(), got=len(data))
            else:
                entry.update(status="ok", hex=data.hex().upper())
        except Exception as exc:  # transport error is data, not a crash
            entry.update(status="error", error=str(exc))
        reads[name] = entry
    return reads


def _data(reads, name):
    item = reads.get(name)
    if not item or item.get("status") != "ok":
        return None
    return bytes.fromhex(item["hex"])


def _uint(reads, name, fmt=">I"):
    raw = _data(reads, name)
    if raw is None or len(raw) != struct.calcsize(fmt):
        return None
    return struct.unpack(fmt, raw)[0]


def _parse_item(reads, name):
    """Return raw bytes and parsed int for one read."""
    raw = _data(reads, name)
    if raw is None:
        return None
    return {"hex": raw.hex().upper()}


def decoded_summary(reads):
    """Decode the important bytes into blocker-facing booleans and values."""
    state = _uint(reads, "ram_state_8440")
    msg_state = _uint(reads, "ram_msg_state_821C")
    attempts = _uint(reads, "ram_attempts_844C")
    block_index = _uint(reads, "ram_attempts_844C", ">H") if _data(reads, "ram_attempts_844C") else None
    if _data(reads, "ram_attempts_844C"):
        block_index = struct.unpack(">H", _data(reads, "ram_attempts_844C")[2:4])[0]
    flags = _data(reads, "ram_flags_8444")
    bit1 = _uint(reads, "ram_bit1_82E0", ">B")
    gate_word = _uint(reads, "ram_gate_word_8230", ">H")
    gate = _uint(reads, "ram_gate_827D", ">B")
    mirror = _uint(reads, "ram_gate_mirror_83D3", ">B")
    gate_83ad = _uint(reads, "ram_gate_83AD", ">B")
    vec = _uint(reads, "ram_vec_85fc")
    digest_len = _uint(reads, "ram_len_8500")
    key = _uint(reads, "ram_key_8448")
    seed = _uint(reads, "ram_seed_src")
    expected_word = _uint(reads, "ram_expected_word_8454", ">H")
    rom_fid = _data(reads, "rom_fid")
    rom_chip = _data(reads, "rom_chip")
    rom_part = _data(reads, "rom_part")
    rom_scode = _uint(reads, "rom_scode")

    decoded = {
        "state_8440": state,
        "msg_state_821C": msg_state,
        "attempts_844C": attempts,
        "block_index_844E": block_index,
        "flags_8444_hex": flags.hex().upper() if flags else None,
        "expected_key_8448": key,
        "expected_word_8454": expected_word,
        "seed_source_B310": seed,
        "bit1_82E0": bit1,
        "bit1_82E0_set": (bit1 & 0x02) != 0 if bit1 is not None else None,
        "gate_827D": gate,
        "gate_mirror_83D3": mirror,
        "gate_83AD": gate_83ad,
        "gate_83AD_bit3_set": (gate_83ad & 0x08) != 0 if gate_83ad is not None else None,
        "gate_word_8230": gate_word,
        "sub_33FE_40": ((gate_word >> 7) == 0x40) if gate_word is not None else None,
        "dispatch_bits_set": bool(gate_word & 0xA200) if gate_word is not None else None,
        "digest_len_8500": digest_len,
        "vector_85FC": vec,
        "vector_85FC_is_4B34": vec == 0x00004B34,
        "vector_85FC_is_264C": vec == 0x0000264C,
        "ram_mirror_8560": _uint(reads, "ram_mirror_8560"),
        "digest_AB4C_hex": _data(reads, "ram_digest_ab4c").hex().upper()
        if _data(reads, "ram_digest_ab4c") else None,
        "rom_scode": rom_scode,
        "rom_fid_ascii": rom_fid.decode("ascii", "replace").strip("\x00") if rom_fid else None,
        "rom_chip_ascii": rom_chip.decode("ascii", "replace").strip("\x00") if rom_chip else None,
        "rom_part_ascii": rom_part.decode("ascii", "replace") if rom_part else None,
        "rom_vector_trapa62": _uint(reads, "rom_vector_trapa62"),
    }
    if rom_part is not None:
        decoded["rom_part_split"] = (
            rom_part[:rom_image.PART_NUMBER_LEN].split(b"\x00", 1)[0].decode("ascii", "replace"),
            rom_part[rom_image.PART_NUMBER_LEN:].split(b"\x00", 1)[0].decode("ascii", "replace"),
        )
    staging = {}
    for name in ("ram_1800", "ram_1810", "ram_1820", "ram_1830", "ram_1000",
                 "ram_1010", "ram_1020", "ram_8478"):
        raw = _data(reads, name)
        if raw is None:
            staging[name] = None
        else:
            staging[name] = {
                "hex": raw.hex().upper(),
                "nonzero": any(b not in (0x00, 0xFF) for b in raw),
                "trampoline_prefix": raw.hex().upper().startswith(TRAMPOLINE_PREFIX),
            }
    decoded["staging"] = staging
    bits = {}
    for name in ("ram_gate_858A", "ram_gate_99F1", "ram_gate_860D", "ram_gate_1D48"):
        bits[name] = _uint(reads, name, ">B")
    decoded.update({k: v for k, v in bits.items()})
    decoded["ram_word_B36E"] = _uint(reads, "ram_word_B36E", ">H")
    return decoded


def _scan_window(read_memory, start, end, chunk=SCAN_CHUNK, pattern=SCAN_PATTERN):
    data = bytearray()
    errors = []
    addr = start
    while addr < end:
        n = min(chunk, end - addr)
        try:
            part = bytes(read_memory(addr, n))
            if len(part) != n:
                errors.append("0x%08X short read %d/%d" % (addr, len(part), n))
                break
            data.extend(part)
        except Exception as exc:
            errors.append("0x%08X read error: %s" % (addr, exc))
            break
        addr += n
    hits = []
    pos = data.find(pattern)
    while pos != -1:
        hits.append("0x%08X" % (start + pos))
        pos = data.find(pattern, pos + 1)
    return {"start": "0x%08X" % start, "end": "0x%08X" % end,
            "bytes_read": len(data), "hits": hits, "errors": errors}


def run_green(read_memory, *, scan_ram=False, log=None):
    """Run all GREEN read-only probes. Never transmits a state-changing request."""
    reads = _read_specs(read_memory, GREEN_READS)
    errors = [name for name, item in reads.items() if item["status"] != "ok"]
    report = {
        "risk": RISK_GREEN,
        "mode": "read-only SID 0x23 memory reads",
        "ok": not errors,
        "errors": errors,
        "reads": reads,
        "decoded": decoded_summary(reads),
    }
    if scan_ram:
        scans = []
        for start, end, label in SCAN_WINDOWS:
            res = _scan_window(read_memory, start, end)
            res["label"] = label
            scans.append(res)
            if res["errors"]:
                report["ok"] = False
                report["errors"].extend(res["errors"])
        report["ram_scans"] = scans
    if log is not None:
        log.append(report)
    return report


def _snapshot(read_memory):
    specs = [GREEN_READ_MAP[name] for name in SNAPSHOT_NAMES]
    reads = _read_specs(read_memory, specs)
    errors = [name for name, item in reads.items() if item["status"] != "ok"]
    return {"ok": not errors, "errors": errors, "reads": reads,
            "decoded": decoded_summary(reads)}


def parse_seed_response(resp):
    """Parse 67 01 <seed4>. Raise ProbeStop on bad shape."""
    if not resp or resp[0] == 0x7F or len(resp) < 6 or resp[0] != 0x67 or resp[1] != 0x01:
        raise ProbeStop("unexpected 27 01 response: %s" % (
            bytes(resp).hex().upper() if resp else "(none)"))
    return struct.unpack(">I", bytes(resp[2:6]))[0]


def _exchange_step(exchange, body, crc, timeout_ms):
    wire = _wrap_frame(body, crc)
    step = {"request_hex": wire.hex().upper()}
    try:
        resp = exchange(wire, timeout_ms)
    except Exception as exc:
        step["status"] = "error"
        step["error"] = str(exc)
        return step, None, "exchange error: %s" % exc
    if resp is None:
        step["status"] = "timeout"
        return step, None, "no response (timeout)"
    resp = bytes(resp)
    step["response_hex"] = resp.hex().upper()
    if resp and resp[0] == 0x7F:
        nrc = resp[2] if len(resp) >= 3 else None
        step["status"] = "negative"
        step["nrc"] = nrc
        return step, resp, "negative response NRC %s" % _nrc_text(nrc)
    step["status"] = "positive"
    return step, resp, None


def _gate_preconditions(snapshot):
    """Return (ok, reasons) for 31 82 gate probes (6.3 / 6.4 safety)."""
    d = snapshot.get("decoded", {})
    reasons = []
    if not snapshot.get("ok"):
        reasons.append("snapshot read failed: %s" % snapshot.get("errors"))
        return False, reasons
    if d.get("sub_33FE_40") is not True:
        reasons.append("sub_33FE() != 0x40 (U16[FFFF8230]>>7)")
    if d.get("dispatch_bits_set") is not True:
        reasons.append("U16[FFFF8230] bits 15/13/9 all clear (0xA200 record test)")
    if d.get("gate_827D") == 2:
        reasons.append("gate byte FFFF827D == 2; 31 82 reply would copy 2 to mirror")
    if d.get("gate_mirror_83D3") == 2:
        reasons.append("mirror FFFF83D3 == 2; loc_154E TRAPA path may arm")
    return (len(reasons) == 0), reasons


def run_yellow(exchange, read_memory, *, crc=True, with_key=True, arm_gate=False,
               probe_unestablished=False, timeout_ms=1500, gate_settle_s=0.0,
               log=None):
    """Run gated YELLOW probes. Stops at the first unexpected response.

    ``exchange(frame_bytes, timeout_ms) -> bytes | None``
    ``read_memory(address, length) -> bytes`` (SID 0x23 reader)
    """
    steps = []
    result = {
        "risk": RISK_YELLOW,
        "mode": "gated yellow probes",
        "ok": True,
        "stopped": False,
        "stop_reason": None,
        "steps": steps,
        "red_stage_used": False,
    }

    def record(step):
        steps.append(step)
        if log is not None:
            log.append(step)

    def stop(reason):
        result["ok"] = False
        result["stopped"] = True
        result["stop_reason"] = reason

    baseline = run_green(read_memory, scan_ram=False)
    result["baseline"] = baseline
    if not baseline["ok"]:
        stop("green baseline read failed: %s" % baseline["errors"])
        return result

    dec = baseline["decoded"]
    attempts = dec.get("attempts_844C")
    seed = None
    key = None
    key_bytes = None

    # ---- Y1: 27 01 seed ----------------------------------------------------
    step = {"id": "y1_seed", "risk": RISK_YELLOW, "title": "27 01 request seed"}
    if attempts is None or attempts >= 2:
        step.update(status="skipped",
                    note="attempt counter U32[FFFF844C]=%r is >=2 or unreadable; "
                         "no 27 request sent (avoid NRC 0x36 / halt)" % attempts)
    else:
        ex_step, resp, err = _exchange_step(exchange, b"\x27\x01", crc, timeout_ms)
        step.update(ex_step)
        if err:
            stop("27 01: %s" % err)
            step["note"] = result["stop_reason"]
        else:
            try:
                seed = parse_seed_response(resp)
            except ProbeStop as exc:
                step.update(status="unexpected", note=str(exc))
                stop("27 01: %s" % exc)
            else:
                key, key_bytes = sb.key_for_seed(seed)
                step.update(status="ok", seed="0x%08X" % seed, key="0x%08X" % key,
                            key_bytes=key_bytes.hex().upper())
                snap = _snapshot(read_memory)
                step["readback"] = snap
                if snap["ok"] and snap["decoded"].get("state_8440") != 1:
                    step["note"] = "seed accepted but U32[FFFF8440] != 1"
    record(step)

    # ---- Y2: 27 02 key (single attempt) -----------------------------------
    if not result["stopped"] and with_key:
        step = {"id": "y2_key", "risk": RISK_YELLOW,
                "title": "27 02 send computed key (one attempt only)"}
        if seed is None or key_bytes is None:
            step.update(status="skipped", note="no seed from Y1")
        else:
            snap = _snapshot(read_memory)
            step["pre_readback"] = snap
            pre_state = snap["decoded"].get("state_8440") if snap["ok"] else None
            pre_attempts = snap["decoded"].get("attempts_844C") if snap["ok"] else None
            if not snap["ok"]:
                step.update(status="skipped",
                            note="pre-key snapshot failed: %s" % snap["errors"])
            elif pre_attempts is not None and pre_attempts >= 2:
                step.update(status="skipped",
                            note="attempt counter %r >= 2; key not sent" % pre_attempts)
            elif pre_state != 1:
                step.update(status="skipped",
                            note="U32[FFFF8440]=%r, expected 1 before key; key not sent"
                                 % pre_state)
            else:
                ex_step, resp, err = _exchange_step(exchange, b"\x27\x02" + key_bytes,
                                                    crc, timeout_ms)
                step.update(ex_step)
                if err:
                    stop("27 02: %s" % err)
                    step["note"] = result["stop_reason"]
                elif len(resp) < 2 or resp[0] != 0x67 or resp[1] != 0x02:
                    step.update(status="unexpected",
                                note="expected positive 67 02")
                    stop("27 02: unexpected positive response")
                else:
                    step["status"] = "ok"
                    post = _snapshot(read_memory)
                    step["readback"] = post
                    if post["ok"]:
                        d = post["decoded"]
                        step["note"] = (
                            "state=%r bit1_82E0=%r (set=%r) attempts=%r"
                            % (d.get("state_8440"), d.get("bit1_82E0"),
                               d.get("bit1_82E0_set"), d.get("attempts_844C")))
        record(step)

    # ---- Y3: 31 82 01 gate read -------------------------------------------
    if not result["stopped"]:
        step = {"id": "y3_gate_read", "risk": RISK_YELLOW,
                "title": "31 82 01 read digest gate"}
        snap = _snapshot(read_memory)
        ok_gates, reasons = _gate_preconditions(snap)
        step["pre_readback"] = snap
        if not ok_gates:
            step.update(status="skipped",
                        note="preconditions not met: " + "; ".join(reasons))
        else:
            ex_step, resp, err = _exchange_step(exchange, b"\x31\x82\x01", crc, timeout_ms)
            step.update(ex_step)
            if err:
                stop("31 82 01: %s" % err)
                step["note"] = result["stop_reason"]
            elif len(resp) < 2 or resp[0] != 0x71 or resp[1] != 0x82:
                step.update(status="unexpected", note="expected positive 71 82 ...")
                stop("31 82 01: unexpected response")
            else:
                step["status"] = "ok"
                post = _snapshot(read_memory)
                step["readback"] = post
        record(step)

    # ---- Y4: 31 82 00 arm gate (optional) ---------------------------------
    if not result["stopped"] and arm_gate:
        step = {"id": "y4_gate_arm", "risk": RISK_YELLOW,
                "title": "31 82 00 arm digest gate"}
        snap = _snapshot(read_memory)
        ok_gates, reasons = _gate_preconditions(snap)
        if ok_gates and snap["decoded"].get("gate_827D") == 1:
            ok_gates = False
            reasons.append("gate byte FFFF827D is already 1")
        step["pre_readback"] = snap
        if not ok_gates:
            step.update(status="skipped",
                        note="preconditions not met: " + "; ".join(reasons))
        else:
            ex_step, resp, err = _exchange_step(exchange, b"\x31\x82\x00", crc, timeout_ms)
            step.update(ex_step)
            if err:
                stop("31 82 00: %s" % err)
                step["note"] = result["stop_reason"]
            elif len(resp) < 2 or resp[0] != 0x71 or resp[1] != 0x82:
                step.update(status="unexpected", note="expected positive 71 82 ...")
                stop("31 82 00: unexpected response")
            else:
                step["status"] = "ok"
                if gate_settle_s:
                    time.sleep(gate_settle_s)
                post = _snapshot(read_memory)
                step["readback"] = post
                if post["ok"]:
                    d = post["decoded"]
                    step["note"] = (
                        "gate_827D=%r mirror_83D3=%r digest_len=%r"
                        % (d.get("gate_827D"), d.get("gate_mirror_83D3"),
                           d.get("digest_len_8500")))
        record(step)

    # ---- Y5/Y6 optional negative probes (last, one frame each) ------------
    if not result["stopped"] and probe_unestablished:
        for step_id, title, frame, sid_pos in (
            ("y5_10_85", "10 85 negative probe", b"\x10\x85", 0x50),
            ("y6_31_81", "31 81 negative probe", b"\x31\x81", 0x71),
        ):
            step = {"id": step_id, "risk": RISK_YELLOW, "title": title}
            ex_step, resp, err = _exchange_step(exchange, frame, crc, timeout_ms)
            step.update(ex_step)
            if err:
                if resp is not None and resp and resp[0] == 0x7F:
                    step["status"] = "negative_expected"
                    step["note"] = "expected negative response recorded"
                else:
                    stop("%s: %s" % (step_id, err))
                    step["note"] = result["stop_reason"]
            elif resp and resp[0] == sid_pos:
                step.update(status="positive_surprise",
                            note="unexpected positive response; stop and review before any follow-up")
                stop("%s: unexpected positive response %s" % (step_id, resp.hex().upper()))
            else:
                step.update(status="unexpected", note="unexpected response")
                stop("%s: unexpected response" % step_id)
            record(step)
            if result["stopped"]:
                break

    if result["ok"]:
        result["final"] = _snapshot(read_memory)
    if log is not None:
        log.append({"risk": RISK_YELLOW, "result": result})
    return result


def yellow_preview():
    """Offline description of yellow probes and red exclusions."""
    return {"green_reads": [{"name": n, "address": "0x%08X" % a, "size": s, "label": lbl}
                            for n, a, s, _g, lbl in GREEN_READS],
            "yellow_steps": list(YELLOW_PLAN),
            "red_tests": list(RED_TESTS),
            "hard_stop_rules": [
                "no retry after any negative response or timeout",
                "stop on NRC 0x36",
                "no second 27 02 attempt",
                "no 34/36/37/BF/34 83 frames",
                "no 0x4B34 entry or vector write",
                "stop on any unexpected positive 10 85 or 31 81 response",
            ]}
