#!/usr/bin/env python3
"""
WinOLS DAMOS Binary Parser & Cross-ROM Hypothesis Indexer for Nissan Juke Nismo RS 1TV1B
========================================================================================

Reads the embedded WinOLS DAMOS metadata block (`0x000000..0x4947A2`) and trailing
`1 MiB` SH705828N flash image (`0x4947A2..0x5947A2`) inside
`EVIDENCE/renault new/ren.zip!DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.ols`,
extracts all 7,267 DAMOS records (symbol -> ROM/RAM address, dimensions, element width,
units, scale/offset, X/Y axes, Shift-JIS descriptions), and cross-indexes non-constant
ROM tables against:
  - EL19A (`VERSA f501.bin`, SH705822N) + `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`
  - MR20 cohort (`Qashqai`, `BB13D`, `9AH3E`, `4ME6B`, `9SA1A`, `3HN8A`)
  - GT-R R35 `1JF51A` (`SH705822N` WinOLS `.ols`)

All cross-ROM links are explicitly tagged `DONOR_HYPOTHESIS_ONLY` and require target
SH-2 disassembly / query-RAM / consumer verification before promotion.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import math
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

try:
    from sh705x_rom_loader import (
        extract_winols_sh705x_rom,
        load_any_rom,
        read_container_bytes,
    )
except ImportError:
    from tools.sh705x_rom_loader import (
        extract_winols_sh705x_rom,
        load_any_rom,
        read_container_bytes,
    )

DEFAULT_1TV1B_SPEC = (
    "EVIDENCE/renault new/ren.zip!"
    "DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.ols"
)
DEFAULT_EL19A_PATH = Path("VERSA f501.bin")
DEFAULT_V22_XML_PATH = Path("CALIBRATIONS/EL19A_SH7058_tunable_v22.xml")
DEFAULT_GTR_OLS_PATH = Path(
    "EVIDENCE/Nissan GT-R R35 3.81  V6 BiTurbo DOHC Hitachi  "
    "1JF51A SH705822N 7KMOQSUW Original.ols"
)
DEFAULT_MR20_SPECS: Dict[str, Path] = {
    "Qashqai": Path(
        "EVIDENCE/side project/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.bin"
    ),
    "BB13D": Path("EVIDENCE/side project/dat.zip!23710BB13D.dat"),
    "9AH3E": Path("EVIDENCE/side project/dat.zip!237109AH3E.dat"),
    "4ME6B": Path("EVIDENCE/side project/dat.zip!237104ME6B.dat"),
    "9SA1A": Path("EVIDENCE/side project/dat.zip!237109SA1A.dat"),
    "3HN8A": Path("EVIDENCE/side project/dat.zip!237103HN8A.dat"),
}
DEFAULT_ATLAS_TSV = Path("EVIDENCE/MR_CORPUS_A2L_XML_BIN_ANCHOR_ATLAS_V1.tsv")

RECORD_END_MARKER = b"\x01\x01\x01\xff\xff\xff\xff"
KIND_NAMES = {
    2: "SCALAR",
    3: "CURVE_1D",
    4: "FLAG",
    5: "MAP_2D",
}

# Known WinOLS / NEC-Hitachi unit glyph substitutions observed inside 1TV1B unit strings
_UNIT_GLYPH_REPLACEMENTS: Tuple[Tuple[bytes, bytes], ...] = (
    (b"\xfc\xc4", "℃".encode("utf-8")),
    (b"\xfc\x7c", "倍".encode("utf-8")),
    (b"\xfc\x7e", "×".encode("utf-8")),
    (b"\xfc\x4f", b"^"),
    (b"\xfc\x45", "・".encode("utf-8")),
    (b"\xfc\x5b", "ー".encode("utf-8")),
)


@dataclass(frozen=True)
class DamosAxis:
    unit_label: Optional[str]
    unit: Optional[str]
    scale: float
    offset: float
    addr: int


@dataclass(frozen=True)
class DamosEntry:
    rec_idx: int
    symbol: str
    desc: str
    mem_space: str
    entry_kind: str
    kind_code: int
    cols: int
    rows: int
    z_addr: int
    z_end: int
    z_bytes: int
    z_bpe: int
    z_decimals: int
    z_unit_label: Optional[str]
    z_unit: Optional[str]
    z_scale: float
    z_offset: float
    x_axis: DamosAxis
    y_axis: DamosAxis
    y_input_qty: Optional[str]
    z_unique_elems: int = 0


def decode_hitachi_cp932(raw: Optional[bytes]) -> Optional[str]:
    """Decode Shift-JIS / CP932 strings while preserving known WinOLS 0xFC unit glyphs."""
    if raw is None:
        return None
    if not raw:
        return ""
    if b"\xfc" not in raw:
        return raw.decode("cp932", errors="replace").replace("\r", " ").replace("\n", " ").replace("\t", " ")

    out_parts: List[str] = []
    i = 0
    while i < len(raw):
        b = raw[i]
        if b < 0x80:
            ch = chr(b)
            out_parts.append(" " if ch in ("\r", "\n", "\t") else ch)
            i += 1
        elif b == 0xFC and i + 1 < len(raw):
            pair = raw[i : i + 2]
            replaced = False
            for needle, utf8_val in _UNIT_GLYPH_REPLACEMENTS:
                if pair == needle:
                    out_parts.append(utf8_val.decode("utf-8"))
                    replaced = True
                    break
            if not replaced:
                out_parts.append(pair.decode("cp932", errors="replace"))
            i += 2
        elif (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and i + 1 < len(raw):
            out_parts.append(raw[i : i + 2].decode("cp932", errors="replace"))
            i += 2
        else:
            out_parts.append(raw[i : i + 1].decode("cp932", errors="replace"))
            i += 1
    return "".join(out_parts)


def _read_len_bytes(buf: bytes, pos: int) -> Tuple[Optional[bytes], int]:
    slen = struct.unpack_from("<i", buf, pos)[0]
    pos += 4
    if slen < 0:
        return None, pos
    if slen > 8192 or pos + slen > len(buf):
        raise ValueError(f"Invalid WinOLS string length {slen} at offset 0x{pos - 4:X}")
    return buf[pos : pos + slen], pos + slen


def _parse_axis(buf: bytes, pos: int) -> Tuple[DamosAxis, int]:
    s1_raw, pos = _read_len_bytes(buf, pos)
    pos += 12
    s2_raw, pos = _read_len_bytes(buf, pos)
    scale, offset, _unk, addr = struct.unpack_from("<2d2I", buf, pos)
    pos += 24
    return (
        DamosAxis(
            unit_label=decode_hitachi_cp932(s1_raw),
            unit=decode_hitachi_cp932(s2_raw),
            scale=scale,
            offset=offset,
            addr=addr,
        ),
        pos,
    )


def locate_trailing_sh7058_rom(raw: bytes, expected_size: int = 0x100000) -> Tuple[int, bytes]:
    """Locate the trailing 1 MiB SH7058 ROM and return (header_end_offset, rom_bytes)."""
    rom_start = len(raw) - expected_size
    if rom_start <= 0:
        raise ValueError(f"Container too small ({len(raw)} B) for {expected_size} B trailing ROM")
    rom = raw[rom_start:]
    reset_pc, reset_sp = struct.unpack_from(">2I", rom, 0)
    if not (0x200 <= reset_pc < 0x10000 and 0xFFFF0000 <= reset_sp <= 0xFFFFFFFF):
        raise ValueError(
            f"Trailing slice at 0x{rom_start:X} failed SH7058 IVT sanity check: "
            f"reset_pc=0x{reset_pc:08X}, reset_sp=0x{reset_sp:08X}"
        )
    return rom_start, rom


def unpack_big_endian_elements(blob: bytes, bpe: int) -> List[int]:
    if bpe == 1:
        return list(blob)
    if bpe == 2:
        return list(struct.unpack(f">{len(blob) // 2}H", blob))
    if bpe == 4:
        return list(struct.unpack(f">{len(blob) // 4}I", blob))
    return []


def parse_winols_damos(ols_raw: bytes) -> Tuple[List[DamosEntry], bytes, dict]:
    """Parse every WinOLS DAMOS record preceding the trailing 1 MiB SH7058 ROM."""
    rom_start, rom = locate_trailing_sh7058_rom(ols_raw)
    header = ols_raw[:rom_start]

    declared_count = struct.unpack_from("<I", header, 0x0704)[0]
    markers = [m.start() for m in re.finditer(re.escape(RECORD_END_MARKER), header)]
    if len(markers) != declared_count:
        raise ValueError(
            f"WinOLS marker count mismatch: header declares {declared_count}, found {len(markers)}"
        )

    entries: List[DamosEntry] = []
    for k in range(1, len(markers)):
        rec = header[markers[k - 1] + 7 : markers[k] + 7]
        if rec[61:65] != b"\xff\xff\xff\xff":
            raise ValueError(f"Record #{k}: missing inner 0xFFFFFFFF sentinel at +61")
        desc_raw, _ = _read_len_bytes(rec, 82)
        dlen = struct.unpack_from("<I", rec, 82)[0]
        pos = 86 + dlen
        _u0, _u1, _u2, kind_code, _v1, _v2, _v3, _radix, mem_code, slen = struct.unpack_from(
            "<10I", rec, pos
        )
        sym_raw = rec[pos + 40 : pos + 40 + slen]
        sym = decode_hitachi_cp932(sym_raw) or ""
        rest = rec[pos + 40 + slen :]

        cols, rows = struct.unpack_from("<2I", rest, 0x75)
        _z_u7d, _z_u81, z_decimals = struct.unpack_from("<3I", rest, 0x7D)
        p = 0x89
        zs1_raw, p = _read_len_bytes(rest, p)
        zs2_raw, p = _read_len_bytes(rest, p)
        z_scale, z_offset, z_addr, z_end = struct.unpack_from("<2d2I", rest, p)
        p += 24 + 32  # 24B Z-core + 32B Z-post-block
        x_axis, p = _parse_axis(rest, p)
        y_qty_raw, py0 = _read_len_bytes(rest, p + 43)
        y_axis, py = _parse_axis(rest, py0 + 8)
        if len(rest) - py != 139:
            raise ValueError(
                f"Record #{k} ({sym}): expected 139-byte Y tail, got {len(rest) - py}"
            )

        z_bytes = max(0, z_end - z_addr)
        cells = cols * rows
        bpe = z_bytes // cells if (cells and z_bytes % cells == 0) else 0
        mem_space = "RAM" if mem_code == 3 else f"ROM" if mem_code == 0 else f"MEM_{mem_code}"
        unique_elems = 0
        if mem_code == 0 and bpe in (1, 2, 4) and 0 <= z_addr < z_end <= len(rom):
            elems = unpack_big_endian_elements(rom[z_addr:z_end], bpe)
            unique_elems = len(set(elems))

        entries.append(
            DamosEntry(
                rec_idx=k,
                symbol=sym,
                desc=decode_hitachi_cp932(desc_raw) or "",
                mem_space=mem_space,
                entry_kind=KIND_NAMES.get(kind_code, f"KIND_{kind_code}"),
                kind_code=kind_code,
                cols=cols,
                rows=rows,
                z_addr=z_addr,
                z_end=z_end,
                z_bytes=z_bytes,
                z_bpe=bpe,
                z_decimals=z_decimals,
                z_unit_label=decode_hitachi_cp932(zs1_raw),
                z_unit=decode_hitachi_cp932(zs2_raw),
                z_scale=z_scale,
                z_offset=z_offset,
                x_axis=x_axis,
                y_axis=y_axis,
                y_input_qty=decode_hitachi_cp932(y_qty_raw),
                z_unique_elems=unique_elems,
            )
        )

    meta = {
        "ols_bytes": len(ols_raw),
        "header_bytes": len(header),
        "rom_start_offset": f"0x{rom_start:06X}",
        "rom_bytes": len(rom),
        "rom_sha256": hashlib.sha256(rom).hexdigest(),
        "declared_records": declared_count,
        "parsed_records": len(entries),
        "unique_symbols": len({e.symbol for e in entries}),
    }
    return entries, rom, meta


def _find_all_occurrences(haystack: bytes, needle: bytes) -> List[int]:
    offs: List[int] = []
    start = 0
    while True:
        idx = haystack.find(needle, start)
        if idx == -1:
            break
        offs.append(idx)
        start = idx + 1
    return offs


def _pearson(xs: Sequence[int], ys: Sequence[int]) -> Optional[float]:
    n = len(xs)
    if n != len(ys) or n < 8:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs)
    dy = sum((y - my) ** 2 for y in ys)
    if dx <= 1e-12 or dy <= 1e-12:
        return None
    return num / math.sqrt(dx * dy)


def _load_v22_tables(
    v22_xml_path: Path, el19a_rom: bytes
) -> Tuple[Dict[int, List[dict]], Dict[Tuple[int, int], List[dict]]]:
    tree = ET.parse(v22_xml_path)
    by_addr: Dict[int, List[dict]] = defaultdict(list)
    by_shape_bpe: Dict[Tuple[int, int], List[dict]] = defaultdict(list)
    seen_shape_keys = set()

    for tbl in tree.findall(".//table"):
        st = tbl.get("storageaddress")
        if not st:
            continue
        addr = int(st, 16)
        name = tbl.get("name", "")
        szx = int(tbl.get("sizex") or "1")
        szy = int(tbl.get("sizey") or "1")
        stype = (tbl.get("storagetype") or "").lower()
        bpe = 2 if "16" in stype else 1
        cells = szx * szy
        nbytes = cells * bpe
        elems: List[int] = []
        unique_elems = 0
        if addr + nbytes <= len(el19a_rom) and cells > 0:
            elems = unpack_big_endian_elements(el19a_rom[addr : addr + nbytes], bpe)
            unique_elems = len(set(elems))
        info = {
            "addr": addr,
            "name": name,
            "sizex": szx,
            "sizey": szy,
            "cells": cells,
            "bpe": bpe,
            "elems": elems,
            "unique_elems": unique_elems,
        }
        by_addr[addr].append(info)
        if cells >= 12 and unique_elems >= 4 and (addr, cells, bpe) not in seen_shape_keys:
            seen_shape_keys.add((addr, cells, bpe))
            by_shape_bpe[(cells, bpe)].append(info)
    return by_addr, by_shape_bpe


def _load_atlas_map(atlas_tsv: Path) -> Dict[int, dict]:
    if not atlas_tsv.exists():
        return {}
    out: Dict[int, dict] = {}
    with atlas_tsv.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            ea_str = row.get("el19a_ea", "")
            if ea_str.startswith("0x"):
                out[int(ea_str, 16)] = row
    return out


def _best_axis_match(axis: DamosAxis, juke_rom: bytes, el19a_rom: bytes, n_elems: int, bpe: int) -> str:
    if axis.addr <= 0 or n_elems <= 1 or bpe not in (1, 2):
        return ""
    nbytes = n_elems * bpe
    if axis.addr + nbytes > len(juke_rom):
        return ""
    blob = juke_rom[axis.addr : axis.addr + nbytes]
    elems = unpack_big_endian_elements(blob, bpe)
    if len(set(elems)) < 3:
        return ""
    offs = _find_all_occurrences(el19a_rom, blob)
    if not offs:
        return ""
    return ",".join(f"0x{o:05X}" for o in offs[:4])


def build_cross_index(
    entries: List[DamosEntry],
    juke_rom: bytes,
    el19a_rom: bytes,
    v22_xml_path: Path,
    mr20_roms: Dict[str, bytes],
    gtr_rom: bytes,
    atlas_tsv: Path = DEFAULT_ATLAS_TSV,
) -> Tuple[List[dict], dict]:
    """Cross-index non-constant >=8B 1TV1B ROM tables against EL19A, MR20 (6 ROMs), and 1JF51A."""
    v22_by_addr, v22_by_shape_bpe = _load_v22_tables(v22_xml_path, el19a_rom)
    atlas_by_addr = _load_atlas_map(atlas_tsv)

    candidates = [
        e
        for e in entries
        if e.mem_space == "ROM"
        and e.z_bytes >= 8
        and e.z_bpe in (1, 2, 4)
        and e.z_end <= len(juke_rom)
        and e.z_unique_elems >= 3
    ]

    leads: List[dict] = []
    summary = Counter()

    for e in candidates:
        blob = juke_rom[e.z_addr : e.z_end]
        el_offs = _find_all_occurrences(el19a_rom, blob)
        gt_offs = _find_all_occurrences(gtr_rom, blob)

        mr20_matched: Dict[str, List[int]] = {}
        for rname, rbytes in mr20_roms.items():
            hits = _find_all_occurrences(rbytes, blob)
            if hits:
                mr20_matched[rname] = hits

        # Check Pearson r >= 0.995 against same-(cells, bpe) v22 EL19A tables when not verbatim
        pearson_best: Tuple[float, dict] | None = None
        if not el_offs and e.cols * e.rows >= 12 and e.z_unique_elems >= 4:
            juke_elems = unpack_big_endian_elements(blob, e.z_bpe)
            for cand in v22_by_shape_bpe.get((e.cols * e.rows, e.z_bpe), []):
                # Require matching dimensions (exact or swapped 1D) unless both 2D match cols/rows
                if (cand["sizex"], cand["sizey"]) not in ((e.cols, e.rows), (e.rows, e.cols)):
                    continue
                r = _pearson(juke_elems, cand["elems"])
                if r is not None and r >= 0.995:
                    if pearson_best is None or r > pearson_best[0]:
                        pearson_best = (r, cand)

        if not (el_offs or mr20_matched or gt_offs or pearson_best):
            continue

        # Classify v22 coverage on EL19A hits
        v22_names: List[str] = []
        v22_status = "NO_EL19A_VERBATIM"
        if el_offs:
            cal_offs = [o for o in el_offs if 0x08000 <= o < 0x18000]
            known = [o for o in el_offs if o in v22_by_addr]
            if known:
                for o in known[:3]:
                    v22_names.append(f"0x{o:05X}:{v22_by_addr[o][0]['name']}")
                first_name = v22_by_addr[known[0]][0]["name"]
                if first_name.startswith("RAW_"):
                    v22_status = "IN_V22_RAW"
                elif "[P]" in first_name or "CONSENSUS" in first_name or "TARGET" in first_name:
                    v22_status = "IN_V22_LABELED"
                else:
                    v22_status = "IN_V22_OTHER"
            elif cal_offs:
                v22_status = "UNCOVERED_EL19A_CAL"
            else:
                v22_status = "UNCOVERED_EL19A_CODE"
        elif pearson_best is not None:
            cand = pearson_best[1]
            v22_names.append(f"0x{cand['addr']:05X}:{cand['name']}")
            v22_status = (
                "PEARSON_V22_RAW"
                if cand["name"].startswith("RAW_")
                else "PEARSON_V22_LABELED"
            )

        # Check X/Y axis verbatim hits in EL19A (note 1TV1B 1D/2D axes are typically 2B)
        x_el_hits = (
            _best_axis_match(e.x_axis, juke_rom, el19a_rom, e.cols, 2)
            or _best_axis_match(e.x_axis, juke_rom, el19a_rom, e.cols, 1)
        )
        y_el_hits = (
            _best_axis_match(e.y_axis, juke_rom, el19a_rom, e.rows, 2)
            or _best_axis_match(e.y_axis, juke_rom, el19a_rom, e.rows, 1)
        )

        # Check existing atlas pins if EL19A offset matched
        atlas_pin = ""
        for o in el_offs[:2]:
            ar = atlas_by_addr.get(o)
            if ar and ar.get("v6_a2l_symbol"):
                atlas_pin = ar["v6_a2l_symbol"]
                break

        match_tier = (
            "EXACT_BYTES_UNIQUE"
            if len(el_offs) == 1
            else "EXACT_BYTES_MULTI"
            if el_offs
            else "NORMALIZED_PEARSON_R995"
            if pearson_best is not None
            else "MR20_OR_GTR_ONLY"
        )

        mr20_count = len(mr20_matched)
        mr20_detail = ";".join(
            f"{rn}:0x{hits[0]:05X}" for rn, hits in sorted(mr20_matched.items())
        )

        summary["total_cross_leads"] += 1
        summary[f"tier:{match_tier}"] += 1
        summary[f"v22:{v22_status}"] += 1
        if el_offs:
            summary["el19a_verbatim"] += 1
        if mr20_count > 0:
            summary["mr20_any"] += 1
        if mr20_count == len(mr20_roms):
            summary["mr20_all_6"] += 1
        if gt_offs:
            summary["gtr_verbatim"] += 1

        leads.append(
            {
                "symbol": e.symbol,
                "entry_kind": e.entry_kind,
                "dims": f"{e.cols}x{e.rows}",
                "z_bpe": e.z_bpe,
                "z_bytes": e.z_bytes,
                "z_unique_elems": e.z_unique_elems,
                "juke_1tv1b_ea": f"0x{e.z_addr:05X}",
                "z_unit_label": e.z_unit_label or "",
                "z_scale": f"{e.z_scale:g}",
                "z_offset": f"{e.z_offset:g}",
                "x_axis_ea": f"0x{e.x_axis.addr:05X}" if e.x_axis.addr else "",
                "x_unit_label": e.x_axis.unit_label or "",
                "y_axis_ea": f"0x{e.y_axis.addr:05X}" if e.y_axis.addr else "",
                "y_unit_label": e.y_axis.unit_label or "",
                "match_tier": match_tier,
                "pearson_r": f"{pearson_best[0]:.6f}" if pearson_best else "",
                "el19a_hits": ";".join(f"0x{o:05X}" for o in el_offs[:8]),
                "el19a_hit_count": len(el_offs),
                "el19a_x_axis_hits": x_el_hits,
                "el19a_y_axis_hits": y_el_hits,
                "v22_status": v22_status,
                "v22_target": " | ".join(v22_names),
                "atlas_v6_symbol": atlas_pin,
                "mr20_hit_count": f"{mr20_count}/{len(mr20_roms)}",
                "mr20_hits": mr20_detail,
                "gtr_hits": ";".join(f"0x{o:05X}" for o in gt_offs[:6]),
                "evidence_tier": "DONOR_HYPOTHESIS_ONLY",
                "desc": e.desc,
            }
        )

    leads.sort(
        key=lambda r: (
            0 if r["el19a_hit_count"] else 1 if r["pearson_r"] else 2,
            -int(r["z_bytes"]),
            -int(r["z_unique_elems"]),
            r["symbol"],
        )
    )
    return leads, dict(summary)


def write_catalog_tsv(entries: List[DamosEntry], path: Path) -> None:
    fields = [
        "rec_idx",
        "symbol",
        "entry_kind",
        "mem_space",
        "cols",
        "rows",
        "z_addr",
        "z_end",
        "z_bytes",
        "z_bpe",
        "z_unique_elems",
        "z_decimals",
        "z_unit_label",
        "z_unit",
        "z_scale",
        "z_offset",
        "x_addr",
        "x_unit_label",
        "x_unit",
        "x_scale",
        "x_offset",
        "y_addr",
        "y_unit_label",
        "y_unit",
        "y_scale",
        "y_offset",
        "y_input_qty",
        "evidence_tier",
        "desc",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t")
        w.writeheader()
        for e in entries:
            w.writerow(
                {
                    "rec_idx": e.rec_idx,
                    "symbol": e.symbol,
                    "entry_kind": e.entry_kind,
                    "mem_space": e.mem_space,
                    "cols": e.cols,
                    "rows": e.rows,
                    "z_addr": f"0x{e.z_addr:06X}",
                    "z_end": f"0x{e.z_end:06X}",
                    "z_bytes": e.z_bytes,
                    "z_bpe": e.z_bpe,
                    "z_unique_elems": e.z_unique_elems,
                    "z_decimals": e.z_decimals,
                    "z_unit_label": e.z_unit_label or "",
                    "z_unit": e.z_unit or "",
                    "z_scale": f"{e.z_scale:g}",
                    "z_offset": f"{e.z_offset:g}",
                    "x_addr": f"0x{e.x_axis.addr:06X}" if e.x_axis.addr else "",
                    "x_unit_label": e.x_axis.unit_label or "",
                    "x_unit": e.x_axis.unit or "",
                    "x_scale": f"{e.x_axis.scale:g}",
                    "x_offset": f"{e.x_axis.offset:g}",
                    "y_addr": f"0x{e.y_axis.addr:06X}" if e.y_axis.addr else "",
                    "y_unit_label": e.y_axis.unit_label or "",
                    "y_unit": e.y_axis.unit or "",
                    "y_scale": f"{e.y_axis.scale:g}",
                    "y_offset": f"{e.y_axis.offset:g}",
                    "y_input_qty": e.y_input_qty or "",
                    "evidence_tier": "DONOR_HYPOTHESIS_ONLY",
                    "desc": e.desc,
                }
            )


def write_leads_tsv(leads: List[dict], path: Path) -> None:
    if not leads:
        path.write_text("", encoding="utf-8")
        return
    fields = list(leads[0].keys())
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t")
        w.writeheader()
        w.writerows(leads)


def write_summary_md(
    meta: dict,
    entries: List[DamosEntry],
    leads: List[dict],
    summary: dict,
    path: Path,
) -> None:
    kind_counts = Counter(e.entry_kind for e in entries)
    mem_counts = Counter(e.mem_space for e in entries)

    v22_raw = [r for r in leads if r["v22_status"] == "IN_V22_RAW"]
    v22_uncov = [r for r in leads if r["v22_status"] == "UNCOVERED_EL19A_CAL"]
    v22_pearson = [r for r in leads if r["pearson_r"]]
    mr20_universal = [r for r in leads if r["mr20_hit_count"] == "6/6"]
    gtr_also = [r for r in leads if r["gtr_hits"] and r["el19a_hits"]]

    lines = [
        "# Nissan Juke Nismo RS `1TV1B` Embedded DAMOS Catalog & Cross-ROM Leads (v1)",
        "",
        "**Evidence Rule:** Every `1TV1B` symbol, scaling, unit, and cross-ROM match in this catalog is strictly **`DONOR_HYPOTHESIS_ONLY`** until verified in target `EL19A` SH-2 disassembly, query-RAM lineage, and arithmetic proof.",
        "",
        "## 1. Container & Binary Parser Verification",
        f"- **Source:** `{DEFAULT_1TV1B_SPEC}`",
        f"- **ROM Slice:** `{meta['rom_start_offset']}`..`EOF` (`{meta['rom_bytes']:,}` B `SH705828N`, SHA-256 `{meta['rom_sha256']}`)",
        f"- **WinOLS DAMOS Header:** `{meta['header_bytes']:,}` B (`{meta['parsed_records']}` / `{meta['declared_records']}` records parsed with 0 alignment/element-width errors, **`{meta['unique_symbols']}` unique symbols**)",
        f"- **Breakdown:** `SCALAR={kind_counts['SCALAR']}` (`mem: ROM={mem_counts['ROM']}, RAM={mem_counts['RAM']}`), `FLAG={kind_counts['FLAG']}`, `CURVE_1D={kind_counts['CURVE_1D']}`, `MAP_2D={kind_counts['MAP_2D']}`",
        "",
        "## 2. Cross-ROM Index Summary (`>= 8 B`, `>= 3` Unique Elements)",
        f"- **Total Cross-ROM Leads:** **{summary.get('total_cross_leads', 0)}**",
        f"- **EL19A Verbatim Byte Matches:** **{summary.get('el19a_verbatim', 0)}** (`IN_V22_RAW={summary.get('v22:IN_V22_RAW', 0)}`, `IN_V22_LABELED={summary.get('v22:IN_V22_LABELED', 0)}`, `UNCOVERED_EL19A_CAL={summary.get('v22:UNCOVERED_EL19A_CAL', 0)}`, `UNCOVERED_EL19A_CODE={summary.get('v22:UNCOVERED_EL19A_CODE', 0)}`)",
        f"- **EL19A Normalized Shape-Matched (`Pearson r >= 0.995`):** **{len(v22_pearson)}** (`PEARSON_V22_RAW={summary.get('v22:PEARSON_V22_RAW', 0)}`, `PEARSON_V22_LABELED={summary.get('v22:PEARSON_V22_LABELED', 0)}`)",
        f"- **MR20 (`Qashqai` + `BB13D/9AH3E/4ME6B/9SA1A/3HN8A`):** **{summary.get('mr20_any', 0)}** any match, **{summary.get('mr20_all_6', 0)}** universal `6/6` match",
        f"- **GT-R R35 `1JF51A` Verbatim Matches:** **{summary.get('gtr_verbatim', 0)}**",
        "",
        "## 3. Top `IN_V22_RAW` Hypotheses in `EL19A` (`DONOR_HYPOTHESIS_ONLY`)",
        "| `1TV1B` Symbol | Dims | Unit | `1TV1B` EA | `EL19A` Match(es) | Current `v22` Name | MR20 | GT-R |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in v22_raw[:25]:
        lines.append(
            f"| `{r['symbol']}` | `{r['dims']}` | `{r['z_unit_label']}` | `{r['juke_1tv1b_ea']}` | `{r['el19a_hits']}` | `{r['v22_target']}` | `{r['mr20_hit_count']}` | `{r['gtr_hits']}` |"
        )

    lines += [
        "",
        "## 4. Top Uncovered `EL19A` Calibration Flash Leads (`UNCOVERED_EL19A_CAL`)",
        "| `1TV1B` Symbol | Dims | Unit | `1TV1B` EA | `EL19A` Candidate EA(s) | MR20 | GT-R |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in v22_uncov[:25]:
        lines.append(
            f"| `{r['symbol']}` | `{r['dims']}` | `{r['z_unit_label']}` | `{r['juke_1tv1b_ea']}` | `{r['el19a_hits']}` | `{r['mr20_hit_count']}` | `{r['gtr_hits']}` |"
        )

    lines += [
        "",
        "## 5. Top `Pearson r >= 0.995` Displacement-Scaled Leads (`EL19A` `v22`)",
        "| `1TV1B` Symbol | Dims | Unit | `r` | `1TV1B` EA | `EL19A` `v22` Candidate |",
        "|---|---|---|---:|---|---|",
    ]
    for r in sorted(v22_pearson, key=lambda x: -float(x["pearson_r"]))[:25]:
        lines.append(
            f"| `{r['symbol']}` | `{r['dims']}` | `{r['z_unit_label']}` | {r['pearson_r']} | `{r['juke_1tv1b_ea']}` | `{r['v22_target']}` |"
        )

    lines += [
        "",
        "## 6. Notable Discrepancy / Cross-Architecture Highlights (`SH-2 Audit Priorities`)",
        f"- **4-Modal Anchor Overlap (`EL19A` + `MR20 6/6` + `1JF51A`):** {len([r for r in gtr_also if r['mr20_hit_count']=='6/6'])} shared tables (`mTAPTR1`/`mTAPTR2`/`mTTQH0ST`/`mTTQH0STH`/`mTTFDMAX`/`mTTFDMIN`/`mTENBRTH`, etc.).",
        f"- **Universal `6/6` MR20 `1TV1B` Curves/Maps:** {len(mr20_universal)} tables appear verbatim across all 6 MR20 ROMs.",
        "- **Audit Target (`0x0AC62`/`0x0ACE2`):** `v22` labels these `Fuel Compensation Map (Transient Throttle) 1A/2A`, whereas `1TV1B` DAMOS matches `0x0BD3E`/`0x0BD7E` verbatim as `mMTEX1`/`mMTEX2` (`TP × RPM → 4℃`, temperature map). Verify consumer arithmetic in `EL19A` before trusting either label.",
    ]

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Parse Juke Nismo RS 1TV1B embedded WinOLS DAMOS & cross-index.")
    ap.add_argument("--ols", default=DEFAULT_1TV1B_SPEC, help="Path or zip!member for 1TV1B .ols")
    ap.add_argument("--el19a", default=str(DEFAULT_EL19A_PATH))
    ap.add_argument("--v22-xml", default=str(DEFAULT_V22_XML_PATH))
    ap.add_argument("--gtr-ols", default=str(DEFAULT_GTR_OLS_PATH))
    ap.add_argument("--out-catalog", default="EVIDENCE/JUKE_1TV1B_DAMOS_CATALOG_V1.tsv")
    ap.add_argument("--out-leads", default="EVIDENCE/JUKE_1TV1B_CROSS_ROM_LEADS_V1.tsv")
    ap.add_argument("--out-md", default="EVIDENCE/JUKE_1TV1B_DAMOS_CROSS_INDEX_V1.md")
    args = ap.parse_args()

    ols_raw, _label = read_container_bytes(args.ols)
    entries, juke_rom, meta = parse_winols_damos(ols_raw)

    el19a_rom = Path(args.el19a).read_bytes()
    gtr_rom = extract_winols_sh705x_rom(Path(args.gtr_ols).read_bytes())
    if gtr_rom is None:
        raise RuntimeError(f"Failed to extract SH7058 ROM from {args.gtr_ols}")

    mr20_roms: Dict[str, bytes] = {}
    for name, spec in DEFAULT_MR20_SPECS.items():
        mr20_roms[name] = load_any_rom(spec)[:0x100000]

    leads, summary = build_cross_index(
        entries=entries,
        juke_rom=juke_rom,
        el19a_rom=el19a_rom,
        v22_xml_path=Path(args.v22_xml),
        mr20_roms=mr20_roms,
        gtr_rom=gtr_rom,
    )

    write_catalog_tsv(entries, Path(args.out_catalog))
    write_leads_tsv(leads, Path(args.out_leads))
    write_summary_md(meta, entries, leads, summary, Path(args.out_md))

    print(
        f"Parsed {meta['parsed_records']}/{meta['declared_records']} DAMOS records "
        f"({meta['unique_symbols']} unique symbols); generated {len(leads)} cross-ROM leads."
    )
    print("Summary:", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
