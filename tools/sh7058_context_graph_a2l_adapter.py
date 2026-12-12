#!/usr/bin/env python3
"""Build a source-local V6 ASAP2 subgraph without joining it to Stage-4 targets.

This adapter deliberately does not infer target pairing or transfer donor semantics.
It reuses the repository's canonical relational parser and emits a standalone,
provenance-pinned graph suitable for a later, explicitly reviewed Stage-4 import.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from romraider_ref_index import parse_a2l_bytes_relational  # noqa: E402


SCHEMA = "sh7058-a2l-source-local-v1"
EXPECTED_A2L_SHA256 = "6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88"
EXPECTED_HEX_SHA256 = "8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a"
EXPECTED_A2L_GIT_BLOB_SHA1 = "017f82c337667ead4780eb24316eae5420d88d54"
EXPECTED_HEX_GIT_BLOB_SHA1 = "db81a94ee93efe2331c0ac5be02d5f8f89ee4b0d"
EXPECTED_PARSER_GIT_BLOB_SHA1 = "310d6a711b7059ff42d97dd21450c3aff6856ef6"

STAGE4_TARGETS = [
    {
        "image_id": "EL19A",
        "decoded_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "fid": "8CMCKRN5",
        "processor": "SH705822N",
    },
    {
        "image_id": "Qashqai_1TRKH1HN6",
        "decoded_sha256": "6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2",
        "fid": "1TRKH1HN6",
        "processor": "SH705828N",
    },
    {
        "image_id": "14ME6B_20180703",
        "decoded_sha256": "059508601a8c259535446df0e3cc6a0e76676576099ff72e898bab91d5e26354",
        "fid": "2XHK1Q4DP",
        "processor": "SH705828N",
    },
]


def sha256_hex(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob_sha1(raw: bytes) -> str:
    header = f"blob {len(raw)}\0".encode("ascii")
    return hashlib.sha1(header + raw).hexdigest()


def stable_id(kind: str, value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]
    return f"{kind}:{digest}"


def _parser_blob_sha1() -> str:
    parser_path = TOOLS_DIR / "romraider_ref_index.py"
    return git_blob_sha1(parser_path.read_bytes())



def _extract_record_layout_blocks(raw: bytes) -> list[str]:
    """Extract every RECORD_LAYOUT block with whitespace-tolerant ASAP2 end tags.

    Some source A2Ls spell the close marker as '/end  RECORD_LAYOUT'. The
    canonical parser's generic iterator requires one literal space and can
    consequently absorb a following block. This local extractor retains each
    occurrence while leaving the shared parser unchanged.
    """
    text = raw.decode("cp932", errors="replace")
    begin_re = re.compile(r"(?m)^[ \\t]*/begin[ \\t]+RECORD_LAYOUT\\b[ \\t]*")
    end_re = re.compile(r"(?m)^[ \\t]*/end[ \\t]+RECORD_LAYOUT[ \\t\\r]*$")
    blocks: list[str] = []
    cursor = 0
    while True:
        begin = begin_re.search(text, cursor)
        if begin is None:
            break
        end = end_re.search(text, begin.end())
        if end is None:
            blocks.append(text[begin.end():].strip())
            break
        blocks.append(text[begin.end():end.start()].strip())
        cursor = end.end()
    return blocks


def _normalize_record_layouts(blocks: list[str]) -> dict[str, dict[str, Any]]:
    """Normalize unique layout names while raw declaration nodes retain duplicates."""
    layouts: dict[str, dict[str, Any]] = {}
    for block in blocks:
        tokens = block.split()
        if not tokens:
            continue
        name = tokens[0]
        fnc_m = re.search(r"\\bFNC_VALUES\\s+\\d+\\s+(\\S+)\\s+(\\S+)", block)
        ax_x_m = re.search(r"\\bAXIS_PTS_X\\s+\\d+\\s+(\\S+)\\s+(\\S+)", block)
        ax_y_m = re.search(r"\\bAXIS_PTS_Y\\s+\\d+\\s+(\\S+)\\s+(\\S+)", block)
        layouts[name] = {
            "name": name,
            "fnc_datatype": fnc_m.group(1) if fnc_m else None,
            "fnc_index_mode": fnc_m.group(2) if fnc_m else None,
            "axis_x_datatype": ax_x_m.group(1) if ax_x_m else None,
            "axis_y_datatype": ax_y_m.group(1) if ax_y_m else None,
            "raw_block": block,
        }
    return layouts

def build_source_local_graph(
    a2l_raw: bytes,
    a2l_source_path: str,
    companion_hex_raw: bytes,
    companion_hex_path: str,
    *,
    verify_pins: bool = False,
) -> dict[str, Any]:
    """Return deterministic nodes, edges and manifest for V6 source-local A2L data."""
    a2l_sha = sha256_hex(a2l_raw)
    hex_sha = sha256_hex(companion_hex_raw)
    a2l_blob = git_blob_sha1(a2l_raw)
    hex_blob = git_blob_sha1(companion_hex_raw)
    parser_blob = _parser_blob_sha1()

    if verify_pins:
        expected = (
            ("A2L SHA-256", a2l_sha, EXPECTED_A2L_SHA256),
            ("HEX SHA-256", hex_sha, EXPECTED_HEX_SHA256),
            ("A2L Git blob SHA-1", a2l_blob, EXPECTED_A2L_GIT_BLOB_SHA1),
            ("HEX Git blob SHA-1", hex_blob, EXPECTED_HEX_GIT_BLOB_SHA1),
            ("parser Git blob SHA-1", parser_blob, EXPECTED_PARSER_GIT_BLOB_SHA1),
        )
        mismatches = [f"{name}: expected {want}, got {got}" for name, got, want in expected if got != want]
        if mismatches:
            raise ValueError("Pinned source validation failed: " + "; ".join(mismatches))

    parsed = parse_a2l_bytes_relational(a2l_raw, source_path=a2l_source_path)
    if parsed.get("source_sha256") != a2l_sha:
        raise ValueError("Canonical parser source hash does not match the raw A2L bytes")

    # The canonical parser's normalized RECORD_LAYOUT registry is keyed by name.
    # Retain each raw declaration occurrence separately so duplicate declarations
    # are not silently collapsed in this graph adapter.
    raw_layout_blocks = _extract_record_layout_blocks(a2l_raw)
    raw_layout_names = [block.split()[0] for block in raw_layout_blocks if block.split()]
    raw_layout_counts = collections.Counter(raw_layout_names)
    # Correct the canonical parser's name-keyed index for this known ASAP2
    # whitespace variant; raw declaration occurrences remain separate below.
    parsed["record_layouts"] = _normalize_record_layouts(raw_layout_blocks)

    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[str, dict[str, Any]] = {}

    def put_node(node_id: str, node_type: str, **attrs: Any) -> str:
        row = {
            "node_id": node_id,
            "node_type": node_type,
            "evidence_class": "donor",
            "is_target_proof": False,
            "source_path": a2l_source_path,
            "source_sha256": a2l_sha,
            **attrs,
        }
        prior = nodes.get(node_id)
        if prior is not None and prior != row:
            raise ValueError(f"Conflicting node identity: {node_id}")
        nodes[node_id] = row
        return node_id

    def put_edge(relation: str, source_id: str, target_id: str, **attrs: Any) -> None:
        if source_id not in nodes or target_id not in nodes:
            raise ValueError(f"Edge endpoint missing for {relation}: {source_id} -> {target_id}")
        identity = json.dumps(
            [relation, source_id, target_id, attrs],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        edge_id = stable_id("edge", identity)
        row = {
            "edge_id": edge_id,
            "relation": relation,
            "source_id": source_id,
            "target_id": target_id,
            "evidence_class": "donor",
            "is_target_proof": False,
            "source_sha256": a2l_sha,
            **attrs,
        }
        edges[edge_id] = row

    source_node_id = stable_id("a2l_source", a2l_sha + "|" + a2l_source_path)
    put_node(
        source_node_id,
        "A2L_SOURCE",
        schema=SCHEMA,
        source_id=parsed["source_id"],
        byte_order=parsed.get("byte_order"),
        processor_identity=parsed.get("processor_identity"),
        git_blob_sha1=a2l_blob,
        parser="tools/romraider_ref_index.py::parse_a2l_bytes_relational",
        parser_git_blob_sha1=parser_blob,
        target_pairing_status="UNPAIRED",
    )

    hex_node_id = stable_id("donor_hex", hex_sha + "|" + companion_hex_path)
    put_node(
        hex_node_id,
        "SOURCE_COMPANION_HEX",
        source_path=companion_hex_path,
        source_sha256=hex_sha,
        git_blob_sha1=hex_blob,
        donor_pairing_status="USER_CONFIRMED_AND_4_614_EXTENTS_PREVIOUSLY_VALIDATED",
        pairing_evidence_ref="CONTROL/WO65212.md",
        pairing_evidence_note=(
            "2026-11-27 user-confirmed V6 A2L/HEX source assignment; "
            "WO65212 records complete extent validation for 4,614 declarations."
        ),
    )
    put_edge(
        "PAIRED_SOURCE_IMAGE",
        source_node_id,
        hex_node_id,
        pairing_status="USER_CONFIRMED_AND_4_614_EXTENTS_PREVIOUSLY_VALIDATED",
        pairing_evidence_ref="CONTROL/WO65212.md",
    )

    target_node_ids: list[str] = []
    for target in STAGE4_TARGETS:
        target_node_id = stable_id("stage4_target", target["image_id"] + "|" + target["decoded_sha256"])
        target_node_ids.append(target_node_id)
        put_node(
            target_node_id,
            "STAGE4_TARGET_IMAGE",
            image_id=target["image_id"],
            decoded_sha256=target["decoded_sha256"],
            fid=target["fid"],
            processor=target["processor"],
            a2l_pairing_status="UNPAIRED",
        )
        put_edge(
            "UNPAIRED_WITH",
            source_node_id,
            target_node_id,
            pairing_status="UNPAIRED",
            reason="The V6 donor image is distinct from this Stage-4 decoded target image.",
            pairing_evidence_ref="CONTROL/WO65212.md",
        )

    indexes: dict[str, dict[str, list[str]]] = collections.defaultdict(lambda: collections.defaultdict(list))

    def add_declared(node_type: str, name: str, attrs: dict[str, Any]) -> str:
        node_id = stable_id(node_type.lower(), parsed["source_id"] + "|" + name)
        put_node(node_id, node_type, name=name, **attrs)
        indexes[node_type][name].append(node_id)
        put_edge("DECLARES", source_node_id, node_id, declaration_kind=node_type)
        return node_id

    for name, record in sorted(parsed.get("compu_methods", {}).items()):
        node_id = add_declared("COMPU_METHOD", name, {"record": record})
        tab_ref = record.get("compu_tab_ref")
        if tab_ref:
            _add_reference(
                "COMPU_TAB_REF", node_id, "COMPU_TAB", tab_ref, indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha
            )

    for name, record in sorted(parsed.get("compu_tabs", {}).items()):
        add_declared("COMPU_TAB", name, {"record": record})

    canonical_layout_node_ids: dict[str, str] = {}
    for name, record in sorted(parsed.get("record_layouts", {}).items()):
        canonical_layout_node_ids[name] = add_declared("RECORD_LAYOUT", name, {"record": record})

    for declaration_index, block in enumerate(raw_layout_blocks):
        tokens = block.split()
        if not tokens:
            continue
        layout_name = tokens[0]
        declaration_id = stable_id(
            "record_layout_declaration",
            parsed["source_id"] + "|" + str(declaration_index) + "|" + block,
        )
        put_node(
            declaration_id,
            "RECORD_LAYOUT_DECLARATION",
            declaration_index=declaration_index,
            name=layout_name,
            raw_block=block,
            parser_index_status=(
                "NAME_KEYED_INDEX_COLLAPSES_DUPLICATE_DECLARATIONS"
                if raw_layout_counts[layout_name] > 1 and layout_name in canonical_layout_node_ids
                else "INDEXED"
                if layout_name in canonical_layout_node_ids
                else "NOT_INDEXED"
            ),
        )
        put_edge("DECLARES", source_node_id, declaration_id, declaration_kind="RECORD_LAYOUT_DECLARATION")
        canonical_id = canonical_layout_node_ids.get(layout_name)
        if canonical_id is not None:
            put_edge(
                "CANONICAL_PARSE_INDEX",
                declaration_id,
                canonical_id,
                raw_reference=layout_name,
                resolution_status=(
                    "NAME_KEYED_INDEX_COLLAPSES_DUPLICATE_DECLARATIONS"
                    if raw_layout_counts[layout_name] > 1
                    else "RESOLVED"
                ),
                declaration_occurrences=raw_layout_counts[layout_name],
            )
        else:
            unresolved_id = stable_id("unresolved_record_layout", parsed["source_id"] + "|" + layout_name)
            if unresolved_id not in nodes:
                put_node(
                    unresolved_id,
                    "UNRESOLVED_REFERENCE",
                    expected_kind="RECORD_LAYOUT",
                    reference_name=layout_name,
                    resolution_status="UNRESOLVED",
                )
            put_edge(
                "CANONICAL_PARSE_INDEX",
                declaration_id,
                unresolved_id,
                raw_reference=layout_name,
                resolution_status="UNRESOLVED",
            )

    for name, record in sorted(parsed.get("functions", {}).items()):
        add_declared("FUNCTION", name, {"record": record})

    for name, record in sorted(parsed.get("groups", {}).items()):
        add_declared("GROUP", name, {"record": record})

    # Symbol identities come from parser record IDs, not address/name, preserving duplicates.
    node_for_symbol_id: dict[str, str] = {}
    for symbol in parsed.get("symbols", []):
        symbol_id = str(symbol["symbol_id"])
        node_id = stable_id("a2l_symbol", symbol_id)
        put_node(node_id, "A2L_SYMBOL", symbol=symbol, symbol_record_id=symbol_id)
        node_for_symbol_id[symbol_id] = node_id
        indexes["A2L_SYMBOL"][str(symbol.get("name", ""))].append(node_id)
        put_edge("DECLARES", source_node_id, node_id, declaration_kind=symbol.get("record_kind"))

    for symbol in parsed.get("symbols", []):
        node_id = node_for_symbol_id[str(symbol["symbol_id"])]
        _add_reference(
            "USES_COMPU_METHOD", node_id, "COMPU_METHOD", symbol.get("compu_method"),
            indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha,
        )
        _add_reference(
            "USES_RECORD_LAYOUT", node_id, "RECORD_LAYOUT", symbol.get("record_layout"),
            indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha,
        )
        _add_reference(
            "USES_COMPU_TAB", node_id, "COMPU_TAB", symbol.get("compu_tab_ref"),
            indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha,
        )

        for axis in symbol.get("axes") or []:
            axis_idx = int(axis.get("axis_index", 0))
            axis_node_id = stable_id("axis_descr", str(symbol["symbol_id"]) + "|" + str(axis_idx))
            put_node(axis_node_id, "AXIS_DESCR", parent_symbol_record_id=symbol["symbol_id"], axis=axis)
            put_edge("HAS_AXIS_DESCR", node_id, axis_node_id, axis_index=axis_idx)
            _add_reference(
                "AXIS_PTS_REF", axis_node_id, "A2L_SYMBOL", axis.get("axis_pts_ref"),
                indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha,
                expected_record_kind="AXIS_PTS",
            )

        for function_name in symbol.get("function_list") or []:
            _add_reference(
                "FUNCTION_LIST_MEMBER_OF", node_id, "FUNCTION", function_name,
                indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha,
            )

    for function_name, function in sorted(parsed.get("functions", {}).items()):
        function_id = indexes["FUNCTION"][function_name][0]
        for relation, field in (
            ("DEF_CHARACTERISTIC", "def_characteristics"),
            ("REF_CHARACTERISTIC", "ref_characteristics"),
            ("FUNCTION_MEASUREMENT", "measurements"),
        ):
            for symbol_name in function.get(field, []):
                _add_reference(
                    relation, function_id, "A2L_SYMBOL", symbol_name,
                    indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha,
                )
        for child_name in function.get("sub_functions", []):
            _add_reference(
                "SUB_FUNCTION", function_id, "FUNCTION", child_name,
                indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha,
            )

    for group_name, group in sorted(parsed.get("groups", {}).items()):
        group_id = indexes["GROUP"][group_name][0]
        for relation, field in (
            ("GROUP_REF_CHARACTERISTIC", "ref_characteristics"),
            ("GROUP_REF_MEASUREMENT", "ref_measurements"),
            ("SUB_GROUP", "sub_groups"),
        ):
            target_kind = "GROUP" if field == "sub_groups" else "A2L_SYMBOL"
            for ref_name in group.get(field, []):
                _add_reference(
                    relation, group_id, target_kind, ref_name,
                    indexes, nodes, put_node, put_edge, a2l_source_path, a2l_sha,
                )

    for edge in edges.values():
        if edge["source_id"] not in nodes or edge["target_id"] not in nodes:
            raise ValueError(f"Invalid edge endpoint: {edge['edge_id']}")
    target_edges = [e for e in edges.values() if e["relation"] == "UNPAIRED_WITH"]
    if len(target_edges) != len(STAGE4_TARGETS) or any(e.get("pairing_status") != "UNPAIRED" for e in target_edges):
        raise ValueError("Stage-4 target pairing boundary was not preserved")
    if any(e["relation"] == "PAIRED_SOURCE_IMAGE" and e["target_id"] in target_node_ids for e in edges.values()):
        raise ValueError("A donor source-pair edge must not target a Stage-4 image")

    symbols_by_kind = collections.Counter(s.get("record_kind", "UNKNOWN") for s in parsed.get("symbols", []))
    axis_descr_count = sum(len(s.get("axes") or []) for s in parsed.get("symbols", []))
    unresolved_count = sum(1 for n in nodes.values() if n["node_type"] == "UNRESOLVED_REFERENCE")

    manifest = {
        "schema": SCHEMA,
        "graph_scope": "SOURCE_LOCAL_DONOR_A2L_ONLY",
        "stage4_graph_imported": False,
        "source": {
            "source_id": parsed["source_id"],
            "a2l_path": a2l_source_path,
            "a2l_size_bytes": len(a2l_raw),
            "a2l_sha256": a2l_sha,
            "a2l_git_blob_sha1": a2l_blob,
            "byte_order": parsed.get("byte_order"),
            "processor_identity": parsed.get("processor_identity"),
            "parser": "tools/romraider_ref_index.py::parse_a2l_bytes_relational",
            "parser_git_blob_sha1": parser_blob,
        },
        "source_companion": {
            "hex_path": companion_hex_path,
            "hex_size_bytes": len(companion_hex_raw),
            "hex_sha256": hex_sha,
            "hex_git_blob_sha1": hex_blob,
            "pairing_status": "USER_CONFIRMED_AND_4_614_EXTENTS_PREVIOUSLY_VALIDATED",
            "evidence_ref": "CONTROL/WO65212.md",
        },
        "stage4_target_associations": [
            {
                **target,
                "a2l_pairing_status": "UNPAIRED",
                "reason": "The V6 donor image is distinct from this Stage-4 decoded target image.",
            }
            for target in STAGE4_TARGETS
        ],
        "counts": {
            "nodes": len(nodes),
            "edges": len(edges),
            "symbols": len(parsed.get("symbols", [])),
            "symbols_by_record_kind": dict(sorted(symbols_by_kind.items())),
            "axis_descr": axis_descr_count,
            "compu_methods": len(parsed.get("compu_methods", {})),
            "compu_tabs": len(parsed.get("compu_tabs", {})),
            "record_layouts": len(parsed.get("record_layouts", {})),
            "record_layout_declarations": len(raw_layout_blocks),
            "record_layout_unique_declaration_names": len(set(raw_layout_names)),
            "record_layout_declaration_names": raw_layout_names,
            "record_layout_duplicate_declarations": {
                name: count for name, count in sorted(raw_layout_counts.items()) if count > 1
            },
            "functions": len(parsed.get("functions", {})),
            "groups": len(parsed.get("groups", {})),
            "unresolved_reference_nodes": unresolved_count,
            "stage4_target_associations": len(STAGE4_TARGETS),
            "stage4_target_associations_unpaired": len(target_edges),
        },
        "duplicate_addresses": parsed.get("duplicate_addresses", {}),
        "interpretation_constraints": [
            "All A2L declarations and relations are source-local donor metadata.",
            "Every node and edge is marked evidence_class=donor and is_target_proof=false.",
            "V6 A2L-to-companion-HEX pairing is user-confirmed and has prior 4,614/4,614 extent validation.",
            "The V6 A2L remains UNPAIRED to EL19A, Qashqai and 14ME6B Stage-4 images.",
            "No target object, target address, target unit, target name or target scaling is inferred.",
            "This output is a standalone source-local subgraph and is not claimed to be imported into the missing Stage-4 graph package.",
        ],
    }
    return {
        "nodes": sorted(nodes.values(), key=lambda row: row["node_id"]),
        "edges": sorted(edges.values(), key=lambda row: row["edge_id"]),
        "manifest": manifest,
    }


def _add_reference(
    relation: str,
    source_id: str,
    target_kind: str,
    reference_name: str | None,
    indexes: dict[str, dict[str, list[str]]],
    nodes: dict[str, dict[str, Any]],
    put_node,
    put_edge,
    source_path: str,
    source_sha: str,
    *,
    expected_record_kind: str | None = None,
) -> None:
    if not reference_name:
        return
    candidates = list(indexes.get(target_kind, {}).get(str(reference_name), []))
    if expected_record_kind and target_kind == "A2L_SYMBOL":
        candidates = [
            node_id for node_id in candidates
            if nodes[node_id].get("symbol", {}).get("record_kind") == expected_record_kind
        ]
    if not candidates:
        unresolved_id = stable_id("unresolved_ref", target_kind + "|" + str(reference_name))
        if unresolved_id not in nodes:
            put_node(
                unresolved_id,
                "UNRESOLVED_REFERENCE",
                expected_kind=target_kind,
                reference_name=str(reference_name),
                resolution_status="UNRESOLVED",
                source_path=source_path,
                source_sha256=source_sha,
            )
        put_edge(
            relation,
            source_id,
            unresolved_id,
            raw_reference=str(reference_name),
            resolution_status="UNRESOLVED",
        )
        return
    resolution = "RESOLVED" if len(candidates) == 1 else "AMBIGUOUS_NAME"
    for candidate_id in candidates:
        put_edge(
            relation,
            source_id,
            candidate_id,
            raw_reference=str(reference_name),
            resolution_status=resolution,
            candidate_count=len(candidates),
        )


def write_graph(graph: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "v6_a2l_source_local_nodes.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for row in graph["nodes"]:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    with (out_dir / "v6_a2l_source_local_edges.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for row in graph["edges"]:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    (out_dir / "v6_a2l_source_local_manifest.json").write_text(
        json.dumps(graph["manifest"], ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    summary = graph["manifest"]
    (out_dir / "README.md").write_text(
        "# V6 A2L source-local Stage-4 adapter output\n\n"
        f"- Nodes: {summary['counts']['nodes']}\n"
        f"- Edges: {summary['counts']['edges']}\n"
        f"- Symbols: {summary['counts']['symbols']}\n"
        f"- Target associations: {summary['counts']['stage4_target_associations_unpaired']} UNPAIRED\n"
        "- Scope: source-local donor metadata only; no Stage-4 graph import or target semantic promotion.\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--a2l", default="EVIDENCE/64811000p2_m.a2l")
    parser.add_argument("--source-hex", default="EVIDENCE/64810223F121200000.hex")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    root = args.repo_root.resolve()
    a2l_path = root / args.a2l
    hex_path = root / args.source_hex
    if not a2l_path.is_file() or not hex_path.is_file():
        raise FileNotFoundError(f"Required V6 source pair member missing: {a2l_path} / {hex_path}")

    graph = build_source_local_graph(
        a2l_path.read_bytes(),
        args.a2l,
        hex_path.read_bytes(),
        args.source_hex,
        verify_pins=True,
    )
    write_graph(graph, args.out_dir.resolve())
    print(json.dumps(graph["manifest"]["counts"], sort_keys=True))
    print(json.dumps({
        "a2l_sha256": graph["manifest"]["source"]["a2l_sha256"],
        "hex_sha256": graph["manifest"]["source_companion"]["hex_sha256"],
        "target_pairing": "UNPAIRED",
        "stage4_graph_imported": False,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
