import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "build_nissan_calibration_fingerprint_index.py"
spec = importlib.util.spec_from_file_location("ncfc_builder", MODULE_PATH)
ncfc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ncfc)


class NcfcIndexTests(unittest.TestCase):
    def _write_tsv_gz(self, path: Path, fields, rows):
        with path.open("wb") as raw:
            with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
                import io
                text = io.StringIO()
                writer = csv.DictWriter(text, fieldnames=fields, delimiter="\t", lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
                gz.write(text.getvalue().encode("utf-8"))

    def test_build_preserves_partition_identity_and_join_classes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "one.tsv.gz"
            self._write_tsv_gz(data, ["rom_sha256", "image_id", "address", "extent_bytes", "table_kind", "element_type", "dim1", "dim2", "payload_sha256"], [
                {"rom_sha256": "a" * 64, "image_id": "img-a", "address": "100", "extent_bytes": "16", "table_kind": "2D", "element_type": "uint8", "dim1": "4", "dim2": "4", "payload_sha256": "b" * 64},
            ])
            cross = root / "cross.tsv.gz"
            self._write_tsv_gz(cross, ["xml_doc_id", "linked_decoded_rom_sha256", "storageaddress_hex", "classification", "table_name", "counterpart_payload_sha256", "counterpart_address_hex", "counterpart_byte_length", "element_type", "sizex", "sizey", "table_type", "is_target_proof"], [
                {"xml_doc_id": "xml:donor.xml#abc", "linked_decoded_rom_sha256": "c" * 64, "storageaddress_hex": "0x0100", "classification": "SAME_ADDRESS_ONLY_WEAK", "table_name": "Donor Name", "counterpart_payload_sha256": "d" * 64, "counterpart_address_hex": "0x0200", "counterpart_byte_length": "8", "element_type": "uint16", "sizex": "4", "sizey": "1", "table_type": "1D", "is_target_proof": "False"},
            ])
            sources = []
            for partition, path, record_type in [("geometry", data, "table_object_observation"), ("xml_payload_crosswalk", cross, "xml_table_declaration")]:
                sources.append({
                    "partition_id": partition,
                    "record_type": record_type,
                    "path": path.name,
                    "bytes": path.stat().st_size,
                    "sha256": ncfc.sha256_file(path),
                    "rows": 1,
                    "unique_images": 1 if partition == "geometry" else None,
                    "unique_docs_with_rows": 1 if partition == "xml_payload_crosswalk" else None,
                    "evidence_class": "xml_payload_crosswalk" if partition == "xml_payload_crosswalk" else "live_full_geometry",
                })
            registry = {"schema": "nissan-calibration-fingerprint-source-registry-v1", "expected_total_rows": 2, "sources": sources}
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(registry), encoding="utf-8")
            result = ncfc.build_index(registry_path, root, root / "out")
            with gzip.open(result["index_path"], "rt", encoding="utf-8") as handle:
                records = [json.loads(line) for line in handle]
            self.assertEqual([r["partition_id"] for r in records], ["geometry", "xml_payload_crosswalk"])
            self.assertTrue(records[0]["record_id"].startswith("geometry:"))
            self.assertEqual(records[0]["payload_sha256"], "b" * 64)
            self.assertIsNotNone(records[0]["fingerprints"]["payload_geometry_sha256"])
            self.assertEqual(records[1]["join_class"], "SAME_ADDRESS_ONLY_WEAK")
            self.assertEqual(records[1]["donor_label"], "Donor Name")
            self.assertTrue(records[1]["donor_metadata_only"])
            self.assertNotIn("source_fields", records[0])
            self.assertEqual(records[0]["source"]["row_ref"], "one.tsv.gz#data-row=1")
            self.assertEqual(records[1]["evidence_class"], "xml_payload_crosswalk")
            self.assertEqual(records[1]["placement"]["counterpart_address"], "0x0200")
            self.assertIsNotNone(records[1]["fingerprints"]["counterpart_payload_geometry_sha256"])
            self.assertFalse(records[1]["target_proof"])
            self.assertEqual(result["manifest"]["total_records"], 2)

    def test_metadata_tsv_row_count_is_checked(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "source.tsv"
            data.write_text("rom_sha256\n" + "a" * 64 + "\n", encoding="utf-8")
            control = root / "control.tsv"
            control.write_text("control_id\nonly-one\n", encoding="utf-8")
            registry = {
                "schema": "nissan-calibration-fingerprint-source-registry-v1",
                "expected_total_rows": 1,
                "metadata_sources": [{"source_id": "control", "path": control.name, "rows": 2}],
                "sources": [{
                    "partition_id": "one", "record_type": "table_object_observation", "path": data.name,
                    "bytes": data.stat().st_size, "sha256": ncfc.sha256_file(data), "rows": 1,
                }],
            }
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(registry), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "metadata row count mismatch"):
                ncfc.build_index(registry_path, root, root / "out")

    def test_source_hash_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "source.tsv"
            data.write_text("rom_sha256\n" + "a" * 64 + "\n", encoding="utf-8")
            registry = {
                "schema": "nissan-calibration-fingerprint-source-registry-v1",
                "expected_total_rows": 1,
                "sources": [{
                    "partition_id": "bad", "record_type": "table_object_observation", "path": data.name,
                    "bytes": data.stat().st_size, "sha256": "0" * 64, "rows": 1,
                }],
            }
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(registry), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "source pin mismatch"):
                ncfc.build_index(registry_path, root, root / "out")


if __name__ == "__main__":
    unittest.main()
