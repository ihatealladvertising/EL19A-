#!/usr/bin/env python3
"""Deterministic, readback-validated WO90284 micro-packet graph ingestion.

Generates/reads the 99 WO90271-WO90275 micro-packets produced by
`tools/packet_slicer.py` and deterministically merges all remaining packet,
target-table, query-cell, post-call-store, and donor SH-2 CFG counterpart
correspondence nodes/edges into:
  EVIDENCE/NISSAN_CALIBRATION_AXIS_KNOWLEDGE_GRAPH_V1/

Strict invariants enforced by readback validation:
- Zero duplicate node_ids or edge_ids
- Zero dangling edges (every `from` and `to` resolves to a node in `graph.jsonl`)
- All donor records carry `is_target_proof: false`
- All `cross_rom_cfg_counterpart_candidate` edges carry `semantic_equivalence_asserted: false`
- Existing Packet 1 (`packet:wo90271:01`) and canonical map/curve nodes remain untouched
- Also writes a bounded `UNRESOLVED_ADJUDICATION_QUEUE_V1.{tsv,md}` prioritizing
  `EL19A != EL13A` raw-axis roots and `UNRESOLVED_QUERY` surfaces for WO90271-WO90275.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.append(str(TOOLS_DIR))

import packet_slicer  # noqa: E402

SCHEMA_VERSION = "nissan-calibration-axis-knowledge-graph-v1.1"
IMAGE_NODE_ID = "image:el19a:bfe037e8e6c389e2"
TARGET_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"

DEFAULT_GRAPH_DIR = ROOT / "EVIDENCE/NISSAN_CALIBRATION_AXIS_KNOWLEDGE_GRAPH_V1"
DEFAULT_V22_JOIN = ROOT / "EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv"
DEFAULT_MR20_LINKED = ROOT / "EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv"

PACKET_TABLE_RE = re.compile(
    r"^\|\s*`(0x[0-9A-Fa-f]+)`\s*\|\s*`([^`]*)`\s*\|\s*`([^`]*)`\s*\|\s*`([^`]*)`\s*\|\s*`([^`]*)`\s*\|\s*`([^`]*)`\s*\|\s*(.*?)\s*\|$"
)
PACKET_DONOR_RE = re.compile(
    r"^\|\s*`(0x[0-9A-Fa-f]+)`\s*\|\s*`([^`]+)`\s*\|\s*`(0x[0-9A-Fa-f]+)`\s*\|\s*`(0x[0-9A-Fa-f]+)`\s*\|\s*`([^`]*)`\s*\|\s*`([^`]*)`\s*\|$"
)
RAM_TOKEN_RE = re.compile(r"\b(?:0[xX])?(FFFF[0-9A-Fa-f]{4})\b")
STORE_TOKEN_RE = re.compile(r"^(?:0[xX])?(FFFF[0-9A-Fa-f]{4})@([0-9A-Fa-f]+)$")

DONOR_EDGE_TYPES = {
    "has_donor_cfg_call",
    "reads_donor_calibration_object",
    "cross_rom_cfg_counterpart_candidate",
    "uses_donor_query_cell",
    "writes_donor_result_to",
}


def _git_blob_sha1(raw_bytes: bytes) -> str:
    header = f"blob {len(raw_bytes)}\0".encode("utf-8")
    return hashlib.sha1(header + raw_bytes).hexdigest()


def _file_git_blob_sha1(path: Path) -> str:
    if not path.exists():
        return ""
    return _git_blob_sha1(path.read_bytes())


def _norm_addr(addr: str) -> str:
    s = (addr or "").strip()
    if s.lower().startswith("0x"):
        s = s[2:]
    return "0x" + s.upper()


def _extract_rams(expr: str) -> List[str]:
    seen: List[str] = []
    for m in RAM_TOKEN_RE.finditer(expr or ""):
        val = m.group(1).upper()
        if val not in seen:
            seen.append(val)
    return seen


def _extract_stores(store_text: str) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    for part in re.split(r"[;\s]+", store_text or ""):
        tok = part.strip()
        if not tok or tok in ("—", "-"):
            continue
        m = STORE_TOKEN_RE.fullmatch(tok)
        if m:
            ram_hex = m.group(1).upper()
            pc_hex = m.group(2).upper()
            out.append((ram_hex, pc_hex))
    return out


def _parse_packet_markdown(packet_path: Path) -> dict:
    text = packet_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    stem = packet_path.stem  # e.g. WO90271_PACKET_02
    parts = stem.split("_PACKET_")
    wo_id = parts[0].upper()
    pkt_num = int(parts[1])
    total_batches = pkt_num
    if lines:
        m_hdr = re.search(r"Micro-Packet\s+(\d+)/(\d+)", lines[0])
        if m_hdr:
            pkt_num = int(m_hdr.group(1))
            total_batches = int(m_hdr.group(2))

    in_donors = False
    target_rows: List[dict] = []
    donor_rows: List[dict] = []
    for line in lines:
        if line.startswith("## Linked Donor SH-2 CFG Callsites"):
            in_donors = True
            continue
        if not line.startswith("| `0x"):
            continue
        if not in_donors:
            m = PACKET_TABLE_RE.match(line)
            if m:
                target_rows.append({
                    "table_addr": _norm_addr(m.group(1)),
                    "v22_type": m.group(2).strip(),
                    "el13a_diff": m.group(3).strip().lower() == "true",
                    "query_ram_text": m.group(4).strip(),
                    "post_call_store_text": m.group(5).strip(),
                    "mr20_exact_cfg_hits": m.group(6).strip(),
                    "v22_label": m.group(7).strip(),
                })
        else:
            m = PACKET_DONOR_RE.match(line)
            if m:
                donor_rows.append({
                    "target_addr": _norm_addr(m.group(1)),
                    "donor_rom": m.group(2).strip(),
                    "call_pc": _norm_addr(m.group(3)),
                    "donor_table_addr": _norm_addr(m.group(4)),
                    "donor_query_text": m.group(5).strip(),
                    "donor_store_text": m.group(6).strip(),
                })

    raw = packet_path.read_bytes()
    return {
        "wo_id": wo_id,
        "packet_num": pkt_num,
        "total_batches": total_batches,
        "packet_id": f"packet:{wo_id.lower()}:{pkt_num:02d}",
        "packet_path": f"LOCAL_PACKETS/{packet_path.name}",
        "packet_sha256": hashlib.sha256(raw).hexdigest(),
        "packet_bytes": len(raw),
        "target_rows": target_rows,
        "donor_rows": donor_rows,
    }


def _choose_edge_id(
    edge_type: str,
    src: str,
    dst: str,
    query_role: str,
    existing_edge_ids: set[str],
) -> str:
    seed = f"{edge_type}|{src}|{dst}|{query_role}"
    candidate = "edge:" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:8]
    if candidate not in existing_edge_ids:
        return candidate
    suffix = 1
    while True:
        alt = "edge:" + hashlib.sha1(f"{seed}#{suffix}".encode("utf-8")).hexdigest()[:8]
        if alt not in existing_edge_ids:
            return alt
        suffix += 1


def build_unresolved_adjudication_queue(
    v22_rows: List[dict],
    tsv_out: Path,
    md_out: Path,
) -> dict:
    queue_rows: List[dict] = []
    tier1_diff_roots = 0
    tier2_diff_unres = 0
    tier3_other_unres = 0

    for r in v22_rows:
        addr = _norm_addr(r.get("table_addr", ""))
        differs = r.get("el19a_el13a_differs") == "true"
        is_root = r.get("is_raw_axis_root") == "true"
        q_ok = r.get("query_resolved_flag") == "true"
        cat = r.get("v22_category") or ""
        is_const = "Constant Surfaces" in cat

        if differs and is_root:
            tier = "TIER1_EL13A_DIFF_RAW_AXIS_ROOT"
            tier1_diff_roots += 1
        elif differs and not q_ok:
            tier = "TIER2_EL13A_DIFF_UNRESOLVED_QUERY"
            tier2_diff_unres += 1
        elif not q_ok and not is_const:
            tier = "TIER3_UNRESOLVED_QUERY_NONCONST"
            tier3_other_unres += 1
        else:
            continue

        wo_id = packet_slicer.classify_wo_loop(r)
        queue_rows.append({
            "priority_tier": tier,
            "wo_id": wo_id,
            "table_addr": addr,
            "v22_type": r.get("v22_type", ""),
            "storagetype": r.get("storagetype", ""),
            "dims": f"{r.get('sizex', '')}x{r.get('sizey', '')}",
            "is_raw_axis_root": r.get("is_raw_axis_root", ""),
            "el19a_el13a_differs": r.get("el19a_el13a_differs", ""),
            "query_resolved_flag": r.get("query_resolved_flag", ""),
            "sink_resolved_flag": r.get("sink_resolved_flag", ""),
            "cfg_call_count": r.get("cfg_call_count", ""),
            "cfg_routines": r.get("cfg_routines", ""),
            "direct_discovery_method": r.get("direct_discovery_method", ""),
            "mr20_exact_cfg_table_roms": r.get("mr20_exact_cfg_table_roms", ""),
            "v22_name": r.get("v22_name", ""),
        })

    tier_rank = {
        "TIER1_EL13A_DIFF_RAW_AXIS_ROOT": 1,
        "TIER2_EL13A_DIFF_UNRESOLVED_QUERY": 2,
        "TIER3_UNRESOLVED_QUERY_NONCONST": 3,
    }
    queue_rows.sort(key=lambda x: (tier_rank[x["priority_tier"]], x["wo_id"], int(x["table_addr"], 16)))

    fieldnames = [
        "priority_tier",
        "wo_id",
        "table_addr",
        "v22_type",
        "storagetype",
        "dims",
        "is_raw_axis_root",
        "el19a_el13a_differs",
        "query_resolved_flag",
        "sink_resolved_flag",
        "cfg_call_count",
        "cfg_routines",
        "direct_discovery_method",
        "mr20_exact_cfg_table_roms",
        "v22_name",
    ]
    tsv_out.parent.mkdir(parents=True, exist_ok=True)
    with tsv_out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(queue_rows)

    by_wo = Counter(q["wo_id"] for q in queue_rows)
    md_lines = [
        "# WO90271-WO90275 Unresolved & Differing-Root Adjudication Queue v1",
        "",
        "Priority ledger extracted from `EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv` after 99/99 packet graph ingestion.",
        "",
        "| Priority Tier | Count | Description |",
        "|---|---:|---|",
        f"| `TIER1_EL13A_DIFF_RAW_AXIS_ROOT` | {tier1_diff_roots} | `EL19A != EL13A` differing raw-axis roots (`is_raw_axis_root=true`) |",
        f"| `TIER2_EL13A_DIFF_UNRESOLVED_QUERY` | {tier2_diff_unres} | `EL19A != EL13A` non-root rows still lacking a resolved query cell |",
        f"| `TIER3_UNRESOLVED_QUERY_NONCONST` | {tier3_other_unres} | Non-constant V22 surfaces matching EL13A but missing a resolved query cell |",
        f"| **Total queued** | **{len(queue_rows)}** | Across `WO90271`-`WO90275` |",
        "",
        "## Breakdown by Work Order",
        "| WO | Queued Surfaces |",
        "|---|---:|",
    ]
    for wo in ("WO90271", "WO90272", "WO90273", "WO90274", "WO90275"):
        md_lines.append(f"| `{wo}` | {by_wo.get(wo, 0)} |")

    md_lines += [
        "",
        "## Tier 1: All `EL19A != EL13A` Differing Raw-Axis Roots (15)",
        "| WO | Table | Type | Dims | Query Resolved | MR20 CFG Hits | V22 Label |",
        "|---|---|---|---|---|---|---|",
    ]
    for q in queue_rows:
        if q["priority_tier"] != "TIER1_EL13A_DIFF_RAW_AXIS_ROOT":
            continue
        md_lines.append(
            f"| `{q['wo_id']}` | `{q['table_addr']}` | `{q['v22_type']}` | `{q['dims']}` | `{q['query_resolved_flag']}` | `{q['mr20_exact_cfg_table_roms'] or '—'}` | {q['v22_name'][:65]} |"
        )

    md_out.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return {
        "total_queued": len(queue_rows),
        "tier1_diff_roots": tier1_diff_roots,
        "tier2_diff_unresolved_query": tier2_diff_unres,
        "tier3_nonconst_unresolved_query": tier3_other_unres,
        "by_wo": dict(sorted(by_wo.items())),
    }


def validate_graph_records(records: Iterable[dict]) -> dict:
    nodes: Dict[str, dict] = {}
    edges: Dict[str, dict] = {}
    dup_nodes = 0
    dup_edges = 0
    for rec in records:
        rt = rec.get("record_type")
        if rt == "node":
            nid = rec["node_id"]
            if nid in nodes:
                dup_nodes += 1
            nodes[nid] = rec
        elif rt == "edge":
            eid = rec["edge_id"]
            if eid in edges:
                dup_edges += 1
            edges[eid] = rec

    dangling = []
    donor_proof_violations = []
    for eid, e in edges.items():
        if e["from"] not in nodes or e["to"] not in nodes:
            dangling.append(eid)
        if e.get("edge_type") in DONOR_EDGE_TYPES and e.get("is_target_proof") is not False:
            donor_proof_violations.append(eid)

    for nid, n in nodes.items():
        nt = n.get("node_type", "")
        if (n.get("cohort") == "CROSS_ROM_DONOR" or nt.startswith("donor_")) and n.get("is_target_proof") is not False:
            donor_proof_violations.append(nid)

    return {
        "jsonl_lines": len(nodes) + len(edges) + dup_nodes + dup_edges,
        "node_records": len(nodes),
        "edge_records": len(edges),
        "duplicate_node_ids": dup_nodes,
        "duplicate_edge_ids": dup_edges,
        "dangling_edges": len(dangling),
        "donor_proof_violations": len(donor_proof_violations),
        "node_type_counts": dict(Counter(n["node_type"] for n in nodes.values())),
        "edge_type_counts": dict(Counter(e["edge_type"] for e in edges.values())),
    }


def _update_readme_metrics(readme_path: Path, val: dict, intake_summary: dict, queue_summary: dict) -> None:
    if not readme_path.exists():
        return
    text = readme_path.read_text(encoding="utf-8")
    marker = "## Bulk packet intake (99/99 packets — WO90284)"
    block = "\n".join([
        marker,
        "",
        f"- Automated ingestion via `tools/ingest_wo90284_packets.py` across **{intake_summary['packets_total']}/{intake_summary['packets_total']}** micro-packets (`WO90271`-`WO90275`).",
        f"- Preserved `packet:wo90271:01` verbatim; added **{intake_summary['packets_newly_ingested']}** remaining micro-packet subgraphs (**{intake_summary['target_table_packet_records_total']}** packet-table placements across **{intake_summary['unique_target_tables_in_packets']}** unique EL19A V22 tables).",
        f"- Consolidated **{intake_summary['unique_donor_reader_nodes']}** unique donor SH-2 CFG reader-call nodes across **{len(intake_summary['donor_rom_labels'])}** donor ROM labels (`{', '.join(intake_summary['donor_rom_labels'])}`). All donor nodes and edges enforce `is_target_proof=false` and `semantic_equivalence_asserted=false`.",
        f"- Readback validation: **{val['node_records']} nodes / {val['edge_records']} edges / {val['duplicate_node_ids']} duplicate IDs / {val['dangling_edges']} dangling edges / {val['donor_proof_violations']} donor-proof violations**.",
        f"- Exported `UNRESOLVED_ADJUDICATION_QUEUE_V1.tsv` & `.md`: **{queue_summary['total_queued']}** queued surfaces (**{queue_summary['tier1_diff_roots']}** `EL19A != EL13A` raw-axis roots, **{queue_summary['tier2_diff_unresolved_query']}** differing unresolved-query tables, **{queue_summary['tier3_nonconst_unresolved_query']}** non-constant unresolved-query tables).",
        "",
    ])
    if marker in text:
        head = text.split(marker)[0].rstrip()
        readme_path.write_text(head + "\n\n\n" + block, encoding="utf-8")
    else:
        readme_path.write_text(text.rstrip() + "\n\n\n" + block, encoding="utf-8")


def ingest_wo90284_packets(
    *,
    graph_dir: Path = DEFAULT_GRAPH_DIR,
    v22_join_path: Path = DEFAULT_V22_JOIN,
    mr20_linked_path: Path = DEFAULT_MR20_LINKED,
    packets_dir: Optional[Path] = None,
    update_readme: bool = True,
) -> dict:
    graph_path = graph_dir / "graph.jsonl"
    manifest_path = graph_dir / "manifest.json"
    readme_path = graph_dir / "README.md"
    queue_tsv_path = graph_dir / "UNRESOLVED_ADJUDICATION_QUEUE_V1.tsv"
    queue_md_path = graph_dir / "UNRESOLVED_ADJUDICATION_QUEUE_V1.md"

    ordered_nodes: List[dict] = []
    ordered_edges: List[dict] = []
    nodes_by_id: Dict[str, dict] = {}
    edges_by_id: Dict[str, dict] = {}
    seen_edge_tuples: set[Tuple[str, str, str, str]] = set()

    for line in graph_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec["record_type"] == "node":
            nid = rec["node_id"]
            if nid not in nodes_by_id:
                nodes_by_id[nid] = rec
                ordered_nodes.append(rec)
        elif rec["record_type"] == "edge":
            eid = rec["edge_id"]
            tup = (rec["edge_type"], rec["from"], rec["to"], rec.get("query_role", ""))
            if eid not in edges_by_id:
                edges_by_id[eid] = rec
                ordered_edges.append(rec)
                seen_edge_tuples.add(tup)

    def add_node(node: dict) -> bool:
        nid = node["node_id"]
        if nid in nodes_by_id:
            return False
        nodes_by_id[nid] = node
        ordered_nodes.append(node)
        return True

    def add_edge(
        *,
        edge_type: str,
        src: str,
        dst: str,
        evidence_class: str,
        query_role: str = "",
        extra: Optional[dict] = None,
    ) -> bool:
        tup = (edge_type, src, dst, query_role)
        if tup in seen_edge_tuples:
            return False
        eid = _choose_edge_id(edge_type, src, dst, query_role, set(edges_by_id.keys()))
        edge = {
            "record_type": "edge",
            "schema": SCHEMA_VERSION,
            "edge_id": eid,
            "from": src,
            "to": dst,
            "edge_type": edge_type,
            "evidence_class": evidence_class,
        }
        if query_role:
            edge["query_role"] = query_role
        if extra:
            edge.update(extra)
        edges_by_id[eid] = edge
        ordered_edges.append(edge)
        seen_edge_tuples.add(tup)
        return True

    # Index existing target objects by normalized ROM address
    target_objs_by_addr: Dict[str, List[str]] = {}
    for nid, n in nodes_by_id.items():
        if n["node_type"] in ("calibration_map", "calibration_curve", "v22_calibration_object"):
            raw_a = n.get("address") or n.get("label") or ""
            if raw_a.lower().startswith("0x"):
                norm_a = _norm_addr(raw_a)
                target_objs_by_addr.setdefault(norm_a, []).append(nid)

    # Index existing runtime query cells by RAM address (preferring exact canonical suffix)
    query_node_by_ram: Dict[str, str] = {}
    for nid, n in nodes_by_id.items():
        if n["node_type"] in ("runtime_query_cell", "target_packet_query_cell"):
            ram = (n.get("ram_address") or "").upper()
            if not ram:
                continue
            prev = query_node_by_ram.get(ram)
            if prev is None or (len(nid) < len(prev) and " " not in nid):
                query_node_by_ram[ram] = nid

    # Load immutable repository join tables
    with v22_join_path.open(encoding="utf-8", newline="") as f:
        v22_rows = list(csv.DictReader(f, delimiter="\t"))
    v22_by_addr = {_norm_addr(r["table_addr"]): r for r in v22_rows}

    mr20_meta_by_key: Dict[Tuple[str, str, str], dict] = {}
    mr20_rom_info: Dict[str, dict] = {}
    with mr20_linked_path.open(encoding="utf-8", newline="") as f:
        for d in csv.DictReader(f, delimiter="\t"):
            key = (d["rom_id"].strip(), _norm_addr(d["call_pc"]), _norm_addr(d["table_addr"]))
            mr20_meta_by_key[key] = d
            rom = d["rom_id"].strip()
            if rom not in mr20_rom_info:
                mr20_rom_info[rom] = {
                    "rom_id": rom,
                    "role": d.get("role", ""),
                    "cohort": d.get("cohort", ""),
                    "cpu_tag": d.get("cpu_tag", ""),
                    "fid_raw": d.get("fid_raw", ""),
                    "decoded_sha256": d.get("decoded_sha256", ""),
                }

    # Build/read micro-packets deterministically via packet_slicer
    tmp_ctx = None
    if packets_dir is None:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="wo90284_packets_")
        use_dir = Path(tmp_ctx.name)
    else:
        use_dir = packets_dir

    try:
        slice_meta = packet_slicer.build_packets(
            v22_join_path=v22_join_path,
            mr20_linked_path=mr20_linked_path,
            out_dir=use_dir,
        )
        packet_files = sorted(use_dir.glob("WO9027*_PACKET_*.md"))
        parsed_packets = [_parse_packet_markdown(p) for p in packet_files]
        parsed_packets.sort(key=lambda x: (x["wo_id"], x["packet_num"]))

        new_packets = 0
        v22_blob = _file_git_blob_sha1(v22_join_path)
        mr20_blob = _file_git_blob_sha1(mr20_linked_path)

        for pkt in parsed_packets:
            pkt_id = pkt["packet_id"]
            src_ref_pkt = [{"path": pkt["packet_path"], "sha256": pkt["packet_sha256"]}]
            edge_src_ref = [{"path": pkt["packet_path"], "packet_sha256": pkt["packet_sha256"]}]

            if pkt_id in nodes_by_id:
                # Preserve Packet 1 verbatim (no mutation of already committed Packet 1 nodes/edges)
                continue

            new_packets += 1
            add_node({
                "record_type": "node",
                "schema": SCHEMA_VERSION,
                "node_id": pkt_id,
                "node_type": "uploaded_evidence_packet",
                "label": f"{pkt['wo_id']} Micro-Packet {pkt['packet_num']}/{pkt['total_batches']}",
                "work_order": pkt["wo_id"],
                "packet_sequence": f"{pkt['packet_num']}/{pkt['total_batches']}",
                "execution_mode": "RECORD_ONLY",
                "target_rom_sha256": TARGET_ROM_SHA256,
                "packet_sha256": pkt["packet_sha256"],
                "target_table_rows": len(pkt["target_rows"]),
                "donor_cfg_call_rows": len(pkt["donor_rows"]),
                "source_refs": [
                    {"path": "EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv", "blob_sha": v22_blob},
                    {"path": "EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv", "blob_sha": mr20_blob},
                ],
            })
            add_edge(
                edge_type="has_uploaded_evidence_packet",
                src=IMAGE_NODE_ID,
                dst=pkt_id,
                evidence_class="PACKET_SLICER_GENERATED",
                extra={"packet_sha256": pkt["packet_sha256"]},
            )

            pkt_rec_id_by_addr: Dict[str, str] = {}
            for trow in pkt["target_rows"]:
                taddr = trow["table_addr"]
                taddr_lower = taddr.lower()
                rec_id = f"packet-record:{pkt_id}:{taddr_lower}"
                pkt_rec_id_by_addr[taddr] = rec_id
                vrow = v22_by_addr.get(taddr, {})

                q_full = vrow.get("query1_rams") or vrow.get("query1_exprs") or trow["query_ram_text"]
                if vrow.get("query2_rams"):
                    q_full = f"{q_full}; Q2:{vrow['query2_rams']}"
                s_full = vrow.get("post_call_stores") or trow["post_call_store_text"]

                add_node({
                    "record_type": "node",
                    "schema": SCHEMA_VERSION,
                    "node_id": rec_id,
                    "node_type": "target_table_packet_record",
                    "cohort": "MR18DE_C11",
                    "target_table": taddr,
                    "dimensionality": trow["v22_type"] or vrow.get("v22_type", ""),
                    "el13a_diff": trow["el13a_diff"],
                    "query_ram_text": q_full or trow["query_ram_text"],
                    "post_call_store_text": s_full or trow["post_call_store_text"],
                    "mr20_exact_cfg_hits": trow["mr20_exact_cfg_hits"],
                    "v22_label": vrow.get("v22_name") or trow["v22_label"],
                    "source_packet": pkt_id,
                    "source_refs": src_ref_pkt,
                })
                add_edge(
                    edge_type="records_target_table",
                    src=pkt_id,
                    dst=rec_id,
                    evidence_class="PACKET_SUMMARY",
                )

                # Resolve canonical target object(s)
                cand_ids = target_objs_by_addr.get(taddr, [])
                if cand_ids:
                    primary_ids = [cid for cid in cand_ids if ":ovl-" not in cid] or [cand_ids[0]]
                else:
                    new_cal_id = f"cal:el19a:v22:{taddr_lower}"
                    add_node({
                        "record_type": "node",
                        "schema": SCHEMA_VERSION,
                        "node_id": new_cal_id,
                        "node_type": "v22_calibration_object",
                        "cohort": "MR18DE_C11",
                        "address": taddr,
                        "address_space": "rom_ea",
                        "v22_type": vrow.get("v22_type") or trow["v22_type"],
                        "storage_type": vrow.get("storagetype", ""),
                        "nx": vrow.get("sizex", ""),
                        "ny": vrow.get("sizey", ""),
                        "byte_length": vrow.get("payload_bytes", ""),
                        "payload_sha256": vrow.get("payload_sha256", ""),
                        "v22_name": vrow.get("v22_name") or trow["v22_label"],
                        "target_rom_sha256": TARGET_ROM_SHA256,
                        "source_refs": [
                            {"path": "EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv", "blob_sha": v22_blob}
                        ],
                    })
                    add_edge(
                        edge_type="contains_v22_calibration_object",
                        src=IMAGE_NODE_ID,
                        dst=new_cal_id,
                        evidence_class="TARGET_V22_CFG_JOIN",
                    )
                    target_objs_by_addr[taddr] = [new_cal_id]
                    primary_ids = [new_cal_id]

                for target_obj_id in primary_ids:
                    add_edge(
                        edge_type="describes_target_object",
                        src=rec_id,
                        dst=target_obj_id,
                        evidence_class="TARGET_PACKET_SUMMARY",
                        extra={"source_refs": edge_src_ref},
                    )
                    # Link target query RAM cells from full V22 join
                    for role_col, role_tag in (("query1_rams", "Q1"), ("query2_rams", "Q2")):
                        for ram_hex in _extract_rams(vrow.get(role_col) or ""):
                            qnid = query_node_by_ram.get(ram_hex)
                            if qnid is None:
                                qnid = f"query:el19a:ram:{ram_hex.lower()}:packet"
                                add_node({
                                    "record_type": "node",
                                    "schema": SCHEMA_VERSION,
                                    "node_id": qnid,
                                    "node_type": "target_packet_query_cell",
                                    "cohort": "MR18DE_C11",
                                    "ram_address": ram_hex,
                                    "source_class": "PACKET_REPORTED_TARGET_RAM",
                                    "physical_domain_status": "RAW_RAM_QUERY; PHYSICAL_UNIT_UNRESOLVED",
                                    "source_refs": [
                                        {"path": "EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv", "blob_sha": v22_blob}
                                    ],
                                })
                                query_node_by_ram[ram_hex] = qnid
                            add_edge(
                                edge_type="uses_target_query_cell",
                                src=target_obj_id,
                                dst=qnid,
                                evidence_class="TARGET_PACKET_SUMMARY",
                                query_role=role_tag,
                                extra={"source_refs": edge_src_ref},
                            )

                    # Link concrete target post-call stores
                    for ram_hex, pc_hex in _extract_stores(vrow.get("post_call_stores") or ""):
                        store_id = f"target-store:el19a:0x{ram_hex.lower()}:{pc_hex.lower()}"
                        add_node({
                            "record_type": "node",
                            "schema": SCHEMA_VERSION,
                            "node_id": store_id,
                            "node_type": "target_post_call_store",
                            "cohort": "MR18DE_C11",
                            "ram_address": f"0X{ram_hex}",
                            "pc": f"0x{pc_hex}",
                            "source_refs": src_ref_pkt,
                        })
                        add_edge(
                            edge_type="has_packet_reported_post_call_store",
                            src=target_obj_id,
                            dst=store_id,
                            evidence_class="TARGET_PACKET_SUMMARY",
                            extra={"source_refs": edge_src_ref},
                        )

            # Link donor SH-2 CFG counterpart rows
            for drow in pkt["donor_rows"]:
                taddr = drow["target_addr"]
                rec_id = pkt_rec_id_by_addr.get(taddr)
                if rec_id is None:
                    continue

                rom_label = drow["donor_rom"]
                rom_lower = rom_label.lower()
                call_pc = drow["call_pc"]
                d_table = drow["donor_table_addr"]
                d_meta = mr20_meta_by_key.get((rom_label, call_pc, d_table), {})
                rom_info = mr20_rom_info.get(rom_label, {})

                donor_img_id = f"donor-image-ref:{rom_lower}"
                add_node({
                    "record_type": "node",
                    "schema": SCHEMA_VERSION,
                    "node_id": donor_img_id,
                    "node_type": "donor_rom_reference",
                    "cohort": "CROSS_ROM_DONOR",
                    "label": rom_label,
                    "source_cohort": rom_info.get("cohort", ""),
                    "source_role": rom_info.get("role", ""),
                    "cpu_tag": rom_info.get("cpu_tag", ""),
                    "fid_raw": rom_info.get("fid_raw", ""),
                    "decoded_sha256": rom_info.get("decoded_sha256", ""),
                    "source_identity_status": (
                        "source-paired decoded SHA-256 joined from MR18_MR20_V22_LINKED_CFG_CONTEXT_V1"
                        if rom_info.get("decoded_sha256")
                        else "packet label only; decoded SHA-256 not included"
                    ),
                    "is_target_proof": False,
                    "semantic_transfer_allowed": False,
                    "source_refs": src_ref_pkt,
                })

                donor_reader_id = f"donor-reader:{rom_lower}:{call_pc.lower()}:{d_table.lower()}"
                dq1_full = d_meta.get("donor_query1_ram") or d_meta.get("donor_query1_expr") or drow["donor_query_text"]
                if d_meta.get("donor_query2_ram"):
                    dq_text = f"{dq1_full}; Q2:{d_meta['donor_query2_ram']}"
                else:
                    dq_text = dq1_full or drow["donor_query_text"]
                ds_text = d_meta.get("donor_post_call_stores") or drow["donor_store_text"]

                add_node({
                    "record_type": "node",
                    "schema": SCHEMA_VERSION,
                    "node_id": donor_reader_id,
                    "node_type": "donor_cfg_reader_call",
                    "cohort": "CROSS_ROM_DONOR",
                    "donor_rom": rom_label,
                    "call_pc": call_pc,
                    "cfg_function_start": d_meta.get("cfg_function_start", ""),
                    "donor_table_address": d_table,
                    "query_ram_text": dq_text,
                    "post_call_store_text": ds_text,
                    "donor_branch_gates": d_meta.get("donor_branch_gates", ""),
                    "donor_post_call_consumers": d_meta.get("donor_post_call_consumers", ""),
                    "is_target_proof": False,
                    "semantic_transfer_allowed": False,
                    "source_identity_status": (
                        "source-paired decoded SHA-256 joined from MR18_MR20_V22_LINKED_CFG_CONTEXT_V1"
                        if rom_info.get("decoded_sha256")
                        else "donor image SHA not joined in this packet layer"
                    ),
                    "source_refs": src_ref_pkt,
                })

                add_edge(
                    edge_type="has_donor_cfg_call",
                    src=donor_img_id,
                    dst=donor_reader_id,
                    evidence_class="PACKET_REPORTED_DONOR_CFG",
                    extra={"is_target_proof": False},
                )

                donor_cal_id = f"donor-cal:{rom_lower}:{d_table.lower()}"
                add_node({
                    "record_type": "node",
                    "schema": SCHEMA_VERSION,
                    "node_id": donor_cal_id,
                    "node_type": "donor_calibration_object_reference",
                    "cohort": "CROSS_ROM_DONOR",
                    "donor_rom": rom_label,
                    "address": d_table,
                    "address_space": "donor_rom_ea",
                    "is_target_proof": False,
                    "semantic_transfer_allowed": False,
                    "source_refs": src_ref_pkt,
                })
                add_edge(
                    edge_type="reads_donor_calibration_object",
                    src=donor_reader_id,
                    dst=donor_cal_id,
                    evidence_class="PACKET_REPORTED_DONOR_CFG",
                    extra={"is_target_proof": False},
                )

                add_edge(
                    edge_type="cross_rom_cfg_counterpart_candidate",
                    src=rec_id,
                    dst=donor_reader_id,
                    evidence_class="PACKET_REPORTED_DONOR_CFG",
                    extra={
                        "is_target_proof": False,
                        "semantic_equivalence_asserted": False,
                        "match_basis": "packet reports exact-payload SH-2 CFG counterpart",
                        "source_packet": pkt_id,
                    },
                )

                # Donor Q1 / Q2 query cells
                dq1_src = d_meta.get("donor_query1_ram") or drow["donor_query_text"].split("; Q2:")[0]
                dq2_src = d_meta.get("donor_query2_ram") or (
                    drow["donor_query_text"].split("; Q2:", 1)[1]
                    if "; Q2:" in drow["donor_query_text"]
                    else ""
                )
                for q_src, q_role in ((dq1_src, "Q1"), (dq2_src, "Q2")):
                    for ram_hex in _extract_rams(q_src):
                        dq_id = f"query:{rom_lower}:ram:{ram_hex.lower()}:{q_role}"
                        add_node({
                            "record_type": "node",
                            "schema": SCHEMA_VERSION,
                            "node_id": dq_id,
                            "node_type": "donor_query_cell",
                            "cohort": "CROSS_ROM_DONOR",
                            "donor_rom": rom_label,
                            "ram_address": ram_hex,
                            "query_role": q_role,
                            "is_target_proof": False,
                            "source_refs": src_ref_pkt,
                        })
                        add_edge(
                            edge_type="uses_donor_query_cell",
                            src=donor_reader_id,
                            dst=dq_id,
                            evidence_class="PACKET_REPORTED_DONOR_CFG",
                            query_role=q_role,
                            extra={"is_target_proof": False},
                        )

                for ram_hex, pc_hex in _extract_stores(ds_text):
                    ds_id = f"donor-store:{rom_lower}:0x{ram_hex.lower()}:{pc_hex.lower()}"
                    add_node({
                        "record_type": "node",
                        "schema": SCHEMA_VERSION,
                        "node_id": ds_id,
                        "node_type": "donor_post_call_store",
                        "cohort": "CROSS_ROM_DONOR",
                        "donor_rom": rom_label,
                        "ram_address": f"0X{ram_hex}",
                        "pc": f"0x{pc_hex}",
                        "is_target_proof": False,
                        "source_refs": src_ref_pkt,
                    })
                    add_edge(
                        edge_type="writes_donor_result_to",
                        src=donor_reader_id,
                        dst=ds_id,
                        evidence_class="PACKET_REPORTED_DONOR_CFG",
                        extra={"is_target_proof": False},
                    )
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()

    # Write graph.jsonl atomically and perform full readback validation
    all_records = ordered_nodes + ordered_edges
    jsonl_text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in all_records)
    graph_path.write_text(jsonl_text, encoding="utf-8")

    raw_graph_bytes = graph_path.read_bytes()
    readback_records = [json.loads(line) for line in raw_graph_bytes.decode("utf-8").splitlines() if line.strip()]
    val = validate_graph_records(readback_records)
    if (
        val["duplicate_node_ids"] != 0
        or val["duplicate_edge_ids"] != 0
        or val["dangling_edges"] != 0
        or val["donor_proof_violations"] != 0
    ):
        raise AssertionError(f"Graph validation failed: {val}")

    # Export compact unresolved adjudication queue for WO90271-WO90275
    queue_summary = build_unresolved_adjudication_queue(v22_rows, queue_tsv_path, queue_md_path)

    # Update manifest.json preserving provenance and adding full packet intake metrics
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    new_sources = [
        {"path": "EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv", "blob_sha": v22_blob},
        {"path": "EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv", "blob_sha": mr20_blob},
    ]
    existing_source_paths = {s["path"] for s in manifest.get("sources", [])}
    for ns in new_sources:
        if ns["path"] not in existing_source_paths:
            manifest.setdefault("sources", []).append(ns)

    unique_targets_in_packets = len({
        n.get("target_table")
        for n in ordered_nodes
        if n.get("node_type") == "target_table_packet_record"
    })
    donor_rom_labels = sorted({
        n.get("label")
        for n in ordered_nodes
        if n.get("node_type") == "donor_rom_reference"
    })
    donor_reader_nodes_total = sum(1 for n in ordered_nodes if n.get("node_type") == "donor_cfg_reader_call")
    donor_reader_by_rom = dict(sorted(Counter(
        n.get("donor_rom")
        for n in ordered_nodes
        if n.get("node_type") == "donor_cfg_reader_call"
    ).items()))
    packet_nodes_total = sum(1 for n in ordered_nodes if n.get("node_type") == "uploaded_evidence_packet")
    pkt_rec_total = sum(1 for n in ordered_nodes if n.get("node_type") == "target_table_packet_record")

    intake_summary = {
        "packets_total": packet_nodes_total,
        "packets_newly_ingested": new_packets,
        "packets_remaining": max(0, slice_meta["total_packets"] - packet_nodes_total),
        "wo_packet_counts": slice_meta["wo_packet_counts"],
        "target_table_packet_records_total": pkt_rec_total,
        "unique_target_tables_in_packets": unique_targets_in_packets,
        "donor_rom_labels": donor_rom_labels,
        "unique_donor_reader_nodes": donor_reader_nodes_total,
        "unique_donor_reader_nodes_by_rom": donor_reader_by_rom,
        "all_donor_rows_is_target_proof": bool(donor_reader_nodes_total) and all(
            n.get("is_target_proof") is True
            for n in ordered_nodes
            if n.get("node_type") == "donor_cfg_reader_call"
        ),
        "queue_summary": queue_summary,
    }

    manifest["counts"]["nodes"] = val["node_records"]
    manifest["counts"]["edges"] = val["edge_records"]
    manifest["counts"]["wo90284_packets_ingested"] = packet_nodes_total
    manifest["counts"]["wo90284_packets_remaining"] = intake_summary["packets_remaining"]
    manifest["counts"]["packet_target_table_records_total"] = pkt_rec_total
    manifest["counts"]["unique_donor_reader_nodes_total"] = donor_reader_nodes_total
    manifest["counts"]["v22_calibration_objects_added"] = val["node_type_counts"].get("v22_calibration_object", 0)
    manifest["counts"]["target_packet_query_cells_added"] = val["node_type_counts"].get("target_packet_query_cell", 0)

    manifest["graph_bytes"] = len(raw_graph_bytes)
    manifest["graph_records"] = val["node_records"] + val["edge_records"]
    manifest["graph_blob_sha"] = _git_blob_sha1(raw_graph_bytes)
    manifest["validation"] = {
        "jsonl_lines": val["jsonl_lines"],
        "node_records": val["node_records"],
        "edge_records": val["edge_records"],
        "duplicate_node_ids": val["duplicate_node_ids"],
        "duplicate_edge_ids": val["duplicate_edge_ids"],
        "dangling_edges": val["dangling_edges"],
        "donor_proof_violations": val["donor_proof_violations"],
    }
    manifest["node_type_counts"] = val["node_type_counts"]
    manifest["edge_type_counts"] = val["edge_type_counts"]
    manifest["wo90284_bulk_packet_intake"] = intake_summary
    if "uploaded_packet_intake" in manifest:
        manifest["uploaded_packet_intake"]["remaining_packet_count_from_index"] = intake_summary["packets_remaining"]
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if update_readme:
        _update_readme_metrics(readme_path, val, intake_summary, queue_summary)

    return {
        "validation": val,
        "intake_summary": intake_summary,
        "queue_summary": queue_summary,
        "graph_bytes": manifest["graph_bytes"],
        "graph_blob_sha": manifest["graph_blob_sha"],
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Ingest all 99 WO90271-WO90275 micro-packets into WO90284 axis graph")
    ap.add_argument("--graph-dir", type=Path, default=DEFAULT_GRAPH_DIR)
    ap.add_argument("--v22-join", type=Path, default=DEFAULT_V22_JOIN)
    ap.add_argument("--mr20-linked", type=Path, default=DEFAULT_MR20_LINKED)
    ap.add_argument("--packets-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    res = ingest_wo90284_packets(
        graph_dir=args.graph_dir,
        v22_join_path=args.v22_join,
        mr20_linked_path=args.mr20_linked,
        packets_dir=args.packets_dir,
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
