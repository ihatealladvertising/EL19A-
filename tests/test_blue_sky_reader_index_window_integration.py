import hashlib
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from lib.romtool.blue_sky import write_blue_sky_bundle


class ReaderIndexWindowBlueSkyIntegrationTests(unittest.TestCase):
    def _fixture(self):
        rom = bytearray([0xEE]) * 0x2000
        window = bytes.fromhex("8080808011223344")
        for address in (0x100, 0x500):
            rom[address:address + len(window)] = window
        rom[0x800:0x808] = b"\x80" * 8
        rom[0xA00:0xA06] = b"\x80" * 6
        window = bytes(rom[0x100:0x108])
        report = {
            "schema": "sh705x-reader-index-window-probe-v1",
            "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
            "input_contract": {
                "known_good_anchor_input": False,
                "uprev_crosswalk_input": False,
                "donor_input": False,
            },
            "alias_translation": {
                "translation_basis": "explicit_rom_ea_to_file_offset_delta",
                "file_offset": "0x000100",
                "alias_id": "integration-test-alias",
            },
            "reader_observation": {
                "reader_pc": "0x4AE64",
                "reader_instruction": "mov.b @(R0,R5),R2",
                "addressing_mode": "indexed",
                "element_width_bytes": 1,
                "base_ram_ea": "0xFFFF67A8",
            },
            "selector_code_envelope": {
                "values": [0, 1, 5, 7],
                "basis": "bounded-static-code-literals-only",
                "is_proven_runtime_index_domain": False,
                "window_is_complete_object_extent": False,
            },
            "extracted_window": {
                "start": "0x000100",
                "byte_length": len(window),
                "bytes_hex": window.hex(),
                "sha256": hashlib.sha256(window).hexdigest(),
            },
            "search_and_output_policy": {
                "evaluation_labels_used_during_extraction": False,
                "candidate_count_added": 0,
                "xml_declarations_added": 0,
            },
            "evaluation_after_extraction": None,
        }
        catalogue = {
            "candidates": [], "observations": [], "scalar_candidates": [],
            "direct_reader_candidates": [], "direct_reader_observations": [],
        }
        return bytes(rom), catalogue, report

    def _run(self, rom, catalogue, report, tmp, *, prefix=False):
        empty_direct = {
            "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
            "configuration": {"enabled": False},
            "summary": {}, "candidates": [], "roots": [], "rejected": [],
            "is_target_proof": False,
        }
        with patch("lib.romtool.blue_sky.discover_alias_reader_candidates", return_value=empty_direct):
            return write_blue_sky_bundle(
                Path(tmp), "reader_index_window", catalogue,
                {"tables": [], "axis_vectors": []},
                rom, {"fid": "TEST", "fid_cpu": "SH7058"},
                calibration_anchors=[],
                payload_duplicate_options={"enabled": False},
                direct_reader_candidate_options={"enabled": False},
                reader_sample_candidate_options={"enabled": False},
                reader_index_window_candidate_options={
                    "enabled": True,
                    "include_full_window": True,
                    "include_prefix_clusters": prefix,
                    "max_prefix_clusters": 128,
                },
                reader_index_window_report=report,
                strict=True,
            )

    def test_full_window_and_prefix_clusters_emit_raw_only_xml(self):
        rom, catalogue, report = self._fixture()
        with tempfile.TemporaryDirectory() as tmp:
            result = self._run(rom, catalogue, report, tmp, prefix=True)
            hypotheses = json.loads(Path(result["hypotheses_path"]).read_text())
            xml_root = ET.parse(result["xml_path"]).getroot()
            tables = xml_root.findall("./rom/table")
            addresses = {row.attrib["storageaddress"] for row in tables}
            self.assertEqual(addresses, {"0x000100", "0x000500", "0x000800", "0x000A00"})
            self.assertEqual(hypotheses["summary"]["reader_index_window_candidate_count"], 4)
            full = [
                row for row in hypotheses["candidates"]
                if row["candidate_kind"] == "reader_index_window_occurrence_candidate"
            ]
            prefix = [
                row for row in hypotheses["candidates"]
                if row["candidate_kind"] == "reader_index_prefix_cluster_candidate"
            ]
            self.assertEqual(len(full), 2)
            self.assertEqual(len(prefix), 2)
            self.assertTrue(all(not row["complete_object_extent_proven"] for row in full + prefix))
            self.assertTrue(all(
                not row.get("axis_links")
                and not row.get("axis1_variants")
                and not row.get("axis2_variants")
                and not row["discovery_evidence"]["axes_transferred"]
                for row in full + prefix
            ))
            trace = json.loads(Path(result["calibration_trace_path"]).read_text())
            stage_names = trace["stage_order"]
            self.assertIn("reader_index_window_occurrence_discovery", stage_names)
            self.assertTrue(trace["calibration_context"]["anchors_joined_after_discovery_only"])
            self.assertTrue(trace["calibration_context"]["known_good_addresses_are_not_candidate_rules"])


if __name__ == "__main__":
    unittest.main()
