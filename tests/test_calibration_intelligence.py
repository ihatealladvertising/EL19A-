import tempfile
import unittest
from pathlib import Path

from lib.romtool.calibration_intelligence import (
    DIMENSIONS,
    _candidate_id,
    _instance_from_endpoint,
    _xml_link,
    build_pilot_bundle,
    write_pilot_outputs,
)


class CalibrationIntelligencePilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]

    def test_instance_id_ignores_observation_provenance_but_changes_with_address(self):
        row = {
            "image_id": "ROMIMG:abc123",
            "rom_sha256": "a" * 64,
            "address_hex": "0x1000",
            "extent_bytes": "16",
            "element_type": "uint8",
            "dim1": "16",
            "dim2": "1",
            "payload_sha256": "b" * 64,
            "observation_id": "tblobs:first",
            "source_file": "archive-a.zip",
        }
        first = _instance_from_endpoint(row)
        changed_provenance = dict(row, observation_id="tblobs:second", source_file="archive-b.zip")
        second = _instance_from_endpoint(changed_provenance)
        moved = dict(row, address_hex="0x2000")
        third = _instance_from_endpoint(moved)
        self.assertEqual(first["instance_id"], second["instance_id"])
        self.assertNotEqual(first["instance_id"], third["instance_id"])
        self.assertEqual(first["source_observation_ids"], ["tblobs:first"])
        self.assertEqual(first["storage_address_domain"], "unknown")
        self.assertEqual(first["resolution_status"], "unresolved")

    def test_symmetric_candidate_id_is_order_independent(self):
        self.assertEqual(
            _candidate_id("calinst:a", "calinst:b", "exact_payload_and_geometry", "symmetric"),
            _candidate_id("calinst:b", "calinst:a", "exact_payload_and_geometry", "symmetric"),
        )
        self.assertNotEqual(
            _candidate_id("calinst:a", "calinst:b", "exact_payload_and_geometry", "directional"),
            _candidate_id("calinst:b", "calinst:a", "exact_payload_and_geometry", "directional"),
        )

    def test_xml_link_preserves_independence_class_and_source_provenance(self):
        for index, independence in enumerate(("independent", "near_duplicate", "inherited_xml", "copied_a2l", "unknown")):
            link = _xml_link({
                "xml_source_sha256": ("%x" % (index + 1)) * 64,
                "xml_independence_class": independence,
                "xml_independence_tags": "fixture classification",
                "xml_doc_id": "xml:fixture-{}".format(index),
                "xml_source_path": "fixture-{}.xml".format(index),
            })
            self.assertEqual(link["source_independence"], independence)
            self.assertEqual(link["independence_reason"], "fixture classification")
            self.assertEqual(link["source_record_id"], "xml:fixture-{}".format(index))
            self.assertEqual(link["source_path"], "fixture-{}.xml".format(index))

    def test_pinned_wo90015_pilot_preserves_denominators_and_nonclaims(self):
        pilot = build_pilot_bundle(self.root)
        bundle = pilot["bundle"]
        summary = pilot["summary"]
        self.assertEqual(summary["pair_source_rows"], 1471)
        self.assertEqual(summary["distinct_observation_endpoints"], 1091)
        self.assertEqual(summary["xml_declaration_links"], 9517)
        self.assertEqual(summary["rom_image_count"], 7)
        self.assertEqual(summary["axis_storage_descriptor_observations"], 577)
        self.assertEqual(summary["raw_axis_payload_bytes_available"], 0)
        self.assertEqual(summary["decoded_axis_value_observations"], 0)
        self.assertEqual(summary["axis_placement_observations"], 0)
        self.assertEqual(summary["calibration_semantics_promoted_rows"], 0)
        self.assertEqual(summary["xml_target_proof_true_rows"], 0)
        self.assertEqual(bundle["base_schema"], "spec:sh705x-datamodel-v1.0.0")
        self.assertEqual(bundle["extension_schema"], "sh705x-calibration-intelligence-v1.1.0")
        self.assertEqual(len(bundle["source_pins"]), 4)
        self.assertTrue(all(p["expected_git_blob_sha1"] == p["observed_git_blob_sha1"] for p in bundle["source_pins"]))
        self.assertEqual(bundle["calibration_concepts"], [])
        self.assertEqual(bundle["calibration_lineage_edges"], [])
        self.assertEqual(bundle["calibration_change_events"], [])
        self.assertTrue(all(not c["semantic_equivalence_asserted"] for c in bundle["recognition_candidates"]))
        self.assertTrue(all(not c["is_target_proof"] and c["status"] == "unresolved" for c in bundle["recognition_candidates"]))
        self.assertTrue(all(c["comparison_orientation"] == "symmetric" for c in bundle["recognition_candidates"]))
        self.assertTrue(all(c["role_a"] == "peer" and c["role_b"] == "peer" for c in bundle["recognition_candidates"]))
        for candidate in bundle["recognition_candidates"]:
            self.assertEqual(set(candidate["evidence_dimensions"]), set(DIMENSIONS))
            for dimension in candidate["evidence_dimensions"].values():
                if dimension["unavailable"]:
                    self.assertTrue(dimension["unavailable_reason"])
        donor_classes = {
            link["source_independence"]
            for candidate in bundle["recognition_candidates"]
            for link in candidate["evidence_dimensions"]["donor_metadata"]["support"]
        }
        self.assertTrue({"independent", "near_duplicate", "copied_a2l", "inherited_xml"}.issubset(donor_classes))
        self.assertEqual(pilot["graph"]["manifest"]["unavailable_source_count"], 0)
        self.assertEqual(pilot["graph"]["manifest"]["unmatched_reference_count"], 0)

    def test_pilot_outputs_are_deterministic_and_hash_pinned(self):
        pilot = build_pilot_bundle(self.root)
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first = write_pilot_outputs(pilot, first_dir)
            second = write_pilot_outputs(pilot, second_dir)
            self.assertEqual(first["manifest"]["deterministic_id"], second["manifest"]["deterministic_id"])
            self.assertEqual(first["manifest"]["outputs"], second["manifest"]["outputs"])
            for name, details in first["manifest"]["outputs"].items():
                path = Path(first_dir) / name
                if name.startswith("graph/"):
                    path = Path(first_dir) / name
                payload = path.read_bytes()
                import hashlib
                self.assertEqual(len(payload), details["bytes"])
                self.assertEqual(hashlib.sha256(payload).hexdigest(), details["sha256"])
            manifest = Path(first_dir) / "pilot_manifest.json"
            self.assertTrue(manifest.is_file())


if __name__ == "__main__":
    unittest.main()
