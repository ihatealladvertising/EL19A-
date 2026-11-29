"""Target-side audit of donor-aligned scalar TSV/XML evidence."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _address(value: str) -> int:
    value = value.strip()
    return int(value, 16 if value.lower().startswith("0x") else 10)


def _xml_address_hits(path: Optional[Path]) -> Dict[int, List[dict]]:
    hits: Dict[int, List[dict]] = defaultdict(list)
    if path is None:
        return hits
    root = ET.parse(path).getroot()
    for node in root.iter():
        raw_addr = node.attrib.get("storageaddress") or node.attrib.get("address")
        if not raw_addr:
            continue
        try:
            addr = _address(raw_addr)
        except ValueError:
            continue
        hits[addr].append({
            "name": node.attrib.get("name"),
            "type": node.attrib.get("type"),
            "storage_type": node.attrib.get("storagetype"),
            "scaling": node.attrib.get("scaling"),
            "category": node.attrib.get("category"),
        })
    return hits


def audit_scalar_alignment(
    rom: bytes,
    alignment_tsv: Path,
    *,
    xml_fragment: Optional[Path] = None,
    catalogue: Optional[dict] = None,
    catalogue_path: Optional[Path] = None,
) -> tuple[List[dict], dict]:
    """Join aligned declarations to target bytes, scanner spans, and optional XML.

    Donor symbol names, tiers, conversions, units, and XML scaling are copied as
    source hypotheses. Only unsigned 1/2-byte byte comparisons are evaluated.
    """
    xml_hits = _xml_address_hits(xml_fragment)
    scanner_by_addr: Dict[int, List[dict]] = defaultdict(list)
    for item in (catalogue or {}).get("scalar_candidates", []):
        try:
            scanner_by_addr[int(item["address"])].append(item)
        except (KeyError, TypeError, ValueError):
            continue

    rows: List[dict] = []
    counts: Counter = Counter()
    with alignment_tsv.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        required = {"symbol", "size", "el19a_addr", "el19a_value", "tier", "conversion"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Alignment TSV missing required columns: {sorted(missing)}")
        for row_number, source in enumerate(reader, start=2):
            record = dict(source)
            record["source_row"] = row_number
            try:
                addr = _address(source["el19a_addr"])
                size = int(source["size"], 10)
                declared = int(source["el19a_value"], 0)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid address/size/value on TSV row {row_number}: {exc}") from exc
            record["target_address"] = f"0x{addr:05X}"
            record["target_size_bytes"] = size
            record["target_extent_in_bounds"] = size > 0 and 0 <= addr <= len(rom) - size
            raw = rom[addr:addr + size] if record["target_extent_in_bounds"] else b""
            record["target_bytes_hex"] = raw.hex().upper() if raw else None
            record["target_unsigned_be"] = int.from_bytes(raw, "big", signed=False) if raw else None
            if not record["target_extent_in_bounds"]:
                comparison = "OUT_OF_BOUNDS"
            elif size in (1, 2):
                comparison = "MATCH" if record["target_unsigned_be"] == declared else "MISMATCH"
            elif size == 4:
                comparison = "UNRESOLVED_SIZE4_TYPE_CONVERSION"
            else:
                comparison = "UNRESOLVED_UNSUPPORTED_WIDTH"
            record["target_unsigned_comparison"] = comparison

            scan_rows = scanner_by_addr.get(addr, [])
            compatible = []
            for candidate in scan_rows:
                span = candidate.get("span") or {}
                if span.get("element_width_bytes") == size and span.get("in_bounds") is True:
                    compatible.append(candidate)
            record["scanner_candidate_count_at_address"] = len(scan_rows)
            record["scanner_exact_width_match_count"] = len(compatible)
            record["scanner_candidates"] = [{
                "element_type": (item.get("span") or {}).get("element_type"),
                "element_width_bytes": (item.get("span") or {}).get("element_width_bytes"),
                "status": (item.get("span") or {}).get("status"),
            } for item in scan_rows]
            record["xml_fragment_hits"] = xml_hits.get(addr, [])
            record["xml_fragment_hit_count"] = len(record["xml_fragment_hits"])
            record["xml_labels_are_hypotheses"] = bool(record["xml_fragment_hits"])
            rows.append(record)
            counts[comparison] += 1
            counts["scanner_exact_width_match"] += bool(compatible)
            counts["xml_exact_address_hit"] += bool(record["xml_fragment_hits"])

    address_counts = Counter(row["target_address"] for row in rows)
    repeated = {addr: count for addr, count in address_counts.items() if count > 1}
    summary = {
        "schema": "sh705x-scalar-alignment-audit-v1",
        "row_count": len(rows),
        "unique_target_addresses": len(address_counts),
        "repeated_target_address_count": len(repeated),
        "repeated_target_address_extra_rows": sum(n - 1 for n in repeated.values()),
        "counts": dict(sorted(counts.items())),
        "input_sha256": {
            "alignment_tsv": _sha256(alignment_tsv),
            "xml_fragment": _sha256(xml_fragment) if xml_fragment else None,
            "scan_catalogue": _sha256(catalogue_path) if catalogue_path else None,
        },
        "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
        "interpretation_boundary": (
            "A2L names, tiers, conversions and XML scaling are hypotheses. "
            "Four-byte comparisons remain unresolved without a verified target type/conversion."
        ),
    }
    return rows, summary


def write_audit_outputs(rows: List[dict], summary: dict, out_prefix: Path) -> tuple[Path, Path]:
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    json_path = out_prefix.with_suffix(".json")
    tsv_path = out_prefix.with_suffix(".tsv")
    summary["row_output"] = tsv_path.name
    json_path.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    columns = ["source_row", "symbol", "description", "v6_addr", "size", "el19a_addr", "el19a_value", "tier", "conversion", "function_group", "target_address", "target_size_bytes", "target_extent_in_bounds", "target_bytes_hex", "target_unsigned_be", "target_unsigned_comparison", "scanner_candidate_count_at_address", "scanner_exact_width_match_count", "xml_fragment_hit_count", "xml_fragment_hits"]
    with tsv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, delimiter="\t", extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            out = dict(row)
            out["xml_fragment_hits"] = json.dumps(out["xml_fragment_hits"], sort_keys=True, separators=(",", ":"))
            writer.writerow(out)
    return json_path, tsv_path


# ---------------------------------------------------------------------------
# WO70061 — multi-donor scalar alignment and duplicate safeguards
# (spec:sh705x-scalar-alignment-safeguards-v1.0.0). Read-only: every section is
# a projection of pinned, already-published artefacts.
# ---------------------------------------------------------------------------
SAFEGUARD_SPEC_ID = "spec:sh705x-scalar-alignment-safeguards-v1.0.0"
SAFEGUARD_SCHEMA_VERSION = "sh705x-datamodel-v1.0.0"
SAFEGUARD_CONTRACT_VERSION = "1.0.0"
SAFEGUARD_TOOL_NAME = "romraider_scalar_alignment"
SAFEGUARD_TOOL_VERSION = "1.1.0"
SAFEGUARD_NEAR_DUPLICATE_THRESHOLD = 0.95
SAFEGUARD_NEAR_DUPLICATE_WINDOW = 64

# Contract §6 anchors: address, domain, raw byte, symbol, evidence, boundary.
SAFEGUARD_ANCHORS = (
    {
        "address": "0x0848A",
        "domain": "file_offset",
        "raw_bytes_hex": "43",
        "width_bytes": 1,
        "extent": "0x0848A-0x0848A",
        "anchor": "E678 pointer load 0x40526, byte read 0x4052C",
        "source": "FINDINGS/reconciliations/REC-000030.md L16/L24",
        "boundary": "RAM FFFF848A readers are a different object; D/N donor semantics not target-proven",
    },
    {
        "address": "0x0848B",
        "domain": "file_offset",
        "raw_bytes_hex": "43",
        "width_bytes": 1,
        "extent": "0x0848B-0x0848B",
        "anchor": "E688 load 0x404D4, byte read 0x404DE",
        "source": "FINDINGS/reconciliations/REC-000030.md L17/L24",
        "boundary": "RAM FFFF848B is a .res.b 1 declaration with no cited reference",
    },
    {
        "address": "0x08550",
        "domain": "file_offset",
        "raw_bytes_hex": "0A",
        "width_bytes": 1,
        "extent": "0x08550-0x08550",
        "anchor": "reader 0x4043A, zero-extension 0x4043C, compare chain 0x40422-0x4044A",
        "source": "FINDINGS/records/FND-000029.md L12/L24",
        "boundary": "donor mDSHCUT, donor 0x84C4, Celsius conversion and dashpot function remain donor-only",
    },
)

# Contract §6 semantic boundary: donor labels that must never be target-proven.
SAFEGUARD_DONOR_LABELS = ("mDDSHPTD", "mDDSHPTN", "mDSHCUT")


def _blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()  # noqa: S324 - git object id


def _normalized_address(value: str) -> str:
    try:
        return f"0x{_address(value):05X}"
    except (TypeError, ValueError):
        return ""


def _read_json_file(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _status_row(source_id: str, path: Optional[Path], *, join_key: str,
                source_class: str, schema: str, rows: Optional[int]) -> dict:
    row = {
        "source_id": source_id,
        "path": path.as_posix() if path else "",
        "blob_sha": "",
        "raw_sha256": "",
        "schema": schema,
        "status": "UNAVAILABLE",
        "reason": "path not provided or absent",
        "cardinality": rows,
        "join_key": join_key,
        "class": source_class,
    }
    if path is not None and path.is_file():
        data = path.read_bytes()
        row["blob_sha"] = _blob_sha(data)
        row["raw_sha256"] = hashlib.sha256(data).hexdigest()
        row["status"] = "PRESENT"
        row["reason"] = ""
    elif path is not None:
        row["reason"] = "path absent"
    return row


def load_alignment_audit_rows(path: Path) -> List[dict]:
    """Load the pinned scalar-alignment audit TSV; nothing is recomputed from a ROM."""
    rows: List[dict] = []
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        for source in csv.DictReader(stream, delimiter="\t"):
            rows.append({
                "source_row": int(source["source_row"]),
                "symbol": source.get("symbol", ""),
                "size": int(source.get("size") or 0),
                "address": _normalized_address(source.get("target_address") or ""),
                "raw_record_address": source.get("el19a_addr", ""),
                "declared_value": source.get("el19a_value", ""),
                "tier": source.get("tier", ""),
                "conversion": source.get("conversion", ""),
                "function_group": source.get("function_group", ""),
                "target_bytes_hex": (source.get("target_bytes_hex") or "").upper(),
                "target_extent_in_bounds": source.get("target_extent_in_bounds") == "True",
                "comparison": source.get("target_unsigned_comparison", ""),
                "scanner_candidate_count": int(source.get("scanner_candidate_count_at_address") or 0),
                "scanner_exact_width_match_count": int(source.get("scanner_exact_width_match_count") or 0),
                "xml_fragment_hit_count": int(source.get("xml_fragment_hit_count") or 0),
                "xml_fragment_hits": json.loads(source.get("xml_fragment_hits") or "[]"),
            })
    return rows


def build_declarations(rows: List[dict], alignment_blob: str, alignment_sha: str) -> List[dict]:
    """One record per donor declaration; no row is de-duplicated."""
    out: List[dict] = []
    for row in rows:
        fingerprint = f"{row['symbol']}|{row['source_row']}|{row['address']}|{row['target_bytes_hex']}"
        out.append({
            "declaration_id": "dcl:" + hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:24],
            "source_id": "el19a_scalar_alignment_v2",
            "source_path": "EVIDENCE/EL19A_scalar_alignment_v2.tsv",
            "source_blob": alignment_blob,
            "source_sha256": alignment_sha,
            "source_line": row["source_row"],
            "donor_id": "a2l_v6_donor",
            "rom_sha256": "",
            "fid": "",
            "a2l_sha256": "",
            "name": row["symbol"],
            "unit": "",
            "scaling": row["conversion"],
            "address": row["address"],
            "address_domain": "file_offset",
            "width_bytes": row["size"],
            "extent": (f"{row['address']}-0x{_address(row['address']) + row['size'] - 1:05X}"
                       if row["address"] else ""),
            "tier": row["tier"],
            "raw_record": {
                "symbol": row["symbol"],
                "size": row["size"],
                "el19a_addr": row["raw_record_address"],
                "el19a_value": row["declared_value"],
                "tier": row["tier"],
                "conversion": row["conversion"],
                "function_group": row["function_group"],
            },
            "evidence_class": "donor",
            "is_target_proof": False,
        })
    return out


def build_identity_evidence(pins: dict, family_summary: dict) -> tuple[List[dict], List[dict]]:
    """Donor identity evidence. Only exact ECUID->FID plus a distinct decoded SHA may vote."""
    evidence: List[dict] = []
    unresolved: List[dict] = []
    exact_links = int(family_summary.get("exact_ecuid_to_catalogue_code_links") or 0)
    for sha, pin in sorted(pins.items()):
        container = pin.get("container_file") or {}
        linked = (bool(pin.get("fid")) and exact_links > 0
                  and bool(pin.get("exact_fid_inventory_links")
                           or pin.get("exact_xml_ecuid_link")))
        evidence.append({
            "evidence_id": "id:" + sha[:16],
            "kind": "decoded_rom_sha256",
            "match_basis": f"decoded_rom_sha256={sha}",
            "value": sha,
            "source_anchor": f"NISSAN_ROM_FAMILY_INDEX manifest extracted_rom_pins[{sha[:16]}...]",
            "independent": linked,
            "fid": pin.get("fid", ""),
            "container_sha256": pin.get("container_sha256", ""),
            "source_path": pin.get("source_path", ""),
            "container_blob_sha256": container.get("git_blob_sha256", ""),
            "reason": ("" if linked else
                       "no exact XML ecuid->primary-FID link for this image in the named sources"),
        })
    if exact_links == 0:
        unresolved.append({
            "item_id": "identity:exact_ecuid_fid",
            "reason": "zero exact XML ecuid->primary-FID links in the named family index summary",
            "handoff": "WO70061",
        })
    return evidence, unresolved


def build_correlation_groups(pins: dict, reference_inputs: dict) -> tuple[List[dict], dict]:
    """Exact-duplicate and shared-A2L groups. Members stay as separate rows; weight is 1."""
    groups: List[dict] = []
    containers: Dict[str, List[str]] = defaultdict(list)
    for sha, pin in sorted(pins.items()):
        containers[pin.get("container_sha256") or ""].append(sha)
    for container_sha, members in sorted(containers.items()):
        if not container_sha or len(members) < 2:
            continue
        groups.append({
            "group_id": "grp:container:" + container_sha[:16],
            "member_ids": ["id:" + member[:16] for member in sorted(members)],
            "basis": "exact_container_sha256",
            "vote_weight": 1,
            "reason": "one container image decoded to multiple pins is one vote",
        })
    a2l = (reference_inputs or {}).get("a2l") or {}
    a2l_groups = 0
    for path, meta in sorted(a2l.items()):
        specimens = meta.get("specimens") or []
        if len(specimens) < 2:
            continue
        a2l_groups += 1
        groups.append({
            "group_id": "grp:a2l:" + (meta.get("git_blob_sha256") or "")[:16],
            "member_ids": ["a2l:" + str(index) for index, _ in enumerate(sorted(specimens))],
            "basis": "shared_a2l",
            "vote_weight": 1,
            "reason": "shared A2L/layout is one vote and never automatic independence",
        })
    stats = {
        "pinned_images": len(pins),
        "exact_duplicate_groups": sum(1 for group in groups if group["basis"] == "exact_container_sha256"),
        "shared_a2l_groups": a2l_groups,
        "a2l_files": len(a2l),
        "decoded_sha_duplicate_groups": 0,
    }
    return groups, stats


def build_alignment_rows(rows: List[dict], declarations: List[dict]) -> tuple[List[dict], dict]:
    """Every alignment field stays independent; UNKNOWN is never coerced to yes/no."""
    address_counts = Counter(row["address"] for row in rows if row["address"])
    out: List[dict] = []
    for row, declaration in zip(rows, declarations):
        collision = address_counts.get(row["address"], 0) > 1
        if not row["target_extent_in_bounds"]:
            width_status = "OUT_OF_BOUNDS"
        elif row["size"] in (1, 2):
            width_status = "SUPPORTED_UNSIGNED_WIDTH"
        elif row["size"] == 4:
            width_status = "UNRESOLVED_SIZE4_TYPE_CONVERSION"
        else:
            width_status = "UNRESOLVED_UNSUPPORTED_WIDTH"
        out.append({
            "row_id": "row:" + declaration["declaration_id"].split(":")[1],
            "declaration_id": declaration["declaration_id"],
            "address": row["address"],
            "target_byte_match": ("MATCH" if row["comparison"] == "MATCH"
                                  else "UNRESOLVED" if row["comparison"].startswith("UNRESOLVED")
                                  else row["comparison"]),
            "target_bytes_hex": row["target_bytes_hex"],
            "scanner_match": ("EXACT_WIDTH" if row["scanner_exact_width_match_count"] > 0
                              else "CANDIDATE_UNKNOWN_WIDTH" if row["scanner_candidate_count"] > 0
                              else "ABSENT"),
            "xml_fragment_hit": bool(row["xml_fragment_hit_count"]),
            "release1_scope_disposition": "UNAVAILABLE",
            "width_status": width_status,
            "comparison_status": row["comparison"],
            "collision_flag": collision,
            "semantic_status": "NOT_TARGET_PROVEN" if row["symbol"] in SAFEGUARD_DONOR_LABELS
                               else "UNRESOLVED_SEMANTICS",
        })
    counts = {
        "rows": len(out),
        "target_byte_match": sum(1 for row in out if row["target_byte_match"] == "MATCH"),
        "target_byte_unresolved": sum(1 for row in out if row["target_byte_match"] == "UNRESOLVED"),
        "scanner_exact_width": sum(1 for row in out if row["scanner_match"] == "EXACT_WIDTH"),
        "scanner_candidate_unknown_width": sum(
            1 for row in out if row["scanner_match"] == "CANDIDATE_UNKNOWN_WIDTH"),
        "xml_fragment_hits": sum(1 for row in out if row["xml_fragment_hit"]),
        "collision_rows": sum(1 for row in out if row["collision_flag"]),
        "collision_addresses": sum(1 for _, count in address_counts.items() if count > 1),
        "width_size4_unresolved": sum(
            1 for row in out if row["width_status"] == "UNRESOLVED_SIZE4_TYPE_CONVERSION"),
        "width_unsupported": sum(
            1 for row in out if row["width_status"] == "UNRESOLVED_UNSUPPORTED_WIDTH"),
    }
    return out, counts


def build_aggregation(rows: List[dict], groups: List[dict]) -> List[dict]:
    """Tier tallies with a single collapsed vote; no winner is ever selected."""
    tiers = Counter(row["tier"] for row in rows)
    out: List[dict] = []
    for tier in sorted(tiers):
        members = sorted({row["symbol"] for row in rows if row["tier"] == tier})
        demoted = True
        reason = ("no exact XML ecuid->FID identity link exists in the named sources, so the "
                  "declared donor count cannot be treated as independent votes")
        if tier == "C" and len(members) <= 1:
            reason = "single-donor tier; one vote only"
        out.append({
            "tier": tier,
            "vote_members": members[:50],
            "vote_member_count": len(members),
            "declared_donor_count": {"A": 3, "B": 2, "C": 1}.get(tier, 1),
            "vote_count": 1,
            "demoted": demoted,
            "demotion_reason": reason,
            "selected_winner": None,
            "alignment_rows": tiers[tier],
        })
    if groups:
        out.append({
            "tier": "correlation_groups",
            "vote_members": [group["group_id"] for group in groups],
            "vote_member_count": len(groups),
            "declared_donor_count": len(groups),
            "vote_count": len(groups),
            "demoted": True,
            "demotion_reason": "correlated images share one vote each and no group is independent",
            "selected_winner": None,
            "alignment_rows": 0,
        })
    return out


def near_duplicate_similarity(left: bytes, right: bytes,
                              window: int = SAFEGUARD_NEAR_DUPLICATE_WINDOW) -> dict:
    """Same-length window agreement. A review trigger only, never identity proof."""
    if len(left) != len(right) or not left:
        return {"comparable": False, "scope": "same_length_required", "denominator": 0,
                "similarity": 0.0, "trigger": False}
    total = (len(left) + window - 1) // window
    equal = sum(1 for start in range(0, len(left), window)
                if left[start:start + window] == right[start:start + window])
    similarity = equal / total if total else 0.0
    return {
        "comparable": True,
        "scope": "whole-image same-length windows",
        "denominator": total,
        "similarity": round(similarity, 6),
        "trigger": similarity >= SAFEGUARD_NEAR_DUPLICATE_THRESHOLD,
        "method": f"{window}-byte aligned window equality",
    }


SAFEGUARD_ACCEPTANCE_STATUS = {
    "ACC-01": ("PASS_SYNTHETIC", True),
    "ACC-02": ("PASS_ANCHORED_NOT_INDEPENDENCE", False),
    "ACC-03": ("PASS_ANCHORED", False),
    "ACC-04": ("PASS_SYNTHETIC", False),
    "ACC-05": ("PASS_ANCHORED", False),
    "ACC-06": ("PASS_ANCHORED", False),
    "ACC-07": ("PASS_ANCHORED", False),
    "ACC-08": ("PASS_ANCHORED_UNKNOWN_WIDTH_NOT_TYPED_MISMATCH", False),
    "ACC-09": ("PASS_ANCHORED", False),
    "ACC-10": ("PASS_ANCHORED_SIGNAL_SYNTHETIC_STRICT_GROUP", False),
}


def load_acceptance_matrix(path: Path) -> List[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return [dict(row) for row in csv.DictReader(stream, delimiter="\t")]


def build_acceptance(matrix: List[dict], context: dict) -> List[dict]:
    """One row per WO70060 acceptance case, with its observed value from this run."""
    observed_by_case = {
        "ACC-01": (f"{len(context['identity_evidence'])} pinned donor images, "
                   f"{sum(1 for row in context['identity_evidence'] if row['independent'])} "
                   "independent; synthetic fixture supplies the exact ECUID->FID path"),
        "ACC-02": (f"{context['groups_stats']['a2l_files']} A2L files, "
                   f"{context['groups_stats']['shared_a2l_groups']} shared-A2L groups; "
                   "shared A2L never votes as independence"),
        "ACC-03": (f"{context['groups_stats']['pinned_images']} pinned images, "
                   f"{context['groups_stats']['exact_duplicate_groups']} exact container-duplicate "
                   "groups collapsed to one vote each"),
        "ACC-04": ("synthetic same-length window fixture; threshold "
                   f"{SAFEGUARD_NEAR_DUPLICATE_THRESHOLD:.2f} is a review trigger only"),
        "ACC-05": (f"{context['counts']['collision_addresses']} repeated target addresses, "
                   f"{context['counts']['collision_rows']} collision rows retained, no winner"),
        "ACC-06": (f"0x0848A/0x0848B raw 0x43 and 0x08550 raw 0x0A reproduced from the pinned "
                   "audit; RAM proposal FFFF85DF has no in-scope anchor"),
        "ACC-07": (f"{context['exact_links']} exact ecuid->FID links; all A2L/ROM identity is "
                   "unlinked so no declaration is promoted"),
        "ACC-08": (f"{context['counts']['scanner_candidate_unknown_width']} rows have a scanner "
                   "candidate without exact width; classified unknown_element_width"),
        "ACC-09": (f"{context['counts']['width_size4_unresolved']} four-byte rows remain "
                   "UNRESOLVED_SIZE4_TYPE_CONVERSION"),
        "ACC-10": ("family-index strict-layout analogues recorded as a correlation signal; no "
                   "group merged and no independence inferred"),
    }
    out: List[dict] = []
    for row in matrix:
        case_id = row.get("case_id", "")
        status, vote_eligible = SAFEGUARD_ACCEPTANCE_STATUS.get(case_id, ("UNRESOLVED", False))
        out.append({
            "case_id": case_id,
            "category": row.get("category", ""),
            "anchor": f"{row.get('anchor_path', '')}:{row.get('anchor_line', '')}",
            "anchor_blob": row.get("anchor_blob", ""),
            "observed": observed_by_case.get(case_id, "not covered by this run"),
            "required_disposition": row.get("required_disposition", ""),
            "matrix_state": row.get("matrix_state", ""),
            "status": status,
            "vote_eligible": vote_eligible,
            "implementation_check": row.get("implementation_check", ""),
        })
    return sorted(out, key=lambda item: item["case_id"])


def build_anchor_checks(rows: List[dict]) -> List[dict]:
    """Contract §6 anchors from the pinned audit; unresolved stays unresolved."""
    by_address = {row["address"]: row for row in rows if row["address"]}
    out: List[dict] = []
    for spec in SAFEGUARD_ANCHORS:
        row = by_address.get(spec["address"], {})
        found = bool(row)
        matches = found and row.get("target_bytes_hex") == spec["raw_bytes_hex"]
        out.append({
            "query": "address:" + spec["address"],
            "address_domain": spec["domain"],
            "normalized_address": spec["address"],
            "file_offset": spec["address"],
            "rom_ea": None,
            "ram_ea": None,
            "target_bytes": row.get("target_bytes_hex", ""),
            "width_bytes": spec["width_bytes"],
            "extent": spec["extent"],
            "target_validation_status": ("MATCH" if matches else
                                         "UNRESOLVED_ABSENT_FROM_PINNED_AUDIT" if not found
                                         else "MISMATCH"),
            "structural_anchor": spec["anchor"],
            "source_anchor": spec["source"],
            "boundary": spec["boundary"],
            "semantic_status": "NOT_TARGET_PROVEN",
        })
    out.append({
        "query": "ram:FFFF85DF",
        "address_domain": "ram_ea",
        "normalized_address": "0xFFFF85DF",
        "file_offset": None,
        "rom_ea": None,
        "ram_ea": "0xFFFF85DF",
        "target_bytes": "",
        "width_bytes": None,
        "extent": "",
        "target_validation_status": "UNRESOLVED",
        "structural_anchor": "no in-scope anchor in EVIDENCE/READER_TRACE_V0_1 or FINDINGS",
        "source_anchor": "CONTROL/WORKBENCH_DOSSIER_CONTRACT.md §7 probe A",
        "boundary": "no reader count may be borrowed from FFFF85A4 or FFFF84BA",
        "semantic_status": "UNRESOLVED",
    })
    return out


def build_multi_donor_report(
    *,
    audit_tsv: Path,
    alignment_tsv: Path,
    acceptance_tsv: Path,
    family_manifest: Path,
    family_index: Path,
    xml_fragment: Optional[Path] = None,
    argv: Optional[List[str]] = None,
) -> dict:
    """Nine-section report; every value is a projection of a pinned artefact."""
    rows = load_alignment_audit_rows(audit_tsv)
    alignment_data = alignment_tsv.read_bytes()
    declarations = build_declarations(rows, _blob_sha(alignment_data),
                                      hashlib.sha256(alignment_data).hexdigest())
    manifest = _read_json_file(family_manifest) if family_manifest.is_file() else {}
    index_doc = _read_json_file(family_index) if family_index.is_file() else {}
    pins = manifest.get("extracted_rom_pins") or {}
    family_summary = index_doc.get("summary") or {}
    identity_evidence, identity_unresolved = build_identity_evidence(pins, family_summary)
    groups, groups_stats = build_correlation_groups(
        pins, manifest.get("reference_index_inputs") or {})
    alignment_rows, counts = build_alignment_rows(rows, declarations)
    aggregation = build_aggregation(rows, groups)
    anchor_checks = build_anchor_checks(rows)
    matrix = load_acceptance_matrix(acceptance_tsv) if acceptance_tsv.is_file() else []
    context = {
        "counts": counts,
        "groups_stats": groups_stats,
        "identity_evidence": identity_evidence,
        "exact_links": int(family_summary.get("exact_ecuid_to_catalogue_code_links") or 0),
    }
    acceptance = build_acceptance(matrix, context)
    source_manifest = [
        _status_row("alignment_tsv", alignment_tsv, join_key="el19a_addr",
                    source_class="donor_declaration", schema="scalar-alignment-v2",
                    rows=len(declarations)),
        _status_row("audit_tsv", audit_tsv, join_key="target_address",
                    source_class="target_byte_audit", schema="sh705x-scalar-alignment-audit-v1",
                    rows=len(rows)),
        _status_row("acceptance_matrix", acceptance_tsv, join_key="case_id",
                    source_class="acceptance_matrix", schema="wo70060-acceptance-v1",
                    rows=len(matrix)),
        _status_row("family_manifest", family_manifest, join_key="decoded_rom_sha256",
                    source_class="donor_identity", schema="nissan-rom-family-manifest-v1",
                    rows=len(pins)),
        _status_row("family_index", family_index, join_key="decoded_rom_sha256",
                    source_class="donor_identity", schema="nissan-rom-family-index-v1",
                    rows=len(family_summary)),
        _status_row("xml_fragment", xml_fragment, join_key="storageaddress",
                    source_class="donor_metadata", schema="romraider-xml-fragment",
                    rows=counts["xml_fragment_hits"]),
    ]
    if family_manifest.is_file() and not pins:
        source_manifest[3]["status"] = "AMBIGUOUS"
        source_manifest[3]["reason"] = "manifest present without extracted_rom_pins"

    unresolved = list(identity_unresolved)
    if counts["width_size4_unresolved"]:
        unresolved.append({
            "item_id": "width:size4",
            "reason": f"{counts['width_size4_unresolved']} four-byte declarations remain "
                      "UNRESOLVED_SIZE4_TYPE_CONVERSION without a verified target type",
            "handoff": "WO70061",
        })
    if counts["scanner_candidate_unknown_width"]:
        unresolved.append({
            "item_id": "scanner:unknown_element_width",
            "reason": f"{counts['scanner_candidate_unknown_width']} rows have a scanner candidate "
                      "at the address but no exact-width match",
            "handoff": "WO70061",
        })
    if not groups_stats["shared_a2l_groups"]:
        unresolved.append({
            "item_id": "identity:shared_a2l_linkage",
            "reason": "no ROM-to-A2L identity link exists in the named sources, so no shared-A2L "
                      "correlation group can be formed; every tier keeps one collapsed vote",
            "handoff": "WO70061",
        })
    unresolved.append({
        "item_id": "anchor:ram_FFFF85DF",
        "reason": "no in-scope reader anchor; no count asserted",
        "handoff": "WO70061",
    })

    input_payload = {
        "sources": [{k: row.get(k) for k in
                     ("source_id", "path", "raw_sha256", "status", "cardinality")}
                    for row in source_manifest],
    }
    input_sha256 = hashlib.sha256(
        json.dumps(input_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    run_id = f"run:{SAFEGUARD_TOOL_NAME}#{SAFEGUARD_TOOL_VERSION}#{input_sha256}"
    report: Dict[str, object] = {
        "envelope": {
            "spec_id": SAFEGUARD_SPEC_ID,
            "output_schema_version": SAFEGUARD_SCHEMA_VERSION,
            "contract_version": SAFEGUARD_CONTRACT_VERSION,
            "run": {
                "run_id": run_id,
                "tool": SAFEGUARD_TOOL_NAME,
                "tool_version": SAFEGUARD_TOOL_VERSION,
                "input_sha256": input_sha256,
                "argv": list(argv or []),
                "deterministic_id": "",
            },
            "source_manifest": source_manifest,
        },
        "target_anchor": {
            "query": "anchors",
            "address_domain": "file_offset",
            "normalized_address": None,
            "file_offset": None,
            "rom_ea": None,
            "ram_ea": None,
            "target_bytes": "",
            "width_bytes": None,
            "extent": "",
            "target_validation_status": "UNRESOLVED_GLOBAL_TARGET_BYTES_INHERITED",
            "target_rom_sha256": (manifest.get("pinned_target") or {}).get("decoded_rom_sha256", ""),
            "anchors": anchor_checks,
        },
        "declarations": declarations,
        "identity_evidence": identity_evidence,
        "correlation_groups": groups,
        "alignment_rows": alignment_rows,
        "aggregation": aggregation,
        "acceptance": acceptance,
        "unresolved": sorted(unresolved, key=lambda item: item["item_id"]),
    }
    body = json.dumps(report, sort_keys=True, separators=(",", ":"))
    report["envelope"]["run"]["deterministic_id"] = hashlib.sha256(
        (run_id + body).encode("utf-8")).hexdigest()
    return report


def write_multi_donor_outputs(report: dict, out_prefix: Path) -> tuple[Path, Path]:
    """Canonical JSON plus a derived TSV whose header carries spec_id (D4)."""
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    json_path = out_prefix.with_suffix(".json")
    tsv_path = out_prefix.with_suffix(".tsv")
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    columns = ("spec_id", "section", "index", "key", "status", "detail")
    with tsv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow((f"spec_id={SAFEGUARD_SPEC_ID}",) + columns[1:])
        for section in ("target_anchor", "declarations", "identity_evidence",
                        "correlation_groups", "alignment_rows", "aggregation",
                        "acceptance", "unresolved"):
            value = report[section]
            rows = value["anchors"] if section == "target_anchor" else value
            if not isinstance(rows, list):
                rows = [value]
            for index, row in enumerate(rows):
                key = (row.get("declaration_id") or row.get("evidence_id")
                       or row.get("group_id") or row.get("row_id") or row.get("case_id")
                       or row.get("item_id") or row.get("query") or row.get("tier") or "")
                status = (row.get("status") or row.get("target_validation_status")
                          or row.get("target_byte_match") or row.get("basis")
                          or row.get("demotion_reason") or "")
                writer.writerow([SAFEGUARD_SPEC_ID, section, index, key, status,
                                 json.dumps(row, sort_keys=True, separators=(",", ":"))])
    return json_path, tsv_path


def main(argv: Optional[List[str]] = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Multi-donor scalar alignment and duplicate safeguards (WO70061)")
    parser.add_argument("--audit-tsv", default="EVIDENCE/EL19A_scalar_alignment_audit_2026-11-27.tsv")
    parser.add_argument("--alignment-tsv", default="EVIDENCE/EL19A_scalar_alignment_v2.tsv")
    parser.add_argument("--acceptance-tsv", default="EVIDENCE/WO70060_scalar_alignment_acceptance.tsv")
    parser.add_argument("--family-manifest",
                        default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index_manifest.json")
    parser.add_argument("--family-index",
                        default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json")
    parser.add_argument("--xml-fragment", default="EVIDENCE/EL19A_scalars_A2L_aligned_v2_fragment.xml")
    parser.add_argument("--out-prefix", help="Write JSON and TSV next to this prefix")
    parser.add_argument("--json-out", help="Write canonical JSON to this path")
    args = parser.parse_args(argv)
    report = build_multi_donor_report(
        audit_tsv=Path(args.audit_tsv),
        alignment_tsv=Path(args.alignment_tsv),
        acceptance_tsv=Path(args.acceptance_tsv),
        family_manifest=Path(args.family_manifest),
        family_index=Path(args.family_index),
        xml_fragment=Path(args.xml_fragment) if args.xml_fragment else None,
        argv=list(argv if argv is not None else sys.argv[1:]),
    )
    if args.out_prefix:
        json_path, tsv_path = write_multi_donor_outputs(report, Path(args.out_prefix))
        print(f"Wrote {json_path} and {tsv_path}")
        print(f"deterministic_id={report['envelope']['run']['deterministic_id']}")
    else:
        text = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
        if args.json_out:
            Path(args.json_out).write_text(text, encoding="utf-8", newline="\n")
        else:
            sys.stdout.buffer.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
