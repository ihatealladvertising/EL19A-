#!/usr/bin/env python3
"""Read-only parser for TunerPro XDF definitions (19BE2A.xdf bridge substrate).

Parses XDFTABLE / XDFCONSTANT / XDFFLAG records, embedded-data placements,
axis geometry, equations, categories and confidence tags without modifying the
source XDF. All addresses are raw binary-file addresses from <BASEOFFSET>.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


CONFIDENCE_RE = re.compile(r"\[(OK|~|\?|!)\]")


@dataclass(frozen=True)
class EmbeddedData:
    address: int
    bits: int
    rows: int = 1
    cols: int = 1
    major_stride_bits: int = 0
    minor_stride_bits: int = 0

    @property
    def bytes(self) -> int:
        return self.bits // 8 * self.rows * self.cols


@dataclass(frozen=True)
class AxisDef:
    id: str
    indexcount: int = 0
    outputtype: int = 0
    labels: tuple[str, ...] = ()
    dalink: str | None = None
    embedded: EmbeddedData | None = None
    equation: str = ""
    units: str = ""
    decimalpl: int = 0


@dataclass
class XdfItem:
    kind: str
    uniqueid: str
    title: str
    confidence: str
    categories: list[str]
    description: str
    equation: str
    units: str
    decimalpl: int
    z: EmbeddedData | None = None
    x_axis: AxisDef | None = None
    y_axis: AxisDef | None = None
    z_axis: AxisDef | None = None
    mask: str | None = None
    is_val_copy: bool = False
    is_flat: bool = False

    @property
    def core_title(self) -> str:
        return re.sub(r"\s*\[(?:OK|~|\?|!)\](?:\s*\[flat\])?", "", self.title).strip()

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        for key in ("z", "x_axis", "y_axis", "z_axis"):
            v = d.get(key)
            if isinstance(v, dict):
                for sub, val in list(v.items()):
                    if isinstance(val, dict) and "address" in val:
                        v[sub] = hex(val["address"])
            elif v is not None and key == "z":
                d[key] = {**v, "address": hex(v["address"])}
        if d.get("z") is not None:
            d["z"]["address"] = hex(self.z.address)  # type: ignore[union-attr]
        return d


def _emb(el: ET.Element | None) -> EmbeddedData | None:
    if el is None:
        return None
    a = el.attrib
    return EmbeddedData(
        address=int(a["mmedaddress"], 16),
        bits=int(a["mmedelementsizebits"]),
        rows=int(a.get("mmedrowcount", "1")),
        cols=int(a.get("mmedcolcount", "1")),
        major_stride_bits=int(a.get("mmedmajorstridebits", "0")),
        minor_stride_bits=int(a.get("mmedminorstridebits", "0")),
    )


def _math(el: ET.Element | None) -> str:
    if el is None:
        return ""
    m = el.find("MATH")
    return (m.get("equation") or "") if m is not None else ""


def _axis(el: ET.Element) -> AxisDef:
    aid = el.get("id") or ""
    dal = el.find("DALINK")
    return AxisDef(
        id=aid,
        indexcount=int(el.findtext("indexcount", "0")),
        outputtype=int(el.findtext("outputtype", "0")),
        labels=tuple(l.get("value", "") for l in el.findall("LABEL")),
        dalink=dal.get("index") if dal is not None else None,
        embedded=_emb(el.find("EMBEDDEDDATA")),
        equation=_math(el),
        units=(el.findtext("units") or "").strip(),
        decimalpl=int(el.findtext("decimalpl", "0") or "0"),
    )


def parse_xdf(path: Path | str) -> dict[str, Any]:
    """Parse an XDF file into categories and typed item records."""
    p = Path(path)
    text = p.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"^\s*<!--.*?-->\s*", "", text, count=1, flags=re.S)
    tree = ET.fromstring(text)
    hdr = tree.find("XDFHEADER")
    if hdr is None:
        raise ValueError(f"Missing XDFHEADER in {p}")
    categories = {
        int(c.get("index"), 16): c.get("name", "")
        for c in hdr.findall("CATEGORY")
    }
    baseoff = hdr.find("BASEOFFSET")
    offset = int(baseoff.get("offset", "0"), 16) if baseoff is not None else 0
    subtract = int(baseoff.get("subtract", "0"), 16) if baseoff is not None else 0

    items: list[XdfItem] = []
    for tag, kind in (("XDFTABLE", "table"), ("XDFCONSTANT", "constant"), ("XDFFLAG", "flag")):
        for el in tree.findall(tag):
            title = (el.findtext("title") or "").strip()
            m = CONFIDENCE_RE.search(title)
            cat_ids = [int(c.get("category"), 16) for c in el.findall("CATEGORYMEM")]
            rec = XdfItem(
                kind=kind,
                uniqueid=el.get("uniqueid", ""),
                title=title,
                confidence=m.group(1) if m else "none",
                categories=[categories.get(i, str(i)) for i in cat_ids],
                description=(el.findtext("description") or "").replace("&#013;&#010;", "\n").strip(),
                equation=_math(el),
                units=(el.findtext("units") or "").strip(),
                decimalpl=int(el.findtext("decimalpl", "0") or "0"),
                mask=el.findtext("mask"),
                is_val_copy="(Val)" in title,
                is_flat="[flat]" in title,
            )
            if kind == "table":
                rec.z = _emb(el.find("XDFAXIS[@id='z']/EMBEDDEDDATA"))
                for ax in el.findall("XDFAXIS"):
                    aid = ax.get("id")
                    if aid in ("x", "y", "z"):
                        setattr(rec, f"{aid}_axis", _axis(ax))
            else:
                rec.z = _emb(el.find("EMBEDDEDDATA"))
            items.append(rec)

    return {
        "path": str(p),
        "fileversion": hdr.findtext("fileversion", ""),
        "deftitle": hdr.findtext("deftitle", ""),
        "base_offset": offset,
        "base_subtract": subtract,
        "categories": categories,
        "items": items,
    }
