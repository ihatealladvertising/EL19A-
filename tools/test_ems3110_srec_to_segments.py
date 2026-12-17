from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ems3110_srec_to_segments import (
    SRecord,
    build_sparse_image,
    classify_region,
    contiguous_regions,
    normalize_address,
    parse_srecords,
    split_at_cal_boundary,
)


def make_srec(record_type: str, address: int, data: bytes = b"") -> str:
    address_len = {"0": 2, "1": 2, "2": 3, "3": 4, "5": 2, "6": 3, "7": 4, "8": 3, "9": 2}[record_type]
    count = address_len + len(data) + 1
    body = bytes([count]) + address.to_bytes(address_len, "big") + data
    checksum = (~sum(body)) & 0xFF
    return "S" + record_type + (body + bytes([checksum])).hex().upper()


class EMS3110SrecTests(unittest.TestCase):
    def test_parse_s2_and_s8(self):
        source = "\n".join([
            make_srec("2", 0x20000, b"\x11\x22"),
            make_srec("8", 0x00000),
        ])
        records, counts = parse_srecords(source)
        self.assertEqual(counts["2"], 1)
        self.assertEqual(counts["8"], 1)
        self.assertEqual(records[0].data, b"\x11\x22")

    def test_normalize_direct_and_alias_addresses(self):
        self.assertEqual(normalize_address(0x20000), 0xA0020000)
        self.assertEqual(normalize_address(0xA0040000), 0xA0040000)
        with self.assertRaises(ValueError):
            normalize_address(0xB0000000)

    def test_preserve_gap_as_separate_regions(self):
        rows = [
            SRecord("2", 0x20000, b"AB", 1),
            SRecord("2", 0x20002, b"CD", 2),
            SRecord("2", 0x40000, b"EF", 3),
        ]
        memory, _ = build_sparse_image(rows)
        regions = contiguous_regions(memory)
        self.assertEqual([start for start, _ in regions], [0xA0020000, 0xA0040000])
        self.assertEqual([len(data) for _, data in regions], [4, 2])

    def test_split_at_cal_boundary(self):
        rows = [
            (0xA001FFFF, b"ABCD"),
        ]
        split = split_at_cal_boundary(rows, 0xA0020000, 0x1E400)
        self.assertEqual([x[2] for x in split], [
            "OUTSIDE_A2L_CAL_UNCLASSIFIED",
            "A2L_CAL",
        ])
        self.assertEqual([len(x[1]) for x in split], [1, 3])

    def test_conflicting_overlap_rejected(self):
        rows = [
            SRecord("2", 0x20000, b"AB", 1),
            SRecord("2", 0x20001, b"X", 2),
        ]
        with self.assertRaisesRegex(ValueError, "conflicting overlap"):
            build_sparse_image(rows)

    def test_identical_overlap_recorded(self):
        rows = [
            SRecord("2", 0x20000, b"AB", 1),
            SRecord("2", 0x20001, b"B", 2),
        ]
        memory, meta = build_sparse_image(rows)
        self.assertEqual(memory[0xA0020001], ord("B"))
        self.assertEqual(meta["stats"]["duplicate_same_byte_writes"], 1)

    def test_invalid_checksum_rejected(self):
        record = make_srec("2", 0x20000, b"AB")
        corrupted = record[:-2] + "00"
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            parse_srecords(corrupted)

    def test_termination_record_address_is_preserved_raw(self):
        records, counts = parse_srecords(make_srec("8", 0x000000))
        memory, meta = build_sparse_image([
            SRecord("2", 0x20000, b"AB", 1),
            records[0],
        ])
        self.assertEqual(counts["8"], 1)
        self.assertEqual(meta["entries"][0]["raw_address"], 0)
        self.assertNotIn("normalized_address", meta["entries"][0])
        self.assertIn("unverified", meta["entries"][0]["address_interpretation"])

    def test_cal_region_classification(self):
        self.assertEqual(
            classify_region(0xA0020000, 0xA003E400, 0xA0020000, 0x1E400),
            "A2L_CAL",
        )
        self.assertEqual(
            classify_region(0xA0040000, 0xA00FFC00, 0xA0020000, 0x1E400),
            "OUTSIDE_A2L_CAL_UNCLASSIFIED",
        )


if __name__ == "__main__":
    unittest.main()
