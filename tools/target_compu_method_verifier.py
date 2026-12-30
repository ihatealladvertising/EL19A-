#!/usr/bin/env python3
"""Target arithmetic vs donor COMPU_METHOD verifier (WO70102).

Read-only verification layer. It never edits calibration XML, the active queue,
Findings, the canonical address register or any frozen evidence.

Inputs (pinned by SHA-256 and recorded in the summary):
  * WO70101 exact donor/target crosswalk (payload-identity anchors only)
  * WO70017 donor rows carried in the relational reference index
    (COMPU_METHOD / COMPU_TAB / RECORD_LAYOUT extracted by
    tools/romraider_ref_index.py)
  * Reader Trace v0.2 production traces, which carry exact call-site state,
    transforms and lookup contracts for EL19A

The verifier compares a donor conversion formula only against arithmetic that
is explicitly observed on the target path. A donor formula is never promoted:

  MATCH_TARGET_ARITHMETIC       observed target affine arithmetic equals the
                                donor conversion normal form
  PARTIAL_MATCH_MISSING_FACTOR  structural factors match (storage, size,
                                point count) but the conversion application is
                                not observed on the target path
  CONTRADICTED                  observed target affine arithmetic conflicts
                                with the donor conversion
  DONOR_ONLY                    donor formula exists but the target link is a
                                hypothesis, or target structure does not align
  UNAVAILABLE                   required donor formula, link or target
                                arithmetic evidence is missing

Output/display conversion is kept separate from raw storage and from internal
semantics. Numeric agreement is recorded as arithmetic compatibility, not as
physical identity.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CROSSWALK = REPO / "EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_donor_target_crosswalk.tsv"
REFERENCE_INDEX = REPO / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/rr_roms_reference_index.json"
TRACE_DIR = REPO / "EVIDENCE/READER_TRACE_V0_2"
OUT_DIR = REPO / "EVIDENCE/COMPU_METHOD_TARGET_VERIFICATION"
DONOR_A2L = {
    "V6": "EVIDENCE/side project/64811000p2_m.a2l",
    "Juke": "EVIDENCE/RFCC_2XHK19BDF1.a2l",
}

DISPOSITIONS = (
    "MATCH_TARGET_ARITHMETIC",
    "PARTIAL_MATCH_MISSING_FACTOR",
    "CONTRADICTED",
    "DONOR_ONLY",
    "UNAVAILABLE",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else REPO / p


def norm_address(value) -> str:
    if isinstance(value, int):
        return f"0x{value:05X}"
    text = str(value).strip()
    if not text:
        return ""
    return f"0x{int(text, 16):05X}"


def canonical_storage(value: str) -> str:
    text = (value or "").upper()
    for token, canon in (
        ("UWORD", "UWORD"),
        ("SBYTE", "SBYTE"),
        ("UBYTE", "UBYTE"),
        ("SLONG", "SLONG"),
        ("ULONG", "ULONG"),
        ("SWORD", "SWORD"),
        ("FLOAT32", "FLOAT32"),
        ("UINT16", "UWORD"),
        ("UINT8", "UBYTE"),
        ("INT16", "SWORD"),
        ("INT8", "SBYTE"),
        ("UINT32", "ULONG"),
        ("INT32", "SLONG"),
    ):
        if token in text:
            return canon
    return text or "UNKNOWN"


def _fraction(token: str) -> Fraction:
    return Fraction(token)


def parse_coeffs(raw_formula: str):
    """Parse 'COEFFS a b c d e f' into exact rational coefficients."""
    if not raw_formula:
        return None
    m = re.search(r"\bCOEFFS\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", raw_formula)
    if not m:
        return None
    try:
        return [_fraction(tok) for tok in m.groups()]
    except (ValueError, ZeroDivisionError):
        return None


def _fmt_fraction(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def _as_fraction(value) -> Fraction:
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    return Fraction(str(value))


def rat_func_normal(coeffs):
    """Return exact RAT_FUNC forms in both directions.

    ASAM MCD-2 MC specifies RAT_FUNC as PHYS -> INT:
        INT = (a*PHYS^2 + b*PHYS + c) / (d*PHYS^2 + e*PHYS + f)

    When a=d=e=0 and f!=0 this is affine. It is invertible only when b!=0;
    then PHYS = (f*INT-c)/b.
    """
    unavailable = {
        "kind": "UNAVAILABLE",
        "direction": "PHYSICAL_TO_INTERNAL",
        "numerator_coeffs": [],
        "denominator_coeffs": [],
        "identity": False,
        "affine": False,
        "invertible_affine": False,
        "scale_num": None,
        "scale_den": None,
        "offset_num": None,
        "offset_den": None,
        "inverse_scale_num": None,
        "inverse_scale_den": None,
        "inverse_offset_num": None,
        "inverse_offset_den": None,
        "expression": "UNAVAILABLE",
        "inverse_expression": "UNAVAILABLE",
    }
    if not coeffs or len(coeffs) != 6:
        return unavailable
    a, b, c, d, e, f = (_as_fraction(value) for value in coeffs)
    normal = {
        "kind": "RAT_FUNC",
        "direction": "PHYSICAL_TO_INTERNAL",
        "numerator_coeffs": [_fmt_fraction(a), _fmt_fraction(b), _fmt_fraction(c)],
        "denominator_coeffs": [_fmt_fraction(d), _fmt_fraction(e), _fmt_fraction(f)],
        "identity": False,
        "affine": False,
        "invertible_affine": False,
        "scale_num": None,
        "scale_den": None,
        "offset_num": None,
        "offset_den": None,
        "inverse_scale_num": None,
        "inverse_scale_den": None,
        "inverse_offset_num": None,
        "inverse_offset_den": None,
        "expression": "",
        "inverse_expression": "NOT_INVERTIBLE",
    }
    if d == 0 and e == 0 and f == 0:
        normal.update(
            {
                "kind": "INVALID_ZERO_DENOMINATOR",
                "invalid_reason": "denominator_is_identically_zero",
                "expression": "UNDEFINED_ZERO_DENOMINATOR",
                "inverse_expression": "UNDEFINED_ZERO_DENOMINATOR",
            }
        )
        return normal
    if a == 0 and d == 0 and e == 0 and f != 0:
        scale = b / f
        offset = c / f
        normal.update(
            {
                "affine": True,
                "scale_num": scale.numerator,
                "scale_den": scale.denominator,
                "offset_num": offset.numerator,
                "offset_den": offset.denominator,
                "identity": b == f and c == 0,
            }
        )
        normal["expression"] = (
            f"x*({_fmt_fraction(scale)})"
            + ("" if offset == 0 else f"+({_fmt_fraction(offset)})")
        )
        if b != 0:
            inverse_scale = f / b
            inverse_offset = -c / b
            normal.update(
                {
                    "invertible_affine": True,
                    "inverse_scale_num": inverse_scale.numerator,
                    "inverse_scale_den": inverse_scale.denominator,
                    "inverse_offset_num": inverse_offset.numerator,
                    "inverse_offset_den": inverse_offset.denominator,
                    "inverse_expression": (
                        f"x*({_fmt_fraction(inverse_scale)})"
                        + ("" if inverse_offset == 0 else f"+({_fmt_fraction(inverse_offset)})")
                    ),
                }
            )
        return normal
    terms = []
    if a:
        terms.append(f"({_fmt_fraction(a)}*x^2)")
    if b:
        terms.append(f"({_fmt_fraction(b)}*x)")
    if c:
        terms.append(f"({_fmt_fraction(c)})")
    den = []
    if d:
        den.append(f"({_fmt_fraction(d)}*x^2)")
    if e:
        den.append(f"({_fmt_fraction(e)}*x)")
    if f:
        den.append(f"({_fmt_fraction(f)})")
    normal["expression"] = f"({' + '.join(terms) or '0'})/({' + '.join(den) or '1'})"
    return normal


def load_crosswalk(path: Path):
    rows = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            row["target_address"] = norm_address(row["target_address"])
            row["donor_address"] = norm_address(row["donor_address"])
            rows.append(row)
    rows.sort(key=lambda r: (r["target_address"], r["donor_family"], r["donor_symbol"], r["donor_address"]))
    return rows


def load_donor_rows(path: Path):
    document = json.loads(path.read_text(encoding="utf-8"))
    rows = document.get("wo70017_rows", [])
    by_name = {}
    for row in rows:
        key = (row.get("donor_rom"), row.get("name"))
        by_name.setdefault(key, []).append(row)
    for value in by_name.values():
        value.sort(key=lambda r: (norm_address(r.get("address_hex")), r.get("source_path") or ""))
    return by_name


def load_traces(directory: Path):
    traces = {}
    for path in sorted(directory.glob("*.reader_trace.v0_2.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        target = document.get("target_object") or {}
        ea = target.get("ea")
        if ea is None:
            continue
        traces[norm_address(ea)] = {
            "path": path,
            "sha256": sha256_file(path),
            "document": document,
        }
    return traces


def load_parser_conversions():
    """Parse donor A2Ls with the shared relational parser (WO70101 basis)."""
    import sys

    if str(REPO / "tools") not in sys.path:
        sys.path.insert(0, str(REPO / "tools"))
    import romraider_ref_index as ridx

    methods = {}
    sources = {}
    for family, rel_path in sorted(DONOR_A2L.items()):
        path = resolve(rel_path)
        parsed = ridx.parse_a2l_relational(path)
        methods[family] = parsed.get("compu_methods", {})
        sources[family] = {"path": path.relative_to(REPO).as_posix(), "sha256": sha256_file(path)}
    return methods, sources


def enrich_with_parser(records, parser_methods):
    """Attach the parser's COMPU_METHOD view and verify both RAT_FUNC directions."""
    for record in records:
        donor = record.get("donor_object")
        if not donor:
            continue
        method = (parser_methods.get(donor.get("family")) or {}).get(donor.get("compu_method"))
        if not method:
            donor["parser_compu_method"] = None
            donor["parser_coeffs_match"] = None
            donor["conversion_interpretation_status"] = "NO_PARSER_METHOD"
            continue
        parsed_coeffs = parse_coeffs(method.get("raw_coeffs") or "")
        index_coeffs = parse_coeffs(donor.get("raw_formula") or "")
        donor["parser_compu_method"] = {
            "conversion_type": method.get("conversion_type"),
            "conversion_direction": method.get("conversion_direction"),
            "unit": method.get("unit"),
            "raw_coeffs": method.get("raw_coeffs"),
            # Internal/raw -> physical is the inverse of RAT_FUNC.
            "linear_formula": method.get("linear_formula"),
            "linear_scale": method.get("linear_scale"),
            "linear_offset": method.get("linear_offset"),
            "linear_scale_num": method.get("linear_scale_num"),
            "linear_scale_den": method.get("linear_scale_den"),
            "linear_offset_num": method.get("linear_offset_num"),
            "linear_offset_den": method.get("linear_offset_den"),
            # A2L-declared physical -> internal direction.
            "rat_func_physical_to_internal_formula": method.get("rat_func_physical_to_internal_formula"),
            "rat_func_physical_to_internal_scale": method.get("rat_func_physical_to_internal_scale"),
            "rat_func_physical_to_internal_offset": method.get("rat_func_physical_to_internal_offset"),
            "rat_func_physical_to_internal_scale_num": method.get("rat_func_physical_to_internal_scale_num"),
            "rat_func_physical_to_internal_scale_den": method.get("rat_func_physical_to_internal_scale_den"),
            "rat_func_physical_to_internal_offset_num": method.get("rat_func_physical_to_internal_offset_num"),
            "rat_func_physical_to_internal_offset_den": method.get("rat_func_physical_to_internal_offset_den"),
        }
        donor["parser_coeffs_match"] = (
            None if parsed_coeffs is None or index_coeffs is None else parsed_coeffs == index_coeffs
        )
        normal = donor.get("normal") or {}
        pcoeffs = parse_coeffs(method.get("raw_coeffs") or "")
        if normal.get("affine"):
            if pcoeffs is None or len(pcoeffs) != 6:
                donor["conversion_interpretation_status"] = "DISAGREES_ASAM_VS_PARSER"
                record["missing_factors"].append(
                    "RAT_FUNC physical/internal conversion (parser missing affine method)"
                )
            else:
                pa, pb, pc, pd, pe, pf = pcoeffs
                declared_scale = Fraction(normal["scale_num"], normal["scale_den"])
                declared_offset = Fraction(normal["offset_num"], normal["offset_den"])
                parser_forward_scale = (
                    Fraction(method["rat_func_physical_to_internal_scale_num"],
                             method["rat_func_physical_to_internal_scale_den"])
                    if method.get("rat_func_physical_to_internal_scale_den") else None
                )
                parser_forward_offset = (
                    Fraction(method["rat_func_physical_to_internal_offset_num"],
                             method["rat_func_physical_to_internal_offset_den"])
                    if method.get("rat_func_physical_to_internal_offset_den") else None
                )
                forward_agrees = (
                    pa == 0 and pd == 0 and pe == 0 and pf != 0
                    and parser_forward_scale == declared_scale
                    and parser_forward_offset == declared_offset
                )
                inverse_agrees = not normal.get("invertible_affine")
                if normal.get("invertible_affine") and method.get("linear_scale_den") and method.get("linear_offset_den"):
                    expected_inverse_scale = Fraction(normal["inverse_scale_num"], normal["inverse_scale_den"])
                    expected_inverse_offset = Fraction(normal["inverse_offset_num"], normal["inverse_offset_den"])
                    parser_inverse_scale = Fraction(method["linear_scale_num"], method["linear_scale_den"])
                    parser_inverse_offset = Fraction(method["linear_offset_num"], method["linear_offset_den"])
                    inverse_agrees = (
                        parser_inverse_scale == expected_inverse_scale
                        and parser_inverse_offset == expected_inverse_offset
                    )
                if forward_agrees and inverse_agrees:
                    donor["conversion_interpretation_status"] = (
                        "ASAM_PARSER_AGREE_BIDIRECTIONAL"
                        if normal.get("invertible_affine")
                        else "ASAM_PARSER_AGREE_FORWARD_ONLY_NONINVERTIBLE"
                    )
                else:
                    donor["conversion_interpretation_status"] = "DISAGREES_ASAM_VS_PARSER"
                    record["missing_factors"].append(
                        "RAT_FUNC direction/equation disagreement "
                        f"(declared PHYS->INT {declared_scale}+{declared_offset}; "
                        f"parser PHYS->INT {parser_forward_scale}+{parser_forward_offset}; "
                        f"invertible={normal.get('invertible_affine')})"
                    )
        else:
            donor["conversion_interpretation_status"] = "NOT_APPLICABLE"
    return records


def _observed_affine_ops(call_state):
    """Extract only explicitly observed affine arithmetic from transforms."""
    ops = []
    for transform in call_state.get("transforms", []) or []:
        kind = str(transform.get("kind", "")).lower()
        params = transform.get("parameters") or {}
        if kind in {"scale", "multiply", "gain"} and "scale" in params:
            ops.append(
                {
                    "kind": kind,
                    "scale": params.get("scale"),
                    "status": transform.get("status"),
                    "evidence_refs": transform.get("evidence_refs", []),
                }
            )
        elif kind in {"offset", "add", "bias"} and "offset" in params:
            ops.append(
                {
                    "kind": kind,
                    "offset": params.get("offset"),
                    "status": transform.get("status"),
                    "evidence_refs": transform.get("evidence_refs", []),
                }
            )
    return ops


def target_arithmetic(document):
    call_state = document.get("call_state") or {}
    lookup = document.get("lookup_contract") or {}
    axis = lookup.get("axis_model") or {}
    target = document.get("target_object") or {}
    return {
        "target_ea": norm_address(target.get("ea")),
        "storage": canonical_storage(target.get("storage_type", "")),
        "dimensions": target.get("dimensions") or [],
        "byte_extent": target.get("byte_extent"),
        "point_count": _product(target.get("dimensions") or []),
        "payload_sha256": target.get("payload_sha256"),
        "call_pc": norm_address(call_state.get("call_pc")) if call_state.get("call_pc") is not None else "",
        "helper_ea": (call_state.get("helper_ea") or ""),
        "helper_symbol": call_state.get("helper_symbol", ""),
        "transforms": call_state.get("transforms", []),
        "affine_ops": _observed_affine_ops(call_state),
        "query_type": lookup.get("query_type") or {},
        "interpolation": lookup.get("interpolation") or {},
        "axis": {
            "kind": axis.get("kind", ""),
            "storage": canonical_storage(axis.get("storage", "")),
            "point_count": axis.get("point_count"),
            "strictly_increasing": axis.get("strictly_increasing"),
            "axis_ea": norm_address(axis["axis_ea"]) if axis.get("axis_ea") is not None else "",
        },
        "low_range_behavior": lookup.get("low_range_behavior", ""),
        "upper_boundary": lookup.get("upper_boundary") or {},
        "evidence_refs": lookup.get("evidence_refs", []),
    }


def _product(values):
    out = 1
    for value in values:
        try:
            out *= int(value)
        except (TypeError, ValueError):
            return None
    return out


def _donor_object(row):
    if not row:
        return None
    coeffs = parse_coeffs(row.get("raw_formula", ""))
    normal = rat_func_normal(coeffs)
    return {
        "family": row.get("donor_rom"),
        "symbol": row.get("name"),
        "address": norm_address(row.get("address_hex")),
        "record_kind": row.get("record_kind"),
        "record_layout": row.get("record_layout"),
        "storage": canonical_storage(row.get("storage_type", "")),
        "raw_storage_type": row.get("storage_type"),
        "dimensions": row.get("dimensions"),
        "point_count": _product(str(row.get("dimensions", "")).lower().split("x")),
        "byte_extent": row.get("byte_extent"),
        "unit": row.get("unit"),
        "compu_method": row.get("compu_method"),
        "raw_formula": row.get("raw_formula"),
        "normal": normal,
        "source_path": row.get("source_path"),
        "source_sha256": row.get("source_sha256"),
        "parser_linear_formula": row.get("linear_formula"),
    }


def _structural_match(target, donor):
    matched, missing = [], []
    if target["storage"] and donor["storage"] and target["storage"] == donor["storage"]:
        matched.append(f"storage={target['storage']}")
    else:
        missing.append(f"storage {target['storage']} vs {donor['storage']}")
    if target["point_count"] and donor["point_count"] and target["point_count"] == donor["point_count"]:
        matched.append(f"point_count={target['point_count']}")
    else:
        missing.append(f"point_count {target['point_count']} vs {donor['point_count']}")
    if target["byte_extent"] is not None and str(target["byte_extent"]) == str(donor["byte_extent"]):
        matched.append(f"byte_extent={target['byte_extent']}")
    else:
        missing.append(f"byte_extent {target['byte_extent']} vs {donor['byte_extent']}")
    return matched, missing


def _classify(exact_link, target, donor, donor_row_ambiguous):
    if donor is None:
        return "UNAVAILABLE", [], ["donor COMPU_METHOD row"], [], "No donor conversion row for the linked symbol."
    if donor["normal"]["kind"] == "UNAVAILABLE":
        return "UNAVAILABLE", [], ["donor COEFFS formula"], [], "Donor row has no parseable COEFFS formula."
    if donor_row_ambiguous:
        return "UNAVAILABLE", [], ["unambiguous donor symbol row"], [], "Multiple donor rows share the symbol; exact conversion selection is unresolved."

    matched, structural_gaps = _structural_match(target, donor)
    observed = target["affine_ops"]
    normal = donor["normal"]

    if not exact_link:
        gaps = ["exact payload/link identity"] + structural_gaps
        if not normal["identity"]:
            gaps.append(f"conversion application {normal['expression']}")
        return (
            "DONOR_ONLY",
            matched,
            gaps,
            [],
            "Target link is a donor hypothesis only; no instrumentation is promoted to target proof.",
        )

    if observed:
        if not normal["affine"]:
            return (
                "CONTRADICTED",
                matched,
                ["reducible donor affine form"],
                ["donor formula is not affine while target applies an affine transform"],
                "Observed target affine arithmetic cannot be reconciled with a non-affine donor conversion.",
            )
        obs_scale = Fraction(str(observed[0].get("scale", 0)))
        if obs_scale == Fraction(normal["scale_num"], normal["scale_den"]):
            return (
                "MATCH_TARGET_ARITHMETIC",
                matched + [f"affine_scale={normal['expression']}"],
                [],
                [],
                "Observed target affine scale equals the donor conversion normal form.",
            )
        return (
            "CONTRADICTED",
            matched,
            [],
            ["observed target scale differs from donor conversion scale"],
            "Observed target affine scale conflicts with the donor conversion normal form.",
        )

    if normal["identity"]:
        return (
            "MATCH_TARGET_ARITHMETIC",
            matched + ["identity_conversion"],
            [],
            [],
            "No affine transform is observed on the target path; the donor identity conversion is compatible.",
        )

    gaps = list(structural_gaps)
    gaps.append(f"conversion application {normal['expression']}")
    if donor.get("unit"):
        gaps.append(f"physical unit {donor['unit']}")
    if not structural_gaps:
        return (
            "PARTIAL_MATCH_MISSING_FACTOR",
            matched,
            gaps,
            [],
            "Raw storage/geometry align, but the donor conversion is not executed on the traced target path.",
        )
    return (
        "DONOR_ONLY",
        matched,
        gaps,
        [],
        "Donor conversion is not executed on the target path and raw storage/geometry do not align.",
    )


def build_records(crosswalk_rows, donor_by_name, traces, reference_index_sha):
    records = []
    covered_targets = set()
    for row in crosswalk_rows:
        target_address = row["target_address"]
        if target_address in traces:
            covered_targets.add(target_address)
        target_trace = traces.get(target_address)
        candidates = donor_by_name.get((row["donor_family"], row["donor_symbol"])) if row["donor_symbol"] != "NONE" else None
        donor_row = candidates[0] if candidates else None
        ambiguous = bool(candidates and len(candidates) > 1)
        if target_trace is not None:
            target = target_arithmetic(target_trace["document"])
            donor = _donor_object(donor_row)
            disposition, matched, missing, contradictions, rationale = _classify(True, target, donor, ambiguous)
            trace_ref = {
                "trace_path": target_trace["path"].relative_to(REPO).as_posix(),
                "trace_sha256": target_trace["sha256"],
                "call_pc": target["call_pc"],
                "helper_ea": target["helper_ea"],
                "helper_symbol": target["helper_symbol"],
                "evidence_refs": target["evidence_refs"],
            }
            arithmetic = target
        else:
            target = None
            donor = _donor_object(donor_row)
            disposition, matched, missing, contradictions, rationale = (
                "UNAVAILABLE",
                [],
                ["target arithmetic evidence"],
                [],
                "No exact target trace/arithmetic evidence for this address in the current pinned artifacts.",
            )
            trace_ref = None
            arithmetic = None
        records.append(
            _record(
                target_address,
                row,
                donor,
                arithmetic,
                trace_ref,
                disposition,
                matched,
                missing,
                contradictions,
                rationale,
            )
        )

    # Hypothesis-only coverage for traced targets that have no exact crosswalk row.
    for target_address, trace in sorted(traces.items()):
        if target_address in covered_targets:
            continue
        document = trace["document"]
        hypothesis = ((document.get("semantic_disposition") or {}).get("donor_hypothesis") or "").strip()
        candidates = []
        for (family, name), rows in donor_by_name.items():
            if name == hypothesis:
                candidates.extend(rows)
        candidates.sort(key=lambda r: (r.get("donor_rom") or "", norm_address(r.get("address_hex")), r.get("source_path") or ""))
        donor = _donor_object(candidates[0]) if candidates else None
        target = target_arithmetic(document)
        disposition, matched, missing, contradictions, rationale = _classify(False, target, donor, False)
        trace_ref = {
            "trace_path": trace["path"].relative_to(REPO).as_posix(),
            "trace_sha256": trace["sha256"],
            "call_pc": target["call_pc"],
            "helper_ea": target["helper_ea"],
            "helper_symbol": target["helper_symbol"],
            "evidence_refs": target["evidence_refs"],
        }
        link = {
            "exact": False,
            "match_basis": "DONOR_NAME_HYPOTHESIS_ONLY",
            "rank_tier": "HYPOTHESIS",
            "donor_family": donor["family"] if donor else "",
            "donor_symbol": donor["symbol"] if donor else hypothesis,
            "donor_address": donor["address"] if donor else "",
            "donor_payload_sha256": None,
        }
        records.append(
            _record(
                target_address,
                link,
                donor,
                target,
                trace_ref,
                disposition,
                matched,
                missing,
                contradictions,
                rationale,
            )
        )

    records.sort(key=lambda r: (r["target_address"], r["donor_link"]["donor_family"], r["donor_link"]["donor_symbol"]))
    for index, record in enumerate(records, start=1):
        record["verification_id"] = f"CMV-{index:04d}"
        record["reference_index_sha256"] = reference_index_sha
    return records


def _record(target_address, link, donor, arithmetic, trace_ref, disposition, matched, missing, contradictions, rationale):
    normalized_link = {
        "exact": bool(link.get("exact", True)),
        "match_basis": link.get("match_basis", ""),
        "rank_tier": link.get("rank_tier", ""),
        "donor_family": link.get("donor_family", ""),
        "donor_symbol": link.get("donor_symbol", ""),
        "donor_address": link.get("donor_address", ""),
        "donor_payload_sha256": link.get("donor_payload_sha256"),
    }
    return {
        "verification_id": "",
        "target_address": target_address,
        "target_address_space": "rom_ea",
        "target_arithmetic": {
            "storage": arithmetic["storage"],
            "dimensions": arithmetic["dimensions"],
            "point_count": arithmetic["point_count"],
            "byte_extent": arithmetic["byte_extent"],
            "payload_sha256": arithmetic["payload_sha256"],
            "transforms": arithmetic["transforms"],
            "affine_ops": arithmetic["affine_ops"],
            "query_type": arithmetic["query_type"],
            "interpolation": arithmetic["interpolation"],
            "axis": arithmetic["axis"],
            "upper_boundary": arithmetic["upper_boundary"],
        }
        if arithmetic
        else None,
        "target_trace": trace_ref,
        "donor_link": normalized_link,
        "donor_object": donor,
        "disposition": disposition,
        "matched_factors": matched,
        "missing_factors": missing,
        "contradictions": contradictions,
        "rationale": rationale,
        "reference_index_sha256": "",
    }


def write_jsonl(records, path: Path):
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")


TSV_COLUMNS = [
    "verification_id",
    "target_address",
    "exact_link",
    "match_basis",
    "donor_family",
    "donor_symbol",
    "donor_address",
    "target_storage",
    "donor_storage",
    "target_points",
    "donor_points",
    "donor_compu_method",
    "donor_normal_form",
    "donor_scale",
    "donor_unit",
    "target_affine_ops",
    "disposition",
    "matched_factors",
    "missing_factors",
    "contradictions",
]


def write_tsv(records, path: Path):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=TSV_COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for record in records:
            arithmetic = record["target_arithmetic"] or {}
            donor = record["donor_object"] or {}
            normal = (donor.get("normal") or {}).get("expression", "")
            writer.writerow(
                {
                    "verification_id": record["verification_id"],
                    "target_address": record["target_address"],
                    "exact_link": "YES" if record["donor_link"]["exact"] else "NO",
                    "match_basis": record["donor_link"]["match_basis"],
                    "donor_family": record["donor_link"]["donor_family"],
                    "donor_symbol": record["donor_link"]["donor_symbol"],
                    "donor_address": record["donor_link"]["donor_address"],
                    "target_storage": arithmetic.get("storage", ""),
                    "donor_storage": donor.get("storage", ""),
                    "target_points": arithmetic.get("point_count", ""),
                    "donor_points": donor.get("point_count", ""),
                    "donor_compu_method": donor.get("compu_method", ""),
                    "donor_normal_form": normal,
                    "donor_scale": (donor.get("normal") or {}).get("scale_num", ""),
                    "donor_unit": donor.get("unit") or "",
                    "target_affine_ops": json.dumps(arithmetic.get("affine_ops", []), sort_keys=True),
                    "disposition": record["disposition"],
                    "matched_factors": "; ".join(record["matched_factors"]),
                    "missing_factors": "; ".join(record["missing_factors"]),
                    "contradictions": "; ".join(record["contradictions"]),
                }
            )


def build_summary(records, inputs):
    counts = {name: 0 for name in DISPOSITIONS}
    for record in records:
        counts[record["disposition"]] += 1
    formula_checks = []
    for record in records:
        donor = record["donor_object"]
        if not donor or not donor.get("normal", {}).get("affine"):
            continue
        parser_method = donor.get("parser_compu_method") or {}
        if not parser_method.get("rat_func_physical_to_internal_formula"):
            continue
        normal = donor["normal"]
        pcoeffs = parse_coeffs(parser_method.get("raw_coeffs") or "")
        forward_agrees = False
        inverse_agrees = not normal.get("invertible_affine")
        if pcoeffs is not None and len(pcoeffs) == 6:
            pa, pb, pc, pd, pe, pf = pcoeffs
            parser_forward_scale = (
                Fraction(parser_method["rat_func_physical_to_internal_scale_num"],
                         parser_method["rat_func_physical_to_internal_scale_den"])
                if parser_method.get("rat_func_physical_to_internal_scale_den") else None
            )
            parser_forward_offset = (
                Fraction(parser_method["rat_func_physical_to_internal_offset_num"],
                         parser_method["rat_func_physical_to_internal_offset_den"])
                if parser_method.get("rat_func_physical_to_internal_offset_den") else None
            )
            forward_agrees = (
                pa == 0 and pd == 0 and pe == 0 and pf != 0
                and parser_forward_scale == Fraction(normal["scale_num"], normal["scale_den"])
                and parser_forward_offset == Fraction(normal["offset_num"], normal["offset_den"])
            )
            if normal.get("invertible_affine") and parser_method.get("linear_scale_den") and parser_method.get("linear_offset_den"):
                inverse_agrees = (
                    Fraction(parser_method["linear_scale_num"], parser_method["linear_scale_den"])
                    == Fraction(normal["inverse_scale_num"], normal["inverse_scale_den"])
                    and Fraction(parser_method["linear_offset_num"], parser_method["linear_offset_den"])
                    == Fraction(normal["inverse_offset_num"], normal["inverse_offset_den"])
                )
        agrees = forward_agrees and inverse_agrees
        formula_checks.append(
            {
                "donor_family": donor["family"],
                "donor_symbol": donor["symbol"],
                "compu_method": donor.get("compu_method"),
                "rat_func_declared_direction": "PHYSICAL_TO_INTERNAL",
                "parser_rat_func_physical_to_internal_formula": parser_method.get("rat_func_physical_to_internal_formula"),
                "verified_physical_to_internal_normal_form": normal.get("expression"),
                "parser_internal_to_physical_formula": parser_method.get("linear_formula"),
                "verified_internal_to_physical_inverse": normal.get("inverse_expression"),
                "parser_coeffs_match_index": donor.get("parser_coeffs_match"),
                "forward_agrees": forward_agrees,
                "inverse_agrees": inverse_agrees,
                "agrees": agrees,
            }
        )
    return {
        "schema": "compu-method-target-verification-v2",
        "record_count": len(records),
        "disposition_counts": counts,
        "exact_link_records": sum(1 for r in records if r["donor_link"]["exact"]),
        "hypothesis_records": sum(1 for r in records if not r["donor_link"]["exact"]),
        "targets_with_arithmetic": sorted({r["target_address"] for r in records if r["target_arithmetic"]}),
        "formula_checks": formula_checks,
        "formula_check_disagreements": [c for c in formula_checks if not c["agrees"]],
        "input_hashes": inputs,
        "output_hashes": {},
        "notes": [
            "RAT_FUNC is PHYSICAL_TO_INTERNAL per ASAM MCD-2 MC; parser internal-to-physical fields are the analytic inverse where invertible.",
            "Both declared and inverse affine directions are checked using exact rational coefficients.",
            "Only explicit on-path target arithmetic is compared; parser agreement alone is not target physical-unit proof.",
            "Donor COMPU_METHOD values are output/display conversions and are never promoted to target physical semantics.",
            "WO70101 anchors are payload-identity links only; hypothesis links are reported as DONOR_ONLY.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crosswalk", default=str(CROSSWALK.relative_to(REPO)))
    parser.add_argument("--reference-index", default=str(REFERENCE_INDEX.relative_to(REPO)))
    parser.add_argument("--trace-dir", default=str(TRACE_DIR.relative_to(REPO)))
    parser.add_argument("--out-prefix", default=str(OUT_DIR / "compu_method_target_verification_v1"))
    args = parser.parse_args(argv)

    crosswalk_path = resolve(args.crosswalk)
    index_path = resolve(args.reference_index)
    trace_dir = resolve(args.trace_dir)
    out_prefix = resolve(args.out_prefix)

    crosswalk_rows = load_crosswalk(crosswalk_path)
    donor_by_name = load_donor_rows(index_path)
    traces = load_traces(trace_dir)
    parser_methods, parser_sources = load_parser_conversions()

    inputs = {
        "crosswalk": {"path": crosswalk_path.relative_to(REPO).as_posix(), "sha256": sha256_file(crosswalk_path)},
        "reference_index": {"path": index_path.relative_to(REPO).as_posix(), "sha256": sha256_file(index_path)},
        "donor_a2l_sources": parser_sources,
        "traces": [
            {"path": trace["path"].relative_to(REPO).as_posix(), "sha256": trace["sha256"]}
            for _, trace in sorted(traces.items())
        ],
    }

    records = build_records(crosswalk_rows, donor_by_name, traces, inputs["reference_index"]["sha256"])
    enrich_with_parser(records, parser_methods)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_prefix.with_suffix(".jsonl")
    tsv_path = out_prefix.with_suffix(".tsv")
    summary_path = out_prefix.parent / f"{out_prefix.name}_summary.json"

    write_jsonl(records, jsonl_path)
    write_tsv(records, tsv_path)

    summary = build_summary(records, inputs)
    summary["output_hashes"] = {
        jsonl_path.name: sha256_file(jsonl_path),
        tsv_path.name: sha256_file(tsv_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

    print(f"Verification records: {len(records)}")
    for name in DISPOSITIONS:
        print(f"  {name}: {summary['disposition_counts'][name]}")
    print(f"Wrote {jsonl_path.relative_to(REPO).as_posix()}")
    print(f"Wrote {tsv_path.relative_to(REPO).as_posix()}")
    print(f"Wrote {summary_path.relative_to(REPO).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
