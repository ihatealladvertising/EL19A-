#!/usr/bin/env python3
"""Build a deterministic metadata-level Nissan calibration template library.

This v0.1 consumes the pinned cross-ROM registry TSVs. It does NOT decode ROM
bytes or infer target semantics. Explicit static axis values embedded in XML
are indexed as donor templates; table payloads are represented by hashes only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

SCHEMA = "nissan-calibration-template-library-v0.1"
INPUTS = {
    "table_definitions": "table_definition_registry_v1.tsv",
    "table_rom_assignments": "table_rom_assignment_registry_v1.tsv",
    "verified_labels": "verified_label_links_v1.tsv",
}
OUTPUTS = {
    "table_families": "nissan_table_family_profiles_v0_1.tsv",
    "geometry_variants": "nissan_table_geometry_variants_v0_1.tsv",
    "payload_exemplars": "nissan_payload_exemplar_index_v0_1.tsv",
    "axis_templates": "nissan_axis_value_templates_v0_1.tsv",
    "axis_occurrences": "nissan_axis_template_occurrences_v0_1.tsv",
    "family_cooccurrence": "nissan_table_family_cooccurrence_v0_1.tsv",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_tsv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path: Path, fields: Sequence[str], rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fields), delimiter="\t", lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")) if isinstance(v, (dict, list, tuple)) else ("" if v is None else v) for k, v in row.items()})


def parse_json(value: Optional[str], fallback: Any) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return fallback


def norm_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


def norm_number_or_text(value: Any) -> str:
    """Normalize equivalent numeric strings while preserving categorical tokens."""
    s = norm_text(value)
    if not s:
        return ""
    try:
        d = Decimal(s)
        if not d.is_finite():
            return s
        if d == 0:
            return "0"
        return format(d.normalize(), "f")
    except (InvalidOperation, ValueError):
        return s


def axis_value_kind(values: Sequence[Any]) -> str:
    if not values:
        return "EMPTY"
    numeric = 0
    for v in values:
        try:
            d = Decimal(norm_text(v))
            if d.is_finite():
                numeric += 1
        except (InvalidOperation, ValueError):
            pass
    if numeric == len(values):
        return "NUMERIC"
    if numeric == 0:
        return "CATEGORICAL"
    return "MIXED"


def axis_monotonicity(values: Sequence[Any]) -> str:
    if len(values) < 2 or axis_value_kind(values) != "NUMERIC":
        return "NOT_APPLICABLE"
    nums = [Decimal(norm_text(v)) for v in values]
    if all(a < b for a, b in zip(nums, nums[1:])):
        return "STRICT_ASCENDING"
    if all(a > b for a, b in zip(nums, nums[1:])):
        return "STRICT_DESCENDING"
    if all(a <= b for a, b in zip(nums, nums[1:])):
        return "NONDECREASING"
    if all(a >= b for a, b in zip(nums, nums[1:])):
        return "NONINCREASING"
    return "NON_MONOTONIC"


def axis_step_profile(values: Sequence[Any]) -> str:
    if len(values) < 2 or axis_value_kind(values) != "NUMERIC":
        return ""
    nums = [Decimal(norm_text(v)) for v in values]
    diffs = [b - a for a, b in zip(nums, nums[1:])]
    uniq = sorted(set(diffs))
    if len(uniq) == 1:
        return norm_number_or_text(str(uniq[0]))
    return "VARIABLE:" + ",".join(norm_number_or_text(str(x)) for x in uniq[:12])


def geometry_key(row: Dict[str, str]) -> Tuple[str, ...]:
    return (
        norm_text(row.get("table_type")).upper(),
        norm_text(row.get("storagetype")).lower(),
        norm_text(row.get("element_width_bytes")),
        norm_text(row.get("byte_order")).lower(),
        norm_text(row.get("sizex")),
        norm_text(row.get("sizey")),
        norm_text(row.get("byte_length")),
    )


def axis_signature(role: str, values: Sequence[Any]) -> Tuple[str, str, List[str]]:
    normalized = [norm_number_or_text(v) for v in values]
    kind = axis_value_kind(values)
    canonical = json.dumps({"role": role, "kind": kind, "values": normalized}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest(), kind, normalized


def build_library(input_dir: Path, output_dir: Path) -> dict:
    paths = {k: input_dir / v for k, v in INPUTS.items()}
    missing = [str(p) for p in paths.values() if not p.is_file()]
    if missing:
        raise FileNotFoundError("Missing required inputs: " + "; ".join(missing))
    inputs_meta = {k: {"path": p.name, "sha256": sha256_file(p), "bytes": p.stat().st_size} for k, p in paths.items()}

    definitions = read_tsv(paths["table_definitions"])
    assignments = read_tsv(paths["table_rom_assignments"])
    labels = read_tsv(paths["verified_labels"])

    # Strictly verified labels are separate from mere exact-FID document links.
    strict_by_decl: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
    for row in labels:
        strict_by_decl[(row.get("xml_doc_id", ""), row.get("table_index", ""))].append(row)

    assignment_by_decl: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
    for row in assignments:
        assignment_by_decl[(row.get("doc_id", ""), row.get("table_index", ""))].append(row)

    # Keep declaration grain. A name may legitimately have multiple geometries,
    # scales, axis conventions, definitions, or payload variants.
    name_rows: Dict[str, List[dict]] = defaultdict(list)
    geom_rows: Dict[Tuple[str, Tuple[str, ...]], List[dict]] = defaultdict(list)
    payload_rows: List[dict] = []
    axis_occurrences: List[dict] = []
    axis_buckets: Dict[str, List[dict]] = defaultdict(list)

    for row in definitions:
        name = norm_text(row.get("table_name")) or "<EMPTY_NAME>"
        doc_id = row.get("doc_id", "")
        table_index = row.get("table_index", "")
        decl_key = (doc_id, table_index)
        strict = strict_by_decl.get(decl_key, [])
        linked_assignments = assignment_by_decl.get(decl_key, [])
        row2 = dict(row)
        row2["_strict"] = strict
        row2["_assignments"] = linked_assignments
        row2["_name"] = name
        row2["_geometry"] = geometry_key(row)
        name_rows[name].append(row2)
        geom_rows[(name, row2["_geometry"])].append(row2)

        # Payload exemplar index preserves one row per strict declaration/image.
        for label in strict:
            payload_rows.append({
                "table_name": name,
                "table_category": row.get("table_category", ""),
                "xml_doc_id": doc_id,
                "table_index": table_index,
                "xml_source_sha256": row.get("xml_source_sha256", ""),
                "rom_sha256": label.get("rom_sha256", ""),
                "rom_fid": label.get("rom_fid", ""),
                "rom_source_path": label.get("rom_source_path", ""),
                "cohort": label.get("cohort", ""),
                "address": label.get("address", ""),
                "byte_length": label.get("byte_length", ""),
                "payload_sha256": label.get("payload_sha256", ""),
                "evidence_tier": label.get("evidence_tier", ""),
                "identity_match_basis": label.get("identity_match_basis", ""),
                "source_evidence_class": "strict_verified_donor_payload_label",
                "is_target_proof": "FALSE",
            })

        # XML embeds some fixed/static axis vectors. Index only explicit values.
        axes = parse_json(row.get("axes_json"), [])
        if not isinstance(axes, list):
            axes = []
        for axis_no, axis in enumerate(axes, start=1):
            if not isinstance(axis, dict):
                continue
            values = axis.get("static_values") or []
            if not isinstance(values, list) or not values:
                continue
            role = norm_text(axis.get("type")).upper() or f"AXIS_{axis_no}"
            sig, kind, normalized_values = axis_signature(role, values)
            axis_row = {
                "axis_template_id": "AXT:" + sig[:20],
                "axis_signature_sha256": sig,
                "axis_role": role,
                "axis_name": norm_text(axis.get("name")),
                "axis_value_kind": kind,
                "value_count": len(values),
                "monotonicity": axis_monotonicity(values),
                "constant_step": axis_step_profile(values),
                "minimum_value": min(normalized_values, key=lambda x: Decimal(x)) if kind == "NUMERIC" else "",
                "maximum_value": max(normalized_values, key=lambda x: Decimal(x)) if kind == "NUMERIC" else "",
                "values_raw_json": json.dumps([str(v) for v in values], ensure_ascii=False, separators=(",", ":")),
                "values_normalized_json": json.dumps(normalized_values, ensure_ascii=False, separators=(",", ":")),
                "table_name": name,
                "table_category": row.get("table_category", ""),
                "xml_doc_id": doc_id,
                "table_index": table_index,
                "xml_source_sha256": row.get("xml_source_sha256", ""),
                "axis_storageaddress": axis.get("storageaddress", ""),
                "axis_storagetype": axis.get("storagetype", ""),
                "axis_scaling": axis.get("scaling", ""),
                "strict_label_rom_count": len({x.get("rom_sha256") for x in strict if x.get("rom_sha256")}),
                "exact_fid_linked_rom_count": len({x.get("rom_sha256") for x in linked_assignments if x.get("rom_sha256") and x.get("assignment_tier") in ("EXACT_FID_IDENTITY_ONLY", "EXACT_FID_PLUS_BYTE_AND_GEOMETRY")}),
                "source_evidence_class": row.get("table_evidence_class", "donor"),
                "is_target_proof": "FALSE",
            }
            axis_occurrences.append(axis_row)
            axis_buckets[sig].append(axis_row)

    # Aggregate family rows by name without flattening away geometry variants.
    family_rows = []
    for name in sorted(name_rows, key=lambda x: (x.casefold(), x)):
        group = name_rows[name]
        all_docs = {r.get("doc_id", "") for r in group if r.get("doc_id")}
        strict_rows = [x for r in group for x in r["_strict"] if x.get("rom_sha256")]
        strict_roms = {x.get("rom_sha256", "") for x in strict_rows}
        strict_7058 = {x.get("rom_sha256", "") for x in strict_rows if x.get("cohort") == "SH7058_1MiB"}
        strict_7055 = {x.get("rom_sha256", "") for x in strict_rows if x.get("cohort") == "SH7055_512KiB"}
        strict_other = {x.get("rom_sha256", "") for x in strict_rows if x.get("cohort") not in ("SH7058_1MiB", "SH7055_512KiB")}
        exact_fid_roms = {x.get("rom_sha256", "") for r in group for x in r["_assignments"] if x.get("rom_sha256") and x.get("assignment_tier") in ("EXACT_FID_IDENTITY_ONLY", "EXACT_FID_PLUS_BYTE_AND_GEOMETRY")}
        categories = sorted({norm_text(r.get("table_category")) for r in group if norm_text(r.get("table_category"))})
        types = Counter(norm_text(r.get("table_type")).upper() for r in group if norm_text(r.get("table_type")))
        storage = Counter(norm_text(r.get("storagetype")).lower() for r in group if norm_text(r.get("storagetype")))
        scales = Counter((norm_text(r.get("scaling_units")), norm_text(r.get("scaling_expression"))) for r in group)
        payload_hashes = {x.get("payload_sha256", "") for r in group for x in r["_strict"] if x.get("payload_sha256")}
        payload_variants = {x.get("payload_sha256", "") for x in group if x.get("payload_sha256")}
        axis_signatures = set()
        for r in group:
            for ax in parse_json(r.get("axes_json"), []):
                if isinstance(ax, dict):
                    vals = ax.get("static_values") or []
                    if vals:
                        axis_signatures.add(axis_signature(norm_text(ax.get("type")).upper(), vals)[0])
        family_rows.append({
            "table_name": name,
            "declaration_count": len(group),
            "distinct_xml_documents": len(all_docs),
            "categories_json": categories,
            "table_types_json": dict(sorted(types.items())),
            "storage_types_json": dict(sorted(storage.items())),
            "geometry_variant_count": len({r["_geometry"] for r in group}),
            "exact_fid_linked_decoded_rom_count": len(exact_fid_roms),
            "strict_payload_geometry_verified_rom_count": len(strict_roms),
            "strict_verified_sh7058_1mib_rom_count": len(strict_7058),
            "strict_verified_sh7055_512kib_rom_count": len(strict_7055),
            "strict_verified_other_rom_count": len(strict_other),
            "strict_payload_geometry_verified_doc_count": len({r.get("doc_id") for r in group for x in r["_strict"]}),
            "strict_payload_hash_count": len(payload_hashes),
            "declaration_payload_hash_count": len(payload_variants),
            "explicit_axis_vector_signature_count": len(axis_signatures),
            "scaling_variant_count": len(scales),
            "scaling_variants_json": [{"units": k[0], "expression": k[1], "declaration_count": v} for k, v in sorted(scales.items())],
            "donor_only": "TRUE",
            "is_target_proof": "FALSE",
        })

    # Geometry variants are first-class; do not collapse mixed dimensions/types.
    geometry_out = []
    for (name, gkey), group in sorted(geom_rows.items(), key=lambda kv: (kv[0][0].casefold(), kv[0][0], kv[0][1])):
        strict_roms = {x.get("rom_sha256", "") for r in group for x in r["_strict"] if x.get("rom_sha256")}
        exact_fid_roms = {x.get("rom_sha256", "") for r in group for x in r["_assignments"] if x.get("rom_sha256") and x.get("assignment_tier") in ("EXACT_FID_IDENTITY_ONLY", "EXACT_FID_PLUS_BYTE_AND_GEOMETRY")}
        docs = sorted({r.get("doc_id", "") for r in group if r.get("doc_id")})
        scales = Counter((norm_text(r.get("scaling_units")), norm_text(r.get("scaling_expression"))) for r in group)
        axis_meta = Counter()
        for r in group:
            for ax in parse_json(r.get("axes_json"), []):
                if isinstance(ax, dict):
                    axis_meta[(norm_text(ax.get("type")), norm_text(ax.get("name")), norm_text(ax.get("storagetype")))] += 1
        geometry_out.append({
            "table_name": name,
            "table_type": gkey[0], "storagetype": gkey[1], "element_width_bytes": gkey[2],
            "byte_order": gkey[3], "sizex": gkey[4], "sizey": gkey[5], "byte_length": gkey[6],
            "declaration_count": len(group),
            "distinct_xml_documents": len(docs),
            "exact_fid_linked_decoded_rom_count": len(exact_fid_roms),
            "strict_payload_geometry_verified_rom_count": len(strict_roms),
            "strict_payload_hash_count": len({x.get("payload_sha256") for r in group for x in r["_strict"] if x.get("payload_sha256")}),
            "scaling_variants_json": [{"units": k[0], "expression": k[1], "declaration_count": v} for k, v in sorted(scales.items())],
            "axis_metadata_json": [{"role": k[0], "name": k[1], "storage": k[2], "occurrences": v} for k, v in sorted(axis_meta.items())],
            "source_doc_ids_json": docs,
            "is_target_proof": "FALSE",
        })

    # Name co-occurrence across exact paired ROMs is a relation prior only.
    names_by_rom: Dict[str, set] = defaultdict(set)
    cohort_by_rom: Dict[str, str] = {}
    docs_by_rom: Dict[str, set] = defaultdict(set)
    for row in labels:
        sha = row.get("rom_sha256", "")
        nm = norm_text(row.get("table_name"))
        if sha and nm:
            names_by_rom[sha].add(nm)
            cohort_by_rom[sha] = row.get("cohort", "")
            if row.get("xml_doc_id"):
                docs_by_rom[sha].add(row.get("xml_doc_id"))
    pair_roms: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    for sha, names in names_by_rom.items():
        ordered_names = sorted(names, key=lambda x: (x.casefold(), x))
        for i, left in enumerate(ordered_names):
            for right in ordered_names[i + 1:]:
                pair_roms[(left, right)].append(sha)
    cooccurrence_rows = []
    for (left, right), rom_shas in sorted(pair_roms.items(), key=lambda kv: (kv[0][0].casefold(), kv[0][0], kv[0][1].casefold(), kv[0][1])):
        cooccurrence_rows.append({
            "table_name_a": left,
            "table_name_b": right,
            "shared_verified_rom_count": len(set(rom_shas)),
            "shared_sh7058_1mib_rom_count": len({s for s in rom_shas if cohort_by_rom.get(s) == "SH7058_1MiB"}),
            "shared_sh7055_512kib_rom_count": len({s for s in rom_shas if cohort_by_rom.get(s) == "SH7055_512KiB"}),
            "shared_other_rom_count": len({s for s in rom_shas if cohort_by_rom.get(s) not in ("SH7058_1MiB", "SH7055_512KiB")}),
            "example_rom_sha256_json": sorted(set(rom_shas))[:10],
            "source_xml_doc_count": len({d for s in rom_shas for d in docs_by_rom.get(s, set())}),
            "evidence_class": "strict_verified_same_rom_table_label_cooccurrence",
            "is_target_proof": "FALSE",
        })

    # Exact axis-value templates; preserve every source occurrence separately.
    axis_template_rows = []
    for sig, group in sorted(axis_buckets.items()):
        base = group[0]
        axis_template_rows.append({
            "axis_template_id": base["axis_template_id"],
            "axis_signature_sha256": sig,
            "axis_role": base["axis_role"],
            "axis_value_kind": base["axis_value_kind"],
            "value_count": base["value_count"],
            "monotonicity": base["monotonicity"],
            "constant_step": base["constant_step"],
            "minimum_value": base["minimum_value"],
            "maximum_value": base["maximum_value"],
            "values_raw_json": base["values_raw_json"],
            "values_normalized_json": base["values_normalized_json"],
            "occurrence_count": len(group),
            "distinct_axis_names_json": sorted({x["axis_name"] for x in group if x["axis_name"]}),
            "distinct_table_names_json": sorted({x["table_name"] for x in group if x["table_name"]}, key=lambda x: (x.casefold(), x)),
            "distinct_xml_documents": len({x["xml_doc_id"] for x in group if x["xml_doc_id"]}),
            "strict_label_rom_occurrence_count": sum(int(x["strict_label_rom_count"]) for x in group),
            "exact_fid_linked_rom_occurrence_count": sum(int(x["exact_fid_linked_rom_count"]) for x in group),
            "source_evidence_class": "donor_xml_static_axis_metadata",
            "is_target_proof": "FALSE",
        })

    def fields(rows: List[dict]) -> List[str]:
        return list(rows[0].keys()) if rows else []

    output_rows = {
        "table_families": sorted(family_rows, key=lambda r: (r["table_name"].casefold(), r["table_name"])),
        "geometry_variants": sorted(geometry_out, key=lambda r: (r["table_name"].casefold(), r["table_name"], r["table_type"], r["storagetype"], r["sizex"], r["sizey"])),
        "payload_exemplars": sorted(payload_rows, key=lambda r: (r["table_name"].casefold(), r["table_name"], r["rom_sha256"], r["address"], r["xml_doc_id"], r["table_index"])),
        "axis_templates": axis_template_rows,
        "axis_occurrences": sorted(axis_occurrences, key=lambda r: (r["axis_template_id"], r["table_name"].casefold(), r["table_name"], r["xml_doc_id"], r["table_index"])),
        "family_cooccurrence": cooccurrence_rows,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    output_meta = {}
    for key, rows in output_rows.items():
        filename = OUTPUTS[key]
        out = output_dir / filename
        write_tsv(out, fields(rows), rows)
        output_meta[filename] = {"rows": len(rows), "bytes": out.stat().st_size, "sha256": sha256_file(out)}

    summary = {
        "schema": SCHEMA,
        "source_registry_version": "cross-rom-calibration-registry-v1",
        "inputs": inputs_meta,
        "outputs": output_meta,
        "counts": {
            "table_names": len(family_rows),
            "geometry_variants": len(geometry_out),
            "strict_payload_exemplar_occurrences": len(payload_rows),
            "unique_axis_value_templates": len(axis_template_rows),
            "axis_value_template_occurrences": len(axis_occurrences),
            "axes_without_embedded_static_values": sum(1 for r in definitions for ax in parse_json(r.get("axes_json"), []) if isinstance(ax, dict) and not (ax.get("static_values") or [])),
            "distinct_roms_with_strict_labels": len({r.get("rom_sha256") for r in labels if r.get("rom_sha256")}),
            "strict_labelled_sh7058_1mib_roms": len({r.get("rom_sha256") for r in labels if r.get("rom_sha256") and r.get("cohort") == "SH7058_1MiB"}),
            "strict_labelled_sh7055_512kib_roms": len({r.get("rom_sha256") for r in labels if r.get("rom_sha256") and r.get("cohort") == "SH7055_512KiB"}),
            "table_name_cooccurrence_pairs": len(cooccurrence_rows),
            "distinct_xml_documents": len({r.get("doc_id") for r in definitions if r.get("doc_id")}),
        },
        "method": {
            "family_key": "exact XML table_name; geometry variants retained separately",
            "strict_exemplar_rule": "only rows from verified_label_links_v1.tsv; those labels require exact identity, address, payload and geometry evidence in the source registry",
            "exact_fid_coverage_rule": "unique decoded ROM SHA from exact-FID assignment rows; identity link only, not table payload/semantic proof",
            "axis_template_rule": "exact vector equality after numeric string normalization; role remains part of the signature; raw source values and every occurrence retained",
            "no_similarity_claim": True,
            "no_semantic_promotion": True,
        },
        "limitations": [
            "All XML table names, axis labels, scaling expressions and axis values are donor-definition metadata, not EL19A target proof.",
            "Payload exemplars are indexed by payload SHA-256 and source identity; raw table value vectors are not included in these registry inputs.",
            "Table-name co-occurrence is observed only among strict label links in the same decoded ROM image; it is a donor-side relationship prior, not proof that a label applies to another target ROM.",
            "Only axes with explicit static_values in XML can become exact axis-value templates. Dynamically stored axes without embedded values are not decoded by this build.",
            "Exact vector grouping is not a fuzzy axis matcher and does not establish a universal family axis convention.",
            "Distinct decoded ROM images and XML document counts are reported separately; they are not asserted to be statistically independent donor votes.",
            "No scanner ranking, XML generation, target calibration label, or work-order/repository state is modified by this builder.",
        ],
    }
    manifest_path = output_dir / "nissan_template_library_manifest_v0_1.json"
    manifest_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input-dir", type=Path, required=True, help="Directory containing the three v1 registry TSVs")
    ap.add_argument("--output-dir", type=Path, required=True)
    args = ap.parse_args(argv)
    summary = build_library(args.input_dir, args.output_dir)
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
