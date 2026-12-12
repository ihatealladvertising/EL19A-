import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import types

from sh705x_context_graph import (
    Graph,
    _add_a2l_sources,
    _add_catalogue_same_start_relations,
    _add_inherited_xml_metadata_leads,
    _add_qashqai_direct,
    _add_xml_sources,
    _attach_callsite_context,
    _matrix_context_rows,
    a2l_address_join_allowed,
    normalize_address,
    validate_graph,
    write_outputs,
)


class ContextGraphIdentityTests(unittest.TestCase):
    def test_stable_node_and_edge_ids(self):
        one = Graph()
        two = Graph()
        n1 = one.add_node("reader", ["rom-sha", 0x1234], pc=0x1234, path=["taken"])
        n2 = two.add_node("reader", ["rom-sha", 0x1234], pc=0x1234, path=["taken"])
        self.assertEqual(n1, n2)
        o1 = one.add_node("object", ["rom-sha", "0x1000"], address=0x1000)
        o2 = two.add_node("object", ["rom-sha", "0x1000"], address=0x1000)
        e1 = one.add_edge(n1, o1, "reads", status="VERIFIED", basis="exact R4")
        e2 = two.add_edge(n2, o2, "reads", status="VERIFIED", basis="exact R4")
        self.assertEqual(e1, e2)
        other_path = one.add_node("reader", ["rom-sha", 0x1234, "not-taken"], pc=0x1234, path=["not-taken"])
        self.assertNotEqual(n1, other_path)

    def test_address_normalization_only_uses_explicit_proof(self):
        raw = {
            "source_identity": {
                "container_format": "RAW_FILE",
                "container_sha256": "abc",
                "selected_member_sha256": "abc",
            },
            "decoded_image": {"sha256": "abc"},
            "address_maps": [
                {"from_space": "raw_input_file_offset", "to_space": "decoded_rom_offset",
                 "global_mapping": True, "status": "IDENTITY_PROVEN_RAW_BYTES_EQUAL_DECODED_IMAGE",
                 "start": 0, "end_exclusive": 0x100000, "basis": "raw identity"},
                {"from_space": "rom_ea", "to_space": "decoded_rom_offset",
                 "global_mapping": False, "status": "POINT_MAPPING_PROVEN", "points": [
                     {"rom_ea_candidate": 0x10000, "decoded_rom_offset": 0x2000, "basis": "explicit point"}
                 ]},
            ],
        }
        self.assertEqual(normalize_address(raw, "file_offset", 0x1234)["decoded_rom_offset"], 0x1234)
        self.assertEqual(normalize_address(raw, "rom_ea", 0x10000)["decoded_rom_offset"], 0x2000)
        self.assertIsNone(normalize_address(raw, "rom_ea", 0x10002)["decoded_rom_offset"])
        zip_layout = {
            "source_identity": {"container_format": "ZIP", "container_sha256": "container"},
            "decoded_image": {"sha256": "member"},
            "address_maps": [
                {"from_space": "archive_container_offset", "global_mapping": False,
                 "status": "UNRESOLVED_CONTAINER_TO_MEMBER_MAPPING", "points": []},
                {"from_space": "archive_member_offset", "global_mapping": True,
                 "status": "IDENTITY_PROVEN_MEMBER_BYTES_EQUAL_DECODED_IMAGE",
                 "start": 0, "end_exclusive": 0x100000},
            ],
        }
        self.assertIsNone(normalize_address(zip_layout, "archive_container_offset", 0x1200)["decoded_rom_offset"])
        self.assertEqual(normalize_address(zip_layout, "archive_member_offset", 0x1200)["decoded_rom_offset"], 0x1200)

    def test_same_start_catalogue_relation_preserves_distinct_objects(self):
        graph = Graph()
        helper = graph.add_node(
            "calibration_object_candidate", ["qsha", "helper-A"],
            decoded_rom_sha256="qsha", source_id="qashqai_helper_scan", candidate_id="helper-A",
            address_space="rom_ea", address=0x1200,
        )
        direct = graph.add_node(
            "calibration_object_candidate", ["qsha", "direct-B"],
            decoded_rom_sha256="qsha", source_id="qashqai_direct_reader_scan", candidate_id="direct-B",
            address_space="rom_ea_candidate", address=0x1200,
        )
        count = _add_catalogue_same_start_relations(
            graph, image_sha="qsha", source_id="qashqai_unified_address_index",
            catalogue={"unified_address_index": [{
                "address": "0x1200", "address_id": "same-start-1",
                "same_start_relation": "SAME_DECODED_IMAGE_START_DISTINCT_OBJECTS",
                "helper_candidate_ids": ["helper-A"], "direct_reader_candidate_ids": ["direct-B"],
            }]},
        )
        self.assertEqual(count, 1)
        self.assertIn(helper, graph.nodes)
        self.assertIn(direct, graph.nodes)
        edge = next(iter(graph.edges.values()))
        self.assertEqual(edge["relationship"], "same_start_distinct_evidence_records")
        self.assertFalse(edge["identity_asserted"])
        self.assertFalse(edge["merge_performed"])
        self.assertTrue(validate_graph(graph)["valid"])

    def test_multiple_direct_candidate_records_at_same_start_are_retained(self):
        graph = Graph()
        image_node = graph.add_node("decoded_rom_image", ["qsha"], decoded_rom_sha256="qsha")
        direct_doc = {
            "candidates": [
                {"candidate_id": "candidate-A", "object_base": 0x1200, "element_width_bytes": 2,
                 "address_space": "rom_ea_candidate", "extent_status": "NOT_PROVEN",
                 "discovery_class": "DIRECT_INDEXED_READ", "target_read_instruction_observed": True},
                {"candidate_id": "candidate-B", "object_base": 0x1200, "element_width_bytes": 2,
                 "address_space": "rom_ea_candidate", "extent_status": "NOT_PROVEN",
                 "discovery_class": "DIRECT_INDEXED_READ", "target_read_instruction_observed": True},
            ],
            "observations": [{
                "observation_id": "obs-1", "discovery_class": "DIRECT_INDEXED_READ",
                "object_base": 0x1200, "element_width_bytes": 2, "reader_pc": 0x2000,
                "effective_ea": 0x1204, "addressing_mode": "indexed", "resolution_status": "RESOLVED",
                "source_memory_event": {"instruction_pc": 0x2000, "width_bytes": 2, "access": "read",
                                         "memory_event_id": "mem-1", "index_register": "R0",
                                         "index_register_value_before_access": 4},
            }],
            "coverage": {"direct_rom_read_observation_count": 1},
        }
        reader_ids, index, coverage = _add_qashqai_direct(
            graph, image_node=image_node, image_sha="qsha", layout={"address_maps": []},
            direct_doc=direct_doc, source_id="qashqai_direct_reader_scan",
        )
        self.assertEqual(len(index[0x1200]), 2)
        self.assertEqual(len(reader_ids), 1)
        links = [e for e in graph.edges.values() if e["relationship"] == "reads_candidate_object"]
        self.assertEqual(len(links), 2)
        self.assertTrue(all(e["candidate_identity_preserved"] for e in links))
        self.assertEqual(coverage["candidate_objects_linked"], 2)

    def test_query_source_join_is_exact_and_axis_role_specific(self):
        callsite = {
            "consumer_map": "0x0A452", "call_pc": "0xAEE4C",
            "axis1_pointer_R5_Y": "0x0F576", "axis2_pointer_R6_X": "0x0F57E",
            "query1_R7": "U8[FFFF85A4]", "query2_stack": "U8[FFFF84BA]",
            "selector_or_gate": "caller gate retained", "first_result_or_sink": "FFFF130B staging",
        }
        domains = [
            {"map_address": "0x0A452", "call_pc": "0xAEE4C", "axis_rom_address": "0x0F576",
             "dimension": "Y", "query_ram": "U8[FFFF85A4]", "status": "AXIS_DOMAIN_SUPPORTED_WITH_SNAPSHOT_LIMITS",
             "query_producer_or_domain": "RPM floor-bin x400"},
            {"map_address": "0x0A452", "call_pc": "0xAEE4C", "axis_rom_address": "0x0F57E",
             "dimension": "X", "query_ram": "U8[FFFF84BA]", "status": "NTC_QUERY_DOMAIN_TARGET_ARITHMETIC",
             "query_producer_or_domain": "AN27 NTC raw-minus-50; sensor wiring unresolved"},
            # Same RAM byte on the wrong axis is not a permissible join.
            {"map_address": "0x0A452", "call_pc": "0xAEE4C", "axis_rom_address": "0x0F57E",
             "dimension": "X", "query_ram": "U8[FFFF85A4]", "status": "AXIS_DOMAIN_SUPPORTED_WRONG_ROLE",
             "query_producer_or_domain": "wrong-axis decoy"},
        ]
        context = _matrix_context_rows([callsite], domains)[(0x0A452, 0xAEE4C)]
        graph = Graph()
        image = graph.add_node("decoded_rom_image", ["sha"], decoded_rom_sha256="sha")
        reader = graph.add_node("helper_call_reader", ["sha", "reader"], decoded_rom_sha256="sha")
        obj = graph.add_node("calibration_object_candidate", ["sha", "object"], decoded_rom_sha256="sha")
        added = _attach_callsite_context(graph, reader, obj, context, "wo90232_callsite_context", image, 0xAEE4C)
        queries = [n for n in graph.nodes.values() if n["node_type"] == "runtime_query_source"]
        self.assertEqual(added, {
            "query_source_count": 2,
            "query_link_count": 2,
            "branch_link_count": 1,
            "consumer_link_count": 1,
            "unresolved_consumer_boundary_count": 0,
        })  # typed counts; query links do not include gates/consumers
        self.assertEqual(len(queries), 2)
        by_role = {n["query_register_role"]: n for n in queries}
        self.assertEqual(by_role["query1_R7"]["matched_axis_domains"][0]["role"], "axis1_pointer_R5_Y")
        self.assertEqual(by_role["query2_stack"]["matched_axis_domains"][0]["role"], "axis2_pointer_R6_X")
        self.assertEqual(by_role["query1_R7"]["query_domain_statuses"], ["AXIS_DOMAIN_SUPPORTED_WITH_SNAPSHOT_LIMITS"])
        self.assertEqual(by_role["query2_stack"]["query_domain_statuses"], ["NTC_QUERY_DOMAIN_TARGET_ARITHMETIC"])
        self.assertIn("wo90260_fff85a4_query_trace", by_role["query1_R7"]["supporting_source_ids"])
        self.assertIn("wo90248_fff84ba_query_trace", by_role["query2_stack"]["supporting_source_ids"])

    def test_no_consumer_claim_becomes_explicit_unresolved_boundary(self):
        callsite = {
            "consumer_map": "0x0A272", "call_pc": "0x37CEA",
            "axis1_pointer_R5_Y": "0x0E006", "axis2_pointer_R6_X": "0x0E002",
            "query1_R7": "U16[FFFF85DA]", "query2_stack": "U8[FFFF84A4]",
            "first_result_or_sink": "NONE FOUND in the bounded callsite trace: result is staged only; no arithmetic consumer is established.",
            "evidence_source_ids": "wo70079_map_consumer_trace;wo70079_map_reader_query_register",
        }
        domains = [
            {"map_address": "0x0A272", "call_pc": "0x37CEA", "axis_rom_address": "0x0E006",
             "dimension": "Y", "role": "axis1_pointer_R5_Y", "query_ram": "U16[FFFF85DA]", "status": "RAW_QUERY_SOURCE_UNITS_UNRESOLVED"},
            {"map_address": "0x0A272", "call_pc": "0x37CEA", "axis_rom_address": "0x0E002",
             "dimension": "X", "role": "axis2_pointer_R6_X", "query_ram": "U8[FFFF84A4]", "status": "RAW_QUERY_SOURCE_UNITS_UNRESOLVED"},
        ]
        context = _matrix_context_rows([callsite], domains)[(0x0A272, 0x37CEA)]
        graph = Graph()
        image = graph.add_node("decoded_rom_image", ["sha2"], decoded_rom_sha256="sha2")
        reader = graph.add_node("helper_call_reader", ["sha2", "reader2"], decoded_rom_sha256="sha2")
        obj = graph.add_node("calibration_object_candidate", ["sha2", "object2"], decoded_rom_sha256="sha2")
        added = _attach_callsite_context(graph, reader, obj, context, "stage4_derived_callsite_matrix", image, 0x37CEA)
        self.assertEqual(added["query_link_count"], 2)
        self.assertEqual(added["consumer_link_count"], 0)
        self.assertEqual(added["unresolved_consumer_boundary_count"], 1)
        self.assertFalse(any(n["node_type"] == "result_or_first_consumer" for n in graph.nodes.values()))
        self.assertTrue(any(n["node_type"] == "unresolved_reader_boundary" for n in graph.nodes.values()))

    def test_a2l_duplicate_address_group_preserves_every_symbol(self):
        fake = types.ModuleType("romraider_ref_index")
        fake.parse_a2l_bytes_relational = lambda raw, source_path: {
            "byte_order": "BIG_ENDIAN", "processor_identity": "SH7058",
            "compu_methods": {}, "compu_tabs": {}, "record_layouts": {},
            "functions": {}, "groups": {},
            "symbols": [
                {"symbol_id": "a2l:CHARACTERISTIC:1:MAP_A", "record_kind": "CHARACTERISTIC", "name": "MAP_A", "address": 0x1000, "address_hex": "0x01000", "address_space": "rom_ea", "axes": [], "functions": [], "groups": [], "function_list": [], "evidence_class": "donor", "is_target_proof": False},
                {"symbol_id": "a2l:AXIS_PTS:2:AXIS_A", "record_kind": "AXIS_PTS", "name": "AXIS_A", "address": 0x1000, "address_hex": "0x01000", "address_space": "rom_ea", "axes": [], "functions": [], "groups": [], "function_list": [], "evidence_class": "donor", "is_target_proof": False},
            ],
            "duplicate_addresses": {"0x01000": ["a2l:CHARACTERISTIC:1:MAP_A", "a2l:AXIS_PTS:2:AXIS_A"]},
        }
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "donor.a2l"
            path.write_bytes(b"synthetic A2L placeholder")
            graph = Graph()
            source_by_id = {}
            with patch.dict("sys.modules", {"romraider_ref_index": fake}):
                summary = _add_a2l_sources(graph, [str(path)], {}, {}, source_by_id, "UNPAIRED", None)
        self.assertEqual(summary["symbol_count"], 2)
        groups = [n for n in graph.nodes.values() if n["node_type"] == "donor_a2l_duplicate_address"]
        self.assertEqual(len(groups), 1)
        links = [e for e in graph.edges.values() if e["relationship"] == "groups_duplicate_address_symbol"]
        self.assertEqual(len(links), 2)
        self.assertEqual(summary["attached_candidate_count"], 0)
        self.assertTrue(all(not n.get("is_target_proof", False) for n in graph.nodes.values() if n["node_type"].startswith("donor_")))

    def test_inherited_xml_metadata_leads_remain_source_local_and_unpaired(self):
        lead = [{
            "evidence_class": "DONOR_XML_METADATA_LEAD_ONLY",
            "archive": "NissanDefinitions-master.zip",
            "member": "Nissan Definitions/Sentra/4ME6B.xml",
            "member_sha256": "child-sha",
            "rom_code": "4ME6B",
            "table_count": 0,
            "base_reference_metadata": [{
                "member": "Nissan Definitions/A2L.xml",
                "sha256": "base-sha",
                "byte_length": 138148,
                "root_tag": "A2L",
                "root_attributes": {},
                "element_tag_counts": {"scaling": 219},
                "table_count": 2,
                "storageaddress_table_count": 0,
                "tables": [
                    {"name": "MAP_A", "category": "map", "type": "2D", "storage_type": "UBYTE", "size_x": 8, "size_y": 8, "has_storageaddress": False, "axis_children": [{"name": "AX_X", "type": "COM_AXIS", "address": None}]},
                    {"name": "CURVE_A", "category": "curve", "type": "1D", "storage_type": "UWORD", "size_x": 16, "size_y": 1, "has_storageaddress": False, "axis_children": []},
                ],
            }],
        }]
        second_lead = dict(lead[0])
        second_lead["archive"] = "NissanDefinitions-2.zip"
        second_lead["member"] = "Nissan Definitions/Other/4ME6B.xml"
        second_lead["member_sha256"] = "child-sha-2"
        lead.append(second_lead)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "donor_leads.json"
            import json
            path.write_text(json.dumps(lead), encoding="utf-8")
            graph = Graph()
            summary = _add_inherited_xml_metadata_leads(graph, str(path), {})
        self.assertEqual(summary["lead_record_count"], 2)
        self.assertEqual(summary["distinct_base_member_count"], 1)
        self.assertEqual(summary["inherited_table_metadata_count"], 2)
        self.assertEqual(summary["inherited_axis_metadata_count"], 1)
        self.assertEqual(summary["base_scaling_tag_count_metadata_only"], 219)
        self.assertEqual(summary["storageaddress_table_count"], 0)
        self.assertEqual(summary["target_address_joins"], 0)
        self.assertFalse(summary["is_target_proof"])
        for node in graph.nodes.values():
            if node["node_type"].startswith("donor_xml_"):
                self.assertFalse(node.get("is_target_proof", False))
                self.assertFalse(node.get("target_address_join_eligible", False))
        self.assertTrue(validate_graph(graph)["valid"])

    def test_xml_declarations_are_donor_only_and_duplicates_survive(self):
        fake = types.ModuleType("romraider_ref_index")
        def parse_xml(raw, source_path, archive_member=None):
            return {
                "doc_id": "xml:fixture#abc123", "source_path": source_path,
                "source_sha256": "abc123", "status": "ok", "error": None,
                "rom_base": "NISSAN_BASE", "romid": {"xmlid": "FIXTURE", "ecuid": "TEST"},
                "scalings": {"Raw8": {"name": "Raw8", "storagetype": "uint8", "units": ""}},
                "tables": [
                    {"table_index": 0, "name": "MAP_A", "storageaddress": 0x1000, "storageaddress_raw": "0x1000", "type": "2D", "storagetype": "uint8", "endian": "big", "sizex": 8, "sizey": 8, "scaling": "Raw8", "axes": []},
                    {"table_index": 1, "name": "MAP_B", "storageaddress": 0x1000, "storageaddress_raw": "0x1000", "type": "2D", "storagetype": "uint8", "endian": "big", "sizex": 8, "sizey": 8, "scaling": "Raw8", "axes": []},
                ],
            }
        fake.parse_romraider_xml_bytes = parse_xml
        fake.resolve_xml_inheritance = lambda docs: {"documents": len(docs), "resolved": 0}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "donor.xml"
            path.write_text("<rom/>", encoding="utf-8")
            graph = Graph()
            source_by_id = {}
            with patch.dict("sys.modules", {"romraider_ref_index": fake}):
                summary = _add_xml_sources(graph, [str(path)], source_by_id, "UNPAIRED", None)
        self.assertEqual(summary["table_count"], 2)
        self.assertEqual(summary["duplicate_address_group_count"], 1)
        self.assertTrue(all(not n.get("is_target_proof", False) for n in graph.nodes.values() if n["node_type"].startswith("donor_")))
        self.assertFalse(any(e["relationship"] == "donor_xml_address_candidate" for e in graph.edges.values()))

    def test_a2l_address_join_requires_exact_source_image_pairing(self):
        self.assertFalse(a2l_address_join_allowed("UNPAIRED", None, "target-sha"))
        self.assertFalse(a2l_address_join_allowed("PAIRED_EXACT_IMAGE", "other-sha", "target-sha"))
        self.assertTrue(a2l_address_join_allowed("PAIRED_EXACT_IMAGE", "target-sha", "target-sha"))

    def test_validator_rejects_cross_image_reader_object_join(self):
        graph = Graph()
        reader = graph.add_node("helper_call_reader", ["rom-A", "r"], decoded_rom_sha256="rom-A")
        obj = graph.add_node("calibration_object_candidate", ["rom-B", "o"], decoded_rom_sha256="rom-B")
        graph.add_edge(reader, obj, "reads_candidate_object", status="VERIFIED", basis="invalid test join")
        with self.assertRaises(ValueError):
            validate_graph(graph)


    def test_unscanned_denominators_are_not_emitted_as_zero(self):
        graph = Graph()
        build = {
            "per_image": {
                "EL19A": {
                    "image": {"label": "EL19A", "decoded_rom_sha256": "el", "cpu": "SH705822N", "fid": "8CMCKRN5"},
                    "helper_candidate_count": 10, "helper_reader_count": 20,
                    "helper_baseline_candidate_count": 8, "helper_baseline_reader_count": 15,
                    "direct_scan_status": "NOT_CENSUSED_REUSED_AUDITED_TRACES",
                    "direct_reader_candidate_count": 0, "direct_reader_observation_count": 0,
                    "direct_reader_resolved_observation_count": 0, "direct_reader_unresolved_observation_count": 0,
                    "audited_direct_object_count": 12, "audited_direct_path_count": 11,
                    "supplemental_direct_object_count": 4, "supplemental_direct_reader_count": 3,
                    "source_catalogue_same_start_relations": 0, "status": "BOUNDED_EVIDENCE_CORRELATED",
                    "callsite_context_status": "NOT_PROVIDED",
                },
                "Qashqai": {
                    "image": {"label": "Qashqai", "decoded_rom_sha256": "q", "cpu": "SH705828N", "fid": "1TRKH1HN6"},
                    "helper_candidate_count": 20, "helper_reader_count": 30,
                    "direct_scan_status": "AVAILABLE",
                    "direct_reader_candidate_count": 4, "direct_reader_observation_count": 9,
                    "direct_reader_resolved_observation_count": 5, "direct_reader_unresolved_observation_count": 4,
                    "status": "BOUNDED_EVIDENCE_CORRELATED", "callsite_context_status": "NOT_PROVIDED",
                },
                "14ME6B": {
                    "image": {"label": "14ME6B", "decoded_rom_sha256": "m", "cpu": "SH705828N", "fid": "2XHK1Q4DP"},
                    "helper_candidate_count": 15, "helper_reader_count": 25,
                    "direct_scan_status": "NOT_REQUESTED",
                    "direct_reader_candidate_count": 0, "direct_reader_observation_count": 0,
                    "status": "BOUNDED_EVIDENCE_CORRELATED", "callsite_context_status": "NOT_PROVIDED",
                },
            },
            "manifest": {
                "cross_rom_exact_payload_geometry_match_count": 0,
                "same_start_unmerged_relation_count": 0,
                "same_start_unmerged_relation_count_inferred": 0,
                "same_start_unmerged_relation_count_source_catalogue": 0,
                "overlapping_extent_relation_count": 0,
                "validation": {"valid": True, "errors": 0},
            },
        }
        with tempfile.TemporaryDirectory() as td:
            write_outputs(graph, build, td)
            import csv
            with (Path(td) / "per_image_summary.tsv").open(encoding="utf-8", newline="") as stream:
                rows = {row["image_label"]: row for row in csv.DictReader(stream, delimiter="\t")}
            self.assertEqual(rows["EL19A"]["direct_reader_candidate_count"], "NOT_CENSUSED")
            self.assertEqual(rows["EL19A"]["direct_reader_observation_count"], "NOT_CENSUSED")
            self.assertEqual(rows["EL19A"]["audited_direct_object_count"], "12")
            self.assertEqual(rows["EL19A"]["helper_baseline_candidate_count"], "8")
            self.assertEqual(rows["Qashqai"]["direct_reader_candidate_count"], "4")
            self.assertEqual(rows["Qashqai"]["direct_reader_observation_count"], "9")
            self.assertEqual(rows["Qashqai"]["helper_baseline_candidate_count"], "NOT_PROVIDED")
            self.assertEqual(rows["14ME6B"]["direct_reader_candidate_count"], "NOT_REQUESTED")
            self.assertEqual(rows["14ME6B"]["direct_reader_observation_count"], "NOT_REQUESTED")
            self.assertEqual(rows["14ME6B"]["helper_baseline_candidate_count"], "NOT_PROVIDED")
            report = (Path(td) / "context_report.md").read_text(encoding="utf-8")
            self.assertIn("NOT_CENSUSED", report)
            self.assertIn("NOT_REQUESTED", report)
            self.assertIn("12/11", report)

    def test_validator_rejects_donor_target_proof(self):
        graph = Graph()
        graph.add_node("donor_a2l_symbol", ["a2l", "symbol"], is_target_proof=True)
        with self.assertRaises(ValueError):
            validate_graph(graph)


if __name__ == "__main__":
    unittest.main()
