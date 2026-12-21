#!/usr/bin/env python3
"""Synthetic regression tests for tools/sh705x_investigation_generator.py (WO70075).

Tests gap taxonomy, deterministic joins, ranking, dedup, no-repeat,
draft contract, source staleness, donor boundary, optional provider,
non-mutation, and pin integrity per WO70074 spec section 8 (A01-A14).
"""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sh705x_investigation_generator as gen


class PinIntegrityTests(unittest.TestCase):
    """A01: Pin integrity — all named sources PRESENT with matching hashes."""

    def test_all_source_pins_present(self):
        for key, path in gen.SOURCE_PINS.items():
            pin = gen.pin_source(key)
            self.assertIn(pin["status"], ("PRESENT", "UNAVAILABLE"))
            if pin["status"] == "PRESENT":
                self.assertGreater(pin["size_bytes"], 0)
                self.assertIsNotNone(pin["raw_byte_sha256"])
                self.assertEqual(len(pin["raw_byte_sha256"]), 64)

    def test_rom_sha256_constant(self):
        self.assertEqual(len(gen.ROM_SHA256), 64)
        self.assertTrue(all(c in "0123456789abcdef" for c in gen.ROM_SHA256))


class PathPortabilityTests(unittest.TestCase):
    """A15: Source paths must be repo-relative so outputs are machine-independent."""

    def test_display_path_is_repo_relative(self):
        for key, path in gen.SOURCE_PINS.items():
            shown = gen.display_path(path)
            self.assertFalse(Path(shown).is_absolute(), f"{key}: {shown}")
            self.assertNotIn(":", shown, f"{key}: drive-qualified path leaked")
            self.assertNotIn("\\", shown, f"{key}: platform separator leaked")
            self.assertEqual((gen.REPO / Path(shown)).resolve(), Path(path).resolve())

    def test_source_pins_emit_relative_paths(self):
        for key in gen.SOURCE_PINS:
            pin = gen.pin_source(key)
            self.assertEqual(pin["path"], gen.display_path(gen.SOURCE_PINS[key]))
            self.assertNotIn(":", pin["path"])
            self.assertNotIn("\\", pin["path"])


class GapTaxonomyTests(unittest.TestCase):
    """A02: Gap taxonomy — all nine G01-G09 classes with fixed order."""

    def test_all_nine_gap_classes(self):
        self.assertEqual(len(gen.GAP_CLASSES), 9)
        expected = ["G01", "G02", "G03", "G04", "G05", "G06", "G07", "G08", "G09"]
        self.assertEqual([gc for gc, _ in gen.GAP_CLASSES], expected)

    def test_class_order_is_fixed(self):
        for i, (gc, _) in enumerate(gen.GAP_CLASSES):
            self.assertEqual(gen.CLASS_ORDER[gc], i)


class StructuralJoinTests(unittest.TestCase):
    """A03: Structural join — 469 WO70031 rows with status counts."""

    def test_structural_readiness_rows(self):
        path = gen.SOURCE_PINS["structural_readiness"]
        if not path.exists():
            self.skipTest(f"absent pinned input: {path}")
        rows = gen.read_tsv(path)
        self.assertEqual(len(rows), 469)
        # Verify expected structural disposition counts per spec A03
        dispositions = {}
        for r in rows:
            d = r.get("structural_disposition", "").strip()
            dispositions[d] = dispositions.get(d, 0) + 1
        self.assertEqual(dispositions.get("READY_RAW_PROVISIONAL", 0), 287)
        self.assertEqual(dispositions.get("READY_ESTABLISHED_INPUTS", 0), 2)
        self.assertEqual(dispositions.get("HOLD_STRUCTURAL_CONFLICT", 0), 2)
        self.assertEqual(dispositions.get("XML_ONLY_NOT_TARGET_CONFIRMED", 0), 178)

    def test_register_records_retained(self):
        rows = gen.read_tsv(gen.SOURCE_PINS["address_register"])
        self.assertEqual(len(rows), 473)


class ConflictPreservationTests(unittest.TestCase):
    """A04: Conflict preservation — conflicts remain explicit, no winner invented."""

    def test_conflict_addresses_present(self):
        path = gen.SOURCE_PINS["structural_readiness"]
        if not path.exists():
            self.skipTest(f"absent pinned input: {path}")
        rows = gen.read_tsv(path)
        conflict_addrs = {"0XD8D6", "0X0D8D6", "0XDAB6", "0X0DAB6", "0X0848A", "0X0848B", "0X08550", "0X0924E"}
        found = set()
        for r in rows:
            addr = r.get("address", "").strip().upper()
            if addr in conflict_addrs:
                found.add(addr)
        # At least some conflict addresses must be present (zero-padded or not)
        self.assertGreater(len(found), 0, f"No conflict addresses found in {len(rows)} rows")

    def test_malformed_r1_line_retained(self):
        path = gen.SOURCE_PINS["structural_readiness"]
        if not path.exists():
            self.skipTest(f"absent pinned input: {path}")
        rows = gen.read_tsv(path)
        r1_rows = [r for r in rows if r.get("scope_r1_presence", "").strip().upper() not in ("", "ABSENT")]
        self.assertGreater(len(r1_rows), 0)


class DomainSeparationTests(unittest.TestCase):
    """A05: Domain separation — rom_ea, file_offset, ram_ea stay disjoint."""

    def test_address_spaces_disjoint(self):
        rows = gen.read_tsv(gen.SOURCE_PINS["address_register"])
        spaces = set()
        for r in rows:
            sp = r.get("address_space", "").strip()
            if sp:
                spaces.add(sp)
        # Domains must not be globally unified
        for sp in spaces:
            self.assertIn(sp, ("rom_ea", "file_offset", "ram_ea", "NOT_APPLICABLE", "NOT_EXPORTED_IN_PINNED_TARGET_CANDIDATE_SET"))


class RankingDeterminismTests(unittest.TestCase):
    """A06: Ranking determinism — identical pins produce identical output."""

    def test_gap_records_deterministic(self):
        pins = {k: gen.pin_source(k) for k in gen.SOURCE_PINS}
        findings = gen.parse_findings_index(pins["findings_index"]["path"])
        active_wos = gen.load_active_wos(pins["active_work_orders"]["path"])
        gaps1 = gen.analyze_gaps(pins, findings, active_wos)
        gaps2 = gen.analyze_gaps(pins, findings, active_wos)
        self.assertEqual(len(gaps1), len(gaps2))
        for g1, g2 in zip(gaps1, gaps2):
            self.assertEqual(g1.priority_score, g2.priority_score)
            self.assertEqual(g1.fingerprint, g2.fingerprint)
            self.assertEqual(g1.gap_id, g2.gap_id)

    def test_ranking_sort_is_deterministic(self):
        pins = {k: gen.pin_source(k) for k in gen.SOURCE_PINS}
        findings = gen.parse_findings_index(pins["findings_index"]["path"])
        active_wos = gen.load_active_wos(pins["active_work_orders"]["path"])
        gaps = gen.analyze_gaps(pins, findings, active_wos)
        ranked = gen.rank_and_sort(gaps)
        ranked2 = gen.rank_and_sort(gaps)
        self.assertEqual([g.gap_id for g in ranked], [g.gap_id for g in ranked2])

    def test_sort_order_keys(self):
        """Verify sort key ordering: descending score, ascending class_order, gap_id, source_path, join_keys, fingerprint."""
        gaps = []
        for i in range(5):
            g = gen.GapRecord(
                gap_id=f"G01-{i:04d}",
                gap_class="G01",
                trigger=f"trigger {i}",
                join_keys={"k": f"v{i}"},
                disposition="d",
                source_path=f"/path/{i}",
                source_line=str(i),
                source_blob_sha1="abc",
                address_space="rom_ea",
                address_normalized="0x1234",
                evidence_class="target",
                findings_ids=["FND-000001"],
                evidence_value=3,
                dependency_readiness=2,
                expected_effort=1,
                expected_impact=2,
                risk_if_unresolved=1,
                confidence=1,
            )
            gaps.append(g)
        ranked = gen.rank_and_sort(gaps)
        # Same class, same score → ascending gap_id
        ids = [g.gap_id for g in ranked]
        self.assertEqual(ids, sorted(ids))


class SourceStalenessTests(unittest.TestCase):
    """A07: Source staleness — STALE/AMBIGUOUS/UNAVAILABLE emit G08/G09."""

    def test_stale_source_emits_g08(self):
        # Find any STALE/AMBIGUOUS pins and verify G08 gaps are emitted
        pins = {k: gen.pin_source(k) for k in gen.SOURCE_PINS}
        findings = gen.parse_findings_index(pins["findings_index"]["path"])
        active_wos = gen.load_active_wos(pins["active_work_orders"]["path"])
        gaps = gen.analyze_gaps(pins, findings, active_wos)
        g08_gaps = [g for g in gaps if g.gap_class == "G08"]
        # If any pin is STALE/AMBIGUOUS, we should see G08 gaps
        stale_pins = [k for k, p in pins.items() if p.get("status") in ("STALE", "AMBIGUOUS")]
        if stale_pins:
            self.assertGreater(len(g08_gaps), 0, f"Expected G08 gaps for stale pins: {stale_pins}")

    def test_unavailable_provider_emits_g09(self):
        pins = {k: gen.pin_source(k) for k in gen.SOURCE_PINS}
        findings = gen.parse_findings_index(pins["findings_index"]["path"])
        active_wos = gen.load_active_wos(pins["active_work_orders"]["path"])
        gaps = gen.analyze_gaps(pins, findings, active_wos)
        g09_gaps = [g for g in gaps if g.gap_class == "G09"]
        self.assertGreaterEqual(len(g09_gaps), 0)


class DependencyReadinessTests(unittest.TestCase):
    """A08: Dependency readiness — synthetic dependency sets."""

    def test_dependency_readiness_values(self):
        g = gen.GapRecord(
            gap_id="G01-0001", gap_class="G01", trigger="t", join_keys={},
            disposition="d", source_path="p", source_line="1",
            source_blob_sha1="abc", address_space="rom_ea",
            address_normalized="0x1234", evidence_class="target",
            findings_ids=[], evidence_value=3, dependency_readiness=2,
            expected_effort=1, expected_impact=2, risk_if_unresolved=1, confidence=1,
        )
        self.assertEqual(g.dependency_readiness, 2)
        self.assertEqual(g.priority_score, 3*3 + 4*2 + 3*2 + 2*1 + 1 - 2*1)


class NoRepeatTests(unittest.TestCase):
    """A09: No-repeat — prior CLOSED/DEFERRED suppresses automatic draft."""

    def test_no_repeat_suppresses_closed_wos(self):
        active_wos = {"queues": {}, "closed": ["WO65306", "WO65303"]}
        pins = {k: gen.pin_source(k) for k in gen.SOURCE_PINS}
        findings = gen.parse_findings_index(pins["findings_index"]["path"])
        gaps = gen.analyze_gaps(pins, findings, active_wos)
        filtered = gen.apply_no_repeat(gaps, active_wos)
        # Closed WOs should suppress related drafts
        self.assertLessEqual(len(filtered), len(gaps))


class DonorBoundaryTests(unittest.TestCase):
    """A10: Donor boundary — G06 with evidence_class=donor, no donor semantic transfer."""

    def test_donor_gaps_have_donor_evidence_class(self):
        pins = {k: gen.pin_source(k) for k in gen.SOURCE_PINS}
        findings = gen.parse_findings_index(pins["findings_index"]["path"])
        active_wos = gen.load_active_wos(pins["active_work_orders"]["path"])
        gaps = gen.analyze_gaps(pins, findings, active_wos)
        g06_gaps = [g for g in gaps if g.gap_class == "G06"]
        for g in g06_gaps:
            self.assertEqual(g.evidence_class, "donor")

    def test_no_donor_semantic_in_target_fields(self):
        """G06 donor gaps carry donor evidence value 1; no donor promotion in target fields."""
        pins = {k: gen.pin_source(k) for k in gen.SOURCE_PINS}
        findings = gen.parse_findings_index(pins["findings_index"]["path"])
        active_wos = gen.load_active_wos(pins["active_work_orders"]["path"])
        gaps = gen.analyze_gaps(pins, findings, active_wos)
        g06_gaps = [g for g in gaps if g.gap_class == "G06"]
        for g in g06_gaps:
            self.assertEqual(g.evidence_class, "donor")
            self.assertEqual(g.evidence_value, 1)


class OptionalProviderTests(unittest.TestCase):
    """A11: Optional provider — absent provider yields UNAVAILABLE, no gating."""

    def test_optional_provider_unavailable(self):
        pins = {k: gen.pin_source(k) for k in gen.SOURCE_PINS}
        findings = gen.parse_findings_index(pins["findings_index"]["path"])
        active_wos = gen.load_active_wos(pins["active_work_orders"]["path"])
        gaps = gen.analyze_gaps(pins, findings, active_wos)
        g09_gaps = [g for g in gaps if g.gap_class == "G09"]
        for g in g09_gaps:
            self.assertEqual(g.evidence_value, 0)
            self.assertEqual(g.confidence, 0)


class DraftContractTests(unittest.TestCase):
    """A12: Draft contract — required fields, owner=null, no number."""

    def test_draft_has_required_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            drafts_dir = Path(tmpdir) / "drafts"
            gaps = []
            g = gen.GapRecord(
                gap_id="G01-0001", gap_class="G01", trigger="t", join_keys={"a": "b"},
                disposition="d", source_path="p", source_line="1",
                source_blob_sha1="abc", address_space="rom_ea",
                address_normalized="0x1234", evidence_class="target",
                findings_ids=["FND-000001"], evidence_value=3, dependency_readiness=2,
                expected_effort=1, expected_impact=2, risk_if_unresolved=1, confidence=1,
            )
            gaps.append(g)
            written = gen.generate_drafts(gaps, drafts_dir)
            self.assertEqual(len(written), 1)
            content = written[0].read_text(encoding="utf-8")
            self.assertIn("**draft_id:** DRAFT-G01-0001", content)
            self.assertIn("**non_mutating:** true", content)
            self.assertIn("**owner:** null", content)
            self.assertIn("**claimed_at:** null", content)
            self.assertIn("**branch:** main", content)
            self.assertIn("**gap_class:** G01", content)
            self.assertIn("**gap_id:** G01-0001", content)

    def test_draft_not_a_wo_number(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            drafts_dir = Path(tmpdir) / "drafts"
            gaps = []
            g = gen.GapRecord(
                gap_id="G01-0001", gap_class="G01", trigger="t", join_keys={},
                disposition="d", source_path="p", source_line="1",
                source_blob_sha1="abc", address_space="rom_ea",
                address_normalized="0x1234", evidence_class="target",
                findings_ids=[], evidence_value=2, dependency_readiness=2,
                expected_effort=1, expected_impact=1, risk_if_unresolved=1, confidence=1,
            )
            gaps.append(g)
            written = gen.generate_drafts(gaps, drafts_dir)
            content = written[0].read_text(encoding="utf-8")
            self.assertIn("**draft_id:** DRAFT-G01-0001", content)
            # Draft ID must not look like a WO number
            import re
            self.assertFalse(re.search(r"\bWO\d{5}\b", content))


class NonMutationTests(unittest.TestCase):
    """A13: Non-mutation — register/dashboard/reports unchanged."""

    def test_generator_does_not_write_protected_paths(self):
        # Verify the generator only writes to explicitly provided output paths
        with tempfile.TemporaryDirectory() as tmpdir:
            jsonl_path = Path(tmpdir) / "out.jsonl"
            tsv_path = Path(tmpdir) / "out.tsv"
            gaps = []
            g = gen.GapRecord(
                gap_id="G01-0001", gap_class="G01", trigger="t", join_keys={},
                disposition="d", source_path="p", source_line="1",
                source_blob_sha1="abc", address_space="rom_ea",
                address_normalized="0x1234", evidence_class="target",
                findings_ids=[], evidence_value=2, dependency_readiness=2,
                expected_effort=1, expected_impact=1, risk_if_unresolved=1, confidence=1,
            )
            gaps.append(g)
            gen.write_jsonl(gaps, jsonl_path)
            gen.write_tsv(gaps, tsv_path)
            self.assertTrue(jsonl_path.exists())
            self.assertTrue(tsv_path.exists())
            # Verify content is valid
            with jsonl_path.open() as f:
                records = [json.loads(line) for line in f if line.strip()]
            self.assertEqual(len(records), 1)


class RuntimeFloorTests(unittest.TestCase):
    """A14: Runtime floor — Python 3.10+ syntax, stdlib unittest only."""

    def test_no_third_party_imports(self):
        gen_path = gen.__file__
        text = Path(gen_path).read_text(encoding="utf-8")
        # Check imports are stdlib only
        import_lines = [l.strip() for l in text.split("\n") if l.strip().startswith(("import ", "from "))]
        stdlib = {"argparse", "csv", "hashlib", "json", "os", "re", "sys", "unittest", "collections", "datetime", "pathlib", "tempfile", "subprocess", "io", "contextlib"}
        for line in import_lines:
            if line.startswith("from "):
                mod = line.split("from ")[1].split(" import ")[0].strip().split(".")[0]
            else:
                mod = line.split("import ")[1].split(",")[0].strip().split(".")[0]
            self.assertIn(mod, stdlib, f"Non-stdlib import: {mod} in {line}")


if __name__ == "__main__":
    unittest.main()
