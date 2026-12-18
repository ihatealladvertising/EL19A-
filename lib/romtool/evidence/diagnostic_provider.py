"""Optional evidence provider for diagnostic/rosetta index artifacts.

Wraps tools/extract_diagnostic_rosetta.py outputs (OBD Mode 01 PID map,
Consult Mode 22 CID map, DTC/writers crosswalk, SH7058 MMIO census).
Validates ROM MD5 and listing SHA-256 before exposing any payload.

The original summary keys remain available for compatibility. Every index
also exposes its complete source rows. When the optional DTC crosswalk is
present, it is validated and exposed as a separate typed namespace; its
ordinal pointer join is navigation only, not semantic handler attribution.
"""

from __future__ import annotations

import csv
import hashlib
import os
from pathlib import Path
from typing import Any

from .provider import (
    EVIDENCE_CLASS_HEURISTIC,
    Provider,
    ProviderError,
    ProviderResult,
    sha256_file,
)

_DTC_RECORD_BASE = 0x12E38
_DTC_RECORD_STRIDE = 0x0C
_DTC_RECORD_COUNT = 198
_DTC_POINTER_BASE = 0x13780
_DTC_POINTER_STRIDE = 4
_DTC_RAM_BASE = 0xFFFFA074
_DTC_RAM_STRIDE = 3


def _number(value: str, field: str, row_number: int) -> int:
    text_value = str(value).strip()
    try:
        return int(text_value, 0)
    except (TypeError, ValueError):
        try:
            # The established crosswalk uses bare uppercase hex for RAM EAs.
            if text_value and all(ch in "0123456789abcdefABCDEF" for ch in text_value):
                return int(text_value, 16)
        except ValueError:
            pass
        raise ProviderError(
            "DTC crosswalk row {} has invalid {}: {!r}".format(row_number, field, value)
        )


class DiagnosticProvider(Provider):
    provider_id = "sh705x.diagnostic_index"
    evidence_class = EVIDENCE_CLASS_HEURISTIC

    def __init__(
        self,
        rom_path: str | os.PathLike[str],
        listing_path: str | os.PathLike[str],
        index_dir: str | os.PathLike[str] = "INDEX",
        expected_rom_md5: str = "46991697c502052752a2cabcb84c9e27",
        expected_listing_sha256: str = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        expected_index_hashes: dict[str, str] | None = None,
    ) -> None:
        self.rom_path = str(rom_path)
        self.listing_path = str(listing_path)
        self.index_dir = str(index_dir)
        self.expected_rom_md5 = expected_rom_md5
        self.expected_listing_sha256 = expected_listing_sha256
        self.expected_index_hashes = {
            str(name): str(digest).lower()
            for name, digest in (expected_index_hashes or {}).items()
        }
        self._index_files = [
            "obd_mode01_pid_map.tsv",
            "consult_mode22_pid_map.tsv",
            "dtc_198_and_writers.tsv",
            "sh7058_mmio_census.tsv",
        ]
        self._dtc_crosswalk_name = "dtc_198_crosswalk.tsv"

    def _source_paths(self) -> list[str]:
        paths = [self.rom_path, self.listing_path] + [
            str(Path(self.index_dir) / name) for name in self._index_files
        ]
        crosswalk = Path(self.index_dir) / self._dtc_crosswalk_name
        if crosswalk.exists():
            paths.append(str(crosswalk))
        return paths

    def _source_hashes(self) -> dict[str, str]:
        hashes: dict[str, str] = {}
        for path in (self.rom_path, self.listing_path):
            p = Path(path)
            if p.exists():
                hashes[p.name] = sha256_file(p)
        for name in self._index_files + [self._dtc_crosswalk_name]:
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
        listing = Path(self.listing_path)
        if not listing.exists():
            missing.append(self.listing_path)
        else:
            actual_sha = sha256_file(listing)
            if actual_sha.lower() != self.expected_listing_sha256.lower():
                mismatched.append(self.listing_path)
                reason += "listing SHA-256 mismatch; "
        for name in self._index_files:
            path = Path(self.index_dir) / name
            if not path.exists():
                missing.append(str(path))
        for name, expected_hash in self.expected_index_hashes.items():
            path = Path(self.index_dir) / name
            if not path.exists():
                if str(path) not in missing:
                    missing.append(str(path))
                continue
            actual_hash = sha256_file(path).lower()
            if actual_hash != expected_hash:
                mismatched.append(str(path))
                reason += "index SHA-256 mismatch; "
        if missing or mismatched:
            return missing, mismatched, reason.rstrip("; ") or "source input validation failed"
        return [], [], ""

    def _read_tsv(self, path: Path) -> tuple[list[str], list[dict[str, str]]]:
        with open(path, "r", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            columns = list(reader.fieldnames or [])
            rows = list(reader)
        if not columns:
            raise ProviderError("index TSV has no header: {}".format(path))
        if not rows:
            raise ProviderError("index TSV contains a header but no data rows: {}".format(path))
        if any(None in row for row in rows):
            raise ProviderError("index TSV has rows with more fields than its header: {}".format(path))
        return columns, rows

    def _load_dtc_crosswalk(self, path: Path, rom_bytes: bytes) -> dict[str, Any]:
        columns, rows = self._read_tsv(path)
        required = {
            "slot_idx", "pcode", "dtc_u16_hex", "ram_slot_base",
            "ram_slot_end", "rec_rom_addr", "dword_13780_ptr",
            "flag_byte_at_ptr",
        }
        missing_columns = sorted(required - set(columns))
        if missing_columns:
            raise ProviderError(
                "DTC crosswalk missing required columns: {}".format(", ".join(missing_columns))
            )
        if len(rows) != _DTC_RECORD_COUNT:
            raise ProviderError(
                "DTC crosswalk expected {} rows, found {}".format(_DTC_RECORD_COUNT, len(rows))
            )

        seen_slots: set[int] = set()
        records: list[dict[str, Any]] = []
        byte_verified = len(rom_bytes) >= (
            _DTC_POINTER_BASE + _DTC_RECORD_COUNT * _DTC_POINTER_STRIDE
        )
        for row_number, row in enumerate(rows, start=2):
            slot = _number(row["slot_idx"], "slot_idx", row_number)
            if slot in seen_slots:
                raise ProviderError("DTC crosswalk contains duplicate slot {}".format(slot))
            seen_slots.add(slot)
            if not 0 <= slot < _DTC_RECORD_COUNT:
                raise ProviderError("DTC slot {} is outside 0..197".format(slot))

            record_ea = _number(row["rec_rom_addr"], "rec_rom_addr", row_number)
            ram_base = _number(row["ram_slot_base"], "ram_slot_base", row_number)
            ram_end = _number(row["ram_slot_end"], "ram_slot_end", row_number)
            pointer_ea = _DTC_POINTER_BASE + slot * _DTC_POINTER_STRIDE
            pointer_value = _number(row["dword_13780_ptr"], "dword_13780_ptr", row_number)
            code_value = _number(row["dtc_u16_hex"], "dtc_u16_hex", row_number)
            expected_record = _DTC_RECORD_BASE + slot * _DTC_RECORD_STRIDE
            expected_ram = _DTC_RAM_BASE + slot * _DTC_RAM_STRIDE
            if record_ea != expected_record:
                raise ProviderError("DTC slot {} record address mismatch".format(slot))
            if ram_base != expected_ram or ram_end != expected_ram + 2:
                raise ProviderError("DTC slot {} RAM status extent mismatch".format(slot))

            record_bytes = pointer_bytes = descriptor_word = None
            flag_value = _number(row["flag_byte_at_ptr"], "flag_byte_at_ptr", row_number)
            if byte_verified:
                record_bytes = rom_bytes[record_ea:record_ea + _DTC_RECORD_STRIDE]
                pointer_bytes = rom_bytes[pointer_ea:pointer_ea + _DTC_POINTER_STRIDE]
                descriptor_word = rom_bytes[pointer_value:pointer_value + 4]
                if len(record_bytes) != _DTC_RECORD_STRIDE or int.from_bytes(
                    record_bytes[6:8], "big"
                ) != code_value:
                    raise ProviderError(
                        "DTC slot {} ROM record/code mismatch at 0x{:X}".format(slot, record_ea)
                    )
                if len(pointer_bytes) != 4 or int.from_bytes(pointer_bytes, "big") != pointer_value:
                    raise ProviderError(
                        "DTC slot {} ROM pointer mismatch at 0x{:X}".format(slot, pointer_ea)
                    )
                if len(descriptor_word) != 4 or descriptor_word[0] != flag_value:
                    raise ProviderError(
                        "DTC slot {} descriptor target/flag mismatch at 0x{:X}".format(
                            slot, pointer_value
                        )
                    )

            records.append({
                "kind": "dtc_record",
                "slot": slot,
                "pcode": row["pcode"],
                "code_u16": code_value,
                "record_rom_ea": record_ea,
                "record_length": _DTC_RECORD_STRIDE,
                "record_bytes_hex": record_bytes.hex().upper() if record_bytes is not None else None,
                "runtime_status": {
                    "kind": "runtime_status_slot",
                    "ram_base": ram_base,
                    "length": 3,
                    "byte_addresses": [ram_base, ram_base + 1, ram_base + 2],
                },
                "descriptor_pointer_entry": {
                    "kind": "descriptor_pointer_entry",
                    "table_entry_rom_ea": pointer_ea,
                    "raw_pointer_value": pointer_value,
                    "pointer_bytes_hex": pointer_bytes.hex().upper() if pointer_bytes is not None else None,
                    "candidate_target_rom_ea": pointer_value,
                    "resolved_target_rom_ea": pointer_value if byte_verified else None,
                    "target_first_word_hex": descriptor_word.hex().upper() if descriptor_word is not None else None,
                    "target_flag_byte_verified": bool(byte_verified),
                    "flag_byte_at_target": flag_value,
                    "association": "ordinal_navigation_only_semantics_unproven",
                },
                "source_row": row,
                "evidence_level": "ROM_BYTE_VERIFIED" if byte_verified else "INDEX_ONLY",
                "is_target_proof": bool(byte_verified),
            })

        if seen_slots != set(range(_DTC_RECORD_COUNT)):
            raise ProviderError("DTC crosswalk slots are not the complete contiguous range 0..197")
        records.sort(key=lambda item: item["slot"])
        runtime_status_slots = [
            {
                "slot": record["slot"],
                "pcode": record["pcode"],
                "code_u16": record["code_u16"],
                **record["runtime_status"],
                "evidence_level": record["evidence_level"],
                "is_target_proof": record["is_target_proof"],
            }
            for record in records
        ]
        descriptor_pointer_entries = [
            {
                "slot": record["slot"],
                "pcode": record["pcode"],
                "code_u16": record["code_u16"],
                **record["descriptor_pointer_entry"],
                "evidence_level": record["evidence_level"],
                "is_target_proof": record["is_target_proof"],
            }
            for record in records
        ]
        return {
            "row_count": len(records),
            "columns": columns,
            "rows": records,
            "runtime_status_slots": runtime_status_slots,
            "descriptor_pointer_entries": descriptor_pointer_entries,
            "record_extent": {
                "start": _DTC_RECORD_BASE,
                "end_exclusive": _DTC_RECORD_BASE + _DTC_RECORD_COUNT * _DTC_RECORD_STRIDE,
                "stride": _DTC_RECORD_STRIDE,
            },
            "pointer_extent": {
                "start": _DTC_POINTER_BASE,
                "end_exclusive": _DTC_POINTER_BASE + _DTC_RECORD_COUNT * _DTC_POINTER_STRIDE,
                "stride": _DTC_POINTER_STRIDE,
            },
            "runtime_status_extent": {
                "start": _DTC_RAM_BASE,
                "end_exclusive": _DTC_RAM_BASE + _DTC_RECORD_COUNT * _DTC_RAM_STRIDE,
                "stride": _DTC_RAM_STRIDE,
            },
            "rom_byte_verification": "verified" if byte_verified else "not_applicable_rom_too_small",
            "ordinal_pointer_semantics": "unproven",
        }

    def _load_payload(self) -> tuple[dict[str, Any], str | None]:
        payload: dict[str, Any] = {}
        for name in self._index_files:
            path = Path(self.index_dir) / name
            columns, rows = self._read_tsv(path)
            payload[name] = {
                "row_count": len(rows),
                "columns": columns,
                "first_row": rows[0],
                "rows": rows,
                "truncated": False,
            }

        crosswalk_path = Path(self.index_dir) / self._dtc_crosswalk_name
        if crosswalk_path.exists():
            payload["dtc_records"] = self._load_dtc_crosswalk(
                crosswalk_path, Path(self.rom_path).read_bytes()
            )
        else:
            payload["dtc_records"] = {
                "availability_state": "unavailable",
                "reason": "optional dtc_198_crosswalk.tsv is absent",
                "rows": [],
            }
        rom_bytes = Path(self.rom_path).read_bytes()
        repo_root = Path(__file__).resolve().parents[3]
        extractor_path = repo_root / "tools" / "extract_diagnostic_rosetta.py"
        provider_path = Path(__file__).resolve()
        fid = None
        if len(rom_bytes) >= 0x13AA0:
            fid = rom_bytes[0x13A98:0x13AA0].split(b"\x00", 1)[0].decode(
                "ascii", errors="replace"
            )
        payload["provenance"] = {
            "rom_md5": hashlib.md5(rom_bytes).hexdigest(),
            "rom_fid_at_0x13A98": fid,
            "listing_sha256": sha256_file(self.listing_path),
            "index_sha256": self._source_hashes(),
            "expected_index_hashes": dict(sorted(self.expected_index_hashes.items())),
            "provider_source_sha256": sha256_file(provider_path),
            "extractor_source_sha256": sha256_file(extractor_path) if extractor_path.exists() else None,
            "dtc_crosswalk_path": str(crosswalk_path) if crosswalk_path.exists() else None,
        }
        reference = "INDEX/{}".format(", ".join(self._index_files))
        if crosswalk_path.exists():
            reference += ", dtc_198_crosswalk.tsv"
        return payload, reference


__all__ = ["DiagnosticProvider"]
