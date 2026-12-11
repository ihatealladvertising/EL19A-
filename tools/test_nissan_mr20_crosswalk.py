"""Regression tests for the MR20 cross-generation evidence generator."""
from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from nissan_mr20_crosswalk import (
    EXPECTED_CODES,
    backend_cfg_probe,
    extract_dat_ciphertext_image,
    contiguous_runs,
    identify_dat_members,
    inspect_kwp_dat,
    same_offset_diff_summary,
    sh2_opcode_probe,
)


def make_kwp_frame(address: int = 0x08200, payload: bytes = b"\x01\x02\x03\x04") -> bytes:
    if len(payload) % 4:
        raise ValueError("test DAT payload must be a multiple of four")
    kwp_len = 6 + len(payload)
    frame = bytearray(b"\x80\x15\xfc" + bytes([kwp_len]))
    frame.extend(b"\x34\x82")
    frame.extend(address.to_bytes(3, "big"))
    frame.append(len(payload))
    frame.extend(payload)
    frame.append(sum(frame) & 0xFF)
    return bytes(frame)


class DiffTests(unittest.TestCase):
    def test_contiguous_runs_and_same_offset_stats(self):
        a = b"abcdefg"
        b = b"abXYefZ"
        runs = contiguous_runs(a, b)
        self.assertEqual(
            runs,
            [
                {"start": 2, "end_exclusive": 4, "length": 2},
                {"start": 6, "end_exclusive": 7, "length": 1},
            ],
        )
        summary = same_offset_diff_summary(a, b)
        self.assertEqual(summary["different_bytes_same_offset"], 3)
        self.assertEqual(summary["diff_run_count"], 2)
        self.assertEqual(summary["same_offset_common_suffix_bytes"], 0)
        self.assertEqual(summary["first_difference"], 2)

    def test_identical_images(self):
        summary = same_offset_diff_summary(b"same", b"same")
        self.assertEqual(summary["different_bytes_same_offset"], 0)
        self.assertEqual(summary["agreement_percent_common_range"], 100.0)
        self.assertEqual(summary["same_offset_common_suffix_start"], 0)

    def test_unequal_image_lengths_are_not_silently_truncated(self):
        runs = contiguous_runs(b"abcd", b"ab")
        self.assertEqual(runs[-1], {"start": 2, "end_exclusive": 4, "length": 2})
        summary = same_offset_diff_summary(b"abcd", b"ab")
        self.assertEqual(summary["length_delta"], 2)
        self.assertIsNone(summary["same_offset_common_suffix_start"])


class OpcodeProbeTests(unittest.TestCase):
    def test_sh2_opcode_census_counts_known_patterns_without_cpu_verdict(self):
        # BRA, BSR -1, BT +1, RTS, then literal/data words.
        rom = bytes.fromhex("A000 BFFF 8901 000B 1234 5678")
        result = sh2_opcode_probe(rom)
        self.assertEqual(result["counts"].get("BRA"), 1)
        self.assertEqual(result["counts"].get("BSR"), 1)
        self.assertEqual(result["counts"].get("BT"), 1)
        self.assertEqual(result["counts"].get("RTS"), 1)
        self.assertIn("not CPU proof", result["basis"])


class BackendCFGProbeTests(unittest.TestCase):
    def test_bounded_cfg_probe_traverses_synthetic_bsr_and_return(self):
        # BSR +1, NOP delay slot, RTS at target, NOP return delay slot.
        rom = bytes.fromhex("B001 0009 000B 0009 0009")
        result = backend_cfg_probe("synthetic", rom, max_candidates=4)
        self.assertEqual(result["direct_BSR_target_count"], 1)
        self.assertEqual(result["unique_in_image_direct_BSR_targets"], 1)
        entry = next(row for row in result["candidate_cfgs"] if row["entry_pc"] == 0)
        self.assertGreaterEqual(entry["cfg_instruction_count"], 3)
        self.assertGreaterEqual(entry["cfg_call_edge_count"], 1)
        self.assertFalse(entry["true_function_entry_proven"])


class DatTests(unittest.TestCase):
    def test_standard_kwp_dat_frame_census(self):
        raw = make_kwp_frame() + make_kwp_frame(0x08204, b"\x05\x06\x07\x08")
        stats = inspect_kwp_dat(raw)
        self.assertEqual(stats["format"], "standard_8015")
        self.assertEqual(stats["frame_count"], 2)
        self.assertEqual(stats["checksum_failures"], 0)
        self.assertEqual(stats["command_failures"], 0)
        self.assertEqual(stats["payload_bytes"], 8)
        self.assertEqual(stats["min_address"], 0x08200)
        self.assertEqual(stats["max_end_exclusive"], 0x08208)
        self.assertEqual(stats["sequential_gaps"], 0)
        self.assertEqual(stats["sequential_overlaps"], 0)

    def test_raw_ciphertext_reconstruction_preserves_addressed_payload(self):
        frame1 = make_kwp_frame(0x08200, b"\\x11\\x22\\x33\\x44")
        frame2 = make_kwp_frame(0x08204, b"\\xaa\\xbb\\xcc\\xdd")
        image, stats = extract_dat_ciphertext_image(frame1 + frame2)
        self.assertEqual(image[0x08200:0x08208], b"\\x11\\x22\\x33\\x44\\xaa\\xbb\\xcc\\xdd")
        self.assertEqual(stats["frame_count"], 2)
        self.assertEqual(stats["first_payload_address"], 0x08200)
        self.assertEqual(stats["last_payload_end_exclusive"], 0x08208)
        self.assertIn("NOT_A_PLAINTEXT_ROM", stats["interpretation"])

    def test_checksum_failure_is_counted(self):
        frame = bytearray(make_kwp_frame())
        frame[-1] ^= 0x01
        stats = inspect_kwp_dat(bytes(frame))
        self.assertEqual(stats["frame_count"], 1)
        self.assertEqual(stats["checksum_failures"], 1)

    def test_five_named_dat_codes_are_matched_from_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "dat.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                for code in EXPECTED_CODES:
                    zf.writestr(f"roms/23710{code}.dat", make_kwp_frame())
            selected, missing, archive_members, ambiguous = identify_dat_members(archive)
            self.assertEqual(missing, [])
            self.assertEqual(ambiguous, [])
            self.assertEqual(len(archive_members), 5)
            self.assertEqual({row["code"] for row in selected}, set(EXPECTED_CODES))
            self.assertEqual(len(selected), 5)


if __name__ == "__main__":
    unittest.main()
