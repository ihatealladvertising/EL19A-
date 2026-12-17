#!/usr/bin/env python3
"""Build the source-scoped M4R EMS3110 calibration/signal/function graph.

Reuses EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_relational_a2l_v1.jsonl.gz
without re-parsing the A2L sources. All relations remain donor-side declarations.
"""
from __future__ import annotations
import gzip, hashlib, json, re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INP = ROOT / "EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_relational_a2l_v1.jsonl.gz"
OUT_TSV = ROOT / "EVIDENCE/EMS3110_M4R_CALIBRATION_SIGNAL_GRAPH_V1.tsv"
OUT_JSON = ROOT / "EVIDENCE/EMS3110_M4R_CALIBRATION_SIGNAL_GRAPH_V1.json"

DOMAIN_PATTERNS = {
    "ignition_spark": re.compile(r"(ign|igf|iga|spark|coil|dwel|knk|knock)", re.I),
    "injection_fuel": re.compile(r"(inj|pinj|fuel|ffw|lambda|lam|alco|afr|efv)", re.I),
    "torque_load_air": re.compile(r"(trq|tq|torque|load|eal|air|maf|map|boost|turbo)", re.I),
    "idle": re.compile(r"(idle|isc|iac|rpm_id|id_rpm)", re.I),
    "throttle": re.compile(r"(thd|throttle|tps|pedal|acc)", re.I),
    "cam_valve_timing": re.compile(r"(cam|vvt|vvtc|valve|phase|aei|ivvt)", re.I),
    "thermal": re.compile(r"(tco|tia|temp|cool|therm|fan|pump)", re.I),
    "diagnostics": re.compile(r"(diag|obd|dtc|pid|fault|err|svc)", re.I),
    "actuator_output_candidate": re.compile(r"(vxx_in_vvtc_pwm|pwm|drv|driver|cmd|command|actu|out_)", re.I),
}


def domain_tags(text: str) -> list[str]:
    return sorted(k for k, rx in DOMAIN_PATTERNS.items() if rx.search(text))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def other_node_id(source_key: str, kind: str, name: str) -> str:
    return f"a2l:{source_key}:{kind}:{name}"


def main() -> int:
    raw_hash = sha256_file(INP)
    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    source_info: dict[str, dict] = {}
    rec_counts = Counter()
    sym_counts = Counter()
    functions = []
    char_axis_edges = []
    axis_records = []
    meas_names = defaultdict(dict)
    symbol_records = []

    with gzip.open(INP, "rt", encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            rt = o.get("record_type")
            rec_counts[rt] += 1
            if rt == "symbol":
                r = o["record"]
                src = r["source_key"]
                kind = r["record_kind"]
                sym_counts[kind] += 1
                nid = r["symbol_id"]
                text = " ".join([r.get("name") or "", r.get("desc") or "", " ".join(r.get("functions") or [])])
                nodes[nid] = {
                    "id": nid, "kind": kind, "source_key": src, "name": r.get("name"),
                    "address": r.get("address_hex"), "datatype": r.get("datatype_hint"),
                    "unit": r.get("unit"), "description": r.get("desc") or "",
                    "compu_method": r.get("compu_method"), "record_layout": r.get("record_layout"),
                    "input_quantity": r.get("input_quantity"),
                    "function_count": len(r.get("functions") or []),
                    "domain_tags": domain_tags(text), "symbol_id": r.get("symbol_id"),
                }
                symbol_records.append((src, kind, r))
                if kind == "MEASUREMENT" and r.get("name"):
                    meas_names[src][r["name"]] = nid
                if kind == "AXIS_PTS":
                    axis_records.append((src, r))
                source_info.setdefault(src, {"source_path": r.get("source_path"), "source_sha256": r.get("source_sha256")})
            elif rt == "function":
                functions.append(o)
                src = o.get("source_key"); name = o.get("name")
                nid = other_node_id(src, "FUNCTION", name)
                nodes[nid] = {"id": nid, "kind": "FUNCTION", "source_key": src, "name": name,
                              "domain_tags": domain_tags(name or ""), "evidence_class": "DIRECT_A2L_DECLARATION"}
            elif rt == "characteristic_axis_edge":
                char_axis_edges.append(o)
            elif rt in {"compu_method", "compu_table", "record_layout"}:
                src = o.get("source_key"); name = o.get("name")
                nid = other_node_id(src, rt.upper(), name)
                nodes[nid] = {
                    "id": nid, "kind": rt.upper(), "source_key": src, "name": name,
                    "definition": o.get("definition", {}), "evidence_class": "DIRECT_A2L_DECLARATION",
                }
                source_info.setdefault(src, {"source_sha256": o.get("source_sha256")})

    def add_edge(src, from_id, relation, to_id, src_rec, symbol_id="", note="", evidence_class="DIRECT_A2L_DECLARATION"):
        edges.append({
            "source_key": src, "source_a2l": (source_info.get(src) or {}).get("source_path"),
            "from_node": from_id, "relation": relation, "to_node": to_id,
            "symbol_id": symbol_id, "source_record_type": src_rec,
            "evidence_class": evidence_class, "is_target_proof": False,
            "semantic_equivalence_asserted": False, "note": note,
        })

    name_index = {(src, r.get("name")): r["symbol_id"] for (src, kind, r) in symbol_records}
    address_index = {(src, r.get("address_hex")): r["symbol_id"] for (src, kind, r) in symbol_records if r.get("address_hex")}
    for o in char_axis_edges:
        r = o.get("record", o); src = o.get("source_key")
        ch_name = r.get("characteristic"); ch_addr = r.get("characteristic_address")
        ch_id = (r.get("characteristic_symbol") or {}).get("symbol_id") or name_index.get((src, ch_name)) or address_index.get((src, ch_addr))
        ax = r.get("axis_pts_symbol") or {}
        ax_id = ax.get("symbol_id") or name_index.get((src, ax.get("name"))) or address_index.get((src, ax.get("address_hex")))
        if ch_id and ax_id:
            desc = r.get("axis_descriptor") or {}
            add_edge(src, ch_id, "CHARACTERISTIC_HAS_AXIS", ax_id, "characteristic_axis_edge",
                     symbol_id=ch_id, note=f"axis_index={r.get('axis_index')} attribute={desc.get('attribute')} axis_pts_ref={desc.get('axis_pts_ref')}")

    match_count = 0
    unmatched_axes = []
    for src, r in axis_records:
        iq = r.get("input_quantity")
        if iq and iq in meas_names[src]:
            add_edge(src, r["symbol_id"], "AXIS_INPUT_MEASUREMENT", meas_names[src][iq], "symbol",
                     symbol_id=r["symbol_id"], note=f"exact name match input_quantity={iq}")
            match_count += 1
        else:
            unmatched_axes.append({"source_key": src, "axis": r.get("name"), "input_quantity": iq})

    fn_edge_counts = Counter()
    for o in functions:
        src = o.get("source_key"); name = o.get("name"); d = o.get("definition") or {}
        fn_id = other_node_id(src, "FUNCTION", name)
        for c in d.get("def_characteristics") or []:
            add_edge(src, fn_id, "FUNCTION_DEF_CHARACTERISTIC", f"a2l:{src}:SYMBOL_NAME:{c}", "function")
            fn_edge_counts["FUNCTION_DEF_CHARACTERISTIC"] += 1
        for c in d.get("ref_characteristics") or []:
            add_edge(src, fn_id, "FUNCTION_REF_CHARACTERISTIC", f"a2l:{src}:SYMBOL_NAME:{c}", "function")
            fn_edge_counts["FUNCTION_REF_CHARACTERISTIC"] += 1
        for m in d.get("measurements") or []:
            add_edge(src, fn_id, "FUNCTION_OUT_MEASUREMENT", f"a2l:{src}:SYMBOL_NAME:{m}", "function")
            fn_edge_counts["FUNCTION_OUT_MEASUREMENT"] += 1
        for sf in d.get("sub_functions") or []:
            add_edge(src, fn_id, "FUNCTION_SUB_FUNCTION", other_node_id(src, "FUNCTION", sf), "function")
            fn_edge_counts["FUNCTION_SUB_FUNCTION"] += 1

    for src, kind, r in symbol_records:
        sid = r["symbol_id"]
        for g in r.get("groups") or []:
            add_edge(src, sid, "GROUP_MEMBER", f"a2l:{src}:GROUP:{g}", "symbol", symbol_id=sid)
        for g in r.get("function_list") or []:
            add_edge(src, sid, "FUNCTION_LIST_MEMBER", f"a2l:{src}:FUNCTION_LIST:{g}", "symbol", symbol_id=sid)

    for src, info in source_info.items():
        nid = f"A2L:{src}"
        nodes[nid] = {"id": nid, "kind": "A2L_SOURCE", "source_key": src, "name": src, **info}
    if "M4R-712" in source_info and "M4R-746" in source_info:
        edges.append({"source_key": "M4R-712+M4R-746", "source_a2l": "paired", "from_node": "A2L:M4R-712",
                      "relation": "CORRELATED_VARIANT_PAIR", "to_node": "A2L:M4R-746", "symbol_id": "",
                      "source_record_type": "source_pair", "evidence_class": "SOURCE_PAIRING",
                      "is_target_proof": False, "semantic_equivalence_asserted": False,
                      "note": "Correlated M4R variants, not independent votes."})

    for e in edges:
        if isinstance(e.get("to_node"), str) and ":SYMBOL_NAME:" in e["to_node"]:
            nm = e["to_node"].split(":SYMBOL_NAME:", 1)[1]
            e["to_node"] = name_index.get((e["source_key"], nm), e["to_node"])
            if e["to_node"] in nodes:
                e["symbol_id"] = e["symbol_id"] or e["to_node"]

    domain_counts = defaultdict(lambda: defaultdict(lambda: Counter()))
    function_domain_counts = defaultdict(Counter)
    for n in nodes.values():
        if n.get("kind") in {"CHARACTERISTIC", "AXIS_PTS", "MEASUREMENT"}:
            for d in n.get("domain_tags", []):
                domain_counts[n["source_key"]][d][n["kind"]] += 1
        elif n.get("kind") == "FUNCTION":
            for d in n.get("domain_tags", []):
                function_domain_counts[n["source_key"]][d] += 1
    for k in DOMAIN_PATTERNS:
        for src in ("M4R-712", "M4R-746"):
            _ = domain_counts[src][k]

    ordered_nodes = list(nodes.values())
    ordered_edges = [{"edge_id": f"E{i:06d}", **e} for i, e in enumerate(edges, start=1)]
    cols = ["edge_id","source_key","source_a2l","from_node","relation","to_node","symbol_id","source_record_type","evidence_class","is_target_proof","semantic_equivalence_asserted","note"]
    with OUT_TSV.open("w", encoding="utf-8", newline="") as f:
        f.write("\t".join(cols) + "\n")
        for e in ordered_edges:
            f.write("\t".join(str(e.get(c, "")).replace("\t", " ").replace("\n", " ") for c in cols) + "\n")

    edge_counts = Counter(e["relation"] for e in ordered_edges)
    missing_from = sum(1 for e in ordered_edges if e["from_node"] not in nodes)
    missing_to = sum(1 for e in ordered_edges if e["to_node"] not in nodes)
    missing_targets = [
        {"source_key": e["source_key"], "from_node": e["from_node"], "relation": e["relation"],
         "target_name": e["to_node"].split(":SYMBOL_NAME:", 1)[-1] if ":SYMBOL_NAME:" in e["to_node"] else e["to_node"]}
        for e in ordered_edges if e["to_node"] not in nodes
    ]
    summary = {
        "schema": "ems3110_m4r_calibration_signal_graph_v1",
        "input": {"path": str(INP.relative_to(ROOT)).replace("\\", "/"), "sha256": raw_hash},
        "source_files": source_info,
        "denominator": {
            "input_records": sum(rec_counts.values()), "record_types": dict(rec_counts),
            "symbol_kinds": dict(sym_counts), "nodes": len(ordered_nodes), "edges": len(ordered_edges),
            "edge_relations": dict(edge_counts),
            "axis_to_input_measurement_exact_matches": match_count,
            "axis_to_input_measurement_unmatched": len(unmatched_axes),
            "edges_missing_from_node": missing_from,
            "edges_missing_to_node": missing_to,
        },
        "domain_inventory": {src: {d: dict(domain_counts[src][d]) for d in DOMAIN_PATTERNS} for src in ("M4R-712", "M4R-746")},
        "function_domain_inventory": {src: dict(function_domain_counts[src]) for src in ("M4R-712", "M4R-746")},
        "unresolved": {
            "axes_without_exact_input_measurement": unmatched_axes,
            "missing_target_references": missing_targets,
            "note": "Exact input_quantity-to-MEASUREMENT name joins only; no runtime reader, scheduling, or hardware output boundary is asserted.",
        },
        "evidence_policy": {"all_edges_is_target_proof": False, "semantic_equivalence_asserted": False, "runtime_flow_asserted": False},
        "nodes": ordered_nodes,
        "edges": ordered_edges,
    }
    OUT_JSON.write_text(json.dumps(summary, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({k: summary["denominator"][k] for k in ("input_records","nodes","edges","axis_to_input_measurement_exact_matches","axis_to_input_measurement_unmatched")}, indent=2))
    print("edge_relations", json.dumps(dict(edge_counts), indent=2))
    print("json_bytes", OUT_JSON.stat().st_size, "tsv_bytes", OUT_TSV.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
