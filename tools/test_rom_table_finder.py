from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from rom_table_finder import _axis_rows, _safe_stem, _table_rows, _write_tsv


class RomTableFinderOutputTests(unittest.TestCase):
    def setUp(self) -> None:
        self.scan = {
            "tables": [
                {
                    "table": 0x9000,
                    "table_hex": "0x09000",
                    "call_pcs": [0x4000, 0x4010],
                    "geometry_variants": [
                        {
                            "helper_kind": "3D_AXIS",
                            "element_type": "uint8",
                            "dim1": 16,
                            "dim2": 16,
                            "byte_length": 256,
                            "end_exclusive_hex": "0x09100",
                            "in_bounds": True,
                            "distinct_byte_values": 80,
                            "payload_sha256": "a" * 64,
                        }
                    ],
                    "axis1_variants": [
                        {
                            "address": 0xE000,
                            "type": "uint8",
                            "count": 16,
                            "end_exclusive": 0xE010,
                            "sha256": "b" * 64,
                        }
                    ],
                    "axis2_variants": [
                        {
                            "address": 0xE010,
                            "type": "uint8",
                            "count": 16,
                            "end_exclusive": 0xE020,
                            "sha256": "c" * 64,
                        }
                    ],
                    "geometry_conflict": False,
                    "axis1_conflict": False,
                    "axis2_conflict": False,
                }
            ]
        }

    def test_table_rows_preserve_geometry_and_calls(self) -> None:
        rows = _table_rows(self.scan)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["table_address"], "0x09000")
        self.assertEqual(rows[0]["dim1"], 16)
        self.assertEqual(rows[0]["dim2"], 16)
        self.assertEqual(rows[0]["call_site_count"], 2)
        self.assertTrue(rows[0]["in_bounds"])

    def test_axis_rows_deduplicate_and_keep_table_link(self) -> None:
        rows = _axis_rows(self.scan)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["table_addresses"], ["0x09000"])
        self.assertEqual({row["axis_number"] for row in rows}, {1, 2})

    def test_write_tsv_and_safe_stem(self) -> None:
        self.assertEqual(_safe_stem(Path("Odd ROM @ 2026.bin")), "Odd_ROM_2026")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "tables.tsv"
            _write_tsv(dest, ["address", "calls"], [{"address": "0x09000", "calls": [1, 2]}])
            with dest.open("r", encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual(rows[0]["address"], "0x09000")
            self.assertEqual(rows[0]["calls"], "[1,2]")


if __name__ == "__main__":
    unittest.main()
