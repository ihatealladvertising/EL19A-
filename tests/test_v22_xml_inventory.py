from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.v22_xml_inventory import build_inventory


class V22InventoryTests(unittest.TestCase):
    def test_one_row_per_root_and_direct_axis_child(self):
        xml = """<?xml version="1.0"?>
<roms><rom>
  <table name="Root A" type="3D" storageaddress="0x01000" storagetype="uint8" sizex="2" sizey="2">
    <table name="X axis" type="X Axis" storageaddress="0x02000" storagetype="uint8" sizex="2" />
    <table name="Static Y" type="Static Y Axis" storagetype="uint16" sizey="2">
      <data>0 1</data>
    </table>
  </table>
</rom></roms>
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.xml"
            path.write_text(xml, encoding="utf-8")
            rows = build_inventory(path)

        self.assertEqual(len(rows), 3)
        self.assertEqual([r["role"] for r in rows], ["ROOT", "AXIS", "AXIS"])
        self.assertEqual(rows[1]["record_id"], "AXIS:0x01000:1")
        self.assertEqual(rows[1]["address_space"], "file_offset")
        self.assertEqual(rows[2]["address"], "")
        self.assertEqual(rows[2]["address_space"], "static_inline")
        self.assertEqual(rows[2]["root_address"], "0x01000")

    def test_duplicate_root_addresses_fail_closed(self):
        xml = """<roms><rom>
<table name="A" type="1D" storageaddress="0x01000" />
<table name="B" type="1D" storageaddress="0x01000" />
</rom></roms>"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "duplicate.xml"
            path.write_text(xml, encoding="utf-8")
            with self.assertRaises(ValueError):
                build_inventory(path)


if __name__ == "__main__":
    unittest.main()
