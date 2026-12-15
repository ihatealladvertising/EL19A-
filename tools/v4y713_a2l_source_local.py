#!/usr/bin/env python3
"""Source-scoped V4Y713 FCC A2L ingestion and bounded M4R comparison.

Uses the canonical romraider_ref_index parser. No calibration image is paired
with V4Y713: the uploaded S19 family identifies V6 version 7V4YHZEB2, while
this A2L identifies 7V4Y9VE9.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import gzip
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from romraider_ref_index import parse_a2l_bytes_relational, _iter_a2l_blocks, _strip_subblocks

SOURCE_KEY = "V4Y713-FCC"
SOURCE_PATH = "upload/4y713/64601000_m3.a2l"
M4R_JSONL = "EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_relational_a2l_v1.jsonl.gz"
M4R_TARGET_JOIN = "EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_el19a_target_join_v1.tsv.gz"
M4R_AXIS_CATALOGUE = "EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_axis_catalogue_v1.tsv.gz"
V6_A2L = "EVIDENCE/64811000p2_m.a2l"
JUKE_A2L = "EVIDENCE/RFCC_2XHK19BDF1.a2l"
V6_GRAPH_NODES = "tmp/v6-a2l-source-local/v6_a2l_source_local_nodes.jsonl"
V6_GRAPH_MANIFEST = "tmp/v6-a2l-source-local/v6_a2l_source_local_manifest.json"
EXPECTED_GIT_BLOB = "10c31082eb13e9582fd80f4a34f3ea39c6b49efb"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def record_layout_declarations(raw: bytes) -> list[dict]:
    text = raw.decode("cp932", errors="replace")
    begin = re.compile(r"(?m)^[ \t]*/begin[ \t]+RECORD_LAYOUT\b[ \t]*")
    end = re.compile(r"(?m)^[ \t]*/end[ \t]+RECORD_LAYOUT[ \t\r]*$")
    rows, cursor = [], 0
    while True:
        m = begin.search(text, cursor)
        if not m:
            break
        e = end.search(text, m.end())
        if not e:
            rows.append({"declaration_index": len(rows), "raw_block": text[m.end():].strip(), "parse_status": "UNTERMINATED"})
            break
        block = text[m.end():e.start()].strip()
        tokens = block.split()
        if tokens:
            rows.append({"declaration_index": len(rows), "name": tokens[0], "raw_block": block, "parse_status": "RAW_RETAINED"})
        cursor = e.end()
    return rows


def normalize_record_layouts(rows: list[dict]) -> dict[str, dict]:
    """Index every raw RECORD_LAYOUT declaration using whitespace-tolerant block extraction.

    Mirrors the bounded V6 source-local adapter correction. The canonical parser
    remains unchanged; raw declaration occurrences are retained separately.
    """
    layouts = {}
    for row in rows:
        block = row.get("raw_block") or ""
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


def norm_desc(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()

def inverse_rat_func(method: dict | None) -> dict | None:
    if not method or method.get('conversion_type') != 'RAT_FUNC':
        return None
    coeffs = method.get('coeffs') or []
    if len(coeffs) != 6:
        return None
    a, b, c, d, e, f = coeffs
    if a == 0 and d == 0 and e == 0 and b != 0 and f != 0:
        return {'raw_to_physical_formula': f'(raw*{f:g}-{c:g})/{b:g}',
                'scale': f / b, 'offset': -c / b, 'unit': method.get('unit', '')}
    return {'raw_to_physical_formula': None, 'scale': None, 'offset': None,
            'unit': method.get('unit', ''), 'status': 'NON_AFFINE_OR_NON_INVERTIBLE'}


def enrich_fixed_axis_descriptors(raw: bytes, symbols: list[dict], compu_methods: dict) -> list[dict]:
    """Decode inline fixed-axis vectors and apply the inverse affine RAT_FUNC when supported."""
    text = raw.decode("cp932", errors="replace")
    chars = list(_iter_a2l_blocks(text, "CHARACTERISTIC"))
    by_index = {}
    for symbol in symbols:
        if symbol.get("record_kind") != "CHARACTERISTIC":
            continue
        match = re.search(r":CHARACTERISTIC:(\d+):", str(symbol.get("symbol_id", "")))
        if match:
            by_index[int(match.group(1))] = symbol
    catalogue = []
    number = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
    for char_index, block in enumerate(chars):
        symbol = by_index.get(char_index)
        if symbol is None:
            continue
        _head, axis_blocks = _strip_subblocks(block, "AXIS_DESCR")
        for axis_index, axis_block in enumerate(axis_blocks):
            axes = symbol.get("axes") or []
            if axis_index >= len(axes):
                continue
            axis = axes[axis_index]
            mode, params, values = None, [], []
            match = re.search(r"\bFIX_AXIS_PAR_DIST\s+(" + number + r")\s+(" + number + r")\s+(\d+)", axis_block)
            if match:
                mode = "FIX_AXIS_PAR_DIST"
                params = [match.group(1), match.group(2), match.group(3)]
                start_value, step, count = map(float, params)
                values = [format(start_value + i * step, ".12g") for i in range(int(count))]
            else:
                match = re.search(r"\bFIX_AXIS_PAR\s+(" + number + r")\s+(" + number + r")\s+(\d+)", axis_block)
                if match:
                    mode = "FIX_AXIS_PAR"
                    params = [match.group(1), match.group(2), match.group(3)]
                    start_value, step, count = map(float, params)
                    values = [format(start_value + i * step, ".12g") for i in range(int(count))]
                else:
                    match = re.search(r"\bFIX_AXIS_PAR_LIST\s+((?:" + number + r"\s*)+)", axis_block)
                    if match:
                        mode = "FIX_AXIS_PAR_LIST"
                        values = re.findall(number, match.group(1))
                        params = list(values)

            method = compu_methods.get(axis.get("compu_method") or "")
            inverse = inverse_rat_func(method)
            physical_values = None
            if values and inverse and inverse.get("raw_to_physical_formula"):
                physical_values = [float(value) * inverse["scale"] + inverse["offset"] for value in values]

            if mode:
                axis["fixed_axis_mode"] = mode
                axis["fixed_axis_parameters_raw"] = params
                axis["fixed_axis_raw_values"] = values
                axis["fixed_axis_value_count"] = len(values)
                axis["fixed_axis_count_matches_max_points"] = (
                    len(values) == axis.get("max_points") if axis.get("max_points") is not None else None
                )
                axis["fixed_axis_values_semantics"] = "A2L_FIXED_AXIS_INTERNAL_VALUES; INVERSE_AFFINE_RAT_FUNC_APPLIED_WHEN_SUPPORTED"
                axis["fixed_axis_physical_values"] = physical_values
                axis["fixed_axis_conversion"] = inverse

            catalogue.append({
                "characteristic_name": symbol.get("name"),
                "characteristic_address": symbol.get("address_hex"),
                "axis_index": axis_index,
                "axis_attribute": axis.get("attribute"),
                "input_quantity": axis.get("input_quantity"),
                "compu_method": axis.get("compu_method"),
                "unit": axis.get("unit"),
                "max_points": axis.get("max_points"),
                "axis_pts_ref": axis.get("axis_pts_ref"),
                "fixed_axis_mode": mode or "",
                "fixed_axis_parameters_raw": json.dumps(params),
                "fixed_axis_raw_values": json.dumps(values),
                "fixed_axis_physical_values": json.dumps(physical_values) if physical_values is not None else "",
                "raw_to_physical_formula": (inverse or {}).get("raw_to_physical_formula") or "",
                "raw_to_physical_scale": (inverse or {}).get("scale"),
                "raw_to_physical_offset": (inverse or {}).get("offset"),
                "conversion_unit": (inverse or {}).get("unit") or axis.get("unit") or "",
                "fixed_axis_value_count": len(values),
                "fixed_axis_count_matches_max_points": axis.get("fixed_axis_count_matches_max_points"),
                "is_target_proof": False,
            })
    return catalogue




def load_v6_source_local_graph(nodes_path: Path, manifest_path: Path) -> tuple[list[dict], dict, dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    symbols, methods, source_nodes = [], {}, []
    with nodes_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            node = json.loads(line)
            kind = node.get("node_type")
            if kind == "A2L_SOURCE":
                source_nodes.append(node)
            elif kind == "A2L_SYMBOL":
                symbols.append(node.get("symbol") or {})
            elif kind == "COMPU_METHOD":
                record = node.get("record") or {}
                if record.get("name"):
                    methods[record["name"]] = record
    if len(source_nodes) != 1:
        raise RuntimeError(f"Expected one V6 A2L source node, found {len(source_nodes)}")
    return symbols, methods, {"manifest": manifest, "source_node": source_nodes[0]}


def exact_physical_axis_matches(v4y_axes: list[dict], donor_axes: list[dict], donor_key: str) -> list[dict]:
    def unit_key(value):
        unit = (value or "").strip().lower()
        if unit in ("℃", "°c", "degc"):
            return "celsius"
        if unit in ("rpm", "r/min"):
            return "rpm"
        return unit.replace(" ", "")
    matches = []
    for va in v4y_axes:
        if va.get("axis_attribute") != "FIX_AXIS" or not va.get("fixed_axis_physical_values"):
            continue
        vvalues = json.loads(va["fixed_axis_physical_values"])
        vunit = unit_key(va.get("unit"))
        vcount = int(va.get("max_points") or 0)
        if not vunit or not vvalues:
            continue
        for da in donor_axes:
            if da.get("axis_attribute") != "FIX_AXIS" or not da.get("fixed_axis_physical_values"):
                continue
            if unit_key(da.get("unit")) != vunit or int(da.get("max_points") or 0) != vcount:
                continue
            dvalues = json.loads(da["fixed_axis_physical_values"])
            if len(dvalues) != len(vvalues) or not all(abs(float(a)-float(b)) <= 1e-6 for a,b in zip(vvalues,dvalues)):
                continue
            matches.append({
                "v4y713_characteristic": va["characteristic_name"],
                "v4y713_characteristic_address": va["characteristic_address"],
                "v4y713_axis_index": va["axis_index"],
                "v4y713_axis_unit": va["unit"],
                "v4y713_axis_raw_values": va["fixed_axis_raw_values"],
                "v4y713_axis_physical_values": va["fixed_axis_physical_values"],
                "v4y713_axis_formula": va["raw_to_physical_formula"],
                "donor_source": donor_key,
                "donor_characteristic": da["characteristic_name"],
                "donor_characteristic_address": da["characteristic_address"],
                "donor_axis_index": da["axis_index"],
                "donor_axis_unit": da["unit"],
                "donor_axis_compu_method": da["compu_method"],
                "donor_axis_raw_values": da["fixed_axis_raw_values"],
                "donor_axis_physical_values": da["fixed_axis_physical_values"],
                "donor_axis_formula": da["raw_to_physical_formula"],
                "match_class": "EXACT_PHYSICAL_VECTOR_AND_UNIT_AND_POINT_COUNT",
                "is_target_proof": False,
            })
    return matches


def jsonl_gzip(path: Path, rows: list[dict]) -> None:
    buf = io.StringIO()
    for row in rows:
        buf.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, compresslevel=9, mtime=0) as gz:
            gz.write(buf.getvalue().encode("utf-8"))


def tsv_gzip(path: Path, rows: list[dict], fields: list[str]) -> None:
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fields, delimiter="\t", lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, compresslevel=9, mtime=0) as gz:
            gz.write(buf.getvalue().encode("utf-8"))


def load_m4r_symbols(path: Path) -> list[dict]:
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            item = json.loads(line)
            if item.get("record_type") == "symbol":
                rec = item.get("record") or {}
                rec["source_key"] = item.get("source_key", "")
                rows.append(rec)
    return rows


def run(a2l_path: Path, m4r_path: Path, m4r_join_path: Path, m4r_axis_path: Path, v6_nodes_path: Path, v6_manifest_path: Path, v6_a2l_path: Path, juke_a2l_path: Path, out_dir: Path) -> dict:
    raw = a2l_path.read_bytes()
    source_sha = sha256(raw)
    blob_sha = git_blob_sha1(raw)
    if blob_sha != EXPECTED_GIT_BLOB:
        raise RuntimeError(f"V4Y713 A2L Git blob mismatch: {blob_sha}")
    parsed = parse_a2l_bytes_relational(raw, source_path=SOURCE_PATH)
    if parsed.get("source_sha256") != source_sha:
        raise RuntimeError("Canonical parser source hash mismatch")

    layouts = record_layout_declarations(raw)
    layout_counts = Counter(row.get("name", "") for row in layouts if row.get("name"))
    # Repair the canonical parser's known whitespace-sensitive layout index locally.
    # Raw declaration rows remain separately emitted, so no source occurrence is lost.
    parsed["record_layouts"] = normalize_record_layouts(layouts)
    symbols = parsed.get("symbols", [])
    axis_catalogue = enrich_fixed_axis_descriptors(raw, symbols, parsed.get("compu_methods", {}))
    symbol_counts = Counter(s.get("record_kind", "UNKNOWN") for s in symbols)
    rows = [{
        "record_type": "source",
        "source_key": SOURCE_KEY,
        "source_path": SOURCE_PATH,
        "source_sha256": source_sha,
        "git_blob_sha1": blob_sha,
        "processor_identity": parsed.get("processor_identity"),
        "byte_order": parsed.get("byte_order"),
        "version": "7V4Y9VE9",
        "project": "TK_X91_EUR_VC",
        "evidence_class": "donor",
        "is_target_proof": False,
        "sh705x_compatible": True,
    }]

    for symbol in symbols:
        rec = dict(symbol)
        rec.update({"source_key": SOURCE_KEY, "evidence_class": "donor",
                    "is_target_proof": False, "sh705x_compatible": True})
        rows.append({"record_type": "symbol", "source_key": SOURCE_KEY, "record": rec,
                     "is_target_proof": False})
    for collection, kind in [
        ("compu_methods", "compu_method"), ("compu_tabs", "compu_table"),
        ("record_layouts", "record_layout"), ("functions", "function"), ("groups", "group")
    ]:
        for name, definition in sorted(parsed.get(collection, {}).items()):
            rows.append({"record_type": kind, "source_key": SOURCE_KEY, "name": name,
                         "definition": definition, "source_sha256": source_sha,
                         "evidence_class": "donor", "is_target_proof": False})
    for decl in layouts:
        rows.append({"record_type": "record_layout_declaration", "source_key": SOURCE_KEY,
                     **decl, "source_sha256": source_sha, "evidence_class": "donor",
                     "is_target_proof": False})

    axis_by_name = {s.get("name"): s for s in symbols if s.get("record_kind") == "AXIS_PTS"}
    for symbol in symbols:
        if symbol.get("record_kind") == "CHARACTERISTIC":
            for axis in symbol.get("axes") or []:
                if axis.get("fixed_axis_mode"):
                    rows.append({"record_type": "fixed_axis_vector", "source_key": SOURCE_KEY,
                                 "characteristic_name": symbol.get("name"),
                                 "characteristic_address": symbol.get("address_hex"),
                                 "axis_descriptor": axis, "evidence_class": "donor",
                                 "is_target_proof": False})
    for char in (s for s in symbols if s.get("record_kind") == "CHARACTERISTIC"):
        for axis_index, axis in enumerate(char.get("axes") or []):
            axis_name = axis.get("axis_pts_ref")
            rows.append({
                "record_type": "characteristic_axis_edge", "source_key": SOURCE_KEY,
                "characteristic_symbol_id": char.get("symbol_id"),
                "characteristic_name": char.get("name"),
                "characteristic_address": char.get("address_hex"),
                "axis_index": axis_index, "axis_descriptor": axis,
                "axis_pts_symbol": axis_by_name.get(axis_name),
                "resolution_status": "RESOLVED" if axis_name in axis_by_name else ("NO_AXIS_PTS_REF" if not axis_name else "UNRESOLVED"),
                "evidence_class": "donor", "is_target_proof": False,
            })

    m4r = load_m4r_symbols(m4r_path)
    m4r_by_kind_name = defaultdict(list)
    m4r_by_kind = defaultdict(list)
    for rec in m4r:
        m4r_by_kind_name[(rec.get("record_kind"), rec.get("name"))].append(rec)
        m4r_by_kind[rec.get("record_kind")].append(rec)

    exact_rows = []
    for symbol in symbols:
        for donor in m4r_by_kind_name.get((symbol.get("record_kind"), symbol.get("name")), []):
            exact_rows.append({
                "v4y713_kind": symbol.get("record_kind"), "v4y713_name": symbol.get("name"),
                "v4y713_address": symbol.get("address_hex"), "m4r_source": donor.get("source_key"),
                "m4r_name": donor.get("name"), "m4r_address": donor.get("address_hex"),
                "match_class": "EXACT_KIND_AND_NAME_ONLY", "is_target_proof": False,
            })

    # Description similarity is a candidate generator only. Restrict to CHARACTERISTIC
    # records and keep the top three matches per source symbol for manual review.
    desc_rows = []
    m4r_chars = m4r_by_kind.get("CHARACTERISTIC", [])
    m4r_desc_tokens = []
    token_index = defaultdict(set)
    for donor_index, donor in enumerate(m4r_chars):
        toks = set(norm_desc(donor.get("desc")).split())
        m4r_desc_tokens.append(toks)
        for token in toks:
            if len(token) >= 3:
                token_index[token].add(donor_index)
    for symbol in (s for s in symbols if s.get("record_kind") == "CHARACTERISTIC"):
        q = norm_desc(symbol.get("desc"))
        q_tokens = set(q.split())
        if len(q) < 8 or not q_tokens:
            continue
        candidate_ids = set()
        for token in q_tokens:
            if len(token) >= 3:
                candidate_ids.update(token_index.get(token, ()))
        shortlist = []
        for donor_index in candidate_ids:
            d_tokens = m4r_desc_tokens[donor_index]
            union = q_tokens | d_tokens
            jaccard = len(q_tokens & d_tokens) / len(union) if union else 0.0
            if jaccard >= 0.12:
                shortlist.append((jaccard, donor_index))
        shortlist.sort(key=lambda x: (-x[0], m4r_chars[x[1]].get("source_key", ""), m4r_chars[x[1]].get("name", "")))
        scored = []
        for _jaccard, donor_index in shortlist[:80]:
            donor = m4r_chars[donor_index]
            d = norm_desc(donor.get("desc"))
            score = difflib.SequenceMatcher(None, q, d, autojunk=False).ratio()
            if score >= 0.48:
                scored.append((score, donor))
        for score, donor in sorted(scored, key=lambda x: (-x[0], x[1].get("source_key", ""), x[1].get("name", "")))[:3]:
            desc_rows.append({
                "v4y713_name": symbol.get("name"), "v4y713_description": symbol.get("desc"),
                "v4y713_address": symbol.get("address_hex"), "v4y713_char_type": symbol.get("char_type"),
                "v4y713_axis_count": len(symbol.get("axes") or []),
                "v4y713_axis_inputs": ",".join(str(a.get("input_quantity") or "") for a in (symbol.get("axes") or [])),
                "m4r_source": donor.get("source_key"), "m4r_name": donor.get("name"),
                "m4r_description": donor.get("desc"), "m4r_address": donor.get("address_hex"),
                "m4r_char_type": donor.get("char_type"), "m4r_axis_count": len(donor.get("axes") or []),
                "m4r_axis_inputs": ",".join(str(a.get("input_quantity") or "") for a in (donor.get("axes") or [])),
                "description_similarity": round(score, 5),
                "match_class": "DESCRIPTION_CANDIDATE_NOT_SEMANTIC_EQUIVALENCE",
                "is_target_proof": False,
            })

    out_dir.mkdir(parents=True, exist_ok=True)
    rel_path = out_dir / "v4y713_a2l_relational_v1.jsonl.gz"
    exact_path = out_dir / "v4y713_m4r_exact_name_crosswalk_v1.tsv.gz"
    desc_path = out_dir / "v4y713_m4r_description_candidates_v1.tsv.gz"
    axis_path = out_dir / "v4y713_axis_descriptor_catalogue_v1.tsv.gz"
    bridge_path = out_dir / "v4y713_m4r_el19a_target_candidate_bridge_v1.tsv.gz"
    jsonl_gzip(rel_path, rows)
    exact_fields = ["v4y713_kind", "v4y713_name", "v4y713_address", "m4r_source", "m4r_name", "m4r_address", "match_class", "is_target_proof"]
    desc_fields = ["v4y713_name", "v4y713_description", "v4y713_address", "v4y713_char_type", "v4y713_axis_count", "v4y713_axis_inputs", "m4r_source", "m4r_name", "m4r_description", "m4r_address", "m4r_char_type", "m4r_axis_count", "m4r_axis_inputs", "description_similarity", "match_class", "is_target_proof"]
    tsv_gzip(exact_path, exact_rows, exact_fields)
    tsv_gzip(desc_path, desc_rows, desc_fields)
    axis_fields = ["characteristic_name", "characteristic_address", "axis_index", "axis_attribute",
                   "input_quantity", "compu_method", "unit", "max_points", "axis_pts_ref",
                   "fixed_axis_mode", "fixed_axis_parameters_raw", "fixed_axis_raw_values",
                   "fixed_axis_physical_values", "raw_to_physical_formula", "raw_to_physical_scale",
                   "raw_to_physical_offset", "conversion_unit", "fixed_axis_value_count",
                   "fixed_axis_count_matches_max_points", "is_target_proof"]
    tsv_gzip(axis_path, axis_catalogue, axis_fields)
    rpm_axes = [x for x in axis_catalogue if x.get("axis_attribute") == "FIX_AXIS" and
                str(x.get("unit") or "").lower() in ("rpm", "r/min")]
    coolant_axes = [x for x in axis_catalogue if x.get("axis_attribute") == "FIX_AXIS" and
                    str(x.get("unit") or "").lower() in ("℃", "°c", "degc")]
    rpm_path = out_dir / "v4y713_rpm_fixed_axis_catalogue_v1.tsv.gz"
    coolant_path = out_dir / "v4y713_coolant_fixed_axis_catalogue_v1.tsv.gz"
    tsv_gzip(rpm_path, rpm_axes, axis_fields)
    tsv_gzip(coolant_path, coolant_axes, axis_fields)

    m4r_axis_rows = []
    with gzip.open(m4r_axis_path, "rt", encoding="utf-8", newline="") as stream:
        m4r_axis_rows = list(csv.DictReader(stream, delimiter=chr(9)))
    def norm_unit(unit):
        u = (unit or "").strip().lower()
        if u in ("℃", "°c", "degc"):
            return "celsius"
        if u in ("rpm", "r/min"):
            return "rpm"
        return u.replace(" ", "")
    exact_axis_rows = []
    fixed_with_values = [x for x in axis_catalogue if x.get("axis_attribute") == "FIX_AXIS" and x.get("fixed_axis_physical_values")]
    for vaxis in fixed_with_values:
        vvalues = json.loads(vaxis["fixed_axis_physical_values"])
        vunit = norm_unit(vaxis.get("unit"))
        vcount = int(vaxis.get("max_points") or 0)
        if not vunit or not vvalues:
            continue
        for maxis in m4r_axis_rows:
            if norm_unit(maxis.get("conversion_unit")) != vunit:
                continue
            if int(maxis.get("max_points") or 0) != vcount:
                continue
            try:
                mvalues = json.loads(maxis.get("physical_values") or "null")
            except json.JSONDecodeError:
                continue
            if not mvalues or len(mvalues) != len(vvalues):
                continue
            if all(abs(float(a) - float(b)) <= 1e-6 for a, b in zip(vvalues, mvalues)):
                exact_axis_rows.append({
                    "v4y713_characteristic": vaxis["characteristic_name"],
                    "v4y713_characteristic_address": vaxis["characteristic_address"],
                    "v4y713_axis_index": vaxis["axis_index"],
                    "v4y713_axis_unit": vaxis["unit"],
                    "v4y713_axis_compu_method": vaxis["compu_method"],
                    "v4y713_axis_raw_values": vaxis["fixed_axis_raw_values"],
                    "v4y713_axis_physical_values": vaxis["fixed_axis_physical_values"],
                    "v4y713_axis_formula": vaxis["raw_to_physical_formula"],
                    "v4y713_axis_input_quantity": vaxis["input_quantity"],
                    "m4r_source": maxis.get("source_key"),
                    "m4r_axis_name": maxis.get("axis_name"),
                    "m4r_axis_description": maxis.get("axis_description"),
                    "m4r_axis_address": maxis.get("axis_address"),
                    "m4r_axis_unit": maxis.get("conversion_unit"),
                    "m4r_axis_compu_method": maxis.get("conversion_method"),
                    "m4r_axis_input_quantity": maxis.get("input_quantity"),
                    "m4r_axis_physical_values": maxis.get("physical_values"),
                    "m4r_characteristic_references": maxis.get("characteristic_references"),
                    "m4r_input_measurement_match_status": maxis.get("input_measurement_match_status"),
                    "m4r_conversion_disposition": maxis.get("conversion_disposition"),
                    "match_class": "EXACT_PHYSICAL_VECTOR_AND_UNIT_AND_POINT_COUNT",
                    "m4r_variant_independence": "M4R-746_AND_M4R-712_ARE_CORRELATED_VARIANTS",
                    "is_target_proof": False,
                })
    exact_axis_path = out_dir / "v4y713_m4r_exact_physical_axis_crosswalk_v1.tsv.gz"
    exact_axis_fields = ["v4y713_characteristic", "v4y713_characteristic_address", "v4y713_axis_index",
                         "v4y713_axis_unit", "v4y713_axis_compu_method", "v4y713_axis_raw_values",
                         "v4y713_axis_physical_values", "v4y713_axis_formula", "v4y713_axis_input_quantity",
                         "m4r_source", "m4r_axis_name", "m4r_axis_description", "m4r_axis_address",
                         "m4r_axis_unit", "m4r_axis_compu_method", "m4r_axis_input_quantity",
                         "m4r_axis_physical_values", "m4r_characteristic_references",
                         "m4r_input_measurement_match_status", "m4r_conversion_disposition",
                         "match_class", "m4r_variant_independence", "is_target_proof"]
    tsv_gzip(exact_axis_path, exact_axis_rows, exact_axis_fields)

    v6_raw = v6_a2l_path.read_bytes()
    if sha256(v6_raw) != "6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88":
        raise RuntimeError("V6 A2L SHA-256 mismatch")
    v6_symbols, v6_methods, v6_graph_meta = load_v6_source_local_graph(v6_nodes_path, v6_manifest_path)
    if v6_graph_meta["source_node"].get("source_sha256") != sha256(v6_raw):
        raise RuntimeError("V6 graph artifact source SHA does not match pinned V6 A2L")
    v6_axis_catalogue = enrich_fixed_axis_descriptors(v6_raw, v6_symbols, v6_methods)

    juke_raw = juke_a2l_path.read_bytes()
    juke_blob = git_blob_sha1(juke_raw)
    if juke_blob != "b99e142f781c9e6d7982a439609172a069a9a2d8":
        raise RuntimeError(f"Juke A2L Git blob mismatch: {juke_blob}")
    juke_parsed = parse_a2l_bytes_relational(juke_raw, source_path="EVIDENCE/RFCC_2XHK19BDF1.a2l")
    juke_axis_catalogue = enrich_fixed_axis_descriptors(juke_raw, juke_parsed.get("symbols", []), juke_parsed.get("compu_methods", {}))
    v6_exact_axes = exact_physical_axis_matches(axis_catalogue, v6_axis_catalogue, "V6-RFCC")
    juke_exact_axes = exact_physical_axis_matches(axis_catalogue, juke_axis_catalogue, "JUKE-RFCC")
    v6_axis_path = out_dir / "v4y713_v6_exact_physical_axis_crosswalk_v1.tsv.gz"
    juke_axis_path = out_dir / "v4y713_juke_exact_physical_axis_crosswalk_v1.tsv.gz"
    cross_fields = ["v4y713_characteristic", "v4y713_characteristic_address", "v4y713_axis_index",
                    "v4y713_axis_unit", "v4y713_axis_raw_values", "v4y713_axis_physical_values",
                    "v4y713_axis_formula", "donor_source", "donor_characteristic",
                    "donor_characteristic_address", "donor_axis_index", "donor_axis_unit",
                    "donor_axis_compu_method", "donor_axis_raw_values", "donor_axis_physical_values",
                    "donor_axis_formula", "match_class", "is_target_proof"]
    tsv_gzip(v6_axis_path, v6_exact_axes, cross_fields)
    tsv_gzip(juke_axis_path, juke_exact_axes, cross_fields)

    m4r_target_rows = []
    with gzip.open(m4r_join_path, "rt", encoding="utf-8", newline="") as stream:
        m4r_target_rows = list(csv.DictReader(stream, delimiter="\t"))
    target_by_symbol = defaultdict(list)
    for row in m4r_target_rows:
        target_by_symbol[(row.get("donor_source"), row.get("donor_symbol"))].append(row)
    bridge_rows = []
    for candidate in desc_rows:
        score = float(candidate["description_similarity"])
        if score < 0.85:
            continue
        for target in target_by_symbol.get((candidate["m4r_source"], candidate["m4r_name"]), []):
            bridge_rows.append({
                "v4y713_name": candidate["v4y713_name"],
                "v4y713_description": candidate["v4y713_description"],
                "v4y713_address": candidate["v4y713_address"],
                "description_similarity": score,
                "m4r_source": candidate["m4r_source"],
                "m4r_symbol": candidate["m4r_name"],
                "m4r_address": candidate["m4r_address"],
                "el19a_target_address": target.get("target_address"),
                "el19a_target_axis_address": target.get("target_axis_address"),
                "el19a_target_element_type": target.get("target_element_type"),
                "el19a_target_element_count": target.get("target_element_count"),
                "el19a_target_width_bytes": target.get("target_width_bytes"),
                "m4r_target_match_class": target.get("match_class"),
                "el19a_query_call_pc": target.get("target_query_call_pc"),
                "el19a_query_caller": target.get("target_query_caller"),
                "el19a_query_operand": target.get("target_query_operand"),
                "el19a_physical_domain_status": target.get("target_physical_domain_status"),
                "el19a_semantic_completion_status": target.get("target_semantic_completion_status"),
                "is_target_proof": False,
                "disposition": "TRANSITIVE_DONOR_DESCRIPTION_AND_EXISTING_TARGET_GEOMETRY_LEAD_ONLY",
            })
    bridge_fields = ["v4y713_name", "v4y713_description", "v4y713_address", "description_similarity",
                     "m4r_source", "m4r_symbol", "m4r_address", "el19a_target_address",
                     "el19a_target_axis_address", "el19a_target_element_type",
                     "el19a_target_element_count", "el19a_target_width_bytes",
                     "m4r_target_match_class", "el19a_query_call_pc", "el19a_query_caller",
                     "el19a_query_operand", "el19a_physical_domain_status",
                     "el19a_semantic_completion_status", "is_target_proof", "disposition"]
    tsv_gzip(bridge_path, bridge_rows, bridge_fields)

    axis_edges = [r for r in rows if r.get("record_type") == "characteristic_axis_edge"]
    manifest = {
        "schema": "v4y713-fcc-a2l-relational-ingest-v1",
        "source": {"source_key": SOURCE_KEY, "path": SOURCE_PATH, "sha256": source_sha,
                   "git_blob_sha1": blob_sha, "project": "TK_X91_EUR_VC", "version": "7V4Y9VE9",
                   "processor_identity": parsed.get("processor_identity"), "byte_order": parsed.get("byte_order"),
                   "target_pairing_status": "UNPAIRED", "calibration_pairing_status": "UNPAIRED"},
        "parser": {"path": "tools/romraider_ref_index.py", "function": "parse_a2l_bytes_relational",
                   "source_sha256": sha256(Path("tools/romraider_ref_index.py").read_bytes())},
        "counts": {
            "parser_symbols": len(symbols), "symbols_by_kind": dict(sorted(symbol_counts.items())),
            "compu_methods": len(parsed.get("compu_methods", {})), "compu_tables": len(parsed.get("compu_tabs", {})),
            "record_layout_unique_names": len(parsed.get("record_layouts", {})),
            "record_layout_raw_names_not_indexed": sorted({x.get("name") for x in layouts if x.get("name")} - set(parsed.get("record_layouts", {}))),
            "record_layout_index_method": "LOCAL_WHITESPACE_TOLERANT_RAW_DECLARATION_NORMALIZATION",
            "record_layout_declarations_raw": len(layouts),
            "record_layout_duplicate_names": {k: v for k, v in sorted(layout_counts.items()) if v > 1},
            "functions": len(parsed.get("functions", {})), "groups": len(parsed.get("groups", {})),
            "duplicate_addresses": len(parsed.get("duplicate_addresses", {})),
            "characteristic_axis_edges": len(axis_edges),
            "characteristic_axis_refs_resolved": sum(x.get("resolution_status") == "RESOLVED" for x in axis_edges),
            "axis_descriptors_total": len(axis_catalogue),
            "fixed_axis_descriptors": sum(x.get("axis_attribute") == "FIX_AXIS" for x in axis_catalogue),
            "fixed_axis_vectors_decoded": sum(bool(x.get("fixed_axis_mode")) for x in axis_catalogue),
            "fixed_axis_vectors_with_inverse_affine_conversion": sum(x.get("axis_attribute") == "FIX_AXIS" and bool(x.get("raw_to_physical_formula")) for x in axis_catalogue),
            "fixed_axis_rpm_vectors": len(rpm_axes),
            "fixed_axis_coolant_temperature_vectors": len(coolant_axes),
            "fixed_axis_vectors_point_count_mismatch": sum(x.get("fixed_axis_count_matches_max_points") is False for x in axis_catalogue),
            "v6_graph_symbols_reused": len(v6_symbols),
            "v6_fixed_axis_descriptors": sum(x.get("axis_attribute") == "FIX_AXIS" for x in v6_axis_catalogue),
            "v6_exact_physical_axis_matches": len(v6_exact_axes),
            "v6_exact_physical_axis_v4y713_symbols": len({x["v4y713_characteristic"] for x in v6_exact_axes}),
            "juke_parser_symbols": len(juke_parsed.get("symbols", [])),
            "juke_fixed_axis_descriptors": sum(x.get("axis_attribute") == "FIX_AXIS" for x in juke_axis_catalogue),
            "juke_exact_physical_axis_matches": len(juke_exact_axes),
            "juke_exact_physical_axis_v4y713_symbols": len({x["v4y713_characteristic"] for x in juke_exact_axes}),
            "m4r_axis_catalogue_rows_reused": len(m4r_axis_rows),
            "v4y713_m4r_exact_physical_axis_matches": len(exact_axis_rows),
            "v4y713_m4r_exact_physical_axis_v4y713_symbols": len({x["v4y713_characteristic"] for x in exact_axis_rows}),
            "v4y713_m4r_exact_physical_axis_m4r_axis_names": len({x["m4r_axis_name"] for x in exact_axis_rows}),
            "m4r_target_join_rows_reused": len(m4r_target_rows),
            "transitive_m4r_el19a_bridge_rows": len(bridge_rows),
            "transitive_bridge_v4y713_symbols": len({x["v4y713_name"] for x in bridge_rows}),
            "transitive_bridge_el19a_addresses": len({x["el19a_target_address"] for x in bridge_rows}),
            "transitive_bridge_similarity_floor": 0.85,
            "m4r_symbols_compared": len(m4r), "m4r_exact_kind_name_matches": len(exact_rows),
            "m4r_description_candidates": len(desc_rows),
        },
        "compatibility": {
            "V4Y713-FCC": {"processor": "SH7058FCC", "role": "new Nissan sibling donor"},
            "V6-RFCC": {"processor": "SH7058RFCC", "role": "Nissan-native RFCC reference", "compatible_with_V4Y713": False},
            "JUKE-RFCC": {"processor": "SH7058RFCC", "role": "Nissan-native RFCC reference", "compatible_with_V4Y713": False},
            "M4R-746": {"role": "MR20DE-family cross-architecture functional donor", "sh705x_compatible": False},
            "M4R-712": {"role": "correlated MR20DE-family cross-architecture functional donor", "sh705x_compatible": False},
        },
        "interpretation_boundary": {
            "evidence_class": "donor", "is_target_proof": False,
            "description_matches_are_candidates_only": True,
            "no_semantic_or_calibration_transfer_authorized": True,
            "no_matching_V4Y713_calibration_image_supplied": True,
            "fixed_axis_physical_values_use_inverse_affine_RAT_FUNC": True,
            "donor_axis_conversions_are_not_EL19A_target_proof": True,
        },
        "outputs": {}
    }
    for p in (rel_path, exact_path, desc_path, axis_path, rpm_path, coolant_path, exact_axis_path, v6_axis_path, juke_axis_path, bridge_path):
        b = p.read_bytes()
        manifest["outputs"][p.name] = {"bytes": len(b), "sha256": sha256(b)}
    manifest_path = out_dir / "v4y713_a2l_manifest_v1.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a2l", type=Path, default=Path(SOURCE_PATH))
    ap.add_argument("--m4r-jsonl", type=Path, default=Path(M4R_JSONL))
    ap.add_argument("--m4r-target-join", type=Path, default=Path(M4R_TARGET_JOIN))
    ap.add_argument("--m4r-axis-catalogue", type=Path, default=Path(M4R_AXIS_CATALOGUE))
    ap.add_argument("--v6-graph-nodes", type=Path, default=Path(V6_GRAPH_NODES))
    ap.add_argument("--v6-graph-manifest", type=Path, default=Path(V6_GRAPH_MANIFEST))
    ap.add_argument("--v6-a2l", type=Path, default=Path(V6_A2L))
    ap.add_argument("--juke-a2l", type=Path, default=Path(JUKE_A2L))
    ap.add_argument("--out-dir", type=Path, default=Path("EVIDENCE/V4Y713_DONOR_INGEST"))
    args = ap.parse_args()
    result = run(args.a2l, args.m4r_jsonl, args.m4r_target_join, args.m4r_axis_catalogue, args.v6_graph_nodes, args.v6_graph_manifest, args.v6_a2l, args.juke_a2l, args.out_dir)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
