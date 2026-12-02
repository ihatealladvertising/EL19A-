"""Synthetic tests for Stage 3's 541-image payload/identity joins; no real ROMs."""
import csv
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import el19a_stage3_crossmatch as stage3
import nissan_rom_family_index as family


def write_tsv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class Stage3FullCorpusTests(unittest.TestCase):
    def _make_inputs(self, root):
        target_sha = "a" * 64
        donor_specs = [
            ("b" * 64, "DONOR01", "CANDIDATE_FAMILY:C1"),
            ("c" * 64, "DONOR02", "CANDIDATE_FAMILY:C1"),
            ("d" * 64, "DONOR03", "CANDIDATE_FAMILY:C2"),
            ("e" * 64, "DONOR04", ""),
        ]
        psha = "f" * 64
        observations = []
        profiles = []
        all_images = [(target_sha, "8CMCKRN5", "CANDIDATE_FAMILY:C1")] + donor_specs
        for sha, fid, component in all_images:
            iid = "ROMIMG:" + sha[:16]
            profile = {
                "decoded_rom_sha256": sha,
                "fid_values": [fid],
                "cpu_tags": ["SH7058"],
                "rom_size_bytes": 1048576,
                "source_paths": [fid + ".bin"],
            }
            row = {
                "address": 0x1000,
                "end_exclusive": 0x1004,
                "byte_length": 4,
                "kind": "1D_HELPER",
                "element_type": "uint8",
                "element_width_bytes": 1,
                "byte_order": "byte",
                "dim1": 4,
                "dim2": 1,
                "axis1_storage_type": "",
                "axis2_storage_type": "",
                "payload_sha256": psha,
                "source": "synthetic",
                "source_path": fid + ".bin",
            }
            observations.append((iid, profile, row))
            profiles.append({
                "image_id": iid,
                "decoded_rom_sha256": sha,
                "profile_basis": "FULL_GEOMETRY",
                "candidate_component_id": component,
            })
        objects = root / "nissan_rom_full_geometry_table_objects.tsv.gz"
        export = family.write_full_geometry_objects(
            objects,
            observations,
            {p["image_id"]: p.get("candidate_component_id", "") for p in profiles if p.get("candidate_component_id")},
        )
        profile_tsv = root / "nissan_rom_structural_profiles.tsv"
        write_tsv(
            profile_tsv,
            ["image_id", "decoded_rom_sha256", "candidate_component_id", "profile_basis"],
            profiles,
        )
        components_tsv = root / "nissan_rom_candidate_components.tsv"
        write_tsv(
            components_tsv,
            ["candidate_component_id", "image_count", "image_ids", "status"],
            [
                {
                    "candidate_component_id": "CANDIDATE_FAMILY:C1",
                    "image_count": 3,
                    "image_ids": ";".join(["ROMIMG:" + x[0][:16] for x in all_images[:3]]),
                    "status": "SYNTHETIC",
                },
                {
                    "candidate_component_id": "CANDIDATE_FAMILY:C2",
                    "image_count": 1,
                    "image_ids": "ROMIMG:" + donor_specs[2][0][:16],
                    "status": "SYNTHETIC",
                },
            ],
        )
        register = root / "register.json"
        register.write_text(json.dumps({
            "target": {"rom_sha256": target_sha, "fid": "8CMCKRN5"},
            "records": [{
                "record_class": "TARGET_CANDIDATE",
                "address": "0x1000",
                "element_type": "uint8",
                "element_width_bytes": 1,
                "dim1": 4,
                "dim2": 1,
                "byte_length": 4,
                "payload_sha256": psha,
                "constant": "FALSE",
                "xml_release1_presence": "TRUE",
                "semantic_status": "SEMANTIC_UNRESOLVED",
                "distinct_byte_values": 4,
                "helper_kinds": "1D_HELPER",
                "call_count": 0,
                "source_specific_dispositions": "",
            }],
        }), encoding="utf-8")
        source_crosswalk = root / "address_source_crosswalk.tsv"
        write_tsv(
            source_crosswalk,
            ["source_id", "address_normalized", "raw_address", "object_name"],
            [],
        )
        xml_crosswalk = root / "nissan_xml_table_payload_crosswalk.tsv.gz"
        common = {
            "crosswalk_id": "XW:SYNTHETIC",
            "classification": "EXACT_PAYLOAD_AND_GEOMETRY_MATCH",
            "extraction_disposition": "EXTRACTED",
            "identity_link_status": "LINKED_EXACT_FID",
            "xml_doc_id": "xml:synthetic.xml#1",
            "linked_decoded_rom_sha256": donor_specs[0][0],
            "payload_match_key": psha + ":4",
            "counterpart_fid": "DONOR01",
            "counterpart_address_hex": "0x01000",
            "counterpart_candidate_component_id": "CANDIDATE_FAMILY:C1",
            "is_target_proof": "FALSE",
            "table_name": "Synthetic donor table",
        }
        donor_xml = dict(common)
        donor_xml.update({
            "counterpart_decoded_rom_sha256": donor_specs[0][0],
            "counterpart_target_role": "DONOR_COUNTERPART_TARGET_ROLE_UNRESOLVED",
        })
        target_xml = dict(common)
        target_xml.update({
            "crosswalk_id": "XW:SYNTHETIC_TARGET",
            "linked_decoded_rom_sha256": target_sha,
            "counterpart_decoded_rom_sha256": target_sha,
            "counterpart_fid": "8CMCKRN5",
            "counterpart_candidate_component_id": "CANDIDATE_FAMILY:C1",
            "counterpart_target_role": "EL19A_TARGET_COUNTERPART_PINNED",
            "table_name": "Pinned EL19A counterpart",
        })
        fields = [
            "crosswalk_id", "classification", "extraction_disposition",
            "identity_link_status", "xml_doc_id", "linked_decoded_rom_sha256",
            "payload_match_key", "counterpart_decoded_rom_sha256",
            "counterpart_fid", "counterpart_address_hex",
            "counterpart_candidate_component_id", "counterpart_target_role",
            "is_target_proof", "table_name",
        ]
        family.write_tsv_gzip(
            xml_crosswalk,
            fields,
            ([row.get(field, "") for field in fields] for row in [donor_xml, target_xml]),
        )
        import hashlib
        run_summary = root / "run_summary.json"
        run_summary.write_text(json.dumps({
            "output_hashes": {
                "nissan_rom_full_geometry_table_objects.tsv.gz": export["sha256"],
                "nissan_xml_table_payload_crosswalk.tsv.gz": hashlib.sha256(xml_crosswalk.read_bytes()).hexdigest(),
            },
            "index_summary": {
                "full_geometry_table_objects": export,
                "xml_table_payload_crosswalk_summary": {
                    "docs_total": 3,
                    "docs_linked_exact_fid": 2,
                    "docs_unlinked_xml_identity": 1,
                    "linked_candidate_images": 4,
                    "docs_by_match_basis": {"EXACT_XML_CASEID_EQUALS_DECODED_ROM_FID": 2},
                    "xml_payload_records": 5,
                },
            },
        }), encoding="utf-8")
        return {
            "target_sha": target_sha,
            "payload_sha": psha,
            "objects": objects,
            "profile_tsv": profile_tsv,
            "components_tsv": components_tsv,
            "register": register,
            "source_crosswalk": source_crosswalk,
            "xml_crosswalk": xml_crosswalk,
            "family_run_summary": run_summary,
            "export": export,
        }

    def _run(self, root, inputs):
        return stage3.run_stage3_crossmatch(
            register_json=inputs["register"],
            crosswalk_tsv=inputs["source_crosswalk"],
            lst_archive=root / "missing_stage16_listing.zip",
            stage2_json=None,
            wo65324_tsv=None,
            wo70017_tsv=None,
            wo70027_tsv=None,
            wo70046_tsv=None,
            xml_inputs=(),
            donor_rom_specs=(),
            ems3110_pairs=(),
            xml_crosswalk_tsv=inputs["xml_crosswalk"],
            base_table_objects=inputs["objects"],
            family_profiles_tsv=inputs["profile_tsv"],
            family_components_tsv=inputs["components_tsv"],
            family_run_summary=inputs["family_run_summary"],
            per_call_static_flow=inputs.get("per_call_static_flow"),
            map_consumer_trace=inputs.get("map_consumer_trace"),
            reader_trace_v02_dir=inputs.get("reader_trace_v02_dir"),
            compu_verification_tsv=inputs.get("compu_verification_tsv"),
            a2l_anchor_crosswalk_tsv=inputs.get("a2l_anchor_crosswalk_tsv"),
            xml_baseline=inputs.get("xml_baseline"),
            xml_baseline_manifest=inputs.get("xml_baseline_manifest"),
            target_sha256=inputs["target_sha"],
        )

    def test_target_self_is_not_counted_as_donor_and_component_support_is_exposed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            inputs = self._make_inputs(root)
            report = self._run(root, inputs)
            base = report["provenance"]["full_corpus_base_objects"]
            self.assertTrue(base["available"])
            self.assertEqual(base["unique_images"], 5)
            self.assertEqual(base["rows_indexed"], 5)
            self.assertEqual(base["unique_components"], 2)
            self.assertTrue(base["target_image_present"])
            self.assertEqual(base["target_image_rows"], 1)
            xml_stats = report["provenance"]["xml_payload_crosswalk_stats"]
            self.assertEqual(xml_stats["pinned_exact_rows"], 1)
            self.assertEqual(xml_stats["reference_index_xml_documents"], 3)
            self.assertEqual(xml_stats["reference_index_exact_identity_linked_documents"], 2)
            self.assertEqual(xml_stats["reference_index_linked_candidate_images"], 4)
            self.assertEqual(xml_stats["table_bearing_xml_documents"], 1)
            self.assertEqual(xml_stats["table_bearing_exact_identity_linked_documents"], 1)
            record = report["records"][0]
            a1 = record["axis1_conservation"]
            self.assertEqual(a1["base541_exact_images"], 4)
            self.assertEqual(a1["base541_exact_fids"], 4)
            self.assertEqual(a1["base541_component_count"], 2)
            self.assertEqual(a1["component_siblings_conserved"], 2)
            self.assertEqual(a1["base541_standalone_images"], 1)
            self.assertTrue(a1["base541_target_exact_present"])
            self.assertEqual(record["axis2_expanded_xml"]["pinned_exact_crosswalk_hits"], 1)
            rows = stage3.to_tsv_rows(report)
            self.assertEqual(
                rows[0]["axis1_conservation_score"],
                record["score_breakdown"]["axis1_conservation"],
            )
            self.assertEqual(
                rows[0]["axis3_order_bracket_score"],
                record["score_breakdown"]["axis3_order_bracket"],
            )
            self.assertIn("two or more independent evidence channels", stage3.render_markdown_summary(report))
            self.assertTrue(all(r["is_target_proof"] is False for r in report["records"]))

    def test_present_but_malformed_full_geometry_schema_fails_loudly(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            inputs = self._make_inputs(root)
            bad = root / "malformed.tsv.gz"
            import gzip
            with gzip.open(bad, "wt", encoding="utf-8", newline="") as stream:
                stream.write("image_id\tpayload_sha256\nROMIMG:bad\t" + "f" * 64 + "\n")
            with self.assertRaisesRegex(ValueError, "schema is incomplete"):
                stage3.run_stage3_crossmatch(
                    register_json=inputs["register"],
                    crosswalk_tsv=inputs["source_crosswalk"],
                    lst_archive=root / "missing.zip",
                    stage2_json=None,
                    wo65324_tsv=None,
                    wo70017_tsv=None,
                    wo70027_tsv=None,
                    wo70046_tsv=None,
                    xml_inputs=(),
                    donor_rom_specs=(),
                    ems3110_pairs=(),
                    xml_crosswalk_tsv=inputs["xml_crosswalk"],
                    base_table_objects=bad,
                    family_profiles_tsv=inputs["profile_tsv"],
                    family_components_tsv=inputs["components_tsv"],
                    target_sha256=inputs["target_sha"],
                )

    def test_missing_required_corpus_or_xml_crosswalk_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            inputs = self._make_inputs(root)
            with self.assertRaises(FileNotFoundError):
                stage3.run_stage3_crossmatch(
                    register_json=inputs["register"],
                    crosswalk_tsv=inputs["source_crosswalk"],
                    lst_archive=root / "missing.zip",
                    xml_inputs=(),
                    donor_rom_specs=(),
                    ems3110_pairs=(),
                    xml_crosswalk_tsv=inputs["xml_crosswalk"],
                    base_table_objects=root / "not-present.tsv.gz",
                    family_profiles_tsv=inputs["profile_tsv"],
                    family_components_tsv=inputs["components_tsv"],
                    target_sha256=inputs["target_sha"],
                    stage2_json=None,
                    wo65324_tsv=None,
                    wo70017_tsv=None,
                    wo70027_tsv=None,
                    wo70046_tsv=None,
                )


class Stage3EvidenceDimensionTests(unittest.TestCase):
    """WO70103: additive dimensions never replace the 4-axis composite; missing
    target reader/consumer proof holds a 1D candidate and donor/structural
    evidence cannot override it."""

    def _ctx(self, root, *, with_reader=True, with_consumer=True):
        # per-call static flow: one MATCHED row with an unresolved path state
        pc = root / "per_call_static_flow.jsonl"
        row = {
            "record_id": "RTB-000001", "call_pc_hex": "0x0648D8", "helper_ea": "0x022FAC",
            "helper_symbol": "sub_22FAC", "helper_kind": "2D_AXIS", "call_form": "bl",
            "target_register": "r4", "target_load_pc": "0x0648D4",
            "resolution_status": "candidate_pointer_resolved", "target_join_status": "MATCHED",
            "target_ea": 0x10F8A,
            "path_state_status": "UNAVAILABLE_CFG_PATH_SPECIFIC_STATE",
            "raw_registers": {"r4": {"hex": "0x10F8A", "value": 69514}, "r5": {"hex": None, "value": None}, "r6": {"hex": None, "value": None}},
            "target_candidate": {"address": "0x10F8A", "dim1": 32, "dim2": 1, "element_type": "uint16"},
            "canonical_reconciliation": [{"match_classification": "EXACT"}],
            "unresolved_boundary": [],
        }
        pc.write_text(json.dumps(row) + "\n", encoding="utf-8")

        # consumer trace
        cg = root / "map_consumer_trace_v1.tsv"
        cg_fields = ["row_id", "map_id", "map_address", "map_extent_bytes", "map_geometry",
                     "result_path", "call_pc", "reader_variant", "axis_x_address", "axis_y_address",
                     "query_x_source", "query_y_source", "transform_chain", "first_consumer_pc",
                     "first_consumer_operation", "branch_or_selector_context", "structural_confidence",
                     "semantic_confidence", "tuneability_status", "evidence_anchors", "unresolved_boundary"]
        cg_rows = [{
            "row_id": "MC-1", "map_id": "MAP:1", "map_address": "0x10F8A", "map_extent_bytes": "64",
            "map_geometry": "32x1", "result_path": "R", "call_pc": "0x0648D8", "reader_variant": "v1",
            "axis_x_address": "", "axis_y_address": "", "query_x_source": "", "query_y_source": "",
            "transform_chain": "raw->s16", "first_consumer_pc": "0x064A00",
            "first_consumer_operation": "store", "branch_or_selector_context": "",
            "structural_confidence": "HIGH", "semantic_confidence": "MEDIUM",
            "tuneability_status": "TUNEABLE", "evidence_anchors": "ev:1", "unresolved_boundary": "",
        }] if with_consumer else []
        write_tsv(cg, cg_fields, cg_rows)

        # reader trace v0.2
        rt_dir = root / "READER_TRACE_V0_2"
        rt_dir.mkdir(parents=True, exist_ok=True)
        if with_reader:
            doc = {
                "schema_version": "reader-trace-v0.2",
                "target_object": {"ea": 0x10F8A, "dimensions": [32, 1], "byte_extent": 64, "address_space": "rom_ea"},
                "call_state": {
                    "ram_inputs": [{"address": "0xFFFF84B8", "width": "16", "role": "query"}],
                    "register_inputs": [], "consumer_refs": ["consumer-648a6"],
                    "argument_contract": {"basis": "proven"},
                },
                "lookup_contract": {
                    "axis_model": {"kind": "explicit_axis", "point_count": 32, "strictly_increasing": True,
                                   "reconciliation_status": "PROVEN", "points": list(range(32))},
                    "interpolation": {"method": "fixed_point"},
                },
                "helper_effects": [{"register_effects": {"status": "proven"}}],
                "semantic_disposition": {"physical_identity": "unresolved", "promotion": "not_supported"},
                "coverage": {}, "unresolved_boundaries": [], "resolved_boundaries": [],
            }
            (rt_dir / "EL19A_F501_10F8A.reader_trace.v0_2.json").write_text(json.dumps(doc), encoding="utf-8")

        # compu verification: exact named donor identity (donor side only)
        cp = root / "compu_verification_v1.tsv"
        cp_fields = ["verification_id", "target_address", "exact_link", "match_basis", "donor_family",
                     "donor_symbol", "donor_address", "target_storage", "donor_storage", "target_points",
                     "donor_points", "donor_compu_method", "donor_normal_form", "donor_scale", "donor_unit",
                     "target_affine_ops", "disposition", "matched_factors", "missing_factors", "contradictions"]
        cp_rows = [{
            "verification_id": "CMV-0092", "target_address": "0x10F8A", "exact_link": "YES",
            "match_basis": "EXACT_PAYLOAD_SAME_GEOMETRY_TYPED_DONOR_V6", "donor_family": "V6",
            "donor_symbol": "mLNKRAT", "donor_address": "0x0A912", "target_storage": "UWORD",
            "donor_storage": "UWORD", "target_points": "32", "donor_points": "32",
            "donor_compu_method": "COMP_0130", "donor_normal_form": "x*(400/11)", "donor_scale": "",
            "donor_unit": "deg", "target_affine_ops": "[]", "disposition": "PARTIAL_MATCH_MISSING_FACTOR",
            "matched_factors": "storage=UWORD; point_count=32", "missing_factors": "conversion application",
            "contradictions": "",
        }]
        write_tsv(cp, cp_fields, cp_rows)

        return {
            "per_call_static_flow": pc,
            "map_consumer_trace": cg,
            "reader_trace_v02_dir": rt_dir,
            "compu_verification_tsv": cp,
            "a2l_anchor_crosswalk_tsv": None,
            "xml_baseline": None,
            "xml_baseline_manifest": None,
        }

    def _tc(self):
        return {"element_type": "uint16", "element_width_bytes": "2", "dim1": "32", "dim2": "1",
                "byte_length": "64", "element_count": "32", "structural_status": "TARGET_VERIFIED",
                "export_eligibility_status": "ELIGIBLE", "address_space": "rom_ea"}

    def _ctx_loaded(self, root, **kw):
        raw = self._ctx(root, **kw)
        return {
            "per_call": stage3.load_per_call_static_flow(raw["per_call_static_flow"]),
            "consumer": stage3.load_map_consumer_trace(raw["map_consumer_trace"]),
            "reader": stage3.load_reader_trace_v02(raw["reader_trace_v02_dir"]),
            "compu": stage3.load_compu_verification(raw["compu_verification_tsv"]),
            "anchors": stage3.load_a2l_anchor_crosswalk(raw["a2l_anchor_crosswalk_tsv"]),
        }

    def test_complete_target_evidence_makes_candidate_preview_eligible(self):
        with tempfile.TemporaryDirectory() as td:
            ctx = self._ctx_loaded(Path(td))
            d = stage3._build_evidence_dimensions(0x10F8A, self._tc(), ctx)
            gate = d["evidence_dimensions"]["one_d_gate_input"]
            self.assertEqual(d["integrated_confidence"]["hold_status"], "PREVIEW_ELIGIBLE_1D")
            self.assertTrue(d["integrated_confidence"]["preview_eligible_1d"])
            self.assertEqual(d["integrated_confidence"]["failed_one_d_checks"], [])
            # donor identity present but never target proof
            self.assertFalse(d["evidence_dimensions"]["exact_donor_identity"]["is_target_proof"])

    def test_missing_reader_and_consumer_hold_candidate(self):
        with tempfile.TemporaryDirectory() as td:
            ctx = self._ctx_loaded(Path(td), with_reader=False, with_consumer=False)
            d = stage3._build_evidence_dimensions(0x10F8A, self._tc(), ctx)
            self.assertFalse(d["integrated_confidence"]["preview_eligible_1d"])
            self.assertIn("reader_mechanics", d["integrated_confidence"]["failed_one_d_checks"])
            self.assertIn("consumer", d["integrated_confidence"]["failed_one_d_checks"])

    def test_donor_and_structural_evidence_cannot_override_missing_target_proof(self):
        with tempfile.TemporaryDirectory() as td:
            ctx = self._ctx_loaded(Path(td), with_reader=False, with_consumer=False)
            tc = self._tc()
            # even an exact named donor + verified structure must not make it eligible
            d = stage3._build_evidence_dimensions(0x10F8A, tc, ctx)
            self.assertEqual(d["evidence_dimensions"]["exact_donor_identity"]["status"], stage3.DIMENSION_PROVEN)
            self.assertFalse(d["integrated_confidence"]["preview_eligible_1d"])
            self.assertTrue(d["evidence_dimensions"]["exact_donor_identity"]["is_target_proof"] is False)


if __name__ == "__main__":
    unittest.main()
