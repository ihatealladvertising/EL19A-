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
        self.assertIn("el19a_expected_positive_benchmark", audit["partitions"])
        self.assertTrue(audit["partitions"]["el19a_expected_positive_benchmark"]["present"])
        self.assertNotIn(
            "EL91A_expected_positive_package",
            {row.get("partition") for row in audit["skipped_or_deferred_sources"]},
        )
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

    def test_exploratory_auto_define_wires_ncfc_sidecar_and_hypotheses(self):
        import json
        import tempfile
        import xml.etree.ElementTree as ET
        from tools.auto_define_rom import auto_define_rom
        from lib.romtool.nissan_kb import NISSAN_KB_SCHEMA

        rom = bytearray([0xFF] * 0x4000)
        # 8x1 uint8 curve with 1D transposed donor motif (1x8 in NCFC)
        tuned_vals = [25, 45, 65, 85, 105, 125, 145, 165]
        rom[0x120:0x128] = bytes(tuned_vals)
        donor_vals = [10, 20, 30, 40, 50, 60, 70, 80]
        vpat = compute_value_pattern_fingerprint(donor_vals)
        donor_sha = hashlib.sha256(bytes(donor_vals)).hexdigest()

        ncfc_idx = {
            "schema": NCFC_SCHEMA,
            "deterministic_id": "synthetic_ncfc_id",
            "em43a_quarantine": {"enforced": True, "em43a_contamination_blocked": True, "blocked_row_count": 742},
            "partitions": {
                "template_library": {
                    "by_payload_sha": {}, "by_geometry": {},
                    "expected_families_by_cohort": {"SH7058": ["Transposed Spark Vector"]},
                    "axis_templates": [], "family_profile_count": 1,
                },
                "full_geometry": {"by_payload_sha": {}, "geometry_observation_counts": {}},
                "xml_crosswalk": {"by_payload_sha": {}, "by_addr": {}},
                "mr18_mr20_cfg": {"by_addr": {}},
                "el19a_leads": {"by_addr": {}, "by_payload_sha": {}},
                "donor_value_motifs": [{
                    "table_name": "Transposed Spark Vector",
                    "processor_profile": "SH7058",
                    "aspiration_class": "na",
                    "dim1": 1, "dim2": 8, "element_type": "uint8",
                    "payload_sha256": donor_sha,
                    "source_rom_shas": ["33" * 32],
                    "source_rom_sha256": "33" * 32,
                    "curve_16": vpat["curve_16"],
                }],
            },
        }
        # Test direct 1x8 <-> 8x1 near-match rule + auto_define_rom exploratory output contract
        direct_rep = match_target_to_ncfc(
            ncfc_idx,
            [{"address": 0x120, "dim1": 8, "dim2": 1, "element_type": "uint8", "role": "ROOT"}],
            rom_bytes=bytes(rom),
            target_processor="SH7058",
        )
        self.assertEqual(direct_rep["summary"]["near_pattern_matches"], 1)
        self.assertTrue(direct_rep["matches"][0]["near_motif_hits"][0]["transposed_1d_layout"])

        kb = {"schema": NISSAN_KB_SCHEMA, "axis_vectors": {}, "exemplar_functions": [], "tables": []}
        with tempfile.TemporaryDirectory() as tmp:
            rom_p = Path(tmp) / "blank_ctrl.bin"
            rom_p.write_bytes(bytes(rom))
            res = auto_define_rom(
                rom_p,
                out_dir=Path(tmp) / "out_exp",
                kb=kb,
                include_scalars=False,
                flow_mode="bounded",
                output_type="exploratory",
                ncfc_index=ncfc_idx,
            )
            self.assertTrue(res["validation"]["valid"])
            self.assertFalse(res["tuning_allowed"])
            self.assertIsNotNone(res["outputs"]["ncfc_matches_path"])
            self.assertTrue(Path(res["outputs"]["ncfc_matches_path"]).is_file())
            self.assertEqual(res["ncfc"]["ncfc_deterministic_id"], "synthetic_ncfc_id")
            self.assertTrue(res["ncfc"]["expected_set_accounting"]["em43a_excluded_from_expected_set"])
            self.assertFalse(res["ncfc"]["is_target_proof"])
            xml_text = Path(res["outputs"]["xml_path"]).read_text(encoding="utf-8")
            self.assertIsNotNone(ET.fromstring(xml_text))

    def test_crosswalk_prefers_compressed_gz_dedups_and_quarantines_em43a(self):
        import gzip
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            fam = troot / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
            fam.mkdir(parents=True)

            # Write subset .tsv with a stale marker table
            tsv_path = fam / "nissan_xml_table_payload_crosswalk.tsv"
            tsv_header = (
                "crosswalk_id\ttable_name\ttable_category\ttable_type\txml_doc_id\t"
                "storageaddress_hex\tsizex\tsizey\telement_type\tidentity_link_status\t"
                "counterpart_target_role\tpayload_sha256\tcounterpart_payload_sha256\t"
                "linked_decoded_rom_sha256\tcounterpart_decoded_rom_sha256\tlinked_fid\n"
            )
            tsv_path.write_text(
                tsv_header
                + "sub_1\tSubset_Only_Table\tFuel\t2D\tdoc0\t0x01000\t4\t1\tuint16\tEXACT\tROOT\t"
                + ("aa" * 32)
                + "\t\t"
                + ("11" * 32)
                + "\t\t1ABC\n",
                encoding="utf-8",
            )

            # Write full .tsv.gz with duplicate donor row, EM43A row, and target self-only row
            gz_path = fam / "nissan_xml_table_payload_crosswalk.tsv.gz"
            donor_sha = "bb" * 32
            self_sha = "cc" * 32
            donor_psha = "dd" * 32
            self_psha = "ee" * 32
            em43a_psha = "99" * 32
            gz_rows = [
                f"gz_1\tGZ_Full_Spark_Map\tIgnition\t3D\tdoc1\t0x02000\t8\t8\tuint8\tEXACT_FID_LINKED\tROOT\t{donor_psha}\t\t{donor_sha}\t\t8CMCKRN5\n",
                f"gz_2\tGZ_Full_Spark_Map\tIgnition\t3D\tdoc1\t0x02000\t8\t8\tuint8\tEXACT_FID_LINKED\tROOT\t{donor_psha}\t\t{donor_sha}\t\t8CMCKRN5\n",
                f"gz_3\tSelf_Only_Map\tFuel\t2D\tdoc2\t0x03000\t4\t1\tuint16\tEXACT_FID_LINKED\tROOT\t{self_psha}\t\t{self_sha}\t\tTARGET1\n",
                f"gz_4\tEM43A_Leak_Map\tMirror\t2D\tdoc3\t0xC0000\t4\t1\tuint16\tEXACT\tROOT\t{em43a_psha}\t\t{EM43A_UPREV_ROM_SHA256}\t\t{EM43A_UPREV_FID}\n",
            ]
            with gzip.open(gz_path, "wt", encoding="utf-8") as fh:
                fh.write(tsv_header)
                for line in gz_rows:
                    fh.write(line)

            audit = audit_ncfc_sources(troot)
            xw_audit = audit["partitions"]["xml_payload_crosswalk"]
            self.assertEqual(xw_audit["source_variant"], "full_gz")
            self.assertEqual(xw_audit["row_count"], 4)

            idx = build_ncfc_unified_index(troot, load_full_geometry=False)
            self.assertEqual(idx["em43a_quarantine"]["blocked_row_count"], 1)
            xw_by_p = idx["partitions"]["xml_crosswalk"]["by_payload_sha"]
            self.assertNotIn("aa" * 32, xw_by_p)
            self.assertNotIn(em43a_psha, xw_by_p)
            self.assertEqual(len(xw_by_p[donor_psha]), 1)
            self.assertEqual(xw_by_p[donor_psha][0]["table_name"], "GZ_Full_Spark_Map")
            self.assertEqual(xw_by_p[donor_psha][0]["observation_count"], 2)

            rep = match_target_to_ncfc(
                idx,
                [
                    {"address": 0x2000, "dim1": 8, "dim2": 8, "element_type": "uint8", "payload_sha256": donor_psha},
                    {"address": 0x3000, "dim1": 4, "dim2": 1, "element_type": "uint16", "payload_sha256": self_psha},
                ],
                target_rom_sha256=self_sha,
            )
            self.assertGreaterEqual(rep["matches"][0]["xml_crosswalk_hit_count"], 1)
            self.assertEqual(rep["matches"][1]["xml_crosswalk_hit_count"], 0)
            self.assertFalse(rep["is_target_proof"])

    def test_discover_ncfc_corpus_placements_and_expected_catalog_coverage(self):
        from lib.romtool.ncfc_corpus import (
            NCFC_SCHEMA,
            discover_ncfc_corpus_placements,
            summarize_expected_catalog_coverage,
        )

        rom = bytearray(b"\xFF" * 0x12000)
        # Route 1 payload (8x1 uint8) + Route 2 sibling in target ROM
        route1_bytes = bytes([10, 20, 30, 40, 50, 60, 70, 80])
        rom[0x09000:0x09008] = route1_bytes
        rom[0x09100:0x09108] = route1_bytes
        route1_sha = hashlib.sha256(route1_bytes).hexdigest()

        # Route 1 EM43A-only donor payload (must NOT be used!)
        em43a_only = bytes([11, 22, 33, 44, 55, 66, 77, 88])
        rom[0x09200:0x09208] = em43a_only
        em43a_only_sha = hashlib.sha256(em43a_only).hexdigest()

        # Route 3 unhelpered_array bounded by next fence at 0x09304
        rom[0x09300:0x09304] = bytes([0x12, 0x18, 0x22, 0x30])
        rom[0x09304:0x09308] = bytes([0x01, 0x02, 0x03, 0x04])

        # Route 4 target-verified lead at an existing explicit axis address
        lead_bytes = bytes([1, 3, 5, 7])
        rom[0x09400:0x09404] = lead_bytes
        lead_sha = hashlib.sha256(lead_bytes).hexdigest()

        idx = {
            "schema": NCFC_SCHEMA,
            "deterministic_id": "test_disc_v1",
            "partitions": {
                "template_library": {
                    "by_payload_sha": {
                        route1_sha: [{"family_key": "TestTbl", "dim1": 8, "dim2": 1, "element_type": "uint8", "source_rom_shas": ["11" * 32]}],
                        em43a_only_sha: [{"family_key": "BlockedEM43A", "dim1": 8, "dim2": 1, "element_type": "uint8", "source_rom_shas": [EM43A_UPREV_ROM_SHA256]}],
                    },
                },
                "full_geometry": {"by_payload_sha": {}},
                "xml_crosswalk": {"by_payload_sha": {}, "by_addr": {}},
                "el19a_leads": {"by_addr": {"0x09400": {"payload_sha256": lead_sha, "role": "ROOT"}}},
            },
        }
        disc = discover_ncfc_corpus_placements(
            idx,
            bytes(rom),
            existing_addrs=[0x09304],
            existing_axis_addrs=[0x09400],
            scalar_candidates=[
                {"address": 0x09000, "usage_class": "scalar_compare", "deref_widths": ["uint8"], "ref_pcs": [0x20000]},
                {"address": 0x09200, "usage_class": "scalar_compare", "deref_widths": ["uint8"], "ref_pcs": [0x20010]},
                {"address": 0x09300, "usage_class": "unhelpered_array", "deref_widths": ["uint8_array"], "ref_pcs": [0x20020]},
            ],
        )
        by_addr = {c["base_hex"]: c for c in disc["candidates"]}
        self.assertEqual(by_addr["0x09000"]["discovery_class"], "NCFC_CORPUS_EXACT_PAYLOAD")
        self.assertEqual(by_addr["0x09100"]["discovery_class"], "NCFC_CORPUS_PAYLOAD_SIBLING")
        self.assertNotIn("0x09200", by_addr)
        self.assertEqual(by_addr["0x09300"]["discovery_class"], "DIRECT_UNHELPERED_ARRAY")
        self.assertEqual(by_addr["0x09300"]["geometry_variants"][0]["dim1"], 4)
        self.assertEqual(by_addr["0x09400"]["discovery_class"], "NCFC_CORROBORATED_LEAD")
        self.assertFalse(disc["is_target_proof"])

        cov = summarize_expected_catalog_coverage(
            {
                "source_rom_sha256": hashlib.sha256(bytes(rom)).hexdigest(),
                "signatures": [
                    {"address": "0x09000", "axes": [{"address": "0x09400"}]},
                    {"address": "0x09999", "axes": [{"address": "0x09AAA"}]},
                ],
            },
            target_rom_sha256=hashlib.sha256(bytes(rom)).hexdigest(),
            matched_addrs=list(by_addr),
            matched_axis_addrs=["0x09400"],
        )
        self.assertEqual(cov["expected_root_count"], 2)
        self.assertEqual(cov["found_root_count"], 1)
        self.assertEqual(cov["missing_root_addresses_sample"], ["0x09999"])
        self.assertEqual(cov["expected_axis_count"], 2)
        self.assertEqual(cov["found_axis_count"], 1)
        self.assertEqual(cov["missing_axis_addresses_sample"], ["0x09AAA"])
        self.assertFalse(cov["is_target_proof"])


if __name__ == "__main__":
    unittest.main()
