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
ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
BRIDGE = ROOT / "out/19be2a_bridge"
CATALOG = BRIDGE / "signature_catalog.json"
ENRICHED = BRIDGE / "EL19A_SH7058_tunable_v23_xdf_enriched.preview.xml"
BASELINE = ROOT / "out/v23_staging/xdf_bridge_baseline/EL19A_SH7058_tunable_v23.preview.xml"
ROM = ROOT / "VERSA f501.bin"
EL13A = ROOT / "EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin"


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
        self.assertEqual(hashlib.sha256(xdf_path.read_bytes()).hexdigest(), XDF_SHA256)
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
        other = EL13A.read_bytes()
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


if __name__ == "__main__":
    unittest.main()
