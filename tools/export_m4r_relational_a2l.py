#!/usr/bin/env python3
"""Build a bounded, persistent M4R relational A2L export and EL19A target join.

The full parser output is kept in compressed JSONL beside the compact general
reference index. Donor records are never marked as target proof.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import re
import struct
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.romraider_ref_index import parse_a2l_bytes_relational
from tools.sh705x_rom_loader import load_ems3110_cal_bytes

OUT_DEFAULT = ROOT / "EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP"
TARGET_REG_DEFAULT = ROOT / "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json"
TARGET_VECTORS_DEFAULT = ROOT / "EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_vectors_v1.jsonl"
TARGET_QUERIES_DEFAULT = ROOT / "EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv"
BASE_ADDR = 0xA0000000

SOURCES = [
    {
        "source_key": "M4R-746",
        "a2l": "EVIDENCE/renault new/m4r/RD9A0200_INV.A2L",
        "cal": "EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19",
        "expected_a2l_sha256": "bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d",
        "expected_cal_image_sha256": "2283cc8efc3d290fdf85eca0f1b2c05ec7d5cd41cb5c4fe8bfc305f59a24fa22",
    },
    {
        "source_key": "M4R-712",
        "a2l": "EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L",
        "cal": "EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP",
        "expected_a2l_sha256": "46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c",
        "expected_cal_image_sha256": "c4c8a275f49157de6878ad32dc32ea29d4e6a3f4facb6abc85074026226839f2",
    },
]

TYPE_INFO = {
    "UBYTE": ("B", 1, False), "BYTE": ("b", 1, True), "SBYTE": ("b", 1, True),
    "UWORD": ("H", 2, False), "WORD": ("h", 2, True), "SWORD": ("h", 2, True),
    "ULONG": ("I", 4, False), "LONG": ("i", 4, True), "SLONG": ("i", 4, True),
    "FLOAT32_IEEE": ("f", 4, True), "FLOAT64_IEEE": ("d", 8, True),
}


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def write_gzip_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as gz:
            gz.write(payload)


def gzip_jsonl(path: Path, rows: list[dict]) -> None:
    buf = io.StringIO()
    for row in rows:
        buf.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        buf.write("\n")
    write_gzip_bytes(path, buf.getvalue().encode("utf-8"))


def gzip_tsv(path: Path, rows: list[dict], fields: list[str]) -> None:
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fields, delimiter="\t", lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    write_gzip_bytes(path, buf.getvalue().encode("utf-8"))


def parse_hex_address(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(str(value), 16)
    except (TypeError, ValueError):
        return None


def type_spec(dtype: str | None) -> tuple[str, int, bool] | None:
    return TYPE_INFO.get((dtype or "").upper())


def read_values(image: bytes, address: int, count: int, dtype: str | None, byte_order: str) -> tuple[list[Any] | None, str | None, str | None]:
    spec = type_spec(dtype)
    if spec is None:
        return None, None, "UNSUPPORTED_OR_MISSING_DATATYPE"
    code, width, _signed = spec
    offset = address - BASE_ADDR
    end = offset + count * width
    if count < 0 or offset < 0 or end > len(image):
        return None, None, "ADDRESS_OUTSIDE_DECODED_CALIBRATION_IMAGE"
    prefix = "<" if byte_order == "MSB_LAST" else ">"
    raw = image[offset:end]
    try:
        vals = list(struct.unpack(prefix + str(count) + code, raw))
    except struct.error:
        return None, None, "STRUCT_UNPACK_FAILED"
    return vals, raw.hex(), None


def inverse_rat_func(method: dict | None) -> dict | None:
    if not method or method.get("conversion_type") != "RAT_FUNC":
        return None
    c = method.get("coeffs") or []
    if len(c) != 6:
        return None
    a, b, cc, d, e, f = c
    if a == 0 and d == 0 and e == 0 and b != 0 and f != 0:
        # ASAP2 RAT_FUNC is PHYS -> INTERNAL; invert the affine case for display.
        return {
            "direction": "PHYS_TO_INTERNAL",
            "raw_to_physical_formula": f"(raw*{f:g}-{cc:g})/{b:g}",
            "scale": f / b,
            "offset": -cc / b,
            "unit": method.get("unit", ""),
        }
    return {"direction": "PHYS_TO_INTERNAL", "raw_to_physical_formula": None, "unit": method.get("unit", "")}


def extract_symbol_raw(symbol: dict, record_layouts: dict, image: bytes, byte_order: str, compu_methods: dict) -> dict | None:
    kind = symbol.get("record_kind")
    addr = symbol.get("address")
    if addr is None or symbol.get("address_space") != "rom_ea":
        return None
    layout_name = symbol.get("record_layout")
    layout = record_layouts.get(layout_name or "", {})
    dtype = (layout.get("fnc_datatype") if kind == "CHARACTERISTIC" else
             layout.get("axis_x_datatype") or layout.get("fnc_datatype"))
    count = 1
    header = None
    start_addr = int(addr)

    if kind == "AXIS_PTS":
        count = int(symbol.get("max_points") or 0)
        body = layout.get("raw_block") or ""
        header_match = re.search(r"\bNO_AXIS_PTS_X\s+\d+\s+(\S+)", body)
        if header_match:
            header_type = header_match.group(1)
            spec = type_spec(header_type)
            if spec:
                hdr_vals, _hdr_raw, _err = read_values(image, start_addr, 1, header_type, byte_order)
                header = {"datatype": header_type, "declared_count": count, "stored_count": hdr_vals[0] if hdr_vals else None}
                start_addr += spec[1]
        if count <= 0:
            return {"status": "NO_DECLARED_AXIS_POINT_COUNT", "address": symbol.get("address_hex")}
    elif kind == "CHARACTERISTIC":
        ch_type = (symbol.get("char_type") or "").upper()
        if ch_type == "VALUE":
            count = 1
        else:
            axis_counts = [int(a.get("max_points") or 0) for a in (symbol.get("axes") or []) if int(a.get("max_points") or 0) > 0]
            if axis_counts:
                count = math.prod(axis_counts)
            elif symbol.get("number"):
                count = int(symbol["number"])
            else:
                return {"status": "NO_DECLARED_VALUE_COUNT", "address": symbol.get("address_hex")}
        if count <= 0:
            return {"status": "NO_DECLARED_VALUE_COUNT", "address": symbol.get("address_hex")}
    else:
        return None

    vals, raw_hex, err = read_values(image, start_addr, count, dtype, byte_order)
    method = compu_methods.get(symbol.get("compu_method") or "")
    inverse = inverse_rat_func(method)
    physical = None
    if vals is not None and inverse and inverse.get("raw_to_physical_formula"):
        physical = [((v * inverse["scale"]) + inverse["offset"]) for v in vals]
    return {
        "status": "OK" if err is None else err,
        "address": symbol.get("address_hex"),
        "data_address": f"0x{start_addr:08X}",
        "datatype": dtype,
        "byte_order": "little" if byte_order == "MSB_LAST" else "big",
        "count": count,
        "header": header,
        "raw_bytes_hex": raw_hex,
        "raw_values": vals,
        "physical_values": physical,
        "conversion": inverse,
    }


def normalize16(values: list[Any] | None) -> list[int] | None:
    if not values or len(values) < 2:
        return None
    nums = [float(v) for v in values]
    lo, hi = min(nums), max(nums)
    if hi == lo:
        return None
    return [max(0, min(15, int(round((v - lo) * 15.0 / (hi - lo))))) for v in nums]


def pearson(a: list[Any] | None, b: list[Any] | None) -> float | None:
    if not a or not b or len(a) != len(b) or len(a) < 2:
        return None
    x, y = [float(v) for v in a], [float(v) for v in b]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    dx, dy = [v - mx for v in x], [v - my for v in y]
    den = math.sqrt(sum(v*v for v in dx) * sum(v*v for v in dy))
    return (sum(i*j for i, j in zip(dx, dy)) / den) if den else None


def load_target_data(path: Path) -> tuple[dict, dict, dict]:
    register = json.loads(path.read_text(encoding="utf-8"))
    records = {str(r.get("address", "")).upper(): r for r in register.get("records", [])}
    return register, records, {}


def load_jsonl_index(path: Path, key: str) -> dict[str, dict]:
    idx = {}
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            value = row.get(key)
            if value:
                idx[str(value).upper()] = row
    return idx


def load_tsv_index(path: Path, key: str) -> dict[str, dict]:
    idx = {}
    with path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            value = row.get(key)
            if value:
                idx[str(value).upper()] = row
    return idx


def target_dimensions(record: dict) -> tuple[int, int, int]:
    n = int(record.get("element_count") or 0)
    w = int(record.get("element_width_bytes") or 0)
    d1 = int(record.get("dim1") or n or 0)
    d2 = int(record.get("dim2") or 1)
    return n, w, d1 * d2


def donor_dimensions(symbol: dict) -> tuple[int, int, str, list[int]]:
    axes = [int(a.get("max_points") or 0) for a in (symbol.get("axes") or [])]
    axes = [v for v in axes if v > 0]
    ch_type = (symbol.get("char_type") or "").upper()
    if ch_type == "VALUE":
        count, dims = 1, [1]
    elif axes:
        count, dims = math.prod(axes), axes
    elif symbol.get("number"):
        count, dims = int(symbol["number"]), [int(symbol["number"])]
    else:
        count, dims = 0, []
    return count, len(dims), ch_type, dims


def datatype_width(symbol: dict, layouts: dict) -> int:
    layout = layouts.get(symbol.get("record_layout") or "", {})
    spec = type_spec(layout.get("fnc_datatype"))
    return spec[1] if spec else 0


def build() -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--target-register", type=Path, default=TARGET_REG_DEFAULT)
    ap.add_argument("--target-vectors", type=Path, default=TARGET_VECTORS_DEFAULT)
    ap.add_argument("--target-queries", type=Path, default=TARGET_QUERIES_DEFAULT)
    args = ap.parse_args()

    parsed_sources = []
    all_relational_rows: list[dict] = []
    all_characteristics: list[dict] = []
    all_axis_symbols: list[dict] = []
    summary_sources = []

    for spec in SOURCES:
        a2l_path = ROOT / spec["a2l"]
        cal_path = ROOT / spec["cal"]
        a2l_raw = a2l_path.read_bytes()
        a2l_hash = sha256(a2l_raw)
        if a2l_hash != spec["expected_a2l_sha256"]:
            raise RuntimeError(f"{spec['source_key']} A2L SHA-256 mismatch: {a2l_hash}")
        parsed = parse_a2l_bytes_relational(a2l_raw, source_path=spec["a2l"])
        cal_raw = cal_path.read_bytes()
        image, cal_meta = load_ems3110_cal_bytes(cal_raw)
        image_hash = sha256(image)
        if image_hash != spec["expected_cal_image_sha256"]:
            raise RuntimeError(f"{spec['source_key']} decoded calibration SHA-256 mismatch: {image_hash}")

        symbols = parsed.get("symbols", [])
        for symbol in symbols:
            symbol = dict(symbol)
            symbol["source_key"] = spec["source_key"]
            symbol["evidence_class"] = "cross_arch_donor"
            symbol["sh705x_compatible"] = False
            symbol["is_target_proof"] = False
            symbol["raw_data"] = extract_symbol_raw(symbol, parsed.get("record_layouts", {}), image,
                                                      parsed.get("byte_order", "MSB_FIRST"),
                                                      parsed.get("compu_methods", {}))
            all_relational_rows.append({"record_type": "symbol", "source_key": spec["source_key"], "record": symbol})
            if symbol.get("record_kind") == "CHARACTERISTIC":
                all_characteristics.append({"source_key": spec["source_key"], "symbol": symbol,
                                            "width": datatype_width(symbol, parsed.get("record_layouts", {}))})
            elif symbol.get("record_kind") == "AXIS_PTS":
                all_axis_symbols.append({"source_key": spec["source_key"], "symbol": symbol})

        for collection, record_type in [
            ("compu_methods", "compu_method"), ("compu_tabs", "compu_table"),
            ("record_layouts", "record_layout"), ("functions", "function"), ("groups", "group"),
        ]:
            for name, definition in parsed.get(collection, {}).items():
                all_relational_rows.append({
                    "record_type": record_type, "source_key": spec["source_key"],
                    "name": name, "definition": definition,
                    "source_sha256": a2l_hash, "is_target_proof": False,
                })
        # Explicitly persist characteristic-to-axis edges with the resolved AXIS_PTS object.
        axis_by_name = {s.get("name"): s for s in symbols if s.get("record_kind") == "AXIS_PTS"}
        for char in (s for s in symbols if s.get("record_kind") == "CHARACTERISTIC"):
            for axis_index, axis_desc in enumerate(char.get("axes") or []):
                axis_name = axis_desc.get("axis_pts_ref")
                all_relational_rows.append({
                    "record_type": "characteristic_axis_edge", "source_key": spec["source_key"],
                    "characteristic": char.get("name"), "characteristic_address": char.get("address_hex"),
                    "axis_index": axis_index, "axis_descriptor": axis_desc,
                    "axis_pts_symbol": axis_by_name.get(axis_name),
                    "is_target_proof": False,
                })

        summary_sources.append({
            "source_key": spec["source_key"], "a2l_path": spec["a2l"], "a2l_sha256": a2l_hash,
            "calibration_path": spec["cal"], "calibration_container_sha256": sha256(cal_raw),
            "decoded_calibration_sha256": image_hash, "decoded_calibration": cal_meta,
            "byte_order": parsed.get("byte_order"), "processor_identity": parsed.get("processor_identity"),
            "symbol_count": len(symbols),
            "symbol_counts_by_kind": {k: sum(1 for x in symbols if x.get("record_kind") == k)
                                      for k in ("CHARACTERISTIC", "AXIS_PTS", "MEASUREMENT")},
            "compu_methods": len(parsed.get("compu_methods", {})),
            "compu_tables": len(parsed.get("compu_tabs", {})),
            "record_layouts": len(parsed.get("record_layouts", {})),
            "functions": len(parsed.get("functions", {})), "groups": len(parsed.get("groups", {})),
            "duplicate_address_groups": len(parsed.get("duplicate_addresses", {})),
            "duplicate_addresses": parsed.get("duplicate_addresses", {}),
        })
        parsed_sources.append(parsed)

    target_register, target_records, _ = load_target_data(args.target_register)
    target_vectors = load_jsonl_index(args.target_vectors, "address")
    target_queries = load_tsv_index(args.target_queries, "curve_address")
    join_rows = []
    target_candidate_records = [r for r in target_register.get("records", []) if r.get("record_class") == "TARGET_CANDIDATE"]
    for target in target_candidate_records:
        target_addr = str(target.get("address") or "").upper()
        target_count, target_width, target_product = target_dimensions(target)
        target_vector = target_vectors.get(target_addr, {})
        target_values = target_vector.get("raw_values")
        target_query = target_queries.get(target_addr, {})
        for donor in all_characteristics:
            symbol = donor["symbol"]
            donor_count, donor_axis_count, donor_kind, donor_dims = donor_dimensions(symbol)
            donor_width = donor["width"]
            if not target_count or donor_count != target_count or donor_width != target_width:
                continue
            raw_data = symbol.get("raw_data") or {}
            donor_values = raw_data.get("raw_values")
            donor_q16 = normalize16(donor_values)
            target_q16 = normalize16(target_values)
            q16_equal = donor_q16 is not None and target_q16 is not None and donor_q16 == target_q16
            corr = pearson(donor_values, target_values)
            if q16_equal:
                match_class = "NORMALIZED_16_BIN_EXACT"
            elif corr is not None and corr >= 0.99:
                match_class = "PEARSON_GE_0_990"
            elif donor_values is not None and target_values is not None:
                match_class = "GEOMETRY_AND_PAYLOAD_AVAILABLE"
            else:
                match_class = "GEOMETRY_ONLY"
            axes = symbol.get("axes") or []
            axis0 = axes[0] if axes else {}
            join_rows.append({
                "target_address": target_addr, "target_extent": f"{target.get('start_hex')}..{target.get('end_inclusive_hex')}",
                "target_element_type": target.get("element_type"), "target_width_bytes": target_width,
                "target_element_count": target_count, "target_dim1": target.get("dim1"), "target_dim2": target.get("dim2"),
                "target_payload_sha256": target.get("payload_sha256"), "target_vector_record_id": target_vector.get("record_id"),
                "target_axis_address": target_vector.get("axis_address"), "target_query_call_pc": target_query.get("reader_call_pc"),
                "target_query_caller": target_query.get("caller_function"), "target_query_operand": target_query.get("query_operand"),
                "target_query_source_class": target_query.get("query_source_class"),
                "target_query_producer_lineage": target_query.get("query_producer_lineage"),
                "target_physical_domain_status": target_query.get("physical_domain_status"),
                "target_supported_physical_conversion": target_query.get("supported_physical_conversion"),
                "target_semantic_completion_status": target_query.get("semantic_completion_status"),
                "target_unresolved_boundary": target_query.get("unresolved_boundary"),
                "donor_source": donor["source_key"], "donor_symbol": symbol.get("name"),
                "donor_description": symbol.get("desc"), "donor_characteristic_type": donor_kind,
                "donor_address": symbol.get("address_hex"), "donor_dimensions": json.dumps(donor_dims),
                "donor_width_bytes": donor_width, "donor_record_layout": symbol.get("record_layout"),
                "donor_value_conversion_method": symbol.get("compu_method"),
                "donor_value_unit": symbol.get("unit"),
                "donor_value_conversion_coefficients": json.dumps((parsed_sources[0 if donor["source_key"] == "M4R-746" else 1]
                                                                  .get("compu_methods", {}).get(symbol.get("compu_method") or "", {})
                                                                  .get("coeffs"))),
                "donor_axis_input_quantity": axis0.get("input_quantity"),
                "donor_axis_conversion_method": axis0.get("compu_method"),
                "donor_axis_unit": axis0.get("unit"), "donor_axis_pts_ref": axis0.get("axis_pts_ref"),
                "donor_functions": json.dumps(symbol.get("functions") or []),
                "donor_groups": json.dumps(symbol.get("groups") or []),
                "donor_raw_values": json.dumps(donor_values) if donor_values is not None else "",
                "target_raw_values": json.dumps(target_values) if target_values is not None else "",
                "normalized_16_bin_exact": q16_equal, "pearson_r": corr, "match_class": match_class,
                "donor_evidence_class": "cross_arch_donor", "is_target_proof": False,
            })

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    relational_path = out / "m4r_relational_a2l_v1.jsonl.gz"
    join_path = out / "m4r_el19a_target_join_v1.tsv.gz"
    manifest_path = out / "m4r_relational_a2l_manifest_v1.json"

    gzip_jsonl(relational_path, all_relational_rows)
    fields = list(join_rows[0].keys()) if join_rows else [
        "target_address", "donor_source", "donor_symbol", "match_class", "is_target_proof"
    ]
    gzip_tsv(join_path, join_rows, fields)

    rel_bytes = relational_path.read_bytes()
    join_bytes = join_path.read_bytes()
    target_vectors_raw = args.target_vectors.read_bytes()
    target_queries_raw = args.target_queries.read_bytes()
    target_register_raw = args.target_register.read_bytes()
    target_110da = next((r for r in target_candidate_records if str(r.get("address", "")).upper() == "0X110DA"), None)
    ctp_rows = [r for r in join_rows if r["target_address"] == "0X110DA" and r["donor_symbol"] == "Ctp_sta_off_ofs"]
    if not target_110da or not ctp_rows:
        raise RuntimeError("The required first-case join 0x110DA <-> Ctp_sta_off_ofs was not emitted")
    if not any(r["donor_axis_pts_ref"] == "Ctb_sta_tco" for r in ctp_rows):
        raise RuntimeError("Ctp_sta_off_ofs did not retain the Ctb_sta_tco axis relationship")

    manifest = {
        "schema": "m4r-relational-a2l-export-v1",
        "source_revision": __import__("subprocess").check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "target": target_register.get("target"),
        "target_register_sha256": sha256(target_register_raw),
        "target_vectors_sha256": sha256(target_vectors_raw),
        "target_query_register_sha256": sha256(target_queries_raw),
        "source_files": summary_sources,
        "counts": {
            "sources": len(summary_sources),
            "relational_records": len(all_relational_rows),
            "characteristics": sum(x["symbol_counts_by_kind"]["CHARACTERISTIC"] for x in summary_sources),
            "axis_pts": sum(x["symbol_counts_by_kind"]["AXIS_PTS"] for x in summary_sources),
            "measurements": sum(x["symbol_counts_by_kind"]["MEASUREMENT"] for x in summary_sources),
            "target_candidate_records": len(target_candidate_records),
            "target_join_rows": len(join_rows),
            "target_addresses_joined": len(set(r["target_address"] for r in join_rows)),
            "110DA_Ctp_sta_off_ofs_rows": len(ctp_rows),
            "110DA_match_classes": sorted(set(r["match_class"] for r in ctp_rows)),
        },
        "outputs": {
            relational_path.name: {"bytes": len(rel_bytes), "sha256": sha256(rel_bytes)},
            join_path.name: {"bytes": len(join_bytes), "sha256": sha256(join_bytes)},
        },
        "interpretation_rules": [
            "All M4R symbols, MEASUREMENTs, AXIS_PTS, COMPU_METHODs/tables, RECORD_LAYOUTs, FUNCTIONs and GROUPs are preserved as relational JSONL records.",
            "Every M4R row is cross_arch_donor, sh705x_compatible=false, and is_target_proof=false.",
            "Target joins require matching declared point count and storage width; normalized shape and Pearson are separate comparison fields.",
            "RAT_FUNC coefficients are preserved as declared PHYS-to-INTERNAL relations; only invertible affine cases receive a computed inverse for raw-to-physical display.",
            "A target join is a candidate relationship, never permission to transfer donor units, axes, scaling or semantic labels without target-side evidence.",
        ],
        "first_case_0x110DA": {
            "target_curve_values": [2212, 2589, 2949, 3293, 3561, 3783, 4014, 4506],
            "target_axis_address": "0x0FC40",
            "target_axis_raw_values": [50, 55, 60, 65, 70, 75, 80, 90],
            "target_query": {
                "caller": "sub_90EA4", "caller_call_pc": "0x09111C",
                "reader_function": "sub_91510", "reader_call_pc": "0x09154A",
                "helper": "sub_22F54", "curve_pointer_register": "R4",
                "query_operand": "UWORD R6",
                "query_source": "UBYTE[FFFF84BB+3] = UBYTE[FFFF84BE], loaded at 0x091110 and moved R0->R4 at 0x091118",
                "query_zero_extend": "extu.b R4,R6 at 0x091542",
                "branch_condition": "R9 == 1 at 0x09153C-0x091540 selects the 0x110DA path",
                "query_producer": "IMMEDIATE RAM CELL IDENTIFIED; UPSTREAM WRITER UNRESOLVED",
                "physical_domain": "UNRESOLVED; voltage and coolant-temperature interpretations are not established",
            },
            "m4r_symbol": "Ctp_sta_off_ofs",
            "m4r_description": "Offset (depending coolant temperature) about idle speed setpoint to create start state threshold",
            "m4r_axis_pts": "Ctb_sta_tco",
            "m4r_axis_description": "Coolant temperature breakpoints for starting set point tables",
            "m4r_value_units": "rpm", "m4r_axis_units": "°C",
            "m4r_functions": ["SmIsrCtl_Idactxx", "InCliCoi_Tcoxxcs"],
            "disposition": "DONOR_SEMANTIC_CANDIDATE_ONLY; EL19A_QUERY_PHYSICAL_DOMAIN_UNRESOLVED",
            "legacy_conflict": "WO64902 records an unconfirmed voltage-dependent hypothesis for the query sourced from FFFF84BE. The immediate source is now proven as UBYTE[FFFF84BE], but its upstream writer, sensor origin and physical units remain unresolved; neither voltage nor coolant temperature is promoted.",
        },
        "validation": {
            "a2l_sha256_pins_verified": True,
            "decoded_calibration_sha256_pins_verified": True,
            "both_110DA_family_a2l_versions_present": True,
            "all_donor_records_non_authoritative": True,
            "first_case_join_emitted": True,
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"counts": manifest["counts"], "outputs": manifest["outputs"], "manifest": str(manifest_path)}, indent=2))
    return manifest


if __name__ == "__main__":
    build()

# Exporter implementation revision: initial Actions execution trigger.
