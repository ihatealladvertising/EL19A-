#!/usr/bin/env python3
"""Synthetic tests for the WO70103 evidence-gated 1D XML preview.

Proves that a one-dimensional candidate is emitted only when every required
target-side check (address, storage_type, count, extent, axis_lookup_convention,
reader_mechanics, consumer) is PROVEN, that donor/structural evidence can never
override a missing target reader/consumer proof, that a 1D array is emitted as a
RomRaider 2D table with a single Static Y Axis (never type 1D), and that the
released EL19A 1.2 XML is never mutated. Stdlib only; zero real ROMs.
"""

import hashlib
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.append(str(TOOLS_DIR))

import romraider_xml_export as rxml  # noqa: E402


def _proven_gate(*, address="0x10F8A", dim1=32, dim2=1, etype="uint16", count=32,
                 is_scalar=False, axis_kind="explicit_axis"):
    checks = {
        "address": {"status": "PROVEN"},
        "storage_type": {"status": "PROVEN"},
        "count": {"status": "PROVEN"},
        "extent": {"status": "PROVEN"},
        "axis_lookup_convention": {
            "status": "PROVEN",
            "axis_model": {"kind": axis_kind, "point_count": count, "strictly_increasing": True,
                           "reconciliation_status": "PROVEN",
                           "points": list(range(count)) if axis_kind == "explicit_axis" else None,
                           "start": 0, "step": 1},
            "interpolation": {"method": "fixed_point"},
        },
        "reader_mechanics": {"status": "PROVEN"},
        "consumer": {"status": "PROVEN"},
    }
    return {
        "address": int(address, 16),
        "address_hex": address,
        "geometry": f"{dim1}x{dim2}",
        "helper_kinds": "2D_AXIS",
        "evidence_dimensions": {
            "one_d_gate_input": {
                "is_one_dimensional": True,
                "is_scalar": is_scalar,
                "element_type": etype,
                "dim1": dim1,
                "dim2": dim2,
                "count": count,
                "checks": checks,
            }
        },
        "integrated_confidence": {"hold_status": "PREVIEW_ELIGIBLE_1D", "preview_eligible_1d": True},
        "is_target_proof": False,
    }


def _report(records, baseline=None):
    return {
        "target": {"decoded_rom_sha256": "a" * 64},
        "records": records,
        "evidence_integration": {"pinned_baseline": baseline or {}},
    }


class EvidenceGated1DPreviewTests(unittest.TestCase):
    def test_1d_array_emitted_as_2d_with_static_y_axis(self):
        result = rxml.generate_evidence_gated_1d_preview(_report([_proven_gate()]))
        self.assertEqual(len(result["emitted"]), 1)
        self.assertEqual(result["emitted"][0]["table_type"], "2D")
        root = ET.fromstring(result["xml_text"])
        tbl = root.find(".//table[@storageaddress='0x10F8A']")
        self.assertIsNotNone(tbl)
        self.assertEqual(tbl.get("type"), "2D")
        self.assertEqual(tbl.get("sizey"), "32")
        ax = tbl.find("table[@type='Static Y Axis']")
        self.assertIsNotNone(ax)
        self.assertEqual(len(ax.findall("data")), 32)
        self.assertTrue(result["validation"]["valid"])

    def test_scalar_emitted_as_1d(self):
        gate = _proven_gate(address="0x082E0", dim1=1, dim2=1, etype="uint8", count=1, is_scalar=True)
        result = rxml.generate_evidence_gated_1d_preview(_report([gate]))
        self.assertEqual(result["emitted"][0]["table_type"], "1D")
        root = ET.fromstring(result["xml_text"])
        tbl = root.find(".//table[@storageaddress='0x082E0']")
        self.assertEqual(tbl.get("type"), "1D")

    def test_missing_reader_and_consumer_hold_candidate(self):
        gate = _proven_gate()
        gate["evidence_dimensions"]["one_d_gate_input"]["checks"]["reader_mechanics"] = {"status": "PARTIAL"}
        gate["evidence_dimensions"]["one_d_gate_input"]["checks"]["consumer"] = {"status": "UNAVAILABLE"}
        gate["integrated_confidence"] = {"hold_status": "HOLD_MISSING_READER_MECHANICS", "preview_eligible_1d": False}
        result = rxml.generate_evidence_gated_1d_preview(_report([gate]))
        self.assertEqual(result["emitted"], [])
        self.assertEqual(len(result["held"]), 1)
        self.assertIn("reader_mechanics", result["held"][0]["failed_checks"])
        self.assertIn("consumer", result["held"][0]["failed_checks"])

    def test_donor_identity_field_cannot_override_missing_target_proof(self):
        # A record that carries a PROVEN donor identity but no target reader/consumer
        # proof must still be held; donor semantics are never promoted.
        gate = _proven_gate()
        gate["evidence_dimensions"]["exact_donor_identity"] = {
            "status": "PROVEN", "is_target_proof": False,
            "donor_identities": [{"donor_family": "V6", "donor_symbol": "mLNKRAT"}],
        }
        gate["evidence_dimensions"]["one_d_gate_input"]["checks"]["consumer"] = {"status": "UNAVAILABLE"}
        gate["integrated_confidence"] = {"hold_status": "HOLD_MISSING_CONSUMER", "preview_eligible_1d": False}
        result = rxml.generate_evidence_gated_1d_preview(_report([gate]))
        self.assertEqual(result["emitted"], [])
        self.assertEqual(result["held"][0]["address_hex"], "0x10F8A")
        # raw naming only, no donor symbol in output
        self.assertNotIn("mLNKRAT", result["xml_text"])

    def test_write_bundle_leaves_released_xml_byte_identical(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            released = base / "EL19A_1.2.xml"
            released.write_bytes(b"<roms><!-- released baseline --></roms>\n")
            manifest = base / "EL19A_1.2_manifest.md"
            manifest.write_bytes(b"# released manifest\n")
            before_xml = hashlib.sha256(released.read_bytes()).hexdigest()
            before_man = hashlib.sha256(manifest.read_bytes()).hexdigest()

            result = rxml.generate_evidence_gated_1d_preview(_report([_proven_gate()]))
            out = base / "preview"
            paths = rxml.write_evidence_gated_1d_bundle(result, out_dir=out)

            self.assertEqual(hashlib.sha256(released.read_bytes()).hexdigest(), before_xml)
            self.assertEqual(hashlib.sha256(manifest.read_bytes()).hexdigest(), before_man)
            for key in ("xml", "manifest", "validation", "coverage_audit", "held", "report"):
                self.assertTrue(Path(paths[key]).is_file(), key)
            # preview xml is deterministic
            again = rxml.generate_evidence_gated_1d_preview(_report([_proven_gate()]))
            self.assertEqual(again["xml_text"], result["xml_text"])




def _binding_catalogue():
    return {
        "schema": "sh705x-per-address-catalogue-v1",
        "manifest": {
            "processor_profile": "SH7058",
            "input": {"decoded_rom_sha256": "a" * 64, "decoded_rom_size_bytes": 0x4000},
        },
        "axes": [{
            "axis_id": "axis-legacy-0x01000",
            "address": 0x1000,
            "address_hex": "0x01000",
            "axis_type": "uint8",
            "count": 4,
            "shared_count": 1,
        }],
        "observations": [],
        "implicit_grids": {},
        "candidates": [{
            "candidate_id": "cand:test:0x02000",
            "base": 0x2000,
            "base_hex": "0x02000",
            "address_space": "file_offset",
            "call_pcs": [0x22000],
            "helper_addresses": [],
            "axis_links": [{"role": "axis1", "axis_id": "axis-legacy-0x01000"}],
            "geometry_conflict": False,
            "axis1_conflict": False,
            "axis2_conflict": False,
            "geometry_variants": [{
                "helper_kind": "2D_AXIS",
                "element_type": "uint8",
                "dim1": 4,
                "dim2": 1,
                "byte_length": 4,
                "end_exclusive": 0x2004,
                "in_bounds": True,
                "distinct_byte_values": 4,
            }],
        }],
    }


def _binding_decisions(disposition="provisional", status="selected", link="exact_linked_axis_address_and_extent", address=0x1000):
    vid = f"patvec:test:0x{address:05X}:4:uint8"
    addr_hex = f"0x{address:05X}"
    decision = {
        "decision_id": f"binding:cand:test:0x02000:axis1:{addr_hex}:uint8:4",
        "table_candidate": {
            "candidate_id": "cand:test:0x02000",
            "base_hex": "0x02000",
            "providers": ["test_provider"],
            "provider_provenance": [{"provider": "test_provider", "generation_methods": ["test"]}],
        },
        "vector_candidate": {
            "vector_id": vid,
            "address": address,
            "address_hex": addr_hex,
            "element_type": "uint8",
            "count": 4,
            "payload_sha256": "b" * 64,
        },
        "proposed_dimension_role": "axis1",
        "proposed_dimension_label": "X",
        "disposition": disposition,
        "score": 0.75 if disposition in ("accepted", "provisional") else 0.4,
        "reason_codes": (
            ["provisional_structural_evidence", "dimension_role_order_unconfirmed"]
            if disposition == "provisional" else
            ["provisional_structural_evidence"] if disposition == "accepted" else
            ["contradictory_or_unsupported_geometry"] if disposition == "rejected" else
            ["proximity_not_sufficient"] if disposition == "abstained" else
            ["competing_association_tied"]
        ),
        "contradictions": ["type_width_conflict"] if disposition == "rejected" else [],
        "competing_associations": [],
        "evidence": [],
        "evidence_provenance": {
            "address_or_extent_link": link,
            "type_compatibility": "exact_storage_type_match",
            "count_dimension_compatibility": "exact_axis_count_match",
            "role_order_confirmed": False,
            "geometry_provisional": True,
            "shared_call_pcs": [],
            "shared_call_pcs_evidence_class": "none",
        },
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
    }
    resolutions = {
        "cand:test:0x02000:axis1": {
            "status": status,
            "disposition": disposition,
            "selected": (
                {"vector_id": vid, "address_hex": addr_hex, "element_type": "uint8", "count": 4}
                if status == "selected" else None
            ),
        }
    }
    return {
        "schema": "sh705x-table-binding-decisions-v1",
        "summary": {"total_decisions": 1, "decisions_by_disposition": {disposition: 1}},
        "decisions": [decision],
        "dimension_resolutions": resolutions,
    }


class AxisBindingDecisionConsumptionTests(unittest.TestCase):
    def _target_verified_semantics(self):
        return {"0X02000": {
            "name": "Unrelated Donor Name",
            "category": "Unrelated Donor Category",
            "scaling": {
                "name": "Unrelated_Donor_Scaling", "units": "rpm", "expression": "x*50",
                "to_byte": "x/50", "format": "0", "fineincrement": "50",
                "coarseincrement": "200", "storagetype": "uint8", "endian": "big",
            },
        }}

    def test_selected_binding_controls_axis_assignment_and_provenance(self):
        cat = _binding_catalogue()
        doc = _binding_decisions()
        res = rxml.resolve_candidate_evidence(cat, table_binding_decisions=doc, table_binding_decisions_path="decisions.json")
        row = res["resolved_candidates"][0]
        self.assertEqual(row["binding_decision_status"], "selected")
        self.assertEqual(len(row["axes"]), 1)
        ax = row["axes"][0]
        self.assertEqual(ax["axis_origin"], "binding_decision_selected")
        self.assertEqual(ax["address_hex"], "0x01000")
        self.assertEqual(ax["binding_decision_id"], doc["decisions"][0]["decision_id"])
        self.assertEqual(res["table_binding_decisions"]["schema"], "sh705x-table-binding-decisions-v1")

        xml_text, prov, val, _ = rxml.generate_romraider_preview(
            cat, res, protocol_profile="pre-dec5-conservative"
        )
        self.assertTrue(val["valid"], val["errors"])
        self.assertIn("AXIS_BINDING schema=sh705x-table-binding-decisions-v1 status=selected", xml_text)
        self.assertIn("decision_ids=binding:cand:test:0x02000:axis1:0x01000:uint8:4", xml_text)
        root = ET.fromstring(xml_text)
        tbl = root.find(".//table[@storageaddress='0x02000']")
        self.assertIsNotNone(tbl)
        axes = tbl.findall("./table")
        self.assertEqual(len(axes), 1)
        self.assertEqual(axes[0].attrib["storageaddress"], "0x01000")
        self.assertEqual(axes[0].attrib["name"], "AXIS_0x01000")
        rec = prov["emitted_tables"][0]
        self.assertEqual(rec["binding_status"], "selected")
        self.assertEqual(rec["binding_axes"][0]["decision_id"], doc["decisions"][0]["decision_id"])
        self.assertFalse(rec["is_target_proof"])
        self.assertFalse(rec["semantic_equivalence_asserted"])
        self.assertEqual(rec["scaling"], "Raw_UBYTE")

    def test_unresolved_binding_states_never_substitute_legacy_axes_or_names(self):
        cases = [
            ("ambiguous", _binding_decisions(disposition="ambiguous", status="ambiguous"), "ambiguous"),
            ("abstained", _binding_decisions(disposition="abstained", status="abstained"), "abstained"),
            ("rejected", _binding_decisions(disposition="rejected", status="abstained"), "rejected"),
            ("provisional_without_linkage", _binding_decisions(disposition="provisional", status="selected", link="none"), "provisional_without_linkage"),
            ("not_evaluated", {"schema": "sh705x-table-binding-decisions-v1", "decisions": [], "dimension_resolutions": {}}, "not_evaluated"),
        ]
        for label, doc, expected_status in cases:
            with self.subTest(case=label):
                cat = _binding_catalogue()
                res = rxml.resolve_candidate_evidence(
                    cat,
                    target_verified_semantics=self._target_verified_semantics(),
                    table_binding_decisions=doc,
                    table_binding_decisions_path="decisions.json",
                )
                row = res["resolved_candidates"][0]
                self.assertEqual(row["binding_decision_status"], expected_status)
                self.assertEqual(row["axes"], [])
                reasons = row["binding_decision_provenance"]["roles"]["axis1"]["reason_codes"]
                if expected_status == "provisional_without_linkage":
                    self.assertIn("target_local_linkage_missing", reasons)

                xml_text, prov, val, _ = rxml.generate_romraider_preview(
                    cat, res, protocol_profile="pre-dec5-conservative"
                )
                self.assertTrue(val["valid"], val["errors"])
                root = ET.fromstring(xml_text)
                tbl = root.find(".//table[@storageaddress='0x02000']")
                self.assertIsNotNone(tbl)
                self.assertTrue(tbl.attrib["name"].startswith("RAW_"))
                self.assertTrue(tbl.attrib["scaling"].startswith("Raw_"))
                self.assertNotIn("Unrelated Donor Name", tbl.attrib["name"])
                self.assertEqual(tbl.findall("./table[@storageaddress='0x01000']"), [])
                self.assertIn(f"AXIS_BINDING schema=sh705x-table-binding-decisions-v1 status={expected_status}", xml_text)
                rec = prov["emitted_tables"][0]
                self.assertEqual(rec["binding_status"], expected_status)
                self.assertEqual(rec["binding_axes"], [])
                self.assertEqual(rec["name_source"], "raw_placeholder_binding_unresolved")
                self.assertFalse(rec["is_target_proof"])
                self.assertFalse(rec["semantic_equivalence_asserted"])

    def test_cli_table_binding_decisions_option_writes_binding_provenance(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            cat_path = base / "catalogue.json"
            cat_path.write_text(json.dumps(_binding_catalogue()), encoding="utf-8")
            dec_path = base / "table_binding_decisions.json"
            dec_path.write_text(json.dumps(_binding_decisions()), encoding="utf-8")
            out = base / "out"
            rc = rxml.main([
                "--catalogue", str(cat_path),
                "--table-binding-decisions", str(dec_path),
                "--out-dir", str(out),
                "--stem", "binding_test",
                "--protocol-profile", "pre-dec5-conservative",
            ])
            self.assertEqual(rc, 0)
            prov = json.loads((out / "binding_test.provenance.json").read_text(encoding="utf-8"))
            self.assertEqual(prov["table_binding_decisions"]["schema"], "sh705x-table-binding-decisions-v1")
            self.assertEqual(prov["emitted_tables"][0]["binding_status"], "selected")
            xml = (out / "binding_test.preview.xml").read_text(encoding="utf-8")
            self.assertIn("AXIS_BINDING", xml)


if __name__ == "__main__":
    unittest.main()
