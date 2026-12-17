from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_em43a_output_levels import LEVELS, build_comparison


class Em43aFourOutputComparisonTests(unittest.TestCase):
    def test_full_raw_backdrop_is_enabled_only_for_comparison_exploratory_level(self):
        settings = [bool(row.get("include_full_raw_backdrop", False)) for row in LEVELS]
        self.assertEqual(settings, [False, False, False, True])

    def test_comparison_records_supplemental_backdrop_without_changing_coverage_rule(self):
        level_names = ("conservative", "consensus", "full", "exploratory")
        level_results = {
            name: {
                "output_type": "exploratory" if name == "exploratory" else "definition",
                "mode": "full" if name in ("full", "exploratory") else name,
                "requested_mode": "full" if name in ("full", "exploratory") else name,
                "validation": {"valid": True, "error_count": 0, "warning_count": 0},
                "scan_summary": {},
                "match_summary": {},
                "export_summary": {},
                "outputs": {
                    "xml_path": f"{name}.xml",
                    "validation_path": f"{name}.validation.json",
                    "provenance_path": f"{name}.manifest.json",
                    "unresolved_path": f"{name}.hypotheses.json",
                },
                "hypotheses_summary": {
                    "full_definition_raw_backdrop_object_count": 2 if name == "exploratory" else 0,
                },
            }
            for name in level_names
        }
        row = {
            "address": "0X00100",
            "name": "RAW_TEST",
            "category": "Raw",
            "type": "1D",
            "storage_type": "uint8",
            "endian": "big",
            "sizex": "1",
            "sizey": "1",
            "scaling": "Raw_UBYTE",
            "axes": [],
        }
        level_objects = {name: [dict(row)] for name in level_names}
        manifest = {
            "target": {
                "path": "fixture.bin",
                "sha256": "fixture",
                "bytes": 4,
                "fid": "TEST",
                "cpu": "SH7058",
            },
            "tool_revision": "test",
            "compiled_kb": {"deterministic_id": "fixture", "sha256": "fixture"},
            "run_configuration": {
                "scan_type": "alias-aware",
                "exploratory_full_raw_backdrop": True,
            },
        }

        with tempfile.TemporaryDirectory() as tmp:
            report = build_comparison(level_results, level_objects, Path(tmp), manifest)

        self.assertTrue(report["set_relationships"]["exploratory_covers_all_definition_addresses"])
        self.assertEqual(report["set_relationships"]["exploratory_missing_definition_address_count"], 0)
        self.assertTrue(report["interpretation"]["exploratory_full_raw_backdrop_enabled"])
        self.assertEqual(report["interpretation"]["exploratory_full_raw_backdrop_object_count"], 2)


if __name__ == "__main__":
    unittest.main()
