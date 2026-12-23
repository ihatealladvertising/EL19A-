#!/usr/bin/env python3
"""Convert a RomRaider XML calibration definition to a TunerPro XDF definition.

Read-only over the source XML. Supports the RomRaider table forms used by the
EL19A curated V23 definition:
  - 1D root scalar tables -> XDFCONSTANT
  - 2D root curves (single Y / Static Y axis) -> XDFTABLE, one X axis, one row
  - 3D root maps (X / Static X + Y / Static Y axes) -> XDFTABLE with x/y/z axes

Address-backed axes become EMBEDDEDDATA-backed XDF axes. Static axes become
label-only axes whose displayed labels are computed from the raw <data> values
with the inline axis scaling expression. Signedness and byte order come from
the source storagetype/endian attributes. Scaling expressions must be plain
arithmetic (no functions) and are emitted as TunerPro MATH equations (x -> X).

The converter never reads or modifies a ROM. An optional ROM image can be
supplied for bounds validation of every emitted root and address-backed axis.
"""
from __future__ import annotations

import ast
import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA = "sh705x-romraider-xml-to-xdf-v1"
XDF_FORMAT_VERSION = "1.60"

_TOKEN_RE = re.compile(
    r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|[xX]|[()+\-*/]"
)

_STORAGE_TYPES: dict[str, tuple[int, bool]] = {
    "uint8": (8, False),
    "int8": (8, True),
    "uint16": (16, False),
    "int16": (16, True),
    "uint32": (32, False),
    "int32": (32, True),
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Scaling expression validation / conversion / evaluation
# ---------------------------------------------------------------------------


def _validate_expression_ast(expression: str) -> None:
    """Accept only arithmetic on numbers and the single variable x/X."""
    try:
        tree = ast.parse(expression.replace("X", "x"), mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Unsupported scaling expression {expression!r}: {exc}") from exc

    def _check(node: ast.AST) -> None:
        if isinstance(node, ast.Expression):
            _check(node.body)
        elif isinstance(node, ast.Constant):
            if not isinstance(node.value, (int, float)) or isinstance(node.value, bool):
                raise ValueError(f"Unsupported constant in expression {expression!r}")
        elif isinstance(node, ast.Name):
            if node.id != "x":
                raise ValueError(f"Unsupported identifier {node.id!r} in expression {expression!r}")
        elif isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, (ast.UAdd, ast.USub)):
                raise ValueError(f"Unsupported unary operator in expression {expression!r}")
            _check(node.operand)
        elif isinstance(node, ast.BinOp):
            if not isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
                raise ValueError(f"Unsupported operator in expression {expression!r}")
            _check(node.left)
            _check(node.right)
        else:
            raise ValueError(f"Unsupported expression node {type(node).__name__} in {expression!r}")

    _check(tree)


def to_xdf_equation(expression: str) -> str:
    """Validate a RomRaider scaling expression and return the XDF equation."""
    text = (expression or "").strip()
    if not text:
        raise ValueError("Empty scaling expression")
    tokens: list[str] = []
    pos = 0
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        m = _TOKEN_RE.match(text, pos)
        if not m or m.end() == pos:
            raise ValueError(f"Unsupported token near {text[pos:pos + 12]!r} in {expression!r}")
        tok = m.group(0)
        tokens.append("X" if tok in ("x", "X") else tok)
        pos = m.end()
    equation = "".join(tokens)
    _validate_expression_ast(equation)
    return equation


def evaluate_expression(expression: str, x_value: float) -> float:
    """Evaluate a validated arithmetic scaling expression at X = x_value."""
    _validate_expression_ast(expression)
    tree = ast.parse(expression.replace("X", "x"), mode="eval")

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            return float(node.value)
        if isinstance(node, ast.Name):
            return float(x_value)
        if isinstance(node, ast.UnaryOp):
            val = _eval(node.operand)
            return -val if isinstance(node.op, ast.USub) else val
        if isinstance(node, ast.BinOp):
            left, right = _eval(node.left), _eval(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            return left / right
        raise ValueError(f"Unsupported expression node in {expression!r}")

    value = _eval(tree)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError(f"Non-finite result evaluating {expression!r} at {x_value}")
    return value


def _decimal_places(fmt: str | None) -> int:
    if not fmt or "." not in fmt:
        return 0
    return len(fmt.split(".", 1)[1])


def _format_number(value: float, max_decimals: int = 6) -> str:
    text = f"{value:.{max_decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        text = "0"
    return text


def _format_label(value: float, decimal_places: int) -> str:
    text = f"{value:.{decimal_places}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        text = "0"
    return text


def _parse_number(text: str) -> int:
    s = (text or "").strip()
    sign = 1
    if s.startswith("-"):
        sign, s = -1, s[1:]
    elif s.startswith("+"):
        s = s[1:]
    if s.lower().startswith("0x"):
        return sign * int(s, 16)
    return sign * int(s, 10)


def _storage_info(storagetype: str | None) -> tuple[int, bool]:
    st = (storagetype or "uint8").strip().lower()
    if st not in _STORAGE_TYPES:
        raise ValueError(f"Unsupported storage type {storagetype!r}")
    return _STORAGE_TYPES[st]


def _raw_bounds(bits: int, signed: bool) -> tuple[int, int]:
    if signed:
        return -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    return 0, (1 << bits) - 1


def _is_lsbfirst(endian: str | None) -> bool:
    return (endian or "").strip().lower() in ("little", "lsb", "lsbfirst", "lsb_first")


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Scaling:
    name: str
    units: str
    equation: str
    decimalpl: int
    storagetype: str


@dataclass(frozen=True)
class AxisDef:
    role: str  # 'x' or 'y' in XDF terms
    title: str
    static: bool
    address: int | None
    count: int
    bits: int
    signed: bool
    lsbfirst: bool
    raw_values: tuple[int, ...]
    scaling: Scaling


@dataclass
class RootItem:
    kind: str  # 'table' or 'constant'
    xml_type: str
    title: str
    description: str
    category: str
    address: int
    bits: int
    signed: bool
    lsbfirst: bool
    rows: int
    cols: int
    scaling: Scaling
    axes: list[AxisDef] = field(default_factory=list)


@dataclass
class RomDefinition:
    romid: dict[str, str]
    items: list[RootItem]
    rom_count: int


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def _scaling_from(el: ET.Element) -> Scaling:
    sc = el.find("scaling")
    if sc is None:
        raise ValueError(f"Missing inline scaling on element {el.get('name')!r}")
    expression = sc.get("expression") or "x"
    equation = to_xdf_equation(expression)
    stype = (sc.get("storagetype") or el.get("storagetype") or "uint8").strip().lower()
    _storage_info(stype)
    return Scaling(
        name=sc.get("name") or "",
        units=(sc.get("units") or "").strip(),
        equation=equation,
        decimalpl=_decimal_places(sc.get("format")),
        storagetype=stype,
    )


def _parse_axis(axis_el: ET.Element, role: str, count_hint: int | None) -> AxisDef:
    atype = (axis_el.get("type") or "").strip()
    static = atype.lower().startswith("static")
    scaling = _scaling_from(axis_el)
    bits, signed = _storage_info(axis_el.get("storagetype") or scaling.storagetype)
    lsbfirst = _is_lsbfirst(axis_el.get("endian"))
    title = axis_el.get("name") or ""
    if static:
        raw = tuple(_parse_number(d.text or "0") for d in axis_el.findall("data"))
        if count_hint is not None and len(raw) != count_hint:
            raise ValueError(
                f"Static axis {title!r} has {len(raw)} data values, expected {count_hint}"
            )
        if not raw:
            raise ValueError(f"Static axis {title!r} has no data values")
        return AxisDef(
            role=role, title=title, static=True, address=None, count=len(raw),
            bits=bits, signed=signed, lsbfirst=lsbfirst, raw_values=raw, scaling=scaling,
        )
    addr_text = axis_el.get("storageaddress")
    if not addr_text:
        raise ValueError(f"Address axis {title!r} has no storageaddress")
    address = _parse_number(addr_text)
    count = count_hint if count_hint not in (None, 0) else 0
    if not count:
        count = _parse_number(axis_el.get("sizex") or axis_el.get("sizey") or "0")
    if count <= 0:
        raise ValueError(f"Axis {title!r} has no point count")
    return AxisDef(
        role=role, title=title, static=False, address=address, count=count,
        bits=bits, signed=signed, lsbfirst=lsbfirst, raw_values=(), scaling=scaling,
    )


def parse_romraider_xml(xml_bytes: bytes) -> RomDefinition:
    """Parse a RomRaider XML definition into its root items and axis definitions."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid RomRaider XML: {exc}") from exc
    roms = root.findall("rom")
    if not roms:
        raise ValueError("No <rom> element found in RomRaider XML")
    rom = roms[0]
    romid_el = rom.find("romid")
    romid: dict[str, str] = {}
    if romid_el is not None:
        for tag in (
            "xmlid", "internalidaddress", "internalidstring", "ecuid", "make",
            "model", "memmodel", "endian", "filesize", "notes",
        ):
            romid[tag] = (romid_el.findtext(tag) or "").strip()

    items: list[RootItem] = []
    for t in rom.findall("table"):
        title = t.get("name") or ""
        xml_type = (t.get("type") or "").strip()
        category = (t.get("category") or "").strip()
        description = (t.findtext("description") or "").strip()
        addr_text = t.get("storageaddress")
        if not addr_text:
            raise ValueError(f"Table {title!r} has no storageaddress")
        address = _parse_number(addr_text)
        bits, signed = _storage_info(t.get("storagetype"))
        lsbfirst = _is_lsbfirst(t.get("endian"))
        scaling = _scaling_from(t)
        children = [c for c in t if c.tag == "table"]
        sizex_attr = t.get("sizex")
        sizey_attr = t.get("sizey")

        if xml_type == "1D" or (
            not children and sizex_attr in (None, "1") and sizey_attr in (None, "1")
        ):
            if children:
                raise ValueError(f"1D table {title!r} has unexpected child axes")
            items.append(RootItem(
                kind="constant", xml_type="1D", title=title, description=description,
                category=category, address=address, bits=bits, signed=signed,
                lsbfirst=lsbfirst, rows=1, cols=1, scaling=scaling, axes=[],
            ))
            continue

        if xml_type == "2D":
            if len(children) != 1:
                raise ValueError(f"2D table {title!r} must have one axis child, found {len(children)}")
            axis_el = children[0]
            axis_type = (axis_el.get("type") or "").lower()
            if "y" not in axis_type or "axis" not in axis_type:
                raise ValueError(f"2D table {title!r} axis is not a Y axis: {axis_type!r}")
            count = _parse_number(sizey_attr or "0")
            if count <= 0:
                raise ValueError(f"2D table {title!r} has no sizey")
            ax = _parse_axis(axis_el, role="x", count_hint=count)
            items.append(RootItem(
                kind="table", xml_type="2D", title=title, description=description,
                category=category, address=address, bits=bits, signed=signed,
                lsbfirst=lsbfirst, rows=1, cols=count, scaling=scaling, axes=[ax],
            ))
            continue

        if xml_type == "3D":
            sizex = _parse_number(sizex_attr or "0")
            sizey = _parse_number(sizey_attr or "0")
            if sizex <= 0 or sizey <= 0:
                raise ValueError(f"3D table {title!r} needs positive sizex/sizey")
            x_els = [c for c in children if "x axis" in (c.get("type") or "").lower()]
            y_els = [c for c in children if "y axis" in (c.get("type") or "").lower()]
            if len(x_els) != 1 or len(y_els) != 1:
                raise ValueError(
                    f"3D table {title!r} must have one X and one Y axis child "
                    f"(found {[c.get('type') for c in children]})"
                )
            ax_x = _parse_axis(x_els[0], role="x", count_hint=sizex)
            ax_y = _parse_axis(y_els[0], role="y", count_hint=sizey)
            items.append(RootItem(
                kind="table", xml_type="3D", title=title, description=description,
                category=category, address=address, bits=bits, signed=signed,
                lsbfirst=lsbfirst, rows=sizey, cols=sizex, scaling=scaling,
                axes=[ax_x, ax_y],
            ))
            continue

        raise ValueError(f"Unsupported table type {xml_type!r} on {title!r}")

    if not items:
        raise ValueError("RomRaider XML contains no root <table> objects")
    return RomDefinition(romid=romid, items=items, rom_count=len(roms))


# ---------------------------------------------------------------------------
# XDF building
# ---------------------------------------------------------------------------


def _sub(parent: ET.Element, tag: str, text: str | None = None, **attrs: str) -> ET.Element:
    el = ET.SubElement(parent, tag, attrs)
    if text is not None:
        el.text = text
    return el


def _embedded_attrs(
    address: int,
    bits: int,
    signed: bool,
    lsbfirst: bool,
    rows: int | None = None,
    cols: int | None = None,
    stride_bits: int = 0,
) -> dict[str, str]:
    attrs: dict[str, str] = {
        "mmedaddress": f"0x{address:05X}",
        "mmedelementsizebits": str(bits),
    }
    typeflags = (0x01 if signed else 0) | (0x02 if lsbfirst else 0)
    if typeflags:
        attrs["mmedtypeflags"] = hex(typeflags)
    if rows is not None:
        attrs["mmedrowcount"] = str(rows)
    if cols is not None:
        attrs["mmedcolcount"] = str(cols)
    attrs["mmedmajorstridebits"] = str(stride_bits)
    attrs["mmedminorstridebits"] = "0"
    return attrs


def _add_math(parent: ET.Element, equation: str) -> None:
    math_el = _sub(parent, "MATH", equation=equation)
    _sub(math_el, "VAR", id="X")


def _add_label_only_axis(parent: ET.Element, axis_id: str, count: int, labels: list[str], units: str = "") -> None:
    ax = _sub(parent, "XDFAXIS", id=axis_id, uniqueid="0x0")
    _sub(ax, "indexcount", str(count))
    _sub(ax, "units", units)
    _sub(ax, "outputtype", "4")
    _sub(ax, "DALINK", index="0")
    for i, label in enumerate(labels):
        _sub(ax, "LABEL", index=str(i), value=label)


def _add_axis(parent: ET.Element, axis: AxisDef) -> None:
    ax = _sub(parent, "XDFAXIS", id=axis.role, uniqueid="0x0")
    if axis.static:
        labels = [
            _format_label(
                evaluate_expression(axis.scaling.equation, raw),
                axis.scaling.decimalpl,
            )
            for raw in axis.raw_values
        ]
        _sub(ax, "indexcount", str(axis.count))
        _sub(ax, "units", axis.scaling.units)
        _sub(ax, "outputtype", "4")
        _sub(ax, "DALINK", index="0")
        for i, label in enumerate(labels):
            _sub(ax, "LABEL", index=str(i), value=label)
        return
    assert axis.address is not None
    _sub(
        ax, "EMBEDDEDDATA",
        **_embedded_attrs(
            axis.address, axis.bits, axis.signed, axis.lsbfirst,
            rows=None, cols=axis.count, stride_bits=axis.bits,
        ),
    )
    _sub(ax, "indexcount", str(axis.count))
    _sub(ax, "units", axis.scaling.units)
    _sub(ax, "embedinfo", type="1")
    _sub(ax, "outputtype", "1")
    _sub(ax, "DALINK", index="0")
    _add_math(ax, axis.scaling.equation)


def _display_bounds(item: RootItem) -> tuple[str, str]:
    raw_lo, raw_hi = _raw_bounds(item.bits, item.signed)
    v1 = evaluate_expression(item.scaling.equation, raw_lo)
    v2 = evaluate_expression(item.scaling.equation, raw_hi)
    return _format_number(min(v1, v2)), _format_number(max(v1, v2))


def _category_name(path: str) -> str:
    parts = [p.strip() for p in path.split("//") if p.strip()]
    return " / ".join(parts) if parts else "Unclassified"


def _rom_size_bytes(filesize: str | None, rom_len: int | None) -> int:
    text = (filesize or "").strip().lower()
    m = re.fullmatch(r"(\d+)\s*(kb|kib|mb|mib|b)?", text)
    if m:
        n = int(m.group(1))
        unit = m.group(2) or "b"
        mult = {"b": 1, "kb": 1024, "kib": 1024, "mb": 1024 * 1024, "mib": 1024 * 1024}[unit]
        return n * mult
    if rom_len:
        return rom_len
    return 0x100000


def _make_header_description(romid: dict[str, str], source_name: str, source_sha256: str | None) -> str:
    notes = (romid.get("notes") or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    provenance = (
        "Converted from RomRaider XML "
        f"'{source_name}'"
        + (f" (SHA-256 {source_sha256})" if source_sha256 else "")
        + " by tools/nissan_sh705x_workbench.py xml-to-xdf."
    )
    return (notes + "\n\n" + provenance).strip() if notes else provenance


def build_xdf_text(
    definition: RomDefinition,
    *,
    source_name: str = "definition.xml",
    source_sha256: str | None = None,
    rom_len: int | None = None,
) -> str:
    """Build the TunerPro XDF document text for a parsed RomRaider definition."""
    romid = definition.romid
    items = definition.items
    categories = sorted({_category_name(i.category) for i in items})
    category_index = {name: i for i, name in enumerate(categories)}

    xmlid = romid.get("xmlid") or Path(source_name).stem
    make = romid.get("make") or ""
    ecuid = romid.get("ecuid") or ""
    memmodel = romid.get("memmodel") or ""
    identity = " ".join(p for p in (make, ecuid, f"({memmodel})" if memmodel else "") if p).strip()
    deftitle = f"{xmlid} - {identity}" if identity else xmlid
    region_size = _rom_size_bytes(romid.get("filesize"), rom_len)
    region_desc = (
        "1 MB ROM image" if region_size == 0x100000 else f"{region_size} byte ROM image"
    )

    root = ET.Element("XDFFORMAT", {"version": XDF_FORMAT_VERSION})
    hdr = _sub(root, "XDFHEADER")
    _sub(hdr, "flags", "0x1")
    _sub(hdr, "fileversion", xmlid)
    _sub(hdr, "deftitle", deftitle)
    _sub(hdr, "description", _make_header_description(romid, source_name, source_sha256))
    _sub(hdr, "BASEOFFSET", offset="0", subtract="0")
    _sub(
        hdr, "DEFAULTS",
        datasizeinbits="8", sigdigits="0", outputtype="1",
        signed="0", lsbfirst="0", float="0",
    )
    _sub(
        hdr, "REGION",
        type="0xFFFFFFFF", startaddress="0x0", size=f"0x{region_size:X}",
        regionflags="0x0", name="Binary File", desc=region_desc,
    )
    for name, idx in category_index.items():
        _sub(hdr, "CATEGORY", index=f"0x{idx:X}", name=name)

    for item_no, item in enumerate(items):
        uid = f"0x{0x1000 + item_no:X}"
        cat_mem = str(category_index[_category_name(item.category)] + 1)
        if item.kind == "constant":
            el = _sub(root, "XDFCONSTANT", uniqueid=uid, flags="0x0")
            _sub(el, "title", item.title)
            _sub(el, "description", item.description)
            _sub(el, "CATEGORYMEM", index="0", category=cat_mem)
            _sub(
                el, "EMBEDDEDDATA",
                **_embedded_attrs(
                    item.address, item.bits, item.signed, item.lsbfirst,
                    rows=None, cols=None, stride_bits=0,
                ),
            )
            _sub(el, "units", item.scaling.units)
            low, high = _display_bounds(item)
            _sub(el, "rangelow", low)
            _sub(el, "rangehigh", high)
            _sub(el, "outputtype", "1")
            _sub(el, "decimalpl", str(item.scaling.decimalpl))
            _add_math(el, item.scaling.equation)
            continue

        el = _sub(root, "XDFTABLE", uniqueid=uid, flags="0x0")
        _sub(el, "title", item.title)
        _sub(el, "description", item.description)
        _sub(el, "CATEGORYMEM", index="0", category=cat_mem)
        axis_by_role = {a.role: a for a in item.axes}
        x_axis = axis_by_role["x"]
        _add_axis(el, x_axis)
        if item.xml_type == "3D":
            _add_axis(el, axis_by_role["y"])
        else:
            _add_label_only_axis(el, "y", 1, ["0"], units="")
        z = _sub(el, "XDFAXIS", id="z")
        _sub(
            z, "EMBEDDEDDATA",
            **_embedded_attrs(
                item.address, item.bits, item.signed, item.lsbfirst,
                rows=item.rows, cols=item.cols, stride_bits=0,
            ),
        )
        _sub(z, "units", item.scaling.units)
        _sub(z, "decimalpl", str(item.scaling.decimalpl))
        low, high = _display_bounds(item)
        _sub(z, "min", low)
        _sub(z, "max", high)
        _sub(z, "outputtype", "1")
        _add_math(z, item.scaling.equation)

    ET.indent(root, space="  ")
    body = ET.tostring(root, encoding="unicode")
    comment = (
        f" {deftitle} - TunerPro XDF definition generated from RomRaider XML "
        f"{source_name} by tools/nissan_sh705x_workbench.py xml-to-xdf. "
        "Addresses are raw binary-file offsets from 0x0. Regenerate from the XML source. "
    ).replace("--", "-")
    text = f"<!--{comment}-->\n{body}\n"
    return text.replace("\r\n", "\n").replace("\r", "\n")


# ---------------------------------------------------------------------------
# Conversion entry points
# ---------------------------------------------------------------------------


def _validate_extents(definition: RomDefinition, rom_bytes: bytes) -> int:
    errors: list[str] = []
    checked = 0
    for item in definition.items:
        width = item.bits // 8
        if item.kind == "constant":
            end = item.address + width
            checked += 1
            if item.address < 0 or end > len(rom_bytes):
                errors.append(f"constant {item.title!r} {hex(item.address)}..{hex(end)} out of ROM")
        else:
            end = item.address + item.rows * item.cols * width
            checked += 1
            if item.address < 0 or end > len(rom_bytes):
                errors.append(f"table {item.title!r} {hex(item.address)}..{hex(end)} out of ROM")
            for ax in item.axes:
                if ax.static:
                    continue
                assert ax.address is not None
                aend = ax.address + ax.count * (ax.bits // 8)
                checked += 1
                if ax.address < 0 or aend > len(rom_bytes):
                    errors.append(f"axis {ax.title!r} {hex(ax.address)}..{hex(aend)} out of ROM")
    if errors:
        raise ValueError("ROM extent validation failed: " + "; ".join(errors[:10]))
    return checked


def convert_xml_to_xdf(
    xml_path: Path | str,
    out_path: Path | str,
    rom_bytes: bytes | None = None,
) -> dict[str, Any]:
    """Convert one RomRaider XML file to an XDF file and return a summary."""
    xml_path = Path(xml_path)
    out_path = Path(out_path)
    xml_bytes = xml_path.read_bytes()
    definition = parse_romraider_xml(xml_bytes)
    checked = _validate_extents(definition, rom_bytes) if rom_bytes is not None else 0
    text = build_xdf_text(
        definition,
        source_name=xml_path.name,
        source_sha256=sha256_bytes(xml_bytes),
        rom_len=len(rom_bytes) if rom_bytes is not None else None,
    )
    out_bytes = text.encode("utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out_bytes)

    tables = [i for i in definition.items if i.kind == "table"]
    constants = [i for i in definition.items if i.kind == "constant"]
    axes = [a for i in tables for a in i.axes]
    summary: dict[str, Any] = {
        "schema": SCHEMA,
        "xml_path": xml_path.as_posix(),
        "xml_sha256": sha256_bytes(xml_bytes),
        "output_path": out_path.as_posix(),
        "output_sha256": sha256_bytes(out_bytes),
        "output_bytes": len(out_bytes),
        "xdf_format_version": XDF_FORMAT_VERSION,
        "items": len(definition.items),
        "tables": len(tables),
        "constants": len(constants),
        "tables_2d": sum(1 for t in tables if t.xml_type == "2D"),
        "tables_3d": sum(1 for t in tables if t.xml_type == "3D"),
        "axes": len(axes),
        "axes_address_backed": sum(1 for a in axes if not a.static),
        "axes_static": sum(1 for a in axes if a.static),
        "categories": len({_category_name(i.category) for i in definition.items}),
        "rom": None,
    }
    if rom_bytes is not None:
        summary["rom"] = {
            "provided": True,
            "size_bytes": len(rom_bytes),
            "sha256": sha256_bytes(rom_bytes),
            "bounds_ok": True,
            "extents_checked": checked,
        }
    return summary
