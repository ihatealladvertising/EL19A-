import struct
import unittest

from lib.romtool.processors import sh705x as backend


def w16(rom, off, val):
    rom[off] = (val >> 8) & 0xFF
    rom[off + 1] = val & 0xFF


def _default_policy() -> backend.HelperCallPolicy:
    return backend.HelperCallPolicy(
        helper_addresses=frozenset(),
        calibration_low=0,
        calibration_high=0x100000,
        helper_band_low=0,
        helper_band_high=0,
        register_window_bytes=56,
        target_follow_limit=20,
    )


class WO90081ScannerRulesTests(unittest.TestCase):
    def test_gbr_tracking_resolves_stc_gbr(self):
        # dominating constant load into GBR, then stc gbr,r4
        rom = bytearray(0x200)
        # mov.l @(d,PC),r0 at 0x10 -> pool at 0x14+4+0*4 = 0x18
        w16(rom, 0x10, 0xD001)  # mov.l @(4,PC),r0
        w16(rom, 0x12, 0x401E)  # ldc r0,GBR
        w16(rom, 0x14, 0x0012)  # stc gbr,r4  -> wait encoding: stc gbr,rn = 0x0012? n in bits 8-11
        # fix: stc gbr,r4 = 0x0412
        w16(rom, 0x14, 0x0412)
        struct.pack_into(">I", rom, 0x18, 0x00012340)
        # call at 0x20
        st = backend.track_register_window(bytes(rom), 0x20, 0x00, None, 4, _default_policy())
        self.assertEqual(st.get(4), 0x00012340)
        self.assertTrue((st.get(17, 0) & (1 << 4)) == 0)  # not stack-derived

    def test_non_rom_ram_classification(self):
        # raw_r4 in RAM range -> non_rom_base
        from tools.sh7058_cross_rom_scanner import build_scan_export  # noqa
        # Build a minimal call with raw_r4 RAM
        helpers = {}
        calls = [{
            "call_pc": 0x1000, "call_form": "bsr", "target_load_pc": None,
            "target_register": None, "target_register_moves": [],
            "call_instruction": 0, "delay_slot": None, "scan_start": 0,
            "helper": 0x15000, "kind": "2D", "elem_type": "u8", "dim1": 4, "dim2": 1,
            "axis1_type": "u8", "axis2_type": "", "table": None, "axis1": None, "axis2": None,
            "raw_r4": 0xFFFF1054, "raw_r5": None, "raw_r6": None,
            "r4_derivation": "ram",
            "caller_start_candidate": 0, "caller_start_candidate_hex": "0x0",
        }]
        # Need a HelperSpec-like; build_scan_export expects helpers dict with HelperSpec
        import lib.romtool.processors.sh705x as p
        helpers = {0x15000: p.HelperSpec(0x15000, "2D", "u8", 4, 1, "u8", "")}
        rom = bytes(0x20000)
        doc = build_scan_export("t.bin", rom, helpers, calls)
        row = doc["calls"][0]
        self.assertEqual(row["resolution_status"], "non_rom_base")
        self.assertEqual(row["non_rom_base_address_space"], "ram")

    def test_stack_derivation_marks_non_rom(self):
        rom = bytearray(0x200)
        # r1 = r15 (stack ptr), then r4 = r1 (mov), call at 0x20
        w16(rom, 0x10, 0x61F3)  # mov r15,r1
        w16(rom, 0x12, 0x6413)  # mov r1,r4
        st = backend.track_register_window(bytes(rom), 0x20, 0x00, None, 4, _default_policy())
        self.assertIsNone(st.get(4))
        self.assertTrue((st.get(17, 0) & (1 << 4)) != 0)


if __name__ == "__main__":
    unittest.main()
