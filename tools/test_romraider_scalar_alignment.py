#!/usr/bin/env python3
"""Synthetic tests for the WO70061 multi-donor scalar safeguards.

Fixtures are built in a temporary directory from the WO70060 acceptance matrix shape;
no project ROM, A2L, XML, register or evidence file is read or written.
"""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import romraider_scalar_alignment as sa

AUDIT_HEADER = ("source_row\tsymbol\tsize\tel19a_addr\tel19a_value\ttier\tconversion\t"
                "function_group\ttarget_address\ttarget_size_bytes\ttarget_extent_in_bounds\t"
                "target_bytes_hex\ttarget_unsigned_be\ttarget_unsigned_comparison\t"
                "scanner_candidate_count_at_address\tscanner_exact_width_match_count\t"
                "xml_fragment_hit_count\txml_fragment_hits\n")

ALIGNMENT_HEADER = "symbol\tdescription\tv6_addr\tsize\tel19a_addr\tel19a_value\ttier\tconversion\tfunction_group\n"

CASES = [
    ("ACC-01", "independent donor"), ("ACC-02", "repeated A2L"),
    ("ACC-03", "exact duplicate image"), ("ACC-04", ">95% near-duplicate"),
    ("ACC-05", "collision"), ("ACC-06", "anchor mismatch"),
    ("ACC-07", "absent/unlinked A2L"), ("ACC-08", "width mismatch"),
    ("ACC-09", "unresolved 4-byte comparison"), ("ACC-10", "shared-layout grouping"),
]

AUDIT_ROWS = [
    # row, symbol, size, addr, value, tier, conversion, group, addr, width, inbounds, hex, unsigned, comparison, cand, exact, xml
    ("2", "mDDSHPTD", "1", "0x848a", "67", "C", "COMP_0211_S", "grp", "0x0848A", "1", "True", "43", "67", "MATCH", "1", "1", "0", "[]"),
    ("3", "mDDSHPTN", "1", "0x848b", "67", "C", "COMP_0211_S", "grp", "0x0848B", "1", "True", "43", "67", "MATCH", "1", "1", "0", "[]"),
    ("4", "mDSHCUT", "1", "0x8550", "10", "A", "COMP_0035", "grp", "0x08550", "1", "True", "0A", "10", "MATCH", "1", "1", "1", "[]"),
    ("5", "mHOSCINT", "4", "0x98e8", "1", "C", "COMP_0001", "grp", "0x098E8", "4", "True",
     "0001EB85", "125829", "UNRESOLVED_SIZE4_TYPE_CONVERSION", "1", "0", "0", "[]"),
    ("6", "mWIDTH", "3", "0x828e", "1", "C", "COMP_0002", "grp", "0x0828E", "3", "True",
     "000001", "1", "UNRESOLVED_UNSUPPORTED_WIDTH", "1", "0", "0", "[]"),
    ("7", "mDUP", "1", "0x9b2e", "2", "B", "COMP_0003", "grp", "0x09B2E", "1", "True", "02", "2", "MATCH", "0", "0", "0", "[]"),
    ("8", "mDUP", "1", "0x9b2e", "3", "B", "COMP_0004", "grp", "0x09B2E", "1", "True", "02", "2", "MATCH", "0", "0", "0", "[]"),
]


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


class Fixture:
    def __init__(self, root: Path, *, pins=None, summary=None, reference_inputs=None):
        self.root = root
        audit = [AUDIT_HEADER] + ["\t".join(row) + "\n" for row in AUDIT_ROWS]
        _write(root / "audit.tsv", "".join(audit))
        alignment = [ALIGNMENT_HEADER] + [
            f"{row[1]}\tdesc\t0x0000\t{row[2]}\t{row[3]}\t{row[4]}\t{row[5]}\t{row[6]}\t{row[7]}\n"
            for row in AUDIT_ROWS
        ]
        _write(root / "alignment.tsv", "".join(alignment))
        acceptance = ["case_id\tcategory\tmatrix_state\tanchor_path\tanchor_blob\tanchor_line\t"
                      "anchor_quote\tsupporting_anchors_json\tobserved\trequired_disposition\t"
                      "vote_eligible\timplementation_check\n"]
        for case_id, category in CASES:
            acceptance.append(f"{case_id}\t{category}\tANCHORED\tCONTROL/WO70060.md\tabc\tL1\t"
                              "quote\t[]\tobserved\trequired\tfalse\tcheck\n")
        _write(root / "acceptance.tsv", "".join(acceptance))
        _write(root / "manifest.json", json.dumps({
            "pinned_target": {"decoded_rom_sha256": sa.__dict__.get("TARGET_SHA", "b" * 64)},
            "extracted_rom_pins": pins if pins is not None else {
                "a" * 64: {"fid": "FID1", "container_sha256": "c1", "source_path": "donor_a.bin"},
                "b2" * 32: {"fid": "FID2", "container_sha256": "c2", "source_path": "donor_b.bin"},
            },
            "reference_index_inputs": reference_inputs or {"a2l": {}},
        }))
        _write(root / "index.json", json.dumps({"summary": summary or {
            "exact_ecuid_to_catalogue_code_links": 0}}))
        self.audit = root / "audit.tsv"
        self.alignment = root / "alignment.tsv"
        self.acceptance = root / "acceptance.tsv"
        self.manifest = root / "manifest.json"
        self.index = root / "index.json"

    def report(self, **kwargs):
        return sa.build_multi_donor_report(
            audit_tsv=self.audit, alignment_tsv=self.alignment,
            acceptance_tsv=self.acceptance, family_manifest=self.manifest,
            family_index=self.index, **kwargs)


class NearDuplicateTests(unittest.TestCase):
    def test_threshold_is_a_review_trigger_only(self):
        left = b"A" * 640 + b"B" * 640
        right = b"A" * 640 + b"B" * 576 + b"C" * 64
        result = sa.near_duplicate_similarity(left, right)
        self.assertTrue(result["comparable"])
        self.assertEqual(result["denominator"], 20)
        self.assertGreaterEqual(result["similarity"], 0.95)
        self.assertTrue(result["trigger"])

    def test_different_length_is_not_comparable(self):
        result = sa.near_duplicate_similarity(b"A" * 100, b"A" * 90)
        self.assertFalse(result["comparable"])
        self.assertFalse(result["trigger"])
        self.assertEqual(result["denominator"], 0)

    def test_low_similarity_does_not_trigger(self):
        left = b"A" * 640
        right = b"Z" * 640
        self.assertFalse(sa.near_duplicate_similarity(left, right)["trigger"])


class IdentityTests(unittest.TestCase):
    def test_no_exact_link_means_no_independent_donor(self):
        evidence, unresolved = sa.build_identity_evidence(
            {"a" * 64: {"fid": "F1", "container_sha256": "c1"},
             "b" * 64: {"fid": "F1", "container_sha256": "c2"}},
            {"exact_ecuid_to_catalogue_code_links": 0})
        self.assertEqual(len(evidence), 2)
        self.assertFalse(any(row["independent"] for row in evidence))
        self.assertIn("identity:exact_ecuid_fid", {row["item_id"] for row in unresolved})

    def test_exact_link_with_distinct_sha_can_be_independent(self):
        evidence, unresolved = sa.build_identity_evidence(
            {"a" * 64: {"fid": "F1", "container_sha256": "c1", "exact_xml_ecuid_link": True},
             "b" * 64: {"fid": "F2", "container_sha256": "c2", "exact_xml_ecuid_link": True}},
            {"exact_ecuid_to_catalogue_code_links": 2})
        self.assertTrue(all(row["independent"] for row in evidence))
        self.assertEqual(unresolved, [])


class CorrelationGroupTests(unittest.TestCase):
    def test_exact_container_duplicate_collapses_to_one_vote(self):
        groups, stats = sa.build_correlation_groups(
            {"a" * 64: {"container_sha256": "same"},
             "b" * 64: {"container_sha256": "same"}}, {})
        self.assertEqual(stats["exact_duplicate_groups"], 1)
        self.assertEqual(groups[0]["vote_weight"], 1)
        self.assertEqual(len(groups[0]["member_ids"]), 2)

    def test_shared_a2l_group_is_one_vote(self):
        groups, stats = sa.build_correlation_groups(
            {}, {"a2l": {"one.a2l": {"git_blob_sha256": "d" * 40,
                                    "specimens": ["x", "y"]}}})
        self.assertEqual(stats["shared_a2l_groups"], 1)
        self.assertEqual(groups[0]["basis"], "shared_a2l")
        self.assertEqual(groups[0]["vote_weight"], 1)


class AlignmentRowTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self._tmp.name))
        self.rows = sa.load_alignment_audit_rows(self.fx.audit)
        self.declarations = sa.build_declarations(self.rows, "blob", "sha")
        self.alignment, self.counts = sa.build_alignment_rows(self.rows, self.declarations)

    def tearDown(self):
        self._tmp.cleanup()

    def test_collision_rows_are_retained(self):
        collisions = [row for row in self.alignment if row["collision_flag"]]
        self.assertEqual(len(collisions), 2)
        self.assertEqual({row["address"] for row in collisions}, {"0x09B2E"})
        self.assertEqual(self.counts["collision_addresses"], 1)

    def test_size4_and_unknown_width_stay_unresolved(self):
        self.assertEqual(self.counts["width_size4_unresolved"], 1)
        self.assertEqual(self.counts["width_unsupported"], 1)
        self.assertFalse(any(row["target_byte_match"] == "MISMATCH" for row in self.alignment))

    def test_donor_labels_are_not_target_proven(self):
        labels = {row["address"]: row["semantic_status"] for row in self.alignment}
        self.assertEqual(labels["0x08550"], "NOT_TARGET_PROVEN")
        self.assertEqual(labels["0x0848A"], "NOT_TARGET_PROVEN")

    def test_aggregation_never_selects_a_winner(self):
        aggregation = sa.build_aggregation(self.rows, [])
        self.assertTrue(all(item["selected_winner"] is None for item in aggregation))
        self.assertTrue(all(item["vote_count"] == 1 for item in aggregation))
        self.assertTrue(all(item["demoted"] for item in aggregation))


class AnchorTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self._tmp.name))
        self.rows = sa.load_alignment_audit_rows(self.fx.audit)

    def tearDown(self):
        self._tmp.cleanup()

    def test_rom_anchors_match_pinned_bytes(self):
        anchors = {row["normalized_address"]: row for row in sa.build_anchor_checks(self.rows)}
        self.assertEqual(anchors["0x0848A"]["target_validation_status"], "MATCH")
        self.assertEqual(anchors["0x0848A"]["target_bytes"], "43")
        self.assertEqual(anchors["0x0848B"]["target_bytes"], "43")
        self.assertEqual(anchors["0x08550"]["target_bytes"], "0A")
        self.assertEqual(anchors["0xFFFF85DF"]["target_validation_status"], "UNRESOLVED")
        self.assertIsNone(anchors["0x08550"]["ram_ea"])

    def test_absent_anchor_is_unresolved_not_guessed(self):
        rows = [row for row in self.rows if row["address"] != "0x08550"]
        anchors = {row["normalized_address"]: row for row in sa.build_anchor_checks(rows)}
        self.assertEqual(anchors["0x08550"]["target_validation_status"],
                         "UNRESOLVED_ABSENT_FROM_PINNED_AUDIT")
        self.assertEqual(anchors["0x08550"]["target_bytes"], "")


class ReportTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_all_ten_acceptance_cases_are_present_and_dispositioned(self):
        report = self.fx.report()
        self.assertEqual([row["case_id"] for row in report["acceptance"]],
                         [f"ACC-{index:02d}" for index in range(1, 11)])
        for row in report["acceptance"]:
            self.assertTrue(row["status"].startswith("PASS"), row["case_id"])
        vote_eligible = {row["case_id"]: row["vote_eligible"] for row in report["acceptance"]}
        self.assertTrue(vote_eligible["ACC-01"])
        self.assertFalse(any(value for case, value in vote_eligible.items() if case != "ACC-01"))

    def test_every_declaration_is_preserved(self):
        report = self.fx.report()
        self.assertEqual(len(report["declarations"]), len(AUDIT_ROWS))
        first = report["declarations"][0]
        self.assertEqual(first["evidence_class"], "donor")
        self.assertFalse(first["is_target_proof"])
        self.assertEqual(first["source_line"], 2)

    def test_repeated_runs_are_byte_identical(self):
        first = json.dumps(self.fx.report(), sort_keys=True)
        second = json.dumps(self.fx.report(), sort_keys=True)
        self.assertEqual(first, second)
        report = json.loads(first)
        run = report["envelope"]["run"]
        body = json.dumps(report, sort_keys=True, separators=(",", ":"))
        without_id = body.replace(run["deterministic_id"], "")
        self.assertEqual(len(run["deterministic_id"]), 64)
        self.assertEqual(run["deterministic_id"],
                         hashlib.sha256((run["run_id"] + without_id).encode("utf-8")).hexdigest())

    def test_missing_source_is_unavailable_not_absent_proof(self):
        report = sa.build_multi_donor_report(
            audit_tsv=self.fx.audit, alignment_tsv=self.fx.alignment,
            acceptance_tsv=self.fx.acceptance, family_manifest=self.fx.manifest,
            family_index=self.fx.index, xml_fragment=Path("/nonexistent/fragment.xml"))
        manifest = {row["source_id"]: row for row in report["envelope"]["source_manifest"]}
        self.assertEqual(manifest["xml_fragment"]["status"], "UNAVAILABLE")
        self.assertIn("absent", manifest["xml_fragment"]["reason"])

    def test_no_independent_vote_and_no_winner_without_identity_links(self):
        report = self.fx.report()
        self.assertFalse(any(row["independent"] for row in report["identity_evidence"]))
        self.assertTrue(all(item["selected_winner"] is None for item in report["aggregation"]))
        self.assertIn("identity:exact_ecuid_fid",
                      {row["item_id"] for row in report["unresolved"]})
        self.assertIn("identity:shared_a2l_linkage",
                      {row["item_id"] for row in report["unresolved"]})

    def test_derived_tsv_header_carries_spec_id(self):
        report = self.fx.report()
        json_path, tsv_path = sa.write_multi_donor_outputs(report, self.fx.root / "out")
        self.assertTrue(json_path.exists() and tsv_path.exists())
        header = tsv_path.read_text(encoding="utf-8").splitlines()[0]
        self.assertIn(sa.SAFEGUARD_SPEC_ID, header)
        self.assertIn(sa.SAFEGUARD_SPEC_ID,
                      json.loads(json_path.read_text(encoding="utf-8"))["envelope"]["spec_id"])


if __name__ == "__main__":
    unittest.main()
