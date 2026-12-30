#!/usr/bin/env python3
"""Build the source-preserving EL19A master cross-reference pool.

Read-only with respect to source material. All generated files are written only
under REFERENCE_POOL/generated (or --out). Uses the repository's canonical
relational A2L, XDF and WinOLS/DAMOS parsers; donor matches stay hypotheses.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "lib"))

from tools.romraider_ref_index import (  # noqa: E402
    collect_xml_documents,
    parse_a2l_bytes_relational,
    PARSER_VERSION as A2L_PARSER_VERSION,
)
from romtool.nissan_xdf import parse_xdf  # noqa: E402
import parse_1tv1b_damos as damos  # noqa: E402

SOURCE_SUFFIXES = {".a2l", ".xdf", ".ols", ".pdf", ".html", ".xml"}
ARCHIVE_MEMBER_SUFFIXES = {".a2l", ".xdf", ".ols", ".xml", ".pdf", ".html"}
SKIP_PARTS = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache", "tests"}
DDT_NAME = "EMS3110_RD9_xxx_X95_L38_B32_L43_X91_V19_20141105T123845.json"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob_sha1(raw: bytes) -> str:
    header = f"blob {len(raw)}\0".encode("ascii")
    return hashlib.sha1(header + raw).hexdigest()


def source_id(raw: bytes) -> str:
    return "sha256:" + sha256(raw)


def jsonable(value: Any) -> Any:
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    return value


def dump_jsonl_gz(path: Path, rows: Iterable[dict]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with gzip.open(path, "wt", encoding="utf-8", newline="") as fh:
        for row in rows:
            fh.write(json.dumps(jsonable(row), ensure_ascii=False, sort_keys=True) + "\n")
            count += 1
    return count


def write_tsv(path: Path, columns: list[str], rows: Iterable[dict]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in columns})
            count += 1
    return count


def ignored(path: Path) -> bool:
    return any(part in SKIP_PARTS for part in path.parts)


def walk_files(root: Path) -> list[Path]:
    return sorted((p for p in root.rglob("*") if p.is_file() and not ignored(p)), key=lambda p: p.as_posix().casefold())


ARCHIVE_SCAN_ERRORS: list[dict] = []


def is_container_path(path: Path) -> bool:
    name = path.name.casefold()
    return name.endswith((".zip", ".7z", ".rar", ".tar", ".tar.gz", ".tgz"))


def iter_archive_members(files: list[Path], wanted_suffix: str) -> Iterable[tuple[str, bytes]]:
    """Read matching members from ZIP plus libarchive-supported RAR/7z/tar containers."""
    bsdtar = shutil.which("bsdtar")
    for path in files:
        if not is_container_path(path):
            continue
        archive_name = path.relative_to(ROOT).as_posix()
        if path.suffix.casefold() == ".zip":
            try:
                with zipfile.ZipFile(path) as zf:
                    for name in sorted(zf.namelist()):
                        if Path(name).suffix.casefold() == wanted_suffix and not name.endswith("/"):
                            try:
                                yield f"{archive_name}!{name}", zf.read(name)
                            except Exception as exc:
                                ARCHIVE_SCAN_ERRORS.append({
                                    "path": f"{archive_name}!{name}",
                                    "format": "ARCHIVE_MEMBER",
                                    "error": repr(exc),
                                })
            except (OSError, zipfile.BadZipFile) as exc:
                ARCHIVE_SCAN_ERRORS.append({
                    "path": archive_name, "format": "ARCHIVE",
                    "error": repr(exc),
                })
            continue

        if not bsdtar:
            ARCHIVE_SCAN_ERRORS.append({
                "path": archive_name, "format": "ARCHIVE",
                "error": "bsdtar not installed; non-ZIP container not inspected",
            })
            continue
        listing = subprocess.run(
            [bsdtar, "-tf", str(path)], capture_output=True, check=False
        )
        if listing.returncode != 0:
            ARCHIVE_SCAN_ERRORS.append({
                "path": archive_name, "format": "ARCHIVE",
                "error": listing.stderr.decode("utf-8", errors="replace")[:1200],
            })
            continue
        names = listing.stdout.decode("utf-8", errors="replace").splitlines()
        for name in sorted(names):
            if not name or name.endswith("/") or Path(name).suffix.casefold() != wanted_suffix:
                continue
            extracted = subprocess.run(
                [bsdtar, "-xOf", str(path), name],
                capture_output=True, check=False,
            )
            if extracted.returncode == 0:
                yield f"{archive_name}!{name}", extracted.stdout
            else:
                ARCHIVE_SCAN_ERRORS.append({
                    "path": f"{archive_name}!{name}",
                    "format": "ARCHIVE_MEMBER",
                    "error": extracted.stderr.decode("utf-8", errors="replace")[:1200],
                })


def iter_loose_and_archived(files: list[Path], suffix: str) -> Iterable[tuple[str, bytes]]:
    for path in files:
        if path.suffix.casefold() == suffix:
            yield path.relative_to(ROOT).as_posix(), path.read_bytes()
    yield from iter_archive_members(files, suffix)


def iter_a2l_inputs(files: list[Path]) -> Iterable[tuple[str, bytes]]:
    yield from iter_loose_and_archived(files, ".a2l")


def iter_ols_inputs(files: list[Path]) -> Iterable[tuple[str, bytes]]:
    yield from iter_loose_and_archived(files, ".ols")


def iter_xdf_inputs(files: list[Path]) -> Iterable[tuple[str, bytes]]:
    yield from iter_loose_and_archived(files, ".xdf")


def iter_pdf_inputs(files: list[Path]) -> Iterable[tuple[str, bytes]]:
    yield from iter_loose_and_archived(files, ".pdf")


def add_source(source_rows: dict, aliases: list, path: str, raw: bytes, file_kind: str) -> str:
    sid = source_id(raw)
    digest = sha256(raw)
    row = source_rows.setdefault(sid, {
        "source_id": sid,
        "sha256": digest,
        "git_blob_sha1": git_blob_sha1(raw),
        "bytes": len(raw),
        "file_kind": file_kind,
        "canonical_path": path,
        "alias_count": 0,
        "_path_set": set(),
    })
    if path not in row["_path_set"]:
        row["_path_set"].add(path)
        row["alias_count"] += 1
        aliases.append({
            "source_id": sid,
            "path_or_archive_member": path,
            "file_kind": file_kind,
            "is_canonical_path": "YES" if row["canonical_path"] == path else "NO",
        })
    return sid


def emit_xref_groups(symbols: list[dict], out_path: Path, members_path: Path) -> tuple[int, int]:
    by_name: dict[str, list[dict]] = defaultdict(list)
    by_addr: dict[str, list[dict]] = defaultdict(list)
    for s in symbols:
        name = str(s.get("name") or s.get("symbol") or s.get("title") or "").strip()
        if name:
            by_name[re.sub(r"\s+", " ", name).casefold()].append(s)
        addr = s.get("address")
        if addr is None:
            addr = s.get("storage_address")
        if addr is None:
            addr = s.get("storageaddress")
        if addr is None:
            addr = s.get("z_addr")
        if isinstance(addr, str):
            try:
                addr = int(addr, 0) if addr.lower().startswith("0x") else int(addr, 16)
            except ValueError:
                addr = None
        if isinstance(addr, int):
            # Exact numeric coincidence only; address spaces are never unified here.
            by_addr[f"{addr:X}"].append(s)

    group_rows = []
    member_rows = []
    for kind, mapping in (("NAME_TOKEN_MATCH", by_name), ("NUMERIC_ADDRESS_COLLISION", by_addr)):
        for key, members in mapping.items():
            distinct_sources = sorted({m["source_id"] for m in members})
            if len(distinct_sources) < 2:
                continue
            group_id = f"{kind}:{hashlib.sha256(key.encode()).hexdigest()[:16]}"
            group_rows.append({
                "xref_group_id": group_id,
                "relation_type": kind,
                "match_key": key,
                "member_count": len(members),
                "distinct_source_count": len(distinct_sources),
                "evidence_class": "CANDIDATE_CROSS_REFERENCE",
                "is_target_proof": "FALSE",
                "interpretation": (
                    "Name agreement is a search lead, not semantic equivalence."
                    if kind == "NAME_TOKEN_MATCH"
                    else "Identical numeric address in independent address spaces; not an address translation."
                ),
            })
            for m in members:
                addr = m.get("address")
                if addr is None:
                    addr = m.get("storage_address")
                if addr is None:
                    addr = m.get("storageaddress")
                if addr is None:
                    addr = m.get("z_addr")
                if isinstance(addr, int):
                    addr = f"0x{addr:X}"
                member_rows.append({
                    "xref_group_id": group_id,
                    "source_id": m.get("source_id", ""),
                    "source_path": m.get("source_path", ""),
                    "record_id": m.get("symbol_id") or m.get("record_id") or m.get("xmlid") or m.get("rec_idx") or m.get("record_key") or "",
                    "record_kind": m.get("record_kind") or m.get("char_type") or m.get("kind") or "",
                    "name": m.get("name") or m.get("symbol") or m.get("title") or "",
                    "address": addr if addr is not None else "",
                    "address_space": m.get("address_space", ""),
                    "unit": m.get("unit") or m.get("z_unit") or "",
                    "compu_method": m.get("compu_method") or "",
                })
    group_count = write_tsv(out_path, [
        "xref_group_id", "relation_type", "match_key", "member_count",
        "distinct_source_count", "evidence_class", "is_target_proof", "interpretation",
    ], group_rows)
    member_count = write_tsv(members_path, [
        "xref_group_id", "source_id", "source_path", "record_id", "record_kind",
        "name", "address", "address_space", "unit", "compu_method",
    ], member_rows)
    return group_count, member_count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT / "REFERENCE_POOL" / "generated")
    args = parser.parse_args()
    root = args.root.resolve()
    out = args.out.resolve()
    if root != ROOT:
        # The parser imports are pinned to this checked-out repository.
        raise SystemExit(f"--root must be repository root {ROOT}, got {root}")

    files = walk_files(root)
    source_rows: dict[str, dict] = {}
    aliases: list[dict] = []
    parse_errors: list[dict] = []
    all_symbols: list[dict] = []
    all_compu_methods: list[dict] = []

    # Inventory primary source formats and zip containers.
    for path in files:
        suffix = path.suffix.casefold()
        if suffix in SOURCE_SUFFIXES or is_container_path(path) or path.name == DDT_NAME:
            kind = "archive" if is_container_path(path) else ("DDT_JSON" if path.name == DDT_NAME else suffix.lstrip(".").upper())
            add_source(source_rows, aliases, path.relative_to(root).as_posix(), path.read_bytes(), kind)

    # A2L: preserve all declarations, duplicate addresses and native function/group links.
    a2l_count = 0
    seen_a2l_hashes: set[str] = set()
    for source_path, raw in iter_a2l_inputs(files):
        digest = sha256(raw)
        if digest in seen_a2l_hashes:
            add_source(source_rows, aliases, source_path, raw, "A2L")
            continue
        seen_a2l_hashes.add(digest)
        sid = add_source(source_rows, aliases, source_path, raw, "A2L")
        try:
            rec = parse_a2l_bytes_relational(raw, source_path=source_path)
            for symbol in rec.get("symbols", []):
                row = {
                    **symbol,
                    "source_id": sid,
                    "source_path": source_path,
                    "a2l_source_id": rec.get("source_id"),
                    "evidence_class": "DONOR_A2L_DECLARATION",
                    "is_target_proof": False,
                }
                all_symbols.append(row)
            for method in rec.get("compu_methods", {}).values():
                method_row = {
                    **method,
                    "source_id": sid,
                    "source_path": source_path,
                    "a2l_source_id": rec.get("source_id"),
                    "evidence_class": "DONOR_A2L_COMPU_METHOD",
                    "is_target_proof": False,
                }
                all_compu_methods.append(method_row)
            a2l_count += 1
        except Exception as exc:
            parse_errors.append({"path": source_path, "format": "A2L", "error": repr(exc)})

    a2l_rows = [s for s in all_symbols if s.get("record_kind") in {"CHARACTERISTIC", "AXIS_PTS", "MEASUREMENT"}]
    a2l_jsonl = dump_jsonl_gz(out / "a2l_declarations.jsonl.gz", a2l_rows)
    a2l_compu_method_jsonl = dump_jsonl_gz(out / "a2l_compu_methods.jsonl.gz", all_compu_methods)

    # XDF: typed tables/constants/flags, storage placements, axis data, equations and categories.
    xdf_rows: list[dict] = []
    seen_xdf_hashes: set[str] = set()
    xdf_count = 0
    for source_path, raw in iter_xdf_inputs(files):
        digest = sha256(raw)
        if digest in seen_xdf_hashes:
            add_source(source_rows, aliases, source_path, raw, "XDF")
            continue
        seen_xdf_hashes.add(digest)
        sid = add_source(source_rows, aliases, source_path, raw, "XDF")
        try:
            # Parser operates on paths; materialize exact bytes in a temporary in-memory file is
            # deliberately avoided. XDF sources in this repository are UTF-8 text files.
            import xml.etree.ElementTree as ET
            text = raw.decode("utf-8", errors="replace")
            text = re.sub(r"^\s*<!--.*?-->\s*", "", text, count=1, flags=re.S)
            tree = ET.fromstring(text)
            header = tree.find("XDFHEADER")
            if header is None:
                raise ValueError("Missing XDFHEADER")
            # Use the canonical parser's dataclass schema on an ephemeral file path.
            import tempfile
            with tempfile.NamedTemporaryFile("w", suffix=".xdf", encoding="utf-8", delete=False) as tmp:
                tmp.write(text)
                temp_name = tmp.name
            try:
                parsed = parse_xdf(temp_name)
            finally:
                Path(temp_name).unlink(missing_ok=True)
            meta = {k: parsed.get(k) for k in ("fileversion", "deftitle", "base_offset", "base_subtract")}
            for item in parsed.get("items", []):
                xdf_rows.append({
                    **item.to_dict(),
                    "source_id": sid,
                    "source_path": source_path,
                    "source_metadata": meta,
                    "evidence_class": "DONOR_OR_TARGET_XDF_METADATA",
                    "is_target_proof": False,
                })
            xdf_count += 1
        except Exception as exc:
            parse_errors.append({"path": source_path, "format": "XDF", "error": repr(exc)})
    xdf_jsonl = dump_jsonl_gz(out / "xdf_items.jsonl.gz", xdf_rows)

    # WinOLS: decode embedded DAMOS records with the existing SH7058-aware parser.
    ols_rows: list[dict] = []
    seen_ols_hashes: set[str] = set()
    ols_count = 0
    for source_path, raw in iter_ols_inputs(files):
        digest = sha256(raw)
        if digest in seen_ols_hashes:
            add_source(source_rows, aliases, source_path, raw, "WinOLS")
            continue
        seen_ols_hashes.add(digest)
        sid = add_source(source_rows, aliases, source_path, raw, "WinOLS")
        try:
            entries, _rom, meta = damos.parse_winols_damos(raw)
            for entry in entries:
                row = jsonable(entry)
                row.update({
                    "source_id": sid,
                    "source_path": source_path,
                    "container_meta": meta,
                    "evidence_class": "DONOR_DAMOS_HYPOTHESIS",
                    "is_target_proof": False,
                })
                ols_rows.append(row)
            ols_count += 1
        except Exception as exc:
            parse_errors.append({"path": source_path, "format": "WinOLS", "error": repr(exc)})
    ols_jsonl = dump_jsonl_gz(out / "ols_damos_records.jsonl.gz", ols_rows)

    # The EMS3110 DDT4All JSON is diagnostic metadata, not calibration data.
    ddt_rows: list[dict] = []
    for path in files:
        if path.name != DDT_NAME:
            continue
        sid = source_id(path.read_bytes())
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            for section in ("autoidents", "data", "requests", "devices"):
                values = d.get(section, {})
                if isinstance(values, dict):
                    for key, value in values.items():
                        ddt_rows.append({
                            "source_id": sid,
                            "source_path": path.relative_to(root).as_posix(),
                            "section": section,
                            "record_key": str(key),
                            "record_name": value.get("name", str(key)) if isinstance(value, dict) else str(key),
                            "record": value,
                            "evidence_class": "DIAGNOSTIC_SCHEMA_METADATA",
                            "is_target_proof": False,
                        })
                elif isinstance(values, list):
                    for index, value in enumerate(values):
                        ddt_rows.append({
                            "source_id": sid,
                            "source_path": path.relative_to(root).as_posix(),
                            "section": section,
                            "record_key": str(index),
                            "record_name": value.get("name", str(index)) if isinstance(value, dict) else str(index),
                            "record": value,
                            "evidence_class": "DIAGNOSTIC_SCHEMA_METADATA",
                            "is_target_proof": False,
                        })
        except Exception as exc:
            parse_errors.append({"path": path.relative_to(root).as_posix(), "format": "DDT_JSON", "error": repr(exc)})
    ddt_jsonl = dump_jsonl_gz(out / "ems3110_ddt_records.jsonl.gz", ddt_rows)

    # RomRaider XML corpus: retain all documents, duplicate declarations, scaling and nested axes.
    xml_docs = []
    xml_count = 0
    try:
        xml_docs = collect_xml_documents([root], resolve_inheritance=True)
        xml_count = len(xml_docs)
        dump_jsonl_gz(out / "romraider_xml_documents.jsonl.gz", xml_docs)
    except Exception as exc:
        parse_errors.append({"path": ".", "format": "RomRaider XML corpus", "error": repr(exc)})

    # Page-level searchable text for local PDFs. Blank pages are explicitly tagged for OCR review.
    pdf_page_rows = []
    pdf_term_pages: dict[tuple[str, str], set[int]] = defaultdict(set)
    seen_pdf_hashes: set[str] = set()
    pdf_source_paths: dict[str, str] = {}
    pdf_unique_count = 0
    pdf_no_text_pages = 0
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        for source_path, raw in iter_pdf_inputs(files):
            digest = sha256(raw)
            sid = add_source(source_rows, aliases, source_path, raw, "PDF")
            pdf_source_paths[sid] = source_path
            if digest in seen_pdf_hashes:
                continue
            seen_pdf_hashes.add(digest)
            try:
                proc = subprocess.run(
                    [pdftotext, "-layout", "-enc", "UTF-8", "-", "-"],
                    input=raw, capture_output=True, check=False,
                )
                if proc.returncode != 0:
                    raise RuntimeError(proc.stderr.decode("utf-8", errors="replace")[:1000])
                extracted = proc.stdout.decode("utf-8", errors="replace")
                pages = extracted.split("\f")
                if pages and not pages[-1].strip():
                    pages.pop()
                pdf_unique_count += 1
                for page_no, page_text in enumerate(pages, start=1):
                    page_text = page_text.strip()
                    status = "TEXT" if page_text else "NO_TEXT_REQUIRES_OCR_REVIEW"
                    if not page_text:
                        pdf_no_text_pages += 1
                    pdf_page_rows.append({
                        "source_id": sid,
                        "source_path": source_path,
                        "page_number": page_no,
                        "text_status": status,
                        "text": page_text,
                    })
                    for match in re.finditer(r"(?u)\b[\w][\w.+/#-]{2,}\b", page_text):
                        term = match.group(0).casefold().strip("._-+/#")
                        if len(term) >= 3 and not term.isdigit():
                            pdf_term_pages[(term, sid)].add(page_no)
            except Exception as exc:
                parse_errors.append({"path": source_path, "format": "PDF", "error": repr(exc)})
    else:
        parse_errors.append({"path": ".", "format": "PDF", "error": "pdftotext executable not found; install poppler-utils"})

    pdf_page_count = dump_jsonl_gz(out / "pdf_text_pages.jsonl.gz", pdf_page_rows)
    pdf_term_rows = [{
        "term": term, "source_id": sid,
        "source_path": pdf_source_paths.get(sid, ""),
        "page_numbers": ",".join(str(p) for p in sorted(pages)),
    } for (term, sid), pages in sorted(pdf_term_pages.items())]
    pdf_term_count = write_tsv(out / "pdf_term_index.tsv", [
        "term", "source_id", "source_path", "page_numbers"
    ], pdf_term_rows)

    # Guide headings are a navigable section index; full source remains in the original HTML/PDF.
    guide_rows = []
    guide_path = root / "19BE2A_tuning_guide.html"
    if guide_path.exists():
        html = guide_path.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"<h([1-6])[^>]*>([\s\S]*?)</h\1>", html, re.I):
            title = re.sub(r"<[^>]*>", " ", match.group(2))
            title = re.sub(r"\s+", " ", title).strip()
            guide_rows.append({
                "section_number": len(guide_rows),
                "heading_level": match.group(1),
                "title": title,
                "source_path": "19BE2A_tuning_guide.html",
                "source_id": source_id(guide_path.read_bytes()),
                "application_boundary": "VQ40DE / 19BE2A donor guide; not EL19A proof",
            })
    guide_count = write_tsv(out / "19be2a_guide_sections.tsv", [
        "section_number", "heading_level", "title", "source_path", "source_id", "application_boundary"
    ], guide_rows)

    # Flat searchable symbol table used only to build conservative name/address grouping indexes.
    xdf_symbols = []
    for r in xdf_rows:
        z = r.get("z") or {}
        if isinstance(z, dict):
            address = z.get("address")
            try:
                address = int(address, 16) if isinstance(address, str) else address
            except ValueError:
                address = None
        else:
            address = None
        xdf_symbols.append({
            "source_id": r["source_id"], "source_path": r["source_path"],
            "name": r.get("core_title") or r.get("title"), "address": address,
            "record_kind": "XDF_" + str(r.get("kind", "")),
            "address_space": "XDF_RAW_ROM_ADDRESS",
        })
    ols_symbols = [{
        "source_id": r["source_id"], "source_path": r["source_path"],
        "name": r.get("symbol"), "address": r.get("z_addr"),
        "record_kind": str(r.get("entry_kind", "DAMOS")),
        "address_space": r.get("mem_space", "DAMOS"),
    } for r in ols_rows]
    xml_symbols = []
    for doc in xml_docs:
        doc_sha = str(doc.get("source_sha256") or "")
        for table in doc.get("tables", []):
            xml_symbols.append({
                "source_id": "sha256:" + doc_sha if doc_sha else "xml:" + str(doc.get("doc_id", "")),
                "source_path": doc.get("source_path", ""),
                "name": table.get("name", ""),
                "address": table.get("storageaddress"),
                "record_kind": "ROMRAIDER_XML_TABLE",
                "address_space": "ROMRAIDER_DECLARED_ROM_ADDRESS",
            })
    ddt_symbols = [{
        "source_id": r["source_id"], "source_path": r["source_path"],
        "name": r.get("record_name"), "address": None,
        "record_kind": "DDT_" + r.get("section", ""),
        "address_space": "DIAGNOSTIC_IDENTIFIER_NAMESPACE",
    } for r in ddt_rows]
    xref_symbols = a2l_rows + xdf_symbols + ols_symbols + xml_symbols + ddt_symbols
    xref_groups, xref_group_members = emit_xref_groups(
        xref_symbols, out / "xref_groups.tsv", out / "xref_group_members.tsv"
    )

    # Inventory written after all embedded archive members are added.
    inventory = [
        {k: v for k, v in row.items() if k != "_path_set"}
        for row in source_rows.values()
    ]
    inventory.sort(key=lambda x: (x["file_kind"], x["canonical_path"].casefold()))
    aliases.sort(key=lambda x: (x["source_id"], x["path_or_archive_member"].casefold()))
    write_tsv(out / "source_registry.tsv", [
        "source_id", "sha256", "git_blob_sha1", "bytes", "file_kind", "canonical_path", "alias_count"
    ], inventory)
    write_tsv(out / "source_aliases.tsv", [
        "source_id", "path_or_archive_member", "file_kind", "is_canonical_path"
    ], aliases)
    parse_errors.extend(ARCHIVE_SCAN_ERRORS)
    if parse_errors:
        dump_jsonl_gz(out / "parse_errors.jsonl.gz", parse_errors)

    manifest = {
        "schema": "el19a-master-xref-pool-v1",
        "a2l_parser_version": A2L_PARSER_VERSION,
        "target_authority": {
            "rom": "VERSA f501.bin",
            "fid": "8CMCKRN5",
            "processor": "SH7058 / SH705822N",
            "sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        },
        "source_content_count": len(source_rows),
        "source_path_alias_count": len(aliases),
        "a2l_unique_parsed_files": a2l_count,
        "a2l_declarations": a2l_jsonl,
        "a2l_compu_methods": a2l_compu_method_jsonl,
        "xdf_unique_parsed_files": xdf_count,
        "xdf_items": xdf_jsonl,
        "winols_unique_parsed_files": ols_count,
        "winols_damos_records": ols_jsonl,
        "ems3110_diagnostic_records": ddt_jsonl,
        "romraider_xml_documents": xml_count,
        "guide_sections": guide_count,
        "pdf_unique_parsed_files": pdf_unique_count,
        "pdf_text_pages": pdf_page_count,
        "pdf_pages_without_text": pdf_no_text_pages,
        "pdf_term_index_rows": pdf_term_count,
        "xref_groups": xref_groups,
        "xref_group_members": xref_group_members,
        "archive_container_count": sum(1 for p in files if is_container_path(p)),
        "archive_scan_error_count": len(ARCHIVE_SCAN_ERRORS),
        "parse_error_count": len(parse_errors),
        "parser_sources": {
            "a2l": "tools/romraider_ref_index.py::parse_a2l_bytes_relational",
            "xdf": "lib/romtool/nissan_xdf.py::parse_xdf",
            "ols": "tools/parse_1tv1b_damos.py::parse_winols_damos",
            "romraider_xml": "tools/romraider_ref_index.py::collect_xml_documents",
        },
        "boundaries": [
            "A2L/WinOLS/XDF records remain source-scoped donor or definition metadata.",
            "Identical names are not semantic identity; identical numeric addresses are not address translation.",
            "M4R-746 and M4R-712 are correlated variants, not independent confirmations.",
            "V4Y713 SH7058FCC and Juke/V6 SH7058RFCC remain separate hardware/application families.",
            "19BE2A is a VQ40DE donor; its labels, units and values do not transfer to EL19A MR18DE.",
            "DDT4All EMS3110 JSON is diagnostic schema metadata, not a calibration surface source.",
            "PDF text is extracted page-by-page; blank pages are tagged NO_TEXT_REQUIRES_OCR_REVIEW and no OCR is run automatically.",
            "ZIP, RAR, 7z, tar and tar.gz containers are inventoried; matching members are read from ZIP and through bsdtar for other supported formats. Unsupported archive/member errors are logged.",
            "Patents and EcuTek online manuals are represented in REFERENCE_POOL/external_references.tsv; design disclosures are architecture context only.",
        ],
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
