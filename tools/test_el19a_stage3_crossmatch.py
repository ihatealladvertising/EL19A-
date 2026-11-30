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


if __name__ == "__main__":
    unittest.main()
