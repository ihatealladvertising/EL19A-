#!/usr/bin/env python3
"""WO70136 Stage 4 validation for donor axis-only / shared-axis reconciliation.

These tests are deliberately strict:

- they recompute the cohort checkpoints independently of the generator helpers,
- they verify donor SHA -> cohort membership against the original staging files,
- they verify row-level traceability and duplicate handling,
- they prove deterministic regeneration by running the full generator twice,
- they prove that a missing staging directory fails loudly instead of silently
  producing empty artifacts.

No golden file is modified here; the expected values are the six values supplied
with the work order.
"""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.append(str(TOOLS_DIR))

import wo70136_donor_axis_qa as gen  # noqa: E402

VERSA_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"

COHORTS = {
    "EE310": {
        "members": [
            "680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f",
        ],
        "expected": (105, 6, 91),
    },
    "EM62B": {
        "members": [
            "67af622b358cbac25f9c8a4fd5fbcb9a04b37c98fe110dfe8f111450f2636495",
        ],
        "expected": (41, 6, 37),
    },
    "Qashqai": {
        "members": [
            "6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2",
        ],
        "expected": (74, 10, 67),
    },
    "CF48D": {
        "members": [
            "fceae3e61f6517b1eb287c4938984498bfa5164688c3985d98baeeaaf52b04f1",
        ],
        "expected": (37, 3, 32),
    },
    "Juke": {
        "members": [
            "4bcde3a7cab646917509beea312aa15eedfb23a59e1e5c43526eae9b0fa3fba0",
        ],
        "expected": (57, 6, 39),
    },
    "2JCSXKDF": {
        "members": [
            "017ce6492800fa39c043fb98045e4e0fb24ba437845f0435b9bbc29c33d88dc0",
            "6bba39f09de218e8f419aa727c32f1d8d6d3bf3b8cf9223437b4dff8739d4f6d",
        ],
        "expected": (156, 10, 65),
    },
}


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_tsv(path: pathlib.Path):
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def independent_recompute(tsv_rows, members):
    """Recompute a cohort checkpoint with no generator code paths involved."""
    member_set = set(members)
    exact = incomplete = 0
    targets = set()
    for row in tsv_rows:
        if row["donor_decoded_sha256"].strip() not in member_set:
            continue
        category = row["match_category"]
        if category == "exact_table_and_axes":
            exact += 1
        elif category == "exact_table_incomplete_axes":
            incomplete += 1
        targets.add(int(row["target_address_hex"], 16))
    return exact, incomplete, len(targets)


class WO70136GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not gen.DEFAULT_STAGING.is_dir():
            raise unittest.SkipTest(
                f"external WO70136 staging directory unavailable: {gen.DEFAULT_STAGING}"
            )
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="wo70136-test-"))
        cls.out = cls.tmp / "artifacts"

        # First full regeneration.
        cls.first = gen.run(gen.DEFAULT_STAGING, write_outputs=True, output_dir=cls.out)
        cls.first_hashes = {
            key: sha256_file(pathlib.Path(path))
            for key, path in cls.first["paths"].items()
        }

        # Second full regeneration into the same directory proves determinism.
        cls.second = gen.run(gen.DEFAULT_STAGING, write_outputs=True, output_dir=cls.out)
        cls.second_hashes = {
            key: sha256_file(pathlib.Path(path))
            for key, path in cls.second["paths"].items()
        }

        cls.manifest = json.loads(
            (cls.out / pathlib.Path(cls.first["paths"]["manifest"]).name).read_text(
                encoding="utf-8"
            )
        )
        cls.aggregates = json.loads(
            (cls.out / pathlib.Path(cls.first["paths"]["aggregates_json"]).name).read_text(
                encoding="utf-8"
            )
        )
        cls.axis_only = read_tsv(
            cls.out / pathlib.Path(cls.first["paths"]["axis_only"]).name
        )
        cls.qa_rows = read_tsv(
            cls.out / pathlib.Path(cls.first["paths"]["shared_axis_qa"]).name
        )
        cls.reconciliation = read_tsv(
            cls.out / pathlib.Path(cls.first["paths"]["reconciliation"]).name
        )
        cls.membership = read_tsv(
            cls.out / pathlib.Path(cls.first["paths"]["membership"]).name
        )
        cls.inventory = read_tsv(
            cls.out / pathlib.Path(cls.first["paths"]["source_inventory"]).name
        )
        cls.tsv_rows = read_tsv(gen.TSV_PATH)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # -- Stage 2: aggregates -------------------------------------------------
    def test_all_six_checkpoints_reproduced(self):
        checkpoints = {c["cohort"]: c for c in self.aggregates["checkpoints"]}
        self.assertEqual(set(checkpoints), set(COHORTS))
        for name, spec in COHORTS.items():
            cp = checkpoints[name]
            expected_exact, expected_incomplete, expected_distinct = spec["expected"]
            self.assertEqual(cp["expected_exact_table_and_axes"], expected_exact)
            self.assertEqual(cp["expected_exact_table_incomplete_axes"], expected_incomplete)
            self.assertEqual(cp["expected_distinct_unmapped_targets"], expected_distinct)
            self.assertEqual(
                (
                    cp["computed_exact_table_and_axes"],
                    cp["computed_exact_table_incomplete_axes"],
                    cp["computed_distinct_unmapped_targets"],
                ),
                spec["expected"],
                f"{name} checkpoint drifted",
            )
            self.assertEqual(cp["status"], "REPRODUCED")

    def test_independent_recompute_matches_every_checkpoint(self):
        for name, spec in COHORTS.items():
            with self.subTest(cohort=name):
                self.assertEqual(
                    independent_recompute(self.tsv_rows, spec["members"]),
                    spec["expected"],
                )

    def test_combined_cohort_uses_defined_member_set_not_blind_sum(self):
        rows = self.aggregates["cohorts"]
        combined = next(c for c in rows if c["cohort"] == "2JCSXKDF")
        self.assertEqual(combined["member_count"], 2)
        self.assertEqual(
            {m["donor_decoded_sha256"] for m in combined["members"]},
            set(COHORTS["2JCSXKDF"]["members"]),
        )
        # exact/incomplete happen to be additive for this pair, but distinct
        # targets must be a union, never 91+91 or 78+78.
        self.assertEqual(combined["aggregate"]["exact_table_and_axes"], 156)
        self.assertEqual(combined["aggregate"]["distinct_unmapped_targets"], 65)
        self.assertNotEqual(combined["aggregate"]["distinct_unmapped_targets"], 78)
        self.assertNotEqual(combined["aggregate"]["distinct_unmapped_targets"], 156)

    def test_count_semantics_are_not_additive(self):
        for cohort in self.aggregates["cohorts"]:
            agg = cohort["aggregate"]
            self.assertEqual(
                agg["exact_table_and_axes"]
                + agg["exact_table_incomplete_axes"]
                + agg["geometry_or_representation_conflict"]
                + agg["no_match"],
                agg["target_rows"],
                f"{cohort['cohort']} row categories do not partition target rows",
            )
            self.assertLessEqual(agg["distinct_unmapped_targets"], agg["target_rows"])

    def test_tsv_identity_and_size(self):
        self.assertEqual(len(self.tsv_rows), 2431)
        self.assertEqual(self.aggregates["source_tsv"]["data_rows"], 2431)
        self.assertEqual(self.aggregates["source_tsv"]["sha256"], sha256_file(gen.TSV_PATH))
        self.assertEqual(self.aggregates["total_unmapped_targets"], 167)

    # -- Stage 3/4: donor SHA membership ------------------------------------
    def test_donor_sha_cohort_membership(self):
        self.assertEqual(len(self.membership), 7)
        for row in self.membership:
            with self.subTest(cohort=row["cohort"], sha=row["donor_short_sha12"]):
                self.assertIn(row["donor_decoded_sha256"], COHORTS[row["cohort"]]["members"])
                self.assertRegex(row["donor_decoded_sha256"], r"^[0-9a-f]{64}$")
                self.assertEqual(row["status"], "OK")
                self.assertNotIn("MISSING", row["identity_checks"])
                compare_path = gen.DEFAULT_STAGING / row["compare_file"]
                self.assertTrue(compare_path.is_file())
                self.assertEqual(sha256_file(compare_path), row["compare_file_sha256"])
                profile_path = gen.DEFAULT_STAGING / row["profile_file"]
                self.assertTrue(profile_path.is_file())
                self.assertEqual(sha256_file(profile_path), row["profile_file_sha256"])
                # The donor SHA must be the compare file's sha256_b.
                compare = json.loads(compare_path.read_text(encoding="utf-8"))
                self.assertEqual(
                    compare["pairwise_comparisons"][0]["sha256_b"],
                    row["donor_decoded_sha256"],
                )
                profile = json.loads(profile_path.read_text(encoding="utf-8"))
                self.assertEqual(
                    gen.profile_decoded_sha(profile), row["donor_decoded_sha256"]
                )

    # -- Stage 1/3: axis record classification ------------------------------
    def test_classification_totals(self):
        ax = self.manifest["axis_records"]
        self.assertEqual(ax["total_axis_vector_matches"], 3612)
        self.assertEqual(sum(ax["classification_counts"].values()), 3612)
        self.assertEqual(ax["classification_counts"]["axis_only"], 2077)
        self.assertEqual(ax["classification_counts"]["exact_table_and_axes"], 1526)
        self.assertEqual(ax["classification_counts"]["incomplete_axis"], 9)
        self.assertEqual(ax["incomplete_axis_relationships"], 609)
        self.assertEqual(len(self.axis_only), 2077)
        self.assertEqual(len(self.qa_rows), 3612 + 609)

    def test_every_axis_only_row_is_fully_traceable(self):
        source_by_name = {r["source_file"]: r for r in self.inventory}
        for row in self.axis_only:
            with self.subTest(record=row["record_id"]):
                self.assertEqual(row["classification"], "axis_only")
                self.assertEqual(row["semantic_equivalence_asserted"], "False")
                self.assertEqual(row["is_target_proof"], "False")
                self.assertEqual(row["target_decoded_sha256"], VERSA_SHA256)
                self.assertRegex(row["donor_decoded_sha256"], r"^[0-9a-f]{64}$")
                self.assertRegex(row["target_axis_address_hex"], r"^0x[0-9A-F]{5}$")
                self.assertRegex(row["donor_axis_address_hex"], r"^0x[0-9A-F]{5}$")
                self.assertTrue(json.loads(row["target_axis_values_json"]))
                self.assertTrue(json.loads(row["donor_axis_values_json"]))
                self.assertEqual(
                    row["target_axis_payload_sha256"], row["donor_axis_payload_sha256"]
                )
                self.assertEqual(row["match_basis"], "axis_payload_sha256+count+type_identical")
                source = source_by_name[row["source_compare_file"]]
                self.assertEqual(source["sha256"], row["source_compare_file_sha256"])
                self.assertEqual(source["compare_sha256_b_donor"], row["donor_decoded_sha256"])
                int(row["source_record_index"])
                self.assertTrue(row["source_record_path"].startswith("pairwise_comparisons[0].axis_matches["))

    def test_axis_role_and_conversion_are_not_fabricated(self):
        for row in self.axis_only:
            self.assertIn(row["target_axis_role"], {"axis1", "axis2", "axis1+axis2", "unresolved_role"})
            self.assertEqual(
                row["target_axis_conversion_status"],
                "unavailable_binary_profile_has_no_compu_method",
            )
            self.assertIn("COMPU", row["unresolved_fields"])

    # -- duplicate detection -------------------------------------------------
    def test_record_ids_are_unique_and_no_duplicates_reported(self):
        ids = [r["record_id"] for r in self.axis_only]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(self.manifest["axis_records"]["duplicates_excluded"], 0)
        self.assertEqual(self.manifest["axis_records"]["duplicate_records"], [])
        # Record identity is a pure function of the canonical payload.
        sample = {
            "donor": "a" * 64,
            "source": "compare_x.json",
            "index": 1,
            "target_axis": 1,
            "donor_axis": 2,
            "payload": "b" * 64,
        }
        self.assertEqual(gen.record_id("AX", sample), gen.record_id("AX", dict(sample)))

    # -- published count reconciliation -------------------------------------
    def test_published_shared_axis_counts_reconcile_with_zero_mismatches(self):
        self.assertEqual(self.manifest["reconciliation"]["mismatches"], 0)
        # The published column is per (donor, target), repeated on every donor
        # table row that maps to that target, so dedupe before summing.
        published_by_pair = {}
        for row in self.tsv_rows:
            sha = row["donor_decoded_sha256"].strip()
            if not sha:
                continue
            key = (sha, int(row["target_address_hex"], 16))
            published_by_pair.setdefault(key, int(row["shared_axis_count_for_target"] or 0))
        published_sum = sum(published_by_pair.values())
        self.assertEqual(
            self.manifest["axis_records"]["published_target_level_count_sum"],
            published_sum,
        )
        # The raw row sum is intentionally larger: the column is not additive
        # across table rows.
        self.assertGreater(
            sum(int(r["shared_axis_count_for_target"] or 0) for r in self.tsv_rows),
            published_sum,
        )
        exact = [r for r in self.reconciliation if r["status"] == "exact_match"]
        self.assertTrue(exact)
        for row in exact:
            self.assertEqual(
                int(row["published_shared_axis_count"]),
                int(row["recomputed_axis_record_memberships"]),
            )
        self.assertFalse([r for r in self.reconciliation if r["status"] == "MISMATCH"])

    # -- output integrity and determinism -----------------------------------
    def test_deterministic_regeneration_twice(self):
        self.assertEqual(self.first_hashes, self.second_hashes)
        self.assertEqual(
            self.first["manifest"]["cohort_aggregates"],
            self.second["manifest"]["cohort_aggregates"],
        )

    def test_manifest_output_hashes_match_files(self):
        for entry in self.manifest["outputs"]:
            path = self.out / pathlib.Path(entry["path"]).name
            self.assertTrue(path.is_file(), entry["path"])
            self.assertEqual(sha256_file(path), entry["sha256"], entry["path"])
            self.assertEqual(path.stat().st_size, entry["bytes"], entry["path"])

    def test_source_inventory_preserves_originals(self):
        self.assertEqual(len(self.inventory), 78)
        self.assertEqual(
            sum(1 for r in self.inventory if r["source_role"] == "compare_json"), 36
        )
        self.assertEqual(
            sum(1 for r in self.inventory if r["source_role"] == "profile_json"), 37
        )
        self.assertEqual(self.manifest["source_inventory"]["distinct_compare_donor_shas"], 36)
        duplicates = [r for r in self.inventory if r["duplicate_of"]]
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(duplicates[0]["status"], "DUPLICATE_PROFILE_CONTENT")
        # Independently re-hash a sample of originals; they must be unchanged.
        for name in (
            "batch1_compare_manifest.json",
            "compare_680be19d_23710_EE310_07_C11_MR18DE_MT_vs_versa.json",
            "profile_fceae3e6_CF48D.json",
        ):
            row = next(r for r in self.inventory if r["source_file"] == name)
            self.assertEqual(sha256_file(gen.DEFAULT_STAGING / name), row["sha256"])
            self.assertEqual((gen.DEFAULT_STAGING / name).stat().st_size, int(row["size_bytes"]))

    # -- cross-work-order consistency ---------------------------------------
    def test_wo90027_stage2_cross_check(self):
        qa_path = (
            REPO_ROOT
            / "EVIDENCE"
            / "NISSAN_ROM_FAMILY_INDEX"
            / "PROFILED_DONOR_VERSA_MATCHES_2026-12-03_QA_V1.json"
        )
        if not qa_path.exists():
            self.skipTest("WO90027 corrected aggregate artifact is not present")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))
        self.assertEqual(
            qa["qa_reconciliation"]["shared_axes_only"]["status"],
            "PENDING_ORIGINAL_COMPARE_PROFILE_RECORDS",
        )
        ours = {
            frozenset(m["donor_decoded_sha256"] for m in c["members"]): c
            for c in self.aggregates["cohorts"]
        }
        matched = 0
        for qa_cohort in qa["cohort_evaluation"]["cohorts"]:
            member_set = frozenset(m["decoded_sha256"] for m in qa_cohort["members"])
            if member_set not in ours:
                continue
            matched += 1
            ours_cohort = ours[member_set]
            for field in (
                "exact_table_and_axes",
                "exact_table_incomplete_axes",
                "geometry_or_representation_conflict",
                "distinct_unmapped_targets",
            ):
                self.assertEqual(
                    ours_cohort["aggregate"][field],
                    qa_cohort["aggregate"][field],
                    f"{ours_cohort['cohort']} {field} disagrees with WO90027",
                )
        self.assertEqual(matched, 6)

class WO70136FailureHandlingTests(unittest.TestCase):
    # -- failure handling ----------------------------------------------------
    def test_missing_staging_directory_fails_loudly(self):
        with tempfile.TemporaryDirectory(prefix="wo70136-missing-") as tmpdir:
            missing = pathlib.Path(tmpdir) / "does-not-exist"
            with self.assertRaises(FileNotFoundError) as ctx:
                gen.run(missing, write_outputs=False)
            self.assertIn("WO70136", str(ctx.exception))
            self.assertEqual(
                gen.main(["--staging-dir", str(missing), "--check"]),
                2,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
