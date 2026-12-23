#!/usr/bin/env python3
"""Tests for the 19BE2A.xdf -> EL19A V23 semantic bridge and simple ROM table finder."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "lib" / "romtool") not in sys.path:
    sys.path.insert(0, str(ROOT / "lib" / "romtool"))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import xml.etree.ElementTree as ET
from nissan_xdf import parse_xdf
import simple_rom_table_finder as finder

XDF_SHA256 = "dbcb2a03a949b65fb68aff3298fa8c57aa62efabf6fdef8d8625921bddf11b96"
XDF_SHA256_LF = "92b5e0abb4a6659381d431d05c3269f4266c5450801e166de721ee3167e7b40c"
ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
BRIDGE = ROOT / "out/19be2a_bridge"
CATALOG = BRIDGE / "signature_catalog.json"
ENRICHED = BRIDGE / "EL19A_SH7058_tunable_v23_xdf_enriched.preview.xml"
BASELINE = ROOT / "out/v23_staging/xdf_bridge_baseline/EL19A_SH7058_tunable_v23.preview.xml"
ROM = ROOT / "VERSA f501.bin"
EL13A = ROOT / "EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin"
EL13A_ZIP = ROOT / "EVIDENCE/mr18bin.zip!23710-EL13A-08-C11-MR18DE-CVT.bin"


def _structure(xml_path: Path) -> dict[tuple[str, str], tuple[str, ...]]:
    out: dict[tuple[str, str], tuple[str, ...]] = {}
    for t in ET.parse(xml_path).getroot().iter("table"):
        a = (t.get("storageaddress") or "").upper()
        if not a:
            continue
        out[(a, t.get("type", ""))] = (
            t.get("name", ""), t.get("sizex", ""), t.get("sizey", ""),
            t.get("storagetype", ""), t.get("scaling", ""),
        )
    return out


class XdfEl19aBridgeTests(unittest.TestCase):
    def test_xdf_pin_and_geometry(self) -> None:
        xdf_path = ROOT / "19BE2A.xdf"
        self.assertIn(hashlib.sha256(xdf_path.read_bytes()).hexdigest(), {XDF_SHA256, XDF_SHA256_LF})
        parsed = parse_xdf(xdf_path)
        self.assertEqual(len(parsed["items"]), 4358)
        kinds = {}
        for i in parsed["items"]:
            kinds[i.kind] = kinds.get(i.kind, 0) + 1
        self.assertEqual(kinds, {"table": 848, "constant": 3189, "flag": 321})
        # Refuted literal-address claims from prior Gemini analysis.
        addrs = {i.z.address for i in parsed["items"] if i.z is not None}
        for claimed in (0x9C2E, 0x0A552, 0x10F8A, 0x10AA4, 0xB012, 0x9B2E, 0x9DAE, 0xE678, 0xF3D6):
            self.assertNotIn(claimed, addrs)

    def test_enriched_xml_preserves_baseline_layout(self) -> None:
        self.assertEqual(hashlib.sha256(ROM.read_bytes()).hexdigest(), ROM_SHA256)
        if not BASELINE.is_file():
            self.skipTest("Optional V23 staging baseline XML absent in workspace snapshot")
        self.assertEqual(_structure(BASELINE), _structure(ENRICHED))
        crosswalk = json.loads((BRIDGE / "xdf_el19a_crosswalk.json").read_text(encoding="utf-8"))
        self.assertEqual(len(crosswalk["items"]), 4358)
        self.assertEqual(len(crosswalk["anchors"]), 7)
        for target_addr, ann in crosswalk["annotations"].items():
            self.assertFalse(ann["is_target_proof"])
            self.assertFalse(ann["semantic_equivalence_asserted"])
            self.assertNotEqual(ann["xdf_address"].lower(), target_addr.lower())
        # Confirmed scaling equivalence must be annotation-only on 0xA552.
        self.assertEqual(crosswalk["annotations"]["0xa552"]["tier"], "CONFIRMED_SCALING_EQUIVALENCE")
        self.assertEqual(crosswalk["annotations"]["0xb012"]["tier"], "CONFLICT_UNRESOLVED")

    def test_enriched_xml_passes_romraider_validator(self) -> None:
        import romraider_xml_export as rxml

        rom = ROM.read_bytes()
        v = rxml.validate_romraider_xml(
            ENRICHED.read_text(encoding="utf-8"), rom_size=len(rom),
            rom_bytes=rom, require_inline_scaling=True,
        )
        self.assertTrue(v["valid"])
        self.assertEqual(v["errors"], [])
        self.assertEqual(v["summary"]["table_count"], 378)
        self.assertEqual(v["summary"]["axis_count"], 385)
        self.assertEqual(v["summary"]["overlap_warning_count"], 1)  # pre-existing 0x10C28/0x10C32

    def test_catalog_and_finder_recover_target_bytes(self) -> None:
        rom = ROM.read_bytes()
        cat = json.loads(CATALOG.read_text(encoding="utf-8"))
        self.assertEqual(cat["source_rom_sha256"], ROM_SHA256)
        self.assertEqual(cat["count"], 378)
        res = finder.find_tables(rom, cat)
        self.assertGreater(res["by_class"].get("EXACT_PAYLOAD", 0), 200)
        cat_by_addr = {s["address"].upper(): s for s in cat["signatures"]}
        recovered = sum(1 for h in res["hits"]
                        if h["address"].upper() in cat_by_addr and h["match_class"] == "EXACT_PAYLOAD")
        self.assertEqual(recovered, 227)
        for hit in res["hits"][:40]:
            sig = cat_by_addr[hit["catalog_address"].upper()]
            a = int(hit["address"], 16)
            b = 1 if sig["bits"] == 8 else 2
            n = sig["rows"] * sig["cols"]
            raw = rom[a:a + n * b]
            self.assertEqual(hashlib.sha256(raw).hexdigest(), hit["payload_sha256"])
            self.assertFalse(hit["is_target_proof"])
            self.assertFalse(hit["semantic_equivalence_asserted"])
        for ax in res["axis_leads"]["candidates"][:40]:
            vals = ax["raw"]
            self.assertEqual(len(set(vals)), len(vals))
            self.assertLessEqual(len(set(vals[i + 1] - vals[i] for i in range(len(vals) - 1))), 2)

    def test_finder_does_not_copy_donor_bytes_on_other_rom(self) -> None:
        if EL13A.is_file():
            other = EL13A.read_bytes()
        else:
            from sh705x_rom_loader import load_any_rom
            other = load_any_rom(EL13A_ZIP)
        cat = json.loads(CATALOG.read_text(encoding="utf-8"))
        res = finder.find_tables(other, cat, discover_axis_leads=False)
        self.assertGreater(res["hit_count"], 50)
        for hit in res["hits"][:30]:
            sig = next(s for s in cat["signatures"] if s["address"].upper() == hit["catalog_address"].upper())
            a = int(hit["address"], 16)
            b = 1 if sig["bits"] == 8 else 2
            raw = other[a:a + sig["rows"] * sig["cols"] * b]
            self.assertEqual(hashlib.sha256(raw).hexdigest(), hit["payload_sha256"])
            self.assertFalse(hit["is_target_proof"])


CURATED_BASE = ROOT / "CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml"
CURATED_SHA256 = "aaf21889fad0d073f22d691a09e275b7d9435d678741dbab949fd6f4af2ba4f8"
CURATED_OUT = BRIDGE / "curated_base"
CURATED_ENRICHED = CURATED_OUT / "EL19A_8CMCKRN5_curated_v23_xdf_enriched.xml"
CURATED_CATALOG = CURATED_OUT / "signature_catalog.json"


class CuratedV23BaseBridgeTests(unittest.TestCase):
    def test_curated_base_pin_validator_and_v22_coverage(self) -> None:
        import romraider_xml_export as rxml

        b = CURATED_BASE.read_bytes()
        self.assertEqual(hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest(), CURATED_SHA256)
        self.assertEqual(b.count(b"\r\n"), 0)
        rom = ROM.read_bytes()
        self.assertEqual(hashlib.sha256(rom).hexdigest(), ROM_SHA256)
        v = rxml.validate_romraider_xml(
            b.decode("utf-8"), rom_size=len(rom),
            rom_bytes=rom, require_inline_scaling=True,
        )
        self.assertTrue(v["valid"])
        self.assertEqual(v["errors"], [])
        self.assertEqual(v["warnings"], [])
        self.assertEqual(v["summary"]["table_count"], 431)
        self.assertEqual(v["summary"]["axis_count"], 446)
        self.assertEqual(v["summary"]["overlap_warning_count"], 0)

        import csv
        with (ROOT / "EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv").open(encoding="utf-8") as fh:
            inv = list(csv.DictReader(fh, delimiter="\t"))
        v22_roots = {int(x["address"], 16) for x in inv if x["role"] == "ROOT"}
        v22_axes = {int(x["address"], 16) for x in inv if x["role"] == "AXIS" and x["address"]}
        all_addrs = {int(t.get("storageaddress"), 16) for t in ET.fromstring(b).iter("table") if t.get("storageaddress")}
        self.assertEqual(v22_roots - all_addrs, {0x10C32})  # overlapping duplicate intentionally excluded
        self.assertTrue(v22_axes <= all_addrs)  # 152/152 explicit/shared V22 axis addresses

    def test_curated_enriched_xml_parity_and_non_promotion(self) -> None:
        self.assertEqual(_structure(CURATED_BASE), _structure(CURATED_ENRICHED))
        crosswalk = json.loads((CURATED_OUT / "xdf_el19a_crosswalk.json").read_text(encoding="utf-8"))
        self.assertEqual(crosswalk["v23_base_sha256"], CURATED_SHA256)
        self.assertEqual(len(crosswalk["items"]), 4358)
        self.assertEqual(len(crosswalk["anchors"]), 7)
        self.assertEqual(crosswalk["annotations"]["0xa552"]["tier"], "CONFIRMED_SCALING_EQUIVALENCE")
        self.assertEqual(crosswalk["annotations"]["0xb012"]["tier"], "CONFLICT_UNRESOLVED")
        for ann in crosswalk["annotations"].values():
            self.assertFalse(ann["is_target_proof"])
            self.assertFalse(ann["semantic_equivalence_asserted"])

    def test_curated_catalog_and_finder_recover_target_bytes(self) -> None:
        rom = ROM.read_bytes()
        cat = json.loads(CURATED_CATALOG.read_text(encoding="utf-8"))
        self.assertEqual(cat["base_xml_sha256"], CURATED_SHA256)
        self.assertEqual(cat["count"], 431)
        self.assertEqual(cat["validation"]["bounds_errors"], 0)
        self.assertEqual(cat["validation"]["root_overlaps"], 0)
        res = finder.find_tables(rom, cat)
        self.assertEqual(res["by_class"], {"EXACT_PAYLOAD": 284, "AXIS_ANCHORED_NEAR": 23})
        self.assertEqual(res["axis_leads"]["count"], 346)
        cat_by_addr = {int(s["address"], 16): s for s in cat["signatures"]}
        exact_hits = [h for h in res["hits"] if h["match_class"] == "EXACT_PAYLOAD"]
        self.assertEqual(sum(1 for h in exact_hits if int(h["address"], 16) in cat_by_addr), 272)
        for h in exact_hits[:40]:
            sig = cat_by_addr[int(h["catalog_address"], 16)]
            a = int(h["address"], 16)
            b = 1 if sig["bits"] == 8 else 2
            raw = rom[a:a + sig["rows"] * sig["cols"] * b]
            self.assertEqual(hashlib.sha256(raw).hexdigest(), h["payload_sha256"])
            self.assertFalse(h["is_target_proof"])


if __name__ == "__main__":
    unittest.main()
