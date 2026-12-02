import gzip
import tempfile
import unittest
from pathlib import Path

from lib.romtool.calibration_lineage import (
    build_table_candidate_pairs,
    load_full_geometry_objects,
    sha256_file,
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
