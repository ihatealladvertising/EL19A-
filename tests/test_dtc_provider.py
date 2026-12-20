#!/usr/bin/env python3
"""WO90353 tests for lossless DiagnosticProvider and typed 198-slot DtcProvider."""
from __future__ import annotations

import hashlib
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.evidence import (  # noqa: E402
    AVAILABLE,
    UNAVAILABLE,
    DiagnosticProvider,
    DtcProvider,
    filter_dtc_payload,
)

FIX = ROOT / "tests" / "fixtures" / "romtool" / "evidence"


def _build_synthetic_dtc_env(root: Path, *, duplicate_pcode: bool = True) -> dict[str, object]:
    record_base = 0x100
    pointer_base = 0x200
    ram_base = 0xFFFFA074
    rom = bytearray(b"\xFF" * 0x400)

    # 2 slots (slot 0: P0500, slot 1: P0500 if duplicate else P1211)
    p1_name = "P0500" if duplicate_pcode else "P1211"
    p1_u16 = 0x0500 if duplicate_pcode else 0x1211
    slots = [
        (0, "P0500", 0x0500, 0x000116D4),
        (1, p1_name, p1_u16, 0x000116DC),
    ]
    for idx, _pcode, u16_val, ptr_val in slots:
        off = record_base + idx * 12
        rom[off:off + 12] = struct.pack(">HHHHHH", 0x0004, 0, 0, u16_val, 0, 0)
        p_off = pointer_base + idx * 4
        rom[p_off:p_off + 4] = struct.pack(">I", ptr_val)

    rom_path = root / "synth.bin"
    rom_path.write_bytes(rom)
    rom_sha = hashlib.sha256(rom).hexdigest()

    idx_dir = root / "INDEX"
    idx_dir.mkdir(parents=True, exist_ok=True)
    cw_lines = [
        "slot_idx\tpcode\tdtc_u16_hex\tram_slot_base\tram_slot_end\trec_rom_addr\tdword_13780_ptr\t"
        "flag_byte_at_ptr\tw0_prefix\tw1_flags\tw4_flags\twriter_count\tdirect_writer_count\twrite_helper_count\t"
        "direct_writers\twrite_helper_callers\tdirect_readers\tread_helper_count\tread_helper_callers_sample"
    ]
    for idx, pcode, u16_val, ptr_val in slots:
        rbase = ram_base + idx * 3
        rec = record_base + idx * 12
        cw_lines.append(
            f"{idx}\t{pcode}\t0x{u16_val:04X}\tFFFF{rbase & 0xFFFF:04X}\tFFFF{(rbase + 2) & 0xFFFF:04X}\t"
            f"0x{rec:05X}\t0x{ptr_val:05X}\t0x02\t0x0004\t0x0000\t0x0000\t1\t0\t1\t-\tsub_71F74\t-\t0\t-"
        )
    (idx_dir / "dtc_198_crosswalk.tsv").write_text("\n".join(cw_lines) + "\n", encoding="utf-8")

    wr_lines = [
        "pc\tfunction\taccess_kind\tvia\ttarget_ram\toffset_from_A074\tslot_idx\tbyte_in_slot\tpcode\tmask\tregion\tinstruction",
        "0x76300\tsub_762C6\twrite_helper\tsub_71F74\tFFFFA074\t0x00\t0\t0\tP0500\t-\tslot_array\tbsr sub_71F74",
        f"0x80200\tsub_80100\twrite_helper\tsub_A6E1C\tFFFF{(ram_base + 3) & 0xFFFF:04X}\t0x03\t1\t0\t{p1_name}\t-\tslot_array\tjsr @r2",
    ]
    (idx_dir / "dtc_198_and_writers.tsv").write_text("\n".join(wr_lines) + "\n", encoding="utf-8")
    return {
        "rom_path": rom_path,
        "rom_sha": rom_sha,
        "idx_dir": idx_dir,
        "record_base": record_base,
        "pointer_base": pointer_base,
    }


class TestDtcProviderWO90353(unittest.TestCase):
    def test_diagnostic_provider_exposes_lossless_rows(self) -> None:
        rom = FIX / "valid_rom.bin"
        lst = FIX / "valid_listing.lst"
        rom_md5 = hashlib.md5(rom.read_bytes()).hexdigest()
        lst_sha = hashlib.sha256(lst.read_bytes()).hexdigest()
        res = DiagnosticProvider(
            rom_path=rom,
            listing_path=lst,
            index_dir=FIX,
            expected_rom_md5=rom_md5,
            expected_listing_sha256=lst_sha,
        ).fetch()
        self.assertEqual(res.availability_state, AVAILABLE, res.reason)
        entry = res.payload["dtc_198_and_writers.tsv"]
        self.assertFalse(entry["truncated"])
        self.assertEqual(len(entry["rows"]), entry["row_count"])

    def test_synthetic_dtc_provider_preserves_duplicates_and_separates_domains(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            env = _build_synthetic_dtc_env(Path(td), duplicate_pcode=True)
            prov = DtcProvider(
                rom_path=env["rom_path"],
                index_dir=env["idx_dir"],
                expected_rom_sha256=env["rom_sha"],
                expected_slot_count=2,
                record_base=env["record_base"],
                pointer_base=env["pointer_base"],
            )
            res = prov.fetch()
            self.assertEqual(res.availability_state, AVAILABLE, res.reason)
            self.assertEqual(res.payload["summary"]["slot_count"], 2)
            self.assertEqual(res.payload["summary"]["duplicate_pcode_count"], 1)
            self.assertEqual(len(res.payload["dtc_records"]), 2)
            self.assertEqual(len(res.payload["runtime_status_slots"]), 2)
            self.assertEqual(len(res.payload["descriptor_pointers"]), 2)
            self.assertFalse(res.payload["descriptor_pointers"][0]["semantic_link_proven"])
            self.assertTrue(res.payload["dtc_records"][0]["is_target_proof"])
            self.assertEqual(res.payload["dtc_records"][0]["evidence_level"], "ROM_BYTE_VERIFIED")
            self.assertFalse(res.payload["raw_tables"]["dtc_198_crosswalk.tsv"]["truncated"])
            # Duplicate P0500 codes stay separate slots when queried by code.
            q_code = filter_dtc_payload(res.payload, pcode="P0500")
            self.assertEqual(q_code["match_count"], 2)
            q_helper = prov.query(helper="sub_A6E1C")
            self.assertEqual(q_helper["match_count"], 1)
            self.assertEqual(q_helper["matches"][0]["slot_idx"], 1)

    def test_dtc_provider_rejects_rom_byte_mismatch_and_out_of_range_slot(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            env = _build_synthetic_dtc_env(Path(td), duplicate_pcode=False)
            # Corrupt pointer byte in ROM -> UNAVAILABLE
            rom_path = Path(env["rom_path"])
            data = bytearray(rom_path.read_bytes())
            data[env["pointer_base"] + 3] ^= 0x01
            rom_path.write_bytes(data)
            bad_sha = hashlib.sha256(data).hexdigest()
            res = DtcProvider(
                rom_path=rom_path,
                index_dir=env["idx_dir"],
                expected_rom_sha256=bad_sha,
                expected_slot_count=2,
                record_base=env["record_base"],
                pointer_base=env["pointer_base"],
            ).fetch()
            self.assertEqual(res.availability_state, UNAVAILABLE)
            self.assertIn("pointer mismatch", res.reason)

            # Repair ROM, inject slot 2 writer event out-of-range -> UNAVAILABLE
            data[env["pointer_base"] + 3] ^= 0x01
            rom_path.write_bytes(data)
            good_sha = hashlib.sha256(data).hexdigest()
            wr_path = Path(env["idx_dir"]) / "dtc_198_and_writers.tsv"
            wr_path.write_text(
                wr_path.read_text(encoding="utf-8")
                + "0x90000\tsub_bad\twrite_helper\tsub_71F74\tFFFFA2C6\t0x252\t2\t0\tP9999\t-\tslot_array\tnop\n",
                encoding="utf-8",
            )
            res2 = DtcProvider(
                rom_path=rom_path,
                index_dir=env["idx_dir"],
                expected_rom_sha256=good_sha,
                expected_slot_count=2,
                record_base=env["record_base"],
                pointer_base=env["pointer_base"],
            ).fetch()
            self.assertEqual(res2.availability_state, UNAVAILABLE)
            self.assertIn("Out-of-range slot_idx=2", res2.reason)

    def test_pinned_el19a_198_slot_integration(self) -> None:
        rom_path = ROOT / "VERSA f501.bin"
        idx_dir = ROOT / "INDEX"
        if not rom_path.is_file() or not (idx_dir / "dtc_198_crosswalk.tsv").is_file():
            self.skipTest("Pinned EL19A ROM or INDEX not present")
        prov = DtcProvider(rom_path=rom_path, index_dir=idx_dir)
        res = prov.fetch()
        self.assertEqual(res.availability_state, AVAILABLE, res.reason)
        summary = res.payload["summary"]
        self.assertEqual(summary["slot_count"], 198)
        self.assertEqual(summary["record_range"], "0x12E38-0x13780")
        self.assertEqual(summary["pointer_range"], "0x13780-0x13A98")
        self.assertEqual(summary["ram_status_range"], "FFFFA074-FFFFA2C5")
        self.assertGreater(summary["duplicate_pcode_count"], 0)
        recs = res.payload["dtc_records"]
        self.assertEqual(recs[0]["pcode"], "P0500")
        self.assertEqual(recs[0]["rom_ea_hex"], "0x12E38")
        self.assertEqual(recs[1]["pcode"], "P1211")
        self.assertEqual(recs[1]["rom_ea_hex"], "0x12E44")
        self.assertEqual(recs[197]["pcode"], "P0116")
        self.assertEqual(recs[197]["rom_ea_hex"], "0x13774")
        # Navigate pilot slots P0101 (132) and P0456 (161).
        p0101 = filter_dtc_payload(res.payload, pcode="P0101", slot_idx=132)
        self.assertEqual(p0101["match_count"], 1)
        self.assertTrue(any(a["helper_or_via"] == "sub_71F74" for a in p0101["matches"][0]["monitor_associations"]))
        p0456 = filter_dtc_payload(res.payload, pcode="P0456", slot_idx=161)
        self.assertEqual(p0456["match_count"], 1)
        self.assertTrue(any(a["helper_or_via"] == "sub_A6E1C" for a in p0456["matches"][0]["monitor_associations"]))

    def test_scantool_dtc_index_is_additive_only(self) -> None:
        from unittest import mock
        from tools import context_aware_scantool as cli

        rom_path = ROOT / "VERSA f501.bin"
        idx_dir = ROOT / "INDEX"
        if not rom_path.is_file() or not (idx_dir / "dtc_198_crosswalk.tsv").is_file():
            self.skipTest("Pinned EL19A ROM or INDEX not present")
        raw_rom = rom_path.read_bytes()
        rom_sha = hashlib.sha256(raw_rom).hexdigest()
        scan_doc = {
            "schema": "sh7058-cross-rom-scan-v1",
            "input": {"decoded_rom_sha256": rom_sha},
            "tool": {"name": "synthetic", "source_sha256": "a" * 64},
            "layout": {"inference_method": "synthetic"},
            "summary": {"helper_count": 0, "call_count": 0, "resolved_call_count": 0, "unresolved_call_count": 0, "unique_resolved_table_bases": 0},
            "helpers": [], "calls": [], "tables": [],
        }
        catalogue = {
            "schema": "sh705x-per-address-catalogue-v1",
            "manifest": {"address_space": "file_offset", "processor_profile": "SH7058"},
            "candidates": [], "observations": [], "axes": [],
        }
        import copy
        import io
        from contextlib import redirect_stdout
        with tempfile.TemporaryDirectory() as td:
            out_a = Path(td) / "base"
            out_b = Path(td) / "with_dtc"
            with (
                mock.patch.object(cli, "load_any_rom", return_value=raw_rom),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": "8CMCKRN5", "fid_cpu": "SH7058"}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", side_effect=[copy.deepcopy(scan_doc), copy.deepcopy(scan_doc)]),
                mock.patch.object(cli, "to_per_address_catalogue", side_effect=[copy.deepcopy(catalogue), copy.deepcopy(catalogue)]),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(io.StringIO()),
            ):
                rc1 = cli.main(["--rom", str(rom_path), "--out-dir", str(out_a), "--profile", "SH7058"])
                rc2 = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_b), "--profile", "SH7058",
                    "--dtc-index-dir", str(idx_dir), "--dtc-code", "P0456",
                ])
            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)
            self.assertEqual(
                (out_a / "catalogue.json").read_bytes(),
                (out_b / "catalogue.json").read_bytes(),
            )
            self.assertFalse((out_a / "diagnostic_dtc.json").exists())
            dtc_out = (out_b / "diagnostic_dtc.json")
            self.assertTrue(dtc_out.is_file())
            import json
            dtc_doc = json.loads(dtc_out.read_text(encoding="utf-8"))
            self.assertEqual(dtc_doc["summary"]["slot_count"], 198)
            self.assertEqual(dtc_doc["navigation_matches"]["match_count"], 1)
            self.assertEqual(dtc_doc["navigation_matches"]["matches"][0]["slot_idx"], 161)


if __name__ == "__main__":
    unittest.main()
