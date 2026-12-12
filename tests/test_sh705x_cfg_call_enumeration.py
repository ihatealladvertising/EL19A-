import unittest
from unittest import mock

from lib.romtool.processors.sh705x import HelperCallPolicy, HelperSpec
from lib.romtool.processors.sh705x_cfg import extract_helper_calls_cfg
from tools import sh7058_cross_rom_scanner as scanner



class SH705xCfgAdditiveMergeTests(unittest.TestCase):
    def setUp(self):
        self.helper = HelperSpec(
            addr=0x18000,
            kind="2D_AXIS",
            elem_type="uint16",
            dim1=4,
            dim2=1,
            axis1_type="uint16",
            axis2_type="",
        )
        self.policy = HelperCallPolicy(
            helper_addresses=frozenset({self.helper.addr}),
            calibration_low=0x10000,
            calibration_high=0x14000,
            helper_band_low=0x18000,
            helper_band_high=0x18000,
        )

    def _call(self, pc, r4, r5=0x10200, r6=None, source="bounded"):
        return {
            "call_pc": pc, "call_form": "indirect_jsr",
            "call_instruction": 0x4D0B, "target_load_pc": pc - 4,
            "target_register": 13, "target_register_moves": [],
            "delay_slot": 0x0009, "helper": self.helper.addr,
            "kind": self.helper.kind, "elem_type": self.helper.elem_type,
            "dim1": 4, "dim2": 1, "axis1_type": "uint16", "axis2_type": "",
            "table": r4, "axis1": r5, "axis2": None,
            "raw_r4": r4, "raw_r5": r5, "raw_r6": r6,
            "argument_evidence_method": "synthetic",
        }

    def test_cfg_mode_preserves_baseline_only_events_and_prefers_cfg_duplicates(self):
        baseline_only = self._call(0x22010, 0x10100)
        duplicated = self._call(0x22020, 0x10200)
        cfg_duplicate = self._call(0x22020, 0x10200, source="cfg")
        cfg_only_path = self._call(0x22020, 0x10300, source="cfg")
        cfg_duplicate.update({
            "call_event_id": "cfg:22000:22020:18000:66048:66048:na:path-a",
            "cfg_function_start": 0x22000,
            "cfg_branch_path": ["22008:T"],
            "cfg_argument_state": {"r4": 0x10200, "r5": 0x10200, "r6": None},
            "cfg_truncation_status": "BOUNDED_COMPLETE",
            "cfg_states_explored": 12,
        })
        cfg_only_path.update({
            "call_event_id": "cfg:22000:22020:18000:66304:66048:na:path-b",
            "cfg_function_start": 0x22000,
            "cfg_branch_path": ["22008:F"],
            "cfg_argument_state": {"r4": 0x10300, "r5": 0x10200, "r6": None},
            "cfg_truncation_status": "BOUNDED_COMPLETE",
            "cfg_states_explored": 12,
        })
        with (
            mock.patch.object(scanner, "infer_layout", return_value=(0x20000, 0x10000, 0x14000)),
            mock.patch.object(scanner, "make_helper_call_policy", return_value=self.policy),
            mock.patch.object(scanner, "extract_helper_calls", return_value=[baseline_only, duplicated]),
            mock.patch.object(scanner, "extract_helper_calls_cfg", return_value=[cfg_duplicate, cfg_only_path]),
        ):
            calls = scanner.extract_calls(
                b"\x00" * 0x40000, {self.helper.addr: self.helper},
                code_start=0x20000, flow_mode="cfg"
            )
        by_key = {
            (c["call_pc"], c["raw_r4"], c["raw_r5"], c["raw_r6"]): c
            for c in calls
        }
        self.assertEqual(len(calls), 3)
        self.assertIn((0x22010, 0x10100, 0x10200, None), by_key)
        self.assertEqual(
            by_key[(0x22010, 0x10100, 0x10200, None)]["call_event_source"],
            "bounded_baseline_preserved",
        )
        self.assertEqual(
            by_key[(0x22020, 0x10200, 0x10200, None)]["call_event_source"],
            "cfg_path",
        )
        self.assertEqual(
            by_key[(0x22020, 0x10200, 0x10200, None)]["call_event_id"],
            cfg_duplicate["call_event_id"],
        )
        self.assertEqual(
            by_key[(0x22020, 0x10300, 0x10200, None)]["call_event_source"],
            "cfg_path",
        )

class SH705xCfgCallEnumerationTests(unittest.TestCase):
    def setUp(self):
        self.helper = HelperSpec(
            addr=0x18000,
            kind="2D_AXIS",
            elem_type="uint16",
            dim1=4,
            dim2=1,
            axis1_type="uint16",
            axis2_type="",
        )
        self.policy = HelperCallPolicy(
            helper_addresses=frozenset({self.helper.addr}),
            calibration_low=0x10000,
            calibration_high=0x14000,
            helper_band_low=0x18000,
            helper_band_high=0x18000,
            register_window_bytes=56,
            target_follow_limit=20,
        )

    @staticmethod
    def _put16(rom, offset, value):
        rom[offset] = (value >> 8) & 0xFF
        rom[offset + 1] = value & 0xFF

    @staticmethod
    def _put32(rom, offset, value):
        rom[offset] = (value >> 24) & 0xFF
        rom[offset + 1] = (value >> 16) & 0xFF
        rom[offset + 2] = (value >> 8) & 0xFF
        rom[offset + 3] = value & 0xFF

    def _rom(self):
        rom = bytearray(0x20000)
        # Stop the preceding function and begin a new routine at 0x0100.
        self._put16(rom, 0x00FC, 0x000B)  # RTS
        self._put16(rom, 0x00FE, 0x0009)  # delay-slot NOP
        return rom

    def test_repeated_helper_calls_and_jsr_delay_slot_argument(self):
        rom = self._rom()
        # R4=0x10100; R13=helper; first JSR's delay slot increments R4 by 8.
        self._put16(rom, 0x0100, 0xD40F)  # MOV.L @(15,PC),R4 -> pool 0x0140
        self._put16(rom, 0x0102, 0xDD10)  # MOV.L @(16,PC),R13 -> pool 0x0144
        self._put16(rom, 0x0104, 0x4D0B)  # JSR @R13
        self._put16(rom, 0x0106, 0x7408)  # delay: ADD #8,R4
        self._put16(rom, 0x0108, 0xD40F)  # MOV.L @(15,PC),R4 -> pool 0x0148
        self._put16(rom, 0x010A, 0x4D0B)  # second JSR @R13
        self._put16(rom, 0x010C, 0x0009)  # NOP
        self._put16(rom, 0x010E, 0x000B)  # RTS
        self._put16(rom, 0x0110, 0x0009)  # NOP
        self._put32(rom, 0x0140, 0x00010100)
        self._put32(rom, 0x0144, self.helper.addr)
        self._put32(rom, 0x0148, 0x00010200)

        calls = extract_helper_calls_cfg(
            bytes(rom), {self.helper.addr: self.helper}, 0x0100, self.policy
        )
        self.assertEqual(
            [(c["call_pc"], c["raw_r4"]) for c in calls],
            [(0x0104, 0x10108), (0x010A, 0x10200)],
        )
        self.assertTrue(all(c["call_event_id"].startswith("cfg:") for c in calls))
        self.assertTrue(all(c["cfg_truncation_status"] == "BOUNDED_COMPLETE" for c in calls))

    def test_branch_alternatives_are_retained_at_shared_call_pc(self):
        rom = self._rom()
        # R13 helper load; BT forks to two R4 literals that join at one JSR.
        self._put16(rom, 0x0100, 0xDD0A)  # helper pool at 0x012C
        self._put16(rom, 0x0102, 0x8906)  # BT target 0x0112
        self._put16(rom, 0x0104, 0xD40A)  # fallthrough: R4=0x10100, pool 0x0130
        self._put16(rom, 0x0106, 0xA006)  # BRA join 0x011C
        self._put16(rom, 0x0108, 0x0009)  # BRA delay slot
        self._put16(rom, 0x010A, 0x0009)
        self._put16(rom, 0x010C, 0x0009)
        self._put16(rom, 0x010E, 0x0009)
        self._put16(rom, 0x0110, 0x0009)
        self._put16(rom, 0x0112, 0xD408)  # taken: R4=0x10200, pool 0x0134
        self._put16(rom, 0x0114, 0xA002)  # BRA join 0x011C
        self._put16(rom, 0x0116, 0x0009)  # BRA delay slot
        self._put16(rom, 0x0118, 0x0009)
        self._put16(rom, 0x011A, 0x0009)
        self._put16(rom, 0x011C, 0x4D0B)  # shared JSR @R13
        self._put16(rom, 0x011E, 0x0009)
        self._put16(rom, 0x0120, 0x000B)
        self._put16(rom, 0x0122, 0x0009)
        self._put32(rom, 0x012C, self.helper.addr)
        self._put32(rom, 0x0130, 0x00010100)
        self._put32(rom, 0x0134, 0x00010200)

        calls = extract_helper_calls_cfg(
            bytes(rom), {self.helper.addr: self.helper}, 0x0100, self.policy
        )
        shared = [c for c in calls if c["call_pc"] == 0x011C]
        self.assertEqual([c["raw_r4"] for c in shared], [0x10100, 0x10200])
        self.assertEqual(len({c["call_event_id"] for c in shared}), 2)
        self.assertTrue(all(c["cfg_branch_path"] for c in shared))
        self.assertEqual(
            calls,
            extract_helper_calls_cfg(
                bytes(rom), {self.helper.addr: self.helper}, 0x0100, self.policy
            ),
        )


    def test_code_region_can_start_above_calibration_window(self):
        rom = bytearray(0x40000)
        helper = HelperSpec(
            addr=0x23170,
            kind="2D_AXIS",
            elem_type="uint16",
            dim1=16,
            dim2=1,
            axis1_type="uint16",
            axis2_type="",
        )
        policy = HelperCallPolicy(
            helper_addresses=frozenset({helper.addr}),
            calibration_low=0x04000,
            calibration_high=0x20000,
            helper_band_low=0x23170,
            helper_band_high=0x23170,
        )
        # Code starts at 0x20000 while the calibration window ends there.
        self._put16(rom, 0x20000, 0xDD0F)  # helper pointer literal at 0x20040
        self._put16(rom, 0x20002, 0x4D0B)  # JSR @R13
        self._put16(rom, 0x20004, 0x0009)
        self._put16(rom, 0x20006, 0x000B)
        self._put16(rom, 0x20008, 0x0009)
        self._put32(rom, 0x20040, helper.addr)

        calls = extract_helper_calls_cfg(bytes(rom), {helper.addr: helper}, 0x20000, policy)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["call_pc"], 0x20002)
        self.assertEqual(calls[0]["helper"], 0x23170)


    def test_gbr_register_flows_into_axis_arguments(self):
        rom = self._rom()
        # Load GBR=FFFFF49E, then derive the two target reader base pointers.
        self._put16(rom, 0x0100, 0xD00F)  # MOV.L literal, R0 -> 0x0140
        self._put16(rom, 0x0102, 0xDD10)  # MOV.L helper literal, R13 -> 0x0144
        self._put16(rom, 0x0104, 0x401E)  # LDC R0,GBR
        self._put16(rom, 0x0106, 0x0512)  # STC GBR,R5
        self._put16(rom, 0x0108, 0x7510)  # ADD #16,R5 => FFFFF4AE
        self._put16(rom, 0x010A, 0x0612)  # STC GBR,R6
        self._put16(rom, 0x010C, 0x766C)  # ADD #108,R6 => FFFFF50A
        self._put16(rom, 0x010E, 0x4D0B)  # JSR @R13
        self._put16(rom, 0x0110, 0x0009)  # delay-slot NOP
        self._put16(rom, 0x0112, 0x000B)  # RTS
        self._put16(rom, 0x0114, 0x0009)
        self._put32(rom, 0x0140, 0xFFFFF49E)
        self._put32(rom, 0x0144, self.helper.addr)

        calls = extract_helper_calls_cfg(
            bytes(rom), {self.helper.addr: self.helper}, 0x0100, self.policy
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["raw_r5"], 0xFFFFF4AE)
        self.assertEqual(calls[0]["raw_r6"], 0xFFFFF50A)

    def test_prologue_is_preferred_over_previous_function_return(self):
        rom = self._rom()
        # A literal pool after the prior RTS separates it from the next routine.
        self._put16(rom, 0x0100, 0x2F86)  # save r8
        self._put16(rom, 0x0102, 0x2F96)  # save r9
        self._put16(rom, 0x0104, 0x4F22)  # STS.L PR,@-R15
        self._put16(rom, 0x0106, 0xD40E)  # R4 literal at 0x0140
        self._put16(rom, 0x0108, 0xDD0E)  # helper literal at 0x0144
        self._put16(rom, 0x010A, 0x4D0B)
        self._put16(rom, 0x010C, 0x0009)
        self._put16(rom, 0x010E, 0x000B)
        self._put16(rom, 0x0110, 0x0009)
        self._put32(rom, 0x0140, 0x00010100)
        self._put32(rom, 0x0144, self.helper.addr)
        calls = extract_helper_calls_cfg(
            bytes(rom), {self.helper.addr: self.helper}, 0x0100, self.policy
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["cfg_function_start"], 0x0100)
        self.assertEqual(calls[0]["raw_r4"], 0x10100)

    def test_known_sub23170_profile_is_accepted_without_discovery_fallback(self):
        helper = HelperSpec(
            addr=0x23170,
            kind="2D_AXIS",
            elem_type="uint16",
            dim1=16,
            dim2=1,
            axis1_type="uint16",
            axis2_type="",
        )
        policy = HelperCallPolicy(
            helper_addresses=frozenset({helper.addr}),
            calibration_low=0x10000,
            calibration_high=0x14000,
            helper_band_low=0x23000,
            helper_band_high=0x23200,
        )
        rom = self._rom()
        self._put16(rom, 0x0100, 0xDD0A)
        self._put16(rom, 0x0102, 0x4D0B)
        self._put16(rom, 0x0104, 0x0009)
        self._put16(rom, 0x0106, 0x000B)
        self._put16(rom, 0x0108, 0x0009)
        self._put32(rom, 0x012C, helper.addr)
        calls = extract_helper_calls_cfg(bytes(rom), {helper.addr: helper}, 0x0100, policy)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["helper"], 0x23170)
        self.assertEqual(calls[0]["kind"], "2D_AXIS")


    def test_cfg_coverage_records_unsupported_computed_jump(self):
        rom = self._rom()
        # R13 receives an out-of-routine computed destination; R12 holds the
        # helper pointer so this literal also seeds the local function.
        self._put16(rom, 0x0100, 0xDD0F)  # MOV.L literal, R13 -> 0x0140
        self._put16(rom, 0x0102, 0xDC10)  # MOV.L literal, R12 -> 0x0144
        self._put16(rom, 0x0104, 0x4D2B)  # JMP @R13 (unsupported computed jump)
        self._put16(rom, 0x0106, 0x0009)
        self._put32(rom, 0x0140, 0x00010200)
        self._put32(rom, 0x0144, self.helper.addr)

        coverage = []
        calls = extract_helper_calls_cfg(
            bytes(rom), {self.helper.addr: self.helper}, 0x0100, self.policy,
            coverage_out=coverage,
        )
        self.assertEqual(calls, [])
        self.assertEqual(len(coverage), 1)
        row = coverage[0]
        self.assertEqual(row["coverage_status"], "PARTIAL_UNSUPPORTED")
        self.assertEqual(row["termination_counts"]["computed_jump_unsupported"], 1)
        sample = row["termination_samples"]["computed_jump_unsupported"][0]
        self.assertEqual(sample["pc"], 0x0104)
        self.assertEqual(sample["computed_target"], 0x00010200)

    def test_cfg_coverage_separates_instruction_and_state_budget_exits(self):
        rom = self._rom()
        self._put16(rom, 0x0100, 0xDD0F)  # helper pointer from literal pool
        self._put16(rom, 0x0102, 0x4D0B)  # JSR @R13
        self._put16(rom, 0x0104, 0x0009)
        for pc in range(0x0106, 0x0120, 2):
            self._put16(rom, pc, 0x0009)
        self._put16(rom, 0x0120, 0x000B)
        self._put16(rom, 0x0122, 0x0009)
        self._put32(rom, 0x0140, self.helper.addr)

        instruction_coverage = []
        calls = extract_helper_calls_cfg(
            bytes(rom), {self.helper.addr: self.helper}, 0x0100, self.policy,
            max_instructions_per_path=4, coverage_out=instruction_coverage,
        )
        self.assertTrue(any(call["call_pc"] == 0x0102 for call in calls))
        self.assertEqual(
            instruction_coverage[0]["termination_counts"]["instruction_budget_exhausted"], 1
        )
        self.assertEqual(instruction_coverage[0]["coverage_status"], "TRUNCATED")

        state_coverage = []
        extract_helper_calls_cfg(
            bytes(rom), {self.helper.addr: self.helper}, 0x0100, self.policy,
            max_states=1, coverage_out=state_coverage,
        )
        self.assertEqual(state_coverage[0]["termination_counts"]["state_budget_exhausted"], 1)
        self.assertEqual(state_coverage[0]["coverage_status"], "TRUNCATED")

if __name__ == "__main__":
    unittest.main()
