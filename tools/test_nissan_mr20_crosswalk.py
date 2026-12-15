"""Regression tests for the MR20 cross-generation evidence generator."""
from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import sh705x_rom_loader as loader
from sh705x_rom_loader import _crc16_x25, _hitachi_ecm_encrypt_word, load_hitachi_ecm_can_dat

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
        frame1 = make_kwp_frame(0x08200, b"\x11\x22\x33\x44")
        frame2 = make_kwp_frame(0x08204, b"\xaa\xbb\xcc\xdd")
        image, stats = extract_dat_ciphertext_image(frame1 + frame2)
        self.assertEqual(image[0x08200:0x08208], b"\x11\x22\x33\x44\xaa\xbb\xcc\xdd")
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



def make_modern_ecm_can_dat(key: int = 0xC2C0823F) -> bytes:
    """Build a small A1/15 ECM-CAN DAT with a per-file key and valid integrity fields."""
    header = bytearray(37)
    header[:2] = b"\xA1\x15"
    header[12:24] = b"BB13D" + b"\x00" * 7
    header[-1] = sum(header[:-1]) & 0xFF

    part = bytearray(15)
    part[:2] = b"\x8B\x15"
    part[3:14] = b"1BB13D" + b"\x00" * 5
    part[-1] = sum(part[:-1]) & 0xFF

    first = bytearray(b"\x41" * 128)
    identity = b"\x5A\x19\xFF\xFF1BB13D000001BB13D00000"
    first[:32] = identity.ljust(32, b"0")
    cpu_marker = b"DATABASE\x00\x00\x00N\x00SH705828N"
    first[64:64 + len(cpu_marker)] = cpu_marker
    plaintext_blocks = [bytes(first), b"\xFF" * 128, b"\xFF" * 128, b"\xFF" * 128]

    records = bytearray()
    for index, plain in enumerate(plaintext_blocks):
        encrypted = bytearray()
        for offset in range(0, len(plain), 4):
            word = int.from_bytes(plain[offset:offset + 4], "big")
            encrypted.extend(_hitachi_ecm_encrypt_word(word, key).to_bytes(4, "big"))
        frame = bytearray(b"\x80\x15\xFC\x88\x34\x82")
        frame.extend((0x8200 + index * 0x80).to_bytes(3, "big"))
        frame.append(0x80)
        frame.extend(encrypted)
        frame.extend(_crc16_x25(bytes(frame[4:])).to_bytes(2, "little"))
        frame.append(sum(frame) & 0xFF)
        records.extend(frame)

    body = bytes(header) + bytes(part) + bytes(records) + b"\x00\x00"
    return body + __import__("binascii").crc_hqx(body, 0).to_bytes(2, "big")


class ModernHitachiEcmCanTests(unittest.TestCase):
    def test_a1_15_container_integrity_key_recovery_and_plaintext_metadata(self):
        raw = make_modern_ecm_can_dat()
        image, metadata = load_hitachi_ecm_can_dat(raw)
        self.assertEqual(metadata["container_format"], "HITACHI_ECM_CAN_A1_15")
        self.assertEqual(metadata["selected_key"], "0xC2C0823F")
        self.assertTrue(metadata["header_sum8_valid"])
        self.assertTrue(metadata["frame_crc16_x25_all_valid"])
        self.assertTrue(metadata["frame_sum8_all_valid"])
        self.assertTrue(metadata["file_crc16_xmodem_valid"])
        self.assertEqual(metadata["frame_count"], 4)
        self.assertEqual(metadata["payload_gaps"], 0)
        self.assertEqual(metadata["payload_overlaps"], 0)
        self.assertEqual(image[0x8200:0x8204], b"\x5A\x19\xFF\xFF")
        self.assertIn(b"1BB13D", image[0x8200:0x8220])
        self.assertIn(b"DATABASE", image)
        self.assertIn(b"SH705828N", image)

    def test_a1_15_dispatch_from_shared_dat_loader(self):
        image = load_hitachi_ecm_can_dat(make_modern_ecm_can_dat())[0]
        from sh705x_rom_loader import load_dat_bytes
        self.assertEqual(load_dat_bytes(make_modern_ecm_can_dat()), image)

    def test_a1_15_corrupt_file_trailer_is_rejected(self):
        raw = bytearray(make_modern_ecm_can_dat())
        raw[-1] ^= 0x01
        with self.assertRaisesRegex(ValueError, "CRC-16/XMODEM"):
            load_hitachi_ecm_can_dat(bytes(raw))

    def test_full_part_number_discriminator_breaks_prefix_collision_and_fails_closed(self):
        part = b"11FB1D00000"
        true_key = 0x124DCA1B
        false_key = 0x4580CA1B
        true_sample = b"\\x00\\x00\\xFF\\xFF" + part + b"12345678901"
        prefix_collision = (
            b"\\x00\\x00\\xFF\\xFF" + b"11FB1E0003" + b"11FB1D1" + b"12345"
        )
        self.assertEqual(len(true_sample), 26)
        self.assertEqual(len(prefix_collision), 26)
        self.assertIn(part[:6], prefix_collision)
        self.assertNotIn(part, prefix_collision)

        frames = [
            {"address": index * 4, "payload": b"\\x00\\x00\\x00\\x00"}
            for index in range(32)
        ]

        def fake_f2(_word, key_lo):
            return 0xFFFF if key_lo == 0xCA1B else 0

        def fake_f1(_word, key_hi):
            return 0xFFFF if key_hi in (0x124D, 0x4580) else 0

        def recover_with_samples(sample_map):
            def fake_decrypt(_payload, key):
                return sample_map[key]

            with (
                patch.object(loader, "_hitachi_ecm_f2", side_effect=fake_f2),
                patch.object(loader, "_hitachi_ecm_f1", side_effect=fake_f1),
                patch.object(loader, "_hitachi_ecm_decrypt_bytes", side_effect=fake_decrypt),
            ):
                return loader._recover_hitachi_ecm_can_key(frames, [part.decode("ascii")])

        legacy_scores = {}
        for key, sample in ((true_key, true_sample), (false_key, prefix_collision)):
            score = 100 if part[:6] in sample else 0
            score += 20 if sample[2:4] == b"\\xFF\\xFF" else 0
            score += sum(1 for value in sample[4:26] if 0x30 <= value <= 0x5A)
            legacy_scores[key] = score
        self.assertEqual(legacy_scores, {true_key: 142, false_key: 142})

        selected_key, metadata = recover_with_samples({
            true_key: true_sample,
            false_key: prefix_collision,
        })
        self.assertEqual(selected_key, true_key)
        self.assertEqual(metadata["key_candidate_count"], 2)
        self.assertEqual(metadata["selected_header_score"], 142)

        with self.assertRaisesRegex(ValueError, "2 best-scoring keys with score 42"):
            recover_with_samples({
                true_key: prefix_collision,
                false_key: prefix_collision,
            })


if __name__ == "__main__":
    unittest.main()
