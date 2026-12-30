#!/usr/bin/env python3
"""Synthetic regression tests for tools/romraider_ref_index.py (Milestone 3).

Uses strictly synthetic A2L, XML, ZIP, TSV, and SH-2 binary fixtures. Zero real ROMs.
"""

import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import romraider_ref_index as ridx
import sh705x_discovery_v2 as d2
from sh7058_cross_rom_scanner import build_scan_export, discover_helpers, extract_calls


def _synth_sh2_rom(table_bytes: bytes, *, table_addr: int = 0x09000, extra_byte: int = 0xAA) -> bytes:
    rom = bytearray([0xFF] * 0x24000)
    # Tag metadata
    hdr = b"1SYNTH00\x00\x00DATABASE\x00SH705822N"
    rom[0x08300 : 0x08300 + len(hdr)] = hdr
    # Sub-search stub @ 0x20800
    struct.pack_into(">2H", rom, 0x20800, 0x000C, 0x000B)
    # Pattern B 2D_AXIS helper @ 0x20000 (4 x uint16 + uint8 axis)
    for idx, w in enumerate([0x4F22, 0x2F46, 0x6053, 0x656C, 0xD702, 0x470B, 0xE403, 0x8560, 0x000B, 0x0009]):
        struct.pack_into(">H", rom, 0x20000 + idx * 2, w)
    struct.pack_into(">I", rom, 0x20014, 0x00020800)

    rom[table_addr : table_addr + len(table_bytes)] = table_bytes
    rom[0x09100:0x09104] = bytes((10, 20, 30, 40))
    rom[0x0A000] = extra_byte

    struct.pack_into(">H", rom, 0x21000, 0x4F22)
    struct.pack_into(">H", rom, 0x21004, 0xD404)  # r4 = table_addr (@0x21018)
    struct.pack_into(">H", rom, 0x21006, 0xD505)  # r5 = 0x09100 (@0x2101C)
    struct.pack_into(">H", rom, 0x2100C, 0xD706)  # r7 = 0x20000 (@0x21028)
    struct.pack_into(">H", rom, 0x21010, 0x470B)
    struct.pack_into(">H", rom, 0x21012, 0x0009)
    struct.pack_into(">H", rom, 0x21014, 0x000B)
    struct.pack_into(">I", rom, 0x21018, table_addr)
    struct.pack_into(">I", rom, 0x2101C, 0x00009100)
    struct.pack_into(">I", rom, 0x21028, 0x00020000)
    return bytes(rom)


class RelationalA2lAndTsvTests(unittest.TestCase):
    def test_a2l_relational_preserves_duplicates_compu_tab_and_links(self):
        a2l = "\n".join([
            '/begin COMPU_METHOD COMP_IGN "Ign deg" RAT_FUNC "%6.2f" "deg"',
            '  COEFFS 0 2 -20 0 0 1',
            '/end COMPU_METHOD',
            '/begin COMPU_METHOD COMP_FLAG "Gear enum" TAB_VERB "%s" ""',
            '  COMPU_TAB_REF VTAB_GEAR',
            '/end COMPU_METHOD',
            '/begin COMPU_VTAB VTAB_GEAR "Gear text" TAB_VERB 2',
            '  0 "Neutral"',
            '  1 "First"',
            '/end COMPU_VTAB',
            '/begin RECORD_LAYOUT REC_U16_MAP',
            '  FNC_VALUES 1 UWORD ROW_DIR DIRECT',
            '  AXIS_PTS_X 2 UBYTE INDEX_INCR DIRECT',
            '/end RECORD_LAYOUT',
            '/begin CHARACTERISTIC mT_IGN_MAIN "Main timing" CURVE 0x09000 REC_U16_MAP 0 COMP_IGN -20 60',
            '  /begin AXIS_DESCR STD_AXIS r_RPM COMP_IGN 4 0 8000',
            '    AXIS_PTS_REF aX_RPM',
            '  /end AXIS_DESCR',
            '/end CHARACTERISTIC',
            '/begin CHARACTERISTIC mT_IGN_ALIAS "Duplicate addr decl" CURVE 0x09000 REC_U16_MAP 0 COMP_FLAG 0 10',
            '  /begin AXIS_DESCR FIX_AXIS r_LOAD COMP_IGN 4 0 100',
            '    FIX_AXIS_PAR 0 4 4',
            '  /end AXIS_DESCR',
            '/end CHARACTERISTIC',
            '/begin AXIS_PTS aX_RPM "RPM axis" 0x09100 r_RPM REC_U16_MAP 0 COMP_IGN 4 0 8000',
            '/end AXIS_PTS',
            '/begin MEASUREMENT r_RPM "Engine RPM" UWORD COMP_IGN 1 1 0 8000',
            '  ECU_ADDRESS 0xFFFF2000',
            '/end MEASUREMENT',
            '/begin FUNCTION FN_IGN "Ignition control"',
            '  /begin DEF_CHARACTERISTIC mT_IGN_MAIN /end DEF_CHARACTERISTIC',
            '  /begin IN_MEASUREMENT r_RPM /end IN_MEASUREMENT',
            '/end FUNCTION',
            '/begin GROUP GRP_SPARK "Spark group"',
            '  /begin REF_CHARACTERISTIC mT_IGN_MAIN mT_IGN_ALIAS /end REF_CHARACTERISTIC',
            '/end GROUP',
        ]).encode("cp932")

        parsed = ridx.parse_a2l_bytes_relational(a2l, source_path="synth.a2l")
        # Both duplicate symbols at 0x09000 retained!
        at_9000 = [s for s in parsed["symbols"] if s["address"] == 0x09000]
        self.assertEqual([s["name"] for s in at_9000], ["mT_IGN_MAIN", "mT_IGN_ALIAS"])
        self.assertIn("0x09000", parsed["duplicate_addresses"])
        self.assertEqual(at_9000[0]["unit"], "deg")
        self.assertEqual(at_9000[0]["linear_formula"], "x*0.5+10")
        self.assertEqual(at_9000[0]["linear_scale"], 0.5)
        self.assertEqual(at_9000[0]["linear_offset"], 10.0)
        self.assertEqual(at_9000[0]["rat_func_physical_to_internal_formula"], "x*2-20")
        self.assertEqual(at_9000[0]["datatype_hint"], "UWORD")
        self.assertEqual(at_9000[0]["axes"][0]["axis_pts_ref"], "aX_RPM")
        self.assertEqual(at_9000[0]["functions"], ["FN_IGN"])
        self.assertEqual(at_9000[0]["groups"], ["GRP_SPARK"])
        self.assertEqual(at_9000[1]["compu_tab_ref"], "VTAB_GEAR")
        self.assertEqual(parsed["compu_tabs"]["VTAB_GEAR"]["entries"][1]["out"], "First")
        meas = [s for s in parsed["symbols"] if s["record_kind"] == "MEASUREMENT"][0]
        self.assertEqual(meas["address_space"], "ram_ea")
        self.assertEqual(meas["functions"], ["FN_IGN"])

    def test_load_wo70017_metadata_tsv(self):
        tsv = (
            "donor_rom\tdonor_a2l_or_xml\tsource_hash\tobject_name\tobject_kind\taddress\tstorage_type\trecord_layout\tdimensions\tbyte_extent\taxis_1_ref\taxis_1_type\taxis_1_conversion\taxis_1_units\taxis_1_limits\taxis_2_ref\taxis_2_type\taxis_2_conversion\taxis_2_units\taxis_2_limits\tvalue_conversion\tvalue_units\traw_formula\tfunction_group\tparse_status\tunresolved_fields\n"
            "V6\tdonor.a2l\tabc\tmONE\tMAP\t0x00009000\tUWORD\tREC\t4x1\t8\tFIX_AXIS\tFIX_AXIS\tC\tRPM\t0..3\t\t\t\t\t\tC2\tdeg\tCOEFFS 0 1 0 0 0 1\tFN1\tOK\t\n"
            "V6\tdonor.a2l\tabc\tmTWO\tMAP\t0x00009000\tUWORD\tREC\t4x1\t8\tFIX_AXIS\tFIX_AXIS\tC\tRPM\t0..3\t\t\t\t\t\tC2\tdeg\tCOEFFS 0 1 0 0 0 1\tFN2\tOK\t\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "meta.tsv"
            p.write_text(tsv, encoding="utf-8")
            rows = ridx.load_wo70017_metadata_tsv(p)
            self.assertEqual(len(rows), 2)
            self.assertEqual([r["name"] for r in rows], ["mONE", "mTWO"])
            self.assertFalse(rows[0]["is_target_proof"])


class XmlCorpusCodeTwinAndMatcherTests(unittest.TestCase):
    def test_xml_zip_directory_conflicts_and_malformed_tolerance(self):
        xml_good_a = """<?xml version="1.0"?>
        <roms><rom><romid><ecuid>1SYNTH00</ecuid><xmlid>DEF_A</xmlid></romid>
        <scaling name="DegS" units="deg" expression="x*0.5" storagetype="uint16" endian="big"/>
        <table name="Spark_A" type="2D" storageaddress="0x09000" storagetype="uint16" scaling="DegS" sizey="4">
          <table type="Y Axis" storageaddress="0x09100" sizey="4"/>
        </table></rom></roms>"""
        xml_good_b = """<?xml version="1.0"?>
        <roms><rom><romid><ecuid>1SYNTH01</ecuid><xmlid>DEF_B</xmlid></romid>
        <table name="Spark_B_Alt" type="2D" storageaddress="0x09000" storagetype="uint8" sizey="8">
          <table type="Static Y Axis" sizey="8"><data>0</data><data>10</data></table>
        </table></rom></roms>"""
        xml_broken = "<roms><rom><unclosed>"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            zpath = root / "defs.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("sub/a.xml", xml_good_a)
                zf.writestr("sub/broken.xml", xml_broken)
            dir_p = root / "extra_xmls"
            dir_p.mkdir()
            (dir_p / "b.xml").write_text(xml_good_b, encoding="utf-8")

            docs = ridx.collect_xml_documents([zpath, dir_p])
            self.assertEqual(len(docs), 3)
            statuses = {Path(d["archive_member"] or d["source_path"]).name: d["status"] for d in docs}
            self.assertEqual(statuses["a.xml"], "ok")
            self.assertEqual(statuses["b.xml"], "ok")
            self.assertEqual(statuses["broken.xml"], "parse_error")

    def test_code_twin_relocated_payload_and_conflict_matching(self):
        payload = struct.pack(">4H", 111, 222, 333, 444)
        target_rom = _synth_sh2_rom(payload, table_addr=0x09000, extra_byte=0x01)
        # Code twin has identical code section (>=0x20000) & moved calibration table at 0x0B000
        donor_rom = _synth_sh2_rom(payload, table_addr=0x0B000, extra_byte=0x02)
        # Keep donor code section identical to target code section? Actually changing table_addr changed one pool word in 0x21018!
        # Let's build an exact code twin too (identical code section, only calibration byte at 0x0A000 differs)
        twin_rom = _synth_sh2_rom(payload, table_addr=0x09000, extra_byte=0x99)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            donor_p = root / "donor_reloc.bin"
            twin_p = root / "donor_twin.bin"
            donor_p.write_bytes(donor_rom)
            twin_p.write_bytes(twin_rom)

            x1 = root / "d1.xml"
            x2 = root / "d2.xml"
            x1.write_text('<roms><rom><romid><ecuid>1SYNTH00</ecuid></romid><table name="Ign_Main" type="2D" storageaddress="0x09000" storagetype="uint16" sizey="4"/></rom></roms>', encoding="utf-8")
            x2.write_text('<roms><rom><romid><ecuid>1SYNTH02</ecuid></romid><table name="Ign_AltName" type="2D" storageaddress="0x09000" storagetype="uint8" sizey="8"/></rom></roms>', encoding="utf-8")

            a2l_p = root / "donor.a2l"
            a2l_p.write_text('/begin CHARACTERISTIC mIGN "Ign" CURVE 0x09000 R 0 C 0 10\n/end CHARACTERISTIC\n', encoding="utf-8")

            ref_idx = ridx.build_reference_index(
                a2l_paths=[a2l_p],
                xml_inputs=[x1, x2],
                rom_paths=[donor_p, twin_p],
            )

            # Scan target ROM via Milestone 2 pipeline
            t_helpers = discover_helpers(target_rom)
            t_calls = extract_calls(target_rom, t_helpers)
            t_scan = build_scan_export("target.bin", target_rom, t_helpers, t_calls)
            t_cat = d2.to_per_address_catalogue(t_scan)

            matches = ridx.match_target_against_index(t_cat, ref_idx, target_rom=target_rom)
            # Twin ROM matched on exact code-region hash!
            self.assertEqual(len(matches["code_twin_matches"]), 1)
            self.assertEqual(matches["code_twin_matches"][0]["source_path"], str(twin_p))
            self.assertFalse(matches["code_twin_matches"][0]["is_target_proof"])

            cand_hits = matches["candidates"]["0x09000"]
            # Payload matched both at relocated 0x0B000 (donor) and same addr 0x09000 (twin)
            hit_addrs = sorted({p["address"] for p in cand_hits["payload_hits"]})
            self.assertEqual(hit_addrs, [0x09000, 0x0B000])
            # XML name + geometry conflicts surfaced explicitly without choosing a winner
            conflict_kinds = {c["kind"] for c in cand_hits["conflicts"]}
            self.assertIn("xml_name_conflict", conflict_kinds)
            self.assertIn("xml_geometry_conflict", conflict_kinds)

            # CLI build + query + determinism check
            idx_json_a = root / "idx_a.json"
            idx_json_b = root / "idx_b.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc1 = ridx.main(["build", "--out", str(idx_json_a), "--a2l", str(a2l_p), "--xml", str(x1), "--rom", str(twin_p)])
                rc2 = ridx.main(["build", "--out", str(idx_json_b), "--a2l", str(a2l_p), "--xml", str(x1), "--rom", str(twin_p)])
            self.assertEqual((rc1, rc2), (0, 0))
            self.assertEqual(idx_json_a.read_text(encoding="utf-8"), idx_json_b.read_text(encoding="utf-8"))

            qbuf = io.StringIO()
            with contextlib.redirect_stdout(qbuf):
                rcq = ridx.main(["query", "--index", str(idx_json_a), "--addr", "0x09000", "--ecuid", "1SYNTH00"])
            self.assertEqual(rcq, 0)
            qres = json.loads(qbuf.getvalue())
            self.assertEqual(len(qres["xml_hits"]), 1)
            self.assertEqual(len(qres["a2l_hits"]), 1)
            self.assertEqual(len(qres["xml_doc_ids"]), 1)

    def test_xml_base_inheritance_templates_and_scalingbase(self):
        scaling_data_unclosed = (
            '<roms>\n'
            '<scalingbase name="DegBase" units="deg" expression="x*0.5" storagetype="uint16" endian="big"/>\n'
        )
        table_templates_raw = (
            '<scalingbase name="PctBase" units="%" expression="x*0.1" storagetype="uint8" endian="big"/>\n'
            '<rom><romid><xmlid>NISSAN_BASE</xmlid></romid>\n'
            '  <table name="Fuel Map" type="3D" category="Fuel" storagetype="uint8" sizex="8" sizey="8" scaling="PctBase">\n'
            '    <table type="X Axis" name="Load" storagetype="uint16" sizey="8"/>\n'
            '    <table type="Y Axis" name="RPM" storagetype="uint16" sizey="8"/>\n'
            '  </table>\n'
            '</rom>\n'
        )
        child_xml = (
            '<roms><rom base="NISSAN_BASE"><romid><xmlid>16Y300</xmlid><ecuid>16Y300</ecuid></romid>\n'
            '  <table name="Fuel Map" storageaddress="0x0B000">\n'
            '    <table type="X Axis" storageaddress="0x0E000"/>\n'
            '    <table type="Y Axis" storageaddress="0x0E020"/>\n'
            '  </table>\n'
            '</rom></roms>\n'
        )
        grandchild_xml = (
            '<roms><rom base="16Y300"><romid><xmlid>16Y301</xmlid><ecuid>16Y301</ecuid></romid>\n'
            '  <table name="Fuel Map" storageaddress="0x0B200"/>\n'
            '</rom></roms>\n'
        )
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "defs.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("ScalingData.xml", scaling_data_unclosed)
                zf.writestr("table_templates", table_templates_raw)
                zf.writestr("child.xml", child_xml)
                zf.writestr("grandchild.xml", grandchild_xml)

            idx = ridx.build_reference_index(xml_inputs=[zpath])
            b000 = idx["lookups"]["xml_by_addr"]["0x0B000"][0]
            self.assertEqual(b000["type"], "3D")
            self.assertEqual((b000["sizex"], b000["sizey"]), (8, 8))
            self.assertEqual(b000["storagetype"], "uint8")
            self.assertEqual(b000["scaling_units"], "%")
            self.assertEqual(b000["inherited_from"], ["NISSAN_BASE"])

            b200 = idx["lookups"]["xml_by_addr"]["0x0B200"][0]
            self.assertEqual((b200["sizex"], b200["sizey"]), (8, 8))
            self.assertEqual(b200["inherited_from"], ["16Y300", "NISSAN_BASE"])

    def test_ems3110_cross_arch_shape_bucket_isolated_from_sh705x_payloads(self):
        from sh705x_rom_loader import load_ems3110_cal_bytes

        # 4-point UWORD values [100, 200, 300, 400]: SH705x BE vs EMS3110 LE at 0xA0020100
        be_payload = struct.pack(">4H", 100, 200, 300, 400)
        le_payload = struct.pack("<4H", 100, 200, 300, 400)
        target_rom = _synth_sh2_rom(be_payload, table_addr=0x09000)

        # Build synthetic S3 S-record at 0xA0020100
        addr = 0xA0020100
        rec_body = bytes([4 + len(le_payload) + 1]) + struct.pack(">I", addr) + le_payload
        csum = (~sum(rec_body)) & 0xFF
        srec_line = "S3" + (rec_body + bytes([csum])).hex().upper()

        a2l_txt = "\n".join([
            '/begin MOD_COMMON "test" BYTE_ORDER MSB_LAST /end MOD_COMMON',
            '/begin COMPU_METHOD CM_DEG "deg" RAT_FUNC "%6.2f" "deg" COEFFS 0 1 0 0 0 1 /end COMPU_METHOD',
            '/begin RECORD_LAYOUT REC_U2 FNC_VALUES 1 UWORD COLUMN_DIR DIRECT /end RECORD_LAYOUT',
            '/begin CHARACTERISTIC mEMS_SPARK "Spark" CURVE 0xA0020100 REC_U2 0 CM_DEG 0 60',
            '  /begin AXIS_DESCR COM_AXIS n CM_DEG 4 0 8000 /end AXIS_DESCR',
            '/end CHARACTERISTIC',
        ]).encode("utf-8")

        raw_img, meta = load_ems3110_cal_bytes(srec_line.encode("ascii"))
        self.assertEqual(meta["format"], "srec")
        self.assertEqual(raw_img[0x20100:0x20108], le_payload)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a2l_p = root / "ems.a2l"
            s19_p = root / "ems.s19"
            a2l_p.write_bytes(a2l_txt)
            s19_p.write_text(srec_line + "\n", encoding="ascii")

            ref_idx = ridx.build_reference_index(ems3110_pairs=[(a2l_p, s19_p)])
            # Must NOT pollute SH705x payload_index or a2l_by_addr
            self.assertEqual(ref_idx["lookups"]["payload_index"], {})
            self.assertEqual(ref_idx["lookups"]["a2l_by_addr"], {})
            self.assertEqual(ref_idx["lookups"]["xml_payload_index"], {})
            self.assertEqual(ref_idx["xml_table_payload"]["records"], [])
            self.assertFalse(ref_idx["cross_arch_references"]["sh705x_compatible"])

            t_helpers = discover_helpers(target_rom)
            t_calls = extract_calls(target_rom, t_helpers)
            t_cat = d2.to_per_address_catalogue(build_scan_export("target.bin", target_rom, t_helpers, t_calls))
            matches = ridx.match_target_against_index(t_cat, ref_idx, target_rom=target_rom)

            cand = matches["candidates"]["0x09000"]
            self.assertEqual(cand["payload_hits"], [])
            self.assertEqual(len(cand["cross_arch_shape_hits"]), 1)
            hit = cand["cross_arch_shape_hits"][0]
            self.assertEqual(hit["name"], "mEMS_SPARK")
            self.assertEqual(hit["evidence_class"], "cross_arch_donor")
            self.assertFalse(hit["is_target_proof"])
            self.assertFalse(hit["sh705x_compatible"])


class Ems3110LoosePackageTests(unittest.TestCase):
    """WO70049 additions: isolated loose M4R states and decoded-format equivalence."""

    def _srec(self, payload: bytes) -> str:
        addr = 0xA0020100
        body = bytes([4 + len(payload) + 1]) + struct.pack(">I", addr) + payload
        csum = (~sum(body)) & 0xFF
        return "S3" + (body + bytes([csum])).hex().upper()

    def _ihex(self, payload: bytes) -> str:
        def line(addr: int, rt: int, data: bytes) -> str:
            body = bytes([len(data)]) + addr.to_bytes(2, "big") + bytes([rt]) + data
            csum = (-sum(body)) & 0xFF
            return ":" + (body + bytes([csum])).hex().upper()
        return "\n".join([
            line(0, 4, (0xA002).to_bytes(2, "big")),
            line(0x0100, 0, payload),
        ])

    def _a2l(self) -> bytes:
        return "\n".join([
            '/begin MOD_COMMON "test" BYTE_ORDER MSB_LAST /end MOD_COMMON',
            '/begin COMPU_METHOD CM_RAW "raw" RAT_FUNC "%6.2f" "" COEFFS 0 1 0 0 0 1 /end COMPU_METHOD',
            '/begin RECORD_LAYOUT REC_U2 FNC_VALUES 1 UWORD COLUMN_DIR DIRECT /end RECORD_LAYOUT',
            '/begin CHARACTERISTIC mLoose "Loose" CURVE 0xA0020100 REC_U2 0 CM_RAW 0 1000',
            '  /begin AXIS_DESCR COM_AXIS n CM_RAW 4 0 1000 /end AXIS_DESCR',
            '/end CHARACTERISTIC',
        ]).encode("utf-8")

    def test_three_states_isolated_and_equivalent_hex_collapsed(self):
        from sh705x_rom_loader import load_ems3110_cal_bytes

        payloads = [
            struct.pack("<4H", 100, 200, 300, 400),
            struct.pack("<4H", 400, 300, 200, 100),
            struct.pack("<4H", 10, 20, 200, 400),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a2l_p = root / "loose.a2l"
            a2l_p.write_bytes(self._a2l())
            s19_paths = []
            for i, payload in enumerate(payloads):
                p = root / f"state_{i}.s19"
                p.write_text(self._srec(payload) + "\n", encoding="ascii")
                s19_paths.append(p)
            hex_p = root / "state_0.hex"
            hex_p.write_text(self._ihex(payloads[0]) + "\n", encoding="ascii")

            ref_idx = ridx.build_reference_index(ems3110_pairs=[
                (a2l_p, s19_paths[0]),
                (a2l_p, s19_paths[1]),
                (a2l_p, s19_paths[2]),
                (a2l_p, hex_p),
            ])
            buckets = ref_idx["cross_arch_references"]["buckets"]
            self.assertEqual(len(buckets), 3)

            decoded_shas = []
            for bucket in buckets:
                self.assertEqual(bucket["evidence_class"], "cross_arch_donor")
                self.assertFalse(bucket["sh705x_compatible"])
                self.assertFalse(bucket["is_target_proof"])
                prov = bucket["source_provenance"]
                self.assertEqual(prov["a2l_source_sha256"], ridx._sha256_bytes(a2l_p.read_bytes()))
                self.assertTrue(prov["decoded_image_sha256"])
                self.assertIn(prov["decoded_format"], ("srec", "ihex"))
                decoded_shas.append(prov["decoded_image_sha256"])
            self.assertEqual(len(set(decoded_shas)), 3)

            baseline = next(b for b in buckets if b["source_provenance"]["cal_source_path"] == str(s19_paths[0]))
            expected_img, _meta = load_ems3110_cal_bytes(s19_paths[0].read_bytes())
            self.assertEqual(baseline["decoded_image_sha256"], ridx._sha256_bytes(expected_img))
            self.assertEqual(len(baseline["duplicate_source_refs"]), 1)
            self.assertEqual(baseline["duplicate_source_refs"][0]["cal_source_path"], str(hex_p))
            self.assertEqual(baseline["duplicate_source_refs"][0]["decoded_format"], "ihex")

            # No loose M4R representation may enter an SH705x payload/profile path.
            self.assertEqual(ref_idx["lookups"]["payload_index"], {})
            self.assertEqual(ref_idx["lookups"]["xml_payload_index"], {})
            self.assertEqual(ref_idx["sources"]["donor_roms"], [])


class XmlIdentityPayloadCrosswalkLayerTests(unittest.TestCase):
    """WO70049: exact ECUID->FID links and declared raw-byte extraction only."""

    def _xml_bytes(self, ecuid: str, tables: str, *, xmlid: str = "XML_TEST", base: str = "") -> bytes:
        base_attr = f' base="{base}"' if base else ""
        return (
            '<?xml version="1.0"?>\n'
            f'<roms><rom{base_attr}><romid><ecuid>{ecuid}</ecuid><xmlid>{xmlid}</xmlid></romid>\n'
            f'{tables}\n'
            '</rom></roms>\n'
        ).encode("utf-8")

    def _docs(self, paths, *, resolve: bool = False):
        paths = paths if isinstance(paths, (list, tuple)) else [paths]
        return ridx.collect_xml_documents(list(paths), resolve_inheritance=resolve)

    def _loader(self, mapping):
        normalized = {str(k): v for k, v in mapping.items()}
        return lambda path: normalized[str(path)]

    def test_exact_ecuid_fid_binding_preserves_every_decoded_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rom_a = root / "rom_a.bin"
            rom_b = root / "rom_b.bin"
            xml = root / "definition.xml"
            rom_a.write_bytes(_synth_sh2_rom(b"\x01\x02\x03\x04", extra_byte=0xAA))
            rom_b.write_bytes(_synth_sh2_rom(b"\x01\x02\x03\x04", extra_byte=0xBB))
            xml.write_bytes(self._xml_bytes(
                "1SYNTH00",
                '<table name="Exact U8" storageaddress="0x09000" storagetype="uint8" endian="big" sizex="4" sizey="1"/>',
            ))
            docs = self._docs(xml)
            sigs = [ridx.index_rom_signature(rom_a), ridx.index_rom_signature(rom_b)]
            self.assertEqual({s["fid"] for s in sigs}, {"1SYNTH00"})
            self.assertNotEqual(sigs[0]["decoded_rom_sha256"], sigs[1]["decoded_rom_sha256"])

            summary = ridx.bind_xml_documents_to_roms(docs, sigs)
            binding = docs[0]["xml_identity_binding"]
            self.assertEqual(summary["docs_linked_exact_fid"], 1)
            self.assertEqual(binding["status"], "LINKED_EXACT_FID")
            self.assertEqual(binding["match_basis"], "EXACT_XML_ECUID_EQUALS_DECODED_ROM_FID")
            self.assertEqual(binding["candidate_count"], 2)
            self.assertEqual({c["decoded_rom_sha256"] for c in binding["candidates"]},
                             {s["decoded_rom_sha256"] for s in sigs})
            self.assertTrue(all(c["fid"] == "1SYNTH00" for c in binding["candidates"]))

            records, extraction = ridx.extract_xml_table_payloads(
                docs,
                rom_loader=self._loader({rom_a: rom_a.read_bytes(), rom_b: rom_b.read_bytes()}),
            )
            self.assertEqual(len(records), 2)
            self.assertEqual(extraction["extraction_disposition_counts"].get("EXTRACTED"), 2)
            self.assertEqual({r["linked_decoded_rom_sha256"] for r in records},
                             {s["decoded_rom_sha256"] for s in sigs})
            self.assertTrue(all(r["payload_sha256"] and r["byte_length"] == 4 and r["payload_match_key"]
                                for r in records))

    def test_missing_or_prefix_ecuid_has_no_identity_or_address_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rom = root / "1SYNTH00.bin"
            xml = root / "1SYNTH00.xml"
            rom.write_bytes(_synth_sh2_rom(b"\x01\x02\x03\x04"))
            xml.write_bytes(self._xml_bytes(
                "1SYNTH0",
                '<table name="Prefix Only" storageaddress="0x09000" storagetype="uint8" sizex="4" sizey="1"/>',
            ))
            docs = self._docs(xml)
            summary = ridx.bind_xml_documents_to_roms(docs, [ridx.index_rom_signature(rom)])
            self.assertEqual(summary["docs_unlinked_xml_identity"], 1)
            self.assertEqual(docs[0]["xml_identity_binding"]["status"], "UNLINKED_XML_IDENTITY")
            self.assertEqual(docs[0]["xml_identity_binding"]["match_basis"], "NO_EXACT_DECODED_ROM_FID")
            records, extraction = ridx.extract_xml_table_payloads(docs, rom_loader=self._loader({rom: rom.read_bytes()}))
            self.assertEqual(extraction["extraction_disposition_counts"].get("UNLINKED_XML_IDENTITY"), 1)
            self.assertEqual(len(records), 1)
            self.assertFalse(records[0]["payload_sha256"])
            self.assertFalse(records[0]["payload_match_key"])

    def test_supported_widths_and_all_extraction_dispositions_are_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rom = root / "rom.bin"
            xml = root / "defs.xml"
            rom_bytes = _synth_sh2_rom(b"\x01\x02\x03\x04")
            rom.write_bytes(rom_bytes)
            xml.write_bytes(self._xml_bytes("1SYNTH00", "\n".join([
                '<table name="U8" storageaddress="0x09000" storagetype="uint8" endian="big" sizex="4" sizey="1"/>',
                '<table name="U16" storageaddress="0x09100" storagetype="uint16" endian="big" sizex="2" sizey="1"/>',
                '<table name="Blob" storageaddress="0x09200" storagetype="bloblist" sizex="2" sizey="1"/>',
                '<table name="ZeroDim" storageaddress="0x09300" storagetype="uint8" sizex="0" sizey="1"/>',
                '<table name="NoAddress" storagetype="uint8" sizex="4" sizey="1"/>',
                '<table name="OutOfBounds" storageaddress="0x23FF0" storagetype="uint8" sizex="32" sizey="1"/>',
            ])))
            docs = self._docs(xml)
            ridx.bind_xml_documents_to_roms(docs, [ridx.index_rom_signature(rom)])
            records, extraction = ridx.extract_xml_table_payloads(docs, rom_loader=self._loader({rom: rom_bytes}))
            by_name = {r["table_name"]: r for r in records}
            self.assertEqual(len(records), 6)
            counts = extraction["extraction_disposition_counts"]
            self.assertEqual(counts["EXTRACTED"], 2)
            self.assertEqual(counts["UNSUPPORTED_STORAGE_TYPE"], 1)
            self.assertEqual(counts["MISSING_GEOMETRY_OR_ADDRESS"], 2)
            self.assertEqual(counts["OUT_OF_BOUNDS"], 1)

            u8 = by_name["U8"]
            self.assertEqual(u8["payload_sha256"], ridx._sha256_bytes(b"\x01\x02\x03\x04"))
            self.assertEqual(u8["byte_length"], 4)
            self.assertEqual(u8["element_type"], "uint8")
            self.assertEqual(u8["byte_order"], "byte")
            u16 = by_name["U16"]
            self.assertEqual(u16["payload_sha256"], ridx._sha256_bytes(rom_bytes[0x09100:0x09104]))
            self.assertEqual(u16["byte_length"], 4)
            self.assertEqual(u16["element_width_bytes"], 2)
            self.assertEqual(u16["byte_order"], "big_endian")
            for name in ("Blob", "ZeroDim", "NoAddress", "OutOfBounds"):
                self.assertFalse(by_name[name]["payload_sha256"])
                self.assertFalse(by_name[name]["payload_match_key"])

    def test_inheritance_resolves_metadata_without_modifying_source_xml(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rom = root / "rom.bin"
            base = root / "base.xml"
            child = root / "child.xml"
            rom_bytes = _synth_sh2_rom(b"\x01\x02\x03\x04")
            rom.write_bytes(rom_bytes)
            base.write_bytes(self._xml_bytes(
                "BASEXML",
                '<table name="Inherited Map" storageaddress="0x09000" storagetype="uint16" endian="big" sizex="1" sizey="2"/>',
                xmlid="BASE",
            ))
            child.write_bytes(self._xml_bytes(
                "1SYNTH00",
                '<table name="Inherited Map" storageaddress="0x09000"/>',
                xmlid="CHILD",
                base="BASE",
            ))
            before = (base.read_bytes(), child.read_bytes())
            docs = self._docs([base, child], resolve=True)
            self.assertEqual((base.read_bytes(), child.read_bytes()), before)
            child_doc = next(d for d in docs if (d.get("romid") or {}).get("ecuid") == "1SYNTH00")
            inherited = child_doc["tables"][0]
            self.assertEqual(child_doc["inherited_from"], ["BASE"])
            self.assertEqual(inherited["storagetype"], "uint16")
            self.assertEqual(inherited["endian"], "big")
            self.assertEqual((inherited["sizex"], inherited["sizey"]), (1, 2))

            summary = ridx.bind_xml_documents_to_roms(docs, [ridx.index_rom_signature(rom)])
            self.assertEqual(summary["docs_linked_exact_fid"], 1)
            records, _ = ridx.extract_xml_table_payloads(docs, rom_loader=self._loader({rom: rom_bytes}))
            extracted = [r for r in records if r["extraction_disposition"] == "EXTRACTED"]
            self.assertEqual(len(extracted), 1)
            self.assertEqual(extracted[0]["xml_ecuid"], "1SYNTH00")
            self.assertEqual(extracted[0]["byte_length"], 4)
            self.assertEqual(extracted[0]["payload_sha256"], ridx._sha256_bytes(rom_bytes[0x09000:0x09004]))

    def test_build_reference_index_exposes_xml_payload_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rom = root / "rom.bin"
            xml = root / "defs.xml"
            rom.write_bytes(_synth_sh2_rom(b"\x01\x02\x03\x04"))
            xml.write_bytes(self._xml_bytes(
                "1SYNTH00",
                '<table name="Exact U8" storageaddress="0x09000" storagetype="uint8" endian="big" sizex="4" sizey="1"/>',
            ))
            ref = ridx.build_reference_index(xml_inputs=[xml], rom_paths=[rom])
            self.assertEqual(ref["index_schema_version"], "1.2.0")
            payload = ref["xml_table_payload"]
            self.assertEqual(payload["identity_binding"]["docs_linked_exact_fid"], 1)
            self.assertEqual(payload["extraction"]["extraction_disposition_counts"]["EXTRACTED"], 1)
            record = payload["records"][0]
            self.assertEqual(record["linked_fid"], "1SYNTH00")
            self.assertIn(record["payload_match_key"], ref["lookups"]["xml_payload_index"])
            self.assertIn("1SYNTH00", ref["lookups"]["xml_payload_by_ecuid"])

    def test_compact_reference_index_is_bounded_and_retains_payload_provenance(self):
        full = {
            "schema": "sh705x-ref-index-v1",
            "sources": {"a2l_files": [{"path": "a2l"}]},
            "xml": [{"doc_id": "xml:1"}],
            "wo70017_rows": [{"row": 1}],
            "xml_table_payload": {"records": [{"payload_match_key": "k"}]},
            "cross_arch_references": {"buckets": [{"source_id": "m4r_2"}]},
            "a2l": [{"name": "large-object", "objects": [{"name": f"obj{i}"} for i in range(100)]}],
            "lookups": {
                "code_hash_index": {"abc": [{"path": "rom"}]},
                "cross_arch_shape_index": {"sig": [1]},
                "a2l_by_addr": {"0x1": [{"name": "large"}]},
                "xml_by_addr": {"0x2": [{"doc_id": "xml:1"}]},
                "payload_index": {"k": [{"doc_id": "xml:1"}]},
            },
        }
        compact = ridx.compact_reference_index(full)
        self.assertNotIn("a2l", compact)
        self.assertEqual(set(compact["lookups"]), {"code_hash_index", "cross_arch_shape_index"})
        self.assertEqual(compact["omitted_lookup_counts"]["a2l_by_addr"], 1)
        self.assertEqual(compact["omitted_lookup_counts"]["payload_index"], 1)
        self.assertEqual(compact["xml_table_payload"], full["xml_table_payload"])
        self.assertEqual(compact["cross_arch_references"], full["cross_arch_references"])
        self.assertTrue(compact["compact_projection"]["omitted_full_a2l_objects"])
        self.assertLess(len(json.dumps(compact, sort_keys=True)), len(json.dumps(full, sort_keys=True)))

    def test_build_reference_index_supports_zip_member_rom_spec(self):
        payload = struct.pack(">4H", 111, 222, 333, 444)
        sh2_rom = _synth_sh2_rom(payload, table_addr=0x09000)
        pad_img = bytearray([0xFF] * 0x80000)
        hdr = b"1SYNTH00\x00\x00DATABASE\x00SH705822N"
        pad_img[0x08300 : 0x08300 + len(hdr)] = hdr
        pad_img[0x09000 : 0x0A000] = sh2_rom[0x09000 : 0x0A000]
        # Build a valid WinOLS SH705x container (trailing 512 KiB image with IVT + FID)
        struct.pack_into(">2I", pad_img, 0, 0x00000400, 0xFFFFB000)
        winols_hdr = b"\x0b\x00\x00\x00WinOLS File\x00\x2f\x01\x00\x00" + b"Nissan\x00SH705822N\x00" + (b"\x00" * 64)
        valid_ols = winols_hdr + bytes(pad_img)
        bigger_non_sh = winols_hdr + (b"\xAA\x55\x00\xFF" * (0x80000 // 4)) + (b"\x00" * 4096)

        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "mixed.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("valeo_other.ols", bigger_non_sh)
                zf.writestr("juke_sh705x.ols", valid_ols)

            spec = f"{zpath}!juke_sh705x.ols"
            ref = ridx.build_reference_index(rom_paths=[spec])
            donor_roms = ref["sources"]["donor_roms"]
            self.assertEqual(len(donor_roms), 1)
            self.assertEqual(donor_roms[0]["path"], spec)
            self.assertEqual(donor_roms[0]["fid"], "1SYNTH00")

    def test_parse_ems3110_pair_spec_preserves_windows_drive_letters(self):
        self.assertEqual(
            ridx.parse_ems3110_pair_spec(r"C:\tmp\ems.a2l:D:\tmp\ems.s19"),
            (r"C:\tmp\ems.a2l", r"D:\tmp\ems.s19"),
        )
        self.assertEqual(
            ridx.parse_ems3110_pair_spec(r"C:\tmp\ems.a2l:ems.s19"),
            (r"C:\tmp\ems.a2l", "ems.s19"),
        )
        self.assertEqual(
            ridx.parse_ems3110_pair_spec(r"ems.a2l:D:\tmp\ems.s19"),
            ("ems.a2l", r"D:\tmp\ems.s19"),
        )
        self.assertEqual(
            ridx.parse_ems3110_pair_spec(r"C:\tmp\ems.a2l"),
            (r"C:\tmp\ems.a2l", None),
        )
        self.assertEqual(
            ridx.parse_ems3110_pair_spec(r"C:\tmp\pack.zip!ems.a2l:D:\tmp\pack.zip!ems.s19"),
            (r"C:\tmp\pack.zip!ems.a2l", r"D:\tmp\pack.zip!ems.s19"),
        )
        self.assertEqual(
            ridx.parse_ems3110_pair_spec("/tmp/ems.a2l:/tmp/ems.s19"),
            ("/tmp/ems.a2l", "/tmp/ems.s19"),
        )


if __name__ == "__main__":
    unittest.main()
