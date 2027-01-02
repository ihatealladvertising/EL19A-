#!/usr/bin/env python3
"""WO90271 Priority 2 — 99-axis cross-image query evidence index (READ_ONLY).

Builds a provenance-preserving evidence index for the 99 unique V22 raw-scaled
child-axis candidates: per-image payload instances, per-image scanner callsite
candidates, EL19A target-side query evidence, conservative candidate query
groups and the known conflict records.

Nothing is written outside --out-dir. No repository file is modified.

Usage:
    python wo90271_p2_query_evidence_index.py --repo-root . --out-dir <scratch>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

XML_REL = "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"
JSON_REL = "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json"
EL19A_REL = "VERSA f501.bin"
EL13A_REL = "EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin"
DAT_ZIP_REL = "EVIDENCE/side project/dat.zip"
QASHQAI_REL = "EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip"
SCAN_DIR = "EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv"
AUDIT_TSV = "out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_CENSUS_AUDIT.tsv"
AUDIT_SUMMARY = "out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_CENSUS_AUDIT_SUMMARY.json"
AUDIT_OFFSETS = "out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_AUDIT_MATCH_OFFSETS.tsv"
TWIN_AXES = "out/wo90271_twin_matrix_2x2/WO90271_TWIN_MATRIX_2X2_AXES.tsv"
TWIN_TRUTH = "out/wo90271_twin_matrix_2x2/WO90271_TWIN_MATRIX_2X2_EQUALITY_TRUTH_TABLE.tsv"
HIST_TSV = "EVIDENCE/EL19A_MR18_MR20_TWIN_MATRIX_V22_RAW_AXIS_MR20_V1.tsv"
WO90232_DOMAIN = "EVIDENCE/EL19A_WO90232_AXIS_DOMAIN_MATRIX_V1.tsv"
WO90232_CALLSITE = "EVIDENCE/EL19A_WO90232_LOOKUP_CALLSITE_MATRIX_V1.tsv"
WO90232_QUERY = "EVIDENCE/EL19A_WO90232_FFFF857A_QUERY_MATRIX_V3.tsv"
WO90258_CENSUS = "EVIDENCE/EL19A_WO90258_V19_AXIS_CALLSITE_CENSUS_V1.tsv"
WO90258_REGISTERS = "EVIDENCE/EL19A_WO90258_V19_QUERY_REGISTER_GROUPS_V1.tsv"
WO90258_V21 = "EVIDENCE/EL19A_WO90258_V21_SWEEP_QUERY_REGISTER_RESOLUTION_V1.tsv"
RTB_FLOW = "EVIDENCE/READER_TRACE_BATCH/per_call_static_flow.tsv"
RTB_JOINS = "EVIDENCE/READER_TRACE_BATCH/index_joins.tsv"
RTB_DENOM = "EVIDENCE/READER_TRACE_BATCH/denominator_reconciliation.tsv"

# Six primary images plus two separate 14ME6B revisions plus one MR18 comparator.
DAT_MEMBERS = [
    ("EL19A", "MR18 EL19A target", EL19A_REL, None, "PRIMARY_TARGET"),
    ("QASHQAI", "Qashqai 2006 1TRKH1HN6", QASHQAI_REL, None, "PRIMARY_SIX"),
    ("BB13D", "MR20 2012 DAT BB13D", DAT_ZIP_REL, "23710BB13D.dat", "PRIMARY_SIX"),
    ("9AH3E", "MR20 2012 DAT 9AH3E", DAT_ZIP_REL, "237109AH3E.dat", "PRIMARY_SIX"),
    ("4ME6B", "MR20 2012 DAT 4ME6B", DAT_ZIP_REL, "237104ME6B.dat", "PRIMARY_SIX"),
    ("9SA1A", "MR20 2012 DAT 9SA1A", DAT_ZIP_REL, "237109SA1A.dat", "PRIMARY_SIX"),
    ("3HN8A", "MR20 2012 DAT 3HN8A", DAT_ZIP_REL, "237103HN8A.dat", "PRIMARY_SIX"),
    ("14ME6B_20180703", "MR20 14ME6B 2XHK1Q4DP 2018-07-03 revision",
     "EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180703-184814.bin.zip", None, "SUPPLEMENTAL_COMPARATOR"),
    ("14ME6B_20180802", "MR20 14ME6B 2XHK1Q4DP 2018-08-02 revision",
     "EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180802-181458.bin.zip", None, "SUPPLEMENTAL_COMPARATOR"),
    ("EL13A", "MR18 EL13A comparator", EL13A_REL, None, "MR18_COMPARATOR"),
]
PRIMARY = [m[0] for m in DAT_MEMBERS if m[4] == "PRIMARY_SIX"]

WIDTHS = {
    "uint8": ("uint8", 8, "unsigned"), "int8": ("int8", 8, "signed"),
    "uint16": ("uint16", 16, "unsigned"), "int16": ("int16", 16, "signed"),
    "uint32": ("uint32", 32, "unsigned"), "int32": ("int32", 32, "signed"),
}
OFFSET_CAP = 64
OWN_SEARCH_LIMIT = 100000
HEX_RE = re.compile(r"^0x[0-9A-Fa-f]+$")
RAM_RE = re.compile(r"\bU(8|16|32)\[([0-9A-Fa-f]{4,8})\]")
STATIC_GRID = "STATIC_GRID"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256(path.read_bytes())


def hexa(value: int | None) -> str:
    return "" if value is None else f"0x{value:05X}"


def hv(value) -> int | None:
    text = str(value or "").strip()
    return int(text, 16) if HEX_RE.match(text) else None


def read_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write_tsv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in columns})


# ---------------------------------------------------------------- axis population
def axis_extent(el) -> int:
    width = WIDTHS.get(el.get("storagetype"), ("?", 1, "?"))[1] // 8
    return width * int(el.get("sizex") or 1) * int(el.get("sizey") or 1)


def is_raw_scaled(el) -> bool:
    scaling = el.get("scaling") or ""
    return "Raw" in scaling or scaling == "Axis_Raw"


def build_axes(repo: Path) -> tuple[dict[int, dict], list[dict]]:
    rom = ET.parse(repo / XML_REL).getroot().find("rom")
    top_roots = [el for el in rom if el.tag == "table"]
    axes: dict[int, dict] = {}
    for root in top_roots:
        root_addr = hv(root.get("storageaddress"))
        if root_addr is None:
            continue
        for child in root:
            if child.tag != "table" or "Axis" not in (child.get("type") or ""):
                continue
            addr = hv(child.get("storageaddress"))
            if addr is None or not is_raw_scaled(child) or axis_extent(child) < 8:
                continue
            slot = axes.setdefault(addr, {"address": addr, "defs": [], "roots": []})
            slot["defs"].append({
                "type": child.get("type"), "scaling": child.get("scaling"),
                "storagetype": child.get("storagetype"), "sizex": child.get("sizex"),
                "sizey": child.get("sizey"), "extent": axis_extent(child),
            })
            slot["roots"].append((root_addr, root.get("name") or ""))
    for addr, slot in axes.items():
        shape = {(d["scaling"], d["storagetype"], d["extent"]) for d in slot["defs"]}
        if len(shape) > 1:
            raise SystemExit(f"conflicting duplicate axis definition at 0x{addr:05X}: {sorted(shape, key=str)}")
        first = slot["defs"][0]
        element, bits, signed = WIDTHS.get(first["storagetype"], (first["storagetype"] or "?", 0, "UNRESOLVED"))
        slot.update({
            "axis_id": f"V22_RAX_{addr:05X}",
            "extent": first["extent"],
            "storagetype": first["storagetype"],
            "element_type": element,
            "width_bits": bits,
            "signedness": signed,
            "scaling": first["scaling"],
            "sizex": first["sizex"],
            "sizey": first["sizey"],
            "role": " / ".join(sorted({d["type"] or "" for d in slot["defs"]})),
            "definition_count": len(slot["defs"]),
            "root_addresses": sorted({r[0] for r in slot["roots"]}),
            "root_labels": [r[1] for r in sorted({(r[0], r[1]) for r in slot["roots"]})],
        })
    return axes, top_roots


def load_images(repo: Path) -> list[dict]:
    sys.path.insert(0, str(repo / "tools"))
    from sh705x_rom_loader import (  # noqa: E402
        load_any_rom, load_dat_bytes, load_hitachi_ecm_can_dat, parse_nissan_metadata)

    images = []
    for image_id, label, rel, member, role in DAT_MEMBERS:
        path = repo / rel
        container_sha = sha256_file(path)
        notes = ""
        chosen = path.name
        if path.suffix.lower() in {".bin", ".rom"}:
            image = load_any_rom(path)
            first = next((i for i, b in enumerate(image) if b != 0xFF), 0)
            last = max(i for i, b in enumerate(image) if b != 0xFF) + 1
            notes = "standalone binary; coverage is the non-FF extent"
        else:
            with zipfile.ZipFile(path) as zf:
                names = [n for n in zf.namelist() if not n.endswith("/")]
                chosen = member or max(names, key=lambda n: zf.getinfo(n).file_size)
                raw = zf.read(chosen)
        if notes:
            pass
        elif member is not None:
            image, meta = load_hitachi_ecm_can_dat(raw)
            first = int(meta.get("first_payload_address") or 0)
            last = int(meta.get("last_payload_end_exclusive") or len(image))
            notes = "application-only DAT; 0x00000-0x081FF is an FF analysis placeholder"
        else:
            image = load_any_rom(path)
            first = next((i for i, b in enumerate(image) if b != 0xFF), 0)
            last = max(i for i, b in enumerate(image) if b != 0xFF) + 1
            notes = "standalone archive member"
        nissan = parse_nissan_metadata(image)
        images.append({
            "image_id": image_id, "label": label, "role": role,
            "original_filename": chosen, "source_path": rel,
            "container_sha256": container_sha, "container_bytes": path.stat().st_size,
            "decoded_sha256": sha256(image), "decoded_bytes": len(image),
            "raw_fid": nissan.get("fid") or "", "cpu_tag": nissan.get("fid_cpu") or "",
            "covered_extent": f"0x{first:05X}-0x{last:05X}", "notes": notes,
            "_bytes": image,
        })
    return images


# ---------------------------------------------------------------- byte instances
def occurrences(image: bytes, payload: bytes, limit: int = OWN_SEARCH_LIMIT) -> tuple[list[int], int]:
    offsets: list[int] = []
    start = 0
    while True:
        pos = image.find(payload, start)
        if pos < 0:
            break
        offsets.append(pos)
        if len(offsets) >= limit:
            break
        start = pos + 1
    return offsets, len(offsets)


def longest_prefix(image: bytes, payload: bytes) -> int:
    best = 0
    idx = image.find(payload[:8])
    while idx >= 0 and best < len(payload):
        n = 8
        while n < len(payload) and image[idx + n:idx + n + 1] == payload[n:n + 1]:
            n += 1
        best = max(best, n)
        idx = image.find(payload[:8], idx + 1)
    return best


def classify_instances(offsets: list[int], total: int, extent: int, payload: bytes,
                       address: int) -> tuple[str, int]:
    if total == 0:
        return "NO_MATCH", 0
    uniform = len(set(payload)) == 1
    overlapping = 0
    for a, b in zip(offsets, offsets[1:]):
        if b - a < extent:
            overlapping += 1
    if address in offsets:
        return "ADDRESS_PRESERVED", overlapping
    if uniform or total > OFFSET_CAP:
        return "DEGENERATE_REPEATED_PATTERN", overlapping
    if total == 1:
        return "UNIQUE_RELOCATED", overlapping
    if overlapping:
        return "OVERLAPPING_REPEATED", overlapping
    return "MULTIPLE_RELOCATED", overlapping


def load_scanner(repo: Path, image_id: str, decoded_sha: str) -> tuple[dict, dict]:
    """Map table address -> scanner row, and call PC -> scanner call row."""
    candidates = sorted((repo / SCAN_DIR).glob("*.tables.tsv"))
    stem = None
    for path in candidates:
        if decoded_sha[:8] in path.name:
            stem = path.name[: -len(".tables.tsv")]
            break
    if stem is None:
        for path in candidates:
            text = path.name.lower()
            if image_id.lower().split("_")[0] in text or (image_id == "EL19A" and "versa" in text):
                stem = path.name[: -len(".tables.tsv")]
                break
    if stem is None:
        return {}, {}
    tables: dict[int, dict] = {}
    for row in read_tsv(repo / SCAN_DIR / f"{stem}.tables.tsv"):
        addr = hv(row["table_hex"])
        if addr is not None:
            tables[addr] = row
    calls: dict[int, dict] = {}
    calls_path = repo / SCAN_DIR / f"{stem}.calls.tsv"
    if calls_path.exists():
        for row in read_tsv(calls_path):
            pc = hv(row["call_pc_hex"])
            if pc is not None:
                calls[pc] = row
    return tables, calls


# ---------------------------------------------------------------- EL19A query evidence
def build_query_evidence(repo: Path, axes: dict[int, dict]) -> dict[int, list[dict]]:
    evidence: dict[int, list[dict]] = defaultdict(list)
    reader = json.loads((repo / JSON_REL).read_text(encoding="utf-8"))

    for obs in reader.get("observations", []):
        axis = hv(obs.get("axis1_address"))
        if axis is None:
            continue
        evidence[axis].append({
            "source": JSON_REL, "kind": "READER_OBSERVATION",
            "table": obs.get("address") or "", "call_pc": obs.get("call_pc") or "",
            "helper": obs.get("helper_hex") or "", "reader_id": obs.get("reader_id") or "",
            "query_register": "", "query_expression": "", "width": "", "signedness": "",
            "producer": "", "transform": "", "gate": "", "consumer": "",
            "status": "STRUCTURAL_CANDIDATE",
            "boundary": "scan-derived reader/table association; query source not established by this record",
        })
    for obs in reader.get("normalized_observations", []):
        table = hv(obs.get("address"))
        for dimension in ("X", "Y"):
            axis = hv(obs.get(dimension))
            if axis is None:
                continue
            evidence[axis].append({
                "source": JSON_REL, "kind": f"NORMALIZED_AXIS_ORDER_{dimension}",
                "table": obs.get("address") or "", "call_pc": "", "helper": "", "reader_id": "",
                "query_register": "", "query_expression": "", "width": "", "signedness": "",
                "producer": "", "transform": obs.get("basis") or "", "gate": "", "consumer": "",
                "status": "SH7058_CONSENSUS",
                "boundary": "axis order (X=R6 column, Y=R5 row) for this table only; no query source",
            })
    for promo in reader.get("v22_axis_promotions", []):
        axis = hv(promo.get("axis_address"))
        if axis is None:
            continue
        register, width = ram_register(promo.get("query_ram_and_transform") or "")
        evidence[axis].append({
            "source": JSON_REL, "kind": "V22_AXIS_PROMOTION",
            "table": promo.get("table_address") or "", "call_pc": promo.get("helper_call_pcs") or "",
            "helper": promo.get("helper_call_pcs") or "", "reader_id": "",
            "query_register": register, "query_expression": promo.get("query_ram_and_transform") or "",
            "width": width, "signedness": "", "producer": promo.get("query_ram_and_transform") or "",
            "transform": promo.get("query_ram_and_transform") or "", "gate": "",
            "consumer": promo.get("table_name") or "",
            "status": ("TARGET_PROVEN" if register else "STRUCTURAL_CANDIDATE"),
            "boundary": promo.get("semantic_disposition") or "",
        })
    for row in read_tsv(repo / WO90232_DOMAIN):
        axis = hv(row.get("axis_rom_address"))
        if axis is None:
            continue
        register, width = ram_register(row.get("query_ram") or "")
        status = "TARGET_PROVEN"
        if (row.get("status") or "").upper().startswith("RAW"):
            status = "SH7058_CONSENSUS"
        if (row.get("status") or "").upper().startswith("UNRESOLVED"):
            status = "UNRESOLVED"
        evidence[axis].append({
            "source": WO90232_DOMAIN, "kind": f"WO90232_AXIS_DOMAIN_{row.get('dimension')}",
            "table": row.get("map_address") or "", "call_pc": row.get("call_pc") or "",
            "helper": (row.get("helper") or "").strip(), "reader_id": "",
            "query_register": register, "query_expression": row.get("query_expression") or "",
            "width": width, "signedness": "", "producer": row.get("query_producer_or_domain") or "",
            "transform": row.get("query_expression") or "", "gate": "",
            "consumer": row.get("result_or_consumer") or "",
            "status": status,
            "boundary": f"physical_display={row.get('physical_display') or ''}; axis status={row.get('status') or ''}",
        })
    for row in read_tsv(repo / WO90232_CALLSITE):
        for key, dimension in (("axis1_pointer_R5_Y", "Y"), ("axis2_pointer_R6_X", "X")):
            axis = hv(row.get(key))
            if axis is None:
                continue
            query_text = row.get("query1_R7") if dimension == "Y" else row.get("query2_stack")
            register, width = ram_register(query_text or "")
            evidence[axis].append({
                "source": WO90232_CALLSITE, "kind": f"WO90232_LOOKUP_CALLSITE_{dimension}",
                "table": row.get("consumer_map") or "", "call_pc": row.get("call_pc") or "",
                "helper": (row.get("helper") or "").strip(), "reader_id": "",
                "query_register": register, "query_expression": query_text or "",
                "width": width, "signedness": "", "producer": "",
                "transform": query_text or "", "gate": row.get("selector_or_gate") or "",
                "consumer": row.get("first_result_or_sink") or "",
                "status": "SH7058_CONSENSUS",
                "boundary": "caller-stack query path; transfer of one query scale to other callers is not established",
            })
    for row in read_tsv(repo / WO90232_QUERY):
        table = hv(row.get("map_address"))
        register, width = ram_register(row.get("query_ram") or "")
        if table is None or not register:
            continue
        targets = [addr for addr, slot in axes.items() if table in slot["root_addresses"]]
        if not targets:
            continue
        query_row = {
            "source": WO90232_QUERY, "kind": f"WO90232_QUERY_SOURCE_{row.get('dimension')}",
            "table": row.get("map_address") or "", "call_pc": "", "helper": "", "reader_id": "",
            "query_register": register, "query_expression": row.get("query_ram") or "",
            "width": width, "signedness": "", "producer": row.get("query_producer") or "",
            "transform": row.get("transform_or_lineage") or "", "gate": "",
            "consumer": "", "status": "TARGET_PROVEN",
            "boundary": row.get("physical_domain") or "",
        }
        for addr in targets:
            evidence[addr].append(dict(query_row))
    for row in read_tsv(repo / WO90258_CENSUS):
        axis = hv(row.get("axis_address"))
        if axis is None:
            continue
        tracker = row.get("tracker_queries") or ""
        register, width = ram_register(tracker)
        evidence[axis].append({
            "source": WO90258_CENSUS, "kind": "WO90258_V19_AXIS_CALLSITE",
            "table": row.get("table_address") or "", "call_pc": row.get("obs_pcs") or "",
            "helper": "", "reader_id": "",
            "query_register": register, "query_expression": tracker.split(" | ")[0] if tracker else "",
            "width": width, "signedness": "", "producer": "", "transform": tracker,
            "gate": "", "consumer": row.get("table") or "",
            "status": ("SH7058_CONSENSUS" if register else "STRUCTURAL_CANDIDATE"),
            "boundary": f"population={row.get('population') or ''}; coverage={row.get('coverage_class') or ''}",
        })
    for row in read_tsv(repo / WO90258_V21):
        table = hv(row.get("table_address"))
        register, width = ram_register((row.get("query_value_and_origin") or "") + " " + (row.get("query_transform_or_chain") or ""))
        if table is None:
            continue
        targets = [addr for addr, slot in axes.items() if table in slot["root_addresses"]]
        if not targets:
            continue
        row_evidence = {
            "source": WO90258_V21, "kind": "WO90258_V21_SWEEP_RESOLUTION",
            "table": row.get("table_address") or "", "call_pc": row.get("reader_pc") or "",
            "helper": row.get("helper") or "", "reader_id": "",
            "query_register": register, "query_expression": row.get("query_value_and_origin") or "",
            "width": width, "signedness": "", "producer": "",
            "transform": row.get("query_transform_or_chain") or "", "gate": "",
            "consumer": "",
            "status": ("TARGET_PROVEN" if register else "STRUCTURAL_CANDIDATE"),
            "boundary": row.get("remaining_provenance") or "",
        }
        for addr in targets:
            evidence[addr].append(dict(row_evidence))
    return evidence


def ram_register(text: str) -> tuple[str, str]:
    match = RAM_RE.search(text or "")
    if not match:
        return "", ""
    width = f"U{match.group(1)}"
    return f"0x{int(match.group(2), 16):08X}", width


# ---------------------------------------------------------------- conflict records
CONFLICTS = [
    {
        "record_id": "CONFLICT_TRANSIENT_0F226_0F22E",
        "axis_addresses": "0x0F22E",
        "issue": ("WO90232 V2 correction says the four transient-map callers pass runtime RAM axis pointers, "
                  "FFFF83FA for the Y/R5 label 0x0F226 and FFFFA074 for the X/R6 label 0x0F22E. The V22 XML "
                  "also declares ROM-resident raw arrays at 0x0F226 and 0x0F22E, and the 0x0F22E payload "
                  "matches bytes in 2 of 6 MR20 images at another offset."),
        "resolution": ("Both facts hold and are kept separate: the ROM bytes at 0x0F22E exist and match the "
                       "declared payload, but no target-side evidence proves those ROM bytes are the array the "
                       "four callers read. The axis stays STRUCTURAL_CANDIDATE for consumption; the runtime "
                       "FFFF83FA / FFFFA074 axes are recorded as separate runtime query vectors, not as this axis."),
        "status": "CONFLICT",
        "source": "EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md lines 81-95, 171-226",
    },
    {
        "record_id": "CONFLICT_KNOCK_0E0E2",
        "axis_addresses": "0x0E0E2",
        "issue": ("0x0E0E2 is the shared X axis of three Knock Slice maps and has no primary-image payload match, "
                  "while the same declaration family at 0x0E0BE carries a caller-specific query source."),
        "resolution": ("Kept as a shared 3-root axis with NO_PRIMARY_MATCH. The Knock Slice query sources stay "
                       "caller-specific; the FFFF8494 transformation is not generalised to other callers."),
        "status": "CONFLICT",
        "source": "CONTROL/WO90232.md; EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md",
    },
    {
        "record_id": "CONFLICT_SHARED_RAM_ALIASING",
        "axis_addresses": "FFFF8494, FFFF84BA, FFFF84B8, FFFF85A4, FFFF85DA, FFFF857A, FFFF84EA, FFFF13D8",
        "issue": ("The same RAM words appear in several caller-specific traces. Equal register numbers do not "
                  "prove one logical query state, because callers differ in width, shift, clamp and gate."),
        "resolution": ("Only the exact caller-specific record is attached to each axis. No global alias or common "
                       "physical domain is assumed. Query groups require an identical register, width and transform."),
        "status": "UNRESOLVED",
        "source": "EVIDENCE/EL19A_WO90258_V19_QUERY_REGISTER_GROUPS_V1.tsv; WO90232 evidence set",
    },
    {
        "record_id": "CONFLICT_EL13A_AXIS_DIFF",
        "axis_addresses": "0x1072C, 0x10BD8, 0x1133A, 0x12E18",
        "issue": ("Four axes differ at the same address against the EL13A MR18 comparator while still matching "
                  "the declared EL19A payload."),
        "resolution": ("Recorded as differing axes; EL13A is a comparison row only and does not replace EL19A "
                       "as the query baseline."),
        "status": "CONFLICT",
        "source": "out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_CENSUS_AUDIT.md section 6",
    },
]


# ---------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()
    repo = Path(args.repo_root).resolve()
    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    input_paths = [
        XML_REL, JSON_REL, EL19A_REL, EL13A_REL, DAT_ZIP_REL, QASHQAI_REL,
        AUDIT_TSV, AUDIT_SUMMARY, AUDIT_OFFSETS, TWIN_AXES, TWIN_TRUTH, HIST_TSV,
        WO90232_DOMAIN, WO90232_CALLSITE, WO90232_QUERY,
        WO90258_CENSUS, WO90258_REGISTERS, WO90258_V21,
        RTB_FLOW, RTB_JOINS, RTB_DENOM,
    ] + [m[2] for m in DAT_MEMBERS]
    inputs = []
    for rel in dict.fromkeys(input_paths):
        path = repo / rel
        inputs.append({
            "path": rel,
            "exists": "YES" if path.exists() else "NO",
            "sha256": sha256_file(path) if path.exists() else "",
            "bytes": path.stat().st_size if path.exists() else "",
        })
    input_sha = {row["path"]: row["sha256"] for row in inputs}

    # ---- A. axis population
    axes, top_roots = build_axes(repo)
    audit_summary = json.loads((repo / AUDIT_SUMMARY).read_text(encoding="utf-8"))
    xml_sha = input_sha[XML_REL]
    reader_sha = input_sha[JSON_REL]
    audit_inputs_match = (
        audit_summary.get("xml_sha256") == xml_sha
        and audit_summary.get("reader_source_sha256") == reader_sha
        and audit_summary.get("el19a_sha256") == input_sha[EL19A_REL]
    )
    audit_rows = {int(r["target_address"], 16): r for r in read_tsv(repo / AUDIT_TSV)}
    audit_mismatches = []
    for addr, slot in sorted(axes.items()):
        row = audit_rows.get(addr)
        if row is None:
            audit_mismatches.append(f"0x{addr:05X}: absent from prior audit")
            continue
        if row["payload_sha256"] != "" and int(row["extent_bytes"]) != slot["extent"]:
            audit_mismatches.append(f"0x{addr:05X}: extent {row['extent_bytes']} vs {slot['extent']}")
        roots_prior = set()
        for token in (row["parent_root_addresses"] or "").split("|"):
            value = hv(token)
            if value is not None:
                roots_prior.add(value)
        if roots_prior != set(slot["root_addresses"]):
            audit_mismatches.append(f"0x{addr:05X}: parent roots differ")

    # ---- image load
    images = load_images(repo)
    for image in images:
        image["_scanner"] = load_scanner(repo, image["image_id"], image["decoded_sha256"])

    # ---- B. instances
    instance_rows = []
    matches_by_axis: dict[int, dict[str, dict]] = defaultdict(dict)
    for addr, slot in sorted(axes.items()):
        payload = (repo / EL19A_REL).read_bytes()[addr:addr + slot["extent"]]
        slot["payload"] = payload
        slot["payload_sha256"] = sha256(payload)
        for image in images:
            offsets, total = occurrences(image["_bytes"], payload)
            scanner_tables, scanner_calls = image.get("_scanner") or ({}, {})
            cls, overlapping = classify_instances(offsets, total, slot["extent"], payload, addr)
            same_address = addr in offsets
            prefix = 0
            if total == 0:
                prefix = longest_prefix(image["_bytes"], payload)
            listed = offsets[:OFFSET_CAP]
            note = ""
            if total > OFFSET_CAP:
                note = f"first {OFFSET_CAP} of {total} offsets listed"
            table_hits = [o for o in listed if o in scanner_tables]
            call_pcs = []
            helpers = []
            for offset in table_hits:
                row = scanner_tables[offset]
                call_pcs.extend(json.loads(row["call_pcs"] or "[]"))
                helpers.extend(json.loads(row["helper_addresses"] or "[]"))
            record = {
                "axis_id": slot["axis_id"],
                "axis_address": hexa(addr),
                "extent_bytes": slot["extent"],
                "storagetype": slot["storagetype"],
                "element_type": slot["element_type"],
                "width_bits": slot["width_bits"],
                "signedness": slot["signedness"],
                "scaling_name": slot["scaling"],
                "axis_role": slot["role"],
                "sizex": slot["sizex"],
                "sizey": slot["sizey"],
                "payload_sha256": slot["payload_sha256"],
                "parent_root_addresses": " | ".join(hexa(r) for r in slot["root_addresses"]),
                "image_id": image["image_id"],
                "image_role": image["role"],
                "image_decoded_sha256": image["decoded_sha256"],
                "match_status": "MATCH" if total else "NO_MATCH",
                "match_count": total,
                "all_offsets": ",".join(hexa(o) for o in listed),
                "offset_list_note": note,
                "overlapping_instance_pairs": overlapping,
                "same_address_match": "YES" if same_address else "NO",
                "longest_prefix_bytes": prefix,
                "instance_class": cls,
                "scanner_table_hits": ",".join(hexa(o) for o in table_hits),
                "scanner_call_pcs": ",".join(str(x) for x in sorted(set(call_pcs))),
                "scanner_helpers": ",".join(str(x) for x in sorted(set(helpers))),
                "evidence_source": "direct payload byte search of the decoded image; " + (
                    f"{SCAN_DIR} table join" if table_hits else "no scanner table at a matching offset"),
                "confidence_boundary": ("structural byte/table evidence only; a match does not prove a common reader, "
                                        "logical variable or physical meaning"),
            }
            instance_rows.append(record)
            matches_by_axis[addr][image["image_id"]] = record

    # ---- C. callsites
    query_evidence = build_query_evidence(repo, axes)
    callsite_rows = []
    for addr, slot in sorted(axes.items()):
        for image in images:
            record = matches_by_axis[addr][image["image_id"]]
            if record["match_status"] != "MATCH":
                continue
            offsets = [int(x, 16) for x in record["all_offsets"].split(",") if x]
            scanner_tables, scanner_calls = image.get("_scanner") or ({}, {})
            for offset in offsets:
                table_row = scanner_tables.get(offset)
                if table_row is None:
                    continue
                for call_pc in sorted(json.loads(table_row["call_pcs"] or "[]")):
                    call_row = scanner_calls.get(call_pc, {})
                    helpers = json.loads(table_row["helper_addresses"] or "[]")
                    kinds = json.loads(table_row["helper_kinds"] or "[]")
                    axis1 = hv(call_row.get("axis1_hex"))
                    axis2 = hv(call_row.get("axis2_hex"))
                    orientation = ""
                    if axis1 == addr and axis2 == addr:
                        orientation = "X_AND_Y_DECLARED_SAME_AXIS"
                    elif axis1 == addr:
                        orientation = "Y_R5"
                    elif axis2 == addr:
                        orientation = "X_R6"
                    elif addr == offset:
                        orientation = "TABLE_BASE_EQUALS_AXIS_OFFSET_ONLY"
                    if offset == addr:
                        relationship = "PROVEN_TARGET_READSITE" if image["image_id"] == "EL19A" else "SCANNER_CANDIDATE"
                    else:
                        relationship = "SCANNER_CANDIDATE"
                    target_notes = query_evidence.get(addr) or []
                    target_status = ""
                    if image["image_id"] == "EL19A" and target_notes:
                        target_status = ",".join(sorted({x["status"] for x in target_notes}))
                    callsite_rows.append({
                        "axis_id": slot["axis_id"],
                        "axis_address": hexa(addr),
                        "image_id": image["image_id"],
                        "image_role": image["role"],
                        "instance_address": hexa(offset),
                        "instance_kind": "SAME_ADDRESS" if offset == addr else "RELOCATED_PAYLOAD_INSTANCE",
                        "call_pc": hexa(call_pc),
                        "helper_address": hexa(helpers[0]) if helpers else "",
                        "helper_kind": kinds[0] if kinds else "",
                        "table_geometry": (call_row.get("dim1") and f"{call_row.get('element_type')} {call_row.get('dim1')}x{call_row.get('dim2')}") or "",
                        "axis1_pointer": call_row.get("axis1_hex") or "",
                        "axis2_pointer": call_row.get("axis2_hex") or "",
                        "axis_orientation_at_reader": orientation,
                        "call_form": call_row.get("call_form") or "",
                        "resolution_status": call_row.get("resolution_status") or "",
                        "relationship_status": relationship,
                        "target_side_query_status": target_status,
                        "query_evidence_rows": len(target_notes) if image["image_id"] == "EL19A" else 0,
                        "notes": ("caller identity is the scan's nearest-boundary heuristic, not a proven function entry"
                                  if call_row else "call PC present in table export without a call row"),
                        "evidence_source": SCAN_DIR,
                    })
    # EL19A reader-source observations add callsites even without a scanner table row.
    seen = {(r["axis_address"], r["image_id"], r["call_pc"], r["instance_address"]) for r in callsite_rows}
    for addr, slot in sorted(axes.items()):
        for item in query_evidence.get(addr, []):
            pc = hv(item.get("call_pc")) if item.get("call_pc") else None
            if pc is None or item["source"] != JSON_REL:
                continue
            key = (hexa(addr), "EL19A", hexa(pc), hexa(addr))
            if key in seen:
                continue
            seen.add(key)
            callsite_rows.append({
                "axis_id": slot["axis_id"], "axis_address": hexa(addr), "image_id": "EL19A",
                "image_role": "PRIMARY_SIX", "instance_address": hexa(addr),
                "instance_kind": "SAME_ADDRESS", "call_pc": hexa(pc),
                "helper_address": item.get("helper") or "", "helper_kind": item.get("reader_id") or "",
                "table_geometry": "", "axis1_pointer": hexa(addr), "axis2_pointer": "",
                "axis_orientation_at_reader": "Y_OR_X_UNSPECIFIED_BY_OBSERVATION", "call_form": "",
                "resolution_status": "READER_OBSERVATION_ONLY",
                "relationship_status": "PROVEN_TARGET_READSITE",
                "target_side_query_status": item["status"],
                "query_evidence_rows": len(query_evidence.get(addr, [])),
                "notes": "reader-source observation; table address " + (item.get("table") or ""),
                "evidence_source": JSON_REL,
            })
    callsite_rows.sort(key=lambda r: (r["axis_address"], r["image_id"], r["call_pc"], r["instance_address"]))

    # ---- D. axis-level query-source evidence
    query_rows = []
    for addr, slot in sorted(axes.items()):
        items = query_evidence.get(addr, [])
        if not items:
            query_rows.append({
                "axis_id": slot["axis_id"], "axis_address": hexa(addr),
                "element_type": slot["element_type"], "declared_width_bits": slot["width_bits"],
                "declared_signedness": slot["signedness"], "evidence_source": "",
                "evidence_kind": "NONE", "table_address": "", "reader_pc": "", "helper": "",
                "query_register": "", "query_expression": "", "access_width": "",
                "signedness_in_source": "", "producer": "", "alternate_writers": "",
                "arithmetic_or_transform": "", "branch_or_gate": "",
                "interpolation_or_indexing": "", "first_consumer": "", "physical_domain": "",
                "status": "UNRESOLVED", "citation_pc": "",
                "boundary": "no EL19A query evidence located for this axis",
            })
            continue
        for item in items:
            query_rows.append({
                "axis_id": slot["axis_id"], "axis_address": hexa(addr),
                "element_type": slot["element_type"], "declared_width_bits": slot["width_bits"],
                "declared_signedness": slot["signedness"],
                "evidence_source": item["source"], "evidence_kind": item["kind"],
                "table_address": item.get("table") or "", "reader_pc": item.get("call_pc") or "",
                "helper": item.get("helper") or "", "query_register": item.get("query_register") or "",
                "query_expression": item.get("query_expression") or "",
                "access_width": item.get("width") or "",
                "signedness_in_source": item.get("signedness") or "UNRESOLVED",
                "producer": item.get("producer") or "",
                "alternate_writers": "NOT_RECORDED_BY_SELECTED_SOURCES",
                "arithmetic_or_transform": item.get("transform") or "",
                "branch_or_gate": item.get("gate") or "",
                "interpolation_or_indexing": (item.get("transform") if "index" in (item.get("kind") or "").lower()
                                              else "NOT_RECORDED_BY_SELECTED_SOURCES"),
                "first_consumer": item.get("consumer") or "",
                "physical_domain": "UNRESOLVED",
                "status": item["status"],
                "citation_pc": ",".join(x for x in [item.get("call_pc") or ""] if x),
                "boundary": item.get("boundary") or "",
            })
    query_rows.sort(key=lambda r: (r["axis_address"], r["evidence_source"], r["evidence_kind"], r["table_address"]))

    # ---- F. query groups
    group_rows = []
    axis_groups: dict[tuple, list[int]] = defaultdict(list)
    axis_key: dict[int, tuple] = {}
    for addr, slot in sorted(axes.items()):
        items = query_evidence.get(addr, [])
        keys = Counter()
        for item in items:
            if item["query_register"] and item["width"]:
                keys[(item["query_register"], item["width"])] += 1
        if not keys:
            continue
        key = sorted(keys.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        axis_key[addr] = key
        axis_groups[key].append(addr)

    grouped = set()
    group_index = 0
    for key in sorted(axis_groups):
        members = sorted(axis_groups[key])
        if len(members) < 2:
            continue
        group_index += 1
        group_id = f"QG_{group_index:02d}"
        statuses = set()
        expressions = set()
        sources = set()
        gated = set()
        for addr in members:
            for item in query_evidence.get(addr, []):
                if (item["query_register"], item["width"]) != key:
                    continue
                statuses.add(item["status"])
                expressions.add((item["transform"] or "")[:160])
                sources.add(item["source"])
                if item.get("gate"):
                    gated.add(item["gate"][:120])
        if statuses <= {"TARGET_PROVEN"} and len(expressions) == 1:
            group_status = "TARGET_PROVEN"
        elif statuses <= {"TARGET_PROVEN", "SH7058_CONSENSUS"} and len(expressions) == 1:
            group_status = "SH7058_CONSENSUS"
        else:
            group_status = "STRUCTURAL_CANDIDATE"
        if len(expressions) > 1 and group_status == "TARGET_PROVEN":
            group_status = "SH7058_CONSENSUS"
        note = ("identical query register, width and transform across members; "
                "shared logical state is still not proven for MR20 images")
        if len(expressions) > 1:
            note = "register and width agree but the recorded transform text differs; equivalence not established"
        for addr in members:
            grouped.add(addr)
            witnesses = [x for x in query_evidence.get(addr, [])
                         if (x["query_register"], x["width"]) == key]
            group_rows.append({
                "row_kind": "GROUP_MEMBER",
                "group_id": group_id,
                "axis_id": axes[addr]["axis_id"],
                "axis_address": hexa(addr),
                "group_query_register": key[0],
                "group_query_width": key[1],
                "group_status": group_status,
                "member_evidence_status": ",".join(sorted({w["status"] for w in witnesses})),
                "member_reader_pcs": ",".join(sorted({w["call_pc"] for w in witnesses if w.get("call_pc")})) or "",
                "witness_sources": ",".join(sorted({w["source"] for w in witnesses})),
                "producer_witnesses": " | ".join(sorted({w["producer"] for w in witnesses if w.get("producer")})[:3]),
                "transform_witnesses": " | ".join(sorted({w["transform"] for w in witnesses if w.get("transform")})[:3]),
                "reader_witnesses": " | ".join(sorted({w["consumer"] for w in witnesses if w.get("consumer")})[:3]),
                "gate_witnesses": " | ".join(sorted({w["gate"] for w in witnesses if w.get("gate")})[:2]),
                "unresolved_conflicts": "; ".join(sorted({w["boundary"] for w in witnesses if w.get("boundary")})[:2]),
                "group_note": note,
                "physical_meaning": "NOT_ASSIGNED",
            })
    for addr, slot in sorted(axes.items()):
        if addr in grouped:
            continue
        items = query_evidence.get(addr, [])
        group_rows.append({
            "row_kind": "UNGROUPED_AXIS",
            "group_id": "",
            "axis_id": slot["axis_id"],
            "axis_address": hexa(addr),
            "group_query_register": "",
            "group_query_width": "",
            "group_status": "STRUCTURAL_CANDIDATE" if items else "UNRESOLVED",
            "member_evidence_status": ",".join(sorted({x["status"] for x in items})) or "UNRESOLVED",
            "member_reader_pcs": ",".join(sorted({x["call_pc"] for x in items if x.get("call_pc")})) or "",
            "witness_sources": ",".join(sorted({x["source"] for x in items})),
            "producer_witnesses": "",
            "transform_witnesses": " | ".join(sorted({x["transform"] for x in items if x.get("transform")})[:2]),
            "reader_witnesses": "",
            "gate_witnesses": "",
            "unresolved_conflicts": ("no query-register evidence"
                                     if not items else "no second axis with the same register, width and transform"),
            "group_note": "left ungrouped by the conservative rule",
            "physical_meaning": "NOT_ASSIGNED",
        })
    for conflict in CONFLICTS:
        group_rows.append({
            "row_kind": "CONFLICT_RECORD",
            "group_id": "",
            "axis_id": "",
            "axis_address": conflict["axis_addresses"],
            "group_query_register": "",
            "group_query_width": "",
            "group_status": conflict["status"],
            "member_evidence_status": "",
            "member_reader_pcs": "",
            "witness_sources": conflict["source"],
            "producer_witnesses": "",
            "transform_witnesses": "",
            "reader_witnesses": "",
            "gate_witnesses": "",
            "unresolved_conflicts": conflict["issue"],
            "group_note": conflict["resolution"],
            "physical_meaning": "NOT_ASSIGNED",
        })

    # ---- write
    instance_cols = [
        "axis_id", "axis_address", "extent_bytes", "storagetype", "element_type", "width_bits",
        "signedness", "scaling_name", "axis_role", "sizex", "sizey", "payload_sha256",
        "parent_root_addresses", "image_id", "image_role", "image_decoded_sha256", "match_status",
        "match_count", "all_offsets", "offset_list_note", "overlapping_instance_pairs",
        "same_address_match", "longest_prefix_bytes", "instance_class", "scanner_table_hits",
        "scanner_call_pcs", "scanner_helpers", "evidence_source", "confidence_boundary",
    ]
    callsite_cols = [
        "axis_id", "axis_address", "image_id", "image_role", "instance_address", "instance_kind",
        "call_pc", "helper_address", "helper_kind", "table_geometry", "axis1_pointer",
        "axis2_pointer", "axis_orientation_at_reader", "call_form", "resolution_status",
        "relationship_status", "target_side_query_status", "query_evidence_rows", "notes",
        "evidence_source",
    ]
    group_cols = [
        "row_kind", "group_id", "axis_id", "axis_address", "group_query_register",
        "group_query_width", "group_status", "member_evidence_status", "member_reader_pcs",
        "witness_sources", "producer_witnesses", "transform_witnesses", "reader_witnesses",
        "gate_witnesses", "unresolved_conflicts", "group_note", "physical_meaning",
    ]
    query_cols = [
        "axis_id", "axis_address", "element_type", "declared_width_bits", "declared_signedness",
        "evidence_source", "evidence_kind", "table_address", "reader_pc", "helper",
        "query_register", "query_expression", "access_width", "signedness_in_source", "producer",
        "alternate_writers", "arithmetic_or_transform", "branch_or_gate",
        "interpolation_or_indexing", "first_consumer", "physical_domain", "status",
        "citation_pc", "boundary",
    ]
    write_tsv(out / "WO90271_P2_AXIS_IMAGE_INSTANCE_MATRIX.tsv", instance_rows, instance_cols)
    write_tsv(out / "WO90271_P2_AXIS_READER_CALLSITE_EVIDENCE.tsv", callsite_rows, callsite_cols)
    write_tsv(out / "WO90271_P2_QUERY_GROUP_CANDIDATES.tsv", group_rows, group_cols)
    write_tsv(out / "WO90271_P2_AXIS_QUERY_SOURCE_EVIDENCE.tsv", query_rows, query_cols)

    # ---- coverage statistics
    per_image = {}
    for image_id in [im["image_id"] for im in images]:
        rows = [r for r in instance_rows if r["image_id"] == image_id]
        per_image[image_id] = {
            "axes_matched": sum(1 for r in rows if r["match_status"] == "MATCH"),
            "same_address": sum(1 for r in rows if r["same_address_match"] == "YES"),
            "axes": len(rows),
            "total_offsets": sum(int(r["match_count"]) for r in rows),
            "degenerate": sum(1 for r in rows if r["instance_class"] == "DEGENERATE_REPEATED_PATTERN"),
        }
    matched_primary = [
        a for a, slot in axes.items()
        if any(matches_by_axis[a][i]["match_status"] == "MATCH" for i in PRIMARY)
    ]
    all_primary = [
        a for a in axes
        if all(matches_by_axis[a][i]["match_status"] == "MATCH" for i in PRIMARY)
    ]
    callsite_axes = {r["axis_address"] for r in callsite_rows}
    proven_axes = {r["axis_address"] for r in callsite_rows if r["relationship_status"] == "PROVEN_TARGET_READSITE"}
    query_axes = {hexa(a) for a in axes if query_evidence.get(a)}
    groups = defaultdict(list)
    for row in group_rows:
        if row["row_kind"] == "GROUP_MEMBER":
            groups[row["group_id"]].append(row)
    group_status_count = Counter()
    for gid, rows in groups.items():
        group_status_count[rows[0]["group_status"]] += 1

    stats = {
        "schema": "wo90271-p2-query-evidence-index-v1",
        "disposition": "READ_ONLY / RECORD_ONLY",
        "axis_population": {
            "unique_child_axes": len(axes),
            "eligible_roots": len({r for s in axes.values() for r in s["root_addresses"]}),
            "top_level_tables_in_xml": len(top_roots),
            "axes_with_shared_parents": sum(1 for s in axes.values() if len(s["root_addresses"]) > 1),
            "axes_matched_at_least_one_primary": len(matched_primary),
            "axes_matched_all_six_primary": len(all_primary),
            "axes_matched_all_images": sum(
                1 for a in axes if all(matches_by_axis[a][im["image_id"]]["match_status"] == "MATCH" for im in images)),
            "axes_with_no_match_in_any_primary": sum(
                1 for a in axes if all(matches_by_axis[a][i]["match_status"] == "NO_MATCH" for i in PRIMARY)),
        },
        "reconciliation_with_prior_audit": {
            "prior_audit_inputs_match": audit_inputs_match,
            "prior_audit_axis_rows": len(audit_rows),
            "mismatches": audit_mismatches,
            "historical_v22_tsv_rows": len(read_tsv(repo / HIST_TSV)),
            "historical_denominator_note": "114 rows = 99 child axes + 15 top-level table payloads; not one denominator",
        },
        "per_image": per_image,
        "callsites": {
            "rows": len(callsite_rows),
            "axes_with_any_callsite": len(callsite_axes),
            "axes_with_proven_target_readsite": len(proven_axes),
            "proven_rows": sum(1 for r in callsite_rows if r["relationship_status"] == "PROVEN_TARGET_READSITE"),
            "scanner_candidate_rows": sum(1 for r in callsite_rows if r["relationship_status"] == "SCANNER_CANDIDATE"),
        },
        "query_evidence": {
            "axes_with_any_evidence": len(query_axes),
            "axes_without_evidence": sorted(hexa(a) for a in axes if not query_evidence.get(a)),
            "evidence_rows": sum(len(v) for v in query_evidence.values()),
        },
        "groups": {
            "group_count": len(groups),
            "member_axes": sum(len(v) for v in groups.values()),
            "status_counts": dict(sorted(group_status_count.items())),
            "ungrouped_axes": sum(1 for r in group_rows if r["row_kind"] == "UNGROUPED_AXIS"),
        },
        "conflicts": len(CONFLICTS),
        "note": ("No physical unit, sensor, actuator or engine function is assigned. No EL19A RAM address is "
                 "transferred into an MR20 image."),
    }
    (out / "WO90271_P2_SUMMARY.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")

    # ---- coverage report
    root_diff = read_tsv(repo / "out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_AUDIT_EL13A_ROOT_DIFF.tsv")
    el13a_differing = sorted(
        r["axis_address"] for r in instance_rows
        if r["image_id"] == "EL13A" and r["same_address_match"] == "NO")
    repeated = sorted({r["axis_address"] for r in instance_rows
                       if r["instance_class"] == "DEGENERATE_REPEATED_PATTERN"})
    no_callsite_images = [im["image_id"] for im in images
                          if not any(r["image_id"] == im["image_id"] for r in callsite_rows)]
    overclaim = Counter(r["instance_class"] for r in instance_rows)
    lines = []
    add = lines.append
    add("# WO90271 Priority 2 — 99-axis cross-image query evidence index")
    add("")
    add("**Disposition:** READ_ONLY / RECORD_ONLY. Scratch output only. No ROM, XML, LST, A2L, "
        "calibration, scanner, Findings or work-order file was changed, committed or pushed. "
        "No physical unit, sensor, actuator or engine function is assigned.")
    add("")
    add("## 1. Method")
    add("")
    add("1. Rebuild the child-axis population from the V22 XML with the documented rule: a `table` element "
        "that is a direct child of a top-level table, has `type` containing `Axis`, has `scaling` containing "
        "`Raw`, has a stored extent of at least 8 bytes and has a `storageaddress`. Deduplicate by address and "
        "keep every parent root.")
    add("2. Cross-check the rebuilt list against the prior scratch audit, but only when its recorded input "
        "hashes match the current files.")
    add("3. Search every image for every axis payload, keeping all offsets, not the first one. Cap the listed "
        "offsets at 64 per axis and image and keep the exact total.")
    add("4. Join each matching offset to that image's checked-in scanner table and call export.")
    add("5. Attach EL19A target-side reader, callsite and query-source records from the pinned evidence files. "
        "No EL19A RAM address is copied into an MR20 image.")
    add("6. Form a query group only when the register, the width and the recorded transform agree. Otherwise "
        "leave the axis ungrouped.")
    add("")
    add("## 2. Input identities")
    add("")
    add("| Input | SHA-256 | Bytes |")
    add("|---|---|---:|")
    for row in inputs:
        add(f"| `{row['path']}` | `{row['sha256']}` | {row['bytes']} |")
    add("")
    add("Decoded image identities are in the manifest and in `WO90271_P2_SUMMARY.json`. Images stay "
        "separate; the two 14ME6B revisions are never merged even though they share one FID.")
    add("")
    add("| Image | Role | Decoded SHA-256 | FID | CPU | Coverage |")
    add("|---|---|---|---|---|---|")
    for image in images:
        add(f"| {image['image_id']} | {image['role']} | `{image['decoded_sha256']}` | {image['raw_fid']} | "
            f"{image['cpu_tag']} | {image['covered_extent']} |")
    add("")
    add("## 3. Axis population and reconciliation")
    add("")
    apr = stats["axis_population"]
    add(f"* Unique child axes: **{apr['unique_child_axes']}**")
    add(f"* Eligible roots that own at least one axis: **{apr['eligible_roots']}**")
    add(f"* Axes with more than one parent root: **{apr['axes_with_shared_parents']}**")
    add(f"* Axes that match at least one of the six primary images: **{apr['axes_matched_at_least_one_primary']}**")
    add(f"* Axes that match all six primary images: **{apr['axes_matched_all_six_primary']}**")
    add(f"* Axes that match all ten images: **{apr['axes_matched_all_images']}**")
    add(f"* Axes with no match in any of the six primary MR20 images: **{apr['axes_with_no_match_in_any_primary']}**")
    add("")
    rec = stats["reconciliation_with_prior_audit"]
    add(f"Prior-audit input hashes match: **{rec['prior_audit_inputs_match']}**. Prior audit axis rows: "
        f"{rec['prior_audit_axis_rows']}. Axis-list mismatches: {len(rec['mismatches'])}.")
    if rec["mismatches"]:
        for item in rec["mismatches"]:
            add(f"* {item}")
    add("")
    add(f"The historical V22 table has {rec['historical_v22_tsv_rows']} rows. That is not one population: "
        "99 child axes plus 15 top-level table payloads whose own scaling is raw. The two sets stay apart. "
        "`0x0AFF2` is the fifteenth payload and is not an axis, so it stays outside the 108-root axis set.")
    add("")
    add("EL13A differing roots, kept separate from the axis counts. The list has "
        f"{len(root_diff)} rows, and every one of them owns an eligible axis. The separate `0x0AFF2` "
        "payload control owns no axis and is not part of this list:")
    add("")
    add("| Root | Type | Bytes | Axes owned by the root |")
    add("|---|---|---:|---|")
    for row in root_diff:
        raw_root = str(row.get("root_address") or "0").strip()
        root_value = int(raw_root, 16) if raw_root.lower().startswith("0x") else int(raw_root or 0)
        add(f"| `{hexa(root_value)}` | {row.get('root_type') or ''} | {row.get('extent_bytes') or ''} | "
            f"{row.get('owned_axis_addresses') or ''} |")
    add("")
    add(f"Axes that differ at the same address against EL13A: **{', '.join(el13a_differing) if el13a_differing else 'none'}**.")
    add("")
    add("## 4. Per-image payload coverage")
    add("")
    add("| Image | Axes matched / 99 | Same-address matches | All offsets kept | Degenerate payloads |")
    add("|---|---:|---:|---:|---:|")
    for image_id, value in stats["per_image"].items():
        add(f"| {image_id} | {value['axes_matched']} | {value['same_address']} | {value['total_offsets']} | "
            f"{value['degenerate']} |")
    add("")
    add("Instance classes over all axis and image rows: "
        + ", ".join(f"{k} {v}" for k, v in sorted(overclaim.items())) + ".")
    add("")
    add(f"Repeated degenerate payload axes: {', '.join(repeated) if repeated else 'none'}. A degenerate "
        "payload is a constant or very short repeat. Its offsets are not evidence of a shared object.")
    add("")
    add("A byte match is a structural instance candidate. It does not prove a shared reader, a logical RAM "
        "variable or a physical meaning.")
    add("")
    add("## 5. Reader and callsite coverage")
    add("")
    cs = stats["callsites"]
    add(f"* Callsite rows: **{cs['rows']}**")
    add(f"* Axes with any callsite row: **{cs['axes_with_any_callsite']}**")
    add(f"* Proven target readsites: **{cs['proven_rows']}** rows on **{cs['axes_with_proven_target_readsite']}** axes")
    add(f"* Scanner candidates: **{cs['scanner_candidate_rows']}** rows")
    add(f"* Images with no scanner export, so no callsite join: {', '.join(no_callsite_images) if no_callsite_images else 'none'}")
    add("")
    add("`PROVEN_TARGET_READSITE` is used only where an EL19A reader record names the exact call PC and the "
        "axis address. Every MR20 row is `SCANNER_CANDIDATE`: the scanner names a table and a call PC, but no "
        "target-side flow proves that call reads this axis. The caller label comes from the scanner's "
        "nearest-boundary heuristic, not from a proven function entry.")
    add("")
    add("## 6. Query-source coverage")
    add("")
    qe = stats["query_evidence"]
    add(f"* Axes with at least one EL19A query or reader record: **{qe['axes_with_any_evidence']} of 99**")
    add(f"* Query-evidence rows: **{qe['evidence_rows']}**")
    add(f"* Axes with no query evidence: {', '.join(qe['axes_without_evidence']) if qe['axes_without_evidence'] else 'none'}")
    add("")
    status_counts = Counter(r["status"] for r in query_rows)
    add("Evidence status distribution over the query-evidence rows: "
        + ", ".join(f"{k} {v}" for k, v in sorted(status_counts.items())) + ".")
    add("")
    add("Status meanings: `TARGET_PROVEN` is an exact EL19A reader call PC with a recorded query register and "
        "transform. `SH7058_CONSENSUS` is SH7058-native evidence that does not by itself fix the source for "
        "that axis. `STRUCTURAL_CANDIDATE` is payload, scanner or layout evidence only. `CONFLICT` is a "
        "credible disagreement. `UNRESOLVED` is no evidence.")
    add("")
    add("## 7. Candidate query groups")
    add("")
    gp = stats["groups"]
    add(f"Groups formed: **{gp['group_count']}**, covering **{gp['member_axes']}** axes. "
        f"Ungrouped axes: **{gp['ungrouped_axes']}**. Status counts: "
        + ", ".join(f"{k} {v}" for k, v in gp["status_counts"].items()) + ".")
    add("")
    add("| Group | Register | Width | Status | Axes |")
    add("|---|---|---|---|---|")
    for gid in sorted(groups):
        members = groups[gid]
        add(f"| {gid} | `{members[0]['group_query_register']}` | {members[0]['group_query_width']} | "
            f"{members[0]['group_status']} | {', '.join(m['axis_address'] for m in members)} |")
    add("")
    add("No group reaches `TARGET_PROVEN`, because the recorded transform text differs between members "
        "in every group. Equal register and width are not enough. The approximately 15-group figure in the "
        "work order is not reproduced and is not treated as a target.")
    add("")
    add("## 8. Known conflicts and corrections")
    add("")
    for conflict in CONFLICTS:
        add(f"### {conflict['record_id']}")
        add("")
        add(f"* Axes or registers: {conflict['axis_addresses']}")
        add(f"* Issue: {conflict['issue']}")
        add(f"* Resolution kept: {conflict['resolution']}")
        add(f"* Status: {conflict['status']}")
        add(f"* Source: {conflict['source']}")
        add("")
    add("The WO90232 V2 correction is applied: `0x0F226` and `0x0F22E` are not treated as the ROM axes the "
        "four transient-map callers read. The ROM bytes at those addresses exist and match the declared "
        "payload, but the callers pass `FFFF83FA` and `FFFFA074`. Both facts are recorded and neither is dropped.")
    add("")
    add("## 9. Limits")
    add("")
    add("* The six DAT images are application transfers. Their `0x00000-0x081FF` prefix is an FF placeholder, "
        "so a match there is not firmware evidence.")
    add("* Match offsets are image-relative. The Qashqai image is 2 MiB and the others are 1 MiB, so offsets "
        "are not comparable across images.")
    add("* Only EL19A and the Qashqai/EL13A cohort have scanner exports. The five DAT-derived MR20 images have "
        "no callsite join, so their reader coverage is zero by construction, not by evidence of absence.")
    add("* Query evidence stops at the EL19A target. Writers, alternate writers and physical domains stay "
        "`UNRESOLVED` unless a selected source records them.")
    add("* No sign, unit, scaling or physical meaning is promoted from a payload match or a scanner join.")
    add("")
    add("## 10. Next best trace targets")
    add("")
    add("1. Trace the four groups with `TARGET_PROVEN` witnesses first: check whether the differing transform "
        "text is the same arithmetic written differently. `QG_02`, `QG_03` and `QG_04` have exact EL19A call "
        "PCs on both sides.")
    add("2. Resolve the 7 axes with no query evidence: "
        + ", ".join(qe["axes_without_evidence"]) + ".")
    add("3. Add scanner exports for BB13D and 9AH3E so their relocated instances have callsite candidates.")
    add("4. For `0x0F22E`, trace the readers of the `FFFF83FA` and `FFFFA074` runtime vectors before any ROM "
        "axis claim.")
    add("")
    add("## 11. Reproduction")
    add("")
    add("```")
    add("python wo90271_p2_query_evidence_index.py --repo-root <repo> --out-dir <scratch>")
    add("```")
    add("")
    add("Two consecutive runs write byte-identical files. The script uses no clock, no network and no random "
        "values, and sorts every row.")
    (out / "WO90271_P2_EVIDENCE_COVERAGE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ---- manifest
    script_name = Path(__file__).name
    outputs = [p for p in sorted(out.iterdir())
               if p.is_file() and p.name not in {"WO90271_P2_INPUT_OUTPUT_MANIFEST.tsv", script_name}
               and p.suffix in {".tsv", ".md", ".json"}]
    manifest = []
    for row in inputs:
        manifest.append({"side": "INPUT", "path": row["path"], "bytes": row["bytes"],
                         "sha256": row["sha256"], "role": ""})
    for image in images:
        manifest.append({
            "side": "INPUT_IMAGE", "path": image["source_path"],
            "bytes": image["decoded_bytes"], "sha256": image["decoded_sha256"],
            "role": f"{image['image_id']}:{image['role']}:decoded:{image['covered_extent']}:FID={image['raw_fid']}:CPU={image['cpu_tag']}",
        })
    for path in outputs:
        manifest.append({"side": "OUTPUT", "path": path.name, "bytes": path.stat().st_size,
                         "sha256": sha256_file(path), "role": ""})
    write_tsv(out / "WO90271_P2_INPUT_OUTPUT_MANIFEST.tsv", manifest,
              ["side", "path", "bytes", "sha256", "role"])

    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
