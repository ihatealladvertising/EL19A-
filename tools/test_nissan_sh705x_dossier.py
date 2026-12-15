#!/usr/bin/env python3
"""Bounded synthetic tests for tools/nissan_sh705x_dossier.py (WO70059).

Covers the WO70057 contract probes and the T01-T12 matrix in
CONTROL/WORKBENCH_DOSSIER_CONTRACT.md §9. Every fixture is synthetic and lives in a
temporary directory; no project ROM, index or evidence file is read or written.
"""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import nissan_sh705x_dossier as dossier

REGISTER_PATH = "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json"
CROSSWALK_PATH = "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv"
TRACE_DIR = "EVIDENCE/READER_TRACE_V0_1"
SCOPE_PATH = "CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R1.csv"

REGISTER_ROW = {
    "address": "0x848A",
    "address_normalized": "0x0000848A",
    "address_space": "NOT_EXPORTED_IN_PINNED_TARGET_CANDIDATE_SET",
    "registry_id": "NOT_EXPORTED_IN_PINNED_TARGET_CANDIDATE_SET:0x0000848A",
    "registry_record_class": "DEFINITION_ONLY_REFERENCE",
    "registry_status": "DEFINITION_ONLY_NOT_TARGET_CONFIRMED",
    "record_class": "DEFINITION_XML_ONLY_NOT_IN_TARGET_EXPORT",
    "pending_work_order": "WO70050",
    "findings_record_ids": "FND-000004; REC-000004",
    "findings_presence": "TRUE",
    "payload_sha256": "",
}


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_fixture(root: Path, *, register_rows=None, crosswalk_rows=None,
                  traces=None, include_index=True, include_xml=True,
                  cited_scope_sha=None, broken_register=False) -> Path:
    register = {
        "schema": "el19a-calibration-address-register",
        "schema_version": "1.0.0",
        "register_id": "synthetic",
        "target": {"rom_sha256": dossier.EL19A_PINNED_SHA256},
        "counts": {},
        "records": register_rows if register_rows is not None else [dict(REGISTER_ROW)],
    }
    register["records"] = [dict(r) for r in register["records"]]
    if broken_register:
        _write(root / REGISTER_PATH, "{not json")
    else:
        (root / REGISTER_PATH).parent.mkdir(parents=True, exist_ok=True)
        (root / REGISTER_PATH).write_text(json.dumps(register), encoding="utf-8")

    header = ("source_id\tsource_path\tsource_git_blob_sha\tsource_line\tsource_record_id\t"
              "source_record_class\traw_address\taddress_normalized\taddress_role\t"
              "parent_raw_address\tparent_address_normalized\tdonor_raw_address\t"
              "donor_address_normalized\tobject_name\tobject_description\tcategory\t"
              "storage_type\tendian\tgeometry\textent\tscaling\trelease_disposition\t"
              "source_status\tparse_status\tparsed_fields_json\traw_record\n")
    if crosswalk_rows is None:
        crosswalk_rows = [
            {"source_id": "scope_r1", "source_path": SCOPE_PATH,
             "source_git_blob_sha": cited_scope_sha or "", "raw_address": "0x0848A",
             "address_normalized": "0x0000848A", "object_name": "Throttle Reduction Rate",
             "storage_type": "uint8", "geometry": "1D scalar (1x1)",
             "extent": "0x0848A-0x0848A (1 B)", "scaling": "Percent_ThrottleReduction"},
        ]
    lines = [header.rstrip("\n")]
    for row in crosswalk_rows:
        cells = [str(row.get(column.strip(), "")) for column in header.split("\t")]
        lines.append("\t".join(cells))
    _write(root / CROSSWALK_PATH, "\n".join(lines) + "\n")

    (root / TRACE_DIR).mkdir(parents=True, exist_ok=True)
    for name, doc in (traces or {}).items():
        _write(root / TRACE_DIR / name, json.dumps(doc))

    if include_index:
        _write(root / "FINDINGS/INDEX.md", "\n".join([
            "# FINDINGS INDEX",
            "",
            "| Addresses | Finding | Reconciliations | Summary |",
            "|---|---|---|---|",
            "| `0x848A`, `0x848B`; donor `0x90EA` | `FND-000004` | "
            "`REC-000004`, `REC-000029`, `REC-000030` | ROM UBYTE pair; RAM is separate. |",
            "| `0x8550` | `FND-000029` | `REC-000029`, `REC-000031` | "
            "Raw UBYTE reader; no donor identity. |",
        ]) + "\n")

    if include_xml:
        _write(root / "CALIBRATIONS/EL19A_1.0.xml", "\n".join([
            '<?xml version="1.0" encoding="utf-8"?>',
            "<rom>",
            '  <table name="Throttle Reduction Rate" storageaddress="0x0848A" '
            'type="1D" unit="%" scaling="x*100/128"/>',
            '  <table name="Coolant Temp Min for Rev Hang" storageaddress="0x08550" '
            'type="1D" unit="raw" scaling="x"/>',
            "</rom>",
        ]) + "\n")
        _write(root / "CALIBRATIONS/f501_ETC.xml", "\n".join([
            '<?xml version="1.0" encoding="utf-8"?>',
            "<rom>",
            '  <table name="QDSPT Reduction Rate (Drive)" storageaddress="0x0848A" type="1D"/>',
            "</rom>",
        ]) + "\n")

    _write(root / "CONTROL/WO70050.md", "\n".join([
        "# WO70050",
        "",
        "ROM `0x848A`/`0x848B` selection at `0x40526`/`0x404D4`.",
        "ROM `0x8550` raw UBYTE read at `0x4043A`.",
    ]) + "\n")
    return root


RAM_TRACE = {
    "trace_id": "synthetic_ram_ffff848a",
    "target_object": {"address_space": "ram_ea", "ea": 0xFFFF848A,
                      "payload_sha256": "0" * 64},
    "call_ref": {"call_pc": 0x020E16, "call_form": "mov.b read", "helper_ea": 0x403D8},
    "nodes": [{"node_id": "n0"}],
}


class _FixtureCase(unittest.TestCase):
    fixture_options = {}

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        build_fixture(self.root, **self.fixture_options)

    def tearDown(self):
        self._tmp.cleanup()

    def build(self, address, **kwargs):
        return dossier.build_dossier(address, root=self.root, **kwargs)


class T01BareAddressTests(_FixtureCase):
    def test_bare_address_is_ambiguous_with_separate_domain_candidates(self):
        doc = self.build("0x0848A")
        self.assertEqual(doc["query"]["resolution_status"], "ambiguous")
        domains = {c["domain"] for c in doc["query"]["candidates"]}
        self.assertEqual(domains, {"file_offset", "rom_ea", "ram_ea"})
        # No candidate may merge the ROM object with the RAM object.
        for candidate in doc["structural_candidates"]:
            if candidate["identity_key"] == "file_offset:0x0848A":
                self.assertIsNone(candidate["ea"])
                self.assertEqual(candidate["file_offset"], "0x0848A")
        self.assertNotIn("0xFFFF848A", {c["identity_key"] for c in doc["structural_candidates"]})


class T02RomAnchorTests(_FixtureCase):
    def test_file_offset_query_resolves_single_target_definition_row(self):
        doc = self.build("file:0x0848A")
        self.assertEqual(doc["query"]["domain"], "file_offset")
        self.assertEqual(doc["query"]["resolution_status"], "resolved")
        self.assertEqual(len(doc["structural_candidates"]), 1)
        candidate = doc["structural_candidates"][0]
        self.assertEqual(candidate["address_space"],
                         "NOT_EXPORTED_IN_PINNED_TARGET_CANDIDATE_SET")
        self.assertEqual(candidate["resolution_statuses"]["register_record_class"],
                         "DEFINITION_XML_ONLY_NOT_IN_TARGET_EXPORT")
        linked = {link["record_id"] for link in doc["findings_links"]}
        self.assertIn("REC-000030", linked)
        # The RAM byte is never promoted into the ROM target object.
        self.assertNotIn("0xFFFF848A", json.dumps(doc["structural_candidates"]))
        self.assertEqual([m["name"] for m in doc["xml_a2l_matches"]][:1],
                         ["Throttle Reduction Rate"])


class T03RamSeparateObjectTests(_FixtureCase):
    fixture_options = {"traces": {"ram.reader_trace.json": RAM_TRACE}}

    def test_ram_query_keeps_rom_and_ram_objects_apart(self):
        doc = self.build("ram:FFFF848A")
        self.assertEqual(doc["query"]["domain"], "ram_ea")
        self.assertIsNone(doc["address_space"]["ea"])
        self.assertEqual(doc["address_space"]["ram_address"], "0xFFFF848A")
        candidate = doc["structural_candidates"][0]
        self.assertEqual(candidate["address_space"], "ram_ea")
        self.assertIsNone(candidate["ea"])
        # Five pinned RAM read sites plus the one pinned reader-trace observation.
        rm_readers = [r for r in doc["readers_writers"] if r.get("call_pc") in
                      {"0x020E16", "0x03615A", "0x036184", "0x036AB4", "0x036B06"}]
        self.assertEqual(len(rm_readers), 5)
        self.assertFalse(any(m["evidence_class"] == "target_definition"
                             for m in doc["xml_a2l_matches"]))


class T04ProbeBTests(_FixtureCase):
    def test_rom_08550_reader_count_and_links(self):
        doc = self.build("file:0x8550")
        readers = doc["readers_writers"]
        self.assertEqual(len(readers), 1)
        self.assertEqual(readers[0]["call_pc"], "0x4043A")
        self.assertEqual(readers[0]["observation_count"], 1)
        self.assertEqual(readers[0]["count_status"], "derived_single_site")
        self.assertEqual(readers[0]["raw_value"], "0x0A")
        linked = {link["record_id"] for link in doc["findings_links"]}
        self.assertTrue({"FND-000029", "REC-000031"} <= linked)
        # No donor name, unit or Celsius conversion is promoted.
        for match in doc["xml_a2l_matches"]:
            self.assertNotIn("mDSHCUT", match["name"])
            self.assertNotIn("C", match["unit"])


class T05ProbeATests(_FixtureCase):
    def test_unresolved_probe_emits_unavailable_without_borrowed_count(self):
        doc = self.build("ram:FFFF85DF")
        row = doc["readers_writers"][0]
        self.assertEqual(row["status"], "UNAVAILABLE")
        self.assertEqual(row["reason"], "no_in_scope_anchor")
        self.assertIsNone(row["observation_count"])
        self.assertIn("probe_A", {u["probe_id"] for u in doc["unresolved"]})
        self.assertNotIn("120", json.dumps(doc["readers_writers"]))


class T06DonorOnlyTests(_FixtureCase):
    def test_donor_reference_index_rows_stay_donor_typed(self):
        ref = self.root / "EVIDENCE/donor_ref_index.json"
        _write(ref, json.dumps({"records": [
            {"name": "mDSHCUT", "unit": "degC", "scaling": "x*0.75-48",
             "address": "0x8550", "rom_id": "donor_1"},
        ]}))
        doc = self.build("file:0x8550", ref_index=ref)
        donor = [m for m in doc["xml_a2l_matches"] if m["evidence_class"] == "donor"]
        self.assertEqual(len(donor), 1)
        self.assertFalse(donor[0]["is_target_proof"])
        self.assertTrue(doc["donor_only_leads"])
        self.assertFalse(doc["donor_only_leads"][0]["is_target_proof"])
        # The target candidate keeps its own identity only.
        candidate = doc["structural_candidates"][0]
        self.assertNotIn("mDSHCUT", json.dumps(candidate))


class T07MissingSourcesTests(_FixtureCase):
    fixture_options = {"include_index": False, "include_xml": False}

    def test_missing_sources_report_unavailable_and_query_still_succeeds(self):
        doc = self.build("file:0x848A")
        manifest = {row["source_id"]: row for row in doc["source_manifest"]}
        self.assertEqual(manifest["findings_index"]["status"], "UNAVAILABLE")
        self.assertEqual(manifest["xml:EL19A_1.0.xml"]["status"], "UNAVAILABLE")
        self.assertEqual(doc["query"]["resolution_status"], "resolved")
        self.assertEqual(doc["rom_identity"]["availability"], "UNAVAILABLE")
        self.assertEqual(doc["xml_a2l_matches"], [])


class T08VariantConflictTests(_FixtureCase):
    fixture_options = {"register_rows": [
        dict(REGISTER_ROW, start_hex="0x0848A", end_exclusive_hex="0x0848C"),
        dict(REGISTER_ROW, start_hex="0x0848A", end_exclusive_hex="0x0848B",
             registry_id="dup:0x0000848A"),
    ]}

    def test_overlapping_rows_stay_separate_with_conflict_flags(self):
        doc = self.build("file:0x0848A")
        self.assertEqual(len(doc["structural_candidates"]), 1)
        candidate = doc["structural_candidates"][0]
        self.assertEqual(len(candidate["spans"]), 2)
        self.assertTrue(any(row["conflict_flag"] for row in doc["axes_geometry_conflicts"]))
        self.assertEqual(candidate["resolution_statuses"]["register_record_count"], 2)


class T09HalfOpenSpanTests(_FixtureCase):
    def test_render_boundary_extent_becomes_half_open(self):
        doc = self.build("file:0x0848A")
        candidate = doc["structural_candidates"][0]
        self.assertEqual(candidate["spans"][0]["start"], "0x0848A")
        self.assertEqual(candidate["spans"][0]["end_exclusive"], "0x0848B")
        self.assertNotIn("end_inclusive", json.dumps(doc))


class T10DeterminismTests(_FixtureCase):
    def test_repeated_runs_are_byte_identical(self):
        first = dossier.render_json(self.build("file:0x8550"))
        second = dossier.render_json(self.build("file:0x8550"))
        self.assertEqual(first, second)
        doc_a = json.loads(first)
        doc_b = json.loads(second)
        self.assertEqual(doc_a["envelope"]["run"]["deterministic_id"],
                         doc_b["envelope"]["run"]["deterministic_id"])
        self.assertEqual(doc_a["envelope"]["run"]["deterministic_id"],
                         dossier.deterministic_id(doc_a["envelope"]["run"]["run_id"], doc_a))


class T11MalformedTokenTests(_FixtureCase):
    def test_unknown_prefix_and_malformed_tokens_never_default_to_rom_ea(self):
        for token in ("bogus:0x1234", "0xZZZZ", "nonsense"):
            doc = self.build(token)
            self.assertEqual(doc["query"]["resolution_status"], "ambiguous", token)
            self.assertNotEqual(doc["query"]["domain"], "rom_ea")
            self.assertTrue(doc["query"]["reason"])


class T12StalePinTests(_FixtureCase):
    fixture_options = {"cited_scope_sha": "52fe30fd00000000000000000000000000000000"}

    def test_crosswalk_and_rom_pin_disagreements_are_emitted_with_both_hashes(self):
        scope = self.root / SCOPE_PATH
        scope.parent.mkdir(parents=True, exist_ok=True)
        scope.write_text("address,name\n0x0848A,x\n", encoding="utf-8")
        blob = scope.read_bytes()
        actual = hashlib.sha1(b"blob %d\0" % len(blob) + blob).hexdigest()
        rom = self.root / "EVIDENCE/VERSA f501.bin"
        rom.parent.mkdir(parents=True, exist_ok=True)
        rom.write_bytes(b"synthetic-rom")
        doc = self.build("file:0x0848A", rom=rom)
        pins = [d for d in doc["source_discrepancies"] if d["field"] == "source_git_blob_sha"]
        self.assertEqual(len(pins), 1)
        self.assertEqual(pins[0]["left"], "52fe30fd00000000000000000000000000000000")
        self.assertEqual(pins[0]["right"], actual)
        self.assertIn("STALE", pins[0]["resolution"])
        self.assertEqual(doc["rom_identity"]["availability"], "STALE")
        self.assertFalse(doc["rom_identity"]["hash_validated"])
        self.assertIn("sha256", {d["field"] for d in doc["source_discrepancies"]})


class RendererTests(_FixtureCase):
    def test_jsonl_and_tsv_projections(self):
        doc = self.build("file:0x8550")
        jsonl = dossier.render_jsonl(doc).splitlines()
        sections = {json.loads(line)["section"] for line in jsonl}
        self.assertIn("structural_candidates", sections)
        self.assertIn("source_manifest", sections)
        tsv = dossier.render_tsv(doc).splitlines()
        self.assertTrue(tsv[0].startswith("spec_id"))
        self.assertIn(dossier.SPEC_ID, tsv[0])


class WorkbenchCliTests(_FixtureCase):
    def test_workbench_dossier_subcommand_is_read_only_and_deterministic(self):
        workbench = Path(__file__).resolve().parent / "nissan_sh705x_workbench.py"
        command = [sys.executable, str(workbench), "dossier", "file:0x8550",
                   "--repo-root", str(self.root)]
        first = subprocess.run(command, capture_output=True, text=True)
        second = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        doc = json.loads(first.stdout)
        self.assertEqual(doc["envelope"]["spec_id"], dossier.SPEC_ID)
        self.assertEqual(doc["query"]["domain"], "file_offset")


if __name__ == "__main__":
    unittest.main()
