#!/usr/bin/env python3
"""Unit tests for calibration concept recognition and evolution (WO90057).

Portable: no developer-specific absolute paths, no top-level script assertions.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from lib.romtool.calibration_recognition import (
    EVENT_AXIS,
    EVENT_GEOMETRY,
    EVENT_METADATA,
    EVENT_NONE,
    EVENT_PAYLOAD,
    EVENT_RELOCATION,
    build_concept_identities,
    build_materialized_rows,
    classify_evolution_events,
    compute_recognition_evidence,
    run_bounded_comparison,
    ConstantBytePayloadClassifier,
)
from lib.romtool.calibration_lineage import (
    DEFAULT_OBJECTS_PATH,
    DEFAULT_OBJECTS_SHA256,
    load_full_geometry_objects,
)


def make_row(**kwargs) -> dict:
    defaults = {
        "image_id": "ROMIMG:aaaaaaaaaaaaaaaa",
        "rom_sha256": "a" * 64,
        "address": "0x10000",
        "extent_bytes": "16",
        "table_kind": "2D_AXIS",
        "element_type": "uint16",
        "element_width_bytes": "2",
        "byte_order": "big",
        "dim1": "8",
        "dim2": "0",
        "payload_sha256": "a" * 64,
        "axis1_storage_type": "uint8",
        "axis2_storage_type": "none",
        "geometry_conflict": "",
        "axis_conflict": "",
        "source_class": "structural",
        "candidate_component_id": "",
    }
    defaults.update(kwargs)
    return defaults


def make_pair(pair_id: str, obs_a: str, obs_b: str, **kwargs) -> dict:
    pair = {
        "pair_id": pair_id,
        "match_basis": "exact_payload_and_geometry",
        "table_observation_a": obs_a,
        "table_observation_b": obs_b,
        "image_a": "ROMIMG:aaaaaaaaaaaaaaaa",
        "image_b": "ROMIMG:bbbbbbbbbbbbbbbb",
    }
    pair.update(kwargs)
    return pair


class ConceptIdentityTests(unittest.TestCase):
    def test_shared_observation_across_pairs_is_one_concept(self):
        rows = {
            "obs1": make_row(image_id="ROMIMG:img1", address="0x100"),
            "obs2": make_row(image_id="ROMIMG:img2", address="0x200"),
            "obs3": make_row(image_id="ROMIMG:img3", address="0x300"),
        }
        pairs = [make_pair("p1", "obs1", "obs2"), make_pair("p2", "obs2", "obs3")]
        concepts = build_concept_identities(pairs, rows)
        self.assertEqual(len(concepts), 1)
        concept = next(iter(concepts.values()))
        self.assertEqual(concept.instances, ["obs1", "obs2", "obs3"])
        self.assertEqual(len(concept.pair_ids), 2)

    def test_pair_ordering_does_not_change_concept_ids(self):
        rows = {
            "obs1": make_row(image_id="ROMIMG:img1", address="0x100"),
            "obs2": make_row(image_id="ROMIMG:img2", address="0x200"),
            "obs3": make_row(image_id="ROMIMG:img3", address="0x300"),
        }
        pairs = [make_pair("p1", "obs1", "obs2"), make_pair("p2", "obs2", "obs3")]
        forward = build_concept_identities(pairs, rows)
        backward = build_concept_identities(list(reversed(pairs)), rows)
        self.assertEqual(sorted(forward), sorted(backward))

    def test_unlinked_observations_are_not_forced_into_a_concept(self):
        rows = {
            "obs1": make_row(image_id="ROMIMG:img1"),
            "obs2": make_row(image_id="ROMIMG:img2"),
        }
        pairs = [make_pair("p1", "obs1", "obs2", match_basis="same_address_same_geometry_payload_changed")]
        self.assertEqual(build_concept_identities(pairs, rows), {})

    def test_missing_observation_row_is_abstained(self):
        rows = {"obs1": make_row(image_id="ROMIMG:img1")}
        pairs = [make_pair("p1", "obs1", "obs-missing")]
        self.assertEqual(build_concept_identities(pairs, rows), {})


class EvolutionEventTests(unittest.TestCase):
    classifier = ConstantBytePayloadClassifier()

    def _events(self, row_a: dict, row_b: dict, pair: dict, **kwargs):
        evidence = compute_recognition_evidence(row_a, row_b, self.classifier)
        return evidence, classify_evolution_events(evidence, pair, **kwargs)

    def test_pure_relocation_is_one_relocation_event(self):
        row_a = make_row(address="0x10000")
        row_b = make_row(address="0x20000")
        _, events = self._events(row_a, row_b, make_pair("p1", "obs1", "obs2"))
        self.assertEqual([e.event_type for e in events], [EVENT_RELOCATION])

    def test_relocation_with_payload_change_keeps_both_events(self):
        row_a = make_row(address="0x10000", payload_sha256="a" * 64)
        row_b = make_row(address="0x20000", payload_sha256="b" * 64)
        _, events = self._events(row_a, row_b, make_pair("p1", "obs1", "obs2"))
        self.assertEqual(sorted(e.event_type for e in events), sorted([EVENT_RELOCATION, EVENT_PAYLOAD]))

    def test_relocation_with_geometry_and_axis_changes_keeps_all_events(self):
        row_a = make_row(address="0x10000")
        # geometry, axis and extent all differ, so payload differs as well.
        row_b = make_row(address="0x20000", table_kind="3D_AXIS", dim2="8", extent_bytes="64",
                         axis1_storage_type="uint16")
        _, events = self._events(row_a, row_b, make_pair("p1", "obs1", "obs2"))
        self.assertEqual(
            sorted(e.event_type for e in events),
            sorted([EVENT_RELOCATION, EVENT_GEOMETRY, EVENT_AXIS, EVENT_PAYLOAD]),
        )

    def test_unchanged_structure_is_not_metadata_only(self):
        row = make_row()
        _, events = self._events(row, make_row(), make_pair("p1", "obs1", "obs2"))
        self.assertEqual([e.event_type for e in events], [EVENT_NONE])

    def test_metadata_only_requires_an_explicit_metadata_source(self):
        row = make_row()
        pair = make_pair("p1", "obs1", "obs2")
        _, events = self._events(row, make_row(), pair, metadata_changed=True)
        self.assertEqual([e.event_type for e in events], [EVENT_METADATA])

    def test_same_payload_transition_on_different_pairs_has_unique_event_ids(self):
        row_a = make_row(address="0x10000", payload_sha256="a" * 64)
        row_b = make_row(address="0x20000", payload_sha256="b" * 64)
        _, first = self._events(row_a, row_b, make_pair("p1", "obs1", "obs2"))
        _, second = self._events(row_a, row_b, make_pair("p2", "obs3", "obs4"))
        self.assertEqual([e.event_type for e in first], [e.event_type for e in second])
        ids = {e.event_id for e in first} | {e.event_id for e in second}
        self.assertEqual(len(ids), len(first) + len(second))

    def test_recognition_evidence_reports_unavailable_dimensions(self):
        evidence = compute_recognition_evidence(make_row(), make_row(), self.classifier)
        unavailable = {e.dimension for e in evidence if e.unavailable}
        self.assertEqual(unavailable, {
            "function_neighbourhood", "reader_query", "ram_consumer",
            "a2l_xml_independence", "application_context",
        })
        self.assertTrue(all(e.abstention_reason for e in evidence if e.unavailable))


class MaterializationTests(unittest.TestCase):
    def test_materialized_rows_filter_sort_and_assign_ids(self):
        geometry_rows = [make_row(image_id=f"ROMIMG:img{i}", address=f"0x{0x10000 + i * 0x100:X}") for i in range(3)]
        for index, row in enumerate(geometry_rows):
            row["extent_bytes"] = "16"
            row["payload_sha256"] = hashlib.sha256(str(index).encode()).hexdigest()
        materialized, row_id_to_row = build_materialized_rows(geometry_rows, ["ROMIMG:img0", "ROMIMG:img2"])
        self.assertEqual([row["image_id"] for row in materialized], ["ROMIMG:img0", "ROMIMG:img2"])
        self.assertEqual(len(row_id_to_row), 2)


class SourcePinTests(unittest.TestCase):
    objects_path = DEFAULT_OBJECTS_PATH

    def test_source_pin_match_and_mismatch(self):
        if not self.objects_path.is_file():
            self.skipTest("pinned full-geometry source is not present in this checkout")
        rows, observed = load_full_geometry_objects(self.objects_path)
        self.assertTrue(rows)
        self.assertEqual(observed, DEFAULT_OBJECTS_SHA256)
        self.assertEqual(len(rows), 155276)
        self.assertEqual(len({row["image_id"] for row in rows}), 541)
        with self.assertRaises(ValueError):
            load_full_geometry_objects(self.objects_path, "0" * 64)
        self.assertEqual(load_full_geometry_objects(self.objects_path, observed)[1], observed)

    def test_calibration_snapshot_is_separate_from_live_family_index(self):
        live_path = self.objects_path.with_name("nissan_rom_full_geometry_table_objects.tsv.gz")
        snapshot_manifest_path = self.objects_path.with_name(
            "nissan_rom_full_geometry_table_objects_calibration_snapshot_2026-12-02.manifest.json"
        )
        live_manifest_path = self.objects_path.with_name("nissan_rom_family_index_manifest.json")
        self.assertNotEqual(self.objects_path, live_path)
        self.assertTrue(live_path.is_file())
        snapshot_manifest = json.loads(snapshot_manifest_path.read_text(encoding="utf-8"))
        live_manifest = json.loads(live_manifest_path.read_text(encoding="utf-8"))
        snapshot = snapshot_manifest["snapshot"]
        live_sha256 = hashlib.sha256(live_path.read_bytes()).hexdigest()
        self.assertEqual(snapshot["path"], self.objects_path.as_posix())
        self.assertEqual(snapshot["sha256"], DEFAULT_OBJECTS_SHA256)
        self.assertEqual(snapshot["rows"], 155276)
        self.assertEqual(snapshot["unique_images"], 541)
        self.assertEqual(
            live_manifest["outputs"]["nissan_rom_full_geometry_table_objects.tsv.gz"]["sha256"],
            live_sha256,
        )
        self.assertEqual(
            live_manifest["summary"]["full_geometry_table_objects"]["sha256"],
            live_sha256,
        )

    def test_caller_pin_is_enforced_and_recorded_by_the_bounded_run(self):
        cohort = Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MR18_LINEAGE_COHORT_NORMALIZED_2026-12-04.json")
        if not self.objects_path.is_file() or not cohort.is_file():
            self.skipTest("pinned recognition inputs are not present in this checkout")
        image_ids = json.loads(cohort.read_text(encoding="utf-8"))["image_ids"]
        with tempfile.TemporaryDirectory() as directory:
            out_dir = Path(directory)
            with self.assertRaises(ValueError):
                run_bounded_comparison(self.objects_path, image_ids, out_dir, expected_sha256="0" * 64)
            result = run_bounded_comparison(self.objects_path, image_ids, out_dir)
            self.assertEqual(result["source"]["observed_sha256"], result["source"]["expected_sha256"])
            self.assertEqual(sorted(result["source"]["requested_image_ids"]), sorted(image_ids))


if __name__ == "__main__":
    unittest.main()
