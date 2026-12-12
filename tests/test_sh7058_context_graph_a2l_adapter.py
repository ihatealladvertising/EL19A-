#!/usr/bin/env python3
"""Focused tests for source-local V6 A2L donor graph and pairing boundaries."""
from __future__ import annotations

import unittest

from tools.sh7058_context_graph_a2l_adapter import (
    SCHEMA,
    build_source_local_graph,
)


SYNTHETIC_A2L = "\n".join([
    '/begin PROJECT P "Synthetic"',
    '/begin MODULE M "Synthetic module"',
    '/begin MOD_COMMON',
    '  BYTE_ORDER MSB_FIRST',
    '/end MOD_COMMON',
    '/begin COMPU_METHOD COMP_HALF "Half scaling" RAT_FUNC "%6.2f" "deg"',
    '  COEFFS 0 2 -10 0 0 1',
    '/end COMPU_METHOD',
    '/begin RECORD_LAYOUT REC_U16',
    '  FNC_VALUES 1 UWORD INDEX_INCR',
    '/end RECORD_LAYOUT',
    '/begin RECORD_LAYOUT REC_U16',
    '  FNC_VALUES 1 UWORD INDEX_INCR',
    '/end  RECORD_LAYOUT',
    '/begin CHARACTERISTIC mT_IGN_MAIN "Main ignition" CURVE 0x09000 REC_U16 0 COMP_HALF -20 60',
    '  /begin AXIS_DESCR STD_AXIS r_RPM COMP_HALF 4 0 8000',
    '    AXIS_PTS_REF aX_RPM',
    '  /end AXIS_DESCR',
    '/end CHARACTERISTIC',
    '/begin CHARACTERISTIC mT_IGN_ALIAS "Duplicate address" VALUE 0x09000 REC_U16 0 COMP_HALF -20 60',
    '/end CHARACTERISTIC',
    '/begin AXIS_PTS aX_RPM "Engine speed axis" 0x09100 r_RPM REC_U8 0 COMP_HALF 4 0 8000',
    '/end AXIS_PTS',
    '/begin MEASUREMENT r_RPM "Engine RPM" UWORD COMP_HALF 1 100 0 8000',
    '  ECU_ADDRESS 0xFFFF1234',
    '/end MEASUREMENT',
    '/begin FUNCTION f_ignition "Ignition function"',
    '  /begin DEF_CHARACTERISTIC',
    '    mT_IGN_MAIN',
    '  /end DEF_CHARACTERISTIC',
    '/end FUNCTION',
    '/end MODULE',
    '/end PROJECT',
])


class V6A2LSourceLocalAdapterTests(unittest.TestCase):
    def build(self):
        return build_source_local_graph(
            SYNTHETIC_A2L.encode("cp932"),
            "synthetic/v6.a2l",
            b":synthetic-hex:",
            "synthetic/v6.hex",
            verify_pins=False,
        )

    def test_schema_and_pairing_statuses_are_explicit(self):
        graph = self.build()
        self.assertEqual(graph["manifest"]["schema"], SCHEMA)
        self.assertEqual(graph["manifest"]["graph_scope"], "SOURCE_LOCAL_DONOR_A2L_ONLY")
        self.assertFalse(graph["manifest"]["stage4_graph_imported"])
        targets = graph["manifest"]["stage4_target_associations"]
        self.assertEqual(len(targets), 3)
        self.assertTrue(all(row["a2l_pairing_status"] == "UNPAIRED" for row in targets))
        self.assertEqual(graph["manifest"]["counts"]["stage4_target_associations_unpaired"], 3)

    def test_every_node_and_edge_remains_donor_not_target_proof(self):
        graph = self.build()
        self.assertTrue(all(n["evidence_class"] == "donor" and n["is_target_proof"] is False for n in graph["nodes"]))
        self.assertTrue(all(e["evidence_class"] == "donor" and e["is_target_proof"] is False for e in graph["edges"]))
        target_edges = [e for e in graph["edges"] if e["relation"] == "UNPAIRED_WITH"]
        self.assertEqual(len(target_edges), 3)
        self.assertTrue(all(e["pairing_status"] == "UNPAIRED" for e in target_edges))
        target_ids = {
            n["node_id"] for n in graph["nodes"] if n["node_type"] == "STAGE4_TARGET_IMAGE"
        }
        self.assertFalse(any(
            e["relation"] == "PAIRED_SOURCE_IMAGE" and e["target_id"] in target_ids
            for e in graph["edges"]
        ))

    def test_duplicate_symbol_addresses_remain_distinct(self):
        graph = self.build()
        symbols = [n for n in graph["nodes"] if n["node_type"] == "A2L_SYMBOL"]
        at_address = [n for n in symbols if n["symbol"].get("address") == 0x09000]
        self.assertEqual(len(at_address), 2)
        self.assertEqual({n["symbol"]["name"] for n in at_address}, {"mT_IGN_MAIN", "mT_IGN_ALIAS"})
        self.assertTrue(graph["manifest"]["duplicate_addresses"])

    def test_axis_and_function_relations_are_retained(self):
        graph = self.build()
        relations = {e["relation"] for e in graph["edges"]}
        self.assertIn("HAS_AXIS_DESCR", relations)
        self.assertIn("AXIS_PTS_REF", relations)
        self.assertIn("DEF_CHARACTERISTIC", relations)
        axis_refs = [e for e in graph["edges"] if e["relation"] == "AXIS_PTS_REF"]
        self.assertTrue(any(e["resolution_status"] == "RESOLVED" for e in axis_refs))

    def test_stable_ids_and_ordering_across_rebuilds(self):
        first = self.build()
        second = self.build()
        self.assertEqual([n["node_id"] for n in first["nodes"]], [n["node_id"] for n in second["nodes"]])
        self.assertEqual([e["edge_id"] for e in first["edges"]], [e["edge_id"] for e in second["edges"]])


    def test_duplicate_record_layout_declarations_are_preserved(self):
        graph = self.build()
        declarations = [
            n for n in graph["nodes"]
            if n["node_type"] == "RECORD_LAYOUT_DECLARATION"
        ]
        self.assertEqual(len(declarations), 2)
        self.assertEqual(
            graph["manifest"]["counts"]["record_layout_duplicate_declarations"],
            {"REC_U16": 2},
        )
        index_edges = [
            e for e in graph["edges"]
            if e["relation"] == "CANONICAL_PARSE_INDEX"
        ]
        self.assertEqual(len(index_edges), 2)
        self.assertTrue(all(
            e["resolution_status"] == "NAME_KEYED_INDEX_COLLAPSES_DUPLICATE_DECLARATIONS"
            for e in index_edges
        ))

    def test_source_pair_is_separate_from_target_associations(self):
        graph = self.build()
        source_pair = [e for e in graph["edges"] if e["relation"] == "PAIRED_SOURCE_IMAGE"]
        target_pairs = [e for e in graph["edges"] if e["relation"] == "UNPAIRED_WITH"]
        self.assertEqual(len(source_pair), 1)
        self.assertEqual(source_pair[0]["pairing_status"], "USER_CONFIRMED_AND_4_614_EXTENTS_PREVIOUSLY_VALIDATED")
        self.assertEqual(len(target_pairs), 3)
        self.assertTrue(all(e["pairing_status"] == "UNPAIRED" for e in target_pairs))


if __name__ == "__main__":
    unittest.main()
