#!/usr/bin/env python3
"""WO70106 - join published semantic evidence onto the 2,006 structural promotion candidates.

Read-only and deterministic. Regenerates:

    EVIDENCE/EL19A_CALIBRATION_COVERAGE/semantic_evidence_join_v1.tsv
    EVIDENCE/EL19A_CALIBRATION_COVERAGE/semantic_evidence_summary_v1.json

Working set: the CALIBRATION_CANDIDATE_PROMOTABLE rows of
register_absent_reconciliation_v1.tsv (WO70104). Each candidate already has a target
address, extent, element width, geometry and payload identity. This build adds no new
target evidence; it reports which published semantic evidence already attaches to each
candidate, so the promotion stage can be scheduled on evidence rather than on address
order.

Evidence classes are assigned first-match-wins and never upgrade a donor hypothesis to
target evidence:

  FINDINGS_ANCHORED        a Findings record or the Findings index names the address
  READER_REFERENCED        a published literal-pointer read or calibration-candidate
                           classification exists for the address
  DONOR_CORROBORATED_ONLY  only donor crosswalk rows attach
  STRUCTURAL_ONLY          no published semantic evidence beyond the WO70104 structure

The scalar register's `A2L_alignment_rows` column has no documented definition anywhere
in the repository, so it is reported as an unclassified flag and is deliberately not
allowed to raise an object's evidence class.

Nothing is written outside the two output files. No register, ROM, LST, A2L, XML,
workbook or catalogue file is modified, and no candidate is promoted.
"""

from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMA = "el19a-semantic-evidence-join-v1"
WO = "WO70106"

RECONCILIATION = "EVIDENCE/EL19A_CALIBRATION_COVERAGE/register_absent_reconciliation_v1.tsv"
SCALAR = "EVIDENCE/EL19A_SCALAR_ARRAY_COMPLETION/scalar_candidate_reconciliation_v1.tsv"
DOMAIN = "EVIDENCE/EL19A_DOMAIN_DISPOSITION/domain_disposition_register_v1.tsv"
DONOR = "EVIDENCE/EL19A_DONOR_CROSSWALK/donor_symbol_candidate_crosswalk_v1.tsv"
A2L_CROSSWALK = "EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_donor_target_crosswalk.tsv"
VARIANT = "EVIDENCE/EL19A_VARIANT_BANKS/variant_payload_relationships_v1.tsv"
INDIRECT = "EVIDENCE/EL19A_INDIRECT_ACCESS/computed_indirect_access_register_v1.tsv"
CURVE_READER = "EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv"
MAP_AXIS = "EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v1.tsv"
FINDINGS_GLOB = "FINDINGS/records/*.md"
FINDINGS_INDEX = "FINDINGS/INDEX.md"

OUT_DIR = "EVIDENCE/EL19A_CALIBRATION_COVERAGE"
TSV_NAME = "semantic_evidence_join_v1.tsv"
JSON_NAME = "semantic_evidence_summary_v1.json"

EXPECTED_WORKING_SET = 2006

READER_REFERENCED_CLASSIFICATIONS = {
    "CALIBRATION_CANDIDATE",
    "CALIBRATION_CANDIDATE;UNRESOLVED",
    "BOUNDED_ARRAY_CONFIRMED",
    "PRIOR_WO65090_CROSSWALK",
}

COLUMNS = [
    "object_key",
    "address_hex",
    "byte_length",
    "element_type",
    "geometry",
    "populations",
    "semantic_evidence_class",
    "evidence_flags",
    "findings_records",
    "domain_row_id",
    "domain_class",
    "domain_definition_status",
    "domain_evidence_grade",
    "scalar_classification",
    "scalar_provider",
    "reader_ref_pcs",
    "reader_deref_pcs",
    "load_form",
    "deref_hint",
    "donor_crosswalk_rows",
    "donor_rank_tiers",
    "a2l_alignment_rows",
    "variant_relationship_ids",
    "indirect_access_rows",
    "next_discriminator",
    "unresolved_boundary",
]

HEX_TOKEN = re.compile(r"0x[0-9A-Fa-f]+")


def load_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def to_int(value: str) -> int | None:
    text = (value or "").strip()
    if not text:
        return None
    match = HEX_TOKEN.search(text)
    if match:
        return int(match.group(0), 16)
    try:
        return int(text)
    except ValueError:
        return None


def hex_tokens(value: str) -> list[int]:
    return [int(token, 16) for token in HEX_TOKEN.findall(value or "")]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def findings_address_index(root: Path) -> dict[int, list[str]]:
    """Map every hex token in a Findings record or the index to that record's name."""
    index: dict[int, set[str]] = {}
    paths = sorted(glob.glob(str(root / FINDINGS_GLOB))) + [str(root / FINDINGS_INDEX)]
    for path in paths:
        name = Path(path).stem
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        for token in set(hex_tokens(text)):
            index.setdefault(token, set()).add(name)
    return {key: sorted(value) for key, value in index.items()}


def build(root: Path) -> tuple[list[dict[str, str]], dict]:
    reconciliation = load_tsv(root / RECONCILIATION)
    candidates = [
        row
        for row in reconciliation
        if row["disposition_class"] == "CALIBRATION_CANDIDATE_PROMOTABLE"
    ]
    if len(candidates) != EXPECTED_WORKING_SET:
        raise SystemExit(
            f"working set is {len(candidates)}, expected {EXPECTED_WORKING_SET}"
        )

    scalar_by_address: dict[int, dict[str, str]] = {}
    for row in load_tsv(root / SCALAR):
        address = to_int(row.get("address", ""))
        if address is not None:
            scalar_by_address.setdefault(address, row)

    domain_by_address: dict[int, dict[str, str]] = {}
    for row in load_tsv(root / DOMAIN):
        address = to_int(row.get("address", ""))
        if address is not None:
            domain_by_address.setdefault(address, row)

    donor_rows: dict[int, list[dict[str, str]]] = {}
    for row in load_tsv(root / DONOR):
        address = to_int(row.get("target_address", ""))
        if address is not None:
            donor_rows.setdefault(address, []).append(row)

    a2l_rows: dict[int, list[dict[str, str]]] = {}
    for row in load_tsv(root / A2L_CROSSWALK):
        address = to_int(row.get("target_address", ""))
        if address is not None:
            a2l_rows.setdefault(address, []).append(row)

    variant_ids: dict[int, list[str]] = {}
    for row in load_tsv(root / VARIANT):
        for key in ("object_a", "object_b_or_context"):
            address = to_int(row.get(key, ""))
            if address is not None:
                variant_ids.setdefault(address, []).append(row.get("rel_id", ""))

    indirect_rows: dict[int, list[str]] = {}
    for row in load_tsv(root / INDIRECT):
        address = to_int(row.get("linked_candidate", ""))
        if address is not None:
            indirect_rows.setdefault(address, []).append(row.get("observation_id", ""))

    axis_addresses: set[int] = set()
    for row in load_tsv(root / CURVE_READER):
        address = to_int(row.get("curve_address", ""))
        if address is not None:
            axis_addresses.add(address)
    for row in load_tsv(root / MAP_AXIS):
        address = to_int(row.get("map_address", ""))
        if address is not None:
            axis_addresses.add(address)

    findings = findings_address_index(root)

    results: list[dict[str, str]] = []
    for row in sorted(candidates, key=lambda item: to_int(item["address_hex"]) or 0):
        address = to_int(row["address_hex"]) or 0
        scalar = scalar_by_address.get(address, {})
        domain = domain_by_address.get(address, {})
        donors = donor_rows.get(address, [])
        anchors = a2l_rows.get(address, [])
        findings_hits = findings.get(address, [])
        a2l_alignment = (scalar.get("A2L_alignment_rows", "") or "").strip()
        a2l_alignment_count = to_int(a2l_alignment) or 0

        classification = (scalar.get("classification", "") or "").strip()
        domain_class = (domain.get("domain_class", "") or "").strip()
        domain_grade = (domain.get("evidence_grade", "") or "").strip()
        reader_note = (domain.get("reader_or_consumer", "") or "").strip().lower()

        flags: list[str] = []
        if findings_hits:
            flags.append("FINDINGS_ANCHORED")
        if "LITERAL_POINTER_READ" in domain_grade:
            flags.append("LITERAL_POINTER_READ")
        if domain_class == "CALIBRATION_CANDIDATE":
            flags.append("DOMAIN_CALIBRATION_CANDIDATE")
        if classification in READER_REFERENCED_CLASSIFICATIONS:
            flags.append("SCALAR_" + classification.replace(";", "_"))
        if donors:
            flags.append("DONOR_CROSSWALK_PRESENT")
        if anchors:
            flags.append("A2L_ANCHOR_CROSSWALK_PRESENT")
        if a2l_alignment_count:
            flags.append("A2L_ALIGNMENT_ROWS_PRESENT")
        if "no literal pointer load" in reader_note:
            flags.append("DOMAIN_NO_LITERAL_POINTER_LOAD")
        if address in axis_addresses:
            flags.append("AXIS_READER_PRESENT")

        if findings_hits:
            evidence_class = "FINDINGS_ANCHORED"
        elif "LITERAL_POINTER_READ" in domain_grade or domain_class == "CALIBRATION_CANDIDATE":
            evidence_class = "READER_REFERENCED"
        elif classification in READER_REFERENCED_CLASSIFICATIONS:
            evidence_class = "READER_REFERENCED"
        elif donors or anchors:
            evidence_class = "DONOR_CORROBORATED_ONLY"
        else:
            evidence_class = "STRUCTURAL_ONLY"

        deref_pcs = (scalar.get("deref_pcs", "") or "").strip()
        ref_pcs = (scalar.get("ref_pcs", "") or "").strip()
        first_deref = hex_tokens(deref_pcs)[:1]
        first_ref = hex_tokens(ref_pcs)[:1]
        if "no literal pointer load" in reader_note and first_ref:
            discriminator = (
                "TRACE_PROVIDER_REFERENCE_TO_LITERAL_OR_INDIRECT_PATH@"
                f"{first_ref[0]:#08x}"
            )
        elif first_deref:
            discriminator = (
                "TRACE_DEREF_INSTRUCTION_QUERY_SOURCE_AND_CONSUMER@"
                f"{first_deref[0]:#08x}"
            )
        elif first_ref:
            discriminator = f"RESOLVE_REFERENCE_AT@{first_ref[0]:#08x}"
        else:
            discriminator = "ESTABLISH_READER_NONE_RECORDED"

        boundary = (scalar.get("unresolved_boundary", "") or "").strip()
        if not boundary:
            boundary = (domain.get("unresolved_boundary", "") or "").strip()

        results.append(
            {
                "object_key": row["object_key"],
                "address_hex": row["address_hex"],
                "byte_length": row["byte_length"],
                "element_type": row["element_type"],
                "geometry": row.get("geometry", ""),
                "populations": row["populations"],
                "semantic_evidence_class": evidence_class,
                "evidence_flags": ";".join(flags),
                "findings_records": ";".join(findings_hits),
                "domain_row_id": domain.get("row_id", ""),
                "domain_class": domain_class,
                "domain_definition_status": domain.get("definition_status", ""),
                "domain_evidence_grade": domain_grade,
                "scalar_classification": classification,
                "scalar_provider": scalar.get("provider", ""),
                "reader_ref_pcs": ref_pcs,
                "reader_deref_pcs": deref_pcs,
                "load_form": scalar.get("load_forms", ""),
                "deref_hint": scalar.get("deref_hints", ""),
                "donor_crosswalk_rows": str(len(donors)),
                "donor_rank_tiers": ";".join(
                    sorted({item.get("rank_tier", "") for item in donors if item.get("rank_tier")})
                ),
                "a2l_alignment_rows": a2l_alignment,
                "variant_relationship_ids": ";".join(
                    sorted({item for item in variant_ids.get(address, []) if item})
                ),
                "indirect_access_rows": ";".join(
                    sorted({item for item in indirect_rows.get(address, []) if item})
                ),
                "next_discriminator": discriminator,
                "unresolved_boundary": boundary,
            }
        )

    return results, {
        "candidates": candidates,
        "scalar": scalar_by_address,
        "domain": domain_by_address,
        "donor": donor_rows,
        "a2l": a2l_rows,
        "variant": variant_ids,
        "indirect": indirect_rows,
        "axis": axis_addresses,
        "findings": findings,
    }


def summarise(root: Path, rows: list[dict[str, str]], meta: dict) -> dict:
    def count(predicate) -> int:
        return sum(1 for row in rows if predicate(row))

    class_counts: dict[str, int] = {}
    flag_counts: dict[str, int] = {}
    discriminator_counts: dict[str, int] = {}
    deref_pcs: set[int] = set()
    ref_pcs: set[int] = set()
    page_tasks: dict[int, int] = {}
    for row in rows:
        class_counts[row["semantic_evidence_class"]] = (
            class_counts.get(row["semantic_evidence_class"], 0) + 1
        )
        for flag in filter(None, row["evidence_flags"].split(";")):
            flag_counts[flag] = flag_counts.get(flag, 0) + 1
        head = row["next_discriminator"].split("@")[0]
        discriminator_counts[head] = discriminator_counts.get(head, 0) + 1
        tokens = hex_tokens(row["reader_deref_pcs"])
        if tokens:
            deref_pcs.add(tokens[0])
            page = tokens[0] >> 12
            page_tasks[page] = page_tasks.get(page, 0) + 1
        ref_pcs.update(hex_tokens(row["reader_ref_pcs"]))

    coverage = {
        "findings_record_or_index": count(lambda row: bool(row["findings_records"])),
        "domain_disposition": count(lambda row: bool(row["domain_row_id"])),
        "domain_calibration_candidate": count(
            lambda row: row["domain_class"] == "CALIBRATION_CANDIDATE"
        ),
        "domain_literal_pointer_read": count(
            lambda row: "LITERAL_POINTER_READ" in row["domain_evidence_grade"]
        ),
        "domain_no_literal_pointer_load": count(
            lambda row: "DOMAIN_NO_LITERAL_POINTER_LOAD" in row["evidence_flags"]
        ),
        "scalar_calibration_candidate": count(
            lambda row: row["scalar_classification"]
            in READER_REFERENCED_CLASSIFICATIONS
        ),
        "donor_crosswalk": count(lambda row: row["donor_crosswalk_rows"] not in ("", "0")),
        "a2l_function_anchor_crosswalk": count(
            lambda row: "A2L_ANCHOR_CROSSWALK_PRESENT" in row["evidence_flags"]
        ),
        "a2l_alignment_rows_undocumented": count(
            lambda row: row["a2l_alignment_rows"] not in ("", "0")
        ),
        "variant_payload_relationship": count(
            lambda row: bool(row["variant_relationship_ids"])
        ),
        "indirect_access_observation": count(
            lambda row: bool(row["indirect_access_rows"])
        ),
        "curve_or_map_axis_reader": count(
            lambda row: "AXIS_READER_PRESENT" in row["evidence_flags"]
        ),
        "any_literal_reader_reference": count(
            lambda row: bool(row["reader_ref_pcs"])
        ),
        "deref_pc_recorded": count(lambda row: bool(row["reader_deref_pcs"])),
    }

    inputs = {}
    for label, relative in (
        ("wo70104_reconciliation", RECONCILIATION),
        ("scalar_candidate_wo70091", SCALAR),
        ("domain_disposition", DOMAIN),
        ("donor_crosswalk_wo70094", DONOR),
        ("a2l_function_anchors", A2L_CROSSWALK),
        ("variant_banks_wo70093", VARIANT),
        ("indirect_access_wo70092", INDIRECT),
        ("curve_reader", CURVE_READER),
        ("map_axis", MAP_AXIS),
    ):
        path = root / relative
        inputs[label] = {
            "path": relative,
            "sha256": sha256_file(path),
            "present": path.exists(),
        }

    tool_path = Path(__file__).resolve()
    inputs["tool"] = {
        "path": "tools/el19a_semantic_evidence_join.py",
        "sha256": sha256_file(tool_path),
        "present": True,
    }

    return {
        "schema": SCHEMA,
        "wo": WO,
        "working_set": {
            "objects": len(rows),
            "source": RECONCILIATION,
            "disposition_class": "CALIBRATION_CANDIDATE_PROMOTABLE",
        },
        "inputs": inputs,
        "evidence_class_totals": dict(sorted(class_counts.items())),
        "evidence_flag_totals": dict(sorted(flag_counts.items())),
        "source_coverage": coverage,
        "reconciliation_of_wo70091_wo70094": {
            "statement": (
                "WO70091, WO70092, WO70093 and WO70094 are CLOSED with published outputs; "
                "their coverage of the 2,006-candidate backlog is measured here rather than "
                "assumed. Only WO70091's scalar register reaches the backlog materially."
            ),
            "WO70091_scalar_extent_and_candidate_register": {
                "path": SCALAR,
                "candidates_covered": coverage["any_literal_reader_reference"],
                "calibration_candidate_or_crosswalk": coverage[
                    "scalar_calibration_candidate"
                ],
                "note": (
                    "Every candidate carries a provider reference PC and all but three a "
                    "dereference PC, but the provider reference is a candidate reference, not "
                    "a resolved literal pointer load."
                ),
            },
            "WO70092_indirect_access": {
                "path": INDIRECT,
                "candidates_covered": coverage["indirect_access_observation"],
                "note": "No computed/indirect access observation links to a backlog candidate.",
            },
            "WO70093_variant_banks": {
                "path": VARIANT,
                "candidates_covered": coverage["variant_payload_relationship"],
                "note": (
                    "Variant-bank relationships name already-registered objects, not backlog "
                    "candidates."
                ),
            },
            "WO70094_donor_crosswalk": {
                "path": DONOR,
                "candidates_covered": coverage["donor_crosswalk"],
                "note": (
                    "Four candidate addresses carry donor rows; donor rows are hypotheses, not "
                    "target evidence."
                ),
            },
        },
        "trace_worklist": {
            "tasks": len(rows),
            "distinct_deref_pcs": len(deref_pcs),
            "distinct_ref_pcs": len(ref_pcs),
            "objects_without_deref_pc": count(lambda row: not row["reader_deref_pcs"]),
            "pc_batching_leverage": (
                "none: every recorded dereference PC belongs to exactly one candidate, so the "
                "backlog needs one bounded trace per object rather than a batched pass"
            ),
            "tasks_by_discriminator": dict(sorted(discriminator_counts.items())),
            "tasks_by_code_page_top10": {
                f"{page:#07x}": total
                for page, total in sorted(
                    page_tasks.items(), key=lambda item: (-item[1], item[0])
                )[:10]
            },
        },
        "cross_source_conflicts": {
            "provider_reference_without_literal_pointer_load": coverage[
                "domain_no_literal_pointer_load"
            ],
            "note": (
                "These objects have a scalar-provider reference PC while the domain register "
                "records no literal pointer load resolving to the address. The reference is "
                "therefore unresolved as a reader path; neither source is overridden here."
            ),
        },
        "assertions": {
            "working_set_matches_wo70104": len(rows) == EXPECTED_WORKING_SET,
            "one_row_per_candidate": len({row["object_key"] for row in rows}) == len(rows),
            "class_totals_sum": sum(class_counts.values()) == len(rows),
        },
        "undocumented_input_column": {
            "column": "A2L_alignment_rows",
            "path": SCALAR,
            "objects_nonzero": coverage["a2l_alignment_rows_undocumented"],
            "note": (
                "No repository document defines this column. It is preserved per row and "
                "counted here, but it is not treated as donor or target semantic evidence and "
                "does not raise any object's evidence class."
            ),
        },
        "boundaries": [
            "No candidate is promoted and no target-evidence rule is relaxed.",
            "FINDINGS_ANCHORED means a Findings record or the index names the address; it "
            "does not re-assert that record's evidence grade, which is unchanged.",
            "A donor crosswalk row, an A2L alignment row or a donor symbol match is a "
            "hypothesis, never target-side semantic evidence.",
            "READER_REFERENCED records that a published reference exists; it does not "
            "establish query source, index bound, consumer or physical identity.",
            "The reader-trace exporter (WO70099) is not implemented; the earlier correction "
            "removed only its false downstream dependency. No production trace batch exists, "
            "so the worklist here is an input to that capability, not a substitute for it.",
            "The 1D scalar/limiter sweep over 0x7800-0x9B00 (WO65090) is complete and is not "
            "repeated.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    default_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(default_root), help="repository root")
    parser.add_argument("--out", default=OUT_DIR, help="output directory, relative to root")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    out_dir = (root / args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    rows, meta = build(root)
    summary = summarise(root, rows, meta)

    tsv_path = out_dir / TSV_NAME
    with tsv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)

    json_path = out_dir / JSON_NAME
    with json_path.open("w", encoding="utf-8", newline="") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    print(json.dumps({
        "tsv": str(tsv_path),
        "json": str(json_path),
        "evidence_class_totals": summary["evidence_class_totals"],
        "tasks_by_discriminator": summary["trace_worklist"]["tasks_by_discriminator"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
