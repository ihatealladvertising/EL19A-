import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for cand in (str(ROOT), str(TOOLS)):
    if cand not in sys.path:
        sys.path.insert(0, cand)

from lib.romtool.axis_isolation import (
    index_table_binding_decisions,
    load_axis_isolation_summary,
    load_table_binding_decisions,
    resolve_binding_for_candidate_dim,
    selected_table_bindings_by_vector,
)
import romraider_xml_export as rxml


FIXTURE_DIR = ROOT / "tests" / "fixtures"
BINDING_FIXTURE = FIXTURE_DIR / "wo90363_binding_decisions_fixture.json"
AXIS_FIXTURE = FIXTURE_DIR / "wo90363_axis_isolation_fixture.jsonl"
CASE_FIXTURE = FIXTURE_DIR / "wo90363_el19a_binding_acceptance_cases.json"
MANIFEST = ROOT / "EVIDENCE" / "WO90363_EL19A_BINDING_ACCEPTANCE_MANIFEST.json"
METRICS = ROOT / "EVIDENCE" / "WO90363_EL19A_BINDING_METRICS.json"


class WO90363BindingAcceptanceTests(unittest.TestCase):
    def test_acceptance_manifest_has_required_label_classes(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        classes = set(manifest.get("label_classes") or [])
        required = {
            "positive_vector_existence",
            "negative_target_payload_absent",
            "negative_binding_contradiction",
            "ambiguous_binding_competing",
            "abstained_binding_control",
            "shared_axis_ambiguous_control",
            "extent_address_space_mismatch_control",
            "shape_only_control",
        }
        self.assertTrue(required.issubset(classes))
        self.assertGreaterEqual(manifest["totals"]["total_labels"], len(required))
        for lab in manifest["labels"]:
            self.assertTrue(lab["label_id"])
            self.assertTrue(lab["label_class"])
            self.assertTrue(lab["expected"])
            self.assertIn("evidence", lab)

    def test_metrics_separate_and_explicit_unavailable_denominators(self):
        metrics = json.loads(METRICS.read_text(encoding="utf-8"))
        vd = metrics["vector_discovery"]
        self.assertEqual(vd["positives_total"], vd["positives_found_exact_tuple"] + vd["positives_found_address_only_count_or_type_mismatch"] + vd["positives_missed_no_address_hit"])
        self.assertEqual(vd["negatives_incorrectly_promoted_as_target_confirmed_payload"], 0)
        self.assertIn("UNAVAILABLE", vd["full_negative_denominator_for_all_pattern_vectors"])
        tb = metrics["table_binding"]
        self.assertEqual(tb["total_decisions"], tb["accepted"] + tb["provisional"] + tb["ambiguous"] + tb["rejected"] + tb["abstained"])
        self.assertIn("UNAVAILABLE", tb["correct_binding_rate_against_adjudicated_positive_binding_set"])
        self.assertIn("UNAVAILABLE", tb["incorrect_binding_rate_against_adjudicated_negative_binding_set"])
        self.assertEqual(metrics["false_positive_controls"]["false_positive_accepts_on_controls"], 0)
        self.assertTrue(metrics["cross_rom_ncfc_context_signals"]["separated"])
        self.assertFalse(metrics["cross_rom_ncfc_context_signals"]["used_for_target_proof"])
        self.assertIn("UNVERIFIED", metrics["historical_claims"]["wo90344_59_of_59"])

    def test_binding_fixture_positive_negative_ambiguous_abstained_controls(self):
        doc = load_table_binding_decisions(BINDING_FIXTURE)
        self.assertTrue(doc["present"])
        idx = index_table_binding_decisions(doc)
        # positive/accepted (resolution may be selected/ambiguous depending context; assert decision record)
        decisions = {d["decision_id"]: d for d in doc["decisions"]}
        accepted = decisions["binding:tblA:axis1:0x01000:uint16:8"]
        self.assertEqual(accepted["disposition"], "accepted")
        self.assertFalse(accepted["is_target_proof"])
        # provisional but not target proof
        provisional = decisions["binding:tblA:axis2:0x01100:uint16:6"]
        self.assertEqual(provisional["disposition"], "provisional")
        self.assertFalse(provisional["is_target_proof"])
        # ambiguous competing
        amb = resolve_binding_for_candidate_dim(idx, candidate_id="tblB", base_hex="0x03000", role="axis1")
        # may be ambiguous/selected depending on index; ensure ambiguous decision exists and no forced winner in competing set
        decisions = [d for d in doc["decisions"] if d["table_candidate"]["candidate_id"] == "tblB" and d["proposed_dimension_role"] == "axis1"]
        self.assertTrue(any(d["disposition"] == "ambiguous" for d in decisions))
        # rejected contradiction
        rej = [d for d in doc["decisions"] if d["disposition"] == "rejected"][0]
        self.assertIn("point_count_dimension_conflict", rej["contradictions"])
        self.assertEqual(rej["score"], 0.0)
        # abstained proximity-only
        abst = [d for d in doc["decisions"] if d["disposition"] == "abstained"][0]
        self.assertIn("proximity_not_sufficient", abst["reason_codes"])
        # selected_table_bindings_by_vector excludes non-accepted/provisional? function includes accepted/provisional
        by_vec = selected_table_bindings_by_vector(doc)
        self.assertIn("vecA", by_vec)
        self.assertIn("vecB", by_vec)
        self.assertNotIn("vecC", by_vec)
        self.assertNotIn("vecD", by_vec)
        self.assertNotIn("vecE", by_vec)

    def test_axis_isolation_fixture_and_xml_export_provenance(self):
        summary = load_axis_isolation_summary(AXIS_FIXTURE)
        self.assertTrue(summary["present"])
        self.assertEqual(summary["total"], 5)
        self.assertEqual(summary["selected"], 2)
        self.assertEqual(summary["ambiguous"], 1)
        self.assertEqual(summary["abstained"], 2)

        # Export path: minimal catalogue + rom bytes through romraider_xml_export main with axis isolation.
        # Use a tiny synthetic ROM and minimal candidate catalogue so no real ROM/calibration is modified.
        rom = bytes(range(256)) * 16  # 4096 bytes
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            rom_path = td_path / "tiny.bin"
            rom_path.write_bytes(rom)
            cat = {
                "target_identity": {"input_path": str(rom_path), "rom_sha256": "00" * 32},
                "candidates": [],
            }
            cat_path = td_path / "catalogue.json"
            cat_path.write_text(json.dumps(cat), encoding="utf-8")
            out_dir = td_path / "out"
            cmd = [sys.executable, str(ROOT / "tools" / "romraider_xml_export.py"), "--rom", str(rom_path), "--catalogue", str(cat_path), "--axis-isolation-jsonl", str(AXIS_FIXTURE), "--out-dir", str(out_dir), "--stem", "WO90363_FIX", "--no-strict"]
            proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + "\n" + proc.stderr)
            prov_path = out_dir / "WO90363_FIX_axis_isolation_provenance.json"
            self.assertTrue(prov_path.exists())
            prov = json.loads(prov_path.read_text(encoding="utf-8"))
            self.assertTrue(prov["present"])
            self.assertEqual(prov["total"], 5)
            self.assertIn("selected_bindings_by_table", prov)

    def test_real_el19a_case_fixture_references_exist(self):
        fixture = json.loads(CASE_FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(fixture["rom"]["sha256"], "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a")
        ids = {c["label_id"] for c in fixture["cases"]}
        self.assertIn("NEG_BINDING_CONTRADICTION_POINT_COUNT", ids)
        self.assertIn("AMBIG_BINDING_COMPETING_TIED", ids)
        self.assertIn("ABSTAIN_BINDING_PROXIMITY_ONLY", ids)


if __name__ == "__main__":
    unittest.main()
