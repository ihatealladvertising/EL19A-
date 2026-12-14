import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.append(str(TOOLS))

import ingest_wo90284_packets as ingest  # noqa: E402


class TestIngestWO90284Packets(unittest.TestCase):
    def _seed_graph_dir(self, graph_dir: Path) -> None:
        graph_dir.mkdir(parents=True, exist_ok=True)
        seed_records = [
            {
                "record_type": "node",
                "schema": ingest.SCHEMA_VERSION,
                "node_id": ingest.IMAGE_NODE_ID,
                "node_type": "decoded_rom_image",
                "cohort": "MR18DE_C11",
                "label": "VERSA f501.bin / EL19A / FID 8CMCKRN5",
            },
            {
                "record_type": "node",
                "schema": ingest.SCHEMA_VERSION,
                "node_id": "cal:el19a:map:map-a0f2",
                "node_type": "calibration_map",
                "cohort": "MR18DE_C11",
                "address": "0x0A0F2",
            },
            {
                "record_type": "node",
                "schema": ingest.SCHEMA_VERSION,
                "node_id": "query:el19a:ram:ffff85d1:ubyte",
                "node_type": "runtime_query_cell",
                "cohort": "MR18DE_C11",
                "ram_address": "FFFF85D1",
            },
            {
                "record_type": "node",
                "schema": ingest.SCHEMA_VERSION,
                "node_id": "packet:wo90271:01",
                "node_type": "uploaded_evidence_packet",
                "work_order": "WO90271",
                "packet_sequence": "1/1",
                "label": "SENTINEL_PRESERVED_PACKET_1",
            },
            {
                "record_type": "edge",
                "schema": ingest.SCHEMA_VERSION,
                "edge_id": "edge:11112222",
                "from": ingest.IMAGE_NODE_ID,
                "to": "packet:wo90271:01",
                "edge_type": "has_uploaded_evidence_packet",
                "evidence_class": "USER_SUPPLIED_PACKET",
            },
        ]
        (graph_dir / "graph.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in seed_records),
            encoding="utf-8",
        )
        (graph_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "schema": ingest.SCHEMA_VERSION,
                    "sources": [],
                    "counts": {"nodes": 4, "edges": 1},
                    "uploaded_packet_intake": {"remaining_packet_count_from_index": 98},
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (graph_dir / "README.md").write_text("# Test Graph\n", encoding="utf-8")

    def test_ingest_idempotent_dedup_and_donor_proof_invariant(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            gdir = tmp / "graph"
            self._seed_graph_dir(gdir)

            v22_tsv = tmp / "v22.tsv"
            v22_cols = [
                "table_addr", "v22_name", "v22_category", "v22_type", "storagetype",
                "sizex", "sizey", "payload_bytes", "payload_sha256", "is_raw_axis_root",
                "el19a_el13a_differs", "child_axis_addrs", "child_axis_bytes",
                "cfg_call_count", "cfg_routines", "query1_exprs", "query1_rams",
                "query2_exprs", "query2_rams", "branch_gates", "post_call_stores",
                "post_call_consumers", "direct_discovery_method",
                "mr20_exact_cfg_table_roms", "mr20_exact_cfg_axis_roms",
                "em43a_exact_cfg_table", "query_resolved_flag", "sink_resolved_flag",
            ]
            v22_rows = [
                # Existing Packet 1 candidate in WO90271
                {
                    "table_addr": "0x0A0F2",
                    "v22_name": "RAW_0x0A0F2_3D_IMPL_uint8_8x8",
                    "v22_category": "Unresolved",
                    "v22_type": "3D",
                    "storagetype": "uint8",
                    "sizex": "8",
                    "sizey": "8",
                    "payload_bytes": "64",
                    "payload_sha256": "aa" * 32,
                    "is_raw_axis_root": "false",
                    "el19a_el13a_differs": "false",
                    "query1_rams": "FFFF85D1",
                    "query2_rams": "FFFF84A4",
                    "post_call_stores": "0xFFFF19D0@46D48",
                    "mr20_exact_cfg_table_roms": "",
                    "query_resolved_flag": "true",
                    "sink_resolved_flag": "true",
                },
                # Tier 1 differing raw-axis root in WO90272 (temp/NTC) -> becomes v22_calibration_object + target_packet_query_cell
                {
                    "table_addr": "0x0F406",
                    "v22_name": "NTC Temp Curve [EL13A-DIFF]",
                    "v22_category": "Temperature Sensors",
                    "v22_type": "2D",
                    "storagetype": "uint8",
                    "sizex": "1",
                    "sizey": "32",
                    "payload_bytes": "32",
                    "payload_sha256": "bb" * 32,
                    "is_raw_axis_root": "true",
                    "el19a_el13a_differs": "true",
                    "query1_rams": "FFFF84B8",
                    "query2_rams": "",
                    "post_call_stores": "0xFFFF8589@28B3C",
                    "mr20_exact_cfg_table_roms": "EL13A;Qashqai",
                    "query_resolved_flag": "true",
                    "sink_resolved_flag": "true",
                },
                # Tier 2 unresolved query + EL13A diff (skipped by packets if no MR20, queued in TSV)
                {
                    "table_addr": "0x10CC2",
                    "v22_name": "Unres Diff Axis Root",
                    "v22_category": "Unresolved",
                    "v22_type": "2D",
                    "storagetype": "uint16",
                    "sizex": "1",
                    "sizey": "16",
                    "payload_bytes": "32",
                    "payload_sha256": "cc" * 32,
                    "is_raw_axis_root": "false",
                    "el19a_el13a_differs": "true",
                    "query_resolved_flag": "false",
                    "sink_resolved_flag": "false",
                },
            ]
            with v22_tsv.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=v22_cols, delimiter="\t")
                w.writeheader()
                for r in v22_rows:
                    w.writerow({k: r.get(k, "") for k in v22_cols})

            mr20_tsv = tmp / "mr20.tsv"
            mr20_cols = [
                "rom_id", "role", "cohort", "cpu_tag", "fid_raw", "decoded_sha256",
                "call_pc", "cfg_function_start", "kind", "geom", "table_addr",
                "axis1_addr", "axis2_addr", "matched_el19a_roles", "matched_el19a_v22_addrs",
                "matched_el19a_v22_names", "el19a_query_rams", "el19a_post_call_stores",
                "donor_query1_expr", "donor_query1_ram", "donor_query2_expr",
                "donor_query2_ram", "donor_branch_gates", "donor_post_call_stores",
                "donor_post_call_consumers", "is_target_proof",
            ]
            mr20_rows = [
                {
                    "rom_id": "Qashqai",
                    "role": "MR20DE",
                    "cohort": "MR20",
                    "cpu_tag": "SH705828N",
                    "fid_raw": "1TRKH1HN6",
                    "decoded_sha256": "6c807348" * 8,
                    "call_pc": "0x28B38",
                    "cfg_function_start": "0x28B0C",
                    "table_addr": "0x1024F",
                    "matched_el19a_v22_addrs": "0x0F406",
                    "donor_query1_ram": "FFFF84B8",
                    "donor_post_call_stores": "0xFFFF8589@28B3C",
                    "is_target_proof": "false",
                }
            ]
            with mr20_tsv.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=mr20_cols, delimiter="\t")
                w.writeheader()
                for r in mr20_rows:
                    w.writerow({k: r.get(k, "") for k in mr20_cols})

            res1 = ingest.ingest_wo90284_packets(
                graph_dir=gdir,
                v22_join_path=v22_tsv,
                mr20_linked_path=mr20_tsv,
            )
            val = res1["validation"]
            self.assertEqual(val["duplicate_node_ids"], 0)
            self.assertEqual(val["duplicate_edge_ids"], 0)
            self.assertEqual(val["dangling_edges"], 0)
            self.assertEqual(val["donor_proof_violations"], 0)
            self.assertFalse(res1["intake_summary"]["all_donor_rows_is_target_proof"])
            self.assertEqual(res1["intake_summary"]["packets_total"], 2)
            self.assertEqual(res1["intake_summary"]["packets_newly_ingested"], 1)
            self.assertEqual(res1["queue_summary"]["tier1_diff_roots"], 1)
            self.assertEqual(res1["queue_summary"]["tier2_diff_unresolved_query"], 1)

            # Packet 1 sentinel label must remain preserved verbatim
            recs = [json.loads(l) for l in (gdir / "graph.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
            pkt1 = next(r for r in recs if r.get("node_id") == "packet:wo90271:01")
            self.assertEqual(pkt1["label"], "SENTINEL_PRESERVED_PACKET_1")

            # Re-running ingestion must be strictly idempotent
            res2 = ingest.ingest_wo90284_packets(
                graph_dir=gdir,
                v22_join_path=v22_tsv,
                mr20_linked_path=mr20_tsv,
            )
            self.assertEqual(res2["intake_summary"]["packets_newly_ingested"], 0)
            self.assertEqual(res1["graph_blob_sha"], res2["graph_blob_sha"])


if __name__ == "__main__":
    unittest.main()
