#!/usr/bin/env python3
"""Evidence-ranked crosswalk between verified EL19A ROM axes and M4R donor axes."""
from __future__ import annotations
import csv, gzip, hashlib, json, math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP"
TARGET_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
EXPECTED_TARGET_AXES, EXPECTED_DONOR_AXES = 59, 574
EXPECTED_PAIR_COUNT = EXPECTED_TARGET_AXES * EXPECTED_DONOR_AXES
TARGET_VECTORS = ROOT / "EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_vectors_v1.jsonl"
TARGET_QUERIES = ROOT / "EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv"
TARGET_REGISTER = ROOT / "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json"
DONOR_CATALOGUE = OUT / "m4r_axis_catalogue_v1.tsv.gz"
DONOR_MANIFEST = OUT / "m4r_axis_catalogue_manifest_v1.json"
OUT_TSV = OUT / "el19a_m4r_axis_crosswalk_v1.tsv.gz"
OUT_JSON = OUT / "el19a_m4r_axis_crosswalk_manifest_v1.json"
OUT_MD = OUT / "EL19A_M4R_AXIS_CROSSWALK_V1.md"

FIELDS = [
    "target_rom_sha256", "target_axis_address", "target_axis_record_id", "target_axis_raw_payload_sha256",
    "target_axis_storage_type", "target_axis_width_bytes", "target_axis_signedness", "target_axis_byte_order",
    "target_axis_point_count", "target_axis_raw_values", "target_reader_row_count",
    "target_reader_curve_addresses", "target_reader_context_json", "target_query_vector_concordance",
    "target_query_vector_conflicts", "donor_source", "donor_a2l_sha256", "donor_decoded_calibration_sha256",
    "donor_axis_symbol_id", "donor_axis_name", "donor_axis_description", "donor_axis_address",
    "donor_datatype", "donor_width_bytes", "donor_signedness", "donor_byte_order", "donor_point_count",
    "donor_raw_payload_sha256", "donor_raw_data_status", "donor_raw_values", "donor_raw_monotonicity",
    "donor_physical_values", "donor_physical_monotonicity", "donor_conversion_method", "donor_conversion_type",
    "donor_conversion_unit", "donor_conversion_coefficients", "donor_conversion_disposition",
    "donor_input_quantity", "donor_measurement_match_status", "donor_input_measurement_matches",
    "donor_characteristic_references", "donor_function_list", "donor_function_def_ref", "donor_group_associations",
    "representation_compatibility", "normalized_shape_rmse", "normalized_shape_max_error",
    "normalized_step_profile_rmse", "pearson_r", "target_linearity_rmse", "donor_linearity_rmse",
    "comparison_class", "evidence_strength", "evidence_rank_score", "semantic_transfer", "is_target_proof",
]


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def read_gzip_tsv(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def json_cell(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def parse_json_cell(value: Any, default: Any = None) -> Any:
    if value is None or value == "":
        return default
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def normalize_address(value: Any) -> str:
    if value is None or str(value).strip() == "":
        return ""
    try:
        return f"0x{int(str(value).strip(), 16):05X}"
    except ValueError:
        return str(value).strip().upper()


def datatype_signedness(dtype: Any) -> str:
    value = str(dtype or "").upper()
    if value.startswith(("U", "UINT")):
        return "unsigned"
    if value.startswith(("S", "INT", "WORD", "BYTE", "LONG")):
        return "signed"
    return "unknown"


def numeric_values(value: Any) -> list[float] | None:
    parsed = parse_json_cell(value, default=value if isinstance(value, list) else None)
    if not isinstance(parsed, list) or len(parsed) < 2:
        return None
    try:
        result = [float(x) for x in parsed]
    except (TypeError, ValueError):
        return None
    return result if all(math.isfinite(x) for x in result) else None


def normalized(values: list[float]) -> list[float] | None:
    lo, hi = min(values), max(values)
    if hi == lo:
        return None
    return [(x - lo) / (hi - lo) for x in values]


def linearity_rmse(values: list[float]) -> float | None:
    norm = normalized(values)
    if norm is None or len(norm) < 3:
        return None
    expected = [i / (len(norm) - 1) for i in range(len(norm))]
    if values[-1] < values[0]:
        expected = list(reversed(expected))
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(norm, expected)) / len(norm))


def rmse(a: list[float], b: list[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) / len(a))


def max_error(a: list[float], b: list[float]) -> float:
    return max(abs(x - y) for x, y in zip(a, b))


def step_profile(values: list[float]) -> list[float] | None:
    norm = normalized(values)
    return [b - a for a, b in zip(norm, norm[1:])] if norm is not None and len(norm) >= 3 else None


def pearson(a: list[float], b: list[float]) -> float | None:
    if len(a) != len(b) or len(a) < 2:
        return None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    da, db = [x - ma for x in a], [x - mb for x in b]
    denom = math.sqrt(sum(x*x for x in da) * sum(x*x for x in db))
    return sum(x*y for x, y in zip(da, db)) / denom if denom else None


def classify_pair(target: dict, donor: dict) -> dict:
    tv, dv = numeric_values(target.get("raw_values")), numeric_values(donor.get("raw_values"))
    tcount, dcount = int(target.get("count") or 0), int(donor.get("max_points") or 0)
    tw, dw = int(target.get("element_width_bytes") or 0), int(donor.get("element_width_bytes") or 0)
    tsigned = str(target.get("signedness") or datatype_signedness(target.get("storage_type")))
    dsigned = datatype_signedness(donor.get("datatype"))
    repr_ok = bool(tw and dw and tw == dw and tsigned == dsigned)
    result = {
        "representation_compatibility": "COMPATIBLE" if repr_ok else "WIDTH_OR_SIGNEDNESS_CONFLICT",
        "normalized_shape_rmse": None, "normalized_shape_max_error": None,
        "normalized_step_profile_rmse": None, "pearson_r": None,
        "target_linearity_rmse": linearity_rmse(tv) if tv else None,
        "donor_linearity_rmse": linearity_rmse(dv) if dv else None,
        "comparison_class": "NO_MATCH", "evidence_strength": "NONE", "evidence_rank_score": 0,
    }
    if tv is None:
        result["comparison_class"] = "TARGET_RAW_VECTOR_UNAVAILABLE"
        return result
    if str(donor.get("raw_data_status") or "") != "OK" or dv is None:
        result["comparison_class"] = "DONOR_RAW_VECTOR_UNAVAILABLE"
        return result
    if tcount != dcount or len(tv) != len(dv):
        result["comparison_class"] = "POINT_COUNT_MISMATCH"
        return result
    if tv == dv:
        cls, strength, score = (
            ("EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION", "VERY_HIGH_STRUCTURAL", 100)
            if repr_ok else
            ("EXACT_RAW_VECTOR_REPRESENTATION_CONFLICT", "HIGH_NUMERIC_ONLY", 88)
        )
    elif tv == list(reversed(dv)):
        cls, strength, score = (
            ("EXACT_REVERSED_RAW_VECTOR", "HIGH_STRUCTURAL_REVERSED", 82)
            if repr_ok else
            ("EXACT_REVERSED_VECTOR_REPRESENTATION_CONFLICT", "MEDIUM_NUMERIC_ONLY", 72)
        )
    else:
        tn, dn = normalized(tv), normalized(dv)
        tp, dp = step_profile(tv), step_profile(dv)
        if tn is not None and dn is not None:
            result["normalized_shape_rmse"] = rmse(tn, dn)
            result["normalized_shape_max_error"] = max_error(tn, dn)
        if tp is not None and dp is not None:
            result["normalized_step_profile_rmse"] = rmse(tp, dp)
        result["pearson_r"] = pearson(tv, dv)
        tl, dl = result["target_linearity_rmse"], result["donor_linearity_rmse"]
        nonlinear_both = tl is not None and dl is not None and tl > 0.015 and dl > 0.015
        shape_rmse, step_rmse = result["normalized_shape_rmse"], result["normalized_step_profile_rmse"]
        close = shape_rmse is not None and shape_rmse <= 1e-8 and (step_rmse is None or step_rmse <= 1e-8)
        near = shape_rmse is not None and shape_rmse <= 0.005 and (step_rmse is None or step_rmse <= 0.015)
        if close and nonlinear_both:
            cls, strength, score = "AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR", "HIGH_SHAPE_ONLY", 74
        elif near and nonlinear_both:
            cls, strength, score = "AFFINE_NORMALIZED_SHAPE_CLOSE_NONLINEAR", "MEDIUM_SHAPE_ONLY", 60
        elif close or near:
            cls, strength, score = "GENERIC_LINEAR_OR_MONOTONIC_SHAPE_ONLY", "LOW_NONDISCRIMINATIVE", 18
        elif result["pearson_r"] is not None and abs(result["pearson_r"]) >= 0.995:
            cls, strength, score = "CORRELATION_ONLY_WEAK", "VERY_LOW_WEAK_CORRELATION", 8
        else:
            cls, strength, score = "NO_MATCH", "NONE", 0
    result.update(comparison_class=cls, evidence_strength=strength, evidence_rank_score=score)
    return result


def parse_axis_query_values(value: str) -> list[int] | None:
    if not value:
        return None
    parts = [part.strip() for part in value.split(",") if part.strip()]
    for base in (0, 10):
        try:
            return [int(part, base) for part in parts]
        except ValueError:
            continue
    return None


def build_reader_context(target_axes: list[dict], query_rows: list[dict[str, str]]) -> dict[str, dict]:
    target_by_address = {normalize_address(x.get("address")): x for x in target_axes}
    by_address: dict[str, list[dict]] = {address: [] for address in target_by_address}
    for query in query_rows:
        address = normalize_address(query.get("axis_rom_address"))
        if not address or address not in target_by_address:
            continue
        target = target_by_address[address]
        target_values = [int(x) for x in (target.get("raw_values") or [])]
        query_values = parse_axis_query_values(query.get("axis_raw_values_or_grid") or "")
        qid = (query.get("axis_vector_record_id") or "").strip()
        target_id = str(target.get("record_id") or "")
        id_status = "NO_QUERY_VECTOR_ID" if not qid else ("MATCH" if qid == target_id else "RECORD_ID_MISMATCH")
        value_status = "NO_QUERY_VECTOR_VALUES" if query_values is None else ("MATCH" if query_values == target_values else "VALUE_VECTOR_MISMATCH")
        conflicts = [x for x in (id_status, value_status) if x not in ("MATCH", "NO_QUERY_VECTOR_ID", "NO_QUERY_VECTOR_VALUES")]
        by_address[address].append({
            "row_id": query.get("row_id"), "curve_address": query.get("curve_address"),
            "reader_call_pc": query.get("reader_call_pc"), "literal_pointer_load_pc": query.get("literal_pointer_load_pc"),
            "caller_function": query.get("caller_function"), "helper_entry": query.get("helper_entry"),
            "query_source_class": query.get("query_source_class"), "query_operand": query.get("query_operand"),
            "query_producer_lineage": query.get("query_producer_lineage"),
            "ordered_query_transform": query.get("ordered_query_transform"),
            "selector_or_mode_branch": query.get("selector_or_mode_branch"), "axis_kind": query.get("axis_kind"),
            "axis_vector_record_id": qid, "axis_record_id_status": id_status, "axis_values_status": value_status,
            "axis_query_concordance": "CONFLICT" if conflicts else "NO_CONFLICT",
            "lookup_search_interpolation_clamp": query.get("lookup_search_interpolation_clamp"),
            "result_staging_or_first_consumer": query.get("result_staging_or_first_consumer"),
            "semantic_completion_status": query.get("semantic_completion_status"),
            "physical_domain_status": query.get("physical_domain_status"),
            "supported_physical_conversion": query.get("supported_physical_conversion"),
            "confidence": query.get("confidence"), "unresolved_boundary": query.get("unresolved_boundary"),
        })
    result = {}
    for address, rows in by_address.items():
        rows.sort(key=lambda x: (x.get("curve_address") or "", x.get("reader_call_pc") or "", x.get("row_id") or ""))
        conflicts = [r for r in rows if r["axis_query_concordance"] == "CONFLICT"]
        result[address] = {
            "rows": rows, "concordance": "CONFLICT" if conflicts else ("MATCH_OR_NO_CONFLICT" if rows else "NO_READER_REGISTER_ROW"),
            "conflicts": conflicts,
        }
    return result


def make_row(target: dict, reader: dict, donor: dict, metrics: dict) -> dict:
    return {
        "target_rom_sha256": target.get("target_rom_sha256") or TARGET_SHA256,
        "target_axis_address": normalize_address(target.get("address")),
        "target_axis_record_id": target.get("record_id"),
        "target_axis_raw_payload_sha256": target.get("payload_sha256"),
        "target_axis_storage_type": target.get("storage_type"),
        "target_axis_width_bytes": target.get("element_width_bytes"),
        "target_axis_signedness": target.get("signedness"),
        "target_axis_byte_order": target.get("byte_order"),
        "target_axis_point_count": target.get("count"),
        "target_axis_raw_values": target.get("raw_values"),
        "target_reader_row_count": len(reader["rows"]),
        "target_reader_curve_addresses": sorted({x["curve_address"] for x in reader["rows"] if x.get("curve_address")}),
        "target_reader_context_json": reader["rows"],
        "target_query_vector_concordance": reader["concordance"],
        "target_query_vector_conflicts": reader["conflicts"],
        "donor_source": donor.get("source_key"), "donor_a2l_sha256": donor.get("a2l_sha256"),
        "donor_decoded_calibration_sha256": donor.get("decoded_calibration_sha256"),
        "donor_axis_symbol_id": donor.get("axis_symbol_id"), "donor_axis_name": donor.get("axis_name"),
        "donor_axis_description": donor.get("axis_description"), "donor_axis_address": donor.get("axis_address"),
        "donor_datatype": donor.get("datatype"), "donor_width_bytes": donor.get("element_width_bytes"),
        "donor_signedness": datatype_signedness(donor.get("datatype")),
        "donor_byte_order": donor.get("raw_byte_order") or donor.get("source_byte_order"),
        "donor_point_count": donor.get("max_points"), "donor_raw_payload_sha256": donor.get("raw_payload_sha256"),
        "donor_raw_data_status": donor.get("raw_data_status"), "donor_raw_values": parse_json_cell(donor.get("raw_values")),
        "donor_raw_monotonicity": donor.get("raw_monotonicity"),
        "donor_physical_values": parse_json_cell(donor.get("physical_values")),
        "donor_physical_monotonicity": donor.get("physical_monotonicity"),
        "donor_conversion_method": donor.get("conversion_method"), "donor_conversion_type": donor.get("conversion_type"),
        "donor_conversion_unit": donor.get("conversion_unit"),
        "donor_conversion_coefficients": parse_json_cell(donor.get("conversion_coefficients")),
        "donor_conversion_disposition": donor.get("conversion_disposition"),
        "donor_input_quantity": donor.get("input_quantity"),
        "donor_measurement_match_status": donor.get("input_measurement_match_status"),
        "donor_input_measurement_matches": parse_json_cell(donor.get("input_measurement_matches"), []),
        "donor_characteristic_references": parse_json_cell(donor.get("characteristic_references"), []),
        "donor_function_list": parse_json_cell(donor.get("axis_function_list"), []),
        "donor_function_def_ref": parse_json_cell(donor.get("function_def_ref_associations"), []),
        "donor_group_associations": parse_json_cell(donor.get("group_associations"), []),
        "representation_compatibility": metrics["representation_compatibility"],
        "normalized_shape_rmse": metrics["normalized_shape_rmse"],
        "normalized_shape_max_error": metrics["normalized_shape_max_error"],
        "normalized_step_profile_rmse": metrics["normalized_step_profile_rmse"],
        "pearson_r": metrics["pearson_r"], "target_linearity_rmse": metrics["target_linearity_rmse"],
        "donor_linearity_rmse": metrics["donor_linearity_rmse"],
        "comparison_class": metrics["comparison_class"], "evidence_strength": metrics["evidence_strength"],
        "evidence_rank_score": metrics["evidence_rank_score"], "semantic_transfer": False, "is_target_proof": False,
    }


def tsv_cell(value: Any) -> Any:
    return json_cell(value) if isinstance(value, (list, dict)) else value


def write_gzip_tsv(path: Path, rows: list[dict]) -> None:
    import io
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=FIELDS, delimiter="\t", lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: tsv_cell(row.get(k)) for k in FIELDS})
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as stream:
            stream.write(buf.getvalue().encode("utf-8"))


def build() -> dict:
    target_register = json.loads(TARGET_REGISTER.read_text(encoding="utf-8"))
    donor_manifest = json.loads(DONOR_MANIFEST.read_text(encoding="utf-8"))
    if target_register.get("target", {}).get("source_sha256") != TARGET_SHA256:
        raise RuntimeError("Target ROM identity pin mismatch")
    donor_rows = sorted(read_gzip_tsv(DONOR_CATALOGUE), key=lambda x: (x.get("source_key", ""), x.get("axis_symbol_id", "")))
    target_all_vectors = read_jsonl(TARGET_VECTORS)
    target_axes = [x for x in target_all_vectors if x.get("vector_role") == "ROM_AXIS" and x.get("validation") == "DIRECT_TARGET_ROM_BYTES_VERIFIED"]
    if any(x.get("target_rom_sha256") != TARGET_SHA256 for x in target_axes):
        raise RuntimeError("A target axis is not pinned to the target ROM SHA")
    target_axes.sort(key=lambda x: (int(str(x["address"]), 16), x.get("record_id", "")))
    query_rows = read_tsv(TARGET_QUERIES)
    reader_context = build_reader_context(target_axes, query_rows)
    if len(target_axes) != EXPECTED_TARGET_AXES:
        raise RuntimeError(f"Expected {EXPECTED_TARGET_AXES} verified target axes, got {len(target_axes)}")
    if len(donor_rows) != EXPECTED_DONOR_AXES or donor_manifest.get("counts", {}).get("rows") != len(donor_rows):
        raise RuntimeError("Donor catalogue row count disagrees with its manifest")
    source_counts = dict(Counter(x.get("source_key", "") for x in donor_rows))
    if source_counts != {"M4R-746": 317, "M4R-712": 257}:
        raise RuntimeError(f"Donor source split mismatch: {source_counts}")

    pair_rows, classes, per_target = [], Counter(), {}
    for target in target_axes:
        address = normalize_address(target.get("address"))
        context = reader_context.get(address, {"rows": [], "concordance": "NO_READER_REGISTER_ROW", "conflicts": []})
        candidates = []
        for donor in donor_rows:
            metrics = classify_pair(target, donor)
            row = make_row(target, context, donor, metrics)
            pair_rows.append(row)
            classes[metrics["comparison_class"]] += 1
            if metrics["evidence_rank_score"] > 0:
                candidates.append(row)
        candidates.sort(key=lambda r: (
            -int(r["evidence_rank_score"]),
            float(r["normalized_shape_rmse"]) if r["normalized_shape_rmse"] is not None else 999.0,
            r["donor_source"] or "", r["donor_axis_name"] or "", r["donor_axis_address"] or "",
        ))
        per_target[address] = {
            "target_axis_record_id": target.get("record_id"), "target_axis_count": target.get("count"),
            "target_axis_values": target.get("raw_values"), "target_payload_sha256": target.get("payload_sha256"),
            "reader_row_count": len(context["rows"]), "reader_concordance": context["concordance"],
            "reader_curve_addresses": sorted({x["curve_address"] for x in context["rows"] if x.get("curve_address")}),
            "reader_context": context["rows"], "candidate_pair_count": len(candidates),
            "top_candidates": [{
                "source": c["donor_source"], "axis_name": c["donor_axis_name"],
                "axis_address": c["donor_axis_address"], "symbol_id": c["donor_axis_symbol_id"],
                "classification": c["comparison_class"], "strength": c["evidence_strength"],
                "score": c["evidence_rank_score"], "normalized_shape_rmse": c["normalized_shape_rmse"],
                "step_profile_rmse": c["normalized_step_profile_rmse"], "input_quantity": c["donor_input_quantity"],
                "measurement_match_status": c["donor_measurement_match_status"],
                "measurement_matches": c["donor_input_measurement_matches"],
                "characteristic_references": c["donor_characteristic_references"],
                "conversion_method": c["donor_conversion_method"], "conversion_unit": c["donor_conversion_unit"],
            } for c in candidates[:5]],
        }

    if len(pair_rows) != EXPECTED_PAIR_COUNT:
        raise RuntimeError(f"Expected {EXPECTED_PAIR_COUNT} pair rows, got {len(pair_rows)}")
    if any(x["semantic_transfer"] or x["is_target_proof"] for x in pair_rows):
        raise RuntimeError("A donor comparison row was marked as target proof")
    pair_ids = {(x["target_axis_address"], x["donor_source"], x["donor_axis_symbol_id"]) for x in pair_rows}
    if len(pair_ids) != len(pair_rows):
        raise RuntimeError("Pair identity collision or silent duplicate collapse")

    write_gzip_tsv(OUT_TSV, pair_rows)
    tsv_raw = OUT_TSV.read_bytes()
    query_axis_rows = [x for x in query_rows if normalize_address(x.get("axis_rom_address"))]
    reader_linked = sum(1 for x in per_target.values() if x["reader_row_count"])
    reader_conflicts = sum(1 for x in per_target.values() if x["reader_concordance"] == "CONFLICT")
    axes_with_candidates = sum(1 for x in per_target.values() if x["candidate_pair_count"])
    source_pins = [{
        "source_key": x.get("source_key"), "a2l_path": x.get("a2l_path"), "a2l_sha256": x.get("a2l_sha256"),
        "calibration_path": x.get("calibration_path"), "calibration_container_sha256": x.get("calibration_container_sha256"),
        "decoded_calibration_sha256": x.get("decoded_calibration_sha256"), "axis_pts_count": x.get("axis_pts_count"),
    } for x in donor_manifest.get("source_files", [])]
    summary = {
        "schema": "el19a-m4r-axis-crosswalk-v1",
        "target": {
            "rom_sha256": TARGET_SHA256, "axis_vector_file": str(TARGET_VECTORS.relative_to(ROOT)),
            "axis_vector_file_sha256": sha256_bytes(TARGET_VECTORS.read_bytes()),
            "reader_query_file": str(TARGET_QUERIES.relative_to(ROOT)),
            "reader_query_file_sha256": sha256_bytes(TARGET_QUERIES.read_bytes()),
            "address_register_file": str(TARGET_REGISTER.relative_to(ROOT)),
            "address_register_file_sha256": sha256_bytes(TARGET_REGISTER.read_bytes()),
            "verified_rom_axis_count": len(target_axes),
            "excluded_non_rom_vector_rows": sum(1 for x in target_all_vectors if x.get("vector_role") in ("STATIC_USER_PRESENTATION_AXIS", "IMPLICIT_RUNTIME_QUERY_GRID")),
        },
        "donor": {
            "axis_catalogue_file": str(DONOR_CATALOGUE.relative_to(ROOT)),
            "axis_catalogue_sha256": sha256_bytes(DONOR_CATALOGUE.read_bytes()),
            "axis_manifest_sha256": sha256_bytes(DONOR_MANIFEST.read_bytes()),
            "axis_declaration_count": len(donor_rows), "source_counts": source_counts, "source_pins": source_pins,
            "donor_rows_with_raw_values": sum(1 for x in donor_rows if x.get("raw_data_status") == "OK"),
            "donor_rows_without_declared_count": sum(1 for x in donor_rows if x.get("raw_data_status") != "OK"),
        },
        "comparison": {
            "pair_rows": len(pair_rows), "expected_pair_rows": EXPECTED_PAIR_COUNT,
            "classification_counts": dict(sorted(classes.items())),
            "axes_with_any_ranked_candidates": axes_with_candidates,
            "target_axes_linked_to_reader_register": reader_linked,
            "reader_register_rows_with_axis_addresses": len(query_axis_rows),
            "distinct_axis_addresses_in_query_register": len(set(normalize_address(x.get("axis_rom_address")) for x in query_axis_rows)),
            "target_axes_with_reader_vector_conflicts": reader_conflicts,
            "reader_register_total_rows": len(query_rows),
            "non_transfer_flags_all_false": all(not x["semantic_transfer"] and not x["is_target_proof"] for x in pair_rows),
        },
        "per_target_axis": per_target,
        "ranking_policy": [
            "Exact numeric sequence with compatible width/signedness is strongest structural correspondence, not semantic equivalence.",
            "Exact numeric equality with conflicting storage width or signedness is retained but demoted.",
            "Exact reverse vectors are distinct because lookup orientation may matter.",
            "Affine-normalized shape matches are stronger only when both sequences show non-linear breakpoint spacing; they remain shape-only.",
            "Near-linear and generic monotonic shapes are weak review leads.",
            "Correlation-only matches are weakest and never establish a physical domain.",
            "Endian differences are handled only through each source's already-decoded numeric values; no cross-source raw-byte comparison is made.",
            "Donor conversions, units, measurements, functions and characteristic references are context only.",
            "semantic_transfer and is_target_proof remain false for all donor comparisons.",
        ],
        "output": {"path": OUT_TSV.name, "bytes": len(tsv_raw), "sha256": sha256_bytes(tsv_raw), "rows": len(pair_rows)},
    }
    lines = [
        "# EL19A / M4R Axis-First Crosswalk v1", "", "## Scope and denominator", "",
        f'- Verified EL19A ROM axes: **{len(target_axes)}** (ROM SHA-256 {TARGET_SHA256}).',
        f'- M4R donor AXIS_PTS declarations: **{len(donor_rows)}** (M4R-746 317; M4R-712 257).',
        f'- Pairwise comparisons retained, including NO_MATCH rows: **{len(pair_rows)}**.',
        f'- Target query-register rows: **{len(query_rows)}** total; **{len(query_axis_rows)}** include a ROM-axis address.',
        f'- Target axes with reader-register context: **{reader_linked} / {len(target_axes)}**.',
        f'- Reader-vector concordance conflicts: **{reader_conflicts}** target axes.',
        "", "The 9 static user-presentation axes and one implicit runtime query grid are excluded from the numeric ROM-axis denominator.",
        "", "## Pair classification counts", "", "| Class | Pair rows |", "|---|---:|",
    ]
    for name, count in sorted(classes.items()):
        lines.append(f"| {name} | {count} |")
    lines.extend(["", "## Highest-ranked target-axis leads", "",
                  "These are structural comparisons only. M4R-746 and M4R-712 are related engine-family observations, not independent confirmations.", ""])
    interesting = []
    for address, item in per_target.items():
        for candidate in item["top_candidates"]:
            if candidate["score"] >= 60:
                interesting.append((candidate["score"], address, item, candidate))
    interesting.sort(key=lambda x: (-x[0], x[1], x[3]["source"], x[3]["axis_name"]))
    if interesting:
        lines.extend([
            "| EL19A axis | M4R source | M4R AXIS_PTS | Address | Match class | Evidence | Linked EL19A curves |",
            "|---|---|---|---|---|---|---|",
        ])
        for score, address, item, candidate in interesting[:30]:
            curves = ", ".join(item["reader_curve_addresses"][:4])
            if len(item["reader_curve_addresses"]) > 4:
                curves += f" (+{len(item['reader_curve_addresses']) - 4})"
            lines.append(
                f'| {address} | {candidate["source"]} | {candidate["axis_name"]} | '
                f'{candidate["axis_address"]} | {candidate["classification"]} | '
                f'{candidate["strength"]} ({score}) | {curves or "not indexed"} |'
            )
    else:
        lines.append("No high-ranked exact or nonlinear affine-shape candidates were found in this donor cohort.")
    lines.extend([
        "", "## Reader and semantic boundary", "",
        "Reader/query metadata is joined by exact target axis address; each curve/callsite row is preserved and its vector ID and values are checked independently.",
        "",
        "For 0x110DA, the immediate query remains U8[FFFF84BE], zero-extended into the lookup query register. Its upstream writer and physical domain remain unresolved. A matching M4R axis is not permission to label it coolant temperature or transfer M4R conversion units.",
        "", "## Donor relationship context", "",
        "Each pair retains donor conversion declarations, input quantity and MEASUREMENT joins, characteristic AXIS_PTS references, FUNCTION DEF/REF, FUNCTION_LIST and GROUP declarations.",
        "", "## Interpretation limits", "",
        "- Exact breakpoint equality or affine-normalized shape is structural evidence only; neither proves shared calibration meaning.",
        "- Similar point counts, monotonicity, linear ramps and Pearson correlation are weak evidence.",
        "- Donor units and conversions are never substituted for the unresolved target physical domain.",
        "- No target XML, axis, query register or semantic finding is modified by this crosswalk.",
        "", "The compressed TSV contains every target-axis × donor-axis pair; the JSON manifest contains per-target reader context and the top candidate records.", "",
    ])
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    summary["output"]["markdown_path"] = OUT_MD.name
    summary["output"]["markdown_bytes"] = OUT_MD.stat().st_size
    summary["output"]["markdown_sha256"] = sha256_bytes(OUT_MD.read_bytes())
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "target_axes": len(target_axes), "donor_axes": len(donor_rows), "pair_rows": len(pair_rows),
        "classification_counts": dict(sorted(classes.items())), "reader_axes": reader_linked,
        "reader_query_rows": len(query_rows), "reader_conflicts": reader_conflicts,
        "high_rank_candidates": interesting[:30], "output": summary["output"],
    }, ensure_ascii=False, indent=2))
    return summary


if __name__ == "__main__":
    build()
