import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "tools"))

from build_curated_romraider_xml import build_curated_xml, norm_addr  # noqa: E402
from romraider_xml_export import audit_romraider_xml, validate_romraider_xml  # noqa: E402


class TestCuratedRomRaiderXml(unittest.TestCase):
    def test_build_and_validate_curated_xml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            manifest = build_curated_xml(ROOT_DIR, out_dir)
            xml_path = out_dir / "EL19A_8CMCKRN5_curated_v23.xml"
            self.assertTrue(xml_path.exists())
            xml_text = xml_path.read_text(encoding="utf-8")

            rom_bytes = (ROOT_DIR / "VERSA f501.bin").read_bytes()
            val = validate_romraider_xml(
                xml_text,
                rom_size=len(rom_bytes),
                rom_bytes=rom_bytes,
                require_complete_axes=True,
            )
            self.assertTrue(val["valid"], msg=f"Validation errors: {val['errors']}")
            self.assertEqual(val["errors"], [])
            self.assertEqual(val["warnings"], [])
            self.assertEqual(manifest["scaling_conflicts_remaining"], 0)
            self.assertGreaterEqual(manifest["total_tables"], 420)
            self.assertEqual(manifest["legacy_tables_added"], 49)

            root = ET.fromstring(xml_text)
            tables = root.findall("./rom/table")
            self.assertEqual(len(tables), manifest["total_tables"])

            by_addr = {}
            addr_scalings = defaultdict(set)
            for t in tables:
                cat = t.get("category") or ""
                self.assertTrue(
                    cat.startswith("Main//") or cat.startswith("Other//"),
                    msg=f"Category outside Main///Other//: {cat}",
                )
                sa = norm_addr(t.get("storageaddress"))
                if sa:
                    by_addr[sa] = t

            for node in root.findall(".//table"):
                sa = norm_addr(node.get("storageaddress"))
                if sa:
                    sc = node.find("./scaling")
                    self.assertIsNotNone(sc, msg=f"Missing inline scaling on {sa}")
                    addr_scalings[sa].add((sc.get("name"), sc.get("expression")))

            conflicts = {a: s for a, s in addr_scalings.items() if len(s) > 1}
            self.assertEqual(conflicts, {}, msg=f"Scaling conflicts found: {conflicts}")

            # Key semantic & Main/Other placement invariants
            self.assertTrue(by_addr["0x095d6"].get("category", "").startswith("Main//"))
            self.assertTrue(by_addr["0x095de"].get("category", "").startswith("Main//"))
            self.assertTrue(by_addr["0x095dc"].get("category", "").startswith("Other//Static"))
            self.assertTrue(by_addr["0x095e4"].get("category", "").startswith("Other//Static"))
            self.assertEqual(by_addr["0x095dc"].find("./scaling").get("name"), "Raw_UWORD")

            # Ignition raw UBYTE honesty (x-64 unproven)
            self.assertEqual(by_addr["0x09b2e"].find("./scaling").get("name"), "Raw_UBYTE")
            self.assertTrue(by_addr["0x09b2e"].get("category", "").startswith("Main//Ignition Timing"))

            # Reconciled QH0/TVO/0x0C0D6/0x10AA4 placement
            for qaddr in ("0x10eea", "0x1100a", "0x10f8a", "0x0f712", "0x12bde", "0x12cbe", "0x12c7e"):
                self.assertTrue(
                    by_addr[qaddr].get("category", "").startswith("Main//Electronic Throttle Control"),
                    msg=f"{qaddr} misplaced in {by_addr[qaddr].get('category')}",
                )
            self.assertTrue(by_addr["0x10aa4"].get("category", "").startswith("Main//Airflow & MAF"))
            self.assertTrue(by_addr["0x0c0d6"].get("category", "").startswith("Main//Torque & Corrections"))
            self.assertIn("mMRDRTQSP", by_addr["0x0c0d6"].get("name", ""))
            self.assertTrue(by_addr["0x0f2b2"].get("category", "").startswith("Other//Legacy Preserved"))
            self.assertIn("mTTNKAS", by_addr["0x0f2b2"].get("name", ""))

            audit = audit_romraider_xml(xml_text, rom_bytes=rom_bytes)
            self.assertEqual(audit["summary"]["error_count"], 0)
            self.assertEqual(audit["summary"]["known_bad_hit_count"], 0)
            self.assertEqual(audit["summary"]["axis_non_monotonic_count"], 0)


if __name__ == "__main__":
    unittest.main()
