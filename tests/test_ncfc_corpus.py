import hashlib
import struct
import unittest
from pathlib import Path

from lib.romtool.ncfc_corpus import (
    EM43A_UPREV_FID,
    EM43A_UPREV_ROM_SHA256,
    NCFC_MATCH_REPORT_SCHEMA,
    NCFC_SCHEMA,
    NCFC_SOURCE_AUDIT_SCHEMA,
    audit_ncfc_sources,
    build_ncfc_unified_index,
    compute_value_pattern_fingerprint,
    filter_ncfc_donor_records,
    match_axis_isolation_to_ncfc,
    match_target_to_ncfc,
)
from tools.build_ncfc_corpus import load_v22_inventory_candidates


class NcfcCorpusBridgeTests(unittest.TestCase):
    def test_exact_payload_and_count_matches_are_non_promoting(self):
        records = [
            {
                "raw_vector": {"payload_sha256": "deadbeef", "count": 16},
                "cross_rom_identity": {"cluster_id": None, "correspondence_matches": []},
                "confidence": {
                    "vector_existence": 0.99,
                    "breakpoint_likelihood": 0.90,
                    "table_binding": 0.85,
                    "semantic_meaning": 0.15,
                },
            },
            {
                "raw_vector": {"payload_sha256": "nomatch", "count": 8},
                "cross_rom_identity": {"cluster_id": None, "correspondence_matches": []},
                "confidence": {
                    "vector_existence": 0.99,
                    "breakpoint_likelihood": 0.80,
                    "table_binding": 0.50,
                    "semantic_meaning": 0.15,
                },
            },
        ]
        templates = [
            {
                "template_id": "ncfc:rpm_16",
                "payload_sha256": "DEADBEEF",
                "count": 16,
                "distinct_image_count": 12,
            },
            {
                "template_id": "ncfc:load_8",
                "payload_sha256": "other",
                "count": 8,
                "distinct_image_count": 5,
            },
        ]

        out = match_axis_isolation_to_ncfc(records, static_axis_templates=templates)
        self.assertEqual(len(out), 2)

        m0 = out[0]["cross_rom_identity"]["ncfc_matches"][0]
        self.assertEqual(m0["match_layer"], "exact_payload")
        self.assertFalse(m0["is_target_proof"])
        self.assertFalse(m0["semantic_equivalence_asserted"])
        self.assertEqual(out[0]["confidence"]["semantic_meaning"], 0.4)
        self.assertEqual(out[0]["confidence"]["table_binding"], 0.85)

        m1 = out[1]["cross_rom_identity"]["ncfc_matches"][0]
        self.assertEqual(m1["match_layer"], "geometry_count_only")
        self.assertFalse(m1["is_target_proof"])
        self.assertEqual(out[1]["confidence"]["semantic_meaning"], 0.25)

    def test_em43a_quarantine_blocks_mirror_contamination(self):
        rows = [
            {"rom_sha256": EM43A_UPREV_ROM_SHA256, "table_name": "ShouldBeBlocked"},
            {"fid": EM43A_UPREV_FID, "table_name": "ShouldBeBlockedFid"},
            {"source_path": "EVIDENCE/EM43A_uprev.bin", "address_space": "uprev_mirror_page"},
            {"rom_sha256": "11" * 32, "fid": "8CMCKRN5", "table_name": "ValidDonor"},
        ]
        clean, blocked = filter_ncfc_donor_records(rows)
        self.assertEqual(blocked, 3)
        self.assertEqual(len(clean), 1)
        self.assertEqual(clean[0]["table_name"], "ValidDonor")

    def test_near_match_reads_only_target_bytes_and_excludes_self_sha(self):
        # Build synthetic ROM with a linearly increasing 8x1 uint8 curve [10..80] at 0x100
        # and a scaled/shifted tuned variant [25..165] at 0x120 (changed payload SHA!)
        rom = bytearray(0x200)
        stock_vals = [10, 20, 30, 40, 50, 60, 70, 80]
        tuned_vals = [25, 45, 65, 85, 105, 125, 145, 165]
        rom[0x100:0x108] = bytes(stock_vals)
        rom[0x120:0x128] = bytes(tuned_vals)
        target_sha = hashlib.sha256(rom).hexdigest()

        stock_sha = hashlib.sha256(bytes(stock_vals)).hexdigest()
        tuned_sha = hashlib.sha256(bytes(tuned_vals)).hexdigest()
        vpat_stock = compute_value_pattern_fingerprint(stock_vals)

        synthetic_index = {
            "schema": NCFC_SCHEMA,
            "em43a_quarantine": {"enforced": True, "em43a_contamination_blocked": True},
            "partitions": {
                "template_library": {
                    "by_payload_sha": {
                        stock_sha: [
                            {
                                "table_name": "Synthetic Spark Surface",
                                "table_category": "Ignition",
                                "dim1": 8,
                                "dim2": 1,
                                "element_type": "uint8",
                                "processor_profiles": ["SH7058"],
                                # Self-hit + one genuine donor -> distinct donor count must be 1, not 2
                                "source_rom_shas": [target_sha, "22" * 32],
                            }
                        ]
                    },
                    "by_geometry": {},
                    "expected_families_by_cohort": {"SH7058": ["Synthetic Spark Surface", "Missing Family X"]},
                    "axis_templates": [],
                },
                "full_geometry": {"by_payload_sha": {}, "geometry_observation_counts": {}},
                "xml_crosswalk": {"by_payload_sha": {}, "by_addr": {}},
                "mr18_mr20_cfg": {"by_addr": {}},
                "el19a_leads": {"by_addr": {}, "by_payload_sha": {}},
                "donor_value_motifs": [
                    {
                        "table_name": "Synthetic Spark Surface",
                        "processor_profile": "SH7058",
                        "dim1": 8,
                        "dim2": 1,
                        "element_type": "uint8",
                        "payload_sha256": stock_sha,
                        "source_rom_sha256": "22" * 32,
                        "curve_16": vpat_stock["curve_16"],
                    }
                ],
            },
        }
        cands = [
            {"address": 0x100, "dim1": 8, "dim2": 1, "element_type": "uint8", "role": "ROOT"},
            {"address": 0x120, "dim1": 8, "dim2": 1, "element_type": "uint8", "role": "ROOT"},
            {"address": 0x180, "dim1": 4, "dim2": 1, "element_type": "uint16", "role": "ROOT"},
        ]
        rep = match_target_to_ncfc(
            synthetic_index, cands, rom_bytes=bytes(rom), target_rom_sha256=target_sha, target_processor="SH7058",
        )
        self.assertEqual(rep["schema"], NCFC_MATCH_REPORT_SCHEMA)
        self.assertFalse(rep["is_target_proof"])
        self.assertFalse(rep["semantic_equivalence_asserted"])
        self.assertFalse(rep["transfer_applied"])

        m_exact, m_tuned, m_local = rep["matches"]
        # Exact hit excludes target_sha -> 1 distinct donor image
        self.assertEqual(m_exact["match_class"], "EXACT_PAYLOAD_AND_GEOMETRY")
        self.assertEqual(m_exact["template_exact_hits"][0]["distinct_donor_images"], 1)
        self.assertEqual(m_exact["target_decoded_values_sample"], stock_vals)

        # Tuned variant has DIFFERENT SHA, yet matches value-pattern near-match while preserving target bytes!
        self.assertEqual(m_tuned["target_payload_sha256"], tuned_sha)
        self.assertEqual(m_tuned["match_class"], "SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN")
        self.assertEqual(m_tuned["target_decoded_values_sample"], tuned_vals)
        self.assertTrue(m_tuned["near_motif_hits"][0]["payload_changed"])
        self.assertGreaterEqual(m_tuned["near_motif_hits"][0]["pearson_r"], 0.99)

        # Unmatched negative control stays TARGET_LOCAL_ONLY
        self.assertEqual(m_local["match_class"], "TARGET_LOCAL_ONLY")
        self.assertEqual(rep["expected_set_accounting"]["expected_family_count"], 2)
        self.assertEqual(rep["expected_set_accounting"]["missing_expected_families_sample"], ["Missing Family X"])

    def test_repo_ncfc_audit_and_el19a_index(self):
        root = Path(__file__).resolve().parents[1]
        tpl_manifest = root / "EVIDENCE/NISSAN_TEMPLATE_LIBRARY_V0_1/output/nissan_template_library_manifest_v0_1.json"
        if not tpl_manifest.is_file():
            self.skipTest("NCFC source artifacts not present")

        audit = audit_ncfc_sources(root)
        self.assertEqual(audit["schema"], NCFC_SOURCE_AUDIT_SCHEMA)
        self.assertFalse(audit["denominators_collapsed"])
        self.assertTrue(audit["em43a_quarantine_rule"]["enforced"])
        self.assertIn("frozen_calibration_snapshot", audit["partitions"])
        self.assertIn("live_full_geometry_export", audit["partitions"])
        self.assertEqual(audit["partitions"]["frozen_calibration_snapshot"]["unique_image_count"], 541)
        self.assertEqual(audit["partitions"]["live_full_geometry_export"]["unique_image_count"], 543)

        idx = build_ncfc_unified_index(root)
        self.assertEqual(idx["schema"], NCFC_SCHEMA)
        self.assertTrue(idx["em43a_quarantine"]["em43a_contamination_blocked"])
        # Live repo corpus contains EM43A entries; verify they are actively quarantined and never indexed
        self.assertGreater(idx["em43a_quarantine"]["blocked_row_count"], 0)
        for pdata in idx["partitions"]["full_geometry"]["by_payload_sha"].values():
            self.assertNotIn(EM43A_UPREV_ROM_SHA256, pdata.get("rom_shas") or [])
        for entries in idx["partitions"]["template_library"]["by_payload_sha"].values():
            for entry in entries:
                self.assertNotIn(EM43A_UPREV_ROM_SHA256, entry.get("source_rom_shas") or [])

        rom_path = root / "VERSA f501.bin"
        inv_path = root / "EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv"
        if rom_path.is_file() and inv_path.is_file():
            cands = load_v22_inventory_candidates(inv_path)
            rep = match_target_to_ncfc(idx, cands, rom_bytes=rom_path.read_bytes(), target_processor="SH7058", target_fid="8CMCKRN5")
            self.assertEqual(rep["summary"]["total_target_candidates"], len(cands))
            self.assertGreater(rep["summary"]["exact_payload_matches"], 250)
            self.assertGreater(rep["expected_set_accounting"]["expected_family_count"], 50)
            self.assertEqual(rep["expected_set_accounting"]["total_template_family_count"], 782)


if __name__ == "__main__":
    unittest.main()
