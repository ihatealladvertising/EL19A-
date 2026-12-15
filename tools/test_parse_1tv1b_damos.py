#!/usr/bin/env python3
"""Unit & integration tests for `tools/parse_1tv1b_damos.py`."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parse_1tv1b_damos as parser_mod
from sh705x_rom_loader import read_container_bytes


class TestParse1TV1BDamos(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        raw, _ = read_container_bytes(parser_mod.DEFAULT_1TV1B_SPEC)
        cls.entries, cls.rom, cls.meta = parser_mod.parse_winols_damos(raw)
        cls.by_sym = {e.symbol: e for e in cls.entries}

    def test_parses_all_declared_records(self) -> None:
        self.assertEqual(self.meta["declared_records"], 7268)
        self.assertEqual(self.meta["parsed_records"], 7267)
        self.assertEqual(self.meta["unique_symbols"], 7267)
        self.assertEqual(self.meta["rom_bytes"], 0x100000)

    def test_known_symbols_and_axes(self) -> None:
        taptr1 = self.by_sym["mTAPTR1"]
        self.assertEqual(taptr1.entry_kind, "MAP_2D")
        self.assertEqual((taptr1.cols, taptr1.rows, taptr1.z_bpe), (16, 16, 2))
        self.assertEqual(taptr1.z_addr, 0x0103C2)
        self.assertEqual(taptr1.x_axis.addr, 0x015780)
        self.assertEqual(taptr1.y_axis.addr, 0x012D72)
        self.assertEqual(taptr1.z_unit_label, "0.11deg")
        self.assertEqual(taptr1.x_axis.unit_label, "0.1km/h")

        trpamb = self.by_sym["mTRPAMB"]
        self.assertEqual(trpamb.entry_kind, "CURVE_1D")
        self.assertEqual((trpamb.cols, trpamb.rows, trpamb.z_bpe), (16, 1, 1))
        self.assertEqual(trpamb.z_addr, 0x01270A)
        self.assertEqual(trpamb.x_axis.addr, 0x0117B7)
        self.assertEqual(trpamb.z_unit_label, "1/128倍")

        ttwn = self.by_sym["mTTWN"]
        self.assertEqual(ttwn.z_unit_label, "X-50℃")

        ram_entry = self.by_sym["P_CALIB_BG"]
        self.assertEqual(ram_entry.mem_space, "RAM")
        self.assertEqual(ram_entry.z_addr, 0x008204)

    def test_decode_unit_glyphs(self) -> None:
        self.assertEqual(parser_mod.decode_hitachi_cp932(b"X-50\xfc\xc4"), "X-50℃")
        self.assertEqual(parser_mod.decode_hitachi_cp932(b"1/(256\xfc\x7e128)-"), "1/(256×128)-")
        self.assertEqual(parser_mod.decode_hitachi_cp932(b"3.125*10\xfc\x4f-6"), "3.125*10^-6")


if __name__ == "__main__":
    unittest.main()
