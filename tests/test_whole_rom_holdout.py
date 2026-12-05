import json
import tempfile
import unittest
from pathlib import Path

from lib.romtool.holdout_controls import (
    FEATURE_FIELDS,
    assign_splits,
    build_acquisition_shortlist,
    build_benchmark,
    build_image_universe,
    build_negative_controls,
    evaluate_holdout,
    fit_recognizer,
    predict,
    sha256_file,
    sha256_json,
    write_benchmark,
)


def image_row(image_id, *, sha=None, size=1048576, comp="", cpu="SH705828N", fid="2XHK1Q4DP"):
    return {
        "image_id": image_id,
        "decoded_rom_sha256": sha or image_id.rjust(64, "0"),
        "rom_size_bytes": str(size),
        "profile_basis": "FULL_GEOMETRY",
        "cpu_tags": cpu,
        "nissan_fid_values": fid,
        "observed_rom_codes": "",
        "candidate_component_id": comp,
    }


def profile_row(image_id, *, size=1048576, table=100, nontrivial=20, helper=5,
                call=100, resolved=90, geometry=4, strict=100, payload=50,
                cpu="SH705828N", fid="2XHK1Q4DP", basis="FULL_GEOMETRY"):
    return {
        "image_id": image_id,
        "decoded_rom_sha256": image_id.rjust(64, "0"),
        "profile_basis": basis,
        "rom_size_bytes": str(size),
        "cpu_tags": cpu,
        "nissan_fid_values": fid,
        "table_count": str(table),
        "nontrivial_table_count": str(nontrivial),
        "helper_count": str(helper),
        "call_count": str(call),
        "resolved_calls": str(resolved),
        "unique_geometry_signatures": str(geometry),
        "strict_signature_count": str(strict),
        "payload_hash_count": str(payload),
    }


def direct_record(image_id, group, *, split="train", structural="CLASS_A", features=None, **kwargs):
    values = {
        "rom_size_bytes": 1048576,
        "table_count": 100,
        "nontrivial_table_count": 20,
        "helper_count": 5,
        "call_count": 100,
        "resolved_calls": 90,
        "unique_geometry_signatures": 4,
        "strict_signature_count": 100,
        "payload_hash_count": 50,
    }
    values.update(features or {})
    record = {
        "image_id": image_id,
        "family_group": group,
        "split": split,
        "structural_class": structural,
        "size_class": "1048576-2097151",
        "cpu_class": "SH705828N",
        "code_class": "CODE_UNKNOWN",
        "fid_class": "FID_UNKNOWN",
        "features": values,
        "profile_basis": "FULL_GEOMETRY",
        "rom_size_bytes": values["rom_size_bytes"],
        "decoded_rom_sha256": image_id.rjust(64, "0"),
        "observed_codes": [],
        "exact_codes": [],
        "candidate_component_id": "",
        "cpu": "SH705828N",
    }
    record.update(kwargs)
    return record


class WholeRomHoldoutTests(unittest.TestCase):
    def test_duplicate_sha_images_share_group_and_never_leak(self):
        images = [
            image_row("A1", sha="f" * 64),
            image_row("A2", sha="f" * 64),
            image_row("B1"),
            image_row("B2"),
        ]
        profiles = [profile_row(row["image_id"]) for row in images]
        records = build_image_universe(images, profiles)
        groups = {record["image_id"]: record["family_group"] for record in records}
        self.assertEqual(groups["A1"], groups["A2"])
        self.assertNotEqual(groups["A1"], groups["B1"])
        split = assign_splits(records, holdout_fraction=0.5, seed="test")
        self.assertEqual(split["leakage_groups"], [])
        self.assertEqual(split["assignments"]["A1"], split["assignments"]["A2"])

    def test_component_membership_is_one_family_group(self):
        images = [
            image_row("M1", comp="CANDIDATE_FAMILY:aaa"),
            image_row("M2", comp="CANDIDATE_FAMILY:aaa"),
            image_row("M3", comp="CANDIDATE_FAMILY:aaa"),
            image_row("N1"),
        ]
        profiles = [profile_row(row["image_id"]) for row in images]
        components = [{
            "candidate_component_id": "CANDIDATE_FAMILY:aaa",
            "image_count": "3",
            "image_ids": "M1;M2;M3",
        }]
        records = build_image_universe(images, profiles, components)
        groups = {record["image_id"]: record["family_group"] for record in records}
        self.assertEqual(groups["M1"], groups["M2"])
        self.assertEqual(groups["M2"], groups["M3"])
        self.assertNotEqual(groups["M1"], groups["N1"])
        split = assign_splits(records, holdout_fraction=0.5, seed="test")
        self.assertEqual(split["leakage_groups"], [])

    def test_split_is_deterministic_for_same_seed(self):
        records = [direct_record(f"IMG{i}", f"G{i}") for i in range(8)]
        first = assign_splits(records, holdout_fraction=0.25, seed="stable")
        second = assign_splits(records, holdout_fraction=0.25, seed="stable")
        self.assertEqual(first["assignments"], second["assignments"])
        self.assertEqual(first["holdout_groups"], second["holdout_groups"])
        self.assertTrue(first["holdout_groups"])
        self.assertTrue(first["train_group_count"] >= 1)

    def test_seen_class_top1_is_correct_and_denominators_reconcile(self):
        train = [
            direct_record("T1", "G1", structural="CLASS_X",
                          features={"table_count": 40, "call_count": 40}),
            direct_record("T2", "G3", structural="CLASS_X",
                          features={"table_count": 160, "call_count": 160}),
        ]
        holdout = [direct_record("H1", "G2", split="holdout", structural="CLASS_X",
                                 features={"table_count": 100, "call_count": 100})]
        recognizer = fit_recognizer(train)
        metrics = evaluate_holdout(train + holdout, recognizer)
        structural = metrics["concepts"]["structural_class"]
        self.assertTrue(structural["estimable"])
        self.assertEqual(structural["evaluable_holdout_count"], 1)
        self.assertEqual(structural["seen_class_holdout_count"], 1)
        self.assertEqual(structural["seen_class_answered_count"], 1)
        self.assertEqual(structural["top1_correct_seen_count"], 1)
        self.assertEqual(structural["top1_accuracy_seen_answered"], 1.0)
        self.assertEqual(
            structural["answered_count"] + structural["abstained_count"],
            structural["evaluable_holdout_count"],
        )

    def test_open_set_class_is_not_counted_as_correct(self):
        train = [direct_record("T1", "G1", structural="CLASS_X")]
        holdout = [direct_record("H1", "G2", split="holdout", structural="CLASS_Y")]
        recognizer = fit_recognizer(train)
        metrics = evaluate_holdout(train + holdout, recognizer)
        structural = metrics["concepts"]["structural_class"]
        self.assertFalse(structural["estimable"])
        self.assertEqual(structural["open_set_unseen_class_count"], 1)
        self.assertEqual(structural["top1_correct_seen_count"], 0)
        self.assertIn("not estimable", structural["not_estimable_reason"].lower())

    def test_missing_features_abstain_with_reason(self):
        train = [direct_record("T1", "G1")]
        recognizer = fit_recognizer(train)
        query = direct_record("H1", "G2", split="holdout")
        query["features"] = {field: None for field in FEATURE_FIELDS}
        result = predict(recognizer, query)
        self.assertTrue(result["abstained"])
        self.assertEqual(result["reason"], "NO_STRUCTURAL_FEATURES")

    def test_uniform_fill_and_padding_controls_abstain(self):
        train = [
            direct_record("T1", "G1", features={"table_count": 40, "call_count": 40,
                                               "strict_signature_count": 40, "payload_hash_count": 10,
                                               "rom_size_bytes": 262144}),
            direct_record("T2", "G2", features={"table_count": 160, "call_count": 160,
                                               "strict_signature_count": 160, "payload_hash_count": 40,
                                               "rom_size_bytes": 524288}),
            direct_record("T3", "G3", features={"table_count": 300, "call_count": 300,
                                               "strict_signature_count": 300, "payload_hash_count": 90,
                                               "rom_size_bytes": 1048576}),
        ]
        recognizer = fit_recognizer(train)
        controls = build_negative_controls(train, recognizer)
        uniform = [row for row in controls["controls"] if row["control_type"] == "UNIFORM_FILL"]
        self.assertTrue(uniform)
        self.assertTrue(all(row["passed"] for row in uniform))
        padding = [row for row in controls["controls"] if row["control_type"] == "PADDING_OR_CHECKSUM_REGION"]
        self.assertTrue(padding[0]["passed"])

    def test_common_shape_control_is_recorded(self):
        train = [
            direct_record("T1", "G1", features={"table_count": 100}),
            direct_record("T2", "G2", features={"table_count": 100}),
        ]
        recognizer = fit_recognizer(train)
        controls = build_negative_controls(train, recognizer)
        common = [row for row in controls["controls"] if row["control_type"] == "COMMON_SHAPE_FALSE_MATCH"]
        self.assertEqual(len(common), 1)
        self.assertEqual(common[0]["source_pin"].split()[0], "1")

    def test_shortlist_is_deterministic_and_non_executing(self):
        train = [
            direct_record("T1", "G1", structural="CLASS_X",
                          features={"table_count": 40, "call_count": 40}),
            direct_record("T2", "G2", structural="CLASS_Y",
                          features={"table_count": 160, "call_count": 160}),
        ]
        holdout = [
            direct_record("H1", "G3", split="holdout", structural="CLASS_X",
                          features={"table_count": 100, "call_count": 100}),
            direct_record("H2", "G4", split="holdout", structural="CLASS_Y",
                          features={"table_count": 120, "call_count": 120}),
        ]
        recognizer = fit_recognizer(train)
        first = build_acquisition_shortlist(train + holdout, recognizer)
        second = build_acquisition_shortlist(train + holdout, recognizer)
        self.assertEqual(sha256_json(first), sha256_json(second))
        self.assertFalse(first["auto_execute"])
        self.assertTrue(all(entry["non_executing"] for entry in first["entries"]))
        self.assertEqual([entry["rank"] for entry in first["entries"]],
                         list(range(1, len(first["entries"]) + 1)))

    def test_benchmark_manifest_and_metrics_reconcile(self):
        images = []
        profiles = []
        for index in range(6):
            image_id = f"IMG{index:02d}"
            images.append(image_row(image_id))
            profiles.append(profile_row(
                image_id,
                table=40 + index * 20,
                call=40 + index * 20,
                strict=40 + index * 20,
                payload=10 + index * 5,
            ))
        result = build_benchmark(images, profiles, holdout_fraction=0.33, seed="bench")
        manifest = result["manifest"]
        metrics = result["metrics"]
        self.assertTrue(manifest["split"]["leakage_check_passed"])
        self.assertEqual(
            manifest["split"]["train_image_count"] + manifest["split"]["holdout_image_count"],
            manifest["corpus"]["image_count"],
        )
        denominators = metrics["metric_denominators"]
        self.assertEqual(
            denominators["answered_count"] + denominators["abstained_count"],
            denominators["evaluable_holdout_count"],
        )
        self.assertEqual(denominators["seen_class_holdout_count"] + denominators["open_set_unseen_class_count"],
                         denominators["evaluable_holdout_count"])

    def test_benchmark_artifact_pins_match_written_bytes(self):
        images = [image_row(f"IMG{index:02d}") for index in range(6)]
        profiles = [profile_row(row["image_id"]) for row in images]
        result = build_benchmark(images, profiles, holdout_fraction=0.33, seed="pins")
        with tempfile.TemporaryDirectory() as directory:
            paths = write_benchmark(directory, result, date_tag="test")
            benchmark = json.loads(Path(paths["benchmark"]).read_text(encoding="utf-8"))
            self.assertEqual(
                set(benchmark["artifact_pins"]),
                {"manifest", "metrics", "controls", "shortlist"},
            )
            for name in ("manifest", "metrics", "controls", "shortlist"):
                pin = benchmark["artifact_pins"][name]
                data = Path(paths[name]).read_bytes()
                self.assertEqual(pin["bytes"], len(data))
                self.assertEqual(pin["sha256"], sha256_file(paths[name]))

    def test_summary_only_images_are_excluded_from_structural_evaluation(self):
        images = [image_row("F1"), image_row("S1")]
        profiles = [
            profile_row("F1"),
            profile_row("S1", basis="SUMMARY_ONLY", table=0, nontrivial=0, helper=0,
                        call=0, resolved=0, geometry=0, strict=0, payload=0),
        ]
        result = build_benchmark(images, profiles, holdout_fraction=0.5, seed="x")
        self.assertEqual(result["manifest"]["corpus"]["summary_only_count"], 1)
        self.assertEqual(result["manifest"]["split"]["excluded_from_structural_evaluation"], 1)


if __name__ == "__main__":
    unittest.main()
