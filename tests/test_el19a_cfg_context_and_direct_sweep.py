import struct
import unittest
from pathlib import Path

from lib.romtool.processors.sh705x import HelperSpec
from tools.el19a_cfg_context_and_direct_sweep import (
    PINNED_EL19A_SHA256,
    classify_sh7058_peripheral,
    extract_ram_tokens,
    scan_rom_peripherals,
    reconcile_v22_direct_surfaces,
    trace_routine_context,
)


ROOT = Path(__file__).resolve().parents[1]


def _make_synthetic_sh2_rom() -> bytes:
    """Build a minimal SH-2 ROM exercising 3D_AXIS query1/query2, TST gate, and post-call store."""
    rom = bytearray(b"\xFF" * 0x400)
    # Place helper stub RTS; NOP at 0x200
    struct.pack_into(">HH", rom, 0x200, 0x000B, 0x0009)

    # Function at 0x220:
    # 0x220: MOV.W @(disp,PC), R6  -> 0xFFFF85FB (at 0x250)
    # 0x222: MOV.B @R6, R0
    # 0x224: TST #0x80, R0
    # 0x226: BF +2 (to 0x22C)
    # 0x228: MOV.L @(disp,PC), R4 -> 0x0A342
    # 0x22A: BRA +2 (to 0x22E)
    # 0x22C: MOV.L @(disp,PC), R4 -> 0x0A382 (in BRA delay slot? No, target 0x22E)
    # Wait: keep linear clean:
    # 0x220: MOV.W @(pool_85FB), R6
    # 0x222: MOV.B @R6, R0
    # 0x224: TST #0x80, R0
    # 0x226: BF 0x22C        -> (0x22C - 0x22A)/2 = 1 -> 0x8B01
    # 0x228: MOV.L @(pool_A342), R4
    # 0x22A: MOV.L @(pool_859C), R8
    # 0x22C: MOV.B @(8, R8), R0     ; U8[FFFF85A4]
    # 0x22E: MOV.B R0, @(3, R15)    ; stack query2
    # 0x230: MOV.W @(pool_85B2), R9
    # 0x232: MOV.W @R9, R0          ; U16[FFFF85B2]
    # 0x234: MOV.L @(pool_200), R2  ; helper 0x200
    # 0x236: JSR @R2
    # 0x238: EXTU.W R0, R7          ; delay slot query1 = U16[FFFF85B2]
    # 0x23A: MOV.W @(pool_8600), R3
    # 0x23C: MOV.W R0, @R3          ; store RET to 0xFFFF8600
    # 0x23E: RTS
    # 0x240: NOP
    # Word pools (PC+4+d*2) and Long pools ((PC&~3)+4+d*4):
    # 0x220: 96xx -> ea = 0x224 + d*2. Let d=0x16 -> 0x250. 0x9616
    # 0x230: 99xx -> ea = 0x234 + d*2. Let d=0x0F -> 0x252. 0x990F
    # 0x23A: 93xx -> ea = 0x23E + d*2. Let d=0x0B -> 0x254. 0x930B
    # Long pools at 0x260, 0x264, 0x268:
    # 0x228: D4xx -> base = 0x22C. (0x260-0x22C)/4 = 0x34/4 = 0x0D -> 0xD40D
    # 0x22A: D8xx -> base = 0x22C. (0x264-0x22C)/4 = 0x38/4 = 0x0E -> 0xD80E
    # 0x234: D2xx -> base = 0x238. (0x268-0x238)/4 = 0x30/4 = 0x0C -> 0xD20C
    insns = [
        0x9616,  # 0x220
        0x6060,  # 0x222: mov.b @r6, r0
        0xC880,  # 0x224: tst #0x80, r0
        0x8B00,  # 0x226: bf 0x22A (Wait: 0x226+4+0*2 = 0x22A! So skip 0x228!)
        0xD40D,  # 0x228: mov.l @(0x260), r4
        0xD80E,  # 0x22A: mov.l @(0x264), r8
        0x8488,  # 0x22C: mov.b @(8, r8), r0
        0x80F3,  # 0x22E: mov.b r0, @(3, r15)
        0x990F,  # 0x230: mov.w @(0x252), r9
        0x6091,  # 0x232: mov.w @r9, r0
        0xD20C,  # 0x234: mov.l @(0x268), r2
        0x420B,  # 0x236: jsr @r2
        0x670D,  # 0x238: extu.w r0, r7
        0x930B,  # 0x23A: mov.w @(0x254), r3
        0x2301,  # 0x23C: mov.w r0, @r3
        0x000B,  # 0x23E: rts
        0x0009,  # 0x240: nop
    ]
    for i, w in enumerate(insns):
        struct.pack_into(">H", rom, 0x220 + i * 2, w)
    struct.pack_into(">HHH", rom, 0x250, 0x85FB, 0x85B2, 0x8600)
    struct.pack_into(">III", rom, 0x260, 0x0000A342, 0xFFFF859C, 0x00000200)
    return bytes(rom)


class EL19ACfgContextAndDirectSweepTests(unittest.TestCase):
    def test_synthetic_query_gate_stack_and_post_call_store(self):
        rom = _make_synthetic_sh2_rom()
        helpers = {
            0x200: HelperSpec(
                addr=0x200,
                kind="3D_AXIS",
                elem_type="uint8",
                dim1=8,
                dim2=8,
                axis1_type="uint8",
                axis2_type="uint8",
            )
        }
        ctxs, _ = trace_routine_context(rom, 0x220, helpers, scan_start=0x200)
        # Expect both branch paths at call_pc 0x236 (R6 retains 0xFFFF85FB)
        self.assertIn((0x236, 0x200, 0x0A342, None, 0xFFFF85FB), ctxs)
        hit = ctxs[(0x236, 0x200, 0x0A342, None, 0xFFFF85FB)]
        self.assertIn("FFFF85B2", hit["query1_ram"])
        self.assertIn("FFFF85A4", hit["query2_ram"])
        self.assertIn("FFFF85FB", hit["branch_gates"])
        self.assertIn("0xFFFF8600", hit["post_call_stores"])

    def test_direct_surface_reconciliation_ignores_unresolved_events(self):
        rom = b"\\xFF" * 0x300
        v22_tables = {
            0x40: {
                "type": "1D",
                "category": "Test",
                "name": "synthetic direct-read surface",
                "storagetype": "uint8",
            }
        }
        direct_scan = {
            "candidates": [
                {"object_base": 0x40, "discovery_class": "DIRECT_POINTER_READ"}
            ],
            "observations": [
                {
                    "discovery_class": "DIRECT_ROM_READ_UNRESOLVED",
                    "event": {"effective_data_ea": 0x40, "instruction_pc": 0x222},
                },
                {
                    "discovery_class": "DIRECT_POINTER_READ",
                    "effective_ea": 0x40,
                    "reader_pc": 0x200,
                    "pointer_provenance_status": "ROM_POINTER_REGISTER_ORIGIN_PRESENT",
                    "target_read_instruction_observed": True,
                },
            ],
        }
        rows = reconcile_v22_direct_surfaces(
            rom, v22_tables, set(), code_start=0x100, direct_scan_result=direct_scan
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["evidence_status"], "DIRECT_READ_MATCHED")
        self.assertIn("DIRECT_POINTER_READ", rows[0]["discovery_method"])
        self.assertIn("direct_cfg_effective_ea", rows[0]["discovery_method"])
        self.assertEqual(rows[0]["sample_pcs"], "0x00200")
        self.assertNotIn("0x00222", rows[0]["sample_pcs"])

        unresolved_only = {
            "candidates": [],
            "observations": [
                {
                    "discovery_class": "DIRECT_ROM_READ_UNRESOLVED",
                    "event": {"effective_data_ea": 0x40, "instruction_pc": 0x222},
                }
            ],
        }
        unresolved_rows = reconcile_v22_direct_surfaces(
            rom, v22_tables, set(), code_start=0x100, direct_scan_result=unresolved_only
        )
        self.assertEqual(unresolved_rows[0]["evidence_status"], "UNRESOLVED")
        self.assertEqual(unresolved_rows[0]["ref_count"], "0")

    def test_peripheral_classification_and_scan(self):
        self.assertEqual(classify_sh7058_peripheral(0xFFFFF840), "ADC")
        self.assertEqual(classify_sh7058_peripheral(0xFFFFECE0), "DMAC")
        self.assertEqual(classify_sh7058_peripheral(0xFFFFF640), "ATU_II_TIMER")
        rom = bytearray(b"\xFF" * 0x100)
        # 0x40: mov.w @(0x60), r2 -> 0x40+4+d*2=0x60 -> d=0x0E -> 0x920E
        # 0x42: mov.w r0, @r2 -> 0x2201
        struct.pack_into(">HH", rom, 0x40, 0x920E, 0x2201)
        struct.pack_into(">H", rom, 0x60, 0xF858)  # 0xFFFFF858 (ADC)
        rows = scan_rom_peripherals(bytes(rom), code_start=0x40)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["address_hex"], "0xFFFFF858")
        self.assertEqual(rows[0]["subsystem_or_category"], "ADC")

    def test_el19a_real_stage4_anchors_if_rom_present(self):
        rom_path = ROOT / "VERSA f501.bin"
        if not rom_path.exists():
            self.skipTest("VERSA f501.bin not present")
        rom = rom_path.read_bytes()
        import hashlib
        self.assertEqual(hashlib.sha256(rom).hexdigest(), PINNED_EL19A_SHA256)
        from lib.romtool.profiles.nissan_sh705x import discover_helpers
        helpers = discover_helpers(rom)
        # Test exact Stage-4 anchor sub_AEE10 -> 0x0A452@0xAEE4C
        ctxs, _ = trace_routine_context(rom, 0xAEE10, helpers, scan_start=0x20000)
        matches = [v for (pc, h, r4, _, _), v in ctxs.items() if pc == 0xAEE4C and r4 == 0x0A452]
        self.assertEqual(len(matches), 1)
        m = matches[0]
        self.assertIn("FFFF85A4", extract_ram_tokens(m["query1_ram"]))
        self.assertIn("FFFF84BA", extract_ram_tokens(m["query2_ram"]))
        self.assertTrue("FFFF130B" in m["post_call_stores"] or "FFFF1054" in m["post_call_stores"])


if __name__ == "__main__":
    unittest.main()
