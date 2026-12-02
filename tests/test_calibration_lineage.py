import csv
import gzip
import hashlib
import tempfile
import unittest
from pathlib import Path

from lib.romtool.calibration_lineage import (
    ConstantBytePayloadClassifier,
    build_table_candidate_pairs,
    load_full_geometry_objects,
    sha256_file,
    write_tsv,
)


def table(image, address, payload, *, element="u16", extent="16"):
    return {
        "image_id": image,
        "rom_sha256": image.rjust(64, "0"),
        "address": address,
        "extent_bytes": extent,
        "table_kind": "map",
        "element_type": element,
        "element_width_bytes": "2",
        "byte_order": "big",
        "dim1": "4",
        "dim2": "2",
        "payload_sha256": payload,
    }


class CalibrationLineageTests(unittest.TestCase):
    def test_exact_payload_geometry_is_candidate_not_semantic_proof(self):
        digest = "a" * 64
        pairs, rom_pairs, summary = build_table_candidate_pairs([
            table("ROM_A", "4096", digest), table("ROM_B", "4096", digest)
        ])
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["match_basis"], "exact_payload_and_geometry")
        self.assertEqual(pairs[0]["candidate_status"], "hypothesis")
        self.assertFalse(pairs[0]["semantic_equivalence_asserted"])
        self.assertEqual(rom_pairs[0]["exact_payload_geometry_matches"], 1)
        self.assertFalse(summary["semantic_equivalence_asserted"])

    def test_exact_payload_representation_conflict_is_retained(self):
        digest = "b" * 64
        pairs, _, _ = build_table_candidate_pairs([
            table("ROM_A", "4096", digest), table("ROM_B", "8192", digest, element="s16")
        ])
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["match_basis"], "exact_payload_representation_conflict")
        self.assertFalse(pairs[0]["geometry_compatible"])

    def test_same_address_geometry_changed_payload_is_low_confidence(self):
        pairs, _, _ = build_table_candidate_pairs([
            table("ROM_A", "4096", "c" * 64), table("ROM_B", "4096", "d" * 64)
        ])
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["match_basis"], "same_address_same_geometry_payload_changed")
        self.assertEqual(pairs[0]["confidence"], "low")

    def test_duplicate_rows_are_preserved_and_same_image_never_cross_linked(self):
        digest = "e" * 64
        pairs, _, _ = build_table_candidate_pairs([
            table("ROM_A", "4096", digest), table("ROM_A", "4096", digest),
            table("ROM_B", "4096", digest)
        ])
        self.assertEqual(len(pairs), 2)
        self.assertEqual(len({p["table_observation_a"] + p["table_observation_b"] for p in pairs}), 2)

    def test_explicit_cohort_filter(self):
        digest = "f" * 64
        pairs, _, summary = build_table_candidate_pairs([
            table("ROM_A", "4096", digest), table("ROM_B", "4096", digest),
            table("ROM_C", "4096", digest)
        ], ["ROM_A", "ROM_B"])
        self.assertEqual(len(pairs), 1)
        self.assertEqual(summary["unique_images_selected"], 2)

    def test_cohort_images_without_table_rows_are_explicit(self):
        pairs, _, summary = build_table_candidate_pairs(
            [table("ROM_A", "4096", "a" * 64)], ["ROM_A", "ROM_MISSING"]
        )
        self.assertEqual(summary["cohort_images_with_rows"], ["ROM_A"])
        self.assertEqual(summary["cohort_images_without_rows"], ["ROM_MISSING"])


    @staticmethod
    def _digest(payload: bytes) -> str:
        return hashlib.sha256(payload).hexdigest()

    def test_classifier_identifies_zero_and_ff_fill_with_exact_byte_values(self):
        classifier = ConstantBytePayloadClassifier()
        self.assertEqual(classifier.classify("16", self._digest(bytes([0x00]) * 16)), (True, 0x00, True))
        self.assertEqual(classifier.classify("16", self._digest(bytes([0xFF]) * 16)), (True, 0xFF, True))

    def test_classifier_rejects_nonuniform_payload(self):
        classifier = ConstantBytePayloadClassifier()
        self.assertEqual(classifier.classify("16", self._digest(bytes(range(16)))), (False, None, True))

    def test_classifier_reuses_extent_hashes_and_exact_classifications(self):
        classifier = ConstantBytePayloadClassifier()
        digest = self._digest(bytes([0xA5]) * 24)
        first = classifier.classify("24", digest)
        second = classifier.classify("24", digest)
        self.assertEqual(first, (True, 0xA5, True))
        self.assertEqual(second, first)
        self.assertEqual(classifier.prepared_extents, 1)
        self.assertEqual(classifier.classification_cache_entries, 1)

    def test_classifier_separates_constant_byte_values_and_extents(self):
        classifier = ConstantBytePayloadClassifier()
        zero_digest = self._digest(bytes([0x00]) * 16)
        ff_digest = self._digest(bytes([0xFF]) * 16)
        self.assertEqual(classifier.classify("16", zero_digest), (True, 0x00, True))
        self.assertEqual(classifier.classify("16", ff_digest), (True, 0xFF, True))
        self.assertEqual(classifier.classify("8", zero_digest), (False, None, True))

    def test_classifier_marks_invalid_inputs_unchecked(self):
        classifier = ConstantBytePayloadClassifier()
        self.assertEqual(classifier.classify("", "0" * 64), (False, None, False))
        self.assertEqual(classifier.classify("16", "not-a-sha256"), (False, None, False))

    def test_payload_quality_aggregation_reconciles_rows_and_endpoints(self):
        zero = self._digest(bytes([0x00]) * 16)
        ff = self._digest(bytes([0xFF]) * 16)
        nonuniform_a = self._digest(bytes(range(16)))
        nonuniform_b = self._digest(bytes(reversed(range(16))))
        rows = [
            table("ROM_A", "4096", zero), table("ROM_B", "4096", zero),
            table("ROM_C", "4096", ff),
            table("ROM_D", "8192", nonuniform_a), table("ROM_E", "8192", nonuniform_b),
        ]
        pairs, rom_pairs, summary = build_table_candidate_pairs(rows)
        self.assertEqual(len(pairs), 4)
        self.assertEqual(len({row["pair_id"] for row in pairs}), 4)
        self.assertTrue(all(not row["semantic_equivalence_asserted"] for row in pairs))
        audit = summary["payload_information_audit"]
        self.assertEqual(audit["candidate_pair_rows"], 4)
        self.assertEqual(audit["both_endpoints_nonuniform_candidate_rows"], 1)
        self.assertEqual(audit["at_least_one_uniform_endpoint_candidate_rows"], 3)
        self.assertEqual(audit["both_endpoints_uniform_candidate_rows"], 3)
        self.assertEqual(audit["uniform_payload_endpoint_count"], 6)
        self.assertEqual(audit["nonuniform_payload_endpoint_count"], 2)
        self.assertEqual(audit["unchecked_payload_endpoint_count"], 0)
        self.assertEqual(audit["endpoint_count"], 2 * len(pairs))
        self.assertEqual(
            audit["uniform_payload_endpoint_count"]
            + audit["nonuniform_payload_endpoint_count"]
            + audit["unchecked_payload_endpoint_count"],
            audit["endpoint_count"],
        )
        self.assertEqual(sum(row["candidate_pair_count"] for row in rom_pairs), len(pairs))
        self.assertEqual(
            sum(row["at_least_one_uniform_endpoint_candidate_rows"] for row in rom_pairs),
            audit["at_least_one_uniform_endpoint_candidate_rows"],
        )
        self.assertTrue(all("payload_uniform_constant_byte_a" in row for row in pairs))
        self.assertTrue(all(row["payload_uniform_constant_byte_checked_a"] for row in pairs))


    def test_rom_pair_summary_tsv_writes_quality_fields(self):
        digest = self._digest(bytes([0x00]) * 16)
        _, rom_pairs, _ = build_table_candidate_pairs([
            table("ROM_A", "4096", digest),
            table("ROM_B", "4096", digest),
        ])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "rom_pair_candidate_summary.tsv"
            write_tsv(path, rom_pairs)
            with path.open("r", encoding="utf-8", newline="") as stream:
                output = list(csv.DictReader(stream, delimiter="\\t"))
        self.assertEqual(len(output), 1)
        self.assertEqual(output[0]["candidate_pair_count"], "1")
        self.assertEqual(output[0]["both_endpoints_uniform_candidate_rows"], "1")
        self.assertEqual(output[0]["uniform_payload_endpoint_count"], "2")
        self.assertEqual(output[0]["uniform_byte_value_endpoint_counts_json"], '{"00":2}')

    def test_hash_pinned_gzip_reader(self):
        sample = table("ROM_A", "4096", "a" * 64)
        fields = list(sample)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "objects.tsv.gz"
            with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                stream.write("\t".join(fields) + "\n")
                stream.write("\t".join(sample[k] for k in fields) + "\n")
            digest = sha256_file(path)
            loaded, observed = load_full_geometry_objects(path, digest)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(observed, digest)
            with self.assertRaises(ValueError):
                load_full_geometry_objects(path, "0" * 64)


if __name__ == "__main__":
    unittest.main()
