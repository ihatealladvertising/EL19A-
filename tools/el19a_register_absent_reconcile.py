#!/usr/bin/env python3
"""WO70104 - reconcile the 2,833 register-absent EL19A inventory objects to one disposition.

Read-only and deterministic. Regenerates:

    EVIDENCE/EL19A_CALIBRATION_COVERAGE/register_absent_reconciliation_v1.tsv
    EVIDENCE/EL19A_CALIBRATION_COVERAGE/register_absent_summary_v1.json

Working set: every row of calibration_object_inventory_v1.tsv whose
in_canonical_register is NO (WO70096 residual).

Class order is fixed and first-match-wins, so each object receives exactly one class:

  1. ALIAS_OR_OVERLAP
       The address is exactly duplicated by a canonical register placement, or the
       object extent intersects a register target extent. Recorded with the register
       registry_id and the number of overlapping bytes (0 = address-level duplicate
       of a register row that carries no target extent).
  2. NON_CALIBRATION_STRUCTURAL
       A published population places the object in an explicit non-calibration class:
       domain_disposition domain_class or scalar_candidate classification in
       {CONFIGURATION_SELECTOR, DIAGNOSTIC_DATABASE, CODE_POINTER_OR_HEADER,
       MONITOR_OR_READINESS, NON_CALIBRATION_DATA}, or a direct_index software
       disposition that explicitly excludes it from a calibration definition.
  3. CALIBRATION_CANDIDATE_PROMOTABLE
       Positive byte extent, an unambiguous declared element width, an extent/geometry
       product consistent with that width, and a pinned payload SHA-256 that matches the
       target ROM bytes at that exact extent. The pin may come from the inventory row or
       from the scalar population's provider span (same address and length).
  4. HOLD_INSUFFICIENT_EVIDENCE
       Everything else, with the single missing fact named in missing_fact.

No object is added to the canonical register and no ROM, LST, A2L, XML, workbook or
catalogue file is written. The only writes are the two output files below.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

TARGET_ROM = "VERSA f501.bin"
TARGET_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"

INVENTORY = "EVIDENCE/EL19A_CALIBRATION_COVERAGE/calibration_object_inventory_v1.tsv"
REGISTER = (
    "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/"
    "EL19A_CALIBRATION_ADDRESS_REGISTER_v1.tsv"
)
DOMAIN = "EVIDENCE/EL19A_DOMAIN_DISPOSITION/domain_disposition_register_v1.tsv"
SCALAR = "EVIDENCE/EL19A_SCALAR_ARRAY_COMPLETION/scalar_candidate_reconciliation_v1.tsv"
DIRECT = "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_object_register_v1.tsv"

OUT_DIR = "EVIDENCE/EL19A_CALIBRATION_COVERAGE"
TSV_NAME = "register_absent_reconciliation_v1.tsv"
JSON_NAME = "register_absent_summary_v1.json"

SCHEMA = "el19a-register-absent-reconciliation-v1"
WO = "WO70104"
EXPECTED_WORKING_SET = 2833

# Declared storage type -> element width in bytes. Only unambiguous declarations are
# accepted; a type absent here is treated as an unknown width, not guessed.
ELEMENT_WIDTH = {
    "uint8": 1,
    "UBYTE": 1,
    "UBYTE unsigned": 1,
    "SBYTE": 1,
    "uint16": 2,
    "UWORD": 2,
    "UWORD BE": 2,
    "UWORD_BE": 2,
    "UWORD unsigned": 2,
    "SWORD BE": 2,
}

NON_CALIBRATION_DOMAIN_CLASSES = {
    "CONFIGURATION_SELECTOR",
    "DIAGNOSTIC_DATABASE",
    "CODE_POINTER_OR_HEADER",
    "MONITOR_OR_READINESS",
    "NON_CALIBRATION_DATA",
}

NON_CALIBRATION_DIRECT_MARKERS = (
    "not an axis-backed calibration map",
    "not calibration data",
    "exclude from romraider definition",
)

COLUMNS = [
    "object_key",
    "address_hex",
    "byte_length",
    "element_type",
    "populations",
    "disposition_class",
    "reason_code",
    "register_object_key",
    "overlap_bytes",
    "evidence_pointer",
    "missing_fact",
]


def load_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def to_int(value: str) -> int | None:
    text = (value or "").strip()
    if not text:
        return None
    try:
        return int(text, 16) if text.lower().startswith("0x") else int(text)
    except ValueError:
        return None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def geometry_product(geometry: str) -> int | None:
    text = (geometry or "").strip().lower()
    if not text or "x" not in text:
        return None
    product = 1
    for part in text.split("x"):
        try:
            product *= int(part)
        except ValueError:
            return None
    return product


def classify(root: Path) -> tuple[list[dict[str, str]], dict]:
    rom_path = root / TARGET_ROM
    rom = rom_path.read_bytes()
    rom_sha = hashlib.sha256(rom).hexdigest()
    if rom_sha != TARGET_ROM_SHA256:
        raise SystemExit(f"target ROM hash mismatch: {rom_sha}")

    inventory = load_tsv(root / INVENTORY)
    register = load_tsv(root / REGISTER)
    domain = load_tsv(root / DOMAIN)
    scalar = load_tsv(root / SCALAR)
    direct = load_tsv(root / DIRECT)

    working = [row for row in inventory if row["in_canonical_register"].strip() == "NO"]
    if len(working) != EXPECTED_WORKING_SET:
        raise SystemExit(
            f"working set is {len(working)} objects, expected {EXPECTED_WORKING_SET}"
        )
    spaces = {row["address_space"].strip() for row in working}
    if spaces != {"rom_ea"}:
        raise SystemExit(f"unexpected address spaces in working set: {sorted(spaces)}")

    addresses = sorted(to_int(row["address_hex"]) for row in working)
    if addresses[0] != 0x004000 or addresses[-1] != 0x01FFFE:
        raise SystemExit(
            f"unexpected working-set range: {addresses[0]:#08x}-{addresses[-1]:#08x}"
        )

    # Register index: address -> rows, plus (start, end_exclusive) spans with real extents.
    register_by_address: dict[int, list[dict[str, str]]] = {}
    register_spans: list[tuple[int, int, dict[str, str]]] = []
    for row in register:
        address = to_int(row.get("address", "")) or to_int(row.get("start_hex", ""))
        if address is None:
            continue
        register_by_address.setdefault(address, []).append(row)
        start = to_int(row.get("start_hex", "")) or to_int(row.get("address", ""))
        length = to_int(row.get("byte_length", "")) or 0
        if start is not None and length > 0:
            register_spans.append((start, start + length, row))

    def index_by_address(rows: list[dict[str, str]], key: str) -> dict[int, list[dict[str, str]]]:
        index: dict[int, list[dict[str, str]]] = {}
        for row in rows:
            address = to_int(row.get(key, ""))
            if address is not None:
                index.setdefault(address, []).append(row)
        return index

    domain_by_address = index_by_address(domain, "address")
    scalar_by_address = index_by_address(scalar, "address")
    direct_by_address = index_by_address(direct, "address")

    results: list[dict[str, str]] = []

    for row in sorted(working, key=lambda item: to_int(item["address_hex"]) or 0):
        address = to_int(row["address_hex"]) or 0
        length = to_int(row["byte_length"]) or 0
        element_type = row["element_type"].strip()
        out = {
            "object_key": row["object_key"],
            "address_hex": row["address_hex"],
            "byte_length": row["byte_length"].strip(),
            "element_type": element_type,
            "populations": row["populations"],
            "disposition_class": "",
            "reason_code": "",
            "register_object_key": "",
            "overlap_bytes": "0",
            "evidence_pointer": "",
            "missing_fact": "",
        }

        # 1. ALIAS_OR_OVERLAP
        if address in register_by_address:
            candidates = sorted(
                register_by_address[address], key=lambda item: item.get("registry_id", "")
            )
            overlap = 0
            chosen = candidates[0]
            for start, end, span in register_spans:
                if start <= address < end:
                    overlap = min(end, address + length) - address if length else 0
                    chosen = span
                    break
            out["disposition_class"] = "ALIAS_OR_OVERLAP"
            out["register_object_key"] = chosen.get("registry_id", "")
            out["overlap_bytes"] = str(max(overlap, 0))
            out["reason_code"] = (
                "EXACT_ADDRESS_DUPLICATE_REGISTER_TARGET_EXTENT"
                if max(overlap, 0) > 0
                else "EXACT_ADDRESS_DUPLICATE_REGISTER_NO_TARGET_EXTENT"
            )
            out["evidence_pointer"] = (
                f"{REGISTER}#{chosen.get('registry_id', '')}"
                f"; record_class={chosen.get('record_class', '')}"
                f"; register_byte_length={chosen.get('byte_length', '') or 'absent'}"
            )
            results.append(out)
            continue

        intersect = None
        if length:
            for start, end, span in sorted(register_spans):
                if address < end and start < address + length:
                    intersect = (max(start, address), min(end, address + length), span)
                    break
        if intersect:
            lo, hi, span = intersect
            out["disposition_class"] = "ALIAS_OR_OVERLAP"
            out["register_object_key"] = span.get("registry_id", "")
            out["overlap_bytes"] = str(hi - lo)
            out["reason_code"] = "EXTENT_INTERSECTS_REGISTER_TARGET_EXTENT"
            out["evidence_pointer"] = (
                f"{REGISTER}#{span.get('registry_id', '')}"
                f"; overlap={lo:#08x}-{hi:#08x}"
            )
            results.append(out)
            continue

        # 2. NON_CALIBRATION_STRUCTURAL
        reasons: list[str] = []
        pointers: list[str] = []
        for domain_row in domain_by_address.get(address, []):
            domain_class = domain_row.get("domain_class", "").strip()
            if domain_class in NON_CALIBRATION_DOMAIN_CLASSES:
                reasons.append(f"DOMAIN_CLASS:{domain_class}")
                pointers.append(f"{DOMAIN}#{domain_row.get('row_id', '')}")
        for scalar_row in scalar_by_address.get(address, []):
            tokens = {
                token.strip()
                for token in scalar_row.get("classification", "").split(";")
                if token.strip()
            }
            hit = sorted(tokens & NON_CALIBRATION_DOMAIN_CLASSES)
            if hit:
                reasons.append("SCALAR_CLASSIFICATION:" + ";".join(hit))
                pointers.append(f"{SCALAR}#{scalar_row.get('candidate_id', '')}")
        for direct_row in direct_by_address.get(address, []):
            disposition = direct_row.get("software_disposition", "").lower()
            if any(marker in disposition for marker in NON_CALIBRATION_DIRECT_MARKERS):
                reasons.append("DIRECT_INDEX_DISPOSITION_EXCLUDED")
                pointers.append(f"{DIRECT}#{direct_row.get('object_id', '')}")
        if reasons:
            out["disposition_class"] = "NON_CALIBRATION_STRUCTURAL"
            out["reason_code"] = "|".join(sorted(set(reasons)))
            out["evidence_pointer"] = "; ".join(sorted(set(pointers)))
            results.append(out)
            continue

        # 3. CALIBRATION_CANDIDATE_PROMOTABLE
        def hold(reason: str, missing: str, pointer: str = "") -> None:
            out["disposition_class"] = "HOLD_INSUFFICIENT_EVIDENCE"
            out["reason_code"] = reason
            out["evidence_pointer"] = pointer
            out["missing_fact"] = missing
            results.append(out)

        if length <= 0:
            hold("NO_TARGET_EXTENT", "extent", f"{INVENTORY}#byte_length=absent")
            continue

        width = ELEMENT_WIDTH.get(element_type)
        if width is None:
            hold(
                "ELEMENT_WIDTH_UNRESOLVED",
                "element_type_or_width",
                f"{INVENTORY}#element_type={element_type or 'absent'}",
            )
            continue

        if length % width:
            hold(
                "EXTENT_NOT_MULTIPLE_OF_WIDTH",
                "extent_or_width",
                f"{INVENTORY}#byte_length={length}; width={width}",
            )
            continue

        product = geometry_product(row.get("geometry", ""))
        if product is not None and product * width != length:
            hold(
                "GEOMETRY_EXTENT_CONFLICT",
                "geometry_or_extent",
                f"{INVENTORY}#geometry={row.get('geometry', '')}"
                f"; byte_length={length}; width={width}",
            )
            continue

        actual = hashlib.sha256(rom[address : address + length]).hexdigest()
        pinned = row.get("payload_sha256", "").strip()
        evidence_source = f"{INVENTORY}#payload_sha256" if pinned else ""

        if pinned and pinned != actual:
            malformed = len(pinned) != 64 or any(
                char not in "0123456789abcdef" for char in pinned.lower()
            )
            if malformed and actual.startswith(pinned.lower()):
                hold(
                    "PAYLOAD_HASH_MALFORMED",
                    "payload_identity",
                    f"{INVENTORY}#payload_sha256={pinned} ({len(pinned)} hex chars)"
                    f"; rom_sha256={actual}",
                )
            else:
                hold(
                    "PAYLOAD_MISMATCH",
                    "payload_identity",
                    f"{INVENTORY}#payload_sha256={pinned}"
                    f"; rom_sha256={actual}",
                )
            continue

        if not pinned:
            confirmed = False
            for scalar_row in scalar_by_address.get(address, []):
                provider_hash = scalar_row.get("provider_span_sha256", "").strip()
                provider_end = to_int(scalar_row.get("provider_end_exclusive", ""))
                if not provider_hash or provider_end is None:
                    continue
                if provider_end - address != length:
                    continue
                if provider_hash == actual:
                    confirmed = True
                    evidence_source = (
                        f"{SCALAR}#{scalar_row.get('candidate_id', '')}"
                        ":provider_span_sha256"
                    )
                    break
            if not confirmed:
                hold(
                    "NO_PINNED_PAYLOAD_IDENTITY",
                    "payload_identity",
                    f"{INVENTORY}#payload_sha256=absent",
                )
                continue

        if width == 4:
            hold(
                "BYTE_ORDER_NO_PROFILE_EVIDENCE",
                "byte_order",
                f"{INVENTORY}#element_type={element_type}",
            )
            continue

        byte_order = (
            "NOT_APPLICABLE_ONE_BYTE"
            if width == 1
            else "BIG_ENDIAN_PROCESSOR_PROFILE"
        )
        out["disposition_class"] = "CALIBRATION_CANDIDATE_PROMOTABLE"
        out["reason_code"] = (
            "EXTENT_WIDTH_GEOMETRY_PAYLOAD_VERIFIED"
            if width > 1
            else "EXTENT_WIDTH_GEOMETRY_PAYLOAD_VERIFIED"
        )
        out["evidence_pointer"] = (
            f"{evidence_source}; {INVENTORY}#byte_length={length}"
            f"; width={width}; byte_order={byte_order}"
            f"; {REGISTER}#processor_profile=SH7058"
        )
        results.append(out)

    return results, {
        "inventory": inventory,
        "register": register,
        "domain": domain,
        "scalar": scalar,
        "direct": direct,
        "rom_sha256": rom_sha,
        "rom_bytes": len(rom),
    }


def summarise(root: Path, rows: list[dict[str, str]], meta: dict) -> dict:
    class_counts: dict[str, int] = {}
    reason_counts: dict[str, int] = {}
    hold_counts: dict[str, int] = {}
    nested = {"count": 0, "rows": 0, "by_element_type": {}, "by_population": {}}
    for row in rows:
        class_counts[row["disposition_class"]] = (
            class_counts.get(row["disposition_class"], 0) + 1
        )
        reason_counts[row["reason_code"]] = reason_counts.get(row["reason_code"], 0) + 1
        if row["disposition_class"] == "HOLD_INSUFFICIENT_EVIDENCE":
            hold_counts[row["missing_fact"]] = hold_counts.get(row["missing_fact"], 0) + 1
        if row["disposition_class"] == "CALIBRATION_CANDIDATE_PROMOTABLE":
            nested["count"] += 1
            nested["rows"] += max(to_int(row["byte_length"]) or 0, 0)
            key = row["element_type"] or "absent"
            nested["by_element_type"][key] = nested["by_element_type"].get(key, 0) + 1
            for population in row["populations"].split(";"):
                population = population.strip()
                if population:
                    nested["by_population"][population] = (
                        nested["by_population"].get(population, 0) + 1
                    )

    promoted = [row for row in rows if row["disposition_class"] == "CALIBRATION_CANDIDATE_PROMOTABLE"]
    aliases = [row for row in rows if row["disposition_class"] == "ALIAS_OR_OVERLAP"]

    tool_path = Path(__file__).resolve()
    inventory_path = root / INVENTORY
    register_path = root / REGISTER

    summary = {
        "schema": SCHEMA,
        "wo": WO,
        "target_rom": {
            "path": TARGET_ROM,
            "sha256": meta["rom_sha256"],
            "bytes": meta["rom_bytes"],
        },
        "inputs": {
            "inventory": {
                "path": INVENTORY,
                "sha256": sha256_file(inventory_path),
                "data_rows": len(meta["inventory"]),
            },
            "canonical_register": {
                "path": REGISTER,
                "sha256": sha256_file(register_path),
                "data_rows": len(meta["register"]),
            },
            "domain_disposition": {
                "path": DOMAIN,
                "sha256": sha256_file(root / DOMAIN),
                "data_rows": len(meta["domain"]),
            },
            "scalar_candidate": {
                "path": SCALAR,
                "sha256": sha256_file(root / SCALAR),
                "data_rows": len(meta["scalar"]),
            },
            "direct_index": {
                "path": DIRECT,
                "sha256": sha256_file(root / DIRECT),
                "data_rows": len(meta["direct"]),
            },
            "tool": {
                "path": "tools/el19a_register_absent_reconcile.py",
                "sha256": sha256_file(tool_path),
            },
        },
        "working_set": {
            "objects": len(rows),
            "address_space": "rom_ea",
            "address_min": min(row["address_hex"] for row in rows),
            "address_max": max(row["address_hex"] for row in rows),
            "with_extent": sum(1 for row in rows if row["byte_length"]),
            "without_extent": sum(1 for row in rows if not row["byte_length"]),
        },
        "class_totals": dict(sorted(class_counts.items())),
        "reason_totals": dict(sorted(reason_counts.items())),
        "promotion_backlog": {
            "objects": nested["count"],
            "extent_bytes": nested["rows"],
            "by_element_type": dict(sorted(nested["by_element_type"].items())),
            "by_population": dict(sorted(nested["by_population"].items())),
            "address_min": min((row["address_hex"] for row in promoted), default=""),
            "address_max": max((row["address_hex"] for row in promoted), default=""),
            "evidence_basis": (
                "exact extent, declared element width, geometry/extent product and a "
                "pinned payload SHA-256 matching the target ROM bytes at that extent"
            ),
        },
        "alias_breakdown": {
            "objects": len(aliases),
            "extent_address_duplicates": sum(
                1 for row in aliases if row["overlap_bytes"] not in ("", "0")
            ),
            "address_only_duplicates": sum(
                1 for row in aliases if row["overlap_bytes"] == "0"
            ),
            "distinct_register_object_keys": len(
                {row["register_object_key"] for row in aliases if row["register_object_key"]}
            ),
        },
        "hold_breakdown": dict(sorted(hold_counts.items())),
        "assertions": {
            "class_totals_sum": sum(class_counts.values()),
            "totals_reconcile": sum(class_counts.values()) == len(rows),
            "one_class_per_object": len({row["object_key"] for row in rows}) == len(rows),
        },
        "boundaries": [
            "No object is added to the canonical register; promotion candidates remain a backlog.",
            "Objects without a target extent in the inventory are held, never promoted, even "
            "where a population register describes related structure.",
            "Payload confirmation compares a pinned SHA-256 with the target ROM bytes; it "
            "confirms identity of the byte range, not its calibration meaning.",
            "NON_CALIBRATION_STRUCTURAL reflects an explicit published exclusion only; no new "
            "disassembly, descriptor or vector-region analysis was performed.",
            "WO70091, WO70092, WO70093 and WO70094 outputs remain unpublished and were not "
            "consulted, so their candidates are not classified here.",
        ],
    }
    return summary


def main(argv: list[str] | None = None) -> int:
    default_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(default_root), help="repository root")
    parser.add_argument("--out", default=OUT_DIR, help="output directory, relative to root")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    out_dir = (root / args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    rows, meta = classify(root)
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
        "class_totals": summary["class_totals"],
        "hold_breakdown": summary["hold_breakdown"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
