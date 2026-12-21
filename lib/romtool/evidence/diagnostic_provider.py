"""Optional evidence providers for diagnostic/rosetta and 198-slot DTC indexes.

Wraps tools/extract_diagnostic_rosetta.py outputs:
- ``DiagnosticProvider``: OBD Mode 01 PID map, Consult Mode 22 CID map,
  ``dtc_198_and_writers.tsv``, and SH7058 MMIO census (with lossless rows).
- ``DtcProvider`` (WO90353): dedicated 198-slot typed DTC navigator joining
  ``dtc_198_crosswalk.tsv`` and ``dtc_198_and_writers.tsv``, validating slot/ROM
  record/pointer/RAM-slot formulas and independent target ROM bytes, while
  keeping DTC records, runtime status slots, descriptor pointers, and monitor
  caller associations strictly separate.
"""

from __future__ import annotations

import csv
import hashlib
import os
import struct
from pathlib import Path
from typing import Any, Optional

from .provider import (
    EVIDENCE_CLASS_HEURISTIC,
    Provider,
    ProviderError,
    ProviderResult,
    sha256_file,
)

EL19A_EXPECTED_ROM_MD5 = "46991697c502052752a2cabcb84c9e27"
EL19A_EXPECTED_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
EL19A_EXPECTED_LISTING_SHA256 = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549"

DEFAULT_DTC_RECORD_BASE = 0x12E38
DEFAULT_DTC_RECORD_STRIDE = 12
DEFAULT_DTC_POINTER_BASE = 0x13780
DEFAULT_DTC_POINTER_STRIDE = 4
DEFAULT_DTC_RAM_BASE = 0xFFFFA074
DEFAULT_DTC_RAM_STRIDE = 3
DEFAULT_DTC_SLOT_COUNT = 198


def _parse_hex_or_int(raw: str) -> int:
    text = str(raw).strip()
    if not text or text == "-":
        raise ProviderError(f"Expected numeric/hex token, got {raw!r}")
    if text.upper().startswith("FFFF") and len(text) == 8:
        return int(text, 16)
    if text.lower().startswith("0x"):
        return int(text, 16)
    return int(text, 16) if any(c in "abcdefABCDEF" for c in text) else int(text)


def _fmt_addr(addr: int) -> str:
    if addr >= 0xFFFF0000:
        return f"FFFF{addr & 0xFFFF:04X}"
    return f"0x{addr:05X}"


class DiagnosticProvider(Provider):
    provider_id = "sh705x.diagnostic_index"
    evidence_class = EVIDENCE_CLASS_HEURISTIC

    def __init__(
        self,
        rom_path: str | os.PathLike[str],
        listing_path: str | os.PathLike[str],
        index_dir: str | os.PathLike[str] = "INDEX",
        expected_rom_md5: str = EL19A_EXPECTED_ROM_MD5,
        expected_listing_sha256: str = EL19A_EXPECTED_LISTING_SHA256,
    ) -> None:
        self.rom_path = str(rom_path)
        self.listing_path = str(listing_path)
        self.index_dir = str(index_dir)
        self.expected_rom_md5 = expected_rom_md5
        self.expected_listing_sha256 = expected_listing_sha256
        self._index_files = [
            "obd_mode01_pid_map.tsv",
            "consult_mode22_pid_map.tsv",
            "dtc_198_and_writers.tsv",
            "sh7058_mmio_census.tsv",
        ]

    def _source_paths(self) -> list[str]:
        return [self.rom_path, self.listing_path] + [
            str(Path(self.index_dir) / name) for name in self._index_files
        ]

    def _source_hashes(self) -> dict[str, str]:
        hashes: dict[str, str] = {}
        for path in (self.rom_path, self.listing_path):
            p = Path(path)
            if p.exists():
                hashes[p.name] = sha256_file(p)
        for name in self._index_files:
            p = Path(self.index_dir) / name
            if p.exists():
                hashes[name] = sha256_file(p)
        return hashes

    def _probe_inputs(self) -> tuple[list[str], list[str], str]:
        missing: list[str] = []
        mismatched: list[str] = []
        reason = ""

        rom = Path(self.rom_path)
        if not rom.exists():
            missing.append(self.rom_path)
        else:
            actual_md5 = hashlib.md5(rom.read_bytes()).hexdigest()
            if actual_md5.lower() != self.expected_rom_md5.lower():
                mismatched.append(self.rom_path)
                reason += "ROM MD5 mismatch; "

        lst = Path(self.listing_path)
        if not lst.exists():
            missing.append(self.listing_path)
        else:
            actual_lst_sha = sha256_file(lst)
            if actual_lst_sha.lower() != self.expected_listing_sha256.lower():
                mismatched.append(self.listing_path)
                reason += "listing SHA-256 mismatch; "

        for name in self._index_files:
            p = Path(self.index_dir) / name
            if not p.exists():
                missing.append(str(p))

        if missing or mismatched:
            return missing, mismatched, reason.rstrip("; ") or "source input validation failed"

        return [], [], ""

    def _load_payload(self) -> tuple[dict[str, Any], str | None]:
        payload: dict[str, Any] = {}
        for name in self._index_files:
            p = Path(self.index_dir) / name
            rows: list[dict[str, str]] = []
            with open(p, "r", encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream, delimiter="\t")
                for row in reader:
                    rows.append(dict(row))
                columns = list(reader.fieldnames or [])
            if not rows:
                raise ProviderError("index TSV contains a header but no data rows: {}".format(p))
            payload[name] = {
                "row_count": len(rows),
                "columns": columns or list(rows[0].keys()),
                "first_row": rows[0],
                "rows": rows,
                "truncated": False,
            }
        reference = "INDEX/{}".format(", ".join(self._index_files))
        return payload, reference


class DtcProvider(Provider):
    """WO90353 typed 198-slot DTC and diagnostic-monitor index provider.

    Loads lossless rows from ``dtc_198_crosswalk.tsv`` and ``dtc_198_and_writers.tsv``,
    validates target ROM identity and formulas (record, pointer, RAM slot), and verifies
    every 12-byte ROM record and 4-byte descriptor pointer against raw target ROM bytes.
    """

    provider_id = "sh705x.dtc_index"
    evidence_class = EVIDENCE_CLASS_HEURISTIC

    def __init__(
        self,
        rom_path: str | os.PathLike[str],
        index_dir: str | os.PathLike[str] = "INDEX",
        listing_path: Optional[str | os.PathLike[str]] = None,
        expected_rom_sha256: Optional[str] = EL19A_EXPECTED_ROM_SHA256,
        expected_rom_md5: Optional[str] = None,
        expected_listing_sha256: Optional[str] = None,
        expected_index_hashes: Optional[dict[str, str]] = None,
        verify_rom_bytes: bool = True,
        expected_slot_count: int = DEFAULT_DTC_SLOT_COUNT,
        record_base: int = DEFAULT_DTC_RECORD_BASE,
        record_stride: int = DEFAULT_DTC_RECORD_STRIDE,
        pointer_base: int = DEFAULT_DTC_POINTER_BASE,
        pointer_stride: int = DEFAULT_DTC_POINTER_STRIDE,
        ram_slot_base: int = DEFAULT_DTC_RAM_BASE,
        ram_slot_stride: int = DEFAULT_DTC_RAM_STRIDE,
    ) -> None:
        self.rom_path = str(rom_path)
        self.index_dir = str(index_dir)
        self.listing_path = str(listing_path) if listing_path is not None else None
        self.expected_rom_sha256 = expected_rom_sha256
        self.expected_rom_md5 = expected_rom_md5
        self.expected_listing_sha256 = expected_listing_sha256
        self.expected_index_hashes = dict(expected_index_hashes or {})
        self.verify_rom_bytes = bool(verify_rom_bytes)
        self.expected_slot_count = int(expected_slot_count)
        self.record_base = int(record_base)
        self.record_stride = int(record_stride)
        self.pointer_base = int(pointer_base)
        self.pointer_stride = int(pointer_stride)
        self.ram_slot_base = int(ram_slot_base)
        self.ram_slot_stride = int(ram_slot_stride)
        self._crosswalk_file = "dtc_198_crosswalk.tsv"
        self._writers_file = "dtc_198_and_writers.tsv"

    def _source_paths(self) -> list[str]:
        paths = [
            self.rom_path,
            str(Path(self.index_dir) / self._crosswalk_file),
            str(Path(self.index_dir) / self._writers_file),
        ]
        if self.listing_path is not None:
            paths.append(self.listing_path)
        return paths

    def _source_hashes(self) -> dict[str, str]:
        hashes: dict[str, str] = {}
        for p_str in self._source_paths():
            p = Path(p_str)
            if p.exists():
                key = p.name
                hashes[key] = sha256_file(p)
        return hashes

    def _probe_inputs(self) -> tuple[list[str], list[str], str]:
        missing: list[str] = []
        mismatched: list[str] = []
        reasons: list[str] = []

        rom = Path(self.rom_path)
        if not rom.exists():
            missing.append(self.rom_path)
        else:
            raw_rom = rom.read_bytes()
            if self.expected_rom_sha256 is not None:
                actual_sha = hashlib.sha256(raw_rom).hexdigest()
                if actual_sha.lower() != self.expected_rom_sha256.lower():
                    mismatched.append(self.rom_path)
                    reasons.append("ROM SHA-256 mismatch")
            if self.expected_rom_md5 is not None:
                actual_md5 = hashlib.md5(raw_rom).hexdigest()
                if actual_md5.lower() != self.expected_rom_md5.lower():
                    mismatched.append(self.rom_path)
                    reasons.append("ROM MD5 mismatch")

        if self.listing_path is not None:
            lst = Path(self.listing_path)
            if not lst.exists():
                missing.append(self.listing_path)
            elif self.expected_listing_sha256 is not None:
                if sha256_file(lst).lower() != self.expected_listing_sha256.lower():
                    mismatched.append(self.listing_path)
                    reasons.append("listing SHA-256 mismatch")

        for name in (self._crosswalk_file, self._writers_file):
            p = Path(self.index_dir) / name
            if not p.exists():
                missing.append(str(p))
            elif name in self.expected_index_hashes:
                if sha256_file(p).lower() != self.expected_index_hashes[name].lower():
                    mismatched.append(str(p))
                    reasons.append(f"hash mismatch for {name}")

        if missing or mismatched:
            return missing, mismatched, "; ".join(reasons) or "source input validation failed"
        return [], [], ""

    @staticmethod
    def _read_tsv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
        rows: list[dict[str, str]] = []
        with open(path, "r", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            columns = list(reader.fieldnames or [])
            for row in reader:
                rows.append(dict(row))
        if not rows:
            raise ProviderError(f"DTC index TSV contains header only or zero rows: {path}")
        return columns, rows

    def _load_payload(self) -> tuple[dict[str, Any], str | None]:
        cw_path = Path(self.index_dir) / self._crosswalk_file
        wr_path = Path(self.index_dir) / self._writers_file
        cw_cols, cw_rows = self._read_tsv(cw_path)
        wr_cols, wr_rows = self._read_tsv(wr_path)

        required_cw = {
            "slot_idx", "pcode", "dtc_u16_hex", "ram_slot_base",
            "ram_slot_end", "rec_rom_addr", "dword_13780_ptr",
        }
        missing_cw = sorted(required_cw - set(cw_cols))
        if missing_cw:
            raise ProviderError(f"{cw_path} missing required columns: {missing_cw}")

        required_wr = {"slot_idx", "pcode", "function", "pc", "access_kind", "via", "target_ram"}
        missing_wr = sorted(required_wr - set(wr_cols))
        if missing_wr:
            raise ProviderError(f"{wr_path} missing required columns: {missing_wr}")

        if len(cw_rows) != self.expected_slot_count:
            raise ProviderError(
                f"Expected {self.expected_slot_count} DTC slots in {cw_path}, found {len(cw_rows)}"
            )

        rom_bytes = Path(self.rom_path).read_bytes() if self.verify_rom_bytes else b""
        min_rom_len = max(
            self.record_base + self.expected_slot_count * self.record_stride,
            self.pointer_base + self.expected_slot_count * self.pointer_stride,
        )
        if self.verify_rom_bytes and len(rom_bytes) < min_rom_len:
            raise ProviderError(
                f"ROM image too small ({len(rom_bytes)} bytes) for DTC tables requiring >= 0x{min_rom_len:X}"
            )

        # Index writer/reader events by slot_idx, validating range 0 .. expected_slot_count - 1.
        # Non-slot post_slot_flags observations (slot_idx == -1, region != 'slot_array')
        # are preserved separately so post-table bytes are never collapsed into a fake slot 198.
        events_by_slot: dict[int, list[dict[str, str]]] = {}
        post_slot_flags_events: list[dict[str, str]] = []
        for ev in wr_rows:
            try:
                slot = int(str(ev.get("slot_idx", "")).strip())
            except ValueError as exc:
                raise ProviderError(f"Invalid slot_idx in {wr_path}: {ev.get('slot_idx')!r}") from exc
            region = str(ev.get("region", "")).strip()
            if slot == -1 and region != "slot_array":
                post_slot_flags_events.append(ev)
                continue
            if slot < 0 or slot >= self.expected_slot_count:
                raise ProviderError(
                    f"Out-of-range slot_idx={slot} in {wr_path} (expected 0..{self.expected_slot_count - 1})"
                )
            events_by_slot.setdefault(slot, []).append(ev)

        seen_slots: set[int] = set()
        dtc_records: list[dict[str, Any]] = []
        runtime_status_slots: list[dict[str, Any]] = []
        descriptor_pointers: list[dict[str, Any]] = []
        monitor_associations: list[dict[str, Any]] = []
        pcode_counts: dict[str, int] = {}

        for row in cw_rows:
            try:
                slot = int(str(row["slot_idx"]).strip())
            except ValueError as exc:
                raise ProviderError(f"Invalid slot_idx in {cw_path}: {row['slot_idx']!r}") from exc
            if slot < 0 or slot >= self.expected_slot_count:
                raise ProviderError(
                    f"Out-of-range slot_idx={slot} in {cw_path} (expected 0..{self.expected_slot_count - 1})"
                )
            if slot in seen_slots:
                raise ProviderError(f"Duplicate slot_idx={slot} in {cw_path}")
            seen_slots.add(slot)

            pcode = str(row["pcode"]).strip()
            pcode_counts[pcode] = pcode_counts.get(pcode, 0) + 1

            expected_rec_addr = self.record_base + slot * self.record_stride
            actual_rec_addr = _parse_hex_or_int(row["rec_rom_addr"])
            if actual_rec_addr != expected_rec_addr:
                raise ProviderError(
                    f"Slot {slot} rec_rom_addr mismatch: expected 0x{expected_rec_addr:05X}, got {row['rec_rom_addr']!r}"
                )

            expected_ram_base = self.ram_slot_base + slot * self.ram_slot_stride
            expected_ram_end = expected_ram_base + self.ram_slot_stride - 1
            actual_ram_base = _parse_hex_or_int(row["ram_slot_base"])
            actual_ram_end = _parse_hex_or_int(row["ram_slot_end"])
            if actual_ram_base != expected_ram_base or actual_ram_end != expected_ram_end:
                raise ProviderError(
                    f"Slot {slot} RAM slot mismatch: expected {_fmt_addr(expected_ram_base)}..{_fmt_addr(expected_ram_end)}, "
                    f"got {row['ram_slot_base']}..{row['ram_slot_end']}"
                )

            expected_ptr_addr = self.pointer_base + slot * self.pointer_stride
            expected_ptr_val = _parse_hex_or_int(row["dword_13780_ptr"])
            dtc_u16_expected = _parse_hex_or_int(row["dtc_u16_hex"])

            raw_rec_hex: Optional[str] = None
            raw_ptr_u32_hex: Optional[str] = None
            ev_level = "INDEX_ONLY"
            target_proof = False
            if self.verify_rom_bytes:
                rec_bytes = rom_bytes[expected_rec_addr:expected_rec_addr + self.record_stride]
                raw_rec_hex = rec_bytes.hex().upper()
                decoded_u16 = struct.unpack(">H", rec_bytes[6:8])[0]
                if decoded_u16 != dtc_u16_expected:
                    raise ProviderError(
                        f"ROM record DTC mismatch at slot {slot} (0x{expected_rec_addr:05X}): "
                        f"expected 0x{dtc_u16_expected:04X}, ROM has 0x{decoded_u16:04X}"
                    )
                ptr_bytes = rom_bytes[expected_ptr_addr:expected_ptr_addr + self.pointer_stride]
                ptr_u32 = struct.unpack(">I", ptr_bytes)[0]
                raw_ptr_u32_hex = f"0x{ptr_u32:08X}"
                if ptr_u32 != expected_ptr_val:
                    raise ProviderError(
                        f"ROM pointer mismatch at slot {slot} (0x{expected_ptr_addr:05X}): "
                        f"expected 0x{expected_ptr_val:08X}, ROM has 0x{ptr_u32:08X}"
                    )
                ev_level = "ROM_BYTE_VERIFIED"
                target_proof = True

            # 1. DTC record
            dtc_records.append({
                "slot_idx": slot,
                "pcode": pcode,
                "dtc_u16_hex": f"0x{dtc_u16_expected:04X}",
                "rom_ea_hex": f"0x{expected_rec_addr:05X}",
                "file_offset_hex": f"0x{expected_rec_addr:05X}",
                "byte_length": self.record_stride,
                "raw_record_hex": raw_rec_hex,
                "fields": {
                    "w0_prefix": row.get("w0_prefix", ""),
                    "w1_flags": row.get("w1_flags", ""),
                    "w4_flags": row.get("w4_flags", ""),
                },
                "evidence_level": ev_level,
                "is_target_proof": target_proof,
            })

            # 2. Runtime DTC/event status slot
            slot_events = events_by_slot.get(slot, [])
            runtime_status_slots.append({
                "slot_idx": slot,
                "pcode": pcode,
                "ram_base": _fmt_addr(expected_ram_base),
                "ram_end": _fmt_addr(expected_ram_end),
                "byte_offsets": list(range(self.ram_slot_stride)),
                "writer_count": int(row.get("writer_count") or 0),
                "direct_writer_count": int(row.get("direct_writer_count") or 0),
                "write_helper_count": int(row.get("write_helper_count") or 0),
                "read_helper_count": int(row.get("read_helper_count") or 0),
                "events": slot_events,
                "evidence_level": "ROM_BYTE_VERIFIED" if self.verify_rom_bytes else "INDEX_ONLY",
            })

            # 3. Descriptor/handler pointer entry (ordinal join key only)
            descriptor_pointers.append({
                "slot_idx": slot,
                "ordinal_pcode": pcode,
                "pointer_table_addr_hex": f"0x{expected_ptr_addr:05X}",
                "raw_u32_hex": raw_ptr_u32_hex,
                "resolved_rom_target_hex": f"0x{expected_ptr_val:05X}",
                "flag_byte_at_ptr": row.get("flag_byte_at_ptr", ""),
                "semantic_link_proven": False,
                "evidence_level": ev_level,
                "is_target_proof": target_proof,
                "note": "Ordinal join key only; handler/semantic association requires traced consumer proof.",
            })

            # 4. Monitor/caller association summary + event-level callsite links
            for ev in slot_events:
                is_write_helper = ev.get("access_kind") == "write_helper"
                monitor_associations.append({
                    "slot_idx": slot,
                    "pcode": pcode,
                    "callsite_pc": ev.get("pc", ""),
                    "caller_function": ev.get("function", ""),
                    "access_kind": ev.get("access_kind", ""),
                    "helper_or_via": ev.get("via", ""),
                    "target_ram": ev.get("target_ram", ""),
                    "byte_in_slot": ev.get("byte_in_slot", ""),
                    "mask": ev.get("mask", ""),
                    "instruction": ev.get("instruction", ""),
                    "evidence_level": (
                        "CALLSITE_ARGUMENT_VERIFIED" if is_write_helper else "INDEX_ONLY"
                    ),
                })

        expected_set = set(range(self.expected_slot_count))
        if seen_slots != expected_set:
            missing_slots = sorted(expected_set - seen_slots)
            raise ProviderError(f"Missing expected DTC slot indices: {missing_slots[:10]}")

        duplicate_pcodes = {k: v for k, v in sorted(pcode_counts.items()) if v > 1}
        record_end = self.record_base + self.expected_slot_count * self.record_stride
        pointer_end = self.pointer_base + self.expected_slot_count * self.pointer_stride
        ram_end = self.ram_slot_base + self.expected_slot_count * self.ram_slot_stride - 1

        payload: dict[str, Any] = {
            "summary": {
                "slot_count": len(dtc_records),
                "writer_event_count": len(wr_rows),
                "slot_event_count": sum(len(v) for v in events_by_slot.values()),
                "post_slot_flags_event_count": len(post_slot_flags_events),
                "monitor_association_count": len(monitor_associations),
                "unique_pcodes": len(pcode_counts),
                "duplicate_pcode_count": len(duplicate_pcodes),
                "duplicate_pcodes": duplicate_pcodes,
                "rom_bytes_verified": self.verify_rom_bytes,
                "evidence_level": "ROM_BYTE_VERIFIED" if self.verify_rom_bytes else "INDEX_ONLY",
                "record_range": f"0x{self.record_base:05X}-0x{record_end:05X}",
                "pointer_range": f"0x{self.pointer_base:05X}-0x{pointer_end:05X}",
                "ram_status_range": f"{_fmt_addr(self.ram_slot_base)}-{_fmt_addr(ram_end)}",
                "non_calibration_policy": "research_evidence_only_never_promote_as_tunable_calibration",
            },
            "dtc_records": dtc_records,
            "runtime_status_slots": runtime_status_slots,
            "descriptor_pointers": descriptor_pointers,
            "monitor_associations": monitor_associations,
            "post_slot_flags_events": post_slot_flags_events,
            "raw_tables": {
                self._crosswalk_file: {
                    "row_count": len(cw_rows),
                    "columns": cw_cols,
                    "rows": cw_rows,
                    "truncated": False,
                },
                self._writers_file: {
                    "row_count": len(wr_rows),
                    "columns": wr_cols,
                    "rows": wr_rows,
                    "truncated": False,
                },
            },
        }
        reference = f"{self.index_dir}/{self._crosswalk_file}, {self.index_dir}/{self._writers_file}"
        return payload, reference

    def query(
        self,
        *,
        pcode: Optional[str] = None,
        slot_idx: Optional[int] = None,
        helper: Optional[str] = None,
        function: Optional[str] = None,
    ) -> dict[str, Any]:
        """Fetch and filter typed DTC records/slots without deduplicating codes."""
        result = self.fetch()
        if not result.is_available():
            return {
                "availability_state": result.availability_state,
                "reason": result.reason,
                "matches": [],
            }
        return {
            "availability_state": result.availability_state,
            "reason": result.reason,
            **filter_dtc_payload(
                result.payload,
                pcode=pcode,
                slot_idx=slot_idx,
                helper=helper,
                function=function,
            ),
        }


def filter_dtc_payload(
    payload: dict[str, Any],
    *,
    pcode: Optional[str] = None,
    slot_idx: Optional[int] = None,
    helper: Optional[str] = None,
    function: Optional[str] = None,
) -> dict[str, Any]:
    """Deterministically filter a loaded DtcProvider payload by code/slot/helper/function."""
    records = list(payload.get("dtc_records") or [])
    status_by_slot = {int(s["slot_idx"]): s for s in (payload.get("runtime_status_slots") or [])}
    ptr_by_slot = {int(p["slot_idx"]): p for p in (payload.get("descriptor_pointers") or [])}
    assoc_by_slot: dict[int, list[dict[str, Any]]] = {}
    for a in (payload.get("monitor_associations") or []):
        assoc_by_slot.setdefault(int(a["slot_idx"]), []).append(a)

    norm_pcode = pcode.strip().upper() if pcode else None
    norm_helper = helper.strip() if helper else None
    norm_func = function.strip() if function else None

    matches: list[dict[str, Any]] = []
    for rec in records:
        slot = int(rec["slot_idx"])
        if slot_idx is not None and slot != slot_idx:
            continue
        if norm_pcode is not None and str(rec["pcode"]).upper() != norm_pcode:
            continue
        slot_assocs = assoc_by_slot.get(slot, [])
        if norm_helper is not None and not any(
            norm_helper == a.get("helper_or_via") or norm_helper in str(a.get("helper_or_via", ""))
            for a in slot_assocs
        ):
            continue
        if norm_func is not None and not any(
            norm_func == a.get("caller_function") or norm_func in str(a.get("caller_function", ""))
            for a in slot_assocs
        ):
            continue
        matches.append({
            "slot_idx": slot,
            "dtc_record": rec,
            "runtime_status_slot": status_by_slot.get(slot),
            "descriptor_pointer": ptr_by_slot.get(slot),
            "monitor_associations": slot_assocs,
        })
    return {
        "match_count": len(matches),
        "matches": matches,
    }


__all__ = ["DiagnosticProvider", "DtcProvider", "filter_dtc_payload"]
