import hashlib
import unittest

from tools.blue_sky_reader_index_window_probe import (
    _alias_file_offset,
    build_window_report,
)


class ReaderIndexWindowProbeTests(unittest.TestCase):
    def test_explicit_alias_translation_is_image_pinned(self):
        sha = "a" * 64
        alias = {
            "target_rom_sha256": sha,
            "aliases": [{
                "id": "x",
                "source_start": "0xFFFF6000",
                "source_end_exclusive": "0xFFFF6100",
                "backing_space": "ROM_EA",
                "backing_start": "0x800",
                "rom_ea_to_file_offset_delta": 0,
            }],
        }
        self.assertEqual(_alias_file_offset(alias, sha, 0xFFFF6020)["file_offset"], 0x820)
        with self.assertRaises(ValueError):
            _alias_file_offset(alias, "b" * 64, 0xFFFF6020)

    def test_source_window_is_compared_only_after_reader_window_extraction(self):
        rom = bytearray((index * 7) & 0xFF for index in range(0x1000))
        # Mirror sample at 0x820 and its independent OEM source window at 0x200.
        rom[0x200:0x220] = rom[0x820:0x840]
        import hashlib
        sha = hashlib.sha256(rom).hexdigest()
        reader = {
            "target": {"decoded_rom_sha256": sha},
            "scanner_observation": {
                "source_ram_base_value": 0xFFFF6020,
                "ram_alias_id": "x",
                "object_base_file_offset": 0x820,
                "reader_pc_hex": "0x400",
                "instruction_mnemonic": "mov.b @(R0,R5),R2",
                "source_memory_event": {
                    "addressing_mode": "indexed", "base_register": "R5",
                    "index_register": "R0", "width_bytes": 1,
                },
            },
        }
        producer = {
            "target_rom_sha256": sha,
            "downstream_helper_cfgs": [
                {"callee_entry_pc": 0x4CA98, "initial_registers_used": {"R0": 1}},
                {"callee_entry_pc": 0x4CB18, "initial_registers_used": {}},
            ],
            "wrapper_continuation_after_unknown_call": {"instructions": [
                {"pc": 0x4CA7A, "word_hex": "0x2008"},
                {"pc": 0x4CA7C, "word_hex": "0x8907"},
                {"pc": 0x4CA84, "word_hex": "0x2F00"},
                {"pc": 0x4CA86, "word_hex": "0x65F0"},
                {"pc": 0x4CA88, "word_hex": "0x250B"},
                {"pc": 0x4CA8C, "word_hex": "0x605C"},
            ]},
        }
        alias = {"target_rom_sha256": sha, "aliases": [{
            "id": "x", "source_start": "0xFFFF6000",
            "source_end_exclusive": "0xFFFF6100", "backing_space": "ROM_EA",
            "backing_start": "0x800", "rom_ea_to_file_offset_delta": 0,
        }]}
        from tools.blue_sky_reader_index_window_probe import evaluate_labels_after_extraction
        report = build_window_report(rom, reader, producer, alias, [0, 31])
        evaluated = evaluate_labels_after_extraction(report, bytes(rom), {
            "anchors": [{
                "anchor_id": "UPREV-SRC-00ECF0",
                "address": "0x00200",
                "expected_storage": {"byte_length": 4, "payload_sha256": hashlib.sha256(rom[0x200:0x204]).hexdigest()},
            }]
        })
        self.assertTrue(evaluated["source_window_comparison"]["matches_reader_window_exactly"])
        self.assertEqual(evaluated["source_window_comparison"]["comparison_length_bytes"], 32)
        self.assertFalse(evaluated["source_window_comparison"]["comparison_window_is_object_extent"])

    def test_window_length_is_max_index_plus_one_and_labels_are_not_inputs(self):
        rom = bytes((index * 7) & 0xFF for index in range(0x1000))
        sha = hashlib.sha256(rom).hexdigest()
        reader = {
            "target": {"decoded_rom_sha256": sha},
            "scanner_observation": {
                "source_ram_base_value": 0xFFFF6020,
                "ram_alias_id": "x",
                "object_base_file_offset": 0x820,
                "reader_pc_hex": "0x400",
                "instruction_mnemonic": "mov.b @(R0,R5),R2",
                "source_memory_event": {
                    "addressing_mode": "indexed",
                    "base_register": "R5",
                    "index_register": "R0",
                    "width_bytes": 1,
                },
            },
        }
        producer = {
            "target_rom_sha256": sha,
            "downstream_helper_cfgs": [
                {"callee_entry_pc": 0x4CA98, "initial_registers_used": {"R0": 1}},
                {"callee_entry_pc": 0x4CB18, "initial_registers_used": {}},
            ],
            "wrapper_continuation_after_unknown_call": {
                "instructions": [
                    {"pc": 0x4CA7A, "word_hex": "0x2008"},
                    {"pc": 0x4CA7C, "word_hex": "0x8907"},
                    {"pc": 0x4CA84, "word_hex": "0x2F00"},
                    {"pc": 0x4CA86, "word_hex": "0x65F0"},
                    {"pc": 0x4CA88, "word_hex": "0x250B"},
                    {"pc": 0x4CA8C, "word_hex": "0x605C"},
                ]
            },
        }
        alias = {
            "target_rom_sha256": sha,
            "aliases": [{
                "id": "x", "source_start": "0xFFFF6000",
                "source_end_exclusive": "0xFFFF6100", "backing_space": "ROM_EA",
                "backing_start": "0x800", "rom_ea_to_file_offset_delta": 0,
            }],
        }
        report = build_window_report(rom, reader, producer, alias, [0,1,5,7,15,31])
        self.assertEqual(report["extracted_window"]["byte_length"], 32)
        self.assertEqual(report["extracted_window"]["start"], "0x000820")
        self.assertFalse(report["input_contract"]["known_good_anchor_input"])
        self.assertEqual(report["search_and_output_policy"]["candidate_count_added"], 0)
        self.assertEqual(report["search_and_output_policy"]["xml_declarations_added"], 0)


if __name__ == "__main__":
    unittest.main()
