"""Repository-backed pin and denominator checks for the broad donor evidence registry."""
from __future__ import annotations

import unittest
from pathlib import Path

from lib.romtool.nissan_donor_evidence import (
    build_donor_source_registry,
    load_m4r_function_graph_index,
)

ROOT = Path(__file__).resolve().parents[1]


class TestNissanDonorEvidence(unittest.TestCase):
    def test_actual_pinned_donor_sources_and_outputs_are_verified(self) -> None:
        graph = load_m4r_function_graph_index(ROOT, verify_pin=True)
        self.assertEqual(graph["status"], "VERIFIED", graph["summary"])
        self.assertEqual(graph["summary"]["edge_count"], 35950)
        self.assertEqual(graph["summary"]["function_definition_edge_count"], 12979)
        self.assertEqual(graph["summary"]["function_reference_edge_count"], 8)
        self.assertEqual(graph["summary"]["invalid_flag_row_count"], 0)
        self.assertIn(("M4R-746", "c_req_ini_nvm_grp"), graph["by_source_symbol"])
        self.assertEqual(
            graph["by_source_symbol"][("M4R-746", "c_req_ini_nvm_grp")][0]["function_name"],
            "C_A_ECME",
        )

        registry = build_donor_source_registry(
            ROOT,
            m4r_function_context={"status": graph["status"], "graph": graph["summary"]},
        )
        self.assertEqual(registry["status"], "VERIFIED", registry)

        mr20 = registry["mr20_structural_reference"]
        self.assertEqual(mr20["included_reference_count"], 7)
        self.assertEqual(mr20["sensitivity_only_reference_count"], 1)
        self.assertEqual(
            {item["rom_id"] for item in mr20["included_references"]},
            {
                "BB13D", "9AH3E", "Qashqai", "4ME6B", "9SA1A",
                "14ME6B_20180703", "14ME6B_20180802",
            },
        )
        self.assertEqual(
            {item["rom_id"] for item in mr20["sensitivity_only_references"]},
            {"3HN8A"},
        )

        m4r = registry["m4r_ems3110_relational"]
        self.assertEqual(m4r["status"], "VERIFIED")
        self.assertEqual(set(m4r["source_keys"]), {"M4R-746", "M4R-712"})
        self.assertEqual(m4r["independence_group"], "M4R-RD8-RELATED-VARIANTS")
        self.assertFalse(m4r["architecture_transfer_allowed"])
        self.assertEqual(m4r["counts"]["relational_records"], 36797)
        self.assertEqual(m4r["counts"]["characteristics"], 12405)
        self.assertEqual(m4r["counts"]["measurements"], 19084)
        self.assertEqual(m4r["counts"]["axis_pts"], 574)
        self.assertEqual(m4r["counts"]["functions"], 1476)
        self.assertEqual(m4r["target_join"]["rows"], 11207)
        self.assertEqual(m4r["target_join"]["target_addresses_joined"], 280)
        self.assertEqual(m4r["axis_crosswalk"]["pair_rows"], 33866)
        self.assertEqual(m4r["axis_crosswalk"]["target_axes_with_reader_context"], 59)
        self.assertTrue(all(
            row["status"] == "VERIFIED"
            for row in m4r["output_pins"].values()
        ))
        self.assertEqual(m4r["axis_output_pin"]["status"], "VERIFIED")
        self.assertEqual(m4r["crosswalk_output_pin"]["status"], "VERIFIED")
        self.assertEqual(m4r["crosswalk_markdown_output_pin"]["status"], "VERIFIED")
        self.assertTrue(m4r["source_inputs_verified"])
        self.assertEqual(set(m4r["source_input_pins"]), {"M4R-746", "M4R-712"})
        self.assertTrue(all(
            item["a2l_source"]["status"] == "VERIFIED"
            and item["relational_calibration_container"]["status"] == "VERIFIED"
            for item in m4r["source_input_pins"].values()
        ))
        loader_calibrations = m4r["kb_loader_calibration_inputs"]
        self.assertEqual(loader_calibrations["M4R-746"]["status"], "SAME_PINNED_CONTAINER")
        self.assertEqual(
            loader_calibrations["M4R-712"]["status"],
            "DIFFERENT_CALIBRATION_CONTAINER_UNRESOLVED",
        )
        self.assertFalse(loader_calibrations["M4R-712"]["calibration_container_equivalence_asserted"])
        self.assertTrue(m4r["kb_loader_inputs_present"])
        self.assertTrue(all(
            row["kb_loader_calibration"]["status"] == "PRESENT_UNPINNED"
            for row in loader_calibrations.values()
        ))
        self.assertEqual(loader_calibrations["M4R-712"]["relational_calibration_path"], "EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP")

        five = registry["nissan_five_a2l_strata"]
        self.assertEqual(five["status"], "VERIFIED")
        self.assertEqual(five["logical_source_count"], 5)
        self.assertEqual(
            {row["source_key"] for row in five["sources"]},
            {"M4R-746", "M4R-712", "JUKE-RFCC", "V6-RFCC", "V4Y713-FCC"},
        )
        self.assertFalse(registry["evidence_boundary"]["correlated_variants_counted_as_independent"])


if __name__ == "__main__":
    unittest.main()
