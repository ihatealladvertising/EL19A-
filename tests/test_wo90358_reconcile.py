import hashlib
import json
import unittest
from pathlib import Path

from tools.reconcile_wo90358_v23 import (
    SCHEMA_VERSION,
    CONSUMER_ANCHORS,
    WO90366_RAW_SCALARS,
    SUB_5425C_STORE_ANCHOR_CORRECTION,
    WO90366_MATERIALIZE_MISSING_FROM_V22,
    reconcile_v23_inventory,
)
from tools.v23_staging_preview import (
    PINNED_V22_XML_SHA256,
    STAGING_MODEL_TAG,
)


class Wo90358ReconcileTests(unittest.TestCase):
    def test_reconciles_v22_inventory_against_consumer_anchors(self):
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        self.assertEqual(report["schema_version"], SCHEMA_VERSION)
        self.assertGreater(report["summary"]["total_records"], 700)
        counts = report["summary"]["promotion_counts"]
        self.assertGreaterEqual(counts.get("CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED", 0), 9)
        self.assertGreaterEqual(counts.get("CONSUMER_CONFIRMED", 0), 1)
        # WO90366 target-local missing placement and scalars are emitted explicitly.
        by_addr = {r["root_address"].upper(): r for r in report["records"]}
        self.assertIn("0X10AA4", by_addr)
        self.assertFalse(by_addr["0X10AA4"]["in_v22_inventory"])
        self.assertEqual(by_addr["0X10AA4"]["promotion_class"], "CONSUMER_CONFIRMED")
        for addr in ("0X87C6", "0X8811", "0X88CE"):
            self.assertIn(addr, by_addr)
            self.assertEqual(by_addr[addr]["role"], "SCALAR")
            self.assertFalse(by_addr[addr]["in_v22_inventory"])
        # Ignition x-64 degree scaling is flagged on all three maps.
        for addr in ("0X09B2E", "0X09C2E", "0X09DAE"):
            self.assertTrue(by_addr[addr].get("ignition_scaling_flagged"))
            self.assertIn("map_data_value_units", by_addr[addr]["unresolved_attributes"])
        # sub_5425C destination correction is present.
        corr = report["wo90366_findings"]["trace_corrections"][0]
        self.assertEqual(corr["correct_destination"], "FFFF15C8+2*ch")
        self.assertIn("FFFF15C8+2*ch", corr["corrected_claim"])
        self.assertEqual(report["summary"]["new_placement_proposals"], 1)
        self.assertEqual(report["summary"]["new_scalar_proposals"], 3)
        self.assertEqual(report["summary"]["ignition_scaling_flags"], 3)
        self.assertEqual(report["summary"]["el91a_calibration_status"], "SUPERSEDED_BY_EL19A_TYPO_CORRECTION")
        self.assertEqual(report["summary"]["el19a_benchmark_status"], "POSITIVE_BENCHMARK_VERIFIED_PRECISION_OPEN")
        self.assertFalse(report["el19a_benchmark"]["em43a_substituted"])
        self.assertEqual(report["el19a_benchmark"]["positive_reference_count"], 59)

    def test_0x10aa4_materialized_missing_from_v22(self):
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        wo90366 = report["wo90366"]
        materialized = wo90366["materialized_missing_from_v22"]
        self.assertGreaterEqual(len(materialized), 1)
        addr_10aa4 = [r for r in materialized if r["root_address"] == "0x10AA4"]
        self.assertEqual(len(addr_10aa4), 1)
        rec = addr_10aa4[0]
        self.assertEqual(rec["promotion_class"], "CONSUMER_CONFIRMED")
        self.assertEqual(rec["materialized_by_wo90366"], True)
        self.assertEqual(rec["dim_x"], 16)
        self.assertEqual(rec["dim_y"], 1)
        self.assertEqual(rec["storage_type"], "uint16")
        self.assertEqual(rec["byte_length"], 32)
        self.assertEqual(rec["address_range"], "0x10AA4..0x10AC3")

    def test_0x10aa4_not_duplicated_if_in_v22(self):
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        # 0x10A84 IS in V22 inventory; 0x10AA4 is NOT (missing from V22)
        # 0x10AA4 must be materialized (not duplicated)
        materialized_addrs = {r["root_address"] for r in report["wo90366"]["materialized_missing_from_v22"]}
        self.assertIn("0x10AA4", materialized_addrs)
        # 0x10A84 is already in V22; must NOT be re-materialized
        self.assertNotIn("0x10A84", materialized_addrs)
        # No duplicate 0x10AA4 materialized records
        addr_10aa4 = [r for r in report["wo90366"]["materialized_missing_from_v22"] if r["root_address"] == "0x10AA4"]
        self.assertEqual(len(addr_10aa4), 1)

    def test_raw_scalars_present(self):
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        raw_scalars = report["wo90366"]["raw_scalars"]
        scalar_addrs = {r["root_address"] for r in raw_scalars}
        self.assertIn("0x87C6", scalar_addrs)
        self.assertIn("0x8811", scalar_addrs)
        self.assertIn("0x88CE", scalar_addrs)

        c6 = [r for r in raw_scalars if r["root_address"] == "0x87C6"][0]
        self.assertEqual(c6["scalar_class"], "filter_coefficient")
        self.assertEqual(c6["value_hex"], "0x1A")
        self.assertEqual(c6["value_dec"], 26)
        self.assertEqual(c6["tunability"], "HOLD")
        self.assertIn("tunability", c6["unresolved_attributes"])

        c11 = [r for r in raw_scalars if r["root_address"] == "0x8811"][0]
        self.assertEqual(c11["scalar_class"], "adc_selector_depth")
        self.assertEqual(c11["value_hex"], "0x04")
        self.assertEqual(c11["tunability"], "HOLD")

        cce = [r for r in raw_scalars if r["root_address"] == "0x88CE"][0]
        self.assertEqual(cce["scalar_class"], "fuel_cut_threshold")
        self.assertEqual(cce["tunability"], "HOLD")
        self.assertIn("per_channel_semantics", cce["unresolved_attributes"])

    def test_sub_5425c_store_anchor_correction(self):
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        correction = report["wo90366"]["sub_5425c_store_anchor_correction"]
        self.assertEqual(correction["function"], "sub_5425C")
        self.assertEqual(correction["previous_anchor"], "FFFF119C+2*ch")
        self.assertEqual(correction["corrected_anchor"], "FFFF15C8+2*ch")
        self.assertEqual(correction["derivation"], "FFFF1054 + 0x574 + 2*ch = FFFF15C8+2*ch")
        self.assertEqual(correction["evidence_state"], "INSTRUCTION_VERIFIED")

        # The correction record should appear in the main records
        correction_records = [r for r in report["records"] if r["role"] == "STORE_ANCHOR_CORRECTION"]
        self.assertEqual(len(correction_records), 1)
        self.assertEqual(correction_records[0]["root_address"], "FFFF15C8")
        self.assertEqual(correction_records[0]["promotion_class"], "CONSUMER_CONFIRMED")

    def test_ignition_unresolved_attributes(self):
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        for addr in ["0x09B2E", "0x09C2E", "0x09DAE"]:
            rec = [r for r in report["records"] if r.get("root_address") == addr and r.get("role") == "ROOT"]
            self.assertEqual(len(rec), 1, f"Expected one ROOT record for {addr}, got {len(rec)}")
            rec = rec[0]
            self.assertEqual(rec["promotion_class"], "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED")
            self.assertIn("bit7_semantics", rec["unresolved_attributes"])
            self.assertIn("dwell_charge_assignment", rec["unresolved_attributes"])
            self.assertIn("cylinder_channel_assignment", rec["unresolved_attributes"])
            self.assertEqual(rec["consumer_evidence"]["wo"], "WO90357")

    def test_v22_xml_immutable(self):
        xml_path = Path("CALIBRATIONS/EL19A_SH7058_tunable_v22.xml")
        if not xml_path.is_file():
            self.skipTest("V22 XML not present")
        sha = hashlib.sha256(xml_path.read_bytes()).hexdigest()
        self.assertEqual(sha, PINNED_V22_XML_SHA256)

    def test_staging_model_tag_constant(self):
        self.assertEqual(STAGING_MODEL_TAG, "EL19A_V23_STAGING_PREVIEW_DO_NOT_RELEASE")

    def test_el19a_benchmark_replaces_el91a_typo(self):
        """Legacy EL91A typo resolved to verified EL19A benchmark without EM43A substitution."""
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        bench = report["el19a_benchmark"]
        self.assertEqual(bench["target"], "EL19A")
        self.assertEqual(bench["fid"], "8CMCKRN5")
        self.assertFalse(bench["em43a_substituted"])
        self.assertEqual(bench["summary"]["helper_cfg_recall"], 1.0)
        self.assertEqual(bench["summary"]["pattern_first_recall"], 1.0)
        self.assertIsNone(bench["summary"]["precision"])

    def test_wo90366_raw_scalars_constants(self):
        self.assertIn("0x87C6", WO90366_RAW_SCALARS)
        self.assertIn("0x8811", WO90366_RAW_SCALARS)
        self.assertIn("0x88CE", WO90366_RAW_SCALARS)
        for addr, scalar in WO90366_RAW_SCALARS.items():
            self.assertEqual(scalar["promotion_class"], "PROVISIONAL_SCALAR")
            self.assertEqual(scalar["tunability"], "HOLD")
            self.assertIsInstance(scalar["unresolved_attributes"], list)
            self.assertGreater(len(scalar["unresolved_attributes"]), 0)

    def test_consumer_anchors_ignition_fields(self):
        for addr in ["0x09B2E", "0x09C2E", "0x09DAE"]:
            anchor = CONSUMER_ANCHORS[addr]
            self.assertIn("ignition_unresolved_attributes", anchor)
            self.assertEqual(anchor["x64_scaling"], "provisional")
            self.assertEqual(anchor["physical_domain"], "unresolved")

    def test_ncfc_corroboration_and_edge_resolutions(self):
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        counts = report["summary"]["promotion_counts"]
        self.assertGreater(counts.get("STRUCTURAL_CORROBORATED_RAW", 0), 300)
        self.assertIn("ncfc_summary", report["summary"])
        self.assertFalse(report["ncfc_report"]["is_target_proof"])
        edges = report["wo90366"]["edge_resolutions"]
        self.assertEqual(edges["sub_5425c_dual_write"]["delta_array"], "S16[FFFF119C+2*ch]")
        self.assertIn("0x8307", edges["maf_calibration_constants"])
        self.assertIn("0x830B", edges["maf_calibration_constants"])
        self.assertIn("FFFF1992", edges["ignition_target_chain"]["path"])


if __name__ == "__main__":
    unittest.main()
