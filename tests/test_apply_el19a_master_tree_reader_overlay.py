import hashlib
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.append(str(ROOT / "tools"))

from apply_el19a_master_tree_reader_overlay import apply_overlay


class MasterTreeReaderOverlayTests(unittest.TestCase):
    def setUp(self):
        self.rom = b"synthetic pinned EL19A ROM fixture"
        self.rom_sha = hashlib.sha256(self.rom).hexdigest()
        self.before_xml = """<?xml version="1.0"?>
<roms><rom>
  <table name="MapAdd" type="3D" storageaddress="0x01000" description="before add">
    <table name="Static X" type="Static X Axis" scaling="Raw_UWORD" storagetype="uint16" sizex="2"><data>0</data><data>1</data></table>
    <table name="Static Y" type="Static Y Axis" scaling="Raw_UWORD" storagetype="uint16" sizey="2"><data>0</data><data>1</data></table>
  </table>
  <table name="MapSwap" type="3D" storageaddress="0x01010" description="before swap">
    <table name="Axis Y" type="X Axis" storageaddress="0x02010" scaling="Raw_UBYTE" storagetype="uint8" sizex="2" />
    <table name="Axis X" type="Y Axis" storageaddress="0x02000" scaling="Raw_UBYTE" storagetype="uint8" sizey="2" />
  </table>
  <table name="Curve" type="2D" storageaddress="0x01020" description="before curve">
    <table name="Axis old" type="Y Axis" storageaddress="0x02020" scaling="Raw_UBYTE" storagetype="uint8" sizey="2" />
  </table>
</rom></roms>
"""
        self.overlay = {
            "schema": "el19a-master-tree-reader-axis-overlay-v1",
            "target_rom_sha256": self.rom_sha,
            "audit_scope": {"reference_table_count": 3},
            "patches": [
                {
                    "table_address": "0x01000",
                    "change_kind": "rom_axis_addresses_added",
                    "table_type": "3D",
                    "expected_before": {
                        "description": "before add",
                        "axis_children": [
                            {"attributes": {"name": "Static X", "type": "Static X Axis", "scaling": "Raw_UWORD", "storagetype": "uint16", "sizex": "2"}, "data": ["0", "1"]},
                            {"attributes": {"name": "Static Y", "type": "Static Y Axis", "scaling": "Raw_UWORD", "storagetype": "uint16", "sizey": "2"}, "data": ["0", "1"]},
                        ],
                    },
                    "desired_after": {
                        "description": "after add",
                        "axis_children": [
                            {"attributes": {"name": "X Axis Raw @ 0x02100", "type": "X Axis", "storageaddress": "0x02100", "scaling": "Raw_UWORD", "storagetype": "uint16", "sizex": "2"}, "data": []},
                            {"attributes": {"name": "Y Axis Raw @ 0x02110", "type": "Y Axis", "storageaddress": "0x02110", "scaling": "Raw_UWORD", "storagetype": "uint16", "sizey": "2"}, "data": []},
                        ],
                    },
                },
                {
                    "table_address": "0x01010",
                    "change_kind": "x_y_orientation_corrected",
                    "table_type": "3D",
                    "expected_before": {
                        "description": "before swap",
                        "axis_children": [
                            {"attributes": {"name": "Axis Y", "type": "X Axis", "storageaddress": "0x02010", "scaling": "Raw_UBYTE", "storagetype": "uint8", "sizex": "2"}, "data": []},
                            {"attributes": {"name": "Axis X", "type": "Y Axis", "storageaddress": "0x02000", "scaling": "Raw_UBYTE", "storagetype": "uint8", "sizey": "2"}, "data": []},
                        ],
                    },
                    "desired_after": {
                        "description": "after swap",
                        "axis_children": [
                            {"attributes": {"name": "Axis X", "type": "X Axis", "storageaddress": "0x02000", "scaling": "Raw_UBYTE", "storagetype": "uint8", "sizex": "2"}, "data": []},
                            {"attributes": {"name": "Axis Y", "type": "Y Axis", "storageaddress": "0x02010", "scaling": "Raw_UBYTE", "storagetype": "uint8", "sizey": "2"}, "data": []},
                        ],
                    },
                },
                {
                    "table_address": "0x01020",
                    "change_kind": "single_axis_address_corrected",
                    "table_type": "2D",
                    "expected_before": {
                        "description": "before curve",
                        "axis_children": [
                            {"attributes": {"name": "Axis old", "type": "Y Axis", "storageaddress": "0x02020", "scaling": "Raw_UBYTE", "storagetype": "uint8", "sizey": "2"}, "data": []},
                        ],
                    },
                    "desired_after": {
                        "description": "after curve",
                        "axis_children": [
                            {"attributes": {"name": "Axis new", "type": "Y Axis", "storageaddress": "0x02030", "scaling": "Raw_UBYTE", "storagetype": "uint8", "sizey": "2"}, "data": []},
                        ],
                    },
                },
            ],
        }

    def test_add_swap_and_curve_correction(self):
        output, report = apply_overlay(self.before_xml, self.overlay, self.rom)
        root = ET.fromstring(output)
        tables = {t.attrib["storageaddress"]: t for t in root.findall("./rom/table")}
        axes = lambda address: [a.attrib for a in tables[address].findall("./table")]
        self.assertEqual(axes("0x01000")[0]["storageaddress"], "0x02100")
        self.assertEqual(axes("0x01000")[1]["storageaddress"], "0x02110")
        self.assertEqual(axes("0x01010")[0]["storageaddress"], "0x02000")
        self.assertEqual(axes("0x01010")[1]["storageaddress"], "0x02010")
        self.assertEqual(axes("0x01020")[0]["storageaddress"], "0x02030")
        self.assertEqual(report["applied_count"], 3)
        self.assertEqual(report["already_applied_count"], 0)
        self.assertEqual(report["change_counts"]["rom_axis_addresses_added"], 1)
        self.assertEqual(report["change_counts"]["x_y_orientation_corrected"], 1)
        self.assertEqual(report["change_counts"]["single_axis_address_corrected"], 1)

    def test_replay_is_idempotent(self):
        first, _ = apply_overlay(self.before_xml, self.overlay, self.rom)
        second, report = apply_overlay(first, self.overlay, self.rom)
        self.assertEqual(first, second)
        self.assertEqual(report["applied_count"], 0)
        self.assertEqual(report["already_applied_count"], 3)

    def test_wrong_rom_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            apply_overlay(self.before_xml, self.overlay, b"different ROM")

    def test_stale_table_state_is_rejected(self):
        stale = self.before_xml.replace("before add", "different build")
        with self.assertRaisesRegex(ValueError, "Stale/conflicting"):
            apply_overlay(stale, self.overlay, self.rom)

    def test_wrong_table_count_is_rejected(self):
        overlay = dict(self.overlay)
        overlay["audit_scope"] = {"reference_table_count": 44}
        with self.assertRaisesRegex(ValueError, "table count changed"):
            apply_overlay(self.before_xml, overlay, self.rom)


if __name__ == "__main__":
    unittest.main()
