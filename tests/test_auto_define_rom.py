#!/usr/bin/env python3
"""Focused verification tests for unified Nissan KB + turnkey auto_define_rom pipeline."""
from __future__ import annotations

import hashlib
import json
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for cand in (str(ROOT), str(TOOLS)):
    if cand not in sys.path:
        sys.path.insert(0, cand)

import romraider_xml_export as rxml
from auto_define_rom import auto_define_rom
from lib.romtool.nissan_kb import (
    JUKE_FI_SPECIFIC_SYMBOLS,
    JUKE_SEMANTIC_TRANSFER_EXCLUSIONS,
    NISSAN_KB_SCHEMA,
    _normalize_curve_16,
    _scaling_from_a2l_compu,
    _strip_v22_name,
    _target_exemplar_profile,
    _apply_target_feedback_overlay,
    build_nissan_kb,
    infer_target_aspiration,
    load_nissan_kb,
    match_catalogue_against_kb,
    select_primary_exemplar,
    save_nissan_kb,
)


class NissanAutoDefinerTests(unittest.TestCase):
    def test_asap2_rat_func_inversion_direction(self):
        # Ignition timing: raw = phys + 64 -> coeffs [0, 1, 64, 0, 0, 1] -> x*1-64
        ign_cm = {"name": "COMP_IGN", "unit": "deg", "coeffs": [0.0, 1.0, 64.0, 0.0, 0.0, 1.0]}
        sc_ign = _scaling_from_a2l_compu(ign_cm, "mMADV", "uint8")
        self.assertEqual(sc_ign["units"], "deg")
        self.assertEqual(sc_ign["expression"], "x*1-64")
        self.assertEqual(sc_ign["to_byte"], "(x+64)/1")

        # RPM: raw = phys / 50 -> coeffs [0, 1, 0, 0, 0, 50] -> x*50
        rpm_cm = {"name": "COMP_RPM", "unit": "rpm", "coeffs": [0.0, 1.0, 0.0, 0.0, 0.0, 50.0]}
        sc_rpm = _scaling_from_a2l_compu(rpm_cm, "mMRPM", "uint8")
        self.assertEqual(sc_rpm["expression"], "x*50")
        self.assertEqual(sc_rpm["to_byte"], "x/50")

        # Strip legacy V22 axis address suffixes cleanly
        self.assertEqual(
            _strip_v22_name("Axis_PedalDemand_Internal_Count @ 0x0fcbc (Y)"),
            "Axis_PedalDemand_Internal_Count",
        )

    def test_kb_save_and_load_roundtrip(self):
        kb = build_nissan_kb(ROOT, include_paired_xml_roms=False, include_a2l_pairs=False, include_exemplar_functions=False)
        self.assertEqual(kb["schema"], NISSAN_KB_SCHEMA)
        self.assertGreater(kb["summary"]["total_table_entries"], 300)
        self.assertEqual(kb["summary"]["m4r_quarantined_entries"], 0)
        self.assertTrue(kb["quarantine_rules"]["m4r_quarantine_lifted"])
        self.assertTrue(kb["quarantine_rules"]["juke_na_fi_separation"])
        self.assertIn("1TV1B", kb["aspiration_index"]["fi_codes"])
        self.assertIn("EL19A", kb["aspiration_index"]["na_codes"])
        self.assertEqual(infer_target_aspiration(None, "23710-1TV1B_Juke_MR16DDT.bin", kb), "fi")
        self.assertEqual(infer_target_aspiration(None, "VERSA f501.bin", kb), "na")
        self.assertGreater(kb["summary"]["query_domain_rule_count"], 0)
        self.assertGreater(kb["summary"]["consensus_axis_vectors"], 5)

        feedback_rows = {
            row["address_hex"]: row
            for row in kb["tables"]
            if row.get("target_feedback_evidence_refs")
        }
        self.assertEqual(
            set(feedback_rows),
            {"0x128FE", "0x12D58", "0x10EAA", "0x10ECA", "0x12B3E", "0x12B5E"},
        )
        self.assertTrue(all(row["authority"] == "target_verified" for row in feedback_rows.values()))
        self.assertTrue(all(row["scaling"]["name"] == "Raw_UWORD" for row in feedback_rows.values()))
        self.assertTrue(all("0x" not in row["name"] and "FFFF" not in row["name"] for row in feedback_rows.values()))
        self.assertEqual(kb["target_feedback"]["entry_count"], 6)
        self.assertEqual(kb["target_feedback"]["axis_override_count"], 4)

        legacy_m4r = [
            t for t in kb["tables"]
            if t.get("legacy_m4r_quarantined") and not t.get("target_feedback_evidence_refs")
        ]
        self.assertGreaterEqual(len(legacy_m4r), 25)
        for t in legacy_m4r:
            self.assertFalse(t["quarantined_m4r"])
            self.assertEqual(t["authority"], "raw_unresolved")

        with tempfile.TemporaryDirectory() as tmp:
            p = save_nissan_kb(kb, Path(tmp) / "kb.json.gz")
            reloaded = load_nissan_kb(p)
            self.assertEqual(reloaded["deterministic_id"], kb["deterministic_id"])
            self.assertEqual(reloaded["summary"], kb["summary"])

    def test_primary_exemplar_is_target_specific_and_keeps_all_sources(self):
        m4r_a = {
            "source_id": "m4r_ems3110_rd9a",
            "source_rom_sha256": "a" * 64,
            "engine_code": "M4R",
            "engine_family": "MR",
            "cylinder_count": 4,
            "aspiration_class": "na",
            "processor_profile": "EMS3110",
            "preferred_for_identifiers": ["EL19A"],
        }
        m4r_b = dict(m4r_a, source_id="m4r_ems3110_rd96", source_rom_sha256="b" * 64)
        v6 = {
            "source_id": "vq35de_sh7058",
            "source_rom_sha256": "c" * 64,
            "engine_code": "VQ35DE",
            "engine_family": "VQ",
            "cylinder_count": 6,
            "aspiration_class": "na",
            "processor_profile": "SH7058",
        }
        hr = {
            "source_id": "hr16de_sh7058",
            "source_rom_sha256": "d" * 64,
            "engine_code": "HR16DE",
            "engine_family": "HR",
            "cylinder_count": 4,
            "aspiration_class": "na",
            "processor_profile": "SH7058",
        }
        el19a = {
            "engine_code": "MR20DE",
            "engine_family": "MR",
            "cylinder_count": 4,
            "aspiration_class": "na",
            "processor_profile": "SH7058",
            "identifiers": ["EL19A"],
        }
        selection = select_primary_exemplar(el19a, [v6, hr, m4r_a, m4r_b])
        self.assertTrue(selection["primary"]["source_id"].startswith("m4r_ems3110_"))
        self.assertEqual(len(selection["ranked_sources"]), 4)
        self.assertEqual(selection["source_count"], 4)

        z350 = {
            "engine_code": "VQ35DE",
            "engine_family": "VQ",
            "cylinder_count": 6,
            "aspiration_class": "na",
            "processor_profile": "SH7058",
            "identifiers": ["350Z"],
        }
        self.assertEqual(select_primary_exemplar(z350, [m4r_a, v6, hr])["primary"]["source_id"], "vq35de_sh7058")

        path_target = _target_exemplar_profile(
            {
                "manifest": {"input": {"rom_path": r"C:\work\EL19A\350Z_stock.bin"}},
            },
            {
                "vehicle_identity_index": {
                    "350Z": [{
                        "engine_code": "VQ35DE",
                        "engine_family": "VQ",
                        "cylinder_count": 6,
                        "aspiration_class": "na",
                    }],
                },
            },
            "e" * 64,
            "na",
        )
        self.assertIn("350Z", path_target["identifiers"])
        self.assertNotIn("EL19A", path_target["identifiers"])
        self.assertEqual(select_primary_exemplar(path_target, [m4r_a, v6, hr])["primary"]["source_id"], "vq35de_sh7058")

    def test_kb_ingests_paired_m4r_ems3110_exemplars(self):
        kb = build_nissan_kb(
            ROOT,
            include_paired_xml_roms=False,
            include_a2l_pairs=True,
            include_exemplar_functions=False,
        )
        m4r_profiles = [
            row for row in kb["exemplar_source_profiles"]
            if str(row.get("source_id") or "").startswith("m4r_ems3110_")
        ]
        self.assertEqual(len(m4r_profiles), 2)
        self.assertTrue(all(row["engine_family"] == "MR" for row in m4r_profiles))
        self.assertTrue(all(row["cylinder_count"] == 4 for row in m4r_profiles))
        self.assertTrue(all(row["aspiration_class"] == "na" for row in m4r_profiles))
        self.assertGreater(
            sum(1 for row in kb["tables"] if str(row.get("source_id") or "").startswith("m4r_ems3110_")),
            10000,
        )
        target = {
            "engine_code": "MR20DE",
            "engine_family": "MR",
            "cylinder_count": 4,
            "aspiration_class": "na",
            "processor_profile": "SH7058",
            "identifiers": ["EL19A"],
        }
        donors = [row for row in kb["exemplar_source_profiles"] if row.get("source_id") != "el19a_v22_xml"]
        selection = select_primary_exemplar(target, donors)
        self.assertTrue(selection["primary"]["source_id"].startswith("m4r_ems3110_"))
        self.assertEqual(selection["source_count"], len(donors))

    def _synthetic_kb_and_target(self):
        rom = bytearray([0xFF] * 0x4000)

        # 0x1000: Target verified 2x2 uint16
        struct.pack_into(">4H", rom, 0x1000, 100, 200, 300, 400)
        ver_pay_sha = hashlib.sha256(rom[0x1000:0x1008]).hexdigest()

        # 0x1200: Consensus payload 4x1 uint8 (distinct >= 4 bytes)
        rom[0x1200:0x1204] = bytes([10, 30, 55, 90])
        cons_pay_sha = hashlib.sha256(rom[0x1200:0x1204]).hexdigest()

        # 0x1400: Single-donor provisional 4x1 uint8
        rom[0x1400:0x1404] = bytes([12, 24, 36, 48])
        prov_pay_sha = hashlib.sha256(rom[0x1400:0x1404]).hexdigest()

        # 0x1600: Former M4R quarantined entry in target V22, now lifted & unlocked by SH7058 donor match
        rom[0x1600:0x1604] = bytes([7, 14, 21, 28])
        m4r_pay_sha = hashlib.sha256(rom[0x1600:0x1604]).hexdigest()

        # 0x1800: Excluded Juke symbol 4x1 uint8 (MUST NEVER promote in any mode!)
        rom[0x1800:0x1804] = bytes([5, 15, 25, 35])
        juke_pay_sha = hashlib.sha256(rom[0x1800:0x1804]).hexdigest()

        # 0x1900: Forced-induction Juke MR16DDT turbo map (blocked on NA, allowed on FI!)
        rom[0x1900:0x1904] = bytes([18, 36, 72, 108])
        fi_pay_sha = hashlib.sha256(rom[0x1900:0x1904]).hexdigest()

        # 0x1A00: Unknown raw table WITH an explicit RPM axis at 0x2000 matching KB axis vector!
        rom[0x1A00:0x1A04] = bytes([1, 2, 3, 4])
        rom[0x2000:0x2004] = bytes([8, 16, 24, 32])  # x*50 -> 400..1600 RPM
        ax_sha = hashlib.sha256(rom[0x2000:0x2004]).hexdigest()

        # 0x2100: Pinned 1D scalar
        struct.pack_into(">H", rom, 0x2100, 3200)
        target_sha = hashlib.sha256(bytes(rom)).hexdigest()

        rpm_sc = {"name": "Axis_RPM_x50", "units": "RPM", "expression": "x*50", "to_byte": "x/50", "format": "0", "fineincrement": "50", "coarseincrement": "200", "storagetype": "uint8", "endian": "big"}
        deg_sc = {"name": "Ign_Deg", "units": "deg", "expression": "x*1-64", "to_byte": "x+64", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "uint8", "endian": "big"}
        pct_sc = {"name": "Load_Pct", "units": "%", "expression": "x*0.5", "to_byte": "x/0.5", "format": "0.0", "fineincrement": "0.5", "coarseincrement": "5", "storagetype": "uint16", "endian": "big"}

        kb = {
            "schema": NISSAN_KB_SCHEMA,
            "aspiration_index": {"fi_codes": ["1TV1B"], "na_codes": ["EL19A"]},
            "domain_scalings": {},
            "axis_vectors": {
                f"{ax_sha}:uint8:4": {
                    "key": f"{ax_sha}:uint8:4",
                    "axis_sha256": ax_sha,
                    "storagetype": "uint8",
                    "count": 4,
                    "raw_values": [8, 16, 24, 32],
                    "monotonicity": "strictly_increasing",
                    "name": "Engine Speed",
                    "scaling": rpm_sc,
                    "consensus": True,
                    "conflict": False,
                    "distinct_rom_count": 2,
                    "sources": ["el19a_v22_xml", "v4y713_sh7058_a2l"],
                    "fi_only": False,
                }
            },
            "exemplar_functions": [],
            "tables": [
                {
                    "kb_id": "t1", "source_kind": "el19a_v22_xml", "source_id": "el19a_v22_xml",
                    "source_rom_sha256": target_sha, "fid": "TEST1", "authority": "target_verified",
                    "quarantined_m4r": False, "excluded_juke": False, "aspiration_class": "na",
                    "raw_name": "Target Load Map", "name": "Target Load Map", "category": "Load",
                    "table_type": "3D", "element_type": "uint16", "dim1": 2, "dim2": 2,
                    "address": 0x1000, "address_hex": "0x01000", "payload_sha256": ver_pay_sha,
                    "distinct_byte_values": 5, "scaling": pct_sc, "axes": [],
                },
                {
                    "kb_id": "c1", "source_kind": "el19a_v22_xml", "source_id": "el19a_v22_xml",
                    "source_rom_sha256": "1" * 64, "fid": "DON1", "authority": "sh7058_consensus",
                    "quarantined_m4r": False, "excluded_juke": False, "aspiration_class": "na",
                    "raw_name": "Consensus Timing", "name": "Consensus Timing", "category": "Ignition",
                    "table_type": "2D", "element_type": "uint8", "dim1": 4, "dim2": 1,
                    "address": 0x5000, "address_hex": "0x05000", "payload_sha256": cons_pay_sha,
                    "distinct_byte_values": 4, "scaling": deg_sc, "axes": [],
                },
                {
                    "kb_id": "c2", "source_kind": "a2l_paired", "source_id": "v4y713_sh7058_a2l",
                    "source_rom_sha256": "2" * 64, "fid": "DON2", "authority": "paired_donor",
                    "quarantined_m4r": False, "excluded_juke": False, "aspiration_class": "na",
                    "raw_name": "Consensus Timing", "name": "Consensus Timing", "category": "Ignition",
                    "table_type": "2D", "element_type": "uint8", "dim1": 4, "dim2": 1,
                    "address": 0x6000, "address_hex": "0x06000", "payload_sha256": cons_pay_sha,
                    "distinct_byte_values": 4, "scaling": deg_sc, "axes": [],
                },
                {
                    "kb_id": "p1", "source_kind": "a2l_paired", "source_id": "v4y713_sh7058_a2l",
                    "source_rom_sha256": "3" * 64, "fid": "DON3", "authority": "paired_donor",
                    "quarantined_m4r": False, "excluded_juke": False, "aspiration_class": "na",
                    "raw_name": "Single Donor Fuel Adder", "name": "Single Donor Fuel Adder", "category": "Fuel",
                    "table_type": "2D", "element_type": "uint8", "dim1": 4, "dim2": 1,
                    "address": 0x7000, "address_hex": "0x07000", "payload_sha256": prov_pay_sha,
                    "distinct_byte_values": 4, "scaling": deg_sc, "axes": [],
                },
                {
                    "kb_id": "m1_v22", "source_kind": "el19a_v22_xml", "source_id": "el19a_v22_xml",
                    "source_rom_sha256": target_sha, "fid": "TEST1", "authority": "raw_unresolved",
                    "quarantined_m4r": False, "legacy_m4r_quarantined": True, "excluded_juke": False, "aspiration_class": "na",
                    "raw_name": "RAW_01600", "name": "RAW_01600", "category": "M4R Quarantined",
                    "table_type": "2D", "element_type": "uint8", "dim1": 4, "dim2": 1,
                    "address": 0x1600, "address_hex": "0x01600", "payload_sha256": m4r_pay_sha,
                    "distinct_byte_values": 4, "scaling": deg_sc, "axes": [],
                },
                {
                    "kb_id": "m1_sh", "source_kind": "a2l_paired", "source_id": "v4y713_sh7058_a2l",
                    "source_rom_sha256": "4" * 64, "fid": "DON4", "authority": "paired_donor",
                    "quarantined_m4r": False, "excluded_juke": False, "aspiration_class": "na",
                    "raw_name": "mTHPAMB", "name": "mTHPAMB - Ambient Temp Compensation", "symbol": "mTHPAMB",
                    "category": "Temperature", "table_type": "2D", "element_type": "uint8", "dim1": 4, "dim2": 1,
                    "address": 0x7500, "address_hex": "0x07500", "payload_sha256": m4r_pay_sha,
                    "distinct_byte_values": 4, "scaling": deg_sc, "axes": [],
                },
                {
                    "kb_id": "j1", "source_kind": "a2l_paired", "source_id": "juke_sh7058_a2l",
                    "source_rom_sha256": "5" * 64, "fid": "JUKE", "authority": "excluded_juke",
                    "quarantined_m4r": False, "excluded_juke": True, "aspiration_class": "fi",
                    "raw_name": "mTRPAMB", "name": "mTRPAMB", "symbol": "mTRPAMB", "category": "Excluded",
                    "table_type": "2D", "element_type": "uint8", "dim1": 4, "dim2": 1,
                    "address": 0x7800, "address_hex": "0x07800", "payload_sha256": juke_pay_sha,
                    "distinct_byte_values": 4, "scaling": deg_sc, "axes": [],
                },
                {
                    "kb_id": "fi1", "source_kind": "a2l_paired", "source_id": "juke_sh7058_a2l",
                    "source_rom_sha256": "6" * 64, "fid": "1TV1B", "authority": "paired_donor",
                    "quarantined_m4r": False, "excluded_juke": False, "aspiration_class": "fi",
                    "raw_name": "mMWGDUTY", "name": "mMWGDUTY - Wastegate Duty", "symbol": "mMWGDUTY",
                    "category": "Turbo Control", "table_type": "2D", "element_type": "uint8", "dim1": 4, "dim2": 1,
                    "address": 0x7A00, "address_hex": "0x07A00", "payload_sha256": fi_pay_sha,
                    "distinct_byte_values": 4, "scaling": pct_sc, "axes": [],
                },
                {
                    "kb_id": "s1", "source_kind": "el19a_v22_xml", "source_id": "el19a_v22_xml",
                    "source_rom_sha256": target_sha, "fid": "TEST1", "authority": "target_verified",
                    "quarantined_m4r": False, "excluded_juke": False, "aspiration_class": "na",
                    "raw_name": "Rev Limit", "name": "Rev Limit", "category": "Limiters",
                    "table_type": "1D", "element_type": "uint16", "dim1": 1, "dim2": 1,
                    "address": 0x2100, "address_hex": "0x02100", "payload_sha256": hashlib.sha256(rom[0x2100:0x2102]).hexdigest(),
                    "distinct_byte_values": 2, "raw_scalar_val": 3200, "scaling": pct_sc, "axes": [],
                },
            ],
        }

        catalogue = {
            "manifest": {"processor_profile": "SH7058", "input": {"decoded_rom_sha256": target_sha, "decoded_rom_size_bytes": len(rom)}},
            "axes": [{
                "axis_id": "ax-2000",
                "address": 0x2000,
                "address_hex": "0x02000",
                "axis_type": "uint8",
                "count": 4,
                "shared_count": 1,
                "sha256": ax_sha,
            }],
            "observations": [],
            "candidates": [
                {"candidate_id": "c-1000", "base": 0x1000, "base_hex": "0x01000", "address_space": "rom_ea", "call_pcs": [0x100], "helper_addresses": [], "axis_links": [], "geometry_conflict": False, "geometry_variants": [{"helper_kind": "3D_U16", "element_type": "uint16", "dim1": 2, "dim2": 2, "byte_length": 8, "end_exclusive": 0x1008, "in_bounds": True, "distinct_byte_values": 5}]},
                {"candidate_id": "c-1200", "base": 0x1200, "base_hex": "0x01200", "address_space": "rom_ea", "call_pcs": [0x110], "helper_addresses": [], "axis_links": [], "geometry_conflict": False, "geometry_variants": [{"helper_kind": "2D_U8", "element_type": "uint8", "dim1": 4, "dim2": 1, "byte_length": 4, "end_exclusive": 0x1204, "in_bounds": True, "distinct_byte_values": 4}]},
                {"candidate_id": "c-1400", "base": 0x1400, "base_hex": "0x01400", "address_space": "rom_ea", "call_pcs": [0x120], "helper_addresses": [], "axis_links": [], "geometry_conflict": False, "geometry_variants": [{"helper_kind": "2D_U8", "element_type": "uint8", "dim1": 4, "dim2": 1, "byte_length": 4, "end_exclusive": 0x1404, "in_bounds": True, "distinct_byte_values": 4}]},
                {"candidate_id": "c-1600", "base": 0x1600, "base_hex": "0x01600", "address_space": "rom_ea", "call_pcs": [0x130], "helper_addresses": [], "axis_links": [], "geometry_conflict": False, "geometry_variants": [{"helper_kind": "2D_U8", "element_type": "uint8", "dim1": 4, "dim2": 1, "byte_length": 4, "end_exclusive": 0x1604, "in_bounds": True, "distinct_byte_values": 4}]},
                {"candidate_id": "c-1800", "base": 0x1800, "base_hex": "0x01800", "address_space": "rom_ea", "call_pcs": [0x140], "helper_addresses": [], "axis_links": [], "geometry_conflict": False, "geometry_variants": [{"helper_kind": "2D_U8", "element_type": "uint8", "dim1": 4, "dim2": 1, "byte_length": 4, "end_exclusive": 0x1804, "in_bounds": True, "distinct_byte_values": 4}]},
                {"candidate_id": "c-1900", "base": 0x1900, "base_hex": "0x01900", "address_space": "rom_ea", "call_pcs": [0x145], "helper_addresses": [], "axis_links": [], "geometry_conflict": False, "geometry_variants": [{"helper_kind": "2D_U8", "element_type": "uint8", "dim1": 4, "dim2": 1, "byte_length": 4, "end_exclusive": 0x1904, "in_bounds": True, "distinct_byte_values": 4}]},
                {"candidate_id": "c-1A00", "base": 0x1A00, "base_hex": "0x01A00", "address_space": "rom_ea", "call_pcs": [0x150], "helper_addresses": [], "axis_links": [{"role": "axis1", "axis_id": "ax-2000"}], "geometry_conflict": False, "geometry_variants": [{"helper_kind": "2D_AXIS", "element_type": "uint8", "dim1": 4, "dim2": 1, "byte_length": 4, "end_exclusive": 0x1A04, "in_bounds": True, "distinct_byte_values": 4}]},
            ],
            "scalar_candidates": [
                {"address": 0x2100, "address_hex": "0x02100", "usage_class": "scalar_compare", "inferred_storage": "uint16"},
                {"address": 0x2200, "address_hex": "0x02200", "usage_class": "scalar_compare", "inferred_storage": "uint8"},
            ],
        }
        return bytes(rom), kb, catalogue

    def test_target_feedback_axis_overrides_are_rom_pinned(self):
        rom_b, kb, cat = self._synthetic_kb_and_target()
        target_sha = hashlib.sha256(rom_b).hexdigest()
        kb["target_feedback"] = {
            "target_rom_sha256": target_sha,
            "axis_overrides": {
                "0x02000": {
                    "name": "Target query coordinate (raw)",
                    "storagetype": "uint8",
                    "count": 4,
                    "scaling": {
                        "name": "Raw_UBYTE",
                        "units": "raw",
                        "expression": "x",
                        "to_byte": "x",
                        "format": "0",
                        "fineincrement": "1",
                        "coarseincrement": "5",
                        "storagetype": "uint8",
                        "endian": "big",
                    },
                }
            },
        }

        matched = match_catalogue_against_kb(cat, kb, rom_bytes=rom_b, mode="consensus")
        self.assertEqual(matched["axis_resolutions"]["0X02000"]["name"], "Target query coordinate (raw)")
        self.assertEqual(matched["axis_resolutions"]["0X02000"]["basis"], "kb_target_trace_feedback")
        self.assertEqual(matched["axis_resolutions"]["0X02000"]["scaling"]["name"], "Raw_UBYTE")
        self.assertEqual(matched["summary"]["target_feedback_axis_override_count"], 1)

        kb["target_feedback"]["target_rom_sha256"] = "f" * 64
        unmatched = match_catalogue_against_kb(cat, kb, rom_bytes=rom_b, mode="consensus")
        self.assertEqual(unmatched["axis_resolutions"]["0X02000"]["name"], "Engine Speed")
        self.assertEqual(unmatched["summary"]["target_feedback_axis_override_count"], 0)

    def test_target_feedback_rejects_changed_source_hashes(self):
        feedback = {
            "schema": "nissan-sh705x-target-feedback-v1",
            "target_rom_sha256": "a" * 64,
            "base_xml_sha256": "b" * 64,
            "tables": [],
            "axis_overrides": [],
        }
        with self.assertRaisesRegex(ValueError, "ROM SHA-256"):
            _apply_target_feedback_overlay(
                [], [], feedback, rom_bytes=b"", target_rom_sha256="c" * 64, source_xml_sha256="b" * 64,
            )
        with self.assertRaisesRegex(ValueError, "base XML SHA-256"):
            _apply_target_feedback_overlay(
                [], [], feedback, rom_bytes=b"", target_rom_sha256="a" * 64, source_xml_sha256="d" * 64,
            )

    def test_mode_tiers_lifted_m4r_and_juke_na_fi_separation(self):
        rom_b, kb, cat = self._synthetic_kb_and_target()

        # Conservative mode: ONLY target_verified promotes; consensus/provisional/FI/Juke/axes stay raw
        m_cons = match_catalogue_against_kb(cat, kb, rom_bytes=rom_b, mode="consensus", scalar_candidates=cat["scalar_candidates"])
        self.assertEqual(m_cons["target_aspiration"], "na")
        self.assertEqual(m_cons["summary"]["m4r_quarantined_count"], 0)
        self.assertGreaterEqual(m_cons["summary"]["juke_fi_blocked_count"], 2)
        res_cons = rxml.resolve_candidate_evidence(
            cat,
            target_verified_semantics=m_cons["target_verified_semantics"],
            sh7058_consensus=m_cons["sh7058_consensus"],
            provisional_leads=m_cons["provisional_leads"],
            axis_resolutions=m_cons["axis_resolutions"],
            scalar_candidates=cat["scalar_candidates"],
            scalar_resolutions=m_cons["scalar_resolutions"],
        )
        xml_strict, prov_strict, val_strict, _ = rxml.generate_romraider_preview(
            cat, res_cons, rom_bytes=rom_b, protocol_profile="pre-dec5-conservative", include_scalars=True
        )
        self.assertTrue(val_strict["valid"], val_strict["errors"])
        by_addr_strict = {r["address_hex"]: r for r in prov_strict["emitted_tables"]}
        self.assertEqual(by_addr_strict["0x01000"]["name_source"], "target_verified")
        self.assertEqual(by_addr_strict["0x01200"]["name_source"], "raw_placeholder")
        self.assertEqual(by_addr_strict["0x02100"]["name_source"], "kb_pinned_target_scalar")
        self.assertEqual(by_addr_strict["0x02200"]["scaling"], "Raw_UBYTE")

        # Verify 1D scalars carry inline <scaling> elements!
        root_strict = ET.fromstring(xml_strict)
        one_d_nodes = [t for t in root_strict.findall("./rom/table") if t.attrib.get("type") == "1D"]
        self.assertEqual(len(one_d_nodes), 2)
        for node in one_d_nodes:
            self.assertEqual(len(node.findall("./scaling")), 1)

        # Consensus mode: sh7058_consensus & consensus axis on 0x01A00 promote; single-donor, Juke & FI stay raw on NA
        xml_dec5, prov_dec5, val_dec5, _ = rxml.generate_romraider_preview(
            cat, res_cons, rom_bytes=rom_b, protocol_profile="dec5-shift", include_scalars=True
        )
        self.assertTrue(val_dec5["valid"], val_dec5["errors"])
        by_addr_dec5 = {r["address_hex"]: r for r in prov_dec5["emitted_tables"]}
        self.assertEqual(by_addr_dec5["0x01200"]["xml_name"], "Consensus Timing [SH7058-CONSENSUS]")
        self.assertEqual(by_addr_dec5["0x01200"]["scaling"], "Ign_Deg")
        self.assertEqual(by_addr_dec5["0x01400"]["name_source"], "raw_placeholder")
        self.assertEqual(by_addr_dec5["0x01600"]["name_source"], "raw_placeholder")
        self.assertEqual(by_addr_dec5["0x01800"]["name_source"], "raw_placeholder")
        self.assertEqual(by_addr_dec5["0x01900"]["name_source"], "raw_placeholder")
        root_dec5 = ET.fromstring(xml_dec5)
        raw_with_ax = next(t for t in root_dec5.findall("./rom/table") if t.attrib.get("storageaddress") == "0x01A00")
        ax_child = raw_with_ax.find("./table")
        self.assertEqual(ax_child.attrib["name"], "Engine Speed")
        self.assertEqual(ax_child.attrib["scaling"], "Axis_RPM_x50")

        # Full mode on NA target: former M4R slot 0x01600 unlocks via SH7058 match, single-donor promotes,
        # while Juke excluded + FI turbo symbols remain STRICTLY blocked!
        m_full = match_catalogue_against_kb(cat, kb, rom_bytes=rom_b, mode="full", scalar_candidates=cat["scalar_candidates"], target_aspiration="na")
        res_full = rxml.resolve_candidate_evidence(
            cat,
            target_verified_semantics=m_full["target_verified_semantics"],
            sh7058_consensus=m_full["sh7058_consensus"],
            provisional_leads=m_full["provisional_leads"],
            axis_resolutions=m_full["axis_resolutions"],
            scalar_candidates=cat["scalar_candidates"],
            scalar_resolutions=m_full["scalar_resolutions"],
        )
        _, prov_full, val_full, _ = rxml.generate_romraider_preview(
            cat,
            res_full,
            rom_bytes=rom_b,
            protocol_profile="dec5-shift",
            allow_provisional_donor_names=True,
            allow_provisional_donor_scalings=True,
            include_scalars=True,
        )
        self.assertTrue(val_full["valid"], val_full["errors"])
        by_addr_full = {r["address_hex"]: r for r in prov_full["emitted_tables"]}
        self.assertIn("Single Donor Fuel Adder", by_addr_full["0x01400"]["xml_name"])
        self.assertEqual(by_addr_full["0x01400"]["scaling"], "Ign_Deg")
        self.assertIn("mTHPAMB", by_addr_full["0x01600"]["xml_name"])
        self.assertEqual(by_addr_full["0x01800"]["name_source"], "raw_placeholder")
        self.assertEqual(by_addr_full["0x01900"]["name_source"], "raw_placeholder")
        self.assertNotIn("mTRPAMB", by_addr_full["0x01800"]["xml_name"])
        self.assertNotIn("mMWGDUTY", by_addr_full["0x01900"]["xml_name"])
        self.assertIn("mTRPAMB", JUKE_SEMANTIC_TRANSFER_EXCLUSIONS)
        self.assertIn("mMWGDUTY", JUKE_FI_SPECIFIC_SYMBOLS)

        # Full mode on FI target: FI-specific mMWGDUTY is allowed to resolve, while excluded_juke mTRPAMB remains blocked
        m_fi = match_catalogue_against_kb(cat, kb, rom_bytes=rom_b, mode="full", scalar_candidates=cat["scalar_candidates"], target_aspiration="fi")
        self.assertEqual(m_fi["target_aspiration"], "fi")
        self.assertIn("0X01900", m_fi["provisional_leads"])
        self.assertIn("mMWGDUTY", m_fi["provisional_leads"]["0X01900"]["name"])
        self.assertNotIn("0X01800", m_fi["provisional_leads"])

    def test_auto_define_consumes_table_binding_decisions_artifact_and_sibling(self):
        kb = {"schema": NISSAN_KB_SCHEMA, "axis_vectors": {}, "exemplar_functions": [], "tables": []}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_rom = root / "empty_ff.bin"
            fake_rom.write_bytes(b"\xFF" * (128 * 1024))
            decisions = {
                "schema": "sh705x-table-binding-decisions-v1",
                "summary": {"total_decisions": 0, "decisions_by_disposition": {}},
                "decisions": [],
                "dimension_resolutions": {},
            }
            dec_path = root / "table_binding_decisions.json"
            dec_path.write_text(json.dumps(decisions), encoding="utf-8")
            res = auto_define_rom(
                fake_rom,
                out_dir=root / "out-explicit",
                kb=kb,
                include_scalars=False,
                flow_mode="bounded",
                table_binding_decisions=dec_path,
            )
            self.assertTrue(res["validation"]["valid"])
            self.assertTrue(res["table_binding_decisions"]["present"])
            self.assertEqual(res["table_binding_decisions"]["schema"], "sh705x-table-binding-decisions-v1")
            self.assertEqual(res["table_binding_decisions"]["path"], str(dec_path))
            self.assertFalse(res["table_binding_decisions"]["is_target_proof"])
            self.assertFalse(res["table_binding_decisions"]["semantic_equivalence_asserted"])

            run_dir = root / "context-run"
            run_dir.mkdir()
            (run_dir / "axis_isolation.jsonl").write_text("", encoding="utf-8")
            sibling_dec = run_dir / "table_binding_decisions.json"
            sibling_dec.write_text(json.dumps(decisions), encoding="utf-8")
            res_sib = auto_define_rom(
                fake_rom,
                out_dir=root / "out-sibling",
                kb=kb,
                include_scalars=False,
                flow_mode="bounded",
                axis_isolation_jsonl=run_dir / "axis_isolation.jsonl",
            )
            self.assertTrue(res_sib["validation"]["valid"])
            self.assertTrue(res_sib["table_binding_decisions"]["present"])
            self.assertEqual(res_sib["table_binding_decisions"]["path"], str(sibling_dec))

    def test_refuses_calibrations_dir_and_handles_negative_control_rom(self):
        kb = {"schema": NISSAN_KB_SCHEMA, "axis_vectors": {}, "exemplar_functions": [], "tables": []}
        with tempfile.TemporaryDirectory() as tmp:
            fake_rom = Path(tmp) / "empty_ff.bin"
            fake_rom.write_bytes(b"\xFF" * (128 * 1024))
            with self.assertRaises(ValueError):
                auto_define_rom(fake_rom, out_dir=ROOT / "CALIBRATIONS" / "illegal_out", kb=kb, include_scalars=False)
            res = auto_define_rom(fake_rom, out_dir=Path(tmp) / "out", kb=kb, include_scalars=False, flow_mode="bounded")
            self.assertTrue(res["validation"]["valid"])
            self.assertEqual(res["metadata"]["aspiration"], "na")
            self.assertEqual(res["export_summary"]["table_count"], 0)

    def test_standard_definition_emits_ncfc_sidecar_non_promoting(self):
        from lib.romtool.ncfc_corpus import NCFC_SCHEMA
        kb = {"schema": NISSAN_KB_SCHEMA, "axis_vectors": {}, "exemplar_functions": [], "tables": []}
        ncfc = {
            "schema": NCFC_SCHEMA,
            "deterministic_id": "test_ncfc_std_v1",
            "em43a_quarantine": {"enforced": True},
            "partitions": {
                "template_library": {"by_payload_sha": {}, "by_geometry": {}, "expected_families_by_cohort": {}, "family_profile_count": 0},
                "full_geometry": {"by_payload_sha": {}, "by_geometry": {}},
                "axis_templates": {"by_payload_sha": {}},
                "value_motifs": {"by_geom_elem": {}},
                "mr_cfg_context": {"by_callee_pc_rom": {}},
                "el19a_leads": {"by_address": {}},
                "xml_crosswalk": {"by_payload_sha": {}},
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            fake_rom = Path(tmp) / "empty_ff.bin"
            fake_rom.write_bytes(b"\xFF" * (128 * 1024))
            res = auto_define_rom(
                fake_rom,
                out_dir=Path(tmp) / "out",
                kb=kb,
                ncfc_index=ncfc,
                ncfc_index_path=None,
                include_scalars=False,
                flow_mode="bounded",
                output_type="definition",
                mode="consensus",
            )
            self.assertEqual(res["output_type"], "definition")
            self.assertTrue(res["tuning_allowed"])
            ncfc_path = Path(res["outputs"]["ncfc_matches_path"])
            self.assertTrue(ncfc_path.is_file())
            self.assertEqual(res["ncfc"]["deterministic_id"], "test_ncfc_std_v1")
            self.assertFalse(res["ncfc"]["is_target_proof"])
            self.assertFalse(res["ncfc"]["semantic_equivalence_asserted"])
            self.assertFalse(res["ncfc"]["transfer_applied"])

    def test_definition_mode_integrates_ncfc_audit_expected_catalog_and_workbench_cli(self):
        from lib.romtool.ncfc_corpus import NCFC_SCHEMA
        import subprocess

        rom = bytearray(b"\xFF" * (128 * 1024))
        rom[0x1000:0x1004] = bytes([10, 20, 30, 40])
        cat_doc = {
            "source_rom_sha256": hashlib.sha256(bytes(rom)).hexdigest(),
            "signatures": [
                {"address": "0x01000", "axes": []},
            ],
        }
        ncfc = {
            "schema": NCFC_SCHEMA,
            "deterministic_id": "test_ncfc_expected_v1",
            "em43a_quarantine": {"enforced": True},
            "partitions": {
                "template_library": {"by_payload_sha": {}, "by_geometry": {}, "expected_families_by_cohort": {}, "family_profile_count": 0},
                "full_geometry": {"by_payload_sha": {}, "by_geometry": {}},
                "axis_templates": {"by_payload_sha": {}},
                "value_motifs": {"by_geom_elem": {}},
                "mr_cfg_context": {"by_callee_pc_rom": {}},
                "el19a_leads": {"by_address": {}},
                "xml_crosswalk": {"by_payload_sha": {}},
            },
        }
        kb = {"schema": NISSAN_KB_SCHEMA, "axis_vectors": {}, "exemplar_functions": [], "tables": []}
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            rom_p = tdir / "synth.bin"
            rom_p.write_bytes(bytes(rom))
            cat_p = tdir / "expected_cat.json"
            cat_p.write_text(json.dumps(cat_doc), encoding="utf-8")

            res = auto_define_rom(
                rom_p,
                out_dir=tdir / "out_std",
                kb=kb,
                ncfc_index=ncfc,
                ncfc_index_path=None,
                expected_catalog_path=cat_p,
                include_scalars=False,
                flow_mode="bounded",
                output_type="definition",
                mode="conservative",
            )
            self.assertTrue(res["validation"]["valid"])
            prov = json.loads(Path(res["outputs"]["provenance_path"]).read_text(encoding="utf-8"))
            unres = json.loads(Path(res["outputs"]["unresolved_path"]).read_text(encoding="utf-8"))
            xml_text = Path(res["outputs"]["xml_path"]).read_text(encoding="utf-8")
            self.assertIn("NCFC CORPUS AUDIT (NON-PROMOTING)", xml_text)
            self.assertIn("ncfc", prov)
            self.assertEqual(prov["ncfc"]["expected_catalog_coverage"]["expected_root_count"], 1)
            self.assertFalse(prov["ncfc"]["is_target_proof"])
            self.assertIn("expected_catalog_coverage", unres["ncfc"])
            self.assertEqual(unres["ncfc"]["expected_catalog_coverage"]["expected_root_count"], 1)

            ncfc_file = tdir / "ncfc_idx.json"
            ncfc_file.write_text(json.dumps(ncfc), encoding="utf-8")
            audit_out = tdir / "wb_audit.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "nissan_sh705x_workbench.py"),
                    "ncfc-audit",
                    "--rom",
                    str(rom_p),
                    "--ncfc-index",
                    str(ncfc_file),
                    "--expected-catalog",
                    str(cat_p),
                    "--flow-mode",
                    "bounded",
                    "--json-out",
                    str(audit_out),
                ],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            wb_rep = json.loads(audit_out.read_text(encoding="utf-8"))
            self.assertFalse(wb_rep["is_target_proof"])
            self.assertEqual(wb_rep["expected_catalog_coverage"]["expected_root_count"], 1)


if __name__ == "__main__":
    unittest.main()
