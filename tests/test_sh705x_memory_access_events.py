import struct
import unittest

from lib.romtool.processors.sh705x import build_bounded_cfg


def pack_words(size, words, longs=None):
    rom = bytearray(b"\x00\x09" * (size // 2))
    for pc, word in words.items():
        struct.pack_into(">H", rom, pc, word)
    for ea, value in (longs or {}).items():
        struct.pack_into(">I", rom, ea, value)
    return bytes(rom)


class SH705xMemoryAccessEventTests(unittest.TestCase):
    def test_global_memory_events_exist_without_a_following_helper_call(self):
        rom = pack_words(
            0x100,
            {
                0x00: 0x6320,  # mov.b @r2,r3
                0x02: 0x2541,  # mov.w r4,@r5
                0x04: 0x5763,  # mov.l @(3,r6),r7
                0x06: 0x000B,  # rts
                0x08: 0x0009,  # delay slot
            },
        )
        cfg = build_bounded_cfg(
            rom,
            0,
            initial_registers={
                2: 0x00008000,
                4: 0xAABBCCDD,
                5: 0x00008100,
                6: 0x00008200,
            },
        )
        events = cfg["memory_access_events"]
        self.assertEqual([event["instruction_pc"] for event in events], [0, 2, 4])
        self.assertEqual([event["access"] for event in events], ["read", "write", "read"])
        self.assertEqual([event["width_bytes"] for event in events], [1, 2, 4])
        self.assertEqual(events[0]["effective_data_ea"], 0x8000)
        self.assertEqual(events[1]["source_value"], 0xAABBCCDD)
        self.assertEqual(events[2]["effective_data_ea"], 0x820C)
        self.assertTrue(all(event["memory_event_id"] for event in events))
        self.assertTrue(all(event["function_entry_pc"] == 0 for event in events))

    def test_cfg_block_budget_exhaustion_is_an_explicit_unresolved_boundary(self):
        rom = pack_words(
            0x100,
            {
                0x00: 0x8903,  # bt 0x0A; unknown T keeps both paths
                0x02: 0xE201,
                0x04: 0xA004,
                0x06: 0x0009,
                0x08: 0x0009,
                0x0A: 0xE202,
                0x0C: 0xA000,
                0x0E: 0x0009,
                0x10: 0x6320,
                0x12: 0x000B,
                0x14: 0x0009,
            },
        )
        cfg = build_bounded_cfg(rom, 0, max_blocks=1)
        budget_boundaries = [
            row for row in cfg["boundaries"]
            if row.get("boundary_type") == "cfg_block_budget_exhausted"
        ]
        self.assertEqual(len(cfg["blocks"]), 1)
        self.assertEqual(len(budget_boundaries), 1)
        self.assertEqual(budget_boundaries[0]["status"], "unresolved")
        self.assertGreater(budget_boundaries[0]["pending_state_count"], 0)
        self.assertIn("budget exhausted", budget_boundaries[0]["reason"].lower())

    def test_branch_merge_keeps_direct_reader_alternatives_separate(self):
        rom = pack_words(
            0x100,
            {
                0x00: 0x8903,  # bt 0x0A
                0x02: 0xE201,  # fallthrough: mov #1,r2
                0x04: 0xA004,  # bra 0x10
                0x06: 0x0009,
                0x08: 0x0009,
                0x0A: 0xE202,  # taken: mov #2,r2
                0x0C: 0xA000,  # bra 0x10
                0x0E: 0x0009,
                0x10: 0x6320,  # shared direct byte read
                0x12: 0x000B,
                0x14: 0x0009,
            },
        )
        cfg = build_bounded_cfg(rom, 0)
        events = [event for event in cfg["memory_access_events"] if event["instruction_pc"] == 0x10]
        self.assertEqual(len(events), 2)
        self.assertEqual({event["base_register_value_before_access"] for event in events}, {1, 2})
        self.assertEqual(len({event["path_state_id"] for event in events}), 2)
        self.assertEqual(len({event["memory_event_id"] for event in events}), 2)

    def test_delay_slot_direct_read_is_captured_and_marked(self):
        rom = pack_words(
            0x100,
            {
                0x00: 0x410B,  # jsr @r1
                0x02: 0x6320,  # delay-slot mov.b @r2,r3
                0x04: 0x000B,
                0x06: 0x0009,
            },
        )
        cfg = build_bounded_cfg(
            rom, 0,
            initial_registers={1: 0x00000020, 2: 0x00009000},
        )
        events = cfg["memory_access_events"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["instruction_pc"], 2)
        self.assertEqual(events[0]["delay_slot_of_pc"], 0)
        self.assertEqual(events[0]["effective_data_ea"], 0x9000)

    def test_symbolic_index_is_preserved_not_fabricated(self):
        rom = pack_words(
            0x100,
            {
                0x00: 0x032D,  # mov.w @(r0,r2),r3
                0x02: 0x000B,
                0x04: 0x0009,
            },
        )
        cfg = build_bounded_cfg(rom, 0, initial_registers={2: 0x0000A000})
        events = cfg["memory_access_events"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["addressing_mode"], "indexed")
        self.assertEqual(events[0]["base_register_value_before_access"], 0xA000)
        self.assertIsNone(events[0]["index_register_value_before_access"])
        self.assertIsNone(events[0]["effective_data_ea"])
        self.assertEqual(events[0]["address_expression"], "R2+R0")

    def test_memory_event_order_and_ids_are_deterministic(self):
        rom = pack_words(
            0x100,
            {
                0x00: 0x6320,
                0x02: 0x000B,
                0x04: 0x0009,
            },
        )
        a = build_bounded_cfg(rom, 0, initial_registers={2: 0x8000})
        b = build_bounded_cfg(rom, 0, initial_registers={2: 0x8000})
        self.assertEqual(a["memory_access_events"], b["memory_access_events"])


if __name__ == "__main__":
    unittest.main()
