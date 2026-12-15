#!/usr/bin/env python3
"""Read-only address dossier for the SH705x workbench (WO70059).

Implements `spec:sh705x-workbench-dossier-v1.0.0`
(`CONTROL/WORKBENCH_DOSSIER_CONTRACT.md`): one address is joined against pinned, existing
sources — the frozen canonical address register, the source crosswalk, pinned reader-trace
outputs, the target XML definitions, the relational A2L reference index and `FINDINGS/INDEX.md` —
into a deterministic, source-attributed dossier.

Nothing here scans a ROM, re-decodes instructions, rebuilds an index or writes to any source
artifact. Sections whose source is absent or unverifiable report `UNAVAILABLE`, `STALE` or
`AMBIGUOUS` with a reason; an empty section is never an absence proof.
"""
import argparse
import gzip
import hashlib
import json
import os
import pathlib
import platform
import re
import sys
import xml.etree.ElementTree as ET
from typing import Any, Dict, Iterable, List, Optional, Tuple

SPEC_ID = "spec:sh705x-workbench-dossier-v1.0.0"
OUTPUT_SCHEMA_VERSION = "sh705x-datamodel-v1.0.0"
DOSSIER_CONTRACT_VERSION = "1.0.0"
TOOL_NAME = "nissan_sh705x_dossier"
TOOL_VERSION = "1.0.0"
EL19A_PINNED_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
DEFAULT_ROM = "EVIDENCE/VERSA f501.bin"
DEFAULT_REGISTER = "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json"
DEFAULT_CROSSWALK = "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv"
DEFAULT_READER_TRACE_DIR = "EVIDENCE/READER_TRACE_V0_1"
DEFAULT_XML = ("CALIBRATIONS/EL19A_1.0.xml", "CALIBRATIONS/f501_ETC.xml")
DEFAULT_FINDINGS_INDEX = "FINDINGS/INDEX.md"
DEFAULT_REF_INDEX = "EVIDENCE/WO65324_2026-11-27_catalogue_raw.json.gz"
DEFAULT_CATALOGUE = "EVIDENCE/V6_FIRST_CLASS_DONOR_2026-11-27/el19a_current_291_catalogue.json.gz"

DOMAINS = ("file_offset", "rom_ea", "ram_ea")
PREFIX_DOMAINS = {
    "file": "file_offset", "off": "file_offset", "offset": "file_offset",
    "rom": "rom_ea", "ea": "rom_ea",
    "ram": "ram_ea",
}
HEX_RE = re.compile(r"^(?:0x)?([0-9A-Fa-f]{1,8})$")
ADDRESS_TOKEN_RE = re.compile(r"^(?:(?P<prefix>[A-Za-z]+):)?(?:0x)?(?P<value>[0-9A-Fa-f]{1,8})$")
PC_RE = re.compile(r"0x0*(40[0-9A-Fa-f]{3})")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()  # noqa: S324 - content identity


def _tool_source_sha256() -> str:
    return _sha256(pathlib.Path(__file__).read_bytes())


def _read_json(path: pathlib.Path) -> Any:
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    return json.loads(data.decode("utf-8"))


def parse_query(raw: str) -> Dict[str, Any]:
    """Split `ADDRESS` into its declared domain without ever defaulting an unknown prefix to rom_ea."""
    token = (raw or "").strip()
    out: Dict[str, Any] = {
        "raw": raw,
        "domain": "auto",
        "normalized_value": "",
        "resolution_status": "unresolved",
        "reason": [],
        "candidates": [],
    }
    m = ADDRESS_TOKEN_RE.match(token)
    if not m:
        out["resolution_status"] = "ambiguous"
        out["reason"] = ["malformed address token"]
        return out
    prefix = (m.group("prefix") or "").lower()
    value = int(m.group("value"), 16)
    width = 8 if value > 0xFFFF else 5
    normalized = f"0x{value:0{width}X}"
    out["normalized_value"] = normalized
    if prefix:
        domain = PREFIX_DOMAINS.get(prefix)
        if domain is None:
            out["resolution_status"] = "ambiguous"
            out["reason"] = [f"unknown address prefix {prefix!r}"]
            return out
        out["domain"] = domain
        out["resolution_status"] = "resolved"
        return out
    out["domain"] = "auto"
    # A bare token names no domain: keep one independent candidate per domain and
    # never merge them by numeric suffix or low bits (REC-000030, contract §3 rule 2).
    candidates = [
        {"domain": "file_offset", "normalized_value": normalized},
        {"domain": "rom_ea", "normalized_value": normalized},
        {"domain": "ram_ea", "normalized_value": f"0x{value:08X}"},
    ]
    out["candidates"] = candidates
    out["resolution_status"] = "ambiguous" if len(candidates) > 1 else "resolved"
    out["reason"] = ["bare address; separate per-domain candidates retained"] if len(candidates) > 1 else []
    return out


def _source_row(source_id: str, path: pathlib.Path, status: str, reason: str = "",
                cardinality: Any = None, join_key: str = "", source_class: str = "",
                extra: Optional[dict] = None) -> dict:
    row = {
        "source_id": source_id,
        "path": path.as_posix(),
        "blob_sha": "",
        "content_sha256": "",
        "schema_version": "",
        "status": status,
        "reason": reason,
        "cardinality": cardinality,
        "join_key": join_key,
        "class": source_class,
    }
    if path.is_file():
        data = path.read_bytes()
        row["blob_sha"] = _git_blob_sha1(data)
        row["content_sha256"] = _sha256(data)
    if extra:
        row.update(extra)
    return row


def load_register(path: pathlib.Path) -> Tuple[Dict[str, List[dict]], dict]:
    """Index the frozen canonical register by normalized rom_ea address; never re-derive rows."""
    info = {"status": "UNAVAILABLE", "reason": "", "meta": {}, "rows": 0}
    by_address: Dict[str, List[dict]] = {}
    if not path.exists():
        info["reason"] = "register absent"
        return by_address, info
    data = _read_json(path)
    rows = data.get("records") or []
    for row in rows:
        address = str(row.get("address", "")).strip()
        if not address:
            continue
        m = HEX_RE.match(address)
        if not m:
            continue
        key = f"0x{int(m.group(1), 16):05X}"
        by_address.setdefault(key, []).append({k: v for k, v in row.items() if v not in ("", None)})
    info.update({
        "status": "PRESENT",
        "meta": {
            "schema": data.get("schema", ""),
            "schema_version": data.get("schema_version", ""),
            "register_id": data.get("register_id", ""),
            "target": data.get("target", {}),
            "counts": data.get("counts", {}),
        },
        "rows": len(rows),
    })
    return by_address, info


def load_crosswalk(path: pathlib.Path) -> Tuple[Dict[str, List[dict]], dict]:
    """Index the source crosswalk TSV by normalized address, preserving every matching row."""
    info = {"status": "UNAVAILABLE", "reason": "", "rows": 0}
    by_address: Dict[str, List[dict]] = {}
    if not path.exists():
        info["reason"] = "crosswalk absent"
        return by_address, info
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        info["status"] = "STALE"
        info["reason"] = "crosswalk empty"
        return by_address, info
    header = lines[0].split("\t")
    for line in lines[1:]:
        cells = line.split("\t")
        row = dict(zip(header, cells))
        address = (row.get("address_normalized") or row.get("raw_address") or "").strip()
        m = HEX_RE.match(address)
        if not m:
            continue
        key = f"0x{int(m.group(1), 16):05X}"
        by_address.setdefault(key, []).append(row)
    info.update({"status": "PRESENT", "rows": len(lines) - 1})
    return by_address, info


def load_reader_traces(directory: pathlib.Path) -> Tuple[Dict[str, List[dict]], dict]:
    """Index pinned reader-trace outputs by (domain, normalized address). No trace is executed."""
    info = {"status": "UNAVAILABLE", "reason": "", "files": 0, "parsed": []}
    by_address: Dict[str, List[dict]] = {}
    if not directory.is_dir():
        info["reason"] = "reader-trace directory absent"
        return by_address, info
    files = sorted(p for p in directory.glob("*.json"))
    if not files:
        info["status"] = "STALE"
        info["reason"] = "no reader-trace files"
        return by_address, info
    for path in files:
        try:
            doc = _read_json(path)
        except (OSError, ValueError) as exc:
            info["parsed"].append({"path": path.name, "status": "STALE", "reason": str(exc)})
            continue
        target = doc.get("target_object") or {}
        calls = doc.get("call_ref") or {}
        space = target.get("address_space") or ""
        ea = target.get("ea")
        if space not in DOMAINS or ea is None:
            info["parsed"].append({"path": path.name, "status": "AMBIGUOUS",
                                   "reason": "target_object address space or ea missing"})
            continue
        key = f"{space}:0x{int(ea):05X}"
        call_pc = calls.get("call_pc")
        node_ids = [n.get("node_id") for n in (doc.get("nodes") or []) if n.get("node_id")]
        by_address.setdefault(key, []).append({
            "trace_id": doc.get("trace_id", ""),
            "source_path": path.as_posix(),
            "source_sha256": _sha256(path.read_bytes()),
            "address_space": space,
            "ea": f"0x{int(ea):05X}",
            "call_pc": f"0x{int(call_pc):05X}" if isinstance(call_pc, int) else "",
            "call_form": calls.get("call_form", ""),
            "helper_ea": calls.get("helper_ea"),
            "node_ids": node_ids,
            "payload_sha256": target.get("payload_sha256", ""),
            "evidence": doc.get("evidence", []),
            "semantic_disposition": doc.get("semantic_disposition", ""),
        })
        info["parsed"].append({"path": path.name, "status": "PRESENT", "reason": ""})
    info.update({"status": "PRESENT", "files": len(files)})
    return by_address, info


def load_xml_definitions(paths: Iterable[str], root: pathlib.Path) -> Tuple[Dict[str, List[dict]], dict]:
    """Index target RomRaider XML rows by normalized storage address; no row is interpreted."""
    info = {"status": "UNAVAILABLE", "reason": "", "files": [], "rows": 0}
    by_address: Dict[str, List[dict]] = {}
    present = 0
    for rel in paths:
        path = root / rel if not pathlib.Path(rel).is_absolute() else pathlib.Path(rel)
        if not path.exists():
            info["files"].append({"path": pathlib.Path(rel).as_posix(), "status": "UNAVAILABLE"})
            continue
        try:
            tree = ET.parse(path)
        except ET.ParseError as exc:
            info["files"].append({"path": pathlib.Path(rel).as_posix(), "status": "STALE",
                                  "reason": str(exc)})
            continue
        present += 1
        data = path.read_bytes()
        for el in tree.getroot().iter():
            address = el.get("storageaddress") or el.get("address")
            if not address:
                continue
            m = HEX_RE.match(address.strip())
            if not m:
                continue
            key = f"0x{int(m.group(1), 16):05X}"
            by_address.setdefault(key, []).append({
                "source_path": pathlib.Path(rel).as_posix(),
                "source_sha256": _sha256(data),
                "element": el.tag,
                "name": el.get("name", ""),
                "unit": el.get("unit", ""),
                "scaling": el.get("scaling", el.get("expression", "")),
                "type": el.get("type", ""),
                "address": address,
            })
            info["rows"] += 1
        info["files"].append({"path": pathlib.Path(rel).as_posix(), "status": "PRESENT",
                              "sha256": _sha256(data)})
    info["status"] = "PRESENT" if present else "UNAVAILABLE"
    if not present:
        info["reason"] = "no XML definition present"
    return by_address, info


# ---------------------------------------------------------------------------
# Pinned probe anchors (contract §7). Facts are transcribed from the cited
# Findings records; the dossier never re-derives them from a ROM or listing.
# ---------------------------------------------------------------------------
ANCHORS: Dict[Tuple[str, str], Dict[str, Any]] = {
    ("file_offset", "0x0848A"): {
        "anchor_id": "probe_c1_rom_0848a",
        "finding_ids": ["FND-000004", "REC-000004", "REC-000029", "REC-000030"],
        "register_pointer_ids": ["FND-000004", "REC-000004"],
        "observations": [
            {
                "call_pc": "0x40526",
                "call_form": "pointer_load",
                "helper": "sub_403D8",
                "arguments": ["E678 branch", "byte read at 0x4052C", "off_40614"],
                "lookup_behavior": "branch_select_byte",
                "consumer": "0xFFFF12EA",
                "consumer_role": "selected_byte_store at 0x40530",
                "raw_value": "0x43",
                "observation_count": 1,
                "count_status": "derived_single_site",
                "source_path": "FINDINGS/reconciliations/REC-000030.md",
                "source_anchor": "lines 16 and 24",
            }
        ],
        "wo_refs": [("WO70050", "§A"), ("WO65817", "§2"), ("WO65847", "§Verdict")],
        "unresolved": ["target consumer units for the selected byte"],
    },
    ("file_offset", "0x0848B"): {
        "anchor_id": "probe_c1_rom_0848b",
        "finding_ids": ["FND-000004", "REC-000004", "REC-000029", "REC-000030"],
        "register_pointer_ids": ["FND-000004", "REC-000004"],
        "observations": [
            {
                "call_pc": "0x404D4",
                "call_form": "pointer_load",
                "helper": "sub_403D8",
                "arguments": ["E688 branch", "byte read at 0x404DE", "off_40614"],
                "lookup_behavior": "branch_select_byte",
                "consumer": "0xFFFF12EA",
                "consumer_role": "selected_byte_store at 0x40530",
                "raw_value": "0x43",
                "observation_count": 1,
                "count_status": "derived_single_site",
                "source_path": "FINDINGS/reconciliations/REC-000030.md",
                "source_anchor": "line 17 and 24",
            }
        ],
        "wo_refs": [("WO70050", "§A"), ("WO65847", "§0x848B = 0x0000848B (ROM constant)")],
        "unresolved": ["target consumer units for the selected byte"],
    },
    ("file_offset", "0x08550"): {
        "anchor_id": "probe_b_c2_rom_08550",
        "finding_ids": ["FND-000029", "REC-000029", "REC-000031"],
        "register_pointer_ids": [],
        "observations": [
            {
                "call_pc": "0x4043A",
                "call_form": "mov.b zero_extend",
                "helper": "sub_403D8",
                "arguments": ["zero-extension confirmed at 0x4043C",
                              "compare window 0x40422-0x4044A"],
                "lookup_behavior": "raw_scalar_compare",
                "consumer": "unresolved_at_0x4044A",
                "consumer_role": "unsigned/hysteresis compare; store destination unresolved",
                "raw_value": "0x0A",
                "observation_count": 1,
                "count_status": "derived_single_site",
                "source_path": "FINDINGS/records/FND-000029.md",
                "source_anchor": "lines 12, 24 and 28",
            }
        ],
        "wo_refs": [("WO70050", "§B"), ("WO65817", "§1"), ("WO65045", "§Initial fragment validation")],
        "unresolved": ["units of ROM 0x8550", "true destination of the 0x4044A store"],
    },
    ("ram_ea", "0xFFFF848A"): {
        "anchor_id": "probe_c1_ram_ffff848a",
        "finding_ids": ["REC-000030"],
        "register_pointer_ids": [],
        "observations": [
            {
                "call_pc": pc,
                "call_form": "mov.b read",
                "helper": "",
                "arguments": ["RAM base 0xFFFF848A; separate object from ROM 0x0848A"],
                "lookup_behavior": "ram_read",
                "consumer": "",
                "consumer_role": "unresolved",
                "raw_value": "",
                "observation_count": 1,
                "count_status": "derived_single_site",
                "source_path": "FINDINGS/reconciliations/REC-000030.md",
                "source_anchor": "line 16 and 25",
            }
            for pc in ("0x020E16", "0x03615A", "0x036184", "0x036AB4", "0x036B06")
        ],
        "wo_refs": [("WO65847", "§Falsifiable hypotheses"), ("WO70050", "§A")],
        "unresolved": ["any relation between the RAM reads and the ROM scalar pair"],
    },
    ("ram_ea", "0xFFFF848B"): {
        "anchor_id": "probe_c1_ram_ffff848b",
        "finding_ids": ["REC-000030"],
        "register_pointer_ids": [],
        "observations": [],
        "wo_refs": [("WO65847", "§0x848B"), ("WO70050", "§A")],
        "unresolved": ["FFFF848B is a .res.b 1 declaration with no cited reference"],
        "known_state": "declaration_only_no_cited_reference",
    },
    ("ram_ea", "0xFFFF84BA"): {
        "anchor_id": "rec000031_query_byte",
        "finding_ids": ["FND-000029", "REC-000031"],
        "register_pointer_ids": [],
        "observations": [
            {
                "call_pc": "0x40426",
                "call_form": "displacement_read",
                "helper": "sub_403D8",
                "arguments": ["R2 = FFFF84B4", "@(6,r2)", "no second +6"],
                "lookup_behavior": "effective_query_address",
                "consumer": "",
                "consumer_role": "compare operand",
                "raw_value": "",
                "observation_count": None,
                "count_status": "non_authoritative_source",
                "source_path": "FINDINGS/records/FND-000029.md",
                "source_anchor": "line 26",
            }
        ],
        "wo_refs": [("WO70050", "§B"), ("WO65045", "§Starting evidence")],
        "unresolved": ["producer and physical identity of FFFF84BA",
                       "reported reader count ~120-126 is explicitly non-authoritative"],
    },
}

PROBE_A_ADDRESS = ("ram_ea", "0xFFFF85DF")


FINDINGS_REF_RE = re.compile(r"(FND-\d{6}|REC-\d{6})")
ADDRESS_IN_TEXT_RE = re.compile(r"0[xX]0*([0-9A-Fa-f]{4,8})")


def load_findings_index(path: pathlib.Path) -> Tuple[Dict[str, List[dict]], dict]:
    """Exact address-lookup rows in FINDINGS/INDEX.md; never a full-text Findings scan."""
    info: Dict[str, Any] = {"status": "UNAVAILABLE", "reason": "", "matches": 0}
    rows: Dict[str, List[dict]] = {}
    if not path.exists():
        info["reason"] = "findings index absent"
        return rows, info
    text = path.read_text(encoding="utf-8", errors="replace")
    data = path.read_bytes()
    blob = _git_blob_sha1(data)
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        addresses = {f"0x{int(m.group(1), 16):05X}" for m in ADDRESS_IN_TEXT_RE.finditer(cells[0])}
        if not addresses:
            continue
        record_ids = FINDINGS_REF_RE.findall(cells[1])
        if not record_ids:
            continue
        for address in addresses:
            rows.setdefault(address, []).append({
                "lookup_source_row": number,
                "lookup_source_blob": blob,
                "address_cell": cells[0],
                "record_ids": record_ids,
                "reconciliation_ids": FINDINGS_REF_RE.findall(cells[2]),
                "summary": cells[3],
            })
            info["matches"] += 1
    info["status"] = "PRESENT"
    return rows, info


def load_reference_index(path: Optional[pathlib.Path], normalized: str) -> Tuple[List[dict], dict]:
    """Optional donor-only reference index. Rows are always donor-typed evidence."""
    info: Dict[str, Any] = {"status": "UNAVAILABLE", "reason": "no reference index provided",
                            "pin": {}, "rows": 0}
    rows: List[dict] = []
    if path is None:
        return rows, info
    if not path.exists():
        info["reason"] = "reference index absent"
        return rows, info
    try:
        doc = _read_json(path)
    except (OSError, ValueError) as exc:
        info.update({"status": "STALE", "reason": f"unreadable reference index: {exc}"})
        return rows, info
    data = path.read_bytes()
    info["pin"] = {"content_sha256": _sha256(data), "blob_sha": _git_blob_sha1(data),
                   "bytes": len(data)}
    candidates: List[dict] = []
    for key in ("records", "rows", "entries", "matches", "objects"):
        value = doc.get(key) if isinstance(doc, dict) else None
        if isinstance(value, list):
            candidates = value
            break
    for row in candidates:
        blob = json.dumps(row, sort_keys=True, separators=(",", ":"))
        for address in ADDRESS_IN_TEXT_RE.findall(blob):
            if f"0x{int(address, 16):05X}" != normalized:
                continue
            rows.append({
                "source_sha256": info["pin"]["content_sha256"],
                "match_key": f"address:{normalized}",
                "name": str(row.get("name") or row.get("object_name") or ""),
                "unit": str(row.get("unit") or ""),
                "scaling": str(row.get("scaling") or row.get("conversion") or ""),
                "source_id": str(row.get("source_id") or row.get("rom_id") or ""),
            })
            break
    manifest = doc.get("manifest") if isinstance(doc, dict) else None
    if isinstance(manifest, dict):
        info["manifest_pin"] = {
            "bytes": manifest.get("bytes") or manifest.get("file_bytes"),
            "sha256": manifest.get("sha256") or manifest.get("content_sha256"),
        }
    info.update({"status": "PRESENT" if rows or candidates else "STALE"})
    if not candidates:
        info["reason"] = "reference index carries no row list"
    info["rows"] = len(rows)
    return rows, info


def resolve_wo_references(wo_id: str, root: pathlib.Path, normalized: str) -> Optional[dict]:
    """Pin a WO mention by exact path, blob, line and quoted field. Mention is not evidence."""
    path = root / "CONTROL" / f"{wo_id}.md"
    if not path.exists():
        return None
    data = path.read_bytes()
    digest = f"0x{int(normalized, 16):X}".upper().replace("0X", "0x")
    needles = (normalized, f"0x{int(normalized, 16):04X}", f"0x{int(normalized, 16):05X}",
               digest, digest.lower())
    for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if any(n and n in line for n in needles):
            return {
                "wo_id": wo_id,
                "path": path.relative_to(root).as_posix(),
                "blob_sha": _git_blob_sha1(data),
                "line": number,
                "quoted_field": line.strip()[:240],
                "mention_only": True,
            }
    return None


def check_crosswalk_pins(rows: List[dict], root: pathlib.Path) -> List[dict]:
    """Compare each cited source blob SHA with the file actually present; emit mismatches."""
    out: List[dict] = []
    seen = set()
    for row in rows:
        source_path = (row.get("source_path") or "").strip()
        cited = (row.get("source_git_blob_sha") or "").strip()
        key = (source_path, cited)
        if not source_path or not cited or key in seen:
            continue
        seen.add(key)
        path = root / source_path
        if not path.exists():
            out.append({
                "between": "crosswalk:source_path",
                "field": "source_git_blob_sha",
                "left": cited,
                "right": "UNAVAILABLE",
                "resolution": f"{source_path} is absent; the cited pin is unverifiable",
            })
            continue
        actual = _git_blob_sha1(path.read_bytes())
        if actual != cited:
            out.append({
                "between": "crosswalk:source_path",
                "field": "source_git_blob_sha",
                "left": cited,
                "right": actual,
                "resolution": "STALE: cited crosswalk pin disagrees with the present file",
            })
    return out


def deterministic_id(run_id: str, output: Dict[str, Any]) -> str:
    payload = dict(output)
    envelope = dict(payload.get("envelope") or {})
    run = dict(envelope.get("run") or {})
    run["deterministic_id"] = ""
    envelope["run"] = run
    payload["envelope"] = envelope
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return _sha256((run_id + body).encode("utf-8"))


def _norm_hex(value: Any) -> str:
    m = HEX_RE.match(str(value or "").strip())
    return f"0x{int(m.group(1), 16):05X}" if m else ""


def _domain_targets(query: Dict[str, Any], forced_domain: str) -> List[Dict[str, str]]:
    if query["domain"] != "auto":
        if forced_domain != "auto" and forced_domain != query["domain"]:
            return []
        return [{"domain": query["domain"], "normalized_value": query["normalized_value"]}]
    if forced_domain != "auto":
        return [{"domain": forced_domain, "normalized_value": query["normalized_value"]}]
    return list(query["candidates"])


def _address_space_fields(domain: str, normalized: str) -> Dict[str, Any]:
    value = int(normalized, 16)
    ea = f"0x{value:05X}" if domain == "rom_ea" else None
    file_offset = f"0x{value:05X}" if domain == "file_offset" else None
    ram = f"0x{value:08X}" if domain == "ram_ea" else None
    provenance = (
        "query asserted a decoded-image file offset; no EA translation is performed (D6)"
        if domain == "file_offset"
        else "query asserted a ROM effective address; no file-offset translation is performed (D6)"
        if domain == "rom_ea"
        else "query asserted a RAM effective address; RAM and ROM/file spaces are never joined (REC-000030)"
    )
    return {
        "file_offset": file_offset,
        "ea": ea,
        "ram_address": ram,
        "address_domain": domain,
        "translation_provenance": provenance,
        "resolution_status": "resolved",
    }


def build_dossier(
    address: str,
    *,
    root: pathlib.Path,
    domain: str = "auto",
    rom: Optional[pathlib.Path] = None,
    expected_rom_sha256: str = EL19A_PINNED_SHA256,
    register: Optional[pathlib.Path] = None,
    crosswalk: Optional[pathlib.Path] = None,
    reader_trace_dir: Optional[pathlib.Path] = None,
    xml: Optional[Iterable[str]] = None,
    ref_index: Optional[pathlib.Path] = None,
    index_dir: Optional[pathlib.Path] = None,
    argv: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Assemble the 14-section dossier. Read-only: nothing is written or rebuilt."""
    root = pathlib.Path(root)
    query = parse_query(address)
    targets = _domain_targets(query, domain)
    if query["domain"] != "auto" and domain != "auto" and domain != query["domain"]:
        query["resolution_status"] = "ambiguous"
        query["reason"] = [f"--domain {domain} conflicts with the {query['domain']} prefix"]
        targets = []
    elif query["domain"] == "auto" and domain != "auto" and query["resolution_status"] == "ambiguous":
        query["reason"] = [f"bare address resolved into --domain {domain} only"]
        query["resolution_status"] = "resolved"

    register_path = register if register is not None else root / DEFAULT_REGISTER
    crosswalk_path = crosswalk if crosswalk is not None else root / DEFAULT_CROSSWALK
    trace_dir = reader_trace_dir if reader_trace_dir is not None else root / DEFAULT_READER_TRACE_DIR
    xml_paths = list(DEFAULT_XML if xml is None else xml)
    findings_path = root / DEFAULT_FINDINGS_INDEX
    rom_path = rom if rom is not None else root / DEFAULT_ROM

    register_rows, register_info = load_register(register_path)
    crosswalk_rows, crosswalk_info = load_crosswalk(crosswalk_path)
    trace_rows, trace_info = load_reader_traces(trace_dir)
    xml_rows, xml_info = load_xml_definitions(xml_paths, root)
    findings_rows, findings_info = load_findings_index(findings_path)

    rom_row: Dict[str, Any] = {
        "artifact_id": "VERSA f501.bin",
        "container": "flat SH7058 image (2 MiB decoded)",
        "decoded_sha256": "",
        "expected_sha256": expected_rom_sha256,
        "hash_validated": False,
        "availability": "UNAVAILABLE",
        "reason": "raw target ROM is NOT_FETCHABLE_FROM_REMOTE_MAIN_AT_BUILD; "
                  "identity and byte validation are inherited from pinned register/WO70031/FND-000028 evidence",
        "inherited_from": ["EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json",
                           "CONTROL/WO70031.md", "FINDINGS/records/FND-000028.md"],
        "fid": "8CMCKRN5",
        "processor_profile": "SH7058",
    }
    discrepancies: List[dict] = []
    if rom_path.exists():
        data = rom_path.read_bytes()
        actual = _sha256(data)
        rom_row.update({
            "decoded_sha256": actual,
            "hash_validated": actual == expected_rom_sha256,
            "availability": "PRESENT" if actual == expected_rom_sha256 else "STALE",
            "reason": "" if actual == expected_rom_sha256 else "observed ROM hash differs from the pin",
        })
        if actual != expected_rom_sha256:
            discrepancies.append({
                "between": "rom:observed:expected", "field": "sha256",
                "left": expected_rom_sha256, "right": actual,
                "resolution": "STALE: no target fact is promoted from an unvalidated image",
            })

    source_manifest: List[dict] = [
        _source_row("register", register_path, register_info["status"], register_info["reason"],
                    register_info.get("rows"), "address", "target_numeric_backbone",
                    {"schema_version": register_info.get("meta", {}).get("schema_version", "")}),
        _source_row("crosswalk", crosswalk_path, crosswalk_info["status"], crosswalk_info["reason"],
                    crosswalk_info.get("rows"), "address_normalized", "source_provenance"),
        _source_row("reader_traces", pathlib.Path(trace_dir), trace_info["status"],
                    trace_info["reason"], trace_info.get("files"), "address_space+ea",
                    "target_reader_observation"),
        _source_row("findings_index", findings_path, findings_info["status"],
                    findings_info["reason"], findings_info.get("matches"), "address",
                    "findings_pointer"),
        _source_row("rom", rom_path, rom_row["availability"], rom_row["reason"], 1,
                    "sha256", "target_identity"),
    ]
    for entry in xml_info["files"]:
        source_manifest.append({
            "source_id": f"xml:{pathlib.Path(entry['path']).name}",
            "path": entry["path"], "blob_sha": "", "content_sha256": entry.get("sha256", ""),
            "schema_version": "RomRaider XML", "status": entry["status"],
            "reason": entry.get("reason", ""), "cardinality": None,
            "join_key": "storageaddress", "class": "target_definition",
        })
    if ref_index is not None:
        source_manifest.append(_source_row("reference_index", ref_index, "PRESENT", "",
                                            None, "address", "donor_reference"))

    structural_candidates: List[dict] = []
    readers_writers: List[dict] = []
    axes_conflicts: List[dict] = []
    xml_matches: List[dict] = []
    donor_leads: List[dict] = []
    findings_links: List[dict] = []
    wo_references: List[dict] = []
    unresolved: List[dict] = []

    if not targets:
        unresolved.append({
            "probe_id": "query",
            "reason": "; ".join(query["reason"]) or "no address domain resolved",
            "handoff": "WO70059",
        })

    for target in targets:
        dom = target["domain"]
        norm = target["normalized_value"]
        anchor = ANCHORS.get((dom, norm))
        reg_rows = register_rows.get(norm, []) if dom != "ram_ea" else []
        cw_rows = crosswalk_rows.get(norm, [])
        trace_hits = trace_rows.get(f"{dom}:{norm}", [])
        xml_hits = xml_rows.get(norm, []) if dom in ("file_offset", "rom_ea") else []

        geometry_variants: List[str] = []
        axis1_variants: List[str] = []
        axis2_variants: List[str] = []
        spans: List[dict] = []
        for row in cw_rows:
            geometry = (row.get("geometry") or "").strip()
            if geometry and geometry not in geometry_variants:
                geometry_variants.append(geometry)
            m = re.search(r"(\d+)\s*[xX]\s*(\d+)", geometry)
            if m:
                for bucket, value in ((axis1_variants, m.group(1)), (axis2_variants, m.group(2))):
                    if value not in bucket:
                        bucket.append(value)
            span = _parse_extent(row.get("extent") or "")
            if span and span not in spans:
                spans.append(span)
        for row in reg_rows:
            if row.get("start_hex") and row.get("end_exclusive_hex"):
                begin = _norm_hex(row["start_hex"])
                stop = _norm_hex(row["end_exclusive_hex"])
                if begin and stop and {"start": begin, "end_exclusive": stop} not in spans:
                    spans.append({"start": begin, "end_exclusive": stop})

        observations = [dict(obs) for obs in (anchor or {}).get("observations", [])]
        if reg_rows or cw_rows or anchor or trace_hits:
            candidate = {
                "candidate_id": (reg_rows[0].get("registry_id") if reg_rows else "")
                                or f"{dom}:{norm}",
                "identity_key": f"{dom}:{norm}",
                "base": int(norm, 16),
                "base_hex": norm,
                "address_space": (reg_rows[0].get("address_space") if reg_rows else "") or dom,
                "ea": _address_space_fields(dom, norm)["ea"],
                "file_offset": _address_space_fields(dom, norm)["file_offset"],
                "geometry_variants": sorted(geometry_variants),
                "axis1_variants": sorted(axis1_variants),
                "axis2_variants": sorted(axis2_variants),
                "geometry_conflict": len(geometry_variants) > 1,
                "axis1_conflict": len(axis1_variants) > 1,
                "axis2_conflict": len(axis2_variants) > 1,
                "spans": spans,
                "resolution_statuses": {
                    "register_record_class": (reg_rows[0].get("record_class") if reg_rows else ""),
                    "register_registry_status": (reg_rows[0].get("registry_status") if reg_rows else ""),
                    "register_record_count": len(reg_rows),
                    "crosswalk_row_count": len(cw_rows),
                    "findings_presence": (reg_rows[0].get("findings_presence") if reg_rows else ""),
                },
                "observations": sorted(observations, key=lambda o: o.get("call_pc") or ""),
            }
            structural_candidates.append(candidate)

        for index, obs in enumerate(observations):
            readers_writers.append({
                "observation_id": f"{dom}:{norm}:{obs.get('call_pc') or index}",
                "call_pc": obs.get("call_pc", ""),
                "call_form": obs.get("call_form", ""),
                "helper": obs.get("helper", ""),
                "arguments": obs.get("arguments", []),
                "lookup_behavior": obs.get("lookup_behavior", ""),
                "consumer": obs.get("consumer", ""),
                "consumer_role": obs.get("consumer_role", ""),
                "evidence_class": "finding_anchor",
                "source_path": obs.get("source_path", ""),
                "source_anchor": obs.get("source_anchor", ""),
                "observation_count": obs.get("observation_count"),
                "count_status": obs.get("count_status", ""),
                "raw_value": obs.get("raw_value", ""),
            })
        for index, hit in enumerate(sorted(trace_hits, key=lambda h: h.get("trace_id", ""))):
            readers_writers.append({
                "observation_id": f"{dom}:{norm}:{hit['call_pc'] or index}",
                "call_pc": hit["call_pc"],
                "call_form": hit["call_form"],
                "helper": (f"0x{int(hit['helper_ea']):05X}" if isinstance(hit.get("helper_ea"), int) else ""),
                "arguments": [],
                "lookup_behavior": "reader_trace_graph",
                "consumer": "",
                "consumer_role": "",
                "evidence_class": "target_reader_trace",
                "source_path": hit["source_path"],
                "source_anchor": f"trace_id={hit['trace_id']}",
                "observation_count": 1,
                "count_status": "derived_single_site",
                "raw_value": "",
            })
        explicit_domain = query["domain"] != "auto"
        if not observations and not trace_hits and (explicit_domain or (dom, norm) == PROBE_A_ADDRESS):
            probe = "probe_A" if (dom, norm) == PROBE_A_ADDRESS else "readers_writers"
            reason = ("no in-scope anchor in EVIDENCE/READER_TRACE_V0_1 or FINDINGS for this address"
                      if (dom, norm) == PROBE_A_ADDRESS
                      else "no in-scope reader observation in the named sources")
            readers_writers.append({
                "observation_id": f"{dom}:{norm}:none",
                "call_pc": "",
                "call_form": "",
                "helper": "",
                "arguments": [],
                "lookup_behavior": "",
                "consumer": "",
                "consumer_role": "",
                "evidence_class": "none",
                "source_path": "",
                "source_anchor": "",
                "observation_count": None,
                "count_status": "unavailable",
                "raw_value": "",
                "status": "UNAVAILABLE",
                "reason": "no_in_scope_anchor" if (dom, norm) == PROBE_A_ADDRESS else reason,
            })
            source_manifest.append(_source_row(
                f"reader_observations:{dom}:{norm}", pathlib.Path(trace_dir), "UNAVAILABLE",
                "no_in_scope_anchor", 0, "address_space+ea", "target_reader_observation"))
            unresolved.append({
                "probe_id": probe,
                "reason": reason + ("" if (dom, norm) != PROBE_A_ADDRESS
                                    else "; a nearby FFFF85A4 2-axis cell is a different object"),
                "handoff": "WO70059",
            })
        for span in spans:
            axes_conflicts.append({
                "obj_id": f"{dom}:{norm}",
                "axis": "extent",
                "variant_id": f"{span['start']}-{span['end_exclusive']}",
                "end_exclusive": span["end_exclusive"],
                "conflict_flag": len(spans) > 1,
                "source_anchor": "register/crosswalk extent",
            })

        for index, hit in enumerate(xml_hits):
            xml_matches.append({
                "match_id": f"{dom}:{norm}:xml:{index}",
                "source_path": hit["source_path"],
                "source_blob": hit["source_sha256"],
                "address": hit["address"],
                "domain": dom,
                "name": hit["name"],
                "unit": hit["unit"],
                "scaling": hit["scaling"],
                "evidence_class": "target_definition",
                "is_target_proof": False,
            })

        lookup_key = f"0x{int(norm, 16):08X}" if dom == "ram_ea" else norm
        index_rows = findings_rows.get(lookup_key, [])
        index_ids = []
        for row in index_rows:
            for record_id in row["record_ids"] + row["reconciliation_ids"]:
                if record_id not in index_ids:
                    index_ids.append(record_id)
                findings_links.append({
                    "record_id": record_id,
                    "record_class": record_id.split("-")[0],
                    "lookup_source_row": row["lookup_source_row"],
                    "lookup_source_blob": row["lookup_source_blob"],
                    "link_state": "current",
                    "reconciliation_ids": row["reconciliation_ids"],
                })
        if anchor:
            for record_id in anchor.get("register_pointer_ids", []):
                if record_id in index_ids:
                    continue
                findings_links.append({
                    "record_id": record_id,
                    "record_class": "FND",
                    "lookup_source_row": None,
                    "lookup_source_blob": "",
                    "link_state": "stale_register_pointer",
                    "reconciliation_ids": [],
                })
        if index_rows and reg_rows and reg_rows[0].get("pending_work_order"):
            discrepancies.append({
                "between": "register:findings_index",
                "field": "findings_record_ids",
                "left": f"pending_work_order={reg_rows[0]['pending_work_order']}; "
                        f"findings_record_ids={reg_rows[0].get('findings_record_ids', '')}",
                "right": f"index_record_ids={'; '.join(index_ids)}",
                "resolution": "stale_register_pointer: both pointers are emitted; neither source is edited",
            })

        for wo_id, anchor_field in (anchor or {}).get("wo_refs", []):
            pinned = resolve_wo_references(wo_id, root, norm)
            if pinned is None:
                continue
            pinned["quoted_field"] = f"{anchor_field} {pinned['quoted_field']}".strip()
            if pinned not in wo_references:
                wo_references.append(pinned)

        for reason in (anchor or {}).get("unresolved", []):
            unresolved.append({"probe_id": f"anchor:{anchor['anchor_id']}",
                               "reason": reason, "handoff": "WO70059"})

        donor_hits, donor_info = load_reference_index(ref_index, norm)
        if ref_index is not None:
            donor_leads.append({
                "lead_id": f"{dom}:{norm}:reference_index",
                "match_basis": f"address:{norm}",
                "source_sha256": donor_info.get("pin", {}).get("content_sha256", ""),
                "payload_match_key": "",
                "confidence_tier": "donor_address_match" if donor_hits else "donor_no_match",
                "is_target_proof": False,
                "row_count": len(donor_hits),
            })
            for index, hit in enumerate(donor_hits):
                xml_matches.append({
                    "match_id": f"{dom}:{norm}:donor:{index}",
                    "source_path": pathlib.Path(ref_index).as_posix(),
                    "source_blob": donor_info["pin"]["blob_sha"],
                    "address": norm,
                    "domain": dom,
                    "name": hit["name"],
                    "unit": hit["unit"],
                    "scaling": hit["scaling"],
                    "evidence_class": "donor",
                    "is_target_proof": False,
                })
            manifest_pin = donor_info.get("manifest_pin") or {}
            pin = donor_info.get("pin") or {}
            if manifest_pin.get("bytes") and int(manifest_pin["bytes"]) != pin.get("bytes"):
                discrepancies.append({
                    "between": "reference_index:manifest_pin", "field": "bytes",
                    "left": str(manifest_pin["bytes"]), "right": str(pin.get("bytes")),
                    "resolution": "STALE: manifest byte pin disagrees with the present file",
                })
            if manifest_pin.get("sha256") and manifest_pin["sha256"] != pin.get("content_sha256"):
                discrepancies.append({
                    "between": "reference_index:manifest_pin", "field": "sha256",
                    "left": manifest_pin["sha256"], "right": pin.get("content_sha256", ""),
                    "resolution": "STALE: manifest hash pin disagrees with the present file",
                })
            if not donor_hits:
                unresolved.append({
                    "probe_id": "donor_reference_index",
                    "reason": "no exact target join; reference-index rows are donor-only and unlinked",
                    "handoff": "WO70059",
                })

    discrepancies.extend(check_crosswalk_pins(
        [row for rows in crosswalk_rows.values() for row in rows], root))

    if index_dir is not None:
        source_manifest.append(_source_row(
            "el19a_index", pathlib.Path(index_dir),
            "PRESENT" if pathlib.Path(index_dir).is_dir() else "UNAVAILABLE",
            "" if pathlib.Path(index_dir).is_dir() else "index directory absent",
            None, "index", "optional_target_context"))

    unique_findings = []
    seen_findings = set()
    for row in findings_links:
        marker = (row["record_id"], row["link_state"], row["lookup_source_row"])
        if marker in seen_findings:
            continue
        seen_findings.add(marker)
        unique_findings.append(row)
    findings_links = unique_findings

    for section_name, rows, key in (
        ("structural_candidates", structural_candidates, lambda r: (r["identity_key"], r["candidate_id"])),
        ("readers_writers", readers_writers, lambda r: r["observation_id"]),
        ("axes_geometry_conflicts", axes_conflicts, lambda r: (r["obj_id"], r["variant_id"])),
        ("xml_a2l_matches", xml_matches, lambda r: r["match_id"]),
        ("donor_only_leads", donor_leads, lambda r: r["lead_id"]),
        ("findings_links", findings_links, lambda r: (r["record_id"], r["link_state"])),
        ("wo_references", wo_references, lambda r: (r["wo_id"], r["path"], r["line"])),
        ("source_discrepancies", discrepancies,
         lambda r: (r["between"], r["field"], str(r["left"]), str(r["right"]))),
        ("unresolved", unresolved, lambda r: (r["probe_id"], r["reason"])),
    ):
        rows.sort(key=key)
    source_manifest.sort(key=lambda r: r["source_id"])

    input_payload = {
        "address": address,
        "domain": domain,
        "query": query,
        "sources": [{k: row.get(k) for k in
                     ("source_id", "path", "content_sha256", "status", "cardinality")}
                    for row in source_manifest],
    }
    input_sha256 = _sha256(json.dumps(input_payload, sort_keys=True,
                                      separators=(",", ":")).encode("utf-8"))
    run_id = f"run:{TOOL_NAME}#{TOOL_VERSION}#{input_sha256}"
    envelope = {
        "spec_id": SPEC_ID,
        "output_schema_version": OUTPUT_SCHEMA_VERSION,
        "dossier_contract_version": DOSSIER_CONTRACT_VERSION,
        "run": {
            "run_id": run_id,
            "tool": TOOL_NAME,
            "tool_version": TOOL_VERSION,
            "input_sha256": input_sha256,
            "tool_source_sha256": _tool_source_sha256(),
            "argv": list(argv or []),
            "python_version": platform.python_version(),
            "deterministic_id": "",
        },
    }
    output: Dict[str, Any] = {
        "envelope": envelope,
        "query": {
            "raw": query["raw"],
            "domain": query["domain"],
            "normalized_value": query["normalized_value"],
            "resolution_status": query["resolution_status"],
            "reason": "; ".join(query["reason"]),
            "candidates": query["candidates"],
        },
        "rom_identity": rom_row,
        "address_space": (_address_space_fields(targets[0]["domain"], targets[0]["normalized_value"])
                          if targets else {
                              "file_offset": None, "ea": None, "ram_address": None,
                              "address_domain": query["domain"],
                              "translation_provenance": "no domain resolved",
                              "resolution_status": "unresolved"}),
        "source_manifest": source_manifest,
        "structural_candidates": structural_candidates,
        "readers_writers": readers_writers,
        "axes_geometry_conflicts": axes_conflicts,
        "xml_a2l_matches": xml_matches,
        "donor_only_leads": donor_leads,
        "findings_links": findings_links,
        "wo_references": wo_references,
        "source_discrepancies": discrepancies,
        "unresolved": unresolved,
    }
    envelope["run"]["deterministic_id"] = deterministic_id(run_id, output)
    return output


def _parse_extent(text: str) -> Optional[dict]:
    """Convert an inclusive rendered extent to the canonical half-open span (D5)."""
    m = re.search(r"0[xX]([0-9A-Fa-f]+)\s*-\s*0[xX]([0-9A-Fa-f]+)", text or "")
    if not m:
        return None
    start = int(m.group(1), 16)
    end_inclusive = int(m.group(2), 16)
    width = max(5, len(f"{start:X}"))
    return {"start": f"0x{start:0{width}X}",
            "end_exclusive": f"0x{end_inclusive + 1:0{width}X}"}


SCALAR_SECTIONS = ("envelope", "query", "rom_identity", "address_space")
LIST_SECTIONS = ("source_manifest", "structural_candidates", "readers_writers",
                 "axes_geometry_conflicts", "xml_a2l_matches", "donor_only_leads",
                 "findings_links", "wo_references", "source_discrepancies", "unresolved")


def render_json(doc: Dict[str, Any], pretty: bool = False) -> str:
    if pretty:
        return json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"


def render_jsonl(doc: Dict[str, Any]) -> str:
    lines: List[str] = []
    for section in SCALAR_SECTIONS:
        lines.append(json.dumps({"section": section, "value": doc[section]},
                                sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    for section in LIST_SECTIONS:
        rows = doc.get(section) or []
        if not rows:
            lines.append(json.dumps({"section": section, "index": 0, "value": None},
                                    sort_keys=True, separators=(",", ":"), ensure_ascii=False))
            continue
        for index, row in enumerate(rows):
            lines.append(json.dumps({"section": section, "index": index, "value": row},
                                    sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    return "\n".join(lines) + "\n"


TSV_COLUMNS = ("spec_id", "section", "index", "key", "status", "detail")


def render_tsv(doc: Dict[str, Any]) -> str:
    """Derived review view only; the JSON dossier stays canonical (D4)."""
    spec = doc["envelope"]["spec_id"]
    out = ["	".join(["spec_id=" + spec] + list(TSV_COLUMNS[1:]))]
    for section in LIST_SECTIONS:
        for index, row in enumerate(doc.get(section) or []):
            key = (row.get("candidate_id") or row.get("source_id") or row.get("observation_id")
                   or row.get("match_id") or row.get("lead_id") or row.get("record_id")
                   or row.get("wo_id") or row.get("probe_id") or f"{row.get('between', '')}:"
                   f"{row.get('field', '')}")
            status = row.get("status") or row.get("link_state") or row.get("resolution") or ""
            detail = json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            out.append("\t".join([spec, section, str(index), str(key), str(status), detail]))
    return "\n".join(out) + "\n"


def build_from_args(args: Any, root: pathlib.Path) -> Dict[str, Any]:
    xml = args.xml
    if xml is not None and isinstance(xml, str):
        xml = [xml]
    return build_dossier(
        args.address,
        root=root,
        domain=getattr(args, "domain", "auto") or "auto",
        rom=pathlib.Path(args.rom) if getattr(args, "rom", None) else None,
        expected_rom_sha256=getattr(args, "expected_rom_sha256", None) or EL19A_PINNED_SHA256,
        register=pathlib.Path(args.register) if getattr(args, "register", None) else None,
        crosswalk=pathlib.Path(args.crosswalk) if getattr(args, "crosswalk", None) else None,
        reader_trace_dir=(pathlib.Path(args.reader_trace_dir)
                          if getattr(args, "reader_trace_dir", None) else None),
        xml=xml,
        ref_index=pathlib.Path(args.ref_index) if getattr(args, "ref_index", None) else None,
        index_dir=pathlib.Path(args.index_dir) if getattr(args, "index_dir", None) else None,
        argv=list(getattr(args, "argv", []) or []),
    )


def emit(doc: Dict[str, Any], *, as_jsonl: bool = False, as_tsv: bool = False,
         pretty: bool = False, json_out: Optional[str] = None) -> None:
    if as_tsv:
        text = render_tsv(doc)
    elif as_jsonl:
        text = render_jsonl(doc)
    else:
        text = render_json(doc, pretty)
    if json_out:
        pathlib.Path(json_out).write_text(text, encoding="utf-8", newline="\n")
    else:
        # Emit UTF-8 bytes explicitly so output never depends on the console locale.
        stream = getattr(sys.stdout, "buffer", None)
        if stream is not None:
            stream.write(text.encode("utf-8"))
            stream.flush()
        else:
            sys.stdout.write(text)


def dossier_main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="nissan_sh705x_workbench.py dossier",
        description="Read-only address dossier (spec:sh705x-workbench-dossier-v1.0.0)")
    parser.add_argument("address", help="ADDRESS: file:/off:/rom:/ea:/ram: prefixed, or bare hex")
    parser.add_argument("--domain", default="auto",
                        choices=["auto", "file_offset", "rom_ea", "ram_ea"])
    parser.add_argument("--rom", help="Target ROM image (default EVIDENCE/VERSA f501.bin)")
    parser.add_argument("--expected-rom-sha256", default=EL19A_PINNED_SHA256)
    parser.add_argument("--register", help="Canonical address register JSON")
    parser.add_argument("--crosswalk", help="Address source crosswalk TSV")
    parser.add_argument("--reader-trace-dir", help="Pinned reader-trace directory")
    parser.add_argument("--xml", nargs="*", help="Target XML definitions")
    parser.add_argument("--ref-index", help="Optional donor reference index")
    parser.add_argument("--index-dir", help="Optional hash-validated EL19A INDEX directory")
    parser.add_argument("--root", default=".", help="Repository root for default paths")
    parser.add_argument("--json-out", help="Write output to this path instead of stdout")
    parser.add_argument("--jsonl", action="store_true", help="One JSON line per section/row")
    parser.add_argument("--tsv", action="store_true", help="Derived TSV review view (header carries spec_id)")
    parser.add_argument("--pretty", action="store_true", help="Indented JSON on stdout")
    args = parser.parse_args(argv)
    args.argv = list(argv if argv is not None else sys.argv[1:])
    doc = build_from_args(args, pathlib.Path(args.root))
    emit(doc, as_jsonl=args.jsonl, as_tsv=args.tsv, pretty=args.pretty,
         json_out=args.json_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(dossier_main())
