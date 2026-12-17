import hashlib
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from lib.romtool.blue_sky import write_blue_sky_bundle


class ReaderSampleBlueSkyIntegrationTests(unittest.TestCase):
    def _fixture(self):
        rom = bytearray([0xEE]) * 0x2000
        sample = bytes.fromhex("123456789abcdef0")
        for address in (0x100, 0x500):
            rom[address:address + len(sample)] = sample
        direct = {
            "schema": "sh705x-alias-reader-candidate-discovery-v1",
            "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
            "configuration": {"enabled": True, "eligible_address_space": "file_offset"},
            "summary": {"formed_scalar_candidate_count": 0, "formed_vector_root_count": 1, "formed_candidate_count": 0},
            "candidates": [],
            "roots": [{
                "root_id": "sparse-root:100", "base": 0x100,
                "address_space": "file_offset",
                "root_status": "sparse_reader_root_lower_bound_only",
                "element_width_bytes": 2, "element_type_hypothesis": "int16",
                "observed_offsets": [0, 6, 8, 14], "minimum_observed_span_bytes": 16,
                "reader_sites": ["0x310", "0x320"], "reader_site_count": 2,
                "observation_count": 5,
            }],
            "rejected": [], "is_target_proof": False,
        }
        catalogue = {
            "candidates": [], "observations": [], "scalar_candidates": [],
            "direct_reader_candidates": [], "direct_reader_observations": [],
        }
        return bytes(rom), catalogue, direct

    def _run(self, rom, catalogue, direct, tmp, options=None):
        with patch("lib.romtool.blue_sky.discover_alias_reader_candidates", return_value=direct):
            return write_blue_sky_bundle(
                Path(tmp), "reader_sample", catalogue,
                {"tables": [], "axis_vectors": []},
                rom, {"fid": "TEST", "fid_cpu": "SH7058"},
                calibration_anchors=[],
                payload_duplicate_options={"enabled": False},
                direct_reader_candidate_options={"enabled": True},
                reader_sample_candidate_options=options,
                strict=True,
            )

    def test_disabled_provider_adds_no_reader_sample_candidates(self):
        rom, catalogue, direct = self._fixture()
        with tempfile.TemporaryDirectory() as tmp:
            result = self._run(rom, catalogue, direct, tmp)
            report = json.loads(Path(result["hypotheses_path"]).read_text())
            self.assertEqual(report["summary"]["reader_sample_candidate_count"], 0)
            self.assertEqual(report["summary"]["xml_table_count"], 0)
            self.assertFalse(report["reader_sample_occurrence_discovery"]["configuration"]["enabled"])

    def test_minimum_span_occurrences_emit_raw_provisional_tables(self):
        rom, catalogue, direct = self._fixture()
        with tempfile.TemporaryDirectory() as tmp:
            result = self._run(
                rom, catalogue, direct, tmp,
                {"enabled": True, "include_minimum_span_roots": True,
                 "include_scalar_occurrences": False, "max_occurrences_per_pattern": 32},
            )
            report = json.loads(Path(result["hypotheses_path"]).read_text())
            xml_root = ET.parse(result["xml_path"]).getroot()
            tables = xml_root.findall("./rom/table")
            self.assertEqual(report["summary"]["reader_sample_candidate_count"], 2)
            self.assertEqual(report["summary"]["xml_table_count"], 2)
            self.assertEqual({row.attrib["storageaddress"] for row in tables}, {"0x000100", "0x000500"})
            rows = [row for row in report["candidates"] if row.get("candidate_kind") == "reader_sample_occurrence_candidate"]
            self.assertEqual(len(rows), 2)
            for row in rows:
                self.assertFalse(row["is_target_proof"])
                self.assertFalse(row["semantic_equivalence_asserted"])
                self.assertFalse(row["complete_object_extent_proven"])
                self.assertEqual(row["extent_status"], "minimum_observed_access_span_only")
                self.assertFalse(row["discovery_evidence"]["axes_transferred"])
                self.assertFalse(row["discovery_evidence"]["anchors_used"])
            self.assertFalse(report["reader_sample_occurrence_discovery"]["configuration"]["known_good_anchor_input"])
            self.assertFalse(report["calibration_trace"]["expected_positives_injected"])


if __name__ == "__main__":
    unittest.main()
