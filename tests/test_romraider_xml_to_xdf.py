#!/usr/bin/env python3
"""Tests for the RomRaider XML -> TunerPro XDF converter and workbench command."""
from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for candidate in (str(ROOT), str(ROOT / "lib" / "romtool"), str(ROOT / "tools")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from lib.romtool.romraider_xml_to_xdf import (  # noqa: E402
    build_xdf_text,
    convert_xml_to_xdf,
    evaluate_expression,
    parse_romraider_xml,
    to_xdf_equation,
)
from nissan_xdf import parse_xdf  # noqa: E402

CURATED_XML = ROOT / "CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml"
CURATED_XDF = ROOT / "CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf"
EL19A_ROM = ROOT / "VERSA f501.bin"

SYNTHETIC_XML = """<?xml version='1.0' encoding='utf-8'?>
<roms>
  <rom>
    <romid>
      <xmlid>TEST_XML</xmlid>
      <ecuid>TESTECU</ecuid>
      <make>Nissan</make>
      <memmodel>SH7058</memmodel>
      <filesize>1024kb</filesize>
      <notes>Synthetic test definition.</notes>
    </romid>
    <table name="Signed scalar (0x08438)" category="Main//Scalars" type="1D" scaling="Signed_x2" storageaddress="0x08438" storagetype="int8" endian="big" sizex="1" sizey="1">
      <scaling name="Signed_x2" units="units" expression="x*2" to_byte="x/2" format="0.0" fineincrement="2" coarseincrement="10" storagetype="int8" endian="big" />
      <description>Signed scalar description.</description>
    </table>
    <table name="Curve (0x08500)" category="Main//Curves" type="2D" scaling="Scale_x" storageaddress="0x08500" storagetype="uint16" endian="big" sizey="4">
      <scaling name="Scale_x" units="%" expression="x/256" to_byte="x*256" format="0.00" fineincrement="0.01" coarseincrement="1" storagetype="uint16" endian="big" />
      <table name="Axis" type="Static Y Axis" scaling="Axis_scale" storagetype="uint16" endian="big" sizey="4">
        <scaling name="Axis_scale" units="Celsius" expression="x*0.5-40" to_byte="(x+40)*2" format="0.0" fineincrement="0.5" coarseincrement="5" storagetype="uint16" endian="big" />
        <data>0</data><data>16</data><data>32</data><data>48</data>
      </table>
      <description>Curve description.</description>
    </table>
    <table name="Map (0x0A000)" category="Main//Maps" type="3D" scaling="Scale_pct" storageaddress="0x0A000" storagetype="uint8" endian="big" sizex="3" sizey="2">
      <scaling name="Scale_pct" units="%" expression="x*0.78125" to_byte="x/0.78125" format="0.0" fineincrement="0.78125" coarseincrement="7.8125" storagetype="uint8" endian="big" />
      <table name="X Axis" type="X Axis" scaling="Axis_rpm" storageaddress="0x0A100" storagetype="uint8" endian="big" sizex="3">
        <scaling name="Axis_rpm" units="RPM" expression="x*25" to_byte="x/25" format="0" fineincrement="25" coarseincrement="100" storagetype="uint8" endian="big" />
      </table>
      <table name="Y Axis" type="Static Y Axis" scaling="Axis_load" storagetype="uint8" endian="big" sizey="2">
        <scaling name="Axis_load" units="%" expression="x*0.78125" to_byte="x/0.78125" format="0.0" fineincrement="0.78125" coarseincrement="7.8125" storagetype="uint8" endian="big" />
        <data>32</data><data>96</data>
      </table>
      <description>Map description.</description>
    </table>
  </rom>
</roms>
"""


class ExpressionTests(unittest.TestCase):
    def test_equation_conversion_and_evaluation(self) -> None:
        self.assertEqual(to_xdf_equation("x*0.78125"), "X*0.78125")
        self.assertEqual(to_xdf_equation("x/256-50"), "X/256-50")
        self.assertEqual(to_xdf_equation("(x-400)/25"), "(X-400)/25")
        self.assertAlmostEqual(evaluate_expression("X*0.78125", 128), 100.0)
        self.assertAlmostEqual(evaluate_expression("X*0.5-40", 32), -24.0)
        self.assertAlmostEqual(evaluate_expression("X/4096", 2048), 0.5)

    def test_unsupported_expressions_rejected(self) -> None:
        for bad in ("sin(x)", "x**2", "2x", "x if x else 1", "x << 1", "", "x^2"):
            with self.assertRaises(ValueError, msg=bad):
                to_xdf_equation(bad)


class SyntheticConversionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self.tmp.name)
        self.xml_path = self.tmp_dir / "test.xml"
        self.xml_path.write_text(SYNTHETIC_XML, encoding="utf-8")
        self.out_path = self.tmp_dir / "test.xdf"
        self.summary = convert_xml_to_xdf(self.xml_path, self.out_path)
        self.parsed = parse_xdf(self.out_path)
        self.by_addr = {i.z.address: i for i in self.parsed["items"] if i.z is not None}

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_summary_counts(self) -> None:
        self.assertEqual(self.summary["items"], 3)
        self.assertEqual(self.summary["tables"], 2)
        self.assertEqual(self.summary["constants"], 1)
        self.assertEqual(self.summary["tables_2d"], 1)
        self.assertEqual(self.summary["tables_3d"], 1)
        self.assertEqual(self.summary["axes"], 3)
        self.assertEqual(self.summary["axes_address_backed"], 1)
        self.assertEqual(self.summary["axes_static"], 2)
        self.assertEqual(self.summary["categories"], 3)
        self.assertEqual(self.summary["xdf_format_version"], "1.60")

    def test_constants_and_tables_structure(self) -> None:
        scalar = self.by_addr[0x08438]
        self.assertEqual(scalar.kind, "constant")
        self.assertEqual(scalar.equation, "X*2")
        self.assertEqual(scalar.units, "units")
        self.assertEqual(scalar.decimalpl, 1)
        self.assertEqual(scalar.z.bits, 8)

        curve = self.by_addr[0x08500]
        self.assertEqual(curve.kind, "table")
        self.assertEqual((curve.z.rows, curve.z.cols, curve.z.bits), (1, 4, 16))
        self.assertEqual(curve.x_axis.labels, ("-40", "-32", "-24", "-16"))
        self.assertEqual(curve.y_axis.labels, ("0",))
        self.assertEqual(curve.z_axis.equation, "X/256")

        table = self.by_addr[0x0A000]
        self.assertEqual(table.kind, "table")
        self.assertEqual((table.z.rows, table.z.cols, table.z.bits), (2, 3, 8))
        self.assertIsNotNone(table.x_axis.embedded)
        self.assertEqual(table.x_axis.embedded.address, 0x0A100)
        self.assertEqual(table.x_axis.embedded.bits, 8)
        self.assertEqual(table.x_axis.embedded.rows, 1)
        self.assertEqual(table.x_axis.embedded.cols, 3)
        self.assertEqual(table.x_axis.embedded.major_stride_bits, 8)
        self.assertEqual(table.x_axis.equation, "X*25")
        self.assertEqual(table.y_axis.labels, ("25", "75"))
        self.assertEqual(table.z_axis.equation, "X*0.78125")

    def test_xdf_header_and_categorymem_are_tunerpro_conventions(self) -> None:
        root = ET.fromstring(self.out_path.read_text(encoding="utf-8").split("\n", 1)[1])
        self.assertEqual(root.tag, "XDFFORMAT")
        self.assertEqual(root.get("version"), "1.60")
        hdr = root.find("XDFHEADER")
        cats = {c.get("name"): c.get("index") for c in hdr.findall("CATEGORY")}
        self.assertEqual(sorted(cats), ["Main / Curves", "Main / Maps", "Main / Scalars"])
        # CATEGORYMEM category is the 1-based category number (TunerPro convention).
        table_titles = {
            t.find("title").text: t.find("CATEGORYMEM").get("category")
            for t in root.findall("XDFTABLE") + root.findall("XDFCONSTANT")
        }
        self.assertEqual(table_titles["Signed scalar (0x08438)"], str(int(cats["Main / Scalars"], 16) + 1))
        self.assertEqual(table_titles["Curve (0x08500)"], str(int(cats["Main / Curves"], 16) + 1))
        self.assertEqual(table_titles["Map (0x0A000)"], str(int(cats["Main / Maps"], 16) + 1))

    def test_signed_and_big_endian_flags(self) -> None:
        raw = self.out_path.read_text(encoding="utf-8")
        self.assertIn('mmedtypeflags="0x1"', raw)  # signed int8 scalar
        defaults = ET.fromstring(raw.split("\n", 1)[1]).find("XDFHEADER/DEFAULTS")
        self.assertEqual(defaults.get("lsbfirst"), "0")

    def test_rom_bounds_validation_rejects_out_of_range(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            convert_xml_to_xdf(self.xml_path, self.tmp_dir / "bad.xdf", rom_bytes=b"\x00" * 0x100)
        self.assertIn("ROM extent validation failed", str(ctx.exception))

    def test_build_text_is_deterministic(self) -> None:
        definition = parse_romraider_xml(SYNTHETIC_XML.encode("utf-8"))
        first = build_xdf_text(definition, source_name="test.xml", source_sha256="0" * 64)
        second = build_xdf_text(definition, source_name="test.xml", source_sha256="0" * 64)
        self.assertEqual(first, second)


class CuratedEl19aConversionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.tmp_dir = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_curated_xml_converts_and_matches_checked_in_xdf(self) -> None:
        if not CURATED_XML.is_file():
            self.skipTest("Curated V23 XML absent")
        out = self.tmp_dir / "EL19A_8CMCKRN5_curated_v23.xdf"
        rom = EL19A_ROM.read_bytes() if EL19A_ROM.is_file() else None
        summary = convert_xml_to_xdf(CURATED_XML, out, rom_bytes=rom)

        xml_root = ET.fromstring(CURATED_XML.read_bytes()).find("rom")
        xml_tables = xml_root.findall("table")
        types = Counter(t.get("type") for t in xml_tables)
        self.assertEqual(summary["items"], len(xml_tables))
        self.assertEqual(summary["tables"], types["2D"] + types["3D"])
        self.assertEqual(summary["constants"], types["1D"])
        self.assertEqual(summary["tables_2d"], types["2D"])
        self.assertEqual(summary["tables_3d"], types["3D"])
        if rom is not None:
            self.assertTrue(summary["rom"]["bounds_ok"])
            self.assertGreater(summary["rom"]["extents_checked"], len(xml_tables))

        parsed = parse_xdf(out)
        self.assertEqual(len(parsed["items"]), len(xml_tables))
        xdf_by_addr = {i.z.address: i for i in parsed["items"] if i.z is not None}
        self.assertEqual(len(xdf_by_addr), len(xml_tables))

        for t in xml_tables:
            addr = int(t.get("storageaddress"), 16)
            item = xdf_by_addr[addr]
            self.assertEqual(item.title, t.get("name"))
            self.assertIsNotNone(item.z)
            self.assertEqual(item.z.bits, 8 if t.get("storagetype") in ("uint8", "int8") else 16)
            scaling_el = t.find("scaling")
            expected_eq = to_xdf_equation(scaling_el.get("expression"))
            if t.get("type") == "1D":
                self.assertEqual(item.kind, "constant")
                self.assertEqual(item.equation, expected_eq)
            elif t.get("type") == "2D":
                self.assertEqual(item.kind, "table")
                self.assertEqual((item.z.rows, item.z.cols), (1, int(t.get("sizey"))))
                self.assertEqual(item.z_axis.equation, expected_eq)
            else:
                self.assertEqual(item.kind, "table")
                self.assertEqual(
                    (item.z.rows, item.z.cols),
                    (int(t.get("sizey")), int(t.get("sizex"))),
                )
                self.assertEqual(item.z_axis.equation, expected_eq)

        if CURATED_XDF.is_file():
            self.assertEqual(out.read_bytes(), CURATED_XDF.read_bytes())

    def test_workbench_cli_xml_to_xdf(self) -> None:
        import nissan_sh705x_workbench as wb

        with tempfile.TemporaryDirectory() as tmp:
            xml_path = Path(tmp) / "synthetic.xml"
            out_path = Path(tmp) / "synthetic.xdf"
            xml_path.write_text(SYNTHETIC_XML, encoding="utf-8")
            argv = [
                "nissan_sh705x_workbench.py", "xml-to-xdf",
                "--xml", str(xml_path), "--out", str(out_path), "--json",
            ]
            buf = io.StringIO()
            with mock.patch.object(sys, "argv", argv), redirect_stdout(buf):
                wb.main()
            res = json.loads(buf.getvalue())
            self.assertEqual(res["tables"], 2)
            self.assertEqual(res["constants"], 1)
            self.assertTrue(out_path.is_file())
            self.assertEqual(
                hashlib.sha256(out_path.read_bytes()).hexdigest(),
                res["output_sha256"],
            )


if __name__ == "__main__":
    unittest.main()
