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




def axis_monotonicity(values: list[Any] | None) -> str:
    if not values or len(values) < 2:
        return "INSUFFICIENT_POINTS"
    try:
        nums = [float(v) for v in values]
    except (TypeError, ValueError):
        return "NON_NUMERIC"
    if all(a == b for a, b in zip(nums, nums[1:])):
        return "CONSTANT"
    if all(a < b for a, b in zip(nums, nums[1:])):
        return "STRICT_INCREASING"
    if all(a <= b for a, b in zip(nums, nums[1:])):
        return "NONDECREASING_WITH_DUPLICATES"
    if all(a > b for a, b in zip(nums, nums[1:])):
        return "STRICT_DECREASING"
    if all(a >= b for a, b in zip(nums, nums[1:])):
        return "NONINCREASING_WITH_DUPLICATES"
    return "NON_MONOTONIC"


def _json_cell(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def build_axis_catalogue_rows(source_key: str, source_meta: dict, symbols: list[dict], parsed: dict) -> list[dict]:
    """Flatten every source-scoped AXIS_PTS declaration and its exact relations."""
    axes = [s for s in symbols if s.get("record_kind") == "AXIS_PTS"]
    characteristics = [s for s in symbols if s.get("record_kind") == "CHARACTERISTIC"]
    measurements_by_name: dict[str, list[dict]] = {}
    for item in (s for s in symbols if s.get("record_kind") == "MEASUREMENT"):
        measurements_by_name.setdefault(item.get("name") or "", []).append(item)

    name_counts: dict[str, int] = {}
    address_counts: dict[str, int] = {}
    for axis in axes:
        name = axis.get("name") or ""
        address = axis.get("address_hex") or ""
        name_counts[name] = name_counts.get(name, 0) + 1
        if address:
            address_counts[address] = address_counts.get(address, 0) + 1

    methods = parsed.get("compu_methods", {})
    tables = parsed.get("compu_tabs", {})
    layouts = parsed.get("record_layouts", {})
    functions = parsed.get("functions", {})
    groups = parsed.get("groups", {})
    duplicate_addresses = parsed.get("duplicate_addresses", {})
    rows = []

    for axis in axes:
        name = axis.get("name") or ""
        address = axis.get("address_hex") or ""
        input_quantity = axis.get("input_quantity")
        method_name = axis.get("compu_method")
        method = methods.get(method_name or "", {})
        table_ref = method.get("compu_tab_ref")
        table = tables.get(table_ref or "", {})
        raw = axis.get("raw_data") or {}
        raw_values = raw.get("raw_values")
        physical_values = raw.get("physical_values")
        raw_hex = raw.get("raw_bytes_hex")
        payload_hash = None
        payload_bytes = None
        if isinstance(raw_hex, str):
            try:
                payload = bytes.fromhex(raw_hex)
                payload_hash = sha256(payload)
                payload_bytes = len(payload)
            except ValueError:
                raw_hex = None

        dtype = axis.get("datatype_hint")
        type_info = type_spec(dtype)
        width = type_info[1] if type_info else None
        point_count = axis.get("max_points")
        declared_bytes = int(point_count) * width if point_count is not None and width else None
        header = raw.get("header") or {}
        stored_count = header.get("stored_count")
        if not header:
            stored_count_status = "NO_COUNT_HEADER"
        elif stored_count is None:
            stored_count_status = "HEADER_COUNT_UNAVAILABLE"
        elif point_count is not None and int(stored_count) == int(point_count):
            stored_count_status = "MATCH"
        else:
            stored_count_status = "MISMATCH"

        matches = measurements_by_name.get(input_quantity or "", []) if input_quantity else []
        if not input_quantity:
            measurement_status = "NO_INPUT_QUANTITY_DECLARED"
        elif len(matches) == 0:
            measurement_status = "NO_EXACT_MEASUREMENT_MATCH"
        elif len(matches) == 1:
            measurement_status = "ONE_EXACT_MEASUREMENT_MATCH"
        else:
            measurement_status = "MULTIPLE_EXACT_MEASUREMENT_MATCHES"
        measurement_rows = [{
            "name": m.get("name"), "description": m.get("desc"), "address": m.get("address_hex"),
            "datatype": m.get("datatype_hint"), "conversion_method": m.get("compu_method"),
            "unit": m.get("unit"), "linear_formula": m.get("linear_formula"),
            "linear_scale": m.get("linear_scale"), "linear_offset": m.get("linear_offset"),
            "functions": m.get("functions") or [],
        } for m in matches]

        characteristic_refs = []
        for characteristic in characteristics:
            for axis_index, descriptor in enumerate(characteristic.get("axes") or []):
                if descriptor.get("axis_pts_ref") == name:
                    characteristic_refs.append({
                        "characteristic_symbol_id": characteristic.get("symbol_id"),
                        "characteristic_name": characteristic.get("name"),
                        "characteristic_description": characteristic.get("desc"),
                        "characteristic_type": characteristic.get("char_type"),
                        "characteristic_address": characteristic.get("address_hex"),
                        "characteristic_record_layout": characteristic.get("record_layout"),
                        "axis_index": descriptor.get("axis_index", axis_index),
                        "axis_descriptor": descriptor,
                    })

        function_list = axis.get("function_list") or []
        function_def_ref = axis.get("functions") or []
        group_names = axis.get("groups") or []
        function_list_descriptions = {n: (functions.get(n) or {}).get("desc") for n in function_list}
        function_def_ref_descriptions = {n: (functions.get(n) or {}).get("desc") for n in function_def_ref}
        group_descriptions = {n: (groups.get(n) or {}).get("desc") for n in group_names}
        unresolved_function_list = [n for n in function_list if n not in functions]
        unresolved_function_def_ref = [n for n in function_def_ref if n not in functions]
        unresolved_groups = [n for n in group_names if n not in groups]

        if not method_name:
            conversion_disposition = "NO_COMPU_METHOD_DECLARED"
        elif method.get("conversion_type") == "RAT_FUNC":
            inverse = inverse_rat_func(method)
            conversion_disposition = "RAT_FUNC_INVERTIBLE_AFFINE" if inverse and inverse.get("raw_to_physical_formula") else "RAT_FUNC_NON_AFFINE_OR_UNSUPPORTED"
        elif table_ref and table:
            conversion_disposition = "CONVERSION_TABLE_RETAINED_NOT_APPLIED"
        elif table_ref:
            conversion_disposition = "CONVERSION_TABLE_REFERENCE_UNRESOLVED"
        else:
            conversion_disposition = "DECLARED_METHOD_RETAINED_NOT_APPLIED"

        raw_status = raw.get("status") or "RAW_DATA_NOT_AVAILABLE"
        unresolved = []
        if raw_status != "OK":
            unresolved.append("RAW_DATA:" + str(raw_status))
        if stored_count_status == "MISMATCH":
            unresolved.append("STORED_COUNT_DIFFERS_FROM_DECLARED_MAX_POINTS")
        if measurement_status in ("NO_EXACT_MEASUREMENT_MATCH", "MULTIPLE_EXACT_MEASUREMENT_MATCHES"):
            unresolved.append("INPUT_MEASUREMENT_JOIN:" + measurement_status)
        if unresolved_function_list:
            unresolved.append("UNRESOLVED_FUNCTION_LIST:" + ",".join(unresolved_function_list))
        if unresolved_function_def_ref:
            unresolved.append("UNRESOLVED_FUNCTION_DEF_REF:" + ",".join(unresolved_function_def_ref))
        if unresolved_groups:
            unresolved.append("UNRESOLVED_GROUPS:" + ",".join(unresolved_groups))
        if conversion_disposition == "CONVERSION_TABLE_REFERENCE_UNRESOLVED":
            unresolved.append("COMPU_TAB_REFERENCE_NOT_FOUND:" + str(table_ref))
        if not method_name:
            unresolved.append("NO_COMPU_METHOD_DECLARED")

        layout_name = axis.get("record_layout")
        layout = layouts.get(layout_name or "", {})
        rows.append({
            "source_key": source_key,
            "a2l_path": source_meta.get("a2l_path"),
            "a2l_sha256": source_meta.get("a2l_sha256"),
            "calibration_path": source_meta.get("calibration_path"),
            "calibration_container_sha256": source_meta.get("calibration_container_sha256"),
            "decoded_calibration_sha256": source_meta.get("decoded_calibration_sha256"),
            "processor_identity": source_meta.get("processor_identity"),
            "source_byte_order": source_meta.get("byte_order"),
            "axis_symbol_id": axis.get("symbol_id"),
            "axis_name": name,
            "axis_description": axis.get("desc"),
            "axis_address": address,
            "address_space": axis.get("address_space"),
            "record_layout": layout_name,
            "record_layout_definition": layout.get("raw_block"),
            "datatype": dtype,
            "element_width_bytes": width,
            "max_points": point_count,
            "declared_lower_limit": axis.get("lower_limit"),
            "declared_upper_limit": axis.get("upper_limit"),
            "declared_data_byte_length": declared_bytes,
            "data_address": raw.get("data_address") or address,
            "decoded_payload_byte_length": payload_bytes,
            "count_header": header,
            "stored_count": stored_count,
            "stored_count_status": stored_count_status,
            "raw_data_status": raw_status,
            "raw_byte_order": raw.get("byte_order"),
            "raw_payload_sha256": payload_hash,
            "raw_bytes_hex": raw_hex,
            "raw_values": raw_values,
            "raw_monotonicity": axis_monotonicity(raw_values),
            "physical_values": physical_values,
            "physical_monotonicity": axis_monotonicity(physical_values),
            "conversion_method": method_name,
            "conversion_type": method.get("conversion_type"),
            "conversion_description": method.get("desc"),
            "conversion_unit": method.get("unit") or axis.get("unit"),
            "conversion_coefficients": method.get("coeffs"),
            "conversion_linear_formula": method.get("linear_formula"),
            "conversion_linear_scale": method.get("linear_scale"),
            "conversion_linear_offset": method.get("linear_offset"),
            "conversion_table_reference": table_ref,
            "conversion_table": table or None,
            "conversion_disposition": conversion_disposition,
            "input_quantity": input_quantity,
            "input_measurement_match_status": measurement_status,
            "input_measurement_matches": measurement_rows,
            "axis_function_list": function_list,
            "axis_function_list_descriptions": function_list_descriptions,
            "function_def_ref_associations": function_def_ref,
            "function_def_ref_descriptions": function_def_ref_descriptions,
            "group_associations": group_names,
            "group_descriptions": group_descriptions,
            "characteristic_reference_count": len(characteristic_refs),
            "characteristic_references": characteristic_refs,
            "same_name_axis_declaration_count": name_counts.get(name, 0),
            "same_address_axis_declaration_count": address_counts.get(address, 0) if address else 0,
            "duplicate_symbols_at_address": duplicate_addresses.get(address, []) if address else [],
            "unresolved_function_list": unresolved_function_list,
            "unresolved_function_def_ref": unresolved_function_def_ref,
            "unresolved_groups": unresolved_groups,
            "unresolved_reasons": unresolved,
            "evidence_class": "cross_arch_donor",
            "sh705x_compatible": False,
            "is_target_proof": False,
        })
    return rows


def axis_catalogue_summary(rows: list[dict], source_keys: list[str]) -> dict:
    def counts(field: str) -> dict[str, int]:
        result = {}
        for row in rows:
            value = row.get(field) or "UNSPECIFIED"
            result[value] = result.get(value, 0) + 1
        return dict(sorted(result.items()))

    by_source = {source: sum(1 for row in rows if row["source_key"] == source) for source in source_keys}
    duplicate_names = {}
    duplicate_addresses = {}
    for row in rows:
        if row["same_name_axis_declaration_count"] > 1:
            duplicate_names[f'{row["source_key"]}:{row["axis_name"]}'] = row["same_name_axis_declaration_count"]
        if row["same_address_axis_declaration_count"] > 1:
            duplicate_addresses[f'{row["source_key"]}:{row["axis_address"]}'] = row["same_address_axis_declaration_count"]
    return {
        "rows": len(rows),
        "rows_by_source": by_source,
        "raw_data_status": counts("raw_data_status"),
        "conversion_disposition": counts("conversion_disposition"),
        "raw_monotonicity": counts("raw_monotonicity"),
        "physical_monotonicity": counts("physical_monotonicity"),
        "input_measurement_match_status": counts("input_measurement_match_status"),
        "axes_with_characteristic_references": sum(1 for row in rows if row["characteristic_reference_count"] > 0),
        "characteristic_reference_edges": sum(row["characteristic_reference_count"] for row in rows),
        "axes_with_function_list_membership": sum(1 for row in rows if row["axis_function_list"]),
        "axes_with_function_def_ref_associations": sum(1 for row in rows if row["function_def_ref_associations"]),
        "axes_with_group_associations": sum(1 for row in rows if row["group_associations"]),
        "duplicate_axis_name_groups": duplicate_names,
        "duplicate_axis_address_groups": duplicate_addresses,
        "rows_with_unresolved_reasons": sum(1 for row in rows if row["unresolved_reasons"]),
        "all_rows_donor_only": all(row["evidence_class"] == "cross_arch_donor" and not row["sh705x_compatible"] and not row["is_target_proof"] for row in rows),
    }


AXIS_CATALOGUE_FIELDS = [
    "source_key", "a2l_path", "a2l_sha256", "calibration_path", "calibration_container_sha256",
    "decoded_calibration_sha256", "processor_identity", "source_byte_order", "axis_symbol_id",
    "axis_name", "axis_description", "axis_address", "address_space", "record_layout",
    "record_layout_definition", "datatype", "element_width_bytes", "max_points",
    "declared_lower_limit", "declared_upper_limit", "declared_data_byte_length", "data_address",
    "decoded_payload_byte_length", "count_header", "stored_count", "stored_count_status",
    "raw_data_status", "raw_byte_order", "raw_payload_sha256", "raw_bytes_hex", "raw_values",
    "raw_monotonicity", "physical_values", "physical_monotonicity", "conversion_method",
    "conversion_type", "conversion_description", "conversion_unit", "conversion_coefficients",
    "conversion_linear_formula", "conversion_linear_scale", "conversion_linear_offset",
    "conversion_table_reference", "conversion_table", "conversion_disposition", "input_quantity",
    "input_measurement_match_status", "input_measurement_matches", "axis_function_list",
    "axis_function_list_descriptions", "function_def_ref_associations", "function_def_ref_descriptions",
    "group_associations", "group_descriptions", "characteristic_reference_count",
    "characteristic_references", "same_name_axis_declaration_count",
    "same_address_axis_declaration_count", "duplicate_symbols_at_address",
    "unresolved_function_list", "unresolved_function_def_ref", "unresolved_groups",
    "unresolved_reasons", "evidence_class", "sh705x_compatible", "is_target_proof",
]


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
    all_axis_catalogue_rows: list[dict] = []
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
        enriched_symbols = []
        for symbol in symbols:
            symbol = dict(symbol)
            symbol["source_key"] = spec["source_key"]
            symbol["evidence_class"] = "cross_arch_donor"
            symbol["sh705x_compatible"] = False
            symbol["is_target_proof"] = False
            symbol["raw_data"] = extract_symbol_raw(symbol, parsed.get("record_layouts", {}), image,
                                                      parsed.get("byte_order", "MSB_FIRST"),
                                                      parsed.get("compu_methods", {}))
            enriched_symbols.append(symbol)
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
        axis_by_name = {s.get("name"): s for s in enriched_symbols if s.get("record_kind") == "AXIS_PTS"}
        for char in (s for s in enriched_symbols if s.get("record_kind") == "CHARACTERISTIC"):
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
        all_axis_catalogue_rows.extend(build_axis_catalogue_rows(spec["source_key"], summary_sources[-1], enriched_symbols, parsed))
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
    axis_catalogue_path = out / "m4r_axis_catalogue_v1.tsv.gz"
    axis_catalogue_manifest_path = out / "m4r_axis_catalogue_manifest_v1.json"
    axis_guide_path = out / "M4R_AXIS_CATALOGUE_V1.md"
    manifest_path = out / "m4r_relational_a2l_manifest_v1.json"

    gzip_jsonl(relational_path, all_relational_rows)
    fields = list(join_rows[0].keys()) if join_rows else [
        "target_address", "donor_source", "donor_symbol", "match_class", "is_target_proof"
    ]
    gzip_tsv(join_path, join_rows, fields)
    axis_tsv_rows = [
        {key: _json_cell(value) if isinstance(value, (list, dict)) else value for key, value in row.items()}
        for row in all_axis_catalogue_rows
    ]
    gzip_tsv(axis_catalogue_path, axis_tsv_rows, AXIS_CATALOGUE_FIELDS)

    axis_source_keys = [x["source_key"] for x in summary_sources]
    axis_summary = axis_catalogue_summary(all_axis_catalogue_rows, axis_source_keys)
    axis_bytes = axis_catalogue_path.read_bytes()
    axis_catalogue_manifest = {
        "schema": "m4r-axis-catalogue-manifest-v1",
        "source_files": [{
            "source_key": x["source_key"], "a2l_path": x["a2l_path"], "a2l_sha256": x["a2l_sha256"],
            "calibration_path": x["calibration_path"],
            "calibration_container_sha256": x["calibration_container_sha256"],
            "decoded_calibration_sha256": x["decoded_calibration_sha256"],
            "processor_identity": x["processor_identity"], "byte_order": x["byte_order"],
            "axis_pts_count": x["symbol_counts_by_kind"]["AXIS_PTS"],
        } for x in summary_sources],
        "counts": axis_summary,
        "output": {"path": axis_catalogue_path.name, "bytes": len(axis_bytes), "sha256": sha256(axis_bytes)},
        "interpretation_rules": [
            "One row is retained for every parsed source-scoped AXIS_PTS declaration; duplicate names and addresses are not collapsed.",
            "AXIS_PTS declarations, CHARACTERISTIC AXIS_DESCR references, FUNCTION_LIST links, FUNCTION DEF/REF links, GROUP links and MEASUREMENT joins are distinct relations.",
            "MEASUREMENT links are exact-name, source-scoped matches; zero and multiple matches are explicit.",
            "Raw calibration values and bytes are primary observations. Physical values are populated only when the existing exporter supports an invertible affine RAT_FUNC conversion.",
            "COMPU_TAB/VTAB declarations are retained as referenced conversion tables; the catalogue does not silently interpolate or reinterpret them.",
            "Every row is cross_arch_donor, sh705x_compatible=false and is_target_proof=false. No donor semantics are transferred to EL19A.",
        ],
    }
    axis_catalogue_manifest_path.write_text(
        json.dumps(axis_catalogue_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    guide_lines = [
        "# M4R Relational Axis Catalogue v1",
        "",
        "This is a donor-side, source-scoped catalogue of every parsed AXIS_PTS declaration in the paired M4R-746 and M4R-712 A2L/calibration inputs.",
        "",
        "## Coverage",
        "",
        f'- Axis rows: **{axis_summary["rows"]}**',
        f'- Rows by source: {_json_cell(axis_summary["rows_by_source"])}',
        f'- Decoded raw axis data: {_json_cell(axis_summary["raw_data_status"])}',
        f'- Exact input-measurement joins: {_json_cell(axis_summary["input_measurement_match_status"])}',
        f'- Characteristic-to-axis reference edges: **{axis_summary["characteristic_reference_edges"]}**',
        "",
        "## Row structure",
        "",
        "Each row preserves A2L/calibration identity, symbol/address/layout/storage, declared point count and limits, raw bytes/hash/values, supported physical conversion results, conversion method/table references, input-quantity measurement matches, characteristic AXIS_PTS_REF edges, FUNCTION_LIST membership, FUNCTION DEF/REF associations, GROUP associations, duplicate notes and unresolved reasons.",
        "",
        "JSON-valued cells are compact JSON strings. Multiple relationships remain arrays; no name/address deduplication is performed.",
        "",
        "## Conversion handling",
        "",
        "Raw values remain authoritative. The current exporter computes physical values only for invertible affine RAT_FUNC definitions. Conversion tables and unsupported nonlinear methods are retained with their declarations and explicit dispositions, not silently evaluated.",
        "",
        "## Evidence boundary",
        "",
        "Both M4R sources are cross-architecture MR20DE-family donor evidence. All rows are marked cross_arch_donor, sh705x_compatible=false, and is_target_proof=false. This catalogue does not authorize EL19A symbol, axis, unit, scaling, conversion or XML promotion. Target-side query and consumer evidence remains mandatory.",
        "",
        "## Pinned sources",
        "",
    ]
    for source in summary_sources:
        guide_lines.append(
            f'- {source["source_key"]}: A2L {source["a2l_path"]} SHA-256 {source["a2l_sha256"]}; '
            f'decoded calibration SHA-256 {source["decoded_calibration_sha256"]}.'
        )
    guide_lines.extend(["", "The compressed TSV and machine-readable manifest are generated by tools/export_m4r_relational_a2l.py."])
    axis_guide_path.write_text("\n".join(guide_lines) + "\n", encoding="utf-8")

    rel_bytes = relational_path.read_bytes()
    join_bytes = join_path.read_bytes()
    axis_manifest_bytes = axis_catalogue_manifest_path.read_bytes()
    axis_guide_bytes = axis_guide_path.read_bytes()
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
            "axis_catalogue_rows": len(all_axis_catalogue_rows),
            "axis_catalogue_rows_by_source": axis_summary["rows_by_source"],
            "axis_catalogue_raw_data_status": axis_summary["raw_data_status"],
            "axis_catalogue_conversion_disposition": axis_summary["conversion_disposition"],
            "axis_catalogue_measurement_match_status": axis_summary["input_measurement_match_status"],
            "axis_catalogue_characteristic_reference_edges": axis_summary["characteristic_reference_edges"],
            "target_candidate_records": len(target_candidate_records),
            "target_join_rows": len(join_rows),
            "target_addresses_joined": len(set(r["target_address"] for r in join_rows)),
            "110DA_Ctp_sta_off_ofs_rows": len(ctp_rows),
            "110DA_match_classes": sorted(set(r["match_class"] for r in ctp_rows)),
        },
        "outputs": {
            relational_path.name: {"bytes": len(rel_bytes), "sha256": sha256(rel_bytes)},
            join_path.name: {"bytes": len(join_bytes), "sha256": sha256(join_bytes)},
            axis_catalogue_path.name: {"bytes": len(axis_bytes), "sha256": sha256(axis_bytes)},
            axis_catalogue_manifest_path.name: {"bytes": len(axis_manifest_bytes), "sha256": sha256(axis_manifest_bytes)},
            axis_guide_path.name: {"bytes": len(axis_guide_bytes), "sha256": sha256(axis_guide_bytes)},
        },
        "interpretation_rules": [
            "All M4R symbols, MEASUREMENTs, AXIS_PTS, COMPU_METHODs/tables, RECORD_LAYOUTs, FUNCTIONs and GROUPs are preserved as relational JSONL records.",
            "Every parsed AXIS_PTS declaration is also flattened into the source-scoped m4r_axis_catalogue_v1.tsv.gz with exact characteristic, measurement and function/group relationships.",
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
