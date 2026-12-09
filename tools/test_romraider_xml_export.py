#!/usr/bin/env python3
"""Synthetic regression tests for tools/romraider_xml_export.py (Milestone 4).

Tests 4-dimension confidence resolution, strict Tier D raw naming/scaling barriers,
explicit shared axes vs computed implicit grid stubs (`Static Y Axis`), XML validation,
CALIBRATIONS/ write protection, strict atomic preview preservation, and end-to-end
CLI execution on strictly synthetic fixtures (zero real ROMs). It also covers the
read-only xml-audit command (WO70056) with synthetic structural, payload and evidence
pinning fixtures.
"""

import contextlib
from html import unescape
import hashlib
import io
import json
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import romraider_ref_index as ridx
import romraider_xml_export as rxml
import sh705x_discovery_v2 as d2
from sh7058_cross_rom_scanner import (
    HelperSpec,
    build_scan_export,
    discover_helpers,
    extract_calls,
)


def _synth_multi_helper_rom() -> bytes:
    """Build a synthetic SH-2 ROM containing Pattern B (2D_AXIS) + Pattern A (2D_IMPL)."""
    rom = bytearray([0xFF] * 0x24000)
    hdr = b"1SYNTHM4\x00\x00DATABASE\x00SH705822N"
    rom[0x08300 : 0x08300 + len(hdr)] = hdr
    # Tag FID pointer metadata? Not strictly needed, parse_nissan_metadata handles gracefully

    # Sub-search stub @ 0x20800
    struct.pack_into(">2H", rom, 0x20800, 0x000C, 0x000B)

    # 1) Pattern B 2D_AXIS helper @ 0x20000 (4 x uint16 + uint8 axis)
    for idx, w in enumerate([0x4F22, 0x2F46, 0x6053, 0x656C, 0xD702, 0x470B, 0xE403, 0x8560, 0x000B, 0x0009]):
        struct.pack_into(">H", rom, 0x20000 + idx * 2, w)
    struct.pack_into(">I", rom, 0x20014, 0x00020800)

    # 2) Pattern A 2D_IMPL u8 helper @ 0x20040 (16 x uint16, max_val=240 @ 0x20056 -> step 16)
    stub_impl = [0x9009, 0x655C, 0x3502, 0x8902, 0xD603, 0x462B, 0x0009, 0x741E, 0x000B, 0x6041]
    for idx, w in enumerate(stub_impl):
        struct.pack_into(">H", rom, 0x20040 + idx * 2, w)
    struct.pack_into(">H", rom, 0x20056, 240)
    struct.pack_into(">I", rom, 0x20058, 0x00020800)

    # Non-trivial payloads in cal region (< 0x20000)
    # 0x09000: shared-axis 2D table #1 (4 x u16)
    struct.pack_into(">4H", rom, 0x09000, 100, 200, 300, 400)
    # 0x09020: shared-axis 2D table #2 (4 x u16)
    struct.pack_into(">4H", rom, 0x09020, 111, 222, 333, 444)
    # 0x09100: shared uint8 axis (4 pts)
    rom[0x09100:0x09104] = bytes((10, 20, 30, 40))
    # 0x09200: 2D_IMPL table (16 x u16 = 32B)
    for i in range(16):
        struct.pack_into(">H", rom, 0x09200 + i * 2, 1000 + i * 50)
    # 0x09300: trivial constant 2D_AXIS table (all zeros -> <=2 distinct byte values)
    rom[0x09300:0x09308] = b"\x00" * 8

    # Caller @ 0x21000 invokes Pattern B on 0x09000 (shared axis 0x09100)
    struct.pack_into(">H", rom, 0x21000, 0x4F22)
    struct.pack_into(">H", rom, 0x21004, 0xD404)  # r4 = 0x09000 (@ 0x21018)
    struct.pack_into(">H", rom, 0x21006, 0xD505)  # r5 = 0x09100 (@ 0x2101C)
    struct.pack_into(">H", rom, 0x2100C, 0xD706)  # r7 = 0x20000 (@ 0x21028)
    struct.pack_into(">H", rom, 0x21010, 0x470B)
    struct.pack_into(">H", rom, 0x21012, 0x0009)
    struct.pack_into(">H", rom, 0x21014, 0x000B)
    struct.pack_into(">I", rom, 0x21018, 0x00009000)
    struct.pack_into(">I", rom, 0x2101C, 0x00009100)
    struct.pack_into(">I", rom, 0x21028, 0x00020000)

    # Caller @ 0x21040 invokes Pattern B on 0x09020 (same shared axis 0x09100)
    struct.pack_into(">H", rom, 0x21040, 0x4F22)
    struct.pack_into(">H", rom, 0x21044, 0xD404)  # r4 = 0x09020 (@ 0x21058)
    struct.pack_into(">H", rom, 0x21046, 0xD505)  # r5 = 0x09100 (@ 0x2105C)
    struct.pack_into(">H", rom, 0x2104C, 0xD706)  # r7 = 0x20000 (@ 0x21068)
    struct.pack_into(">H", rom, 0x21050, 0x470B)
    struct.pack_into(">H", rom, 0x21052, 0x0009)
    struct.pack_into(">H", rom, 0x21054, 0x000B)
    struct.pack_into(">I", rom, 0x21058, 0x00009020)
    struct.pack_into(">I", rom, 0x2105C, 0x00009100)
    struct.pack_into(">I", rom, 0x21068, 0x00020000)

    # Caller @ 0x21080 invokes Pattern B on trivial 0x09300 (same axis 0x09100)
    struct.pack_into(">H", rom, 0x21080, 0x4F22)
    struct.pack_into(">H", rom, 0x21084, 0xD404)  # r4 = 0x09300 (@ 0x21098)
    struct.pack_into(">H", rom, 0x21086, 0xD505)  # r5 = 0x09100 (@ 0x2109C)
    struct.pack_into(">H", rom, 0x2108C, 0xD706)  # r7 = 0x20000 (@ 0x210A8)
    struct.pack_into(">H", rom, 0x21090, 0x470B)
    struct.pack_into(">H", rom, 0x21092, 0x0009)
    struct.pack_into(">H", rom, 0x21094, 0x000B)
    struct.pack_into(">I", rom, 0x21098, 0x00009300)
    struct.pack_into(">I", rom, 0x2109C, 0x00009100)
    struct.pack_into(">I", rom, 0x210A8, 0x00020000)

    # Caller @ 0x210C0 invokes Pattern A 2D_IMPL on 0x09200
    struct.pack_into(">H", rom, 0x210C0, 0x4F22)
    struct.pack_into(">H", rom, 0x210C4, 0xD404)  # r4 = 0x09200 (@ 0x210D8)
    struct.pack_into(">H", rom, 0x210CC, 0xD705)  # r7 = 0x20040 (@ 0x210E4)
    struct.pack_into(">H", rom, 0x210D0, 0x470B)
    struct.pack_into(">H", rom, 0x210D2, 0x0009)
    struct.pack_into(">H", rom, 0x210D4, 0x000B)
    struct.pack_into(">I", rom, 0x210D8, 0x00009200)
    struct.pack_into(">I", rom, 0x210E4, 0x00020040)

    return bytes(rom)


def _synthetic_catalogue_and_xref():
    """Minimal structured catalogue exercising all 4 confidence dimensions."""
    cat = {
        "schema": d2.SCHEMA_CATALOGUE_V1,
        "output_schema_version": d2.DATA_MODEL_VERSION,
        "manifest": {"input": {"decoded_rom_sha256": "a" * 64, "decoded_rom_size_bytes": 0x24000}},
        "axes": [
            {
                "axis_id": "ax1",
                "address": 0x09100,
                "address_hex": "0x09100",
                "axis_type": "uint8",
                "count": 4,
                "shared_count": 2,
            }
        ],
        "observations": [
            {"call_pc": 0x22999, "call_pc_hex": "0x22999", "base": None, "resolution_status": "unresolved_base", "helper_hex": "0x20000", "helper_kind": "2D_AXIS"}
        ],
        "scalar_candidates": [{"address": 0x05200, "address_hex": "0x05200"}],
        "candidates": [
            {
                "candidate_id": "c1",
                "base": 0x09000,
                "base_hex": "0x09000",
                "address_space": "rom_ea",
                "call_pcs": [0x21010, 0x21020],
                "helper_addresses": [0x20000],
                "geometry_conflict": False,
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [{"role": "axis1", "axis_id": "ax1"}],
                "geometry_variants": [{
                    "helper_kind": "2D_AXIS",
                    "element_type": "uint16",
                    "dim1": 4,
                    "dim2": 1,
                    "byte_length": 8,
                    "end_exclusive": 0x09008,
                    "in_bounds": True,
                    "distinct_byte_values": 6,
                }],
            },
            {
                "candidate_id": "c2_conflict_geom",
                "base": 0x09400,
                "base_hex": "0x09400",
                "address_space": "rom_ea",
                "call_pcs": [0x21100],
                "helper_addresses": [0x20000],
                "geometry_conflict": True,
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [],
                "geometry_variants": [
                    {"helper_kind": "2D_AXIS", "element_type": "uint16", "dim1": 4, "dim2": 1, "byte_length": 8, "end_exclusive": 0x09408, "in_bounds": True},
                    {"helper_kind": "2D_AXIS", "element_type": "uint8", "dim1": 8, "dim2": 1, "byte_length": 8, "end_exclusive": 0x09408, "in_bounds": True},
                ],
            },
            {
                "candidate_id": "c3_oob",
                "base": 0x23FFC,
                "base_hex": "0x23FFC",
                "address_space": "rom_ea",
                "call_pcs": [],
                "helper_addresses": [0x20000],
                "geometry_conflict": False,
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [],
                "geometry_variants": [
                    {"helper_kind": "2D_AXIS", "element_type": "uint16", "dim1": 4, "dim2": 1, "byte_length": 8, "end_exclusive": 0x24004, "in_bounds": False},
                ],
            },
            {
                "candidate_id": "c4_verified",
                "base": 0x09600,
                "base_hex": "0x09600",
                "address_space": "rom_ea",
                "call_pcs": [0x21200],
                "helper_addresses": [0x20000],
                "geometry_conflict": False,
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [{"role": "axis1", "axis_id": "ax1"}],
                "geometry_variants": [
                    {"helper_kind": "2D_AXIS", "element_type": "uint16", "dim1": 4, "dim2": 1, "byte_length": 8, "end_exclusive": 0x09608, "in_bounds": True, "distinct_byte_values": 8},
                ],
            },
        ],
    }
    xref = {
        "code_twin_matches": [{"source_path": "twin.bin", "code_sha256": "b" * 64, "is_target_proof": False}],
        "candidates": {
            "0x09000": {
                "xml_address_hits": [{"name": "Donor_Spark_Main", "source_path": "d.xml"}],
                "a2l_same_address_hits": [{"name": "mT_SPARK", "source_path": "d.a2l"}],
                "payload_hits": [{"address": 0x0B000, "nontrivial": True}],
                "conflicts": [],
            },
            "0x09600": {
                "xml_address_hits": [{"name": "Donor_Fuel_Main"}],
                "a2l_same_address_hits": [],
                "payload_hits": [],
                "conflicts": [{"kind": "xml_name_conflict"}],
            },
        },
    }
    return cat, xref


class ConfidenceBarrierAndPreviewExportTests(unittest.TestCase):
    def test_four_dimension_confidence_barrier_and_conflict_routing(self):
        cat, xref = _synthetic_catalogue_and_xref()
        res = rxml.resolve_candidate_evidence(
            cat,
            xref,
            target_verified_semantics={
                "0x09600": {
                    "name": "Target_Verified_Fuel",
                    "category": "Verified Target Tables",
                    "scaling": {
                        "name": "Fuel_Ms",
                        "units": "ms",
                        "expression": "x*0.01",
                        "to_byte": "x/0.01",
                        "format": "0.00",
                        "storagetype": "uint16",
                        "endian": "big",
                    },
                }
            },
        )
        by_addr = {r["address_hex"]: r for r in res["resolved_candidates"]}

        # Exact code twin + XML + A2L + nontrivial payload STILL yields provisional_donor_lead!
        c1 = by_addr["0x09000"]
        self.assertEqual(c1["structural_confidence"], "verified_in_bounds")
        self.assertEqual(c1["crossref_confidence"], "exact_code_twin_with_refs")
        self.assertEqual(c1["runtime_confidence"], "multi_call_backed")
        self.assertEqual(c1["semantic_confidence"], "provisional_donor_lead")
        self.assertEqual(c1["export_eligibility"], "eligible_raw_or_provisional")

        # Conflicting geometry held cleanly
        c2 = by_addr["0x09400"]
        self.assertEqual(c2["structural_confidence"], "conflicting_geometry")
        self.assertEqual(c2["runtime_confidence"], "helper_call_backed")
        self.assertEqual(c2["export_eligibility"], "hold_for_conflict")

        # OOB excluded cleanly
        c3 = by_addr["0x23FFC"]
        self.assertEqual(c3["structural_confidence"], "out_of_bounds")
        self.assertEqual(c3["runtime_confidence"], "literal_only")
        self.assertEqual(c3["export_eligibility"], "excluded_invalid_span")

        # Only explicit target_verified_semantics reaches target_verified
        c4 = by_addr["0x09600"]
        self.assertEqual(c4["crossref_confidence"], "donor_conflict")
        self.assertEqual(c4["semantic_confidence"], "target_verified")
        self.assertEqual(c4["export_eligibility"], "eligible_verified")

        # Default preview keeps 0x09000 as RAW_* with Raw_UWORD, routes 0x09400 + 0x23FFC + obs base=None to unresolved
        xml_def, prov_def, val_def, unres_def = rxml.generate_romraider_preview(cat, res)
        self.assertTrue(val_def["valid"], val_def)
        emitted_def = {t["address_hex"]: t for t in prov_def["emitted_tables"]}
        self.assertEqual(emitted_def["0x09000"]["name_source"], "raw_placeholder")
        self.assertEqual(emitted_def["0x09000"]["scaling"], "Raw_UWORD")
        self.assertTrue(emitted_def["0x09000"]["xml_name"].startswith("RAW_0x09000"))
        self.assertIn("[SHARED_AXIS]", emitted_def["0x09000"]["xml_name"])
        self.assertEqual(emitted_def["0x09600"]["xml_name"], "Target_Verified_Fuel [SHARED_AXIS]")
        self.assertEqual(emitted_def["0x09600"]["scaling"], "Fuel_Ms")
        reasons = [u["reason"] for u in unres_def["unresolved_items"]]
        self.assertEqual(sorted(reasons), ["excluded_invalid_span", "hold_for_conflict", "unresolved_base"])
        self.assertEqual(len(unres_def["unpromoted_scalar_candidates"]), 1)

        # Opt-in provisional donor names: uses [PROVISIONAL] label ONLY, STILL keeps Raw_UWORD!
        xml_opt, prov_opt, val_opt, _ = rxml.generate_romraider_preview(cat, res, allow_provisional_donor_names=True)
        self.assertTrue(val_opt["valid"])
        emitted_opt = {t["address_hex"]: t for t in prov_opt["emitted_tables"]}
        self.assertEqual(emitted_opt["0x09000"]["xml_name"], "Donor_Spark_Main [PROVISIONAL 0x09000] [SHARED_AXIS]")
        self.assertEqual(emitted_opt["0x09000"]["scaling"], "Raw_UWORD")
        self.assertEqual(emitted_opt["0x09000"]["name_source"], "provisional_donor_name_with_raw_scaling")

    def test_explicit_axis_vs_computed_implicit_grid_stub_export(self):
        rom = _synth_multi_helper_rom()
        helpers = discover_helpers(rom)
        calls = extract_calls(rom, helpers)
        scan_doc = build_scan_export("synth_m4.bin", rom, helpers, calls)
        cat = d2.to_per_address_catalogue(scan_doc)
        impl = {f"0x{k:05X}": v for k, v in d2.extract_implicit_grids(rom, helpers).items()}
        cat["implicit_grids"] = impl

        res = rxml.resolve_candidate_evidence(cat)
        xml_txt, prov, val, unres = rxml.generate_romraider_preview(
            cat, res, rom_bytes=rom, skip_trivial=True
        )
        self.assertTrue(val["valid"], val)
        # 0x09300 trivial payload moved to unresolved
        self.assertIn("skipped_trivial_constant_payload", [u["reason"] for u in unres["unresolved_items"]])

        root = ET.fromstring(xml_txt)
        tables = {t.attrib["storageaddress"]: t for t in root.findall("./rom/table")}
        self.assertIn("0x09000", tables)
        self.assertIn("0x09020", tables)
        self.assertIn("0x09200", tables)
        self.assertNotIn("0x09300", tables)

        # Explicit shared Y Axis
        y_ax = tables["0x09000"].find("./table")
        self.assertIsNotNone(y_ax)
        self.assertEqual(y_ax.attrib["type"], "Y Axis")
        self.assertEqual(y_ax.attrib["storageaddress"], "0x09100")

        # Computed implicit stub grid for 2D_IMPL @ 0x09200
        st_ax = tables["0x09200"].find("./table")
        self.assertIsNotNone(st_ax)
        self.assertEqual(st_ax.attrib["type"], "Static Y Axis")
        self.assertIn("unverified", st_ax.attrib["name"])
        pts = [int(d.text) for d in st_ax.findall("./data")]
        self.assertEqual(pts, [i * 16 for i in range(16)])

        # Provenance marks orientation_proven=False
        by_addr = {r["address_hex"]: r for r in res["resolved_candidates"]}
        self.assertFalse(by_addr["0x09200"]["axes"][0]["orientation_proven"])

    def test_sh7058_consensus_quarantine_and_const_flat_separation(self):
        rom = _synth_multi_helper_rom()
        helpers = discover_helpers(rom)
        calls = extract_calls(rom, helpers)
        scan_doc = build_scan_export("synth_cons.bin", rom, helpers, calls)
        cat = d2.to_per_address_catalogue(scan_doc)

        cons_map = {
            "0x09000": {
                "name": "Target_AFR_Consensus",
                "category": "Fueling // Target AFR",
                "scaling": {
                    "name": "AFR_Ratio",
                    "units": "AFR",
                    "expression": "x*0.1",
                    "to_byte": "x/0.1",
                    "format": "0.0",
                    "storagetype": "uint16",
                    "endian": "big",
                },
                "axes": {
                    "axis1": {
                        "name": "RPM_Axis",
                        "scaling": {
                            "name": "RPM_50",
                            "units": "RPM",
                            "expression": "x*50",
                            "to_byte": "x/50",
                            "format": "0",
                            "storagetype": "uint8",
                            "endian": "big",
                        },
                    }
                },
            },
            "0x09020": {
                "name": "id_knks_thd_add",
                "quarantined_m4r": True,
                "quarantine_reason": "M4R EMS3110 shape-only collision",
            },
        }
        res = rxml.resolve_candidate_evidence(cat, sh7058_consensus=cons_map)
        by_addr = {r["address_hex"]: r for r in res["resolved_candidates"]}
        self.assertEqual(by_addr["0x09000"]["semantic_confidence"], "sh7058_consensus_lead")
        self.assertEqual(by_addr["0x09000"]["export_eligibility"], "eligible_sh7058_consensus")
        self.assertEqual(by_addr["0x09020"]["semantic_confidence"], "unknown_raw_only")
        self.assertTrue(by_addr["0x09020"]["m4r_quarantined"])

        # Strict defaults keep RAW_* + Raw_UWORD even if consensus passed to resolver
        _, prov_def, val_def, _ = rxml.generate_romraider_preview(cat, res, rom_bytes=rom)
        self.assertTrue(val_def["valid"])
        self.assertEqual(val_def["summary"]["target_verified_count"], 0)
        em_def = {t["address_hex"]: t for t in prov_def["emitted_tables"]}
        self.assertTrue(em_def["0x09000"]["xml_name"].startswith("RAW_0x09000"))
        self.assertEqual(em_def["0x09000"]["scaling"], "Raw_UWORD")

        # Opt-in SH7058 consensus + constant/flat separation
        xml_opt, prov_opt, val_opt, _ = rxml.generate_romraider_preview(
            cat,
            res,
            rom_bytes=rom,
            allow_sh7058_consensus=True,
            separate_const_flat=True,
            skip_trivial=False,
        )
        self.assertTrue(val_opt["valid"], val_opt)
        self.assertEqual(val_opt["summary"]["target_verified_count"], 0)
        self.assertEqual(val_opt["summary"]["sh7058_consensus_lead_count"], 1)
        em_opt = {t["address_hex"]: t for t in prov_opt["emitted_tables"]}
        self.assertEqual(em_opt["0x09000"]["name_source"], "sh7058_consensus")
        self.assertEqual(em_opt["0x09000"]["scaling"], "AFR_Ratio")
        self.assertIn("[SH7058-CONSENSUS]", em_opt["0x09000"]["xml_name"])
        # Quarantined M4R entry stays raw
        self.assertEqual(em_opt["0x09020"]["name_source"], "raw_placeholder")
        self.assertEqual(em_opt["0x09020"]["scaling"], "Raw_UWORD")

        root = ET.fromstring(xml_opt)
        by_sa = {t.attrib["storageaddress"]: t for t in root.findall("./rom/table")}
        self.assertEqual(by_sa["0x09020"].attrib["category"], "M4R Shape-Only Quarantined (Raw Only)")
        self.assertEqual(by_sa["0x09300"].attrib["category"], "[System & Non-Tunable // Constant Surfaces]")
        y_ax = by_sa["0x09000"].find("./table")
        self.assertEqual(y_ax.attrib["name"], "RPM_Axis")
        self.assertEqual(y_ax.attrib["scaling"], "RPM_50")

    def test_protocol_profile_presets_and_reversibility(self):
        rom = _synth_multi_helper_rom()
        helpers = discover_helpers(rom)
        calls = extract_calls(rom, helpers)
        scan_doc = build_scan_export("synth_profiles.bin", rom, helpers, calls)
        cat = d2.to_per_address_catalogue(scan_doc)

        sh_cons = {
            "0x09000": {
                "name": "Target_AFR_Consensus",
                "category": "Fueling // Target AFR",
                "scaling": {
                    "name": "AFR_Ratio",
                    "units": "AFR",
                    "expression": "x*0.1",
                    "to_byte": "x/0.1",
                    "format": "0.0",
                    "storagetype": "uint16",
                    "endian": "big",
                },
                "axes": {
                    "axis1": {
                        "name": "RPM_Axis",
                        "scaling": {
                            "name": "RPM_50",
                            "units": "RPM",
                            "expression": "x*50",
                            "to_byte": "x/50",
                            "format": "0",
                            "storagetype": "uint8",
                            "endian": "big",
                        },
                    }
                },
            }
        }
        res = rxml.resolve_candidate_evidence(cat, sh7058_consensus=sh_cons)

        # Profile A: pre-dec5-conservative enforces strict raw mode and rejects consensus flags
        xml_a, prov_a, val_a, _ = rxml.generate_romraider_preview(
            cat, res, rom_bytes=rom, protocol_profile="pre-dec5-conservative"
        )
        self.assertEqual(prov_a["protocol_profile"], "pre-dec5-conservative")
        self.assertEqual(val_a["summary"]["protocol_profile"], "pre-dec5-conservative")
        self.assertEqual(val_a["summary"]["target_verified_count"], 0)
        root_a = ET.fromstring(xml_a)
        by_sa_a = {t.attrib["storageaddress"]: t for t in root_a.findall("./rom/table")}
        self.assertTrue(by_sa_a["0x09000"].attrib["name"].startswith("RAW_0x09000"))
        self.assertNotEqual(
            by_sa_a["0x09300"].attrib["category"],
            "[System & Non-Tunable // Constant Surfaces]",
        )
        with self.assertRaises(ValueError):
            rxml.generate_romraider_preview(
                cat,
                res,
                rom_bytes=rom,
                protocol_profile="pre-dec5-conservative",
                allow_sh7058_consensus=True,
            )

        # Profile B: dec5-shift enables SH7058 consensus + [CONST/FLAT] quarantine automatically
        xml_b, prov_b, val_b, _ = rxml.generate_romraider_preview(
            cat, res, rom_bytes=rom, protocol_profile="dec5-shift"
        )
        self.assertEqual(prov_b["protocol_profile"], "dec5-shift")
        self.assertEqual(val_b["summary"]["protocol_profile"], "dec5-shift")
        root_b = ET.fromstring(xml_b)
        by_sa_b = {t.attrib["storageaddress"]: t for t in root_b.findall("./rom/table")}
        self.assertIn("[SH7058-CONSENSUS]", by_sa_b["0x09000"].attrib["name"])
        self.assertEqual(
            by_sa_b["0x09300"].attrib["category"],
            "[System & Non-Tunable // Constant Surfaces]",
        )


class ValidatorSafetyAndCliTests(unittest.TestCase):
    def test_validator_errors_warnings_calibrations_guard_and_strict_preserve(self):
        bad_xml = """<?xml version="1.0"?>
        <roms><rom><romid><ecuid>1TEST</ecuid></romid>
          <scaling name="Raw_UWORD" storagetype="uint16" endian="big"/>
          <table name="Dup" type="2D" scaling="MissingScale" storageaddress="0x09000" storagetype="uint16" sizey="4"/>
          <table name="Dup" type="2D" scaling="Raw_UWORD" storageaddress="0x09004" storagetype="uint16" sizey="4"/>
          <table name="BadHex" type="2D" scaling="Raw_UWORD" storageaddress="NOTHEX" storagetype="uint16" sizey="2"/>
          <table name="OOB" type="2D" scaling="Raw_UWORD" storageaddress="0x23FFE" storagetype="uint16" sizey="4">
            <table name="Ax" type="Y Axis" scaling="BadAxisScale" sizey="4"/>
          </table>
        </rom></roms>"""
        val = rxml.validate_romraider_xml(bad_xml, rom_size=0x24000)
        self.assertFalse(val["valid"])
        err_codes = {e["code"] for e in val["errors"]}
        self.assertEqual(
            err_codes,
            {
                "missing_scaling_ref",
                "duplicate_table_name",
                "invalid_storageaddress",
                "out_of_rom_bounds",
                "missing_axis_scaling_ref",
            },
        )
        self.assertEqual([w["code"] for w in val["warnings"]], ["overlapping_table_extents"])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Guard rejects CALIBRATIONS/ output directories
            cal_dir = root / "CALIBRATIONS" / "nested"
            cat, xref = _synthetic_catalogue_and_xref()
            res = rxml.resolve_candidate_evidence(cat, xref)
            with self.assertRaises(ValueError):
                rxml.write_preview_bundle(cal_dir, "test", cat, res)

            # Strict pre-write validation prevents clobbering prior valid preview
            out_dir = root / "preview_out"
            out_dir.mkdir()
            prev_xml = out_dir / "keep.preview.xml"
            prev_xml.write_text("KEEP_PRIOR_VALID_XML", encoding="utf-8")
            bad_cat = json.loads(json.dumps(cat))
            bad_cat["candidates"][0]["base_hex"] = "BADADDR"  # invalid hex causes validate error
            bad_res = rxml.resolve_candidate_evidence(bad_cat)
            with self.assertRaises(ValueError):
                rxml.write_preview_bundle(out_dir, "keep", bad_cat, bad_res, strict=True)
            self.assertEqual(prev_xml.read_text(encoding="utf-8"), "KEEP_PRIOR_VALID_XML")

    def test_end_to_end_cli_bundle_with_ref_index(self):
        rom = _synth_multi_helper_rom()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rom_p = root / "target.bin"
            donor_p = root / "donor_twin.bin"
            # Identical code section twin, different cal byte at 0x0A000
            donor = bytearray(rom)
            donor[0x0A000] = 0x55
            rom_p.write_bytes(rom)
            donor_p.write_bytes(donor)

            x_p = root / "donor.xml"
            x_p.write_text(
                '<roms><rom><romid><ecuid>1SYNTHM4</ecuid></romid>'
                '<table name="Donor_Ign_Lead" type="2D" storageaddress="0x09000" storagetype="uint16" sizey="4"/>'
                '</rom></roms>',
                encoding="utf-8",
            )
            idx_p = root / "ref_index.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_idx = ridx.main(["build", "--out", str(idx_p), "--xml", str(x_p), "--rom", str(donor_p)])
            self.assertEqual(rc_idx, 0)

            out_dir = root / "out"
            with contextlib.redirect_stdout(buf):
                rc_exp = rxml.main([
                    "--rom", str(rom_p),
                    "--ref-index", str(idx_p),
                    "--out-dir", str(out_dir),
                    "--stem", "synth",
                    "--skip-trivial",
                ])
            self.assertEqual(rc_exp, 0)

            for suffix in (".preview.xml", ".provenance.json", ".validation.json", ".unresolved.json"):
                self.assertTrue((out_dir / f"synth{suffix}").exists(), suffix)

            val_doc = json.loads((out_dir / "synth.validation.json").read_text(encoding="utf-8"))
            prov_doc = json.loads((out_dir / "synth.provenance.json").read_text(encoding="utf-8"))
            unres_doc = json.loads((out_dir / "synth.unresolved.json").read_text(encoding="utf-8"))
            self.assertTrue(val_doc["valid"])
            self.assertEqual(val_doc["summary"]["table_count"], 3)
            self.assertEqual(len(prov_doc["code_twin_matches"]), 1)
            self.assertTrue(prov_doc["preview_only"])
            self.assertGreaterEqual(unres_doc["unresolved_count"], 1)
            # Confirm XML parses and keeps Tier D raw naming/scaling by default
            xml_root = ET.fromstring((out_dir / "synth.preview.xml").read_text(encoding="utf-8"))
            names = [t.attrib["name"] for t in xml_root.findall("./rom/table")]
            self.assertTrue(all(n.startswith("RAW_") for n in names))


AUDIT_ROM_SIZE = 0x10000
AUDIT_XML_HEADER = (
    '<?xml version="1.0" encoding="UTF-8"?>\n<roms><rom>\n'
    '<romid><ecuid>1AUDIT</ecuid><internalidaddress>0x08300</internalidaddress></romid>\n'
    '<scaling name="Raw_UWORD" storagetype="uint16" endian="big" units="raw" expression="x" to_byte="x" format="0"/>\n'
    '<scaling name="Raw_UBYTE" storagetype="uint8" endian="big" units="raw" expression="x" to_byte="x" format="0"/>\n'
)


def _audit_rom() -> bytes:
    """Synthetic 64 KiB SH705x-shaped image for the standalone XML audit (no real ROM bytes)."""
    rom = bytearray(AUDIT_ROM_SIZE)
    struct.pack_into(">4H", rom, 0x08100, 10, 20, 30, 40)
    rom[0x08200:0x08204] = bytes((0, 16, 32, 48))
    struct.pack_into(">4H", rom, 0x08110, 5, 6, 7, 8)
    rom[0x08210:0x08214] = bytes((50, 10, 40, 20))
    struct.pack_into(">4H", rom, 0x08120, 1, 2, 3, 4)
    rom[0x08220:0x08223] = bytes((0, 10, 20))
    struct.pack_into(">4H", rom, 0x08130, 0x1234, 0x1234, 0x1234, 0x1234)
    struct.pack_into(">8H", rom, 0x08140, *[0x2000 + i * 0x10 for i in range(8)])
    struct.pack_into(">6H", rom, 0x08160, 7, 8, 9, 10, 11, 12)
    rom[0x08230:0x08232] = bytes((0, 100))
    rom[0x08240:0x08243] = bytes((0, 1, 2))
    rom[0x0848A] = 0x2B
    rom[0x0848B] = 0x2B
    rom[0x08550] = 0x0A
    return bytes(rom)


def _audit_xml() -> str:
    return AUDIT_XML_HEADER + (
        '<table name="Monotonic_Axis_Map" type="2D" scaling="Raw_UWORD" storageaddress="0x08100"'
        ' storagetype="uint16" endian="big" sizey="4">\n'
        '  <table name="Axis_Mono" type="Y Axis" scaling="Raw_UBYTE" storageaddress="0x08200"'
        ' storagetype="uint8" endian="big" sizey="4"/>\n'
        '</table>\n'
        '<table name="Non_Monotonic_Axis_Map" type="2D" scaling="Raw_UWORD" storageaddress="0x08110"'
        ' storagetype="uint16" endian="big" sizey="4">\n'
        '  <table name="Axis_NonMono" type="Y Axis" scaling="Raw_UBYTE" storageaddress="0x08210"'
        ' storagetype="uint8" endian="big" sizey="4"/>\n'
        '</table>\n'
        '<table name="Axis_Length_Mismatch_Map" type="2D" scaling="Raw_UWORD" storageaddress="0x08120"'
        ' storagetype="uint16" endian="big" sizey="4">\n'
        '  <table name="Axis_Short" type="Y Axis" scaling="Raw_UBYTE" storageaddress="0x08220"'
        ' storagetype="uint8" endian="big" sizey="3"/>\n'
        '</table>\n'
        '<table name="Flat_Map" type="2D" scaling="Raw_UWORD" storageaddress="0x08130"'
        ' storagetype="uint16" endian="big" sizey="4"/>\n'
        '<table name="Pointer_Like_Map" type="2D" scaling="Raw_UWORD" storageaddress="0x08140"'
        ' storagetype="uint16" endian="big" sizey="8"/>\n'
        '<table name="Out_Of_Bounds_Map" type="2D" scaling="Raw_UWORD" storageaddress="0x0FFFC"'
        ' storagetype="uint16" endian="big" sizey="4"/>\n'
        '<table name="Two_Axis_Map" type="3D" scaling="Raw_UWORD" storageaddress="0x08160"'
        ' storagetype="uint16" endian="big" sizex="2" sizey="3">\n'
        '  <table name="Axis_X" type="X Axis" scaling="Raw_UBYTE" storageaddress="0x08230"'
        ' storagetype="uint8" endian="big" sizex="2"/>\n'
        '  <table name="Axis_Y" type="Y Axis" scaling="Raw_UBYTE" storageaddress="0x08240"'
        ' storagetype="uint8" endian="big" sizey="3"/>\n'
        '</table>\n'
        '<table name="mDDSHPTD" type="1D" scaling="Raw_UBYTE" storageaddress="0x0848A"'
        ' storagetype="uint8" endian="big" sizex="1" sizey="1"/>\n'
        '<table name="mDDSHPTN" type="1D" scaling="Raw_UBYTE" storageaddress="0x0848B"'
        ' storagetype="uint8" endian="big" sizex="1" sizey="1"/>\n'
        '<table name="mDSHCUT" type="1D" scaling="Raw_UBYTE" storageaddress="0x08550"'
        ' storagetype="uint8" endian="big" sizex="1" sizey="1"/>\n'
        '</rom></roms>\n'
    )


def _audit_reader_source(rom_sha: str, *, swapped: bool = False) -> dict:
    """Synthetic reader-observation source pinned to the synthetic ROM SHA-256."""
    two_axis = (
        {"axis1_address": "0x08240", "axis2_address": "0x08230"}
        if swapped
        else {"axis1_address": "0x08230", "axis2_address": "0x08240"}
    )
    return {
        "schema": "sh705x-xml-audit-reader-source-v1",
        "target_rom_sha256": rom_sha,
        "observations": [
            {"reader_id": "R-2D", "address": "0x08100", "call_pc": "0x21010",
             "helper_hex": "0x20000", "axis1_address": "0x08200"},
            {"reader_id": "R-3D", "address": "0x08160", "call_pc": "0x21020",
             "helper_hex": "0x20000", **two_axis},
            {"reader_id": "R-RAM-A", "address": "0xFFFF85DF", "call_pc": "0x23010",
             "helper_hex": "0x22E10"},
            {"reader_id": "R-RAM-B", "address": "0xFFFF85DF", "call_pc": "0x23020",
             "helper_hex": "0x22E10"},
            {"reader_id": "R-SCALAR", "address": "0x08550", "call_pc": "0x24010",
             "helper_hex": "0x22E10"},
        ],
    }


class XmlAuditTests(unittest.TestCase):
    def test_structural_diagnostics_cover_geometry_storage_bounds_names_and_overlaps(self):
        bad_xml = AUDIT_XML_HEADER + (
            '<table name="Dup" type="2D" scaling="Missing" storageaddress="0x09000"'
            ' storagetype="uint16" sizey="4"/>\n'
            '<table name="Dup" type="2D" scaling="Raw_UWORD" storageaddress="0x09004"'
            ' storagetype="uint16" sizey="4"/>\n'
            '<table name="BadHex" type="2D" scaling="Raw_UWORD" storageaddress="NOTHEX"'
            ' storagetype="uint16" sizey="2"/>\n'
            '<table name="BadWidth" type="2D" scaling="Raw_UWORD" storageaddress="0x09010"'
            ' storagetype="float32" sizey="2"/>\n'
            '<table name="ZeroDim" type="2D" scaling="Raw_UWORD" storageaddress="0x09020"'
            ' storagetype="uint16" sizex="0" sizey="1"/>\n'
            '<table name="OOB" type="2D" scaling="Raw_UWORD" storageaddress="0x0FFFE"'
            ' storagetype="uint16" sizey="4">\n'
            '  <table name="Axis_OOB" type="Y Axis" scaling="Raw_UWORD" storageaddress="0x0FFFF"'
            ' storagetype="uint16" sizey="4"/>\n'
            '</table>\n'
            '<table name="BadAxisType" type="2D" scaling="Raw_UWORD" storageaddress="0x09030"'
            ' storagetype="uint16" sizey="2">\n'
            '  <table name="Axis_Float" type="Y Axis" scaling="Raw_UWORD" storageaddress="0x09040"'
            ' storagetype="float32" sizey="2"/>\n'
            '</table>\n'
            '</rom></roms>\n'
        )
        doc = rxml.audit_romraider_xml(bad_xml, rom_bytes=_audit_rom())
        self.assertFalse(doc["valid"])
        self.assertEqual(
            {e["code"] for e in doc["errors"]},
            {
                "missing_scaling_ref",
                "duplicate_table_name",
                "invalid_storageaddress",
                "invalid_table_geometry",
                "out_of_rom_bounds",
                "axis_out_of_rom_bounds",
                "unsupported_axis_storagetype",
            },
        )
        self.assertIn("overlapping_table_extents", [w["code"] for w in doc["warnings"]])

        malformed = rxml.audit_romraider_xml("<roms><rom>")
        self.assertFalse(malformed["valid"])
        self.assertEqual([e["code"] for e in malformed["errors"]], ["xml_parse_error"])
        self.assertEqual(malformed["tables"], [])

    def test_payload_flat_pointer_and_axis_monotonicity_diagnostics(self):
        doc = rxml.audit_romraider_xml(_audit_xml(), rom_bytes=_audit_rom())
        self.assertFalse(doc["valid"])  # deliberate out-of-bounds table
        by_name = {t["name"]: t for t in doc["tables"]}

        mono = by_name["Monotonic_Axis_Map"]
        self.assertEqual(mono["payload_status"], "decoded")
        self.assertEqual(mono["element_count"], 4)
        self.assertEqual(mono["byte_length"], 8)
        self.assertEqual(mono["axes"][0]["monotonicity"], "strictly_increasing")
        self.assertEqual(mono["axes"][0]["decoded_length"], 4)

        self.assertEqual(
            by_name["Non_Monotonic_Axis_Map"]["axes"][0]["monotonicity"], "non_monotonic")
        flat = by_name["Flat_Map"]
        self.assertTrue(flat["flat"])
        self.assertEqual(flat["distinct_value_count"], 1)
        pointer = by_name["Pointer_Like_Map"]
        self.assertTrue(pointer["pointer_like"]["is_pointer_like"])
        self.assertEqual(pointer["pointer_like"]["threshold"], rxml.POINTER_LIKE_THRESHOLD)
        self.assertEqual(pointer["pointer_like"]["method"], rxml.POINTER_LIKE_METHOD)
        out_of_bounds = by_name["Out_Of_Bounds_Map"]
        self.assertEqual(out_of_bounds["payload_status"], "out_of_bounds")
        self.assertFalse(out_of_bounds["in_rom_bounds"])

        codes = [w["code"] for w in doc["warnings"]]
        self.assertIn("flat_table_payload", codes)
        self.assertIn("pointer_like_payload", codes)
        self.assertIn("non_monotonic_axis", codes)
        self.assertIn("axis_length_mismatch", codes)

        no_rom = rxml.audit_romraider_xml(_audit_xml())
        self.assertTrue(all(t["payload_status"] == "unavailable_no_rom" for t in no_rom["tables"]))
        self.assertIn("rom_absent", [u["code"] for u in no_rom["unavailable_evidence"]])
        self.assertEqual(no_rom["summary"]["flat_table_count"], 0)

    def test_known_bad_and_reader_orientation_require_matching_rom_hash_pin(self):
        rom = _audit_rom()
        rom_sha = hashlib.sha256(rom).hexdigest()
        reader = _audit_reader_source(rom_sha)
        known_bad = {
            "schema": "sh705x-xml-audit-known-bad-v1",
            "target_rom_sha256": rom_sha,
            "entries": [{"address": "0x08550", "reason": "evaluator probe address"}],
        }
        doc = rxml.audit_romraider_xml(
            _audit_xml(), rom_bytes=rom, reader_source=reader,
            reader_source_sha256="a" * 64, known_bad_config=known_bad,
            known_bad_sha256="b" * 64,
        )
        self.assertEqual(doc["reader_source"]["status"], "hash_validated")
        self.assertEqual(doc["reader_source"]["source_sha256"], "a" * 64)
        self.assertEqual(doc["reader_source"]["observation_count"], 5)
        self.assertEqual(doc["known_bad_config"]["status"], "hash_validated")
        by_name = {t["name"]: t for t in doc["tables"]}
        self.assertEqual([m["address_hex"] for m in by_name["mDSHCUT"]["known_bad_matches"]],
                         ["0x08550"])
        self.assertEqual(doc["summary"]["known_bad_hit_count"], 1)
        self.assertIn("known_bad_address_present", [w["code"] for w in doc["warnings"]])
        self.assertEqual(by_name["Monotonic_Axis_Map"]["orientation"], "consistent")
        self.assertEqual(by_name["Two_Axis_Map"]["orientation"], "consistent")

        # A mismatched pin never applies the evidence.
        stale_reader = _audit_reader_source("0" * 64)
        stale_bad = dict(known_bad, target_rom_sha256="0" * 64)
        stale = rxml.audit_romraider_xml(
            _audit_xml(), rom_bytes=rom, reader_source=stale_reader, known_bad_config=stale_bad)
        self.assertEqual(stale["reader_source"]["status"], "hash_mismatch")
        self.assertEqual(stale["known_bad_config"]["status"], "hash_mismatch")
        self.assertEqual(stale["summary"]["known_bad_hit_count"], 0)
        self.assertTrue(all(t["orientation"] == "unverified" for t in stale["tables"]))
        codes = [u["code"] for u in stale["unavailable_evidence"]]
        self.assertIn("reader_source_hash_mismatch", codes)
        self.assertIn("known_bad_hash_mismatch", codes)

        # No reader source at all: orientation stays explicitly UNVERIFIED.
        plain = rxml.audit_romraider_xml(_audit_xml(), rom_bytes=rom)
        self.assertEqual(plain["reader_source"]["status"], "absent")
        self.assertTrue(all(t["orientation"] == "unverified" for t in plain["tables"]))
        self.assertIn("reader_source_absent", [u["code"] for u in plain["unavailable_evidence"]])

    def test_reader_orientation_swap_and_swapxy_override_never_rewrite_xml(self):
        rom = _audit_rom()
        rom_sha = hashlib.sha256(rom).hexdigest()
        swapped_source = _audit_reader_source(rom_sha, swapped=True)
        doc = rxml.audit_romraider_xml(_audit_xml(), rom_bytes=rom, reader_source=swapped_source)
        by_name = {t["name"]: t for t in doc["tables"]}
        self.assertEqual(by_name["Two_Axis_Map"]["orientation"], "swapped")
        self.assertEqual(by_name["Two_Axis_Map"]["orientation_basis"],
                         "reader_axis_argument_order_is_transposed_versus_xml")
        # A single-axis table cannot be transposed: it stays consistent with the reader order.
        self.assertEqual(by_name["Monotonic_Axis_Map"]["orientation"], "consistent")
        unmatched_source = _audit_reader_source(rom_sha)
        unmatched_source["observations"][0]["axis1_address"] = "0x08218"
        unmatched = rxml.audit_romraider_xml(
            _audit_xml(), rom_bytes=rom, reader_source=unmatched_source)
        self.assertEqual(
            {t["name"]: t for t in unmatched["tables"]}["Monotonic_Axis_Map"]["orientation"],
            "unresolved")

        consistent_source = _audit_reader_source(rom_sha)
        overridden = rxml.audit_romraider_xml(
            _audit_xml(), rom_bytes=rom, reader_source=consistent_source, swapxy="swap")
        by_name = {t["name"]: t for t in overridden["tables"]}
        self.assertEqual(by_name["Two_Axis_Map"]["orientation"], "swapped")
        self.assertIn("swapxy=swap override applied", by_name["Two_Axis_Map"]["orientation_basis"])
        self.assertIn("swapxy_override_applied", [w["code"] for w in overridden["warnings"]])
        self.assertFalse(overridden["xml_modified"])
        self.assertEqual(overridden["inputs"]["xml_sha256"],
                         hashlib.sha256(_audit_xml().encode("utf-8")).hexdigest())

        kept = rxml.audit_romraider_xml(
            _audit_xml(), rom_bytes=rom, reader_source=swapped_source, swapxy="keep")
        kept_by_name = {t["name"]: t for t in kept["tables"]}
        self.assertEqual(kept_by_name["Two_Axis_Map"]["orientation"], "swapped")
        self.assertIn("swapxy=keep", kept_by_name["Two_Axis_Map"]["orientation_basis"])
        with self.assertRaises(ValueError):
            rxml.audit_romraider_xml(_audit_xml(), swapxy="transpose")

    def test_regression_probes_report_domain_and_cardinality_only(self):
        rom = _audit_rom();
        rom_sha = hashlib.sha256(rom).hexdigest()
        doc = rxml.audit_romraider_xml(
            _audit_xml(), rom_bytes=rom, reader_source=_audit_reader_source(rom_sha))
        index = doc["reader_source"]

        # FFFF85DF carries exactly two synthetic reader observations on the RAM side.
        ram_cell = "0x" + "FFFF85DF"
        self.assertEqual(index["observation_count"], 5)
        self.assertEqual(index["address_count"], 4)
        ram_doc = rxml.audit_romraider_xml(
            _audit_xml(), rom_bytes=rom,
            reader_source=_audit_reader_source(rom_sha, swapped=True))
        self.assertEqual(ram_doc["reader_source"]["address_count"], 4)

        # Scalar anchors 0x848A, 0x848B and 0x8550 are single-element ROM-side tables.
        by_addr = doc["address_index"]
        for anchor in ("0x0848A", "0x0848B", "0x08550"):
            self.assertEqual(by_addr[anchor]["roles"], ["table"])
            self.assertEqual(len(by_addr[anchor]["names"]), 1)
        by_name = {t["name"]: t for t in doc["tables"]}
        for name, anchor in (("mDDSHPTD", "0x0848A"), ("mDDSHPTN", "0x0848B"),
                             ("mDSHCUT", "0x08550")):
            rec = by_name[name]
            self.assertEqual(rec["address_hex"], anchor)
            self.assertEqual(rec["address_space"], "rom_ea")
            self.assertEqual(rec["storage_width"], 1)
            self.assertEqual(rec["element_count"], 1)
            self.assertEqual(len(rec["known_bad_matches"]), 0)
        self.assertEqual(doc["summary"]["table_count"], 10)
        self.assertEqual(doc["summary"]["axis_count"], 5)

    def test_audit_output_is_deterministic_read_only_json(self):
        rom = _audit_rom()
        sha = hashlib.sha256(rom).hexdigest()
        kwargs = dict(rom_bytes=rom, reader_source=_audit_reader_source(sha))
        first = json.dumps(rxml.audit_romraider_xml(_audit_xml(), **kwargs),
                           indent=2, sort_keys=True)
        second = json.dumps(rxml.audit_romraider_xml(_audit_xml(), **kwargs),
                            indent=2, sort_keys=True)
        self.assertEqual(first, second)
        doc = json.loads(first)
        self.assertEqual(doc["schema"], rxml.SCHEMA_AUDIT_V1)
        self.assertTrue(doc["read_only"])
        self.assertFalse(doc["xml_modified"])
        self.assertEqual(doc["inputs"]["rom_sha256"], sha)
        self.assertEqual([e["code"] for e in doc["errors"]], ["out_of_rom_bounds"])
        self.assertEqual(sorted(doc["summary"]["table_payload_status_counts"].items()),
                         [("decoded", 9), ("out_of_bounds", 1)])

    def test_cli_emits_deterministic_json_and_console_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            xml_p = root / "audit.xml"
            rom_p = root / "audit.bin"
            out_p = root / "audit.json"
            xml_p.write_text(_audit_xml(), encoding="utf-8")
            rom_p.write_bytes(_audit_rom())
            before = xml_p.read_bytes()

            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                rc = rxml.xml_audit_main(
                    ["--xml", str(xml_p), "--rom", str(rom_p), "--json-out", str(out_p)])
            self.assertEqual(rc, 1)  # structural errors are reported, not repaired
            self.assertEqual(xml_p.read_bytes(), before)
            doc = json.loads(out_p.read_text(encoding="utf-8"))
            self.assertEqual(doc["summary"]["table_count"], 10)
            self.assertIn("xml-audit:", err.getvalue())
            self.assertIn("valid=False", err.getvalue())

            clean_p = root / "clean.xml"
            clean_p.write_text(
                AUDIT_XML_HEADER +
                '<table name="Only_Scalar" type="1D" scaling="Raw_UBYTE" storageaddress="0x0848A"'
                ' storagetype="uint8" endian="big" sizex="1" sizey="1"/>\n'
                '</rom></roms>\n',
                encoding="utf-8",
            )
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                rc_clean = rxml.xml_audit_main(["--xml", str(clean_p), "--rom", str(rom_p)])
            self.assertEqual(rc_clean, 0)
            stdout_doc = json.loads(out.getvalue())
            self.assertEqual(stdout_doc["summary"]["table_count"], 1)
            self.assertTrue(stdout_doc["valid"])

    def test_complete_axes_validation_fallback_and_tunable_v1_xml(self):
        # 1) require_complete_axes=True rejects axisless 2D/3D and mismatched Static <data> counts
        broken_xml = (
            rxml.AUDIT_XML_HEADER if hasattr(rxml, "AUDIT_XML_HEADER") else AUDIT_XML_HEADER
        ) + (
            '<table name="NoAxes3D" type="3D" scaling="Raw_UBYTE" storageaddress="0x08000" storagetype="uint8" endian="big" sizex="4" sizey="4"/>\n'
            '<table name="NoAxes2D" type="2D" scaling="Raw_UBYTE" storageaddress="0x08010" storagetype="uint8" endian="big" sizey="4"/>\n'
            '<table name="BadStatic" type="2D" scaling="Raw_UBYTE" storageaddress="0x08020" storagetype="uint8" endian="big" sizey="4">\n'
            '  <table name="S" type="Static Y Axis" scaling="Raw_UWORD" storagetype="uint16" endian="big" sizey="4"><data>0</data><data>1</data></table>\n'
            '</table>\n'
            '</rom></roms>\n'
        )
        v_broken = rxml.validate_romraider_xml(broken_xml, require_complete_axes=True)
        self.assertFalse(v_broken["valid"])
        err_codes = [e["code"] for e in v_broken["errors"]]
        self.assertEqual(err_codes.count("missing_required_table_axes"), 2)
        self.assertIn("static_axis_data_count_mismatch", err_codes)

        # 2) generate_romraider_preview synthesizes fallback Static axes for axisless 3D_AXIS/2D_AXIS & deduplicates X/Y names
        cat, _ = _synthetic_catalogue_and_xref()
        cat["candidates"] = [
            {
                "candidate_id": "c_3d_no_axes",
                "base": 0x09000,
                "base_hex": "0x09000",
                "address_space": "rom_ea",
                "call_pcs": [0x21010],
                "helper_addresses": [0x20000],
                "geometry_conflict": False,
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [],
                "geometry_variants": [{
                    "helper_kind": "3D_AXIS",
                    "element_type": "uint8",
                    "dim1": 4,
                    "dim2": 4,
                    "byte_length": 16,
                    "end_exclusive": 0x09010,
                    "in_bounds": True,
                    "distinct_byte_values": 6,
                }],
            },
            {
                "candidate_id": "c_3d_dup_names",
                "base": 0x09100,
                "base_hex": "0x09100",
                "address_space": "rom_ea",
                "call_pcs": [0x21020],
                "helper_addresses": [0x20000],
                "geometry_conflict": False,
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [
                    {"role": "axis1", "axis_id": "ax1"},
                    {"role": "axis2", "axis_id": "ax2"},
                ],
                "geometry_variants": [{
                    "helper_kind": "3D_AXIS",
                    "element_type": "uint8",
                    "dim1": 4,
                    "dim2": 4,
                    "byte_length": 16,
                    "end_exclusive": 0x09110,
                    "in_bounds": True,
                    "distinct_byte_values": 6,
                }],
            },
        ]
        cat["axes"] = [
            {"axis_id": "ax1", "address": 0x0E000, "address_hex": "0x0E000", "axis_type": "uint8", "count": 4, "shared_count": 1},
            {"axis_id": "ax2", "address": 0x0E004, "address_hex": "0x0E004", "axis_type": "uint8", "count": 4, "shared_count": 1},
        ]
        sh_cons = {
            "0x09100": {
                "name": "Same_Name_Axes_Map",
                "category": "Fueling",
                "axes": {
                    "axis1": {"name": "Engine Speed (RPM)"},
                    "axis2": {"name": "Engine Speed (RPM)"},
                },
            }
        }
        res = rxml.resolve_candidate_evidence(cat, sh7058_consensus=sh_cons)
        xml_out, _, val_out, _ = rxml.generate_romraider_preview(
            cat, res, allow_sh7058_consensus=True
        )
        self.assertTrue(val_out["valid"], val_out)
        self.assertEqual([w["code"] for w in val_out["warnings"] if w["code"] == "duplicate_axis_name"], [])

        # 3) Repo tunable XML validates cleanly with complete axes & zero duplicate axis names
        tunable_xml = Path(__file__).resolve().parent.parent / "CALIBRATIONS" / "EL19A_SH7058_tunable_v1.xml"
        if tunable_xml.exists():
            v_tun = rxml.validate_romraider_xml(
                tunable_xml.read_text(encoding="utf-8"),
                rom_size=1048576,
                require_complete_axes=True,
            )
            self.assertTrue(v_tun["valid"], v_tun)
            self.assertEqual([w for w in v_tun["warnings"] if w["code"] == "duplicate_axis_name"], [])



class InlineScalingCompatibilityTests(unittest.TestCase):
    def test_strict_validator_rejects_root_scales_and_accepts_inline_scales(self):
        xml_text = """<?xml version="1.0" encoding="UTF-8"?>
<roms><rom><romid><ecuid>EL19A</ecuid></romid>
<table name="Map" type="2D" scaling="Raw_UBYTE" storageaddress="0x08000" storagetype="uint8" sizey="2">
  <scaling name="Raw_UBYTE" units="raw" expression="x" to_byte="x" storagetype="uint8" endian="big" />
  <table name="Engine Speed (RPM)" type="Y Axis" scaling="Axis_RPM_x50" storageaddress="0x08020" storagetype="uint8" sizey="2">
    <scaling name="Axis_RPM_x50" units="RPM" expression="x*50" to_byte="x/50" storagetype="uint8" endian="big" />
  </table>
</table>
</rom></roms>
"""
        good = rxml.validate_romraider_xml(
            xml_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(good["valid"], good["errors"])

        root_only = xml_text.replace(
            '  <scaling name="Raw_UBYTE" units="raw" expression="x" to_byte="x" storagetype="uint8" endian="big" />\n',
            '',
        ).replace(
            '    <scaling name="Axis_RPM_x50" units="RPM" expression="x*50" to_byte="x/50" storagetype="uint8" endian="big" />\n',
            '',
        ).replace(
            '<rom><romid><ecuid>EL19A</ecuid></romid>\n',
            '<rom><romid><ecuid>EL19A</ecuid></romid>\n'
            '<scaling name="Raw_UBYTE" units="raw" expression="x" to_byte="x" storagetype="uint8" endian="big" />\n'
            '<scaling name="Axis_RPM_x50" units="RPM" expression="x*50" to_byte="x/50" storagetype="uint8" endian="big" />\n',
        )
        bad = rxml.validate_romraider_xml(root_only, require_inline_scaling=True)
        codes = [item["code"] for item in bad["errors"]]
        self.assertIn("root_level_scalings_not_supported", codes)
        self.assertEqual(codes.count("missing_inline_scaling"), 2)

    def test_evidence_gated_1d_preview_emits_inline_table_and_axis_scalings(self):
        count = 4
        checks = {
            "address": {"status": "PROVEN"},
            "storage_type": {"status": "PROVEN"},
            "count": {"status": "PROVEN"},
            "extent": {"status": "PROVEN"},
            "axis_lookup_convention": {
                "status": "PROVEN",
                "axis_model": {
                    "kind": "explicit_axis",
                    "point_count": count,
                    "strictly_increasing": True,
                    "reconciliation_status": "PROVEN",
                    "points": [0, 1, 2, 3],
                },
            },
            "reader_mechanics": {"status": "PROVEN"},
            "consumer": {"status": "PROVEN"},
        }
        report = {
            "target": {"decoded_rom_sha256": "a" * 64},
            "records": [{
                "address": 0x09000,
                "address_hex": "0x09000",
                "geometry": "4x1",
                "helper_kinds": "2D_AXIS",
                "evidence_dimensions": {
                    "one_d_gate_input": {
                        "is_one_dimensional": True,
                        "is_scalar": False,
                        "element_type": "uint8",
                        "dim1": count,
                        "dim2": 1,
                        "count": count,
                        "checks": checks,
                    }
                },
                "integrated_confidence": {
                    "hold_status": "PREVIEW_ELIGIBLE_1D",
                    "preview_eligible_1d": True,
                },
            }],
        }
        result = rxml.generate_evidence_gated_1d_preview(report)
        self.assertTrue(result["validation"]["valid"], result["validation"]["errors"])
        root = ET.fromstring(result["xml_text"])
        rom = root.find("./rom")
        self.assertEqual(rom.findall("./scaling"), [])
        table = rom.find("./table")
        self.assertEqual(len(table.findall("./scaling")), 1)
        axis = table.find("./table")
        self.assertEqual(len(axis.findall("./scaling")), 1)
        self.assertEqual(axis.find("./scaling").attrib.get("name"), "Raw_UWORD")

    def test_tunable_v2_is_strictly_inline_and_preserves_all_rpm_factors(self):
        xml_path = Path(__file__).resolve().parent.parent / "CALIBRATIONS" / "EL19A_SH7058_tunable_v2.xml"
        self.assertTrue(xml_path.is_file(), "tunable v2 must be committed")
        xml_text = xml_path.read_text(encoding="utf-8")
        root = ET.fromstring(xml_text)
        rom = root.find("./rom")
        self.assertIsNotNone(rom)
        self.assertEqual(rom.findall("./scaling"), [])
        tables = rom.findall("./table")
        axes = [axis for table in tables for axis in table.findall("./table")]
        self.assertEqual(len(tables), 313)
        self.assertEqual(len(axes), 336)

        strict = rxml.validate_romraider_xml(
            xml_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])
        ordinary = rxml.validate_romraider_xml(
            xml_text, rom_size=1048576, require_complete_axes=True,
        )
        self.assertTrue(ordinary["valid"], ordinary["errors"])

        rpm_scales = {"Axis_RPM_x50", "Axis_RPM_x12p5", "Axis_RPM_x3p125"}
        rpm_axes = [axis for axis in axes if axis.attrib.get("scaling") in rpm_scales]
        self.assertEqual(len(rpm_axes), 13)
        counts = {}
        for axis in rpm_axes:
            inline = axis.findall("./scaling")
            self.assertEqual(len(inline), 1)
            self.assertEqual(inline[0].attrib.get("name"), axis.attrib.get("scaling"))
            self.assertEqual(inline[0].attrib.get("units"), "RPM")
            counts[axis.attrib["scaling"]] = counts.get(axis.attrib["scaling"], 0) + 1
        self.assertEqual(counts, {
            "Axis_RPM_x50": 10,
            "Axis_RPM_x12p5": 2,
            "Axis_RPM_x3p125": 1,
        })


    def test_tunable_v3_expands_non_ignition_axes_and_preserves_ignition_axes(self):
        base = Path(__file__).resolve().parent.parent / "CALIBRATIONS"
        v2_path = base / "EL19A_SH7058_tunable_v2.xml"
        v3_path = base / "EL19A_SH7058_tunable_v3.xml"
        self.assertTrue(v3_path.is_file(), "tunable v3 must be committed")
        v2_root = ET.fromstring(v2_path.read_text(encoding="utf-8"))
        v3_text = v3_path.read_text(encoding="utf-8")
        v3_root = ET.fromstring(v3_text)
        rom = v3_root.find("./rom")
        self.assertIsNotNone(rom)
        self.assertEqual(rom.findall("./scaling"), [])
        tables = rom.findall("./table")
        axes = [axis for table in tables for axis in table.findall("./table")]
        self.assertEqual(len(tables), 313)
        self.assertEqual(len(axes), 336)

        strict = rxml.validate_romraider_xml(
            v3_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

        def table_at(root, address):
            root_rom = root.find("./rom")
            return next(
                table for table in root_rom.findall("./table")
                if table.attrib.get("storageaddress") == address
            )

        def axis_by_type(table, axis_type):
            return next(
                axis for axis in table.findall("./table")
                if axis.attrib.get("type") == axis_type
            )

        def axis_by_address(table, address):
            return next(
                axis for axis in table.findall("./table")
                if axis.attrib.get("storageaddress") == address
            )

        # The 0x0A8A2 Y query is the ADC/NTC-derived FFFF84B8 path.
        a8a2_y = axis_by_type(table_at(v3_root, "0x0A8A2"), "Static Y Axis")
        self.assertEqual(a8a2_y.attrib["scaling"], "Axis_Temp_C_from_NTC_x0p625_minus40_P")
        temp = a8a2_y.find("./scaling")
        self.assertEqual(temp.attrib["units"], "Celsius")
        self.assertEqual(temp.attrib["expression"], "x*0.625-40")
        self.assertEqual(temp.attrib["to_byte"], "x*1.6+64")
        self.assertEqual(
            [int(item.text) for item in a8a2_y.findall("./data")],
            [0, 32, 64, 96, 128, 160, 192, 224],
        )
        self.assertEqual(
            [round(v * 0.625 - 40, 3) for v in [0, 32, 64, 96, 128, 160, 192, 224]],
            [-40, -20, 0, 20, 40, 60, 80, 100],
        )

        # The constant companion has the same sensor-derived Y query, but stays
        # a constant/non-tunable object. The X query is explicitly left raw.
        a412 = table_at(v3_root, "0x0A412")
        a412_y = axis_by_type(a412, "Static Y Axis")
        self.assertEqual(a412_y.attrib["scaling"], "Axis_Temp_C_from_NTC_x0p625_minus40_P")
        self.assertIn("FFFF84B8", a412_y.attrib["name"])
        self.assertIn("FFFF851A", axis_by_type(a412, "Static X Axis").attrib["name"])

        # The helper doubles FFFF84A4 before lookup; Dec 5 Shift's provisional
        # 0.78125%/LSB alias thus becomes 0.390625% per stored grid step.
        a0f2 = table_at(v3_root, "0x0A0F2")
        a0f2_x = axis_by_type(a0f2, "Static X Axis")
        self.assertEqual(a0f2_x.attrib["scaling"], "Axis_Load_Pct_x0p390625_P")
        load = a0f2_x.find("./scaling")
        self.assertEqual(load.attrib["units"], "%")
        self.assertEqual(load.attrib["expression"], "x*0.390625")
        self.assertEqual(load.attrib["to_byte"], "x/0.390625")
        self.assertEqual(load.attrib["name"], a0f2_x.attrib["scaling"])
        self.assertIn("[P;", a0f2_x.attrib["name"])
        self.assertIn("FFFF84A4", a0f2_x.attrib["name"])
        self.assertIn("FFFF85D1", axis_by_type(a0f2, "Static Y Axis").attrib["name"])

        # Target-side reader evidence corrects these X/Y roles; neither axis is
        # assigned a physical unit by this patch.
        a342 = table_at(v3_root, "0x0A342")
        self.assertEqual(axis_by_address(a342, "0x0DFF2").attrib["type"], "X Axis")
        self.assertEqual(axis_by_address(a342, "0x0DFFA").attrib["type"], "Y Axis")
        self.assertEqual(axis_by_address(a342, "0x0DFF2").attrib["scaling"], "Axis_Raw")
        self.assertEqual(axis_by_address(a342, "0x0DFFA").attrib["scaling"], "Axis_Raw")
        c3d6 = table_at(v3_root, "0x0C3D6")
        self.assertEqual(axis_by_address(c3d6, "0x0FE20").attrib["type"], "X Axis")
        self.assertEqual(axis_by_address(c3d6, "0x0FE10").attrib["type"], "Y Axis")
        self.assertEqual(axis_by_address(c3d6, "0x0FE20").attrib["scaling"], "Raw_UWORD")
        self.assertEqual(axis_by_address(c3d6, "0x0FE10").attrib["scaling"], "Raw_UWORD")

        # Preserve the current working ignition axes byte-for-byte at the node
        # attribute and inline-scaling level.
        ignition_maps = [
            "0x09B2E", "0x09C2E", "0x0A0E2", "0x0A272",
            "0x0AB22", "0x0AFF2", "0x0B012", "0x0B112", "0x0B212",
        ]
        for address in ignition_maps:
            old_axes = table_at(v2_root, address).findall("./table")
            new_axes = table_at(v3_root, address).findall("./table")
            self.assertEqual(
                [(a.attrib, [s.attrib for s in a.findall("./scaling")]) for a in old_axes],
                [(a.attrib, [s.attrib for s in a.findall("./scaling")]) for a in new_axes],
                f"ignition-family axes changed at {address}",
            )


    def test_tunable_v4_labels_all_static_grids_without_changing_axis_data(self):
        base = Path(__file__).resolve().parent.parent / "CALIBRATIONS"
        v3_path = base / "EL19A_SH7058_tunable_v3.xml"
        v4_path = base / "EL19A_SH7058_tunable_v4.xml"
        self.assertTrue(v4_path.is_file(), "tunable v4 must be committed")
        v3_text = v3_path.read_text(encoding="utf-8")
        v4_text = v4_path.read_text(encoding="utf-8")
        v3_root = ET.fromstring(v3_text)
        v4_root = ET.fromstring(v4_text)
        v3_rom = v3_root.find("./rom")
        v4_rom = v4_root.find("./rom")
        self.assertIsNotNone(v3_rom)
        self.assertIsNotNone(v4_rom)
        self.assertEqual(v4_rom.findall("./scaling"), [])
        v4_tables = v4_rom.findall("./table")
        self.assertEqual(len(v4_tables), 313)
        self.assertEqual(
            sum(len(table.findall("./table")) for table in v4_tables), 336
        )
        all_v4_scales = v4_rom.findall(".//scaling")
        self.assertEqual(len(all_v4_scales), 649)
        strict = rxml.validate_romraider_xml(
            v4_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

        old_generic_count = 0
        renamed_count = 0
        for old_table, new_table in zip(v3_rom.findall("./table"), v4_tables):
            self.assertEqual(old_table.attrib, new_table.attrib)
            old_axes = old_table.findall("./table")
            new_axes = new_table.findall("./table")
            self.assertEqual(len(old_axes), len(new_axes))
            for old_axis, new_axis in zip(old_axes, new_axes):
                old_attrs = dict(old_axis.attrib)
                new_attrs = dict(new_axis.attrib)
                old_name = old_attrs.pop("name", None)
                new_name = new_attrs.pop("name", None)
                self.assertEqual(old_attrs, new_attrs)
                self.assertEqual(
                    [x.attrib for x in old_axis.findall("./scaling")],
                    [x.attrib for x in new_axis.findall("./scaling")],
                )
                old_values = [x.text for x in old_axis.findall("./data")]
                new_values = [x.text for x in new_axis.findall("./data")]
                self.assertEqual(old_values, new_values)

                if old_name and old_name.startswith("Implicit Grid (computed stub)"):
                    old_generic_count += 1
                    renamed_count += 1
                    values = [int(x) for x in old_values]
                    self.assertTrue(values, "generic static axis must expose values")
                    self.assertIn("unit unresolved", new_name)
                    self.assertNotEqual(new_name, old_name)
                    if old_table.attrib.get("storageaddress") == "0x0FEE0":
                        self.assertEqual(
                            new_name,
                            "Static presentation index [64 points; 0..63; physical unit unresolved]",
                        )
                    else:
                        self.assertTrue(
                            new_name.startswith("Static raw UWORD grid ["),
                            new_name,
                        )
                        self.assertIn(f"{len(values)} points;", new_name)
                        if len(values) > 1 and all(
                            values[i] - values[i - 1] == values[1] - values[0]
                            for i in range(1, len(values))
                        ) and values[1] > values[0]:
                            step = values[1] - values[0]
                            if values[-1] > 255:
                                fmt = lambda value: f"0x{value:04X}"
                                self.assertIn(
                                    f"{fmt(values[0])}..{fmt(values[-1])} step {fmt(step)}",
                                    new_name,
                                )
                            else:
                                self.assertIn(
                                    f"{values[0]}..{values[-1]} step {step}",
                                    new_name,
                                )
                else:
                    self.assertEqual(new_name, old_name)

        self.assertEqual(old_generic_count, 152)
        self.assertEqual(renamed_count, 152)
        self.assertNotIn("Implicit Grid (computed stub)", v4_text)

        # v4 is a label-only successor: every data/output axis and scaling is
        # identical to v3, which already pins the current ignition and
        # provisional physical-axis regression checks.



    def test_tunable_v5_integrates_etc_reader_axes_and_weighted_correction_banks(self):
        base = Path(__file__).resolve().parent.parent / "CALIBRATIONS"
        v4_text = (base / "EL19A_SH7058_tunable_v4.xml").read_text(encoding="utf-8")
        v5_text = (base / "EL19A_SH7058_tunable_v5.xml").read_text(encoding="utf-8")
        v4_rom = ET.fromstring(v4_text).find("./rom")
        v5_rom = ET.fromstring(v5_text).find("./rom")
        self.assertIsNotNone(v4_rom)
        self.assertIsNotNone(v5_rom)
        v4_tables = {t.attrib.get("storageaddress"): t for t in v4_rom.findall("./table")}
        v5_tables = {t.attrib.get("storageaddress"): t for t in v5_rom.findall("./table")}
        self.assertEqual(len(v5_tables), 315)
        self.assertEqual(sum(len(t.findall("./table")) for t in v5_tables.values()), 341)
        self.assertEqual(len(v5_rom.findall(".//scaling")), 656)
        self.assertEqual(v5_rom.findall("./scaling"), [])
        self.assertNotIn("0x0D8D6", v5_tables)
        self.assertNotIn("0x0DAB6", v5_tables)
        self.assertIn("0x0D8D6", v4_tables)
        self.assertIn("0x0DAB6", v4_tables)
        required = {
            "0x0B756", "0x0B956", "0x0C756", "0x0C956",
            "0x119C4", "0x11BC4", "0x0CD56", "0x11FC4",
            "0x0D456", "0x0D656", "0x121C4", "0x123C4",
        }
        self.assertTrue(required.issubset(v5_tables))

        def assert_axis(map_address, axis_address, axis_type, scaling_name, size_attribute):
            axis = next((a for a in v5_tables[map_address].findall("./table")
                         if a.attrib.get("storageaddress") == axis_address), None)
            self.assertIsNotNone(axis, f"{map_address} missing axis {axis_address}")
            self.assertEqual(axis.attrib.get("type"), axis_type)
            self.assertEqual(axis.attrib.get("scaling"), scaling_name)
            self.assertIn(size_attribute, axis.attrib)
            scaling = axis.find("./scaling")
            self.assertIsNotNone(scaling)
            self.assertEqual(scaling.attrib.get("name"), scaling_name)

        assert_axis("0x0B756", "0x0FCFC", "X Axis", "Axis_RPM_x12p5", "sizex")
        assert_axis("0x0B756", "0x0FD3C", "Y Axis", "Raw_UWORD", "sizey")
        assert_axis("0x0B956", "0x10994", "X Axis", "Raw_UWORD", "sizex")
        assert_axis("0x0B956", "0x0FDAC", "Y Axis", "Axis_RPM_x12p5", "sizey")
        for addr in ("0x0C756", "0x0C956"):
            assert_axis(addr, "0x0FCBC", "X Axis", "Raw_UWORD", "sizex")
            assert_axis(addr, "0x0FCDC", "Y Axis", "Raw_UWORD", "sizey")
        for addr in ("0x119C4", "0x11BC4"):
            assert_axis(addr, "0x1298E", "X Axis", "Raw_UWORD", "sizex")
            assert_axis(addr, "0x129AE", "Y Axis", "Raw_UWORD", "sizey")
        for addr, xaddr, yaddr in [
            ("0x0CD56", "0x0E2C9", "0x0FEC0"),
            ("0x11FC4", "0x128AE", "0x129EE"),
        ]:
            assert_axis(addr, xaddr, "X Axis", "Axis_Raw", "sizex")
            assert_axis(addr, yaddr, "Y Axis", "Raw_UWORD", "sizey")
        for addr, xaddr, yaddr in [
            ("0x0D456", "0x0F6F2", "0x1133A"),
            ("0x0D656", "0x0F6F2", "0x1133A"),
            ("0x121C4", "0x128DE", "0x12E18"),
            ("0x123C4", "0x128DE", "0x12E18"),
        ]:
            assert_axis(addr, xaddr, "X Axis", "Raw_UWORD", "sizex")
            assert_axis(addr, yaddr, "Y Axis", "Raw_UWORD", "sizey")

        for address, old_table in v4_tables.items():
            if address in {"0x0D8D6", "0x0DAB6"}:
                continue
            new_table = v5_tables.get(address)
            self.assertIsNotNone(new_table, f"v5 dropped retained table {address}")
            self.assertEqual(old_table.attrib.get("sizex"), new_table.attrib.get("sizex"))
            self.assertEqual(old_table.attrib.get("sizey"), new_table.attrib.get("sizey"))
            old_axes = {a.attrib.get("storageaddress"): a for a in old_table.findall("./table")}
            new_axes = {a.attrib.get("storageaddress"): a for a in new_table.findall("./table")}
            for axis_address, old_axis in old_axes.items():
                new_axis = new_axes.get(axis_address)
                self.assertIsNotNone(new_axis, f"{address} lost axis {axis_address}")
                self.assertEqual(
                    [d.text for d in old_axis.findall("./data")],
                    [d.text for d in new_axis.findall("./data")],
                    f"axis vector changed at {address}/{axis_address}",
                )
        strict = rxml.validate_romraider_xml(
            v5_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])



    def test_tunable_v6_restores_complete_ignition_family_without_semantic_overpromotion(self):
        base = Path(__file__).resolve().parent.parent / "CALIBRATIONS"
        v5_text = (base / "EL19A_SH7058_tunable_v5.xml").read_text(encoding="utf-8")
        v6_text = (base / "EL19A_SH7058_tunable_v6.xml").read_text(encoding="utf-8")
        v5_rom = ET.fromstring(v5_text).find("./rom")
        v6_rom = ET.fromstring(v6_text).find("./rom")
        self.assertIsNotNone(v5_rom)
        self.assertIsNotNone(v6_rom)
        v5_tables = {t.attrib.get("storageaddress"): t for t in v5_rom.findall("./table")}
        v6_tables = {t.attrib.get("storageaddress"): t for t in v6_rom.findall("./table")}
        self.assertEqual(len(v6_tables), 316)
        self.assertEqual(sum(len(t.findall("./table")) for t in v6_tables.values()), 343)
        self.assertEqual(len(v6_rom.findall(".//scaling")), 659)
        self.assertEqual(v6_rom.findall("./scaling"), [])

        # The three map placements must remain distinct XML objects.
        family = ("0x09B2E", "0x09C2E", "0x09DAE")
        self.assertTrue(set(family).issubset(v6_tables))
        self.assertNotIn("0x09DAE", v5_tables)
        for address in family:
            table = v6_tables[address]
            self.assertIn("Candidate Ignition Map Family", table.attrib.get("name", ""))
            self.assertNotIn("Cold Ignition", table.attrib.get("name", ""))
            self.assertNotIn("High Octane", table.attrib.get("name", ""))
            self.assertNotIn("High Detonation", table.attrib.get("name", ""))
            self.assertEqual(table.attrib.get("category"), "Ignition Timing//Candidate Family")
            self.assertEqual(table.attrib.get("scaling"), "Raw_UBYTE")
            data_scale = table.find("./scaling")
            self.assertIsNotNone(data_scale)
            self.assertEqual(data_scale.attrib.get("name"), "Raw_UBYTE")
            self.assertEqual(data_scale.attrib.get("expression"), "x")
            axes = {a.attrib.get("storageaddress"): a for a in table.findall("./table")}
            self.assertEqual(set(axes), {"0x0E4AC", "0x0E4BC"})
            x_axis = axes["0x0E4AC"]
            y_axis = axes["0x0E4BC"]
            self.assertEqual(x_axis.attrib.get("type"), "X Axis")
            self.assertEqual(x_axis.attrib.get("name"), "Absolute Load (%)")
            self.assertEqual(x_axis.attrib.get("scaling"), "Axis_Abs_Load_x200_255")
            x_scale = x_axis.find("./scaling")
            self.assertEqual(x_scale.attrib.get("expression"), "x*200/255")
            self.assertEqual(x_scale.attrib.get("to_byte"), "x*255/200")
            self.assertEqual(y_axis.attrib.get("type"), "Y Axis")
            self.assertEqual(y_axis.attrib.get("name"), "Engine Speed (RPM)")
            self.assertEqual(y_axis.attrib.get("scaling"), "Axis_RPM_x50")
            y_scale = y_axis.find("./scaling")
            self.assertEqual(y_scale.attrib.get("expression"), "x*50")
            self.assertEqual(y_scale.attrib.get("to_byte"), "x/50")

        # The two duplicate placements are intentionally retained because
        # code calls them separately and selects different result paths.
        map_9c = v6_tables["0x09C2E"]
        map_9d = v6_tables["0x09DAE"]
        self.assertEqual(
            {k: v for k, v in map_9c.attrib.items() if k not in {"name", "storageaddress"}},
            {k: v for k, v in map_9d.attrib.items() if k not in {"name", "storageaddress"}},
        )
        self.assertEqual(
            [ET.tostring(child) for child in map_9c],
            [ET.tostring(child) for child in map_9d],
        )
        self.assertEqual(v6_tables["0x09B2E"].attrib.get("scaling"), "Raw_UBYTE")

        # ROM payload facts are checked against the exact pinned target image.
        rom_path = Path(__file__).resolve().parent.parent / "VERSA f501.bin"
        rom_bytes = rom_path.read_bytes()
        self.assertEqual(len(rom_bytes), 1048576)
        self.assertEqual(
            hashlib.sha256(rom_bytes).hexdigest(),
            "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        )
        map_9b = rom_bytes[0x09B2E:0x09B2E + 256]
        map_9c = rom_bytes[0x09C2E:0x09C2E + 256]
        map_9d = rom_bytes[0x09DAE:0x09DAE + 256]
        self.assertEqual(map_9c, map_9d)
        self.assertNotEqual(map_9b, map_9c)
        self.assertEqual(sum(a != b for a, b in zip(map_9b, map_9c)), 47)
        self.assertEqual(sum((a & 0x7F) != (b & 0x7F) for a, b in zip(map_9b, map_9c)), 25)
        self.assertEqual(sum((a & 0x80) != (b & 0x80) for a, b in zip(map_9b, map_9c)), 22)

        # Other ignition/knock maps and adjacent timing/ETC objects remain present.
        for address in (
            "0x0A452", "0x0B012", "0x0B112", "0x0B212",
            "0x0A0E2", "0x0A272", "0x0AFF2",
        ):
            self.assertIn(address, v6_tables)

        # Every non-ignition-family root object remains unchanged from v5.
        for address, old_table in v5_tables.items():
            if address in family:
                continue
            new_table = v6_tables.get(address)
            self.assertIsNotNone(new_table, f"v6 dropped unrelated v5 object {address}")
            self.assertEqual(ET.tostring(old_table), ET.tostring(new_table), address)

        strict = rxml.validate_romraider_xml(
            v6_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

    def test_tunable_v7_rejects_unproven_rpm_axes_and_preserves_query_coordinates(self):
        base = Path(__file__).resolve().parent.parent / "CALIBRATIONS"
        v6_text = (base / "EL19A_SH7058_tunable_v6.xml").read_text(encoding="utf-8")
        v7_text = (base / "EL19A_SH7058_tunable_v7.xml").read_text(encoding="utf-8")
        v6 = ET.fromstring(v6_text).find("./rom")
        v7 = ET.fromstring(v7_text).find("./rom")
        self.assertIsNotNone(v6)
        self.assertIsNotNone(v7)

        def roots(rom):
            return {node.attrib.get("storageaddress"): node
                    for node in rom.findall("./table")}

        def axis(root, kind):
            return next(node for node in root.findall("./table")
                        if node.attrib.get("type") == kind)

        old, new = roots(v6), roots(v7)
        self.assertEqual(len(old), 316)
        self.assertTrue(set(old).issubset(set(new)))
        self.assertEqual(len(new), 321)
        self.assertEqual(set(new) - set(old), {"0x10BAE", "0x10BD8", "0x0E848", "0x0E858", "0x10C28"})
        self.assertEqual(set(old) - set(new), set())
        self.assertEqual(sum(len(root.findall("./table")) for root in new.values()), 348)
        self.assertEqual(len(v7.findall(".//scaling")), 669)
        self.assertIn("Raw Query Index", new["0x0A0E2"].attrib.get("name", ""))
        self.assertNotIn("Coarse RPM", new["0x0A0E2"].attrib.get("name", ""))
        self.assertEqual(new["0x0A0E2"].attrib.get("scaling"),
                         old["0x0A0E2"].attrib.get("scaling"))

        # The direct-index coefficient vector is a raw 8-entry object, not a physical-axis curve.
        selector_vector = new["0x10BAE"]
        self.assertEqual(selector_vector.attrib.get("type"), "2D")
        self.assertEqual(selector_vector.attrib.get("sizey"), "8")
        self.assertEqual(selector_vector.attrib.get("scaling"), "Raw_UWORD")
        self.assertEqual(selector_vector.attrib.get("category"),
                         "Unresolved Dynamic Surfaces (SH7058 Raw)")
        self.assertIn("Q15-style coefficient vector",
                      selector_vector.attrib.get("name", ""))
        selector_axis = axis(selector_vector, "Static Y Axis")
        self.assertEqual(selector_axis.attrib.get("scaling"), "Raw_UWORD")
        self.assertEqual([int(d.text) for d in selector_axis.findall("./data")],
                         list(range(8)))

        # The 10BC8/10BD8 target reader is live, but its malformed raw query axis
        # collapses the helper output to zero; retain both payloads as indexed raw vectors.
        effective_zero = new["0x10BC8"]
        self.assertEqual(effective_zero.attrib.get("category"),
                         "Unresolved Dynamic Surfaces (SH7058 Raw)")
        self.assertIn("EFFECTIVE-ZERO", effective_zero.attrib.get("name", ""))
        self.assertEqual(effective_zero.attrib.get("sizey"), "8")
        effective_zero_axis = axis(effective_zero, "Static Y Axis")
        self.assertEqual([int(d.text) for d in effective_zero_axis.findall("./data")],
                         list(range(8)))

        raw_query_axis = new["0x10BD8"]
        self.assertEqual(raw_query_axis.attrib.get("category"),
                         "Unresolved Dynamic Surfaces (SH7058 Raw)")
        self.assertIn("NON-MONOTONIC", raw_query_axis.attrib.get("name", ""))
        self.assertEqual(raw_query_axis.attrib.get("sizey"), "8")
        raw_query_axis_index = axis(raw_query_axis, "Static Y Axis")
        self.assertEqual([int(d.text) for d in raw_query_axis_index.findall("./data")],
                         list(range(8)))
        self.assertEqual(sum(1 for root in new.values()
                             if root.attrib.get("category") == "M4R Cross-Arch Quarantined Leads (Raw Only)"),
                         36)

        # Historical V7 constants retain both bracketed and unbracketed category
        # spellings; check both representations without mutating immutable V7 XML.
        constant_categories = {
            "[System & Non-Tunable // Constant Surfaces]",
            "System & Non-Tunable // Constant Surfaces",
        }

        zero_vector = new["0x10C28"]
        self.assertIn(unescape(zero_vector.attrib.get("category", "")),
                      constant_categories)
        self.assertIn("ALL-ZERO", zero_vector.attrib.get("name", ""))
        self.assertEqual(zero_vector.attrib.get("sizey"), "8")
        zero_index = axis(zero_vector, "Static Y Axis")
        self.assertEqual([int(d.text) for d in zero_index.findall("./data")],
                         list(range(8)))

        # The constant-surface disposition must survive into the active V8 release.
        v8_text = (base / "EL19A_SH7058_tunable_v8.xml").read_text(encoding="utf-8")
        v8 = ET.fromstring(v8_text).find("./rom")
        self.assertIsNotNone(v8)
        v8_zero = roots(v8)["0x10C28"]
        self.assertEqual(v8_zero.attrib.get("category"),
                         "System & Non-Tunable // Constant Surfaces")
        self.assertIn("ALL-ZERO", v8_zero.attrib.get("name", ""))
        self.assertEqual(v8_zero.attrib.get("scaling"), "Raw_UWORD")
        self.assertEqual(v8_zero.attrib.get("sizey"), "8")

        self.assertEqual(sum(1 for root in new.values()
                             if unescape(root.attrib.get("category", "")) in constant_categories),
                         109)

        rom_path = Path(__file__).resolve().parent.parent / "VERSA f501.bin"
        rom_bytes = rom_path.read_bytes()
        self.assertEqual(len(rom_bytes), 1048576)
        self.assertEqual(hashlib.sha256(rom_bytes).hexdigest(),
                         "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a")

        # Target-read 8-point curves use sub_22DF8's implicit 0..224/32 query grid.
        # Their query is U8[FFFF85A8]; retain raw coordinates and do not invent units.
        for address, expected in (
            ("0x0E848", bytes.fromhex("7b 81 81 88 98 9e a1 a6")),
            ("0x0E858", bytes.fromhex("80 85 85 86 8c 90 94 97")),
        ):
            curve = new[address]
            self.assertEqual(curve.attrib.get("type"), "2D")
            self.assertEqual(curve.attrib.get("sizey"), "8")
            self.assertEqual(curve.attrib.get("scaling"), "Raw_UBYTE")
            self.assertEqual(curve.attrib.get("category"),
                             "Unresolved Dynamic Surfaces (SH7058 Raw)")
            self.assertIn("RAW QUERY FFFF85A8", curve.attrib.get("name", ""))
            query_grid = axis(curve, "Static Y Axis")
            self.assertEqual(query_grid.attrib.get("scaling"), "Raw_UWORD")
            self.assertIsNone(query_grid.attrib.get("storageaddress"))
            self.assertEqual([int(d.text) for d in query_grid.findall("./data")],
                             list(range(0, 225, 32)))
            self.assertEqual(rom_bytes[int(address, 16):int(address, 16) + 8],
                             expected)

        raw_axes = [
            ("0x0A0E2", "Y Axis", "0x0E006"),
            ("0x0AFF2", "X Axis", "0x0E5C8"),
            ("0x0AFF2", "Y Axis", "0x0E5CC"),
            ("0x0B012", "Y Axis", "0x0E0BE"),
            ("0x0B112", "Y Axis", "0x0E0BE"),
            ("0x0B212", "Y Axis", "0x0E0BE"),
        ]
        for address, kind, axis_address in raw_axes:
            a = axis(new[address], kind)
            self.assertEqual(a.attrib.get("storageaddress"), axis_address)
            self.assertEqual(a.attrib.get("scaling"), "Axis_Raw")
            self.assertEqual(a.find("./scaling").attrib.get("expression"), "x")
            self.assertEqual(a.find("./scaling").attrib.get("to_byte"), "x")
            self.assertIn("FFFF85A4 fixed-255 candidate", a.attrib.get("name", ""))

        fuel_y = axis(new["0x0A552"], "Y Axis")
        self.assertEqual(fuel_y.attrib.get("storageaddress"), "0x0E291")
        self.assertEqual(fuel_y.attrib.get("scaling"), "Axis_Raw_Query_x4")
        self.assertEqual(fuel_y.find("./scaling").attrib.get("units"), "raw query units")
        self.assertEqual(fuel_y.find("./scaling").attrib.get("expression"), "x*4")
        self.assertEqual(fuel_y.find("./scaling").attrib.get("to_byte"), "x/4")
        self.assertEqual(axis(new["0x0A552"], "X Axis").attrib.get("scaling"), "Axis_Raw")

        # Retain independently supported per-view engineering display domains.
        retained_rpm_axes = [
            ("0x0A272", "Y Axis", "0x0E006", "Axis_RPM_x50"),
            ("0x09B2E", "Y Axis", "0x0E4BC", "Axis_RPM_x50"),
            ("0x09C2E", "Y Axis", "0x0E4BC", "Axis_RPM_x50"),
            ("0x09DAE", "Y Axis", "0x0E4BC", "Axis_RPM_x50"),
            ("0x0B756", "X Axis", "0x0FCFC", "Axis_RPM_x12p5"),
            ("0x0B956", "Y Axis", "0x0FDAC", "Axis_RPM_x12p5"),
        ]
        for address, kind, axis_address, scaling in retained_rpm_axes:
            a = axis(new[address], kind)
            self.assertEqual(a.attrib.get("storageaddress"), axis_address)
            self.assertEqual(a.attrib.get("scaling"), scaling)

        # Every root object outside the six corrected map placements is unchanged.
        changed = {"0x0A0E2", "0x0AFF2", "0x0B012", "0x0B112", "0x0B212", "0x0A552", "0x10BC8"}
        for address in old:
            if address not in changed:
                new_tail, old_tail = new[address].tail, old[address].tail
                new[address].tail = old[address].tail = None
                try:
                    self.assertEqual(ET.tostring(new[address]), ET.tostring(old[address]), address)
                finally:
                    new[address].tail, old[address].tail = new_tail, old_tail

        strict = rxml.validate_romraider_xml(
            v7_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

    def test_tunable_v15_axis_orientation_and_physical_domains(self) -> None:
        root_dir = Path(__file__).resolve().parent.parent
        v14_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v14.xml"
        v15_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v15.xml"
        v15_rs_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v15_reader_source.json"
        rom_path = root_dir / "VERSA f501.bin"

        v14_text = v14_path.read_text(encoding="utf-8")
        v15_text = v15_path.read_text(encoding="utf-8")

        strict = rxml.validate_romraider_xml(
            v15_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

        v15_rs_bytes = v15_rs_path.read_bytes()
        audit = rxml.audit_romraider_xml(
            v15_text,
            rom_bytes=rom_path.read_bytes(),
            reader_source=json.loads(v15_rs_bytes.decode("utf-8")),
            reader_source_sha256=hashlib.sha256(v15_rs_bytes).hexdigest(),
        )
        self.assertTrue(audit["valid"], audit["errors"])
        self.assertEqual(audit["summary"]["unavailable_count"], 0)
        self.assertEqual(audit["summary"]["error_count"], 0)
        self.assertEqual(audit["summary"]["table_count"], 356)
        self.assertEqual(audit["summary"]["axis_count"], 365)
        self.assertEqual(audit["summary"]["axis_non_monotonic_count"], 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("swapped", 0), 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("consistent", 0), 137)

        v14_rom = ET.fromstring(v14_text).find("./rom")
        v15_rom = ET.fromstring(v15_text).find("./rom")
        self.assertIsNotNone(v14_rom)
        self.assertIsNotNone(v15_rom)
        self.assertEqual(v15_rom.findtext("./romid/xmlid"), "EL19A_8CMCKRN5_SH7058_TUNABLE_V15")

        r14 = {t.attrib["storageaddress"]: t for t in v14_rom.findall("./table")}
        r15 = {t.attrib["storageaddress"]: t for t in v15_rom.findall("./table")}
        self.assertEqual(set(r14), set(r15))

        def axis_map(node):
            return {a.attrib.get("type"): a for a in node.findall("./table")}

        expected_swaps = {
            "0x0A342": ("0x0DFFA", "0x0DFF2"),
            "0x0B756": ("0x0FD3C", "0x0FCFC"),
            "0x0B956": ("0x0FDAC", "0x10994"),
            "0x0C3D6": ("0x0FE10", "0x0FE20"),
            "0x0C756": ("0x0FCDC", "0x0FCBC"),
            "0x0C956": ("0x0FCDC", "0x0FCBC"),
            "0x0D456": ("0x1133A", "0x0F6F2"),
            "0x0D656": ("0x1133A", "0x0F6F2"),
            "0x119C4": ("0x129AE", "0x1298E"),
            "0x11BC4": ("0x129AE", "0x1298E"),
            "0x121C4": ("0x12E18", "0x128DE"),
            "0x123C4": ("0x12E18", "0x128DE"),
        }
        for addr, (x_addr, y_addr) in expected_swaps.items():
            am = axis_map(r15[addr])
            self.assertEqual(am["X Axis"].attrib.get("storageaddress"), x_addr, addr)
            self.assertEqual(am["Y Axis"].attrib.get("storageaddress"), y_addr, addr)

        # Un-inverted 0x0C0D6 axis names
        c0d6 = axis_map(r15["0x0C0D6"])
        self.assertEqual(c0d6["X Axis"].attrib.get("storageaddress"), "0x0FBF0")
        self.assertIn("X Axis Raw @ 0x0FBF0", c0d6["X Axis"].attrib.get("name", ""))
        self.assertEqual(c0d6["Y Axis"].attrib.get("storageaddress"), "0x0FB02")
        self.assertIn("Y Axis Raw @ 0x0FB02", c0d6["Y Axis"].attrib.get("name", ""))

        # Promoted RPM / Load / VSS / AN27 ECT scalings
        self.assertEqual(axis_map(r15["0x0A342"])["Y Axis"].attrib.get("scaling"), "Axis_RPM_x50")
        self.assertEqual(axis_map(r15["0x10984"])["Y Axis"].attrib.get("scaling"), "Axis_RPM_x12p5")
        self.assertEqual(axis_map(r15["0x14EE2"])["Y Axis"].attrib.get("scaling"), "Axis_RPM_x25")
        self.assertEqual(axis_map(r15["0x0AB22"])["X Axis"].attrib.get("scaling"), "Axis_Load_Pct_0p78125")
        self.assertEqual(axis_map(r15["0x0A652"])["X Axis"].attrib.get("scaling"), "Axis_Load_Pct_x0p390625_U8_P")
        self.assertEqual(axis_map(r15["0x0AC12"])["X Axis"].attrib.get("scaling"), "Axis_Load_Pct_x0p390625_U8_P")
        self.assertEqual(axis_map(r15["0x0E828"])["Static Y Axis"].attrib.get("scaling"), "Axis_Load_Pct_x0p390625_P")
        self.assertEqual(axis_map(r15["0x0EA4C"])["Static Y Axis"].attrib.get("scaling"), "Axis_VSS_Kmh_x0p5")
        self.assertEqual(axis_map(r15["0x0EA90"])["Static Y Axis"].attrib.get("scaling"), "Axis_Temp_C_from_AN27_ECT_x0p15625_plus80")
        self.assertEqual(axis_map(r15["0x0ED64"])["Static Y Axis"].attrib.get("scaling"), "Axis_Temp_C_from_AN27_ECT_x0p625_minus40")
        self.assertEqual(axis_map(r15["0x100BE"])["Static Y Axis"].attrib.get("scaling"), "Axis_Temp_C_from_AN27_ECT_u16_shll8")
        self.assertEqual(axis_map(r15["0x0E924"])["Static Y Axis"].attrib.get("scaling"), "Axis_Temp_C_from_AN31_NTC2_x0p625_minus40_P")
        # 0x10FFA computed clamped query must remain raw
        self.assertEqual(axis_map(r15["0x10FFA"])["Static Y Axis"].attrib.get("scaling"), "Raw_UWORD")

        # No inline scaling name may disagree on storagetype across the XML
        seen_types = {}
        for sc in v15_rom.findall(".//table/scaling"):
            name = sc.attrib["name"]
            st = (sc.attrib["storagetype"], sc.attrib["expression"])
            if name in seen_types:
                self.assertEqual(seen_types[name], st, name)
            seen_types[name] = st

    def test_tunable_v16_vss_rpm_threshold_candidate(self) -> None:
        root_dir = Path(__file__).resolve().parent.parent
        v15_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v15.xml"
        v16_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v16.xml"
        v16_rs_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v16_reader_source.json"
        rom_bytes = (root_dir / "VERSA f501.bin").read_bytes()

        v15_text = v15_path.read_text(encoding="utf-8")
        v16_text = v16_path.read_text(encoding="utf-8")
        strict = rxml.validate_romraider_xml(
            v16_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

        rs_bytes = v16_rs_path.read_bytes()
        audit = rxml.audit_romraider_xml(
            v16_text,
            rom_bytes=rom_bytes,
            reader_source=json.loads(rs_bytes.decode("utf-8")),
            reader_source_sha256=hashlib.sha256(rs_bytes).hexdigest(),
        )
        self.assertTrue(audit["valid"], audit["errors"])
        self.assertEqual(audit["summary"]["error_count"], 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("swapped", 0), 0)

        v15_rom = ET.fromstring(v15_text).find("./rom")
        v16_rom = ET.fromstring(v16_text).find("./rom")
        self.assertEqual(v16_rom.findtext("./romid/xmlid"), "EL19A_8CMCKRN5_SH7058_TUNABLE_V16")
        r15 = {t.attrib["storageaddress"]: t for t in v15_rom.findall("./table")}
        r16 = {t.attrib["storageaddress"]: t for t in v16_rom.findall("./table")}
        self.assertEqual(set(r15), set(r16))

        f0b2 = r16["0x0F0B2"]
        self.assertEqual(f0b2.attrib.get("scaling"), "P_Engine_RPM_Threshold_x25")
        self.assertEqual(f0b2.find("./table").attrib.get("scaling"), "Axis_VSS_Kmh_x0p5")
        for addr in r15:
            if addr != "0x0F0B2":
                t1, t2 = r15[addr].tail, r16[addr].tail
                r15[addr].tail = r16[addr].tail = None
                try:
                    self.assertEqual(ET.tostring(r15[addr]), ET.tostring(r16[addr]), addr)
                finally:
                    r15[addr].tail, r16[addr].tail = t1, t2

    def test_tunable_v17_an27_ntc_axis_refinement(self) -> None:
        root_dir = Path(__file__).resolve().parent.parent
        v16_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v16.xml"
        v17_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v17.xml"
        v17_rs_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v17_reader_source.json"
        rom_bytes = (root_dir / "VERSA f501.bin").read_bytes()

        v16_text = v16_path.read_text(encoding="utf-8")
        v17_text = v17_path.read_text(encoding="utf-8")
        strict = rxml.validate_romraider_xml(
            v17_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

        rs_bytes = v17_rs_path.read_bytes()
        audit = rxml.audit_romraider_xml(
            v17_text,
            rom_bytes=rom_bytes,
            reader_source=json.loads(rs_bytes.decode("utf-8")),
            reader_source_sha256=hashlib.sha256(rs_bytes).hexdigest(),
        )
        self.assertTrue(audit["valid"], audit["errors"])
        self.assertEqual(audit["summary"]["error_count"], 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("swapped", 0), 0)

        v16_rom = ET.fromstring(v16_text).find("./rom")
        v17_rom = ET.fromstring(v17_text).find("./rom")
        self.assertEqual(v17_rom.findtext("./romid/xmlid"), "EL19A_8CMCKRN5_SH7058_TUNABLE_V17")
        r16 = {t.attrib["storageaddress"]: t for t in v16_rom.findall("./table")}
        r17 = {t.attrib["storageaddress"]: t for t in v17_rom.findall("./table")}
        self.assertEqual(set(r16), set(r17))

        a452 = r17["0x0A452"]
        self.assertEqual(a452.attrib.get("name"), "[P] AN27 NTC-Indexed 8x8 Control Surface (0x0A452)")
        self.assertEqual(a452.attrib.get("scaling"), "Raw_UBYTE")
        axes_452 = {a.attrib.get("type"): a for a in a452.findall("./table")}
        self.assertEqual(axes_452["Y Axis"].attrib.get("storageaddress"), "0x0F576")
        self.assertEqual(axes_452["Y Axis"].attrib.get("scaling"), "NTC_Temperature_C_RawMinus50")
        for addr in r16:
            if addr != "0x0A452":
                t1, t2 = r16[addr].tail, r17[addr].tail
                r16[addr].tail = r17[addr].tail = None
                try:
                    self.assertEqual(ET.tostring(r16[addr]), ET.tostring(r17[addr]), addr)
                finally:
                    r16[addr].tail, r17[addr].tail = t1, t2

    def test_tunable_v18_action_a_to_c_and_axis_consolidation(self) -> None:
        root_dir = Path(__file__).resolve().parent.parent
        v17_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v17.xml"
        v18_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v18.xml"
        v18_rs_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v18_reader_source.json"
        rom_bytes = (root_dir / "VERSA f501.bin").read_bytes()

        v17_text = v17_path.read_text(encoding="utf-8")
        v18_text = v18_path.read_text(encoding="utf-8")
        strict = rxml.validate_romraider_xml(
            v18_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

        rs_bytes = v18_rs_path.read_bytes()
        audit = rxml.audit_romraider_xml(
            v18_text,
            rom_bytes=rom_bytes,
            reader_source=json.loads(rs_bytes.decode("utf-8")),
            reader_source_sha256=hashlib.sha256(rs_bytes).hexdigest(),
        )
        self.assertTrue(audit["valid"], audit["errors"])
        self.assertEqual(audit["summary"]["unavailable_count"], 0)
        self.assertEqual(audit["summary"]["error_count"], 0)
        self.assertEqual(audit["summary"]["table_count"], 356)
        self.assertEqual(audit["summary"]["axis_count"], 365)
        self.assertEqual(audit["summary"]["axis_non_monotonic_count"], 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("swapped", 0), 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("unresolved", 0), 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("consistent", 0), 139)
        warn_codes = [w["code"] for w in audit["warnings"]]
        self.assertNotIn("duplicate_axis_name", warn_codes)

        v17_rom = ET.fromstring(v17_text).find("./rom")
        v18_rom = ET.fromstring(v18_text).find("./rom")
        self.assertEqual(v18_rom.findtext("./romid/xmlid"), "EL19A_8CMCKRN5_SH7058_TUNABLE_V18")
        r17 = {t.attrib["storageaddress"]: t for t in v17_rom.findall("./table")}
        r18 = {t.attrib["storageaddress"]: t for t in v18_rom.findall("./table")}
        self.assertEqual(set(r17), set(r18))

        def axis_map(node):
            return {a.attrib.get("type"): a for a in node.findall("./table")}

        # 11 U8[FFFF85A4] -> Axis_RPM_x50 promotions
        rpm_x50_expected = [
            ("0x0A0E2", "Y Axis", "0x0E006"),
            ("0x0A452", "X Axis", "0x0F57E"),
            ("0x0AC62", "X Axis", "0x0F22E"),
            ("0x0ACA2", "X Axis", "0x0F22E"),
            ("0x0ACE2", "X Axis", "0x0F22E"),
            ("0x0AD22", "X Axis", "0x0F22E"),
            ("0x0ADF2", "X Axis", "0x0F4CA"),
            ("0x0AFF2", "Y Axis", "0x0E5CC"),
            ("0x0B012", "Y Axis", "0x0E0BE"),
            ("0x0B112", "Y Axis", "0x0E0BE"),
            ("0x0B212", "Y Axis", "0x0E0BE"),
        ]
        for addr, kind, ax_addr in rpm_x50_expected:
            ax = axis_map(r18[addr])[kind]
            self.assertEqual(ax.attrib.get("storageaddress"), ax_addr, addr)
            self.assertEqual(ax.attrib.get("scaling"), "Axis_RPM_x50", addr)

        # Static RPM & AN27 ECT promotions
        self.assertEqual(axis_map(r18["0x0A0F2"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x25_Static")
        self.assertEqual(axis_map(r18["0x0E424"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x25_Static")
        self.assertEqual(axis_map(r18["0x0E848"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x12p5")
        self.assertEqual(axis_map(r18["0x0E858"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x12p5")
        self.assertEqual(axis_map(r18["0x0E9FC"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x25_plus400_Static")
        self.assertEqual(axis_map(r18["0x0ECEE"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x25_plus400_Static")
        self.assertIn("Zone Threshold Curve", r18["0x0ECEE"].attrib.get("name", ""))
        self.assertEqual(axis_map(r18["0x0EDA0"])["Static Y Axis"].attrib.get("scaling"), "Axis_Temp_C_from_AN27_ECT_x0p625_minus40")
        self.assertEqual(axis_map(r18["0x0F10E"])["Static Y Axis"].attrib.get("scaling"), "Axis_Temp_C_from_AN27_ECT_x0p625_minus40")
        self.assertEqual(axis_map(r18["0x100DE"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_u16_shll8")
        self.assertEqual(axis_map(r18["0x1033C"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_u16_shll8")
        self.assertEqual(axis_map(r18["0x12A2E"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_u16_shll8")

        # 0x0ADF2 & 0x10BC8 ROM axis linking + 0x0F0B2 lower-side polarity note
        self.assertEqual(axis_map(r18["0x0ADF2"])["Y Axis"].attrib.get("storageaddress"), "0x0F4AE")
        self.assertEqual(axis_map(r18["0x10BC8"])["Y Axis"].attrib.get("storageaddress"), "0x10BD8")
        self.assertIn("lower-side polarity", r18["0x0F0B2"].findtext("./description", ""))

        # Every root outside the 24 V18 updates is unchanged vs V17
        changed_v18 = {
            "0x0A0E2", "0x0A0F2", "0x0A452", "0x0AC62", "0x0ACA2", "0x0ACE2", "0x0AD22",
            "0x0ADF2", "0x0AFF2", "0x0B012", "0x0B112", "0x0B212", "0x0E424", "0x0E848",
            "0x0E858", "0x0E9FC", "0x0ECEE", "0x0EDA0", "0x0F0B2", "0x0F10E", "0x100DE",
            "0x1033C", "0x10BC8", "0x12A2E",
        }
        for addr in r17:
            if addr not in changed_v18:
                t1, t2 = r17[addr].tail, r18[addr].tail
                r17[addr].tail = r18[addr].tail = None
                try:
                    self.assertEqual(ET.tostring(r17[addr]), ET.tostring(r18[addr]), addr)
                finally:
                    r17[addr].tail, r18[addr].tail = t1, t2

        # No inline scaling name may disagree on (storagetype, expression) across the XML
        seen_types = {}
        for sc in v18_rom.findall(".//table/scaling"):
            name = sc.attrib["name"]
            st = (sc.attrib["storagetype"], sc.attrib["expression"])
            if name in seen_types:
                self.assertEqual(seen_types[name], st, name)
            seen_types[name] = st

    def test_tunable_v19_rpm_axis_batch(self) -> None:
        root_dir = Path(__file__).resolve().parent.parent
        v18_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v18.xml"
        v19_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v19.xml"
        v19_rs_path = root_dir / "CALIBRATIONS" / "EL19A_SH7058_tunable_v19_reader_source.json"
        rom_bytes = (root_dir / "VERSA f501.bin").read_bytes()

        v18_text = v18_path.read_text(encoding="utf-8")
        v19_text = v19_path.read_text(encoding="utf-8")
        strict = rxml.validate_romraider_xml(
            v19_text, rom_size=1048576, require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(strict["valid"], strict["errors"])

        rs_bytes = v19_rs_path.read_bytes()
        audit = rxml.audit_romraider_xml(
            v19_text,
            rom_bytes=rom_bytes,
            reader_source=json.loads(rs_bytes.decode("utf-8")),
            reader_source_sha256=hashlib.sha256(rs_bytes).hexdigest(),
        )
        self.assertTrue(audit["valid"], audit["errors"])
        self.assertEqual(audit["summary"]["unavailable_count"], 0)
        self.assertEqual(audit["summary"]["error_count"], 0)
        self.assertEqual(audit["summary"]["table_count"], 356)
        self.assertEqual(audit["summary"]["axis_count"], 365)
        self.assertEqual(audit["summary"]["axis_non_monotonic_count"], 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("swapped", 0), 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("unresolved", 0), 0)
        self.assertEqual(audit["summary"]["orientation_counts"].get("consistent", 0), 139)
        warn_codes = [w["code"] for w in audit["warnings"]]
        self.assertNotIn("duplicate_axis_name", warn_codes)

        v18_rom = ET.fromstring(v18_text).find("./rom")
        v19_rom = ET.fromstring(v19_text).find("./rom")
        self.assertEqual(v19_rom.findtext("./romid/xmlid"), "EL19A_8CMCKRN5_SH7058_TUNABLE_V19")
        r18 = {t.attrib["storageaddress"]: t for t in v18_rom.findall("./table")}
        r19 = {t.attrib["storageaddress"]: t for t in v19_rom.findall("./table")}
        self.assertEqual(set(r18), set(r19))

        def axis_map(node):
            return {a.attrib.get("type"): a for a in node.findall("./table")}

        for addr, ax_addr in [
            ("0x0A652", "0x0E2A1"),
            ("0x0AC12", "0x0E2A1"),
            ("0x0AB62", "0x0F54E"),
            ("0x0AB72", "0x0F54E"),
            ("0x0F4C2", "0x0F49E"),
        ]:
            ax = axis_map(r19[addr])["Y Axis"]
            self.assertEqual(ax.attrib.get("storageaddress"), ax_addr, addr)
            self.assertEqual(ax.attrib.get("scaling"), "Axis_RPM_x50", addr)

        for addr, ax_addr in [("0x0F3D6", "0x0F3C6"), ("0x0F3DE", "0x0F3CE")]:
            ax = axis_map(r19[addr])["Y Axis"]
            self.assertEqual(ax.attrib.get("storageaddress"), ax_addr, addr)
            self.assertEqual(ax.attrib.get("scaling"), "Axis_RPM_x25", addr)

        self.assertEqual(axis_map(r19["0x0E840"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x12p5")
        self.assertEqual(axis_map(r19["0x0E4CC"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x25_Static")
        self.assertEqual(axis_map(r19["0x0E974"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x25_Static")
        self.assertEqual(axis_map(r19["0x0F082"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_x25_Static")
        self.assertEqual(axis_map(r19["0x108B4"])["Static Y Axis"].attrib.get("scaling"), "Axis_RPM_u16_shll8")

        changed_v19 = {
            "0x0A652", "0x0AB62", "0x0AB72", "0x0AC12", "0x0E4CC", "0x0E840",
            "0x0E974", "0x0F082", "0x0F3D6", "0x0F3DE", "0x0F4C2", "0x108B4",
        }
        for addr in r18:
            if addr not in changed_v19:
                t1, t2 = r18[addr].tail, r19[addr].tail
                r18[addr].tail = r19[addr].tail = None
                try:
                    self.assertEqual(ET.tostring(r18[addr]), ET.tostring(r19[addr]), addr)
                finally:
                    r18[addr].tail, r19[addr].tail = t1, t2

        seen_types = {}
        for sc in v19_rom.findall(".//table/scaling"):
            name = sc.attrib["name"]
            st = (sc.attrib["storagetype"], sc.attrib["expression"])
            if name in seen_types:
                self.assertEqual(seen_types[name], st, name)
            seen_types[name] = st


if __name__ == "__main__":
    unittest.main()
