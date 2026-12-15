#!/usr/bin/env python3
"""WO70136 - donor axis-only / shared-axis row-level QA generator.

Reads the original WO90026 staging compare/profile JSONs, reconstructs the
donor-axis -> target-axis relationships that the published 2,431-row TSV does
not carry, and rebuilds the named-cohort aggregates independently from the
published TSV.

Evidence boundary:
- Axis payload identity is exact (payload SHA-256 + count + storage type).
- Raw values are preserved verbatim; no physical conversion is inferred.
- Donor names/symbols and COMPU methods are not present in the binary
  profiles and are recorded as unresolved rather than guessed.
- No target-side calibration identity is asserted (semantic_equivalence_asserted
  and is_target_proof remain false).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

WO_ID = "WO70136"
GENERATED = "2026-12-03"
VERSA_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
DEFAULT_STAGING = Path(r"E:\Nissan Consult\_staging_profiles")
REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_DIR = REPO_ROOT / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
CONTROL_DIR = REPO_ROOT / "CONTROL"
TSV_PATH = INDEX_DIR / "PROFILED_DONOR_VERSA_MATCHES_2026-12-02.tsv"

SCHEMA_AXIS = "wo70136-donor-axis-record-v1"
SCHEMA_QA = "wo70136-shared-axis-qa-v1"
SCHEMA_AGG = "wo70136-cohort-aggregates-v1"
SCHEMA_MANIFEST = "wo70136-generation-manifest-v1"

# Named cohorts from the WO. Membership is by full decoded SHA-256 only.
COHORTS: Sequence[Dict[str, Any]] = (
    {
        "cohort": "EE310",
        "label": "23710-EE310 / 4CMC2LPDA",
        "members": ["680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f"],
        "expected": {"exact": 105, "incomplete": 6, "distinct": 91},
        "definition": "single full-SHA member 680be19d... (TSV donor_part_number 23710-EE310-07-C11-MR18DE-MT)",
    },
    {
        "cohort": "EM62B",
        "label": "EM62B / 1CMC7QPD401",
        "members": ["67af622b358cbac25f9c8a4fd5fbcb9a04b37c98fe110dfe8f111450f2636495"],
        "expected": {"exact": 41, "incomplete": 6, "distinct": 37},
        "definition": "single full-SHA member 67af622b... (TSV donor_part_number unknown_EM62B_SH7055)",
    },
    {
        "cohort": "Qashqai",
        "label": "Qashqai / 1TRKH1HN6",
        "members": ["6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2"],
        "expected": {"exact": 74, "incomplete": 10, "distinct": 67},
        "definition": "single full-SHA member 6c807348... (TSV donor_part_number Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR)",
    },
    {
        "cohort": "CF48D",
        "label": "CF48D / 6ZV5UN11",
        "members": ["fceae3e61f6517b1eb287c4938984498bfa5164688c3985d98baeeaaf52b04f1"],
        "expected": {"exact": 37, "incomplete": 3, "distinct": 32},
        "definition": "single full-SHA member fceae3e6... (TSV donor_part_number CF48D)",
    },
    {
        "cohort": "Juke",
        "label": "Juke / 0KHDCFDZ7",
        "members": ["4bcde3a7cab646917509beea312aa15eedfb23a59e1e5c43526eae9b0fa3fba0"],
        "expected": {"exact": 57, "incomplete": 6, "distinct": 39},
        "definition": "single full-SHA member 4bcde3a7... (TSV donor_part_number DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original)",
    },
    {
        "cohort": "2JCSXKDF",
        "label": "2JCSXKDF combined (237101FB1D, 237101FB2D)",
        "members": [
            "017ce6492800fa39c043fb98045e4e0fb24ba437845f0435b9bbc29c33d88dc0",
            None,  # resolved below from the staging compare file
        ],
        "expected": {"exact": 156, "incomplete": 10, "distinct": 65},
        "definition": "combined defined member set = the two 2JCSXKDF FID donors 237101FB1D + 237101FB2D; computed from the member set, not by summing unrelated cohort rows",
    },
)

EXACT_STRATA = {"exact_table_relocated_axes_identical", "exact_table_and_axes_identical"}
INCOMPLETE_STRATA = {"exact_table_relocated_axes_changed", "exact_table_identical_axes_changed"}
GEOMETRY_STRATA = {"same_address_geometry_changed", "exact_table_geometry_conflict"}

INCOMPLETE_AXIS_STATUSES = {
    "axis_breakpoints_changed_same_shape": "incomplete_axis_changed_raw_values",
    "axis_shape_or_type_changed": "incomplete_axis_dimension_or_type_changed",
    "axis_presence_mismatch": "incomplete_axis_missing_side",
    "implicit_grid_changed": "incomplete_axis_implicit_grid_changed",
}
SKIP_AXIS_STATUSES = {"exact_axis_payload_relocated", "implicit_grid_identical", "absent_both"}


# --------------------------------------------------------------------------- #
# low-level helpers
# --------------------------------------------------------------------------- #
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def record_id(prefix: str, obj: Any) -> str:
    return f"{prefix}-{sha256_bytes(canonical_json(obj).encode('utf-8'))[:16]}"


def compact_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def int_hex(value: Optional[int]) -> Optional[str]:
    if value is None:
        return None
    return f"0x{int(value):05X}"


def display_path(path: Path) -> str:
    """Repository-relative path when possible, otherwise the absolute path."""
    try:
        return str(path.resolve().relative_to(REPO_ROOT)).replace("\\", "/")
    except ValueError:
        return str(path.resolve())


def write_tsv(path: Path, columns: Sequence[str], rows: Iterable[Dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(
            fh,
            fieldnames=list(columns),
            delimiter="\t",
            extrasaction="ignore",
            lineterminator="\n",
        )
        w.writeheader()
        for row in rows:
            w.writerow({c: ("" if row.get(c) is None else row.get(c)) for c in columns})
            n += 1
    return n


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------- #
# input loading
# --------------------------------------------------------------------------- #
def profile_decoded_sha(data: Dict[str, Any]) -> str:
    return str(data.get("decoded_sha256") or (data.get("target") or {}).get("decoded_sha256") or "")


def load_tsv(path: Path) -> Tuple[List[Dict[str, str]], str]:
    raw = path.read_bytes()
    digest = sha256_bytes(raw)
    rows = list(csv.DictReader(raw.decode("utf-8").splitlines(), delimiter="\t"))
    return rows, digest


def load_staging_inventory(staging: Path) -> List[Dict[str, Any]]:
    if not staging.is_dir():
        raise FileNotFoundError(
            f"WO70136 staging directory is not readable: {staging}. "
            "Row-level axis reconstruction requires the original compare/profile JSONs."
        )
    entries: List[Dict[str, Any]] = []
    for p in sorted(staging.iterdir(), key=lambda x: x.name):
        if not p.is_file():
            continue
        entries.append(
            {
                "name": p.name,
                "path": p,
                "size": p.stat().st_size,
                "sha256": sha256_file(p),
            }
        )
    if not entries:
        raise FileNotFoundError(f"WO70136 staging directory is empty: {staging}")
    return entries


def load_manifests(staging: Path) -> Dict[str, Any]:
    result: Dict[str, Any] = {"by_compare": {}, "by_profile": {}, "by_sha": {}}
    b1c = staging / "batch1_compare_manifest.json"
    b1p = staging / "batch1_profile_manifest.json"
    b2 = staging / "batch2_run_manifest.json"
    if b1c.exists():
        for entry in json.loads(b1c.read_text(encoding="utf-8")):
            result["by_compare"][Path(entry["compare"]).name] = entry
            result["by_sha"].setdefault(entry["sha"], {})["batch1_compare"] = entry
    if b1p.exists():
        for entry in json.loads(b1p.read_text(encoding="utf-8")):
            result["by_profile"][Path(entry["profile"]).name] = entry
            result["by_sha"].setdefault(entry["sha"], {})["batch1_profile"] = entry
    if b2.exists():
        for entry in json.loads(b2.read_text(encoding="utf-8")):
            if entry.get("compare"):
                result["by_compare"][Path(entry["compare"]).name] = entry
            if entry.get("profile"):
                result["by_profile"][Path(entry["profile"]).name] = entry
    return result


def build_donor_metadata(tsv_rows: Sequence[Dict[str, str]]) -> Dict[str, Dict[str, Any]]:
    meta: Dict[str, Dict[str, Any]] = {}
    for row in tsv_rows:
        sha = row["donor_decoded_sha256"].strip()
        if not sha:
            continue
        m = meta.setdefault(
            sha,
            {
                "donor_decoded_sha256": sha,
                "donor_short_sha12": sha[:12],
                "donor_fid": row["donor_fid"],
                "donor_cpu": row["donor_cpu"],
                "donor_part_number": row["donor_part_number"],
                "donor_application": row["donor_application"],
                "donor_source_path": row["donor_source_path"],
                "tsv_rows": 0,
                "target_addresses": set(),
            },
        )
        m["tsv_rows"] += 1
        m["target_addresses"].add(int(row["target_address_hex"], 16))
    return meta


# --------------------------------------------------------------------------- #
# axis record construction
# --------------------------------------------------------------------------- #
def table_index(profile: Dict[str, Any]) -> Dict[int, Dict[str, Any]]:
    return {int(t["table"]): t for t in profile.get("tables", []) if t.get("table") is not None}


def axis_roles(profile: Dict[str, Any]) -> Dict[int, set]:
    roles: Dict[int, set] = defaultdict(set)
    for t in profile.get("tables", []):
        for role in ("axis1", "axis2"):
            ax = t.get(role)
            if isinstance(ax, dict) and ax.get("address") is not None:
                roles[int(ax["address"])].add(role)
    return roles


def axis_id(addr: Optional[int], ax_type: Optional[str], count: Optional[int]) -> Optional[str]:
    if addr is None or not ax_type or count is None:
        return None
    return f"axis:0x{int(addr):05X}:{ax_type}:{int(count)}"


def summarize_axis(ax: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not isinstance(ax, dict):
        return {}
    return {
        "address": ax.get("address"),
        "address_hex": ax.get("address_hex"),
        "count": ax.get("count"),
        "type": ax.get("type"),
        "element_width_bytes": ax.get("element_width_bytes"),
        "byte_length": ax.get("byte_length"),
        "values": list(ax.get("values") or []),
        "payload_sha256": ax.get("payload_sha256"),
        "monotonicity": ax.get("monotonicity"),
        "min_value": ax.get("min_value"),
        "max_value": ax.get("max_value"),
        "axis_source": ax.get("axis_source"),
        "consumer_tables_hex": list(ax.get("consumer_tables_hex") or []),
    }


def consumer_relationships(
    cons_a: Sequence[int],
    cons_b: Sequence[int],
    pair_index: Dict[Tuple[int, int], List[Dict[str, Any]]],
    target_tables: Dict[int, Dict[str, Any]],
    donor_tables: Dict[int, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    rels: List[Dict[str, Any]] = []
    for ta in cons_a:
        for tb in cons_b:
            pairs = pair_index.get((ta, tb), [])
            if pairs:
                for pair in pairs:
                    rels.append(
                        {
                            "target_table_hex": pair["table_a_hex"],
                            "donor_table_hex": pair["table_b_hex"],
                            "stratum": pair["stratum"],
                            "geometry_compatible": pair.get("geometry_compatible"),
                            "target_payload_sha256": pair.get("payload_sha256_a"),
                            "donor_payload_sha256": pair.get("payload_sha256_b"),
                            "axis1_status": pair.get("axis1_status"),
                            "axis2_status": pair.get("axis2_status"),
                        }
                    )
            else:
                t = target_tables.get(ta)
                d = donor_tables.get(tb)
                rels.append(
                    {
                        "target_table_hex": int_hex(ta),
                        "donor_table_hex": int_hex(tb),
                        "stratum": "no_table_pair_emitted",
                        "geometry_compatible": (
                            t.get("geometry_variants", [{}])[0].get("dim1") == d.get("geometry_variants", [{}])[0].get("dim1")
                            if t and d and t.get("geometry_variants") and d.get("geometry_variants")
                            else None
                        ),
                        "target_payload_sha256": t.get("payload_sha256") if t else None,
                        "donor_payload_sha256": d.get("payload_sha256") if d else None,
                        "axis1_status": None,
                        "axis2_status": None,
                    }
                )
    return rels


def classify_axis_match(rels: Sequence[Dict[str, Any]], cons_a: Sequence[int], cons_b: Sequence[int]) -> str:
    strata = {r["stratum"] for r in rels}
    if strata & EXACT_STRATA:
        return "exact_table_and_axes"
    if strata & INCOMPLETE_STRATA:
        return "incomplete_axis"
    if strata & GEOMETRY_STRATA:
        return "geometry_conflict"
    if cons_a and cons_b:
        return "axis_only"
    return "axis_only_consumer_unresolved"


def published_status(cons_a: Sequence[int], tset: set, target_population: set) -> Tuple[str, int, int, List[int]]:
    cons = set(cons_a)
    in_pop = cons & target_population
    published = in_pop & tset
    missing = sorted(in_pop - tset)
    if not in_pop:
        status = "out_of_target_population"
    elif in_pop <= tset:
        status = "represented_in_published_tsv"
    elif published:
        status = "partially_represented"
    else:
        status = "missing_from_published_tsv"
    return status, len(published), len(missing), missing


def build_axis_records(
    staging_entries: Sequence[Dict[str, Any]],
    tsv_rows: Sequence[Dict[str, str]],
    donor_meta: Dict[str, Dict[str, Any]],
    manifests: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    target_population = {int(r["target_address_hex"], 16) for r in tsv_rows}
    tset_by_donor: Dict[str, set] = defaultdict(set)
    pub_by_donor: Dict[str, Dict[int, int]] = defaultdict(dict)
    for r in tsv_rows:
        sha = r["donor_decoded_sha256"].strip()
        if not sha:
            continue
        tset_by_donor[sha].add(int(r["target_address_hex"], 16))
        pub_by_donor[sha][int(r["target_address_hex"], 16)] = int(r["shared_axis_count_for_target"] or 0)

    axis_records: List[Dict[str, Any]] = []
    incomplete_records: List[Dict[str, Any]] = []
    duplicate_index: Dict[str, str] = {}
    duplicate_rows: List[Dict[str, Any]] = []
    file_stats: List[Dict[str, Any]] = []
    versa_hashes = set()

    compare_files = [e for e in staging_entries if e["name"].startswith("compare_") and e["name"].endswith(".json")]
    for entry in sorted(compare_files, key=lambda x: x["name"]):
        data = json.loads(entry["path"].read_text(encoding="utf-8"))
        pc = data["pairwise_comparisons"][0]
        donor_sha = str(pc["sha256_b"]).lower()
        target_sha = str(pc["sha256_a"]).lower()
        versa_hashes.add(target_sha)
        tset = tset_by_donor.get(donor_sha, set())
        meta = donor_meta.get(donor_sha, {})
        donor_short = donor_sha[:12]
        target_tables = table_index(data["profiles"][0])
        donor_tables = table_index(data["profiles"][1])
        target_roles = axis_roles(data["profiles"][0])
        donor_roles = axis_roles(data["profiles"][1])
        pair_index: Dict[Tuple[int, int], List[Dict[str, Any]]] = defaultdict(list)
        for pair in pc.get("table_pairs", []):
            pair_index[(int(pair["table_a_hex"], 16), int(pair["table_b_hex"], 16))].append(pair)

        for idx, a in enumerate(pc.get("axis_matches", [])):
            t_addr = int(a["address_a"])
            d_addr = int(a["address_b"])
            cons_a = sorted(int(x, 16) for x in a.get("consumer_tables_a_hex") or [])
            cons_b = sorted(int(x, 16) for x in a.get("consumer_tables_b_hex") or [])
            rels = consumer_relationships(cons_a, cons_b, pair_index, target_tables, donor_tables)
            classification = classify_axis_match(rels, cons_a, cons_b)
            pstatus, pub_members, missing_members, missing_targets = published_status(
                cons_a, tset, target_population
            )
            t_roles = sorted(target_roles.get(t_addr, []))
            d_roles = sorted(donor_roles.get(d_addr, []))
            identity = {
                "donor": donor_sha,
                "source": entry["name"],
                "index": idx,
                "target_axis": t_addr,
                "donor_axis": d_addr,
                "payload": a.get("payload_sha256"),
            }
            rid = record_id("AX", identity)
            dup_key = compact_json(
                {
                    "donor": donor_sha,
                    "target_axis": t_addr,
                    "donor_axis": d_addr,
                    "payload": a.get("payload_sha256"),
                    "cons_a": cons_a,
                    "cons_b": cons_b,
                }
            )
            duplicate_of = duplicate_index.get(dup_key)
            if duplicate_of is None:
                duplicate_index[dup_key] = rid
            else:
                duplicate_rows.append(
                    {
                        "record_id": rid,
                        "duplicate_of": duplicate_of,
                        "source_compare_file": entry["name"],
                        "source_record_index": idx,
                    }
                )
            rec = {
                "record_id": rid,
                "schema": SCHEMA_AXIS,
                "source_compare_file": entry["name"],
                "source_compare_file_sha256": entry["sha256"],
                "source_record_index": idx,
                "source_record_path": f"pairwise_comparisons[0].axis_matches[{idx}]",
                "donor_decoded_sha256": donor_sha,
                "donor_short_sha12": donor_short,
                "donor_part_number": meta.get("donor_part_number", ""),
                "donor_fid": meta.get("donor_fid", ""),
                "donor_cpu": meta.get("donor_cpu", ""),
                "donor_application": meta.get("donor_application", ""),
                "donor_rom_path": (manifests["by_compare"].get(entry["name"], {}) or {}).get("rom_path", ""),
                "target_decoded_sha256": target_sha,
                "target_axis_address_hex": int_hex(t_addr),
                "target_axis_id": axis_id(t_addr, a.get("type"), a.get("count")),
                "target_axis_role": "+".join(t_roles) if t_roles else "unresolved_role",
                "target_axis_source": "rom_vector",
                "target_axis_count": a.get("count"),
                "target_axis_type": a.get("type"),
                "target_axis_element_width_bytes": (
                    {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2, "uint32": 4, "int32": 4}.get(a.get("type"))
                ),
                "target_axis_byte_length": (
                    a.get("count") * {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2, "uint32": 4, "int32": 4}.get(a.get("type"), 0)
                    if a.get("count") is not None
                    else None
                ),
                "target_axis_values_json": compact_json(list(a.get("values") or [])),
                "target_axis_payload_sha256": a.get("payload_sha256"),
                "target_axis_monotonicity": a.get("monotonicity"),
                "target_axis_min_value": a.get("min_value"),
                "target_axis_max_value": a.get("max_value"),
                "target_axis_conversion_status": "unavailable_binary_profile_has_no_compu_method",
                "donor_axis_address_hex": int_hex(d_addr),
                "donor_axis_id": axis_id(d_addr, a.get("type"), a.get("count")),
                "donor_axis_role": "+".join(d_roles) if d_roles else "unresolved_role",
                "donor_axis_source": "rom_vector",
                "donor_axis_count": a.get("count"),
                "donor_axis_type": a.get("type"),
                "donor_axis_element_width_bytes": (
                    {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2, "uint32": 4, "int32": 4}.get(a.get("type"))
                ),
                "donor_axis_byte_length": (
                    a.get("count") * {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2, "uint32": 4, "int32": 4}.get(a.get("type"), 0)
                    if a.get("count") is not None
                    else None
                ),
                "donor_axis_values_json": compact_json(list(a.get("values") or [])),
                "donor_axis_payload_sha256": a.get("payload_sha256"),
                "donor_axis_monotonicity": a.get("monotonicity"),
                "donor_axis_min_value": a.get("min_value"),
                "donor_axis_max_value": a.get("max_value"),
                "donor_axis_conversion_status": "unavailable_binary_profile_has_no_compu_method",
                "same_address": bool(a.get("same_address")),
                "match_basis": "axis_payload_sha256+count+type_identical",
                "target_consumer_tables_hex_json": compact_json([int_hex(x) for x in cons_a]),
                "donor_consumer_tables_hex_json": compact_json([int_hex(x) for x in cons_b]),
                "table_relationship_count": len(rels),
                "table_relationship_strata": ";".join(sorted({r["stratum"] for r in rels})),
                "table_relationships_json": compact_json(rels),
                "classification": classification,
                "in_167_target_population": bool(set(cons_a) & target_population),
                "published_target_rows_status": pstatus,
                "published_membership_count": pub_members,
                "missing_membership_targets_hex_json": compact_json([int_hex(x) for x in missing_targets]),
                "unresolved_fields": ";".join(
                    [
                        "donor_table_name/symbol (binary profile has no symbol table)",
                        "target_table_name/symbol (binary profile has no symbol table)",
                        "axis_conversion/COMPU method (not present in staging profile)",
                        *(
                            ["axis_role (no explicit axis1/axis2 link for this address)"]
                            if not t_roles or not d_roles
                            else []
                        ),
                    ]
                ),
                "evidence_notes": (
                    "Axis payload identity is exact; this is a structural axis lead, not a table correspondence "
                    "and not a target-side semantic claim."
                ),
                "duplicate_of": duplicate_of or "",
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            }
            axis_records.append(rec)

        # Non-exact axis relationships from table pairs (changed / missing / shape).
        for pidx, pair in enumerate(pc.get("table_pairs", [])):
            raw = pair.get("raw_evidence") or {}
            for role_num in (1, 2):
                role = f"axis{role_num}"
                status = pair.get(f"{role}_status")
                if status in SKIP_AXIS_STATUSES or status not in INCOMPLETE_AXIS_STATUSES:
                    continue
                a_obj = summarize_axis(raw.get(f"{role}_a"))
                b_obj = summarize_axis(raw.get(f"{role}_b"))
                t_addr = pair.get(f"{role}_address_a")
                d_addr = pair.get(f"{role}_address_b")
                t_addr_int = int(t_addr) if t_addr is not None else None
                d_addr_int = int(d_addr) if d_addr is not None else None
                cons_a = [int(pair["table_a_hex"], 16)]
                pstatus, _, _, missing_targets = published_status(
                    cons_a, tset, target_population
                )
                identity = {
                    "donor": donor_sha,
                    "source": entry["name"],
                    "pair_index": pidx,
                    "role": role,
                    "status": status,
                }
                rid = record_id("QA", identity)
                rec = {
                    "qa_record_id": rid,
                    "schema": SCHEMA_QA,
                    "record_type": "incomplete_axis_relationship",
                    "source_compare_file": entry["name"],
                    "source_compare_file_sha256": entry["sha256"],
                    "source_record_index": pidx,
                    "source_record_path": f"pairwise_comparisons[0].table_pairs[{pidx}].{role}",
                    "donor_decoded_sha256": donor_sha,
                    "donor_short_sha12": donor_short,
                    "donor_part_number": meta.get("donor_part_number", ""),
                    "donor_fid": meta.get("donor_fid", ""),
                    "donor_cpu": meta.get("donor_cpu", ""),
                    "target_decoded_sha256": target_sha,
                    "target_table_hex": pair.get("table_a_hex"),
                    "donor_table_hex": pair.get("table_b_hex"),
                    "target_table_payload_sha256": pair.get("payload_sha256_a"),
                    "donor_table_payload_sha256": pair.get("payload_sha256_b"),
                    "table_stratum": pair.get("stratum"),
                    "axis_role": role,
                    "axis_status": status,
                    "target_axis_address_hex": int_hex(t_addr_int),
                    "donor_axis_address_hex": int_hex(d_addr_int),
                    "target_axis_id": axis_id(t_addr_int, a_obj.get("type"), a_obj.get("count")),
                    "donor_axis_id": axis_id(d_addr_int, b_obj.get("type"), b_obj.get("count")),
                    "target_axis_count": a_obj.get("count"),
                    "donor_axis_count": b_obj.get("count"),
                    "target_axis_type": a_obj.get("type"),
                    "donor_axis_type": b_obj.get("type"),
                    "target_axis_values_json": compact_json(a_obj.get("values") or []),
                    "donor_axis_values_json": compact_json(b_obj.get("values") or []),
                    "target_axis_sha256": pair.get(f"{role}_sha256_a"),
                    "donor_axis_sha256": pair.get(f"{role}_sha256_b"),
                    "same_values": pair.get(f"{role}_sha256_a") == pair.get(f"{role}_sha256_b"),
                    "match_basis": "table_pair_axis_relationship",
                    "classification": INCOMPLETE_AXIS_STATUSES[status],
                    "in_167_target_population": int(pair["table_a_hex"], 16) in target_population,
                    "published_target_rows_status": pstatus,
                    "published_membership_count": 0,
                    "missing_membership_targets_hex_json": compact_json([int_hex(x) for x in missing_targets]),
                    "table_relationships_json": compact_json(
                        [
                            {
                                "target_table_hex": pair.get("table_a_hex"),
                                "donor_table_hex": pair.get("table_b_hex"),
                                "stratum": pair.get("stratum"),
                                "geometry_compatible": pair.get("geometry_compatible"),
                                "target_payload_sha256": pair.get("payload_sha256_a"),
                                "donor_payload_sha256": pair.get("payload_sha256_b"),
                                "axis1_status": pair.get("axis1_status"),
                                "axis2_status": pair.get("axis2_status"),
                            }
                        ]
                    ),
                    "unresolved_fields": "axis_conversion/COMPU method (not present in staging profile)",
                    "evidence_notes": "Axis relationship retained from the table-pair comparison; not an exact axis-vector match.",
                    "duplicate_of": "",
                    "semantic_equivalence_asserted": False,
                    "is_target_proof": False,
                }
                incomplete_records.append(rec)

        file_stats.append(
            {
                "compare_file": entry["name"],
                "donor_sha": donor_sha,
                "target_sha": target_sha,
                "axis_matches": len(pc.get("axis_matches", [])),
                "table_pairs": len(pc.get("table_pairs", [])),
                "incomplete_axis_relationships": sum(
                    1
                    for pair in pc.get("table_pairs", [])
                    for role in ("axis1", "axis2")
                    if pair.get(f"{role}_status") in INCOMPLETE_AXIS_STATUSES
                ),
            }
        )

    if versa_hashes != {VERSA_SHA256}:
        raise ValueError(f"Unexpected VERSA target SHA set in staging compares: {sorted(versa_hashes)}")

    return axis_records, incomplete_records, {
        "file_stats": file_stats,
        "duplicate_rows": duplicate_rows,
        "target_population": target_population,
        "tset_by_donor": tset_by_donor,
        "pub_by_donor": pub_by_donor,
    }


# --------------------------------------------------------------------------- #
# cohort aggregates
# --------------------------------------------------------------------------- #
def build_cohort_aggregates(
    tsv_rows: Sequence[Dict[str, str]],
    tsv_sha256: str,
    donor_meta: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    rows_by_donor: Dict[str, List[Tuple[int, Dict[str, str]]]] = defaultdict(list)
    for lineno, r in enumerate(tsv_rows, start=2):
        sha = r["donor_decoded_sha256"].strip()
        if sha:
            rows_by_donor[sha].append((lineno, r))

    cohorts_out: List[Dict[str, Any]] = []
    checkpoints: List[Dict[str, Any]] = []
    for spec in COHORTS:
        members = [m for m in spec["members"] if m]
        # Resolve a missing member only once, from the caller's resolved map.
        member_payloads: List[Dict[str, Any]] = []
        all_targets: set = set()
        agg_exact = agg_incomplete = agg_geom = agg_nomatch = agg_rows = 0
        for sha in members:
            rows = rows_by_donor.get(sha)
            if not rows:
                raise ValueError(f"Cohort {spec['cohort']} member {sha} has no rows in {TSV_PATH.name}")
            exact = sum(1 for _, r in rows if r["match_category"] == "exact_table_and_axes")
            incomplete = sum(1 for _, r in rows if r["match_category"] == "exact_table_incomplete_axes")
            geom = sum(1 for _, r in rows if r["match_category"] == "geometry_or_representation_conflict")
            nomatch = sum(1 for _, r in rows if r["match_category"] == "no_match")
            targets = {int(r["target_address_hex"], 16) for _, r in rows}
            meta = donor_meta.get(sha, {})
            member_payloads.append(
                {
                    "donor_decoded_sha256": sha,
                    "donor_short_sha12": sha[:12],
                    "donor_part_number": meta.get("donor_part_number", rows[0][1]["donor_part_number"]),
                    "donor_fid": meta.get("donor_fid", rows[0][1]["donor_fid"]),
                    "donor_cpu": meta.get("donor_cpu", rows[0][1]["donor_cpu"]),
                    "donor_application": meta.get("donor_application", ""),
                    "donor_source_path": meta.get("donor_source_path", ""),
                    "exact_table_and_axes": exact,
                    "exact_table_incomplete_axes": incomplete,
                    "geometry_or_representation_conflict": geom,
                    "no_match": nomatch,
                    "distinct_unmapped_targets": len(targets),
                    "target_rows": len(rows),
                }
            )
            agg_exact += exact
            agg_incomplete += incomplete
            agg_geom += geom
            agg_nomatch += nomatch
            agg_rows += len(rows)
            all_targets |= targets

        aggregate = {
            "exact_table_and_axes": agg_exact,
            "exact_table_incomplete_axes": agg_incomplete,
            "geometry_or_representation_conflict": agg_geom,
            "no_match": agg_nomatch,
            "distinct_unmapped_targets": len(all_targets),
            "target_rows": agg_rows,
        }
        checkpoint = {
            "expected_exact_table_and_axes": spec["expected"]["exact"],
            "expected_exact_table_incomplete_axes": spec["expected"]["incomplete"],
            "expected_distinct_unmapped_targets": spec["expected"]["distinct"],
            "computed_exact_table_and_axes": aggregate["exact_table_and_axes"],
            "computed_exact_table_incomplete_axes": aggregate["exact_table_incomplete_axes"],
            "computed_distinct_unmapped_targets": aggregate["distinct_unmapped_targets"],
        }
        checkpoint["status"] = (
            "REPRODUCED"
            if (
                checkpoint["expected_exact_table_and_axes"] == checkpoint["computed_exact_table_and_axes"]
                and checkpoint["expected_exact_table_incomplete_axes"] == checkpoint["computed_exact_table_incomplete_axes"]
                and checkpoint["expected_distinct_unmapped_targets"] == checkpoint["computed_distinct_unmapped_targets"]
            )
            else "DIFFERS"
        )
        checkpoints.append({"cohort": spec["cohort"], **checkpoint})
        cohorts_out.append(
            {
                "cohort": spec["cohort"],
                "cohort_label": spec["label"],
                "member_set_definition": spec["definition"],
                "member_count": len(member_payloads),
                "members": member_payloads,
                "aggregate": aggregate,
                "previous_published_values": {
                    "exact_table_and_axes": 0,
                    "exact_table_incomplete_axes": 0,
                    "geometry_or_representation_conflict": 0,
                    "code_shape_match_count": 0,
                    "distinct_unmapped_targets": 0,
                },
                "correction_delta": {
                    "exact_table_and_axes": aggregate["exact_table_and_axes"],
                    "exact_table_incomplete_axes": aggregate["exact_table_incomplete_axes"],
                    "geometry_or_representation_conflict": aggregate["geometry_or_representation_conflict"],
                    "distinct_unmapped_targets": aggregate["distinct_unmapped_targets"],
                },
                "checkpoint": checkpoint,
                "count_semantics": (
                    "exact/incomplete/geometry/no_match are row counts over the donor's matched target rows; "
                    "distinct_unmapped_targets is the union of target_address_hex across all member rows and is "
                    "not the sum of member distinct counts. The three columns are not additive."
                ),
            }
        )

    return {
        "schema": SCHEMA_AGG,
        "work_order": WO_ID,
        "generated": GENERATED,
        "supersedes": (
            "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-02.json"
            "#cohort_evaluation (historical record preserved; NOT overwritten)"
        ),
        "target_rom_decoded_sha256": VERSA_SHA256,
        "total_unmapped_targets": len({int(r["target_address_hex"], 16) for r in tsv_rows}),
        "source_tsv": {
            "path": str(TSV_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
            "sha256": tsv_sha256,
            "data_rows": len(tsv_rows),
        },
        "count_semantics": {
            "exact_table_and_axes": "one row per donor table with exact payload + compatible geometry + identical axes",
            "exact_table_incomplete_axes": "one row per donor table with exact payload + compatible geometry but changed/unavailable axis evidence",
            "geometry_or_representation_conflict": "one row per donor table with payload or geometry conflict",
            "distinct_unmapped_targets": "distinct target_address_hex covered by any row for the member(s); union across members",
            "additivity": "exact + incomplete + geometry + no_match = target_rows; distinct targets is NOT additive",
        },
        "checkpoints": checkpoints,
        "cohorts": cohorts_out,
    }


# --------------------------------------------------------------------------- #
# source inventory / membership
# --------------------------------------------------------------------------- #
def build_source_inventory(
    staging_entries: Sequence[Dict[str, Any]],
    manifests: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    profile_owner: Dict[str, List[str]] = defaultdict(list)
    compare_owner: Dict[str, List[str]] = defaultdict(list)
    rows: List[Dict[str, Any]] = []

    parsed: Dict[str, Dict[str, Any]] = {}
    for entry in staging_entries:
        name = entry["name"]
        rec: Dict[str, Any] = {
            "source_file": name,
            "source_path": str(entry["path"]),
            "source_role": "other",
            "size_bytes": entry["size"],
            "sha256": entry["sha256"],
            "compare_sha256_a_versa": "",
            "compare_sha256_b_donor": "",
            "profile_decoded_sha256": "",
            "table_count": "",
            "nonuniform_table_count": "",
            "axis_count": "",
            "table_pairs": "",
            "axis_matches": "",
            "duplicate_of": "",
            "status": "OK",
            "notes": "",
        }
        if name.startswith("compare_") and name.endswith(".json"):
            data = json.loads(entry["path"].read_text(encoding="utf-8"))
            pc = data["pairwise_comparisons"][0]
            rec["source_role"] = "compare_json"
            rec["compare_sha256_a_versa"] = pc["sha256_a"]
            rec["compare_sha256_b_donor"] = pc["sha256_b"]
            rec["table_pairs"] = len(pc.get("table_pairs", []))
            rec["axis_matches"] = len(pc.get("axis_matches", []))
            compare_owner[pc["sha256_b"]].append(name)
            parsed[name] = {"sha_b": pc["sha256_b"], "kind": "compare"}
        elif name.startswith("profile_") and name.endswith(".json"):
            data = json.loads(entry["path"].read_text(encoding="utf-8"))
            rec["source_role"] = "profile_json"
            rec["profile_decoded_sha256"] = profile_decoded_sha(data)
            rec["table_count"] = len(data.get("tables", []))
            rec["nonuniform_table_count"] = data.get("summary", {}).get("nonuniform_table_count", "")
            rec["axis_count"] = len(data.get("axes", []))
            profile_owner[profile_decoded_sha(data)].append(name)
            parsed[name] = {"sha_b": profile_decoded_sha(data), "kind": "profile"}
        elif name == "batch1_compare_manifest.json":
            rec["source_role"] = "manifest"
        elif name == "batch1_profile_manifest.json":
            rec["source_role"] = "manifest"
        elif name == "batch2_run_manifest.json":
            rec["source_role"] = "manifest"
        elif name == "batch2_run.log":
            rec["source_role"] = "log"
        elif name == "_new_unindexed_resolved_paths.json":
            rec["source_role"] = "path_resolution_map"
        rows.append(rec)

    # Deterministic duplicate marking: keep the first filename in sorted order.
    for owner, names in profile_owner.items():
        names = sorted(names)
        for dup in names[1:]:
            for r in rows:
                if r["source_file"] == dup:
                    r["duplicate_of"] = names[0]
                    r["status"] = "DUPLICATE_PROFILE_CONTENT"
                    r["notes"] = f"same decoded_sha256 as {names[0]}"
    for owner, names in compare_owner.items():
        names = sorted(names)
        for dup in names[1:]:
            for r in rows:
                if r["source_file"] == dup:
                    r["duplicate_of"] = names[0]
                    r["status"] = "DUPLICATE_COMPARE_DONOR"
                    r["notes"] = f"same donor decoded_sha256 as {names[0]}"

    summary = {
        "entries": len(rows),
        "total_bytes": sum(r["size_bytes"] for r in rows),
        "roles": dict(sorted(Counter(r["source_role"] for r in rows).items())),
        "compare_files": sum(1 for r in rows if r["source_role"] == "compare_json"),
        "profile_files": sum(1 for r in rows if r["source_role"] == "profile_json"),
        "distinct_compare_donor_shas": len(compare_owner),
        "distinct_profile_shas": len([k for k in profile_owner if k]),
        "duplicate_profiles": sorted(
            (
                {"file": r["source_file"], "duplicate_of": r["duplicate_of"]}
                for r in rows
                if r["source_role"] == "profile_json" and r["duplicate_of"]
            ),
            key=lambda x: x["file"],
        ),
        "duplicate_compares": sorted(
            (
                {"file": r["source_file"], "duplicate_of": r["duplicate_of"]}
                for r in rows
                if r["source_role"] == "compare_json" and r["duplicate_of"]
            ),
            key=lambda x: x["file"],
        ),
    }
    return rows, summary


def build_membership(
    staging_entries: Sequence[Dict[str, Any]],
    manifests: Dict[str, Any],
    donor_meta: Dict[str, Dict[str, Any]],
    cohorts: Dict[str, Any],
    repo_index_text: str,
) -> List[Dict[str, Any]]:
    compare_by_donor: Dict[str, Dict[str, Any]] = {}
    profile_by_donor: Dict[str, Dict[str, Any]] = {}
    for entry in staging_entries:
        if entry["name"].startswith("compare_"):
            data = json.loads(entry["path"].read_text(encoding="utf-8"))
            sha = data["pairwise_comparisons"][0]["sha256_b"]
            compare_by_donor.setdefault(sha, {"file": entry["name"], "sha256": entry["sha256"]})
        elif entry["name"].startswith("profile_"):
            data = json.loads(entry["path"].read_text(encoding="utf-8"))
            sha = profile_decoded_sha(data)
            profile_by_donor.setdefault(sha, {"file": entry["name"], "sha256": entry["sha256"]})

    rows: List[Dict[str, Any]] = []
    for cohort in cohorts["cohorts"]:
        for order, member in enumerate(cohort["members"], start=1):
            sha = member["donor_decoded_sha256"]
            cmp_entry = compare_by_donor.get(sha, {})
            prof_entry = profile_by_donor.get(sha, {})
            manifest_entry = manifests["by_sha"].get(sha, {})
            if not manifest_entry and cmp_entry:
                # Batch 2 manifests key on ROM path/part, not decoded SHA.
                fallback = manifests["by_compare"].get(cmp_entry.get("file", ""))
                if fallback:
                    manifest_entry = {"by_compare": fallback}
            checks = [
                "compare_sha256_b_matches" if cmp_entry else "compare_sha256_b_MISSING",
                "profile_decoded_sha256_matches" if prof_entry else "profile_decoded_sha256_MISSING",
                "manifest_sha_matches" if manifest_entry else "manifest_entry_MISSING",
                "tsv_part_number_consistent" if member["donor_part_number"] else "tsv_part_number_BLANK",
                "repo_index_present" if sha in repo_index_text else "repo_index_absent_external_staged_donor",
            ]
            rows.append(
                {
                    "cohort": cohort["cohort"],
                    "member_order": order,
                    "donor_decoded_sha256": sha,
                    "donor_short_sha12": sha[:12],
                    "donor_part_number": member["donor_part_number"],
                    "donor_fid": member["donor_fid"],
                    "donor_cpu": member["donor_cpu"],
                    "donor_application": member["donor_application"],
                    "donor_source_path": member["donor_source_path"],
                    "compare_file": cmp_entry.get("file", ""),
                    "compare_file_sha256": cmp_entry.get("sha256", ""),
                    "profile_file": prof_entry.get("file", ""),
                    "profile_file_sha256": prof_entry.get("sha256", ""),
                    "manifest_entries": len(manifest_entry),
                    "tsv_rows": member["target_rows"],
                    "distinct_targets": member["distinct_unmapped_targets"],
                    "identity_checks": ";".join(checks),
                    "status": "OK" if not any("MISSING" in c for c in checks) else "WARN",
                }
            )
    return rows


# --------------------------------------------------------------------------- #
# reporting
# --------------------------------------------------------------------------- #
def build_reconciliation_rows(axis_records: Sequence[Dict[str, Any]], ctx: Dict[str, Any]) -> List[Dict[str, Any]]:
    target_population = ctx["target_population"]
    groups: Dict[Tuple[str, int], Dict[str, Any]] = {}
    for rec in axis_records:
        donor = rec["donor_decoded_sha256"]
        cons = json.loads(rec["target_consumer_tables_hex_json"])
        for t_hex in cons:
            if t_hex is None:
                continue
            t_addr = int(t_hex, 16)
            key = (donor, t_addr)
            g = groups.setdefault(
                key,
                {
                    "donor_decoded_sha256": donor,
                    "donor_short_sha12": donor[:12],
                    "donor_part_number": rec["donor_part_number"],
                    "target_address_hex": int_hex(t_addr),
                    "in_167_target_population": t_addr in target_population,
                    "published_shared_axis_count": None,
                    "record_ids": [],
                },
            )
            g["record_ids"].append(rec["record_id"])
    for (donor, t_addr), g in groups.items():
        pub_map = ctx["pub_by_donor"].get(donor, {})
        g["published_shared_axis_count"] = pub_map.get(t_addr)
        g["recomputed_axis_record_memberships"] = len(g["record_ids"])
        pub = g["published_shared_axis_count"]
        if not g["in_167_target_population"]:
            status = "out_of_target_population"
        elif pub is None:
            status = "missing_from_published_tsv"
        elif pub == g["recomputed_axis_record_memberships"]:
            status = "exact_match"
        else:
            status = "MISMATCH"
        g["status"] = status
        g["record_ids_json"] = compact_json(sorted(g.pop("record_ids")))
    return sorted(
        groups.values(),
        key=lambda r: (r["donor_short_sha12"], int(r["target_address_hex"], 16)),
    )


def render_cohort_markdown(aggregates: Dict[str, Any]) -> str:
    lines = [
        f"# WO70136 - Corrected Named-Cohort Aggregates ({GENERATED})",
        "",
        "This is an additive correction of the all-zero `cohort_evaluation` block in",
        "`EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-02.json`.",
        "The WO90026 historical file is preserved unchanged.",
        "",
        f"- Source TSV: `{aggregates['source_tsv']['path']}` (SHA-256 `{aggregates['source_tsv']['sha256']}`)",
        f"- Target ROM: `{VERSA_SHA256}`",
        f"- Unmapped target population: {aggregates['total_unmapped_targets']}",
        "",
        "## Checkpoint reconciliation",
        "",
        "| Cohort | Exact table+axes | Incomplete axes | Distinct targets | Status |",
        "|---|---:|---:|---:|---|",
    ]
    for cp in aggregates["checkpoints"]:
        lines.append(
            f"| {cp['cohort']} | {cp['computed_exact_table_and_axes']} | "
            f"{cp['computed_exact_table_incomplete_axes']} | {cp['computed_distinct_unmapped_targets']} | "
            f"{cp['status']} |"
        )
    lines += [
        "",
        "## Count semantics",
        "",
        "- `exact_table_and_axes`, `exact_table_incomplete_axes`, `geometry_or_representation_conflict`",
        "  and `no_match` are row counts over donor/target table rows.",
        "- `distinct_unmapped_targets` is the union of `target_address_hex` across all member rows.",
        "- The columns are not additive across categories or across members.",
        "- `2JCSXKDF` is computed from its defined two-member set; it is not produced by",
        "  summing unrelated cohort rows.",
        "",
        "## Per-cohort detail",
        "",
    ]
    for cohort in aggregates["cohorts"]:
        agg = cohort["aggregate"]
        lines.append(f"### {cohort['cohort']} - {cohort['cohort_label']}")
        lines.append("")
        lines.append(f"- Member set: {cohort['member_set_definition']}")
        lines.append(
            f"- Aggregate: exact {agg['exact_table_and_axes']}, incomplete {agg['exact_table_incomplete_axes']}, "
            f"geometry conflict {agg['geometry_or_representation_conflict']}, distinct targets "
            f"{agg['distinct_unmapped_targets']}, target rows {agg['target_rows']}."
        )
        lines.append("")
        lines.append("| Donor SHA-256 (12) | Part | FID | CPU | Exact | Incomplete | Geom | Distinct targets | Rows |")
        lines.append("|---|---|---|---|---:|---:|---:|---:|---:|")
        for m in cohort["members"]:
            lines.append(
                f"| `{m['donor_short_sha12']}` | `{m['donor_part_number']}` | `{m['donor_fid']}` | "
                f"`{m['donor_cpu']}` | {m['exact_table_and_axes']} | {m['exact_table_incomplete_axes']} | "
                f"{m['geometry_or_representation_conflict']} | {m['distinct_unmapped_targets']} | {m['target_rows']} |"
            )
        lines.append("")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def run(staging: Path, write_outputs: bool = True, output_dir: Optional[Path] = None) -> Dict[str, Any]:
    tsv_rows, tsv_sha = load_tsv(TSV_PATH)
    donor_meta = build_donor_metadata(tsv_rows)
    staging_entries = load_staging_inventory(staging)
    manifests = load_manifests(staging)

    # Resolve the second 2JCSXKDF member from the staging compare donor SHAs.
    compare_shas = set()
    for entry in staging_entries:
        if entry["name"].startswith("compare_"):
            data = json.loads(entry["path"].read_text(encoding="utf-8"))
            compare_shas.add(data["pairwise_comparisons"][0]["sha256_b"])
    for spec in COHORTS:
        for i, member in enumerate(spec["members"]):
            if member is None:
                spec["members"][i] = sorted(
                    s
                    for s in compare_shas
                    if s.startswith("6bba39f0")
                )[0]

    axis_records, incomplete_records, ctx = build_axis_records(
        staging_entries, tsv_rows, donor_meta, manifests
    )
    published_membership_sum = sum(r["published_membership_count"] for r in axis_records)
    published_tsv_sum = sum(sum(v.values()) for v in ctx["pub_by_donor"].values())
    if published_membership_sum != published_tsv_sum:
        raise ValueError(
            "Axis-vector memberships do not reconcile to the published shared_axis_count_for_target sum: "
            f"{published_membership_sum} != {published_tsv_sum}"
        )
    aggregates = build_cohort_aggregates(tsv_rows, tsv_sha, donor_meta)
    inventory_rows, inventory_summary = build_source_inventory(staging_entries, manifests)

    repo_index_text = ""
    for name in (
        "nissan_rom_structural_profiles.tsv",
        "nissan_original_file_inventory.tsv",
        "nissan_mass_scan_input_hash_links.tsv",
    ):
        p = INDEX_DIR / name
        if p.exists():
            repo_index_text += p.read_text(encoding="utf-8", errors="replace")
    membership_rows = build_membership(
        staging_entries, manifests, donor_meta, aggregates, repo_index_text
    )
    reconciliation_rows = build_reconciliation_rows(axis_records, ctx)

    # Cohort target rows (row-level aggregate source).
    cohort_members = {
        c["cohort"]: {m["donor_decoded_sha256"] for m in c["members"]}
        for c in aggregates["cohorts"]
    }
    member_to_cohort = {}
    for cohort, shas in cohort_members.items():
        for sha in shas:
            member_to_cohort[sha] = cohort
    cohort_target_rows: List[Dict[str, Any]] = []
    for lineno, r in enumerate(tsv_rows, start=2):
        sha = r["donor_decoded_sha256"].strip()
        if sha in member_to_cohort:
            cohort_target_rows.append(
                {
                    "cohort": member_to_cohort[sha],
                    "donor_decoded_sha256": sha,
                    "donor_short_sha12": sha[:12],
                    "donor_part_number": r["donor_part_number"],
                    "target_address_hex": r["target_address_hex"],
                    "match_category": r["match_category"],
                    "stratum": r["stratum"],
                    "target_payload_sha256": r["target_payload_sha256"],
                    "target_geometry": r["target_geometry"],
                    "target_active_axes": r["target_active_axes"],
                    "table_a_hex": r["table_a_hex"],
                    "table_b_hex": r["table_b_hex"],
                    "shared_axis_count_for_target": r["shared_axis_count_for_target"],
                    "source_tsv_row_number": lineno,
                }
            )

    # ---- summary statistics ----
    class_counts = Counter(r["classification"] for r in axis_records)
    pub_status_counts = Counter(r["published_target_rows_status"] for r in axis_records)
    axis_only = [r for r in axis_records if r["classification"] in ("axis_only", "axis_only_consumer_unresolved")]
    axis_only_missing = [
        r for r in axis_only if r["published_target_rows_status"] in ("missing_from_published_tsv", "partially_represented")
    ]
    axis_only_out = [r for r in axis_only if r["published_target_rows_status"] == "out_of_target_population"]
    axis_only_represented = [
        r for r in axis_only if r["published_target_rows_status"] == "represented_in_published_tsv"
    ]

    base = Path(output_dir) if output_dir is not None else INDEX_DIR
    paths = {
        "source_inventory": base / f"{WO_ID}_SOURCE_INVENTORY_{GENERATED}.tsv",
        "axis_only": base / f"{WO_ID}_AXIS_ONLY_RECORDS_{GENERATED}.tsv",
        "shared_axis_qa": base / f"{WO_ID}_SHARED_AXIS_QA_{GENERATED}.tsv",
        "reconciliation": base / f"{WO_ID}_SHARED_AXIS_COUNT_RECONCILIATION_{GENERATED}.tsv",
        "cohort_target_rows": base / f"{WO_ID}_COHORT_TARGET_ROWS_{GENERATED}.tsv",
        "membership": base / f"{WO_ID}_DONOR_SHA_COHORT_MEMBERSHIP_{GENERATED}.tsv",
        "aggregates_json": base / f"{WO_ID}_COHORT_AGGREGATES_CORRECTED_{GENERATED}.json",
        "aggregates_md": base / f"{WO_ID}_COHORT_AGGREGATES_CORRECTED_{GENERATED}.md",
        "manifest": base / f"{WO_ID}_GENERATION_MANIFEST_{GENERATED}.json",
        "report": base / f"{WO_ID}_RECONCILIATION_REPORT_{GENERATED}.md",
    }

    # Axis-only TSV columns
    axis_cols = [
        "record_id", "schema", "source_compare_file", "source_compare_file_sha256",
        "source_record_index", "source_record_path", "donor_decoded_sha256", "donor_short_sha12",
        "donor_part_number", "donor_fid", "donor_cpu", "donor_application", "donor_rom_path",
        "donor_axis_address_hex", "donor_axis_id", "donor_axis_role", "donor_axis_source",
        "donor_axis_count", "donor_axis_type", "donor_axis_element_width_bytes",
        "donor_axis_byte_length", "donor_axis_values_json", "donor_axis_payload_sha256",
        "donor_axis_monotonicity", "donor_axis_min_value", "donor_axis_max_value",
        "donor_axis_conversion_status", "target_decoded_sha256", "target_axis_address_hex",
        "target_axis_id", "target_axis_role", "target_axis_source", "target_axis_count",
        "target_axis_type", "target_axis_element_width_bytes", "target_axis_byte_length",
        "target_axis_values_json", "target_axis_payload_sha256", "target_axis_monotonicity",
        "target_axis_min_value", "target_axis_max_value", "target_axis_conversion_status",
        "same_address", "match_basis", "target_consumer_tables_hex_json",
        "donor_consumer_tables_hex_json", "table_relationship_count",
        "table_relationship_strata", "table_relationships_json", "classification",
        "in_167_target_population", "published_target_rows_status", "published_membership_count",
        "missing_membership_targets_hex_json", "unresolved_fields", "evidence_notes",
        "duplicate_of", "semantic_equivalence_asserted", "is_target_proof",
    ]
    qa_cols = [
        "qa_record_id", "schema", "record_type", "source_compare_file",
        "source_compare_file_sha256", "source_record_index", "source_record_path",
        "donor_decoded_sha256", "donor_short_sha12", "donor_part_number", "donor_fid",
        "donor_cpu", "target_decoded_sha256", "target_table_hex", "donor_table_hex",
        "target_table_payload_sha256", "donor_table_payload_sha256", "table_stratum",
        "axis_role", "axis_status", "target_axis_address_hex", "donor_axis_address_hex",
        "target_axis_id", "donor_axis_id", "target_axis_count", "donor_axis_count",
        "target_axis_type", "donor_axis_type", "target_axis_values_json",
        "donor_axis_values_json", "target_axis_sha256", "donor_axis_sha256", "same_values",
        "match_basis", "classification", "in_167_target_population",
        "published_target_rows_status", "published_membership_count",
        "missing_membership_targets_hex_json", "table_relationships_json",
        "unresolved_fields", "evidence_notes", "duplicate_of",
        "semantic_equivalence_asserted", "is_target_proof",
    ]

    # Build unified QA rows from axis records.
    qa_rows: List[Dict[str, Any]] = []
    for r in axis_records:
        rels = json.loads(r["table_relationships_json"])
        primary = next(
            (x for x in rels if x["stratum"] in EXACT_STRATA),
            rels[0] if rels else {},
        )
        qa_rows.append(
            {
                "qa_record_id": r["record_id"],
                "schema": SCHEMA_QA,
                "record_type": "axis_vector_match",
                "source_compare_file": r["source_compare_file"],
                "source_compare_file_sha256": r["source_compare_file_sha256"],
                "source_record_index": r["source_record_index"],
                "source_record_path": r["source_record_path"],
                "donor_decoded_sha256": r["donor_decoded_sha256"],
                "donor_short_sha12": r["donor_short_sha12"],
                "donor_part_number": r["donor_part_number"],
                "donor_fid": r["donor_fid"],
                "donor_cpu": r["donor_cpu"],
                "target_decoded_sha256": r["target_decoded_sha256"],
                "target_table_hex": primary.get("target_table_hex", ""),
                "donor_table_hex": primary.get("donor_table_hex", ""),
                "target_table_payload_sha256": primary.get("target_payload_sha256", ""),
                "donor_table_payload_sha256": primary.get("donor_payload_sha256", ""),
                "table_stratum": primary.get("stratum", ""),
                "axis_role": r["target_axis_role"],
                "axis_status": "exact_axis_payload_relocated" if not r["same_address"] else "exact_axis_payload_same_address",
                "target_axis_address_hex": r["target_axis_address_hex"],
                "donor_axis_address_hex": r["donor_axis_address_hex"],
                "target_axis_id": r["target_axis_id"],
                "donor_axis_id": r["donor_axis_id"],
                "target_axis_count": r["target_axis_count"],
                "donor_axis_count": r["donor_axis_count"],
                "target_axis_type": r["target_axis_type"],
                "donor_axis_type": r["donor_axis_type"],
                "target_axis_values_json": r["target_axis_values_json"],
                "donor_axis_values_json": r["donor_axis_values_json"],
                "target_axis_sha256": r["target_axis_payload_sha256"],
                "donor_axis_sha256": r["donor_axis_payload_sha256"],
                "same_values": True,
                "match_basis": r["match_basis"],
                "classification": r["classification"],
                "in_167_target_population": r["in_167_target_population"],
                "published_target_rows_status": r["published_target_rows_status"],
                "published_membership_count": r["published_membership_count"],
                "missing_membership_targets_hex_json": r["missing_membership_targets_hex_json"],
                "table_relationships_json": r["table_relationships_json"],
                "unresolved_fields": r["unresolved_fields"],
                "evidence_notes": r["evidence_notes"],
                "duplicate_of": r["duplicate_of"],
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            }
        )
    qa_rows.extend(incomplete_records)
    qa_rows.sort(key=lambda r: (r["donor_short_sha12"], r["record_type"], r["source_compare_file"], r["source_record_index"]))

    recon_cols = [
        "donor_decoded_sha256", "donor_short_sha12", "donor_part_number",
        "target_address_hex", "in_167_target_population", "published_shared_axis_count",
        "recomputed_axis_record_memberships", "status", "record_ids_json",
    ]
    inv_cols = [
        "source_file", "source_path", "source_role", "size_bytes", "sha256",
        "compare_sha256_a_versa", "compare_sha256_b_donor", "profile_decoded_sha256",
        "table_count", "nonuniform_table_count", "axis_count", "table_pairs",
        "axis_matches", "duplicate_of", "status", "notes",
    ]
    mem_cols = [
        "cohort", "member_order", "donor_decoded_sha256", "donor_short_sha12",
        "donor_part_number", "donor_fid", "donor_cpu", "donor_application",
        "donor_source_path", "compare_file", "compare_file_sha256", "profile_file",
        "profile_file_sha256", "manifest_entries", "tsv_rows", "distinct_targets",
        "identity_checks", "status",
    ]
    cohort_row_cols = [
        "cohort", "donor_decoded_sha256", "donor_short_sha12", "donor_part_number",
        "target_address_hex", "match_category", "stratum", "target_payload_sha256",
        "target_geometry", "target_active_axes", "table_a_hex", "table_b_hex",
        "shared_axis_count_for_target", "source_tsv_row_number",
    ]

    counts: Dict[str, int] = {}
    if write_outputs:
        counts["source_inventory"] = write_tsv(paths["source_inventory"], inv_cols, inventory_rows)
        counts["axis_only"] = write_tsv(paths["axis_only"], axis_cols, axis_only)
        counts["shared_axis_qa"] = write_tsv(paths["shared_axis_qa"], qa_cols, qa_rows)
        counts["reconciliation"] = write_tsv(paths["reconciliation"], recon_cols, reconciliation_rows)
        counts["cohort_target_rows"] = write_tsv(paths["cohort_target_rows"], cohort_row_cols, cohort_target_rows)
        counts["membership"] = write_tsv(paths["membership"], mem_cols, membership_rows)
        write_json(paths["aggregates_json"], aggregates)
        write_text(paths["aggregates_md"], render_cohort_markdown(aggregates))

    checklist = {
        "all_cohorts_reproduced": all(c["status"] == "REPRODUCED" for c in aggregates["checkpoints"]),
        "axis_only_missing_count": len(axis_only_missing),
        "axis_only_out_of_population_count": len(axis_only_out),
        "axis_only_represented_count": len(axis_only_represented),
        "reconciliation_exact_matches": sum(1 for r in reconciliation_rows if r["status"] == "exact_match"),
        "reconciliation_missing": sum(1 for r in reconciliation_rows if r["status"] == "missing_from_published_tsv"),
        "reconciliation_out_of_population": sum(1 for r in reconciliation_rows if r["status"] == "out_of_target_population"),
        "reconciliation_mismatches": sum(1 for r in reconciliation_rows if r["status"] == "MISMATCH"),
        "duplicate_axis_records": len(ctx["duplicate_rows"]),
    }

    output_files: List[Dict[str, Any]] = []
    if write_outputs:
        # Hash the data artifacts before writing. The manifest and the report are
        # excluded here because they are produced last (and must not be hashed
        # from a previous run's stale copy).
        for key, path in paths.items():
            if key in ("manifest", "report"):
                continue
            if path.exists():
                output_files.append(
                    {
                        "key": key,
                        "path": display_path(path),
                        "sha256": sha256_file(path),
                        "bytes": path.stat().st_size,
                        "rows": counts.get(key),
                    }
                )

    manifest = {
        "schema": SCHEMA_MANIFEST,
        "work_order": WO_ID,
        "generated": GENERATED,
        "staging_directory": str(staging),
        "staging_accessible": True,
        "versa_target_decoded_sha256": VERSA_SHA256,
        "target_population_167": len(ctx["target_population"]),
        "source_inventory": inventory_summary,
        "axis_records": {
            "total_axis_vector_matches": len(axis_records),
            "classification_counts": dict(sorted(class_counts.items())),
            "published_status_counts": dict(sorted(pub_status_counts.items())),
            "axis_only_records": len(axis_only),
            "axis_only_missing_or_partial": len(axis_only_missing),
            "axis_only_out_of_population": len(axis_only_out),
            "axis_only_represented": len(axis_only_represented),
            "incomplete_axis_relationships": len(incomplete_records),
            "shared_axis_qa_rows": len(qa_rows),
            "duplicates_excluded": len(ctx["duplicate_rows"]),
            "duplicate_records": ctx["duplicate_rows"],
            "consumer_target_memberships": sum(
                len(json.loads(r["target_consumer_tables_hex_json"])) for r in axis_records
            ),
            "memberships_in_167_population": sum(
                len(
                    {int(x, 16) for x in json.loads(r["target_consumer_tables_hex_json"])}
                    & ctx["target_population"]
                )
                for r in axis_records
            ),
            "published_target_level_count_sum": sum(
                sum(v.values()) for v in ctx["pub_by_donor"].values()
            ),
        },
        "cohort_aggregates": {
            "source_tsv_sha256": tsv_sha,
            "checkpoints": aggregates["checkpoints"],
            "all_reproduced": checklist["all_cohorts_reproduced"],
        },
        "reconciliation": {
            "groups": len(reconciliation_rows),
            "exact_matches": checklist["reconciliation_exact_matches"],
            "missing_from_published_tsv": checklist["reconciliation_missing"],
            "out_of_target_population": checklist["reconciliation_out_of_population"],
            "mismatches": checklist["reconciliation_mismatches"],
        },
        "related_work_orders": {
            "WO90027": {
                "artifact": "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-03_QA_V1.json",
                "relationship": (
                    "WO90027 corrected the named-cohort aggregates from the published TSV and left "
                    "shared_axes_only at PENDING_ORIGINAL_COMPARE_PROFILE_RECORDS. WO70136 independently "
                    "reproduces the same six checkpoints and resolves that pending item from the original staging JSONs."
                ),
                "shared_axes_only_status_in_WO90027": "PENDING_ORIGINAL_COMPARE_PROFILE_RECORDS",
            }
        },
        "unresolved": [
            "Donor and target calibration-object names/symbols are absent from the binary staging profiles.",
            "Axis/table conversion (COMPU method) is absent from the binary staging profiles; no physical conversion is inferred.",
            "The published 2026-12-02 target-level shared-axis counts cannot be regenerated from a committed generator (no generator is in the repository); this WO reconciles them from the staging axis vectors instead.",
            "1,147 axis records have no consumer target inside the 167-target unmapped population; they are preserved as out-of-population evidence.",
        ],
        "outputs": output_files,
        "validation": checklist,
        "semantic_equivalence_asserted": False,
        "is_target_proof": False,
    }
    if write_outputs:
        # Write the manifest before the human report so the report can quote it.
        write_json(paths["manifest"], manifest)
        write_text(
            paths["report"],
            render_report(manifest, aggregates, ctx, counts),
        )
        # Include the report hash in the final manifest. The manifest does not
        # list a hash of itself (a self-hash cannot match the final bytes).
        manifest["outputs"].append(
            {
                "key": "report",
                "path": display_path(paths["report"]),
                "sha256": sha256_file(paths["report"]),
                "bytes": paths["report"].stat().st_size,
                "rows": None,
            }
        )
        write_json(paths["manifest"], manifest)

    return {
        "paths": {k: str(v) for k, v in paths.items()},
        "counts": counts,
        "manifest": manifest,
        "aggregates": aggregates,
        "checklist": checklist,
    }


def render_report(
    manifest: Dict[str, Any],
    aggregates: Dict[str, Any],
    ctx: Dict[str, Any],
    counts: Dict[str, int],
) -> str:
    ax = manifest["axis_records"]
    lines = [
        f"# WO70136 - Donor Axis-Only and Shared-Axis Reconciliation ({GENERATED})",
        "",
        "**Worker:** 2  ",
        f"**Work order:** {WO_ID}  ",
        "**Status:** BOUNDED COMPLETE (pending publication/readback)  ",
        "**Findings disposition:** RECORD_ONLY (structural axis leads; no target-side semantic claim).",
        "",
        "## 1. Inputs and accessibility",
        "",
        f"- Staging directory `{manifest['staging_directory']}`: readable.",
        f"- Source entries: {manifest['source_inventory']['entries']} "
        f"({manifest['source_inventory']['total_bytes']:,} bytes); "
        f"{manifest['source_inventory']['compare_files']} compare JSONs and "
        f"{manifest['source_inventory']['profile_files']} profile JSONs.",
        f"- Distinct compare donor SHAs: {manifest['source_inventory']['distinct_compare_donor_shas']}.",
        f"- File-level SHA-256 inventory: `{manifest['outputs'][0]['path']}`.",
        "",
        "Original staging files were opened read-only and were not modified.",
        "",
        "## 2. Record reconstruction",
        "",
        f"- Exact axis-vector matches: **{ax['total_axis_vector_matches']}**.",
        f"- Classification: `{compact_json(ax['classification_counts'])}`.",
        f"- Published-status: `{compact_json(ax['published_status_counts'])}`.",
        f"- Consumer-target memberships: {ax['consumer_target_memberships']}; "
        f"{ax['memberships_in_167_population']} target the 167 unmapped population.",
        f"- Axis-only records (no exact table payload pair): **{ax['axis_only_records']}**.",
        f"- Axis-only records missing/partial against the published TSV: **{ax['axis_only_missing_or_partial']}**.",
        f"- Axis-only records outside the 167-target population: {ax['axis_only_out_of_population']}.",
        f"- Incomplete/modified axis relationships from table pairs: {ax['incomplete_axis_relationships']}.",
        f"- Unified shared-axis QA rows: {ax['shared_axis_qa_rows']}.",
        f"- Exact duplicate records excluded: {ax['duplicates_excluded']}.",
        "",
        "Each axis-only row carries donor ROM SHA-256, donor part/FID/CPU, donor table address,",
        "donor axis address/ID/role/count/type/raw values, target VERSA SHA-256, target table,",
        "target axis address/ID/role/count/type/raw values, source compare filename and record index.",
        "Axis role is resolved from the profile's explicit `axis1`/`axis2` table links; unresolved",
        "roles are labelled `unresolved_role` rather than guessed.",
        "",
        "## 3. Reconciliation to the published target-level counts",
        "",
        "The published `shared_axis_count_for_target` column is reproduced exactly when the",
        "staging axis vectors are restricted to consumer targets that already have a TSV row:",
        "the published sum is "
        f"**{ax['published_target_level_count_sum']}** and the recomputed in-population membership sum is "
        f"**{ax['memberships_in_167_population']}** "
        f"(of which {ax['published_target_level_count_sum']} are published and "
        f"{ax['memberships_in_167_population'] - ax['published_target_level_count_sum']} are missing).",
        "",
        f"- Reconciliation groups: {manifest['reconciliation']['groups']}.",
        f"- Exact matches: {manifest['reconciliation']['exact_matches']}.",
        f"- Missing from published TSV: {manifest['reconciliation']['missing_from_published_tsv']}.",
        f"- Out-of-population target addresses: {manifest['reconciliation']['out_of_target_population']}.",
        f"- Value mismatches: {manifest['reconciliation']['mismatches']}.",
        "",
        "The missing rows are the axis-only records the target-level TSV could not carry:",
        "the TSV is keyed by target table and donor table, while the staging comparison also",
        "records axis vectors whose target consumer table had no table-level correspondence.",
        "",
        "WO90027 (`PROFILED_DONOR_VERSA_MATCHES_2026-12-03_QA_V1.json`) corrected the named-cohort",
        "aggregates from the published TSV and explicitly left `shared_axes_only` at",
        "`PENDING_ORIGINAL_COMPARE_PROFILE_RECORDS`. This WO independently reproduces the same",
        "six checkpoints and resolves that pending item from the original staging compare/profile",
        "JSONs; WO90027's artifact is preserved and is not overwritten.",
        "",
        "## 4. Corrected cohort aggregates",
        "",
        "| Cohort | Exact table+axes | Incomplete axes | Distinct targets | Checkpoint |",
        "|---|---:|---:|---:|---|",
    ]
    for cp in aggregates["checkpoints"]:
        lines.append(
            f"| {cp['cohort']} | {cp['computed_exact_table_and_axes']} | "
            f"{cp['computed_exact_table_incomplete_axes']} | {cp['computed_distinct_unmapped_targets']} | "
            f"{cp['status']} |"
        )
    lines += [
        "",
        "All supplied checkpoints are reproduced from the published 2,431-row TSV filtered by",
        "full donor SHA-256. The prior `cohort_evaluation` zeros are a reporting defect, not a",
        "data absence. `2JCSXKDF` is computed from its defined two-member set and is not derived",
        "by summing unrelated cohort rows.",
        "",
        "## 5. Validation",
        "",
        "```",
        "python tools/wo70136_donor_axis_qa.py --staging-dir \"E:\\Nissan Consult\\_staging_profiles\"",
        "python -m unittest tests.test_wo70136_donor_axis_qa -v",
        "```",
        "",
    ]
    for cp in aggregates["checkpoints"]:
        lines.append(
            f"- `{cp['cohort']}`: expected {cp['expected_exact_table_and_axes']}/"
            f"{cp['expected_exact_table_incomplete_axes']}/{cp['expected_distinct_unmapped_targets']}, "
            f"computed {cp['computed_exact_table_and_axes']}/{cp['computed_exact_table_incomplete_axes']}/"
            f"{cp['computed_distinct_unmapped_targets']} -> {cp['status']}."
        )
    lines += [
        "",
        "## 6. Outputs",
        "",
        "| Artifact | Bytes | Rows | SHA-256 |",
        "|---|---:|---:|---|",
    ]
    for out in manifest["outputs"]:
        lines.append(
            f"| `{out['path']}` | {out['bytes']:,} | {'' if out['rows'] is None else out['rows']} | `{out['sha256']}` |"
        )
    lines += [
        "",
        "## 7. Unresolved boundaries",
        "",
    ]
    for item in manifest["unresolved"]:
        lines.append(f"- {item}")
    lines += [
        "",
        "No donor table/axis symbol, COMPU method or target semantic identity is fabricated.",
        "No WO90026 historical artifact was overwritten.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--staging-dir",
        type=Path,
        default=DEFAULT_STAGING,
        help="WO90026 staging directory containing compare_*.json/profile_*.json",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Build in memory and report counts without writing artifacts.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Override the artifact output directory (default: EVIDENCE/NISSAN_ROM_FAMILY_INDEX).",
    )
    args = parser.parse_args(argv)
    try:
        result = run(args.staging_dir, write_outputs=not args.check, output_dir=args.output_dir)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    manifest = result["manifest"]
    print(json.dumps({
        "counts": result["counts"],
        "checkpoints": manifest["cohort_aggregates"]["checkpoints"],
        "validation": manifest["validation"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
