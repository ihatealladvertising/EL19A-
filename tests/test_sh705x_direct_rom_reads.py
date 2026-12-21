import struct
import unittest

from lib.romtool.processors.sh705x_direct import (
    DEFAULT_MAX_BLOCKS_PER_ROUTINE,
    DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK,
    MAX_BLOCKS_PER_ROUTINE_CAP,
    discover_direct_rom_reads,
)


def put16(buf, pc, word):
    struct.pack_into(">H", buf, pc, word)


def put32(buf, pc, value):
    struct.pack_into(">I", buf, pc, value)


class SH705xDirectROMReadTests(unittest.TestCase):
    def test_shared_default_reader_budgets_are_coverage_aware_96_by_64(self):
        self.assertEqual(DEFAULT_MAX_BLOCKS_PER_ROUTINE, 96)
        self.assertEqual(MAX_BLOCKS_PER_ROUTINE_CAP, 384)
        self.assertEqual(DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK, 64)

    def test_routine_block_budget_retries_until_reader_paths_are_explored(self):
        rom = bytearray(self._synthetic_rom(index_value=3))
        put16(rom, 0x02, 0x8903)  # branch keeps fallthrough and taken paths
        put16(rom, 0x0A, 0x000B)  # taken path returns
        put16(rom, 0x0C, 0x0009)  # return delay slot
        result = discover_direct_rom_reads(
            bytes(rom),
            code_start=0,
            data_low=0x100,
            data_high=0x180,
            max_blocks_per_routine=1,
            max_blocks_per_routine_cap=8,
        )
        routine = result["routines"][0]
        self.assertGreater(routine["block_budget_retry_count"], 0)
        self.assertGreater(routine["max_blocks_used"], 1)
        self.assertFalse(routine["block_budget_exhausted"])
        self.assertEqual(result["coverage"]["routine_block_budget_exhausted_count"], 0)
        self.assertGreater(result["coverage"]["routine_block_budget_retry_count"], 0)

    def test_routine_summary_marks_block_budget_exhaustion_as_partial(self):
        rom = bytearray(self._synthetic_rom(index_value=3))
        put16(rom, 0x02, 0x8903)  # unknown T flag creates successor states
        result = discover_direct_rom_reads(
            bytes(rom),
            code_start=0,
            data_low=0x100,
            data_high=0x180,
            max_blocks_per_routine=1,
            max_blocks_per_routine_cap=1,
        )
        self.assertEqual(result["coverage"]["routine_block_budget_exhausted_count"], 1)
        self.assertTrue(result["routines"][0]["block_budget_exhausted"])
        self.assertEqual(
            result["routines"][0]["coverage_status"],
            "PARTIAL_BLOCK_BUDGET_EXHAUSTED",
        )
        self.assertTrue(any(
            row.get("boundary_type") == "cfg_block_budget_exhausted"
            for row in result["routines"][0]["boundaries"]
        ))

    def _synthetic_rom(self, *, index_value=None):
        rom = bytearray(b"\x00\x09" * (0x200 // 2))
        put16(rom, 0x00, 0x4F22)  # common prologue seed
        if index_value is not None:
            put16(rom, 0x02, 0xE000 | (int(index_value) & 0xFF))  # mov #imm,r0
        # mov.l @(14,pc),r4; the aligned literal at 0x40 contains the data base.
        put16(rom, 0x04, 0xD40E)
        # mov.b @(r0,r4),r5; direct indexed read through the pool-derived pointer.
        put16(rom, 0x06, 0x054C)
        put16(rom, 0x08, 0x000B)  # rts
        put16(rom, 0x0A, 0x0009)  # delay-slot nop
        put32(rom, 0x40, 0x00000120)
        return bytes(rom)

    def test_pool_derived_indexed_read_is_a_separate_direct_candidate(self):
        rom = self._synthetic_rom(index_value=3)
        result = discover_direct_rom_reads(
            rom,
            code_start=0,
            data_low=0x100,
            data_high=0x180,
            max_blocks_per_routine=16,
        )
        self.assertEqual(result["schema"], "sh705x-direct-rom-read-discovery-v1")
        self.assertEqual(result["coverage"]["routine_candidate_count"], 1)
        self.assertEqual(result["coverage"]["direct_rom_read_candidate_count"], 1)
        candidate = result["candidates"][0]
        self.assertEqual(candidate["object_base"], 0x120)
        self.assertEqual(candidate["element_width_bytes"], 1)
        self.assertIsNone(candidate["extent_bytes"])
        self.assertIsNone(candidate["dimensions"])
        observation = result["observations"][0]
        self.assertEqual(observation["discovery_class"], "DIRECT_INDEXED_READ")
        self.assertEqual(observation["reader_pc"], 0x06)
        self.assertEqual(observation["effective_ea"], 0x123)
        self.assertFalse(observation["is_target_proof"])
        self.assertTrue(observation["target_read_instruction_observed"])
        self.assertFalse(result["physical_semantics_promoted"])

    def test_unknown_index_keeps_base_candidate_and_unknown_extent(self):
        rom = self._synthetic_rom(index_value=None)
        result = discover_direct_rom_reads(
            rom,
            code_start=0,
            data_low=0x100,
            data_high=0x180,
        )
        self.assertEqual(result["coverage"]["direct_rom_read_candidate_count"], 1)
        self.assertEqual(result["coverage"]["unresolved_index_count"], 1)
        observation = result["observations"][0]
        self.assertEqual(observation["object_base"], 0x120)
        self.assertIsNone(observation["index_value"])
        self.assertIsNone(observation["effective_ea"])
        self.assertEqual(observation["extent_status"], "NOT_PROVEN_BY_SINGLE_OR_BOUNDED_READ_EVENT")

    def test_out_of_window_pointer_is_not_promoted(self):
        rom = bytearray(self._synthetic_rom())
        put32(rom, 0x40, 0x00000190)
        result = discover_direct_rom_reads(
            bytes(rom),
            code_start=0,
            data_low=0x100,
            data_high=0x180,
        )
        self.assertEqual(result["coverage"]["routine_candidate_count"], 0)
        self.assertEqual(result["candidates"], [])

    def test_result_identity_and_order_are_deterministic(self):
        rom = self._synthetic_rom()
        kwargs = dict(code_start=0, data_low=0x100, data_high=0x180)
        first = discover_direct_rom_reads(rom, **kwargs)
        second = discover_direct_rom_reads(rom, **kwargs)
        self.assertEqual(first, second)

    def test_known_high_memory_read_is_not_misreported_as_unresolved_rom(self):
        rom = bytearray(b"\\x00\\x09" * (0x200 // 2))
        put16(rom, 0x00, 0xD40F)  # seed from a ROM pointer at 0x40
        put16(rom, 0x02, 0xD410)  # replace R4 from a second literal at 0x44
        put16(rom, 0x04, 0x6540)  # mov.b @r4,r5 (known FFFFxxxx base)
        put16(rom, 0x06, 0x000B)
        put16(rom, 0x08, 0x0009)
        put32(rom, 0x40, 0x00000120)
        put32(rom, 0x44, 0xFFFF9000)
        result = discover_direct_rom_reads(
            bytes(rom), code_start=0, data_low=0x100, data_high=0x180
        )
        self.assertEqual(result["coverage"]["non_rom_memory_event_count"], 1)
        self.assertEqual(result["coverage"]["unresolved_base_or_provenance_count"], 0)
        self.assertEqual(result["observations"], [])

    def test_rom_pointer_outside_candidate_window_has_separate_disposition(self):
        rom = bytearray(b"\\x00\\x09" * (0x200 // 2))
        put16(rom, 0x00, 0xD40F)  # seed from a ROM pointer at 0x40
        put16(rom, 0x02, 0xD410)  # replace R4 from a second literal at 0x44
        put16(rom, 0x04, 0x6540)  # mov.b @r4,r5
        put16(rom, 0x06, 0x000B)
        put16(rom, 0x08, 0x0009)
        put32(rom, 0x40, 0x00000120)
        put32(rom, 0x44, 0x00000190)
        result = discover_direct_rom_reads(
            bytes(rom), code_start=0, data_low=0x100, data_high=0x180
        )
        self.assertEqual(result["coverage"]["outside_candidate_window_pointer_event_count"], 1)
        self.assertEqual(result["coverage"]["unresolved_base_or_provenance_count"], 0)
        self.assertEqual(result["observations"], [])


    def _high_ram_reader_rom(self):
        rom = bytearray(b"\x00\x09" * (0x200 // 2))
        put16(rom, 0x00, 0xD40F)  # first literal pointer seed
        put16(rom, 0x02, 0xD410)  # replace R4 with high-RAM alias pointer
        put16(rom, 0x04, 0x6540)  # mov.b @r4,r5
        put16(rom, 0x06, 0x000B)
        put16(rom, 0x08, 0x0009)
        put32(rom, 0x40, 0x00000120)
        put32(rom, 0x44, 0xFFFF9000)
        return bytes(rom)

    def test_verified_ram_alias_read_maps_to_file_offset_only_with_explicit_delta(self):
        rom = self._high_ram_reader_rom()
        alias = {
            "id": "synthetic_ram_mirror",
            "source_space": "RAM_EA",
            "source_start": 0xFFFF9000,
            "source_end_exclusive": 0xFFFF9100,
            "backing_space": "ROM_EA",
            "backing_start": 0x100,
            "length": 0x100,
            "rom_ea_to_file_offset_delta": 0,
            "rom_ea_to_file_offset_delta_explicit": True,
        }
        result = discover_direct_rom_reads(
            rom,
            code_start=0,
            data_low=0x100,
            data_high=0x180,
            ram_aliases=[alias],
        )
        self.assertEqual(result["coverage"]["ram_alias_seed_count"], 1)
        self.assertEqual(result["coverage"]["ram_alias_mapped_read_event_count"], 1)
        self.assertEqual(result["coverage"]["ram_alias_mapped_read_path_observation_count"], 2)
        self.assertEqual(result["coverage"]["non_rom_memory_event_count"], 0)
        self.assertEqual(result["coverage"]["ram_alias_mapped_candidate_count"], 1)
        candidate = result["candidates"][0]
        self.assertEqual(candidate["object_base"], 0x100)
        self.assertEqual(candidate["address_space"], "file_offset")
        self.assertEqual(candidate["ram_alias_ids"], ["synthetic_ram_mirror"])
        observation = result["observations"][0]
        self.assertEqual(observation["source_ram_base_value"], 0xFFFF9000)
        self.assertEqual(observation["source_ram_effective_ea"], 0xFFFF9000)
        self.assertEqual(observation["object_base"], 0x100)
        self.assertEqual(observation["effective_ea"], 0x100)
        self.assertEqual(observation["address_space"], "file_offset")
        self.assertEqual(observation["ram_alias_translation_basis"], "explicit_rom_ea_to_file_offset_delta")

    def test_ram_alias_without_explicit_file_delta_stays_in_rom_ea_domain(self):
        rom = self._high_ram_reader_rom()
        alias = {
            "id": "synthetic_ram_mirror",
            "source_space": "RAM_EA",
            "source_start": 0xFFFF9000,
            "source_end_exclusive": 0xFFFF9100,
            "backing_space": "ROM_EA",
            "backing_start": 0x100,
            "length": 0x100,
            "rom_ea_to_file_offset_delta": 0,
            "rom_ea_to_file_offset_delta_explicit": False,
        }
        result = discover_direct_rom_reads(
            rom,
            code_start=0,
            data_low=0x100,
            data_high=0x180,
            ram_aliases=[alias],
        )
        self.assertEqual(result["coverage"]["ram_alias_mapped_read_event_count"], 1)
        self.assertEqual(result["coverage"]["ram_alias_mapped_read_path_observation_count"], 2)
        self.assertEqual(result["candidates"][0]["address_space"], "rom_ea_candidate")
        self.assertEqual(result["candidates"][0]["object_base"], 0x100)
        self.assertIsNone(result["observations"][0].get("file_offset"))
        self.assertEqual(
            result["observations"][0]["ram_alias_translation_basis"],
            "ram_ea_to_rom_ea_only_no_file_offset_delta",
        )

    def test_ram_alias_mapping_does_not_apply_outside_declared_source_range(self):
        rom = self._high_ram_reader_rom()
        alias = {
            "id": "synthetic_ram_mirror",
            "source_space": "RAM_EA",
            "source_start": 0xFFFF9001,
            "source_end_exclusive": 0xFFFF9100,
            "backing_space": "ROM_EA",
            "backing_start": 0x100,
            "length": 0xFF,
            "rom_ea_to_file_offset_delta": 0,
            "rom_ea_to_file_offset_delta_explicit": True,
        }
        result = discover_direct_rom_reads(
            rom,
            code_start=0,
            data_low=0x100,
            data_high=0x180,
            ram_aliases=[alias],
        )
        self.assertEqual(result["coverage"]["ram_alias_seed_count"], 0)
        self.assertEqual(result["coverage"]["ram_alias_mapped_read_event_count"], 0)
        self.assertEqual(result["coverage"]["non_rom_memory_event_count"], 1)
        self.assertEqual(result["candidates"], [])



if __name__ == "__main__":
    unittest.main()
