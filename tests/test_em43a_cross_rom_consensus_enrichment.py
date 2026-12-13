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
