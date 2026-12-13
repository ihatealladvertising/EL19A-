import gzip
import json
import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

from tools.em43a_cross_rom_consensus_enrichment import (
    build_consensus,
    add_consensus_flat_objects,
    extract_juke_symbol_raw,
    normalize_juke_axis_datatype,
    select_juke_l3_candidates,
    promote_juke_l3_objects,
)
from tools.em43a_m4r_first_definition_pass import sha


def donor_row(symbol="sym_map", description="Test map", formula="(raw*1-0)/128",
              unit="-", scale=0.0078125, offset=0.0, match="EXACT_RAW_PAYLOAD"):
    return {
        "target_address": "0x000010",
        "strong_donor_correlation": "True",
        "donor_symbol": symbol,
        "donor_description": description,
        "donor_dimensions": [2, 2],
        "donor_storage_type": "UBYTE",
        "data_match_class": match,
        "donor_conversion": json.dumps({
            "raw_to_physical_formula": formula,
            "unit": unit,
            "scale": scale,
            "offset": offset,
        }),
        "donor_axis_evidence": "[]",
    }


class ConsensusTests(unittest.TestCase):
    def test_two_independent_m4r_pairs_are_sufficient_without_juke_match(self):
        rows = build_consensus([donor_row()], [donor_row()], [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "L4_CROSS_ROM_CONSENSUS")
        self.assertEqual(rows[0]["l4_claims"][0]["symbol"], "sym_map")
        self.assertTrue(rows[0]["l4_claims"][0]["conversion_promotion"])
        self.assertEqual(
            rows[0]["l4_claims"][0]["juke_corroboration"],
            "NO_STRONG_JUKE_MATCH; NOT_A_CONTRADICTION",
        )



    def test_juke_different_symbol_is_not_attributed_as_l4_identity_support(self):
        m712 = donor_row("m4r_symbol")
        m746 = donor_row("m4r_symbol")
        juke = donor_row("unrelated_juke_symbol")
        juke["target_distinct_byte_values"] = 8
        rows = build_consensus([m712], [m746], [juke])
        claim = rows[0]["l4_claims"][0]
        self.assertEqual(claim["sources"], ["M4R-712", "M4R-746"])
        self.assertEqual(claim["juke_exact_symbols"], [])
        self.assertEqual(
            claim["juke_candidate_exact_other_symbols"],
            ["unrelated_juke_symbol"],
        )
        self.assertEqual(
            claim["juke_corroboration"],
            "OTHER_SYMBOL_EXACT_MATCH_NOT_IDENTITY",
        )
        self.assertFalse(claim["juke_conversion_agreement"])

    def test_juke_same_symbol_exact_match_is_recorded_as_secondary_corroboration(self):
        m712 = donor_row("shared_symbol")
        m746 = donor_row("shared_symbol")
        juke = donor_row("shared_symbol")
        juke["target_distinct_byte_values"] = 8
        rows = build_consensus([m712], [m746], [juke])
        claim = rows[0]["l4_claims"][0]
        self.assertEqual(claim["sources"], ["M4R-712", "M4R-746"])
        self.assertEqual(claim["juke_exact_symbols"], ["shared_symbol"])
        self.assertTrue(claim["juke_conversion_agreement"])
        self.assertEqual(
            claim["juke_corroboration"],
            "SAME_SYMBOL_EXACT_PAYLOAD_AND_CONVERSION",
        )

    def test_juke_exact_high_diversity_match_is_included_as_secondary_evidence(self):
        row = donor_row("juke_symbol")
        row["target_distinct_byte_values"] = 4
        row["strong_donor_correlation"] = True
        rows = build_consensus([], [], [row])
        self.assertEqual(rows[0]["juke_strong_symbols"], ["juke_symbol"])
        self.assertEqual(rows[0]["status"], "DONOR_CORRELATED")

    def test_juke_low_entropy_exact_match_is_not_strong_semantic_evidence(self):
        row = donor_row("flat_juke_symbol")
        row["target_distinct_byte_values"] = 1
        row["strong_donor_correlation"] = True
        rows = build_consensus([], [], [row])
        self.assertEqual(rows, [])

    def test_one_m4r_source_is_not_l4(self):
        rows = build_consensus([donor_row()], [], [])
        self.assertEqual(rows[0]["status"], "DONOR_CORRELATED")
        self.assertEqual(rows[0]["l4_claims"], [])

    def test_shape_only_match_is_not_l4(self):
        rows = build_consensus(
            [donor_row(match="PEARSON_GE_0_990")],
            [donor_row(match="PEARSON_GE_0_990")],
            [],
        )
        self.assertNotEqual(rows[0]["status"], "L4_CROSS_ROM_CONSENSUS")

    def test_conversion_disagreement_blocks_l4_conversion_identity(self):
        a = donor_row()
        b = donor_row(formula="(raw*1-0)/64", scale=0.015625)
        rows = build_consensus([a], [b], [])
        self.assertNotEqual(rows[0]["status"], "L4_CROSS_ROM_CONSENSUS")

    def test_multiple_shared_symbol_hypotheses_are_preserved(self):
        rows = build_consensus(
            [donor_row("sym_a"), donor_row("sym_b")],
            [donor_row("sym_a"), donor_row("sym_b")],
            [],
        )
        self.assertEqual(rows[0]["status"], "L4_CROSS_ROM_CONSENSUS")
        self.assertEqual(
            {x["symbol"] for x in rows[0]["l4_claims"]},
            {"sym_a", "sym_b"},
        )




    def test_juke_axis_datatype_hint_is_normalized_for_matching(self):
        symbol = {
            "record_kind": "AXIS_PTS",
            "record_layout": "REC_AXIS_UWORD",
            "datatype_hint": None,
        }
        self.assertEqual(
            normalize_juke_axis_datatype(symbol)["datatype_hint"],
            "UWORD",
        )

    def test_juke_axis_pts_datatype_is_recovered_from_axis_layout_name(self):
        image = bytearray([0xFF] * 256)
        image[0x20:0x24] = b"\x12\x34\x56\x78"
        symbol = {
            "address": 0x20,
            "address_hex": "0x00000020",
            "address_space": "rom_ea",
            "record_kind": "AXIS_PTS",
            "char_type": "AXIS_PTS",
            "record_layout": "REC_AXIS_UWORD",
            "max_points": 2,
            "compu_method": None,
        }
        result = extract_juke_symbol_raw(
            symbol, {}, bytes(image), "MSB_FIRST", {}
        )
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["raw_bytes_hex"], "12345678")
        self.assertEqual(result["raw_values"], [0x1234, 0x5678])

    def test_juke_zero_based_rom_address_is_rebased_for_shared_decoder(self):
        image = bytearray([0xFF] * 256)
        image[0x10:0x14] = b"\x11\x22\x33\x44"
        symbol = {
            "address": 0x10,
            "address_hex": "0x00000010",
            "address_space": "rom_ea",
            "record_kind": "CHARACTERISTIC",
            "char_type": "CURVE",
            "record_layout": "REC_UBYTE_C",
            "compu_method": None,
            "axes": [{"max_points": 4}],
        }
        result = extract_juke_symbol_raw(
            symbol,
            {"REC_UBYTE_C": {"fnc_datatype": "UBYTE"}},
            bytes(image),
            "MSB_FIRST",
            {},
        )
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["raw_bytes_hex"], "11223344")
        self.assertEqual(result["raw_values"], [17, 34, 51, 68])


    def test_juke_l3_requires_exact_payload_and_every_target_axis(self):
        row = donor_row("mMTEX1")
        row["target_distinct_byte_values"] = 8
        row["target_dimensions"] = [2, 2]
        row["donor_dimensions"] = [2, 2]
        row["donor_conversion"] = {"raw_to_physical_formula": "x*4", "unit": "degC", "scale": 4, "offset": 0}
        row["donor_axis_evidence"] = [
            {"axis_index": 0, "axis_pts_ref": "axis_x", "comparisons": [{
                "match_class": "EXACT_RAW_PAYLOAD", "target_axis_address": "0x40",
                "donor_axis_address": "0x140", "donor_axis_name": "axis_x",
                "donor_axis_desc": "rpm", "donor_axis_conversion": {"scale": 50, "offset": 0, "unit": "rpm"}
            }]},
            {"axis_index": 1, "axis_pts_ref": "axis_y", "comparisons": [{
                "match_class": "EXACT_RAW_PAYLOAD", "target_axis_address": "0x50",
                "donor_axis_address": "0x150", "donor_axis_name": "axis_y",
                "donor_axis_desc": "ms", "donor_axis_conversion": {"scale": 0.125, "offset": 0, "unit": "ms"}
            }]},
        ]
        selected, skipped = select_juke_l3_candidates([row], [])
        self.assertEqual(len(selected), 1)
        self.assertEqual(skipped, [])
        self.assertEqual(selected[0]["symbol"], "mMTEX1")
        self.assertEqual(len(selected[0]["axis_info"]), 2)


    def test_juke_l3_1d_exact_payload_can_remain_on_raw_index_axis(self):
        row = donor_row("mTSTNGTM")
        row["target_distinct_byte_values"] = 8
        row["target_dimensions"] = [16, 1]
        row["donor_dimensions"] = [16, 1]
        row["donor_axis_evidence"] = []
        selected, skipped = select_juke_l3_candidates([row], [])
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["axis_info"], [])
        self.assertEqual(selected[0]["axis_basis"], "NO_EXACT_AXIS_LINK_RAW_INDEX")
        self.assertEqual(skipped, [])

    def test_juke_l3_rejects_user_directed_semantic_exclusions(self):
        row = donor_row("mTTWN")
        row["target_distinct_byte_values"] = 8
        row["target_dimensions"] = [4]
        row["donor_dimensions"] = [4]
        row["donor_axis_evidence"] = [{
            "axis_index": 0, "axis_pts_ref": "axis_x", "comparisons": [{
                "match_class": "EXACT_RAW_PAYLOAD", "target_axis_address": "0x40",
                "donor_axis_address": "0x140", "donor_axis_name": "axis_x"
            }]
        }]
        selected, skipped = select_juke_l3_candidates([row], [])
        self.assertEqual(selected, [])
        self.assertEqual(skipped[0]["reason"], "USER_DIRECTED_SEMANTIC_TRANSFER_EXCLUSION")

    def test_juke_known_duplicate_symbols_promote_common_claim_without_variant_choice(self):
        names = ["mTBASP1_S", "mTBASPDL1", "mTSNWP1_S", "mTSNWPDL1"]
        rows = []
        for i, name in enumerate(names):
            row = donor_row(name, formula="(raw*0.125-0)/1", unit="%", scale=0.125)
            row["target_address"] = "0x0000FE32"
            row["target_distinct_byte_values"] = 8
            row["target_dimensions"] = [16, 1]
            row["donor_dimensions"] = [16, 1]
            row["donor_axis_evidence"] = [{
                "axis_index": 0, "axis_pts_ref": "axis_" + str(i), "comparisons": [{
                    "match_class": "EXACT_RAW_PAYLOAD", "target_axis_address": "0x105B0",
                    "donor_axis_address": "0x140", "donor_axis_name": ["mTPDLAP_S", "mTPDLAPBP"][i % 2],
                    "donor_axis_conversion": {"raw_to_physical_formula": "(raw*0.125-0)/1",
                                              "scale": 0.125, "offset": 0, "unit": "%"},
                }]
            }]
            rows.append(row)
        selected, skipped = select_juke_l3_candidates(rows, [])
        self.assertEqual(skipped, [])
        self.assertEqual(len(selected), 1)
        claim = selected[0]
        self.assertEqual(claim["claim_kind"], "COMMON_FAMILY_CLAIM")
        self.assertEqual(claim["display_name"], "Pedal characteristic table 1")
        self.assertEqual(set(claim["donor_symbols"]), set(names))
        self.assertIn("base/snow mode", claim["description"])
        self.assertEqual(claim["axis_info"][0]["target_axis_address"], "0x105B0")
        self.assertEqual(claim["axis_info"][0]["donor_axis_name"], "Pedal position axis")
        self.assertFalse(claim["is_target_proof"])

    def test_juke_unknown_multiple_symbol_hypotheses_remain_unresolved(self):
        a = donor_row("unknown_symbol_a")
        b = donor_row("unknown_symbol_b")
        for row in (a, b):
            row["target_distinct_byte_values"] = 8
            row["target_dimensions"] = [2, 2]
            row["donor_axis_evidence"] = [
                {"axis_index": 0, "axis_pts_ref": "x", "comparisons": [{"match_class": "EXACT_RAW_PAYLOAD", "target_axis_address": "0x40", "donor_axis_address": "0x140", "donor_axis_name": "x", "donor_axis_conversion": {"scale": 1, "offset": 0, "unit": "raw"}}]},
                {"axis_index": 1, "axis_pts_ref": "y", "comparisons": [{"match_class": "EXACT_RAW_PAYLOAD", "target_axis_address": "0x50", "donor_axis_address": "0x150", "donor_axis_name": "y", "donor_axis_conversion": {"scale": 1, "offset": 0, "unit": "raw"}}]},
            ]
        selected, skipped = select_juke_l3_candidates([a, b], [])
        self.assertEqual(selected, [])
        self.assertEqual(skipped[0]["reason"], "MULTIPLE_JUKE_SYMBOL_HYPOTHESES_UNRESOLVED")

    def test_juke_partial_claim_requires_conversion_agreement(self):
        a = donor_row("mTFDMAX_S", formula="(raw*1-32768)/1", unit="N", scale=1, offset=-32768)
        b = donor_row("mTTFDMAX", formula="(raw*1-32768)/1", unit="N", scale=1, offset=-32768)
        for row in (a, b):
            row["target_distinct_byte_values"] = 8
            row["target_dimensions"] = [16, 1]
            row["donor_dimensions"] = [16, 1]
            row["donor_axis_evidence"] = []
        b["donor_conversion"] = {"raw_to_physical_formula": "x", "unit": "raw", "scale": 1, "offset": 0}
        selected, skipped = select_juke_l3_candidates([a, b], [])
        self.assertEqual(selected, [])
        self.assertEqual(skipped[0]["reason"], "JUKE_COMMON_CLAIM_STRUCTURE_OR_CONVERSION_CONFLICT")

    def test_juke_l3_xml_promotion_applies_exact_axis_conversions(self):
        with tempfile.TemporaryDirectory() as td:
            xml_path = Path(td) / "base.xml"
            xml_path.write_text(
                '<roms><rom><romid><xmlid>RAW</xmlid></romid>'
                '<table name="RAW_0x10" type="1D" storageaddress="0x10" storagetype="uint8" sizex="2">'
                '<scaling name="raw" units="raw" expression="x" to_byte="x" storagetype="uint8"/>'
                '<table name="Axis X (raw)" type="X Axis" storageaddress="0x40" storagetype="uint8" sizex="2">'
                '<scaling name="raw" units="raw" expression="x" to_byte="x" storagetype="uint8"/>'
                '</table></table></rom></roms>',
                encoding="utf-8",
            )
            selected = [{
                "address": "0x10", "symbol": "mTMAXPTQ", "description": "Maximum torque base",
                "conversion_signature": ["x*2", "Nm", 2.0, 0.0], "conversion_promoted": True,
                "dimensions": [2], "axis_info": [{
                    "axis_index": 0, "target_axis_address": "0x40", "donor_axis_name": "mTN",
                    "donor_axis_desc": "rpm", "donor_axis_conversion": {"scale": 50, "offset": 0, "unit": "rpm"}
                }],
            }]
            promoted, skipped = promote_juke_l3_objects(xml_path, selected)
            self.assertEqual(len(promoted), 1)
            self.assertEqual(skipped, [])
            root = ET.parse(xml_path).getroot()
            table = root.find("rom/table")
            self.assertTrue(table.attrib["name"].startswith("[P] mTMAXPTQ"))
            self.assertEqual(table.find("scaling").attrib["units"], "Nm")
            axis = table.find("table")
            self.assertEqual(axis.attrib["name"], "mTN - rpm")
            self.assertEqual(axis.find("scaling").attrib["units"], "rpm")

    def test_m4r_common_delay_conversion_promotes_without_transition_subtype(self):
        rom = bytearray([0xFF] * 256)
        rom[0x10:0x30] = bytes([0x80]) * 32
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            xml_path = td / "base.xml"
            xml_path.write_text('<roms><rom><romid><xmlid>RAW</xmlid></romid></rom></roms>', encoding="utf-8")
            evidence_path = td / "evidence.jsonl.gz"
            evidence = {"candidate": {"base_hex": "0x000010"}, "verified_axis1": [], "verified_axis2": []}
            with gzip.open(evidence_path, "wt", encoding="utf-8") as f:
                f.write(json.dumps(evidence) + "\\n")
            cat = {"candidates": [{
                "base_hex": "0x000010",
                "geometry_variants": [{
                    "dim1": 16, "dim2": 1, "element_type": "uint16",
                    "element_width_bytes": 2, "byte_length": 32,
                    "payload_sha256": sha(bytes(rom[0x10:0x30])),
                }],
            }]}
            symbols = [
                "Ctp_agb_csm_drag_red_dly_cor",
                "Ctp_egb_dri_drag_red_dly_temp",
                "Ctp_egb_dri_neut_dly_temp",
            ]
            consensus = [{
                "target_address": "0x000010", "status": "L4_CROSS_ROM_CONSENSUS",
                "l4_claims": [{
                    "symbol": name, "description": name, "conversion_promotion": True,
                    "m4r_conversion_signature": ["(raw*1-0)/100", "s", 0.01, -0.0],
                } for name in symbols],
            }]
            added, skipped = add_consensus_flat_objects(xml_path, consensus, cat, evidence_path, bytes(rom))
            self.assertEqual(skipped, [])
            self.assertEqual(len(added), 1)
            self.assertEqual(added[0]["claim_kind"], "COMMON_CONVERSION_CLAIM")
            self.assertEqual(set(added[0]["donor_symbols"]), set(symbols))
            root = ET.parse(xml_path).getroot()
            table = root.find("rom/table")
            self.assertIn("transition subtype unresolved", table.attrib["name"])
            self.assertEqual(table.find("scaling").attrib["units"], "s")
            self.assertEqual(table.find("scaling").attrib["expression"], "(x*0.01)+(0)")
            self.assertFalse(added[0]["is_target_proof"])
            self.assertTrue(all(name in table.find("description").text for name in symbols))

    def test_m4r_common_delay_rejects_conversion_disagreement(self):
        rom = bytearray([0xFF] * 256)
        rom[0x10:0x30] = bytes([0x80]) * 32
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            xml_path = td / "base.xml"
            xml_path.write_text('<roms><rom><romid><xmlid>RAW</xmlid></romid></rom></roms>', encoding="utf-8")
            evidence_path = td / "evidence.jsonl.gz"
            with gzip.open(evidence_path, "wt", encoding="utf-8") as f:
                f.write(json.dumps({"candidate": {"base_hex": "0x000010"}, "verified_axis1": [], "verified_axis2": []}) + "\\n")
            cat = {"candidates": [{"base_hex": "0x000010", "geometry_variants": [{
                "dim1": 16, "dim2": 1, "element_type": "uint16", "element_width_bytes": 2,
                "byte_length": 32, "payload_sha256": sha(bytes(rom[0x10:0x30])),
            }]}]}
            symbols = ["Ctp_agb_csm_drag_red_dly_cor", "Ctp_egb_dri_drag_red_dly_temp", "Ctp_egb_dri_neut_dly_temp"]
            claims = [{"symbol": name, "conversion_promotion": True,
                       "m4r_conversion_signature": ["(raw*1-0)/100", "s", 0.01, 0.0]} for name in symbols]
            claims[-1]["m4r_conversion_signature"] = ["(raw*1-0)/10", "s", 0.1, 0.0]
            added, skipped = add_consensus_flat_objects(
                xml_path, [{"target_address": "0x000010", "status": "L4_CROSS_ROM_CONSENSUS", "l4_claims": claims}],
                cat, evidence_path, bytes(rom))
            self.assertEqual(added, [])
            self.assertEqual(skipped[0]["reason"], "MULTIPLE_SHARED_SYMBOL_HYPOTHESES")

    def test_unique_flat_l4_object_is_added_with_verified_raw_axes(self):
        rom = bytearray([0xFF] * 256)
        rom[0x10:0x14] = b"\x80\x80\x80\x80"
        rom[0x40:0x42] = b"\x01\x02"
        rom[0x50:0x52] = b"\x03\x04"
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            xml_path = td / "base.xml"
            xml_path.write_text(
                '<roms><rom><romid><xmlid>RAW</xmlid></romid></rom></roms>',
                encoding="utf-8",
            )
            evidence_path = td / "evidence.jsonl.gz"
            evidence = {
                "candidate": {"base_hex": "0x000010"},
                "verified_axis1": [{
                    "status": "OK", "count": 2, "address_hex": "0x000040", "dtype": "uint8"
                }],
                "verified_axis2": [{
                    "status": "OK", "count": 2, "address_hex": "0x000050", "dtype": "uint8"
                }],
            }
            with gzip.open(evidence_path, "wt", encoding="utf-8") as f:
                f.write(json.dumps(evidence) + "\n")
            cat = {"candidates": [{
                "base_hex": "0x000010",
                "geometry_variants": [{
                    "dim1": 2, "dim2": 2, "element_type": "uint8",
                    "element_width_bytes": 1, "payload_sha256": sha(bytes(rom[0x10:0x14])),
                }],
            }]}
            consensus = [{
                "target_address": "0x000010",
                "status": "L4_CROSS_ROM_CONSENSUS",
                "l4_claims": [{
                    "symbol": "sym_map", "description": "Flat test calibration",
                    "conversion_promotion": True,
                    "m4r_conversion_signature": ["(raw*1-0)/128", "-", 0.0078125, 0.0],
                }],
            }]
            added, skipped = add_consensus_flat_objects(
                xml_path, consensus, cat, evidence_path, bytes(rom)
            )
            self.assertEqual(len(added), 1)
            self.assertEqual(skipped, [])
            root = ET.parse(xml_path).getroot()
            r = root.find("rom")
            self.assertEqual(r.find("romid/xmlid").text, "EM43A_SH7058_CROSS_ROM_CONSENSUS_V1")
            table = next(x for x in r.findall("table") if x.attrib.get("storageaddress") == "0x000010")
            self.assertEqual(table.attrib["name"].split(" ")[1], "sym_map")
            axes = [x.attrib.get("storageaddress") for x in table.findall("table")]
            self.assertEqual(axes, ["0x000040", "0x000050"])

if __name__ == "__main__":
    unittest.main()
