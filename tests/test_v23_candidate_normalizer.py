#!/usr/bin/env python3
"""Focused safety, boundary, and determinism tests for V23 normalizer (WO90307 / WO90308)."""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import v23_candidate_normalizer as norm  # noqa: E402


def _make_base_env(tmp: Path) -> dict:
    rom_path = tmp / "target.bin"
    rom_bytes = b"\xAA\x55" * 1024
    rom_path.write_bytes(rom_bytes)
    rom_sha = norm.sha256_bytes(rom_bytes)

    xml_path = tmp / "v22.xml"
    xml_path.write_text("<rom><table name=\"Baseline\"/></rom>\n", encoding="utf-8")

    cal_dir = tmp / "CALIBRATIONS"
    cal_dir.mkdir()

    inv_path = tmp / "v22_inv.tsv"
    inv_cols = [
        "record_id", "role", "root_address", "root_name", "slot_index",
        "name", "type", "address", "address_numeric", "address_space",
        "dimensions", "sizex", "sizey", "storage_type", "endian", "scaling", "category",
    ]
    inv_rows = [
        {
            "record_id": "ROOT:0x0B000",
            "role": "ROOT",
            "root_address": "0x0B000",
            "root_name": "Existing Root",
            "slot_index": "",
            "name": "Existing Root",
            "type": "2D",
            "address": "0x0B000",
            "address_numeric": str(0x0B000),
            "address_space": "file_offset",
            "dimensions": "16",
            "sizex": "1",
            "sizey": "16",
            "storage_type": "uint8",
            "endian": "big",
            "scaling": "Raw",
            "category": "Fuel",
        },
        {
            "record_id": "AXIS:0x0B000:1",
            "role": "AXIS",
            "root_address": "0x0B000",
            "root_name": "Existing Root",
            "slot_index": "1",
            "name": "Existing Y Axis",
            "type": "Y Axis",
            "address": "0x0C500",
            "address_numeric": str(0x0C500),
            "address_space": "file_offset",
            "dimensions": "16",
            "sizex": "1",
            "sizey": "16",
            "storage_type": "uint16",
            "endian": "big",
            "scaling": "Raw",
            "category": "",
        },
    ]
    with inv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=inv_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(inv_rows)

    return {
        "rom_path": rom_path,
        "rom_sha": rom_sha,
        "xml_path": xml_path,
        "inv_path": inv_path,
        "cal_dir": cal_dir,
    }


def _cand_record(
    *,
    rom_sha: str,
    cid: str,
    start: int,
    role: str = "table_root",
    byte_length: int | None = 32,
    bounds_status: str = "IN_BOUNDS",
    object_type: str = "2D",
    dim_x: int | None = 1,
    dim_y: int | None = 16,
    storage_type: str = "uint16",
    width_bytes: int | None = 2,
    endian: str = "big",
    signed: bool | None = False,
    ev_class: str = "target_verified",
    is_target_proof: bool = True,
    axes: list | None = None,
    query_context: list | None = None,
    donor_matches: list | None = None,
    source_role: str = "direct_read",
) -> dict:
    return {
        "schema_version": norm.CANDIDATE_SCHEMA_VERSION,
        "candidate_id": cid,
        "target_identity": {
            "rom_sha256": rom_sha,
            "fid": "TESTFID",
            "processor": "SH7058",
            "address_space": "file_offset",
        },
        "object": {
            "role": role,
            "start": start,
            "extent": {
                "byte_length": byte_length,
                "end_exclusive": (start + byte_length) if byte_length is not None else None,
                "bounds_status": bounds_status,
                "payload_sha256": "aa" * 32,
            },
            "geometry": {
                "object_type": object_type,
                "dim_x": dim_x,
                "dim_y": dim_y,
            },
            "storage": {
                "type": storage_type,
                "width_bytes": width_bytes,
                "endian": endian,
                "signed": signed,
            },
        },
        "axes": axes if axes is not None else [],
        "query_context": query_context if query_context is not None else [],
        "donor_matches": donor_matches if donor_matches is not None else [],
        "evidence": {
            "class": ev_class,
            "is_target_proof": is_target_proof,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
            "source_refs": [f"fixture:{cid}"],
        },
        "provenance": [
            {
                "source_path": "fixture.json",
                "source_role": source_role,
                "record_id": cid,
            }
        ],
        "disposition": "UNRESOLVED",
        "quarantine": {"active": False, "reason": None, "categories": []},
    }


class TestV23CandidateNormalizerWO90308(unittest.TestCase):
    def test_case1_complete_target_verified_promotes_to_pending_gate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            cand_json = tmp / "cands.json"
            rec = _cand_record(
                rom_sha=env["rom_sha"],
                cid="cand:verified:0x0E800",
                start=0x0E800,
                axes=[{"role": "Y", "source_class": "static_rom", "status": "VERIFIED"}],
                query_context=[{
                    "call_pc": 0x54320,
                    "helper": "0x22DF8",
                    "query_status": "TARGET_TRACED",
                    "sink_status": "TRACED",
                    "evidence_refs": ["trace:0x0E800"],
                }],
            )
            cand_json.write_text(json.dumps([rec]), encoding="utf-8")
            out_dir = tmp / "out"
            m = norm.run_normalizer(
                out_dir=out_dir,
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                extra_candidates_jsons=[cand_json],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )
            self.assertEqual(m["counts"]["total_candidates"], 1)
            self.assertEqual(m["counts"]["promoted_pending_gate"], 1)
            self.assertEqual(m["counts"]["rejected_or_quarantined"], 0)
            self.assertFalse(m["xml_generated"])

    def test_case2_donor_only_exact_payload_is_quarantined(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            corpus_tsv = tmp / "corpus.tsv"
            cols = sorted(norm.REQUIRED_CORPUS_JOIN_COLS)
            with corpus_tsv.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n")
                w.writeheader()
                w.writerow({
                    "role": "V22_ROOT",
                    "addr": "0x0F100",
                    "bytes": "32",
                    "payload_sha256": "bb" * 32,
                    "address_space": "file_offset",
                    "join_status": "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH",
                    "is_target_proof": "false",
                    "semantic_equivalence_asserted": "false",
                })
            out_dir = tmp / "out"
            m = norm.run_normalizer(
                out_dir=out_dir,
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                corpus_join_tsvs=[corpus_tsv],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )
            self.assertEqual(m["counts"]["promoted_pending_gate"], 0)
            self.assertEqual(m["counts"]["by_disposition"], {"QUARANTINED_DONOR_ONLY": 1})
            rec = json.loads((out_dir / "candidate_records.jsonl").read_text(encoding="utf-8").strip())
            self.assertFalse(rec["evidence"]["is_target_proof"])
            self.assertIn("donor_only", rec["quarantine"]["categories"])

    def test_case3_not_proven_extent_cannot_promote(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            cand_json = tmp / "cands.json"
            rec = _cand_record(
                rom_sha=env["rom_sha"],
                cid="cand:unproven:0x0F200",
                start=0x0F200,
                byte_length=None,
                bounds_status="NOT_PROVEN",
                ev_class="target_verified",
                is_target_proof=True,
                query_context=[{
                    "call_pc": 0x1000,
                    "helper": "0x22000",
                    "query_status": "TARGET_TRACED",
                    "sink_status": "TRACED",
                    "evidence_refs": ["ref"],
                }],
            )
            cand_json.write_text(json.dumps([rec]), encoding="utf-8")
            m = norm.run_normalizer(
                out_dir=tmp / "out",
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                extra_candidates_jsons=[cand_json],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )
            self.assertEqual(m["counts"]["promoted_pending_gate"], 0)
            self.assertEqual(m["counts"]["by_disposition"], {"HOLD_EXTENT_UNVERIFIED": 1})

    def test_case4_missing_dimensions_or_unknown_storage_stays_unresolved(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            cand_json = tmp / "cands.json"
            recs = [
                _cand_record(
                    rom_sha=env["rom_sha"],
                    cid="cand:nodims",
                    start=0x0F300,
                    dim_x=None,
                    dim_y=None,
                    object_type="UNKNOWN",
                ),
                _cand_record(
                    rom_sha=env["rom_sha"],
                    cid="cand:nostor",
                    start=0x0F400,
                    storage_type="unknown",
                    width_bytes=None,
                    endian="unknown",
                    signed=None,
                ),
            ]
            cand_json.write_text(json.dumps(recs), encoding="utf-8")
            m = norm.run_normalizer(
                out_dir=tmp / "out",
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                extra_candidates_jsons=[cand_json],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )
            self.assertEqual(m["counts"]["promoted_pending_gate"], 0)
            self.assertEqual(m["counts"]["by_disposition"], {"UNRESOLVED": 2})

    def test_case5_constant_flat_payload_routes_to_review_quarantine(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            scr_tsv = tmp / "cfg_screen.tsv"
            cols = [
                "address", "address_hex", "cfg_classification", "helper", "helper_hex",
                "helper_kind", "call_pc", "call_pc_hex", "dim1", "dim2", "elem_type",
                "byte_order", "element_width_bytes", "element_count", "window_bytes",
                "distinct_byte_values", "distinct_element_values", "payload_sha256",
                "rom_sha256", "extent_status", "screening_result",
                "candidate_table_status", "semantic_disposition",
            ]
            with scr_tsv.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n")
                w.writeheader()
                w.writerow({
                    "address": str(0x0F500),
                    "address_hex": "0x0F500",
                    "cfg_classification": "ROOT_ABSENT",
                    "helper": "142000",
                    "helper_hex": "0x22AB0",
                    "helper_kind": "2D_IMPL",
                    "call_pc": "200000",
                    "call_pc_hex": "0x30D40",
                    "dim1": "16",
                    "dim2": "1",
                    "elem_type": "uint16",
                    "byte_order": "big",
                    "element_width_bytes": "2",
                    "element_count": "16",
                    "window_bytes": "32",
                    "distinct_byte_values": "1",
                    "distinct_element_values": "1",
                    "payload_sha256": "cc" * 32,
                    "rom_sha256": env["rom_sha"],
                    "extent_status": "CFG_HELPER_SHAPE_ONLY_NOT_INDEPENDENTLY_VERIFIED",
                    "screening_result": "CONSTANT_PAYLOAD",
                    "candidate_table_status": "NOT_ESTABLISHED",
                    "semantic_disposition": "UNRESOLVED",
                })
            m = norm.run_normalizer(
                out_dir=tmp / "out",
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                cfg_screen_tsvs=[scr_tsv],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )
            self.assertEqual(m["counts"]["promoted_pending_gate"], 0)
            self.assertEqual(m["counts"]["by_disposition"], {"CONSTANT_PAYLOAD_REVIEW": 1})

    def test_case6_duplicate_address_and_alias_overlap_hold_as_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            cand_json = tmp / "cands.json"
            q = [{"call_pc": 0x1000, "helper": "0x22000", "query_status": "TARGET_TRACED", "sink_status": "TRACED", "evidence_refs": ["r"]}]
            recs = [
                # Duplicate address pair (like 0x12E38 multi-width)
                _cand_record(rom_sha=env["rom_sha"], cid="dup:u8", start=0x12E38, byte_length=8, storage_type="uint8", width_bytes=1, query_context=q),
                _cand_record(rom_sha=env["rom_sha"], cid="dup:u16", start=0x12E38, byte_length=16, storage_type="uint16", width_bytes=2, query_context=q),
                # Overlaps V22 root 0x0B000..0x0B010
                _cand_record(rom_sha=env["rom_sha"], cid="alias:0x0B004", start=0x0B004, byte_length=8, storage_type="uint8", width_bytes=1, query_context=q),
            ]
            cand_json.write_text(json.dumps(recs), encoding="utf-8")
            m = norm.run_normalizer(
                out_dir=tmp / "out",
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                extra_candidates_jsons=[cand_json],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )
            self.assertEqual(m["counts"]["total_candidates"], 3)
            self.assertEqual(m["counts"]["promoted_pending_gate"], 0)
            self.assertEqual(m["counts"]["by_disposition"], {"HOLD_GEOMETRY_CONFLICT": 3})

    def test_case7_object_already_represented_as_v22_child_axis_does_not_promote_as_root(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            cand_json = tmp / "cands.json"
            rec = _cand_record(
                rom_sha=env["rom_sha"],
                cid="cand:axis_addr:0x0C500",
                start=0x0C500,
                role="table_root",
                query_context=[{"call_pc": 0x1000, "helper": "0x22000", "query_status": "TARGET_TRACED", "sink_status": "TRACED", "evidence_refs": ["r"]}],
            )
            cand_json.write_text(json.dumps([rec]), encoding="utf-8")
            m = norm.run_normalizer(
                out_dir=tmp / "out",
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                extra_candidates_jsons=[cand_json],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )
            self.assertEqual(m["counts"]["promoted_pending_gate"], 0)
            self.assertEqual(m["counts"]["by_disposition"], {"HOLD_QUERY_UNRESOLVED": 1})

    def test_case8_unknown_schema_or_missing_field_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)

            bad_schema = tmp / "bad.json"
            bad_schema.write_text(json.dumps([{"schema_version": "unknown-v99", "candidate_id": "x"}]), encoding="utf-8")
            with self.assertRaises(ValueError):
                norm.run_normalizer(
                    out_dir=tmp / "out1",
                    rom_path=env["rom_path"],
                    v22_xml_path=env["xml_path"],
                    inventory_tsv=env["inv_path"],
                    extra_candidates_jsons=[bad_schema],
                    calibrations_dir=env["cal_dir"],
                    expected_rom_sha256=env["rom_sha"],
                )

            missing_field = tmp / "missing.json"
            good = _cand_record(rom_sha=env["rom_sha"], cid="x", start=0x0F600)
            del good["provenance"]
            missing_field.write_text(json.dumps([good]), encoding="utf-8")
            with self.assertRaises(ValueError):
                norm.run_normalizer(
                    out_dir=tmp / "out2",
                    rom_path=env["rom_path"],
                    v22_xml_path=env["xml_path"],
                    inventory_tsv=env["inv_path"],
                    extra_candidates_jsons=[missing_field],
                    calibrations_dir=env["cal_dir"],
                    expected_rom_sha256=env["rom_sha"],
                )

            bad_tsv = tmp / "bad_direct.tsv"
            bad_tsv.write_text("target_hex\tsomething\n0x1000\tx\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                norm.run_normalizer(
                    out_dir=tmp / "out3",
                    rom_path=env["rom_path"],
                    v22_xml_path=env["xml_path"],
                    inventory_tsv=env["inv_path"],
                    direct_reader_tsvs=[bad_tsv],
                    calibrations_dir=env["cal_dir"],
                    expected_rom_sha256=env["rom_sha"],
                )

    def test_case9_deterministic_ordering_and_byte_identical_repeat(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            q = [{"call_pc": 0x1000, "helper": "0x22000", "query_status": "TARGET_TRACED", "sink_status": "TRACED", "evidence_refs": ["r"]}]
            r1 = _cand_record(rom_sha=env["rom_sha"], cid="cand:b", start=0x0F900, query_context=q)
            r2 = _cand_record(rom_sha=env["rom_sha"], cid="cand:a", start=0x0F800, query_context=q)

            in1 = tmp / "in1.json"
            in2 = tmp / "in2.json"
            in1.write_text(json.dumps([r1, r2]), encoding="utf-8")
            in2.write_text(json.dumps([r2, r1]), encoding="utf-8")

            out_a = tmp / "out_a"
            out_b = tmp / "out_b"
            m_a = norm.run_normalizer(
                out_dir=out_a,
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                extra_candidates_jsons=[in1],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )
            m_b = norm.run_normalizer(
                out_dir=out_b,
                rom_path=env["rom_path"],
                v22_xml_path=env["xml_path"],
                inventory_tsv=env["inv_path"],
                extra_candidates_jsons=[in2],
                calibrations_dir=env["cal_dir"],
                expected_rom_sha256=env["rom_sha"],
            )

            for fname in ("candidate_records.jsonl", "promotion_ledger.tsv", "rejection_quarantine_ledger.tsv"):
                self.assertEqual((out_a / fname).read_bytes(), (out_b / fname).read_bytes())
                key = fname.replace(".", "_")
                for field in ("sha256", "git_blob_sha1", "size_bytes"):
                    self.assertEqual(m_a["outputs"][key][field], m_b["outputs"][key][field])

            rows = [json.loads(line) for line in (out_a / "candidate_records.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([r["object"]["start"] for r in rows], [0x0F800, 0x0F900])

    def test_case10_calibrations_write_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = _make_base_env(tmp)
            cand_json = tmp / "cands.json"
            cand_json.write_text(json.dumps([_cand_record(rom_sha=env["rom_sha"], cid="x", start=0x0F800)]), encoding="utf-8")
            with self.assertRaises(ValueError):
                norm.run_normalizer(
                    out_dir=env["cal_dir"] / "v23_attempt",
                    rom_path=env["rom_path"],
                    v22_xml_path=env["xml_path"],
                    inventory_tsv=env["inv_path"],
                    extra_candidates_jsons=[cand_json],
                    calibrations_dir=env["cal_dir"],
                    expected_rom_sha256=env["rom_sha"],
                )
            self.assertFalse((env["cal_dir"] / "v23_attempt").exists())

    def test_wo90366_inputs_add_missing_placement_and_raw_scalars(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "wo90366"
            m = norm.run_normalizer(
                out_dir=out_dir,
                cfg_screen_tsvs=[ROOT / "EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv"],
                m4r_quarantine_tsvs=[ROOT / "EVIDENCE/EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv"],
                wo90366_inputs_tsv=ROOT / "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv",
            )
            self.assertEqual(m["counts"]["total_candidates"], 115)
            self.assertEqual(m["counts"]["promoted_pending_gate"], 4)
            self.assertEqual(m["counts"]["silent_drops"], 0)
            rows = [
                json.loads(line)
                for line in (out_dir / "candidate_records.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            by_start = {int(r["object"]["start"]): r for r in rows}
            self.assertEqual(by_start[0x10AA4]["disposition"], "PROMOTION_PENDING_GATE")
            self.assertTrue(by_start[0x10AA4]["evidence"]["is_target_proof"])
            self.assertEqual(by_start[0x10AA4]["object"]["extent"]["bounds_status"], "IN_BOUNDS")
            self.assertEqual(by_start[0x10AA4]["object"]["geometry"]["dim_y"], 16)
            for addr in (0x87C6, 0x8811, 0x88CE):
                self.assertEqual(by_start[addr]["disposition"], "PROMOTION_PENDING_GATE")
                self.assertEqual(by_start[addr]["object"]["role"], "scalar")
                self.assertFalse(by_start[addr]["evidence"]["physical_units_or_conversions_promoted"])
            # Cancel other scanner rows still reproduced with zero silent drops.
            self.assertEqual(m["counts"]["rejected_or_quarantined"], 111)

    def test_repo_smoke_cfg_screen_and_m4r_quarantine_zero_silent_drops(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "smoke"
            m = norm.run_normalizer(
                out_dir=out_dir,
                cfg_screen_tsvs=[ROOT / "EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv"],
                m4r_quarantine_tsvs=[ROOT / "EVIDENCE/EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv"],
            )
            self.assertEqual(m["counts"]["total_candidates"], 111)
            self.assertEqual(m["counts"]["promoted_pending_gate"], 0)
            self.assertEqual(m["counts"]["rejected_or_quarantined"], 111)
            self.assertEqual(m["counts"]["silent_drops"], 0)


if __name__ == "__main__":
    unittest.main()
