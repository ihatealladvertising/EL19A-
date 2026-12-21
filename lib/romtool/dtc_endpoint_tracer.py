"""WO90354 — EL19A DTC Monitor-to-Scalar and Signal/Actuator Endpoint Tracer.

Connects the typed 198-slot DTC index (``DtcProvider``, WO90353) with exact SH-2
target ROM instructions (``lib.romtool.processors.sh705x``) and runtime MMIO/RAM
consumer evidence without duplicating decoders or DTC parsers.

Discovery & research evidence ONLY:
- Never modifies ROM, calibration definitions, or RomRaider XML.
- Never promotes diagnostic operands into tuneable calibration scalars.
- Preserves distinct addresses, duplicate P-code slots, negative controls, and
  explicitly open semantic/unit/producer boundaries.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import struct
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from .evidence import DtcProvider, filter_dtc_payload
from .evidence.diagnostic_provider import (
    EL19A_EXPECTED_ROM_MD5,
    EL19A_EXPECTED_ROM_SHA256,
    sha256_file,
)
from .evidence.provider import ProviderError
from .processors.sh705x import (
    branch_target,
    bsr_target,
    is_bsr,
    resolve_pc_relative_pool,
    s8,
    s16,
    u16,
    u32,
)

LISTING_IDENTITY = "EL19A_NEXT6_16.lst (sha256:148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549)"
TOOL_REVISION = "dtc_endpoint_tracer_v1"
TARGET_FID = "8CMCKRN5"
TARGET_IMAGE = "VERSA f501.bin"

ENDPOINT_TSV_COLUMNS = [
    "endpoint_id",
    "population_class",
    "dtc_code",
    "slot_idx",
    "monitor_family",
    "ram_status_slot",
    "monitor_root",
    "caller_helper_chain",
    "callsite_pcs",
    "operand_kind",
    "rom_ea_hex",
    "file_offset_hex",
    "raw_bytes_hex",
    "width",
    "endianness",
    "signedness",
    "extension",
    "decoded_int",
    "consuming_pc_hex",
    "consuming_insn_hex",
    "operation",
    "branch_polarity_and_delay",
    "input_signal_provenance",
    "evidence_level",
    "candidate_class",
    "semantic_status",
    "non_calibration_policy",
    "notes",
]

PATH_TSV_COLUMNS = [
    "path_id",
    "destination_domain",
    "endpoint_grade",
    "dtc_roots",
    "normal_control_callers",
    "sensor_or_input_stage",
    "acquisition_or_reader",
    "conditioning_or_conversion",
    "ram_signal_anchor",
    "control_calculation",
    "scheduler_or_channel_map",
    "output_driver_or_mmio",
    "target_proof",
    "unresolved_gap",
]


class DtcEndpointTraceError(RuntimeError):
    """Fail-closed validation error for WO90354 tracing."""


@dataclass(frozen=True)
class OperandCheckSpec:
    endpoint_id: str
    population_class: str
    dtc_code: str
    slot_idx: int
    monitor_family: str
    monitor_root: str
    caller_helper_chain: str
    callsite_pcs: str
    operand_kind: str
    rom_ea: Optional[int]
    byte_length: int
    width: str
    endianness: str
    signedness: str
    extension: str
    expected_decoded: int
    load_pool_pc: Optional[int]
    consuming_pc: int
    expected_consuming_insn: int
    operation: str
    branch_polarity_and_delay: str
    input_signal_provenance: str
    evidence_level: str
    candidate_class: str
    semantic_status: str
    notes: str


def _fmt_hex(val: Optional[int], digits: int = 5) -> str:
    if val is None:
        return "-"
    if val >= 0xFFFF0000:
        return f"FFFF{val & 0xFFFF:04X}"
    return f"0x{val:0{digits}X}"


def _decode_value(rom: bytes, spec: OperandCheckSpec) -> tuple[str, int]:
    if spec.operand_kind == "immediate":
        w = u16(rom, spec.consuming_pc)
        if spec.signedness == "signed":
            val = s8(w & 0xFF)
        else:
            val = w & 0xFF
        return f"{w & 0xFF:02X}", val

    assert spec.rom_ea is not None
    raw = rom[spec.rom_ea : spec.rom_ea + spec.byte_length]
    if len(raw) != spec.byte_length:
        raise DtcEndpointTraceError(
            f"{spec.endpoint_id}: ROM read out of bounds at 0x{spec.rom_ea:05X}"
        )
    if spec.byte_length == 1:
        v = raw[0]
        if spec.signedness == "signed" and v >= 0x80:
            v -= 0x100
    elif spec.byte_length == 2:
        fmt = ">h" if spec.signedness == "signed" else ">H"
        v = struct.unpack(fmt, raw)[0]
    elif spec.byte_length == 4 and spec.operand_kind != "direct_rom_table_pointer":
        fmt = ">i" if spec.signedness == "signed" else ">I"
        v = struct.unpack(fmt, raw)[0]
    else:
        # Table payload slice: first entry
        if "UBYTE" in spec.width:
            v = raw[0]
        else:
            v = struct.unpack(">H", raw[:2])[0]
    return raw.hex().upper(), v


def _verify_spec_against_rom(
    rom: bytes,
    spec: OperandCheckSpec,
    slot_lookup: Mapping[int, Mapping[str, Any]],
) -> dict[str, str]:
    """Fail-closed verification of ROM bytes, literal pool load, and consumer opcode."""
    if spec.slot_idx >= 0:
        slot_entry = slot_lookup.get(spec.slot_idx)
        if not slot_entry:
            raise DtcEndpointTraceError(
                f"{spec.endpoint_id}: slot {spec.slot_idx} missing from DtcProvider"
            )
        if slot_entry["dtc_record"]["pcode"].upper() != spec.dtc_code.upper():
            raise DtcEndpointTraceError(
                f"{spec.endpoint_id}: slot {spec.slot_idx} P-code mismatch "
                f"({slot_entry['dtc_record']['pcode']} != {spec.dtc_code})"
            )
        st = slot_entry["runtime_status_slot"]
        ram_slot_str = f"{st['ram_base']}..{st['ram_end']}"
    else:
        ram_slot_str = "-"

    if spec.load_pool_pc is not None:
        pool_insn = u16(rom, spec.load_pool_pc)
        resolved = resolve_pc_relative_pool(rom, spec.load_pool_pc, pool_insn)
        if resolved != spec.rom_ea:
            raise DtcEndpointTraceError(
                f"{spec.endpoint_id}: pool load at 0x{spec.load_pool_pc:05X} resolved to "
                f"{resolved!r}, expected 0x{spec.rom_ea:05X}"
            )

    if spec.consuming_pc + 2 > len(rom):
        raise DtcEndpointTraceError(f"{spec.endpoint_id}: consuming PC out of bounds")
    actual_insn = u16(rom, spec.consuming_pc)
    if actual_insn != spec.expected_consuming_insn:
        raise DtcEndpointTraceError(
            f"{spec.endpoint_id}: consuming instruction at 0x{spec.consuming_pc:05X} "
            f"is 0x{actual_insn:04X}, expected 0x{spec.expected_consuming_insn:04X}"
        )

    raw_hex, decoded_val = _decode_value(rom, spec)
    if decoded_val != spec.expected_decoded:
        raise DtcEndpointTraceError(
            f"{spec.endpoint_id}: decoded value {decoded_val} != expected {spec.expected_decoded}"
        )

    return {
        "endpoint_id": spec.endpoint_id,
        "population_class": spec.population_class,
        "dtc_code": spec.dtc_code,
        "slot_idx": str(spec.slot_idx) if spec.slot_idx >= 0 else "-",
        "monitor_family": spec.monitor_family,
        "ram_status_slot": ram_slot_str,
        "monitor_root": spec.monitor_root,
        "caller_helper_chain": spec.caller_helper_chain,
        "callsite_pcs": spec.callsite_pcs,
        "operand_kind": spec.operand_kind,
        "rom_ea_hex": _fmt_hex(spec.rom_ea),
        "file_offset_hex": _fmt_hex(spec.rom_ea),
        "raw_bytes_hex": raw_hex,
        "width": spec.width,
        "endianness": spec.endianness,
        "signedness": spec.signedness,
        "extension": spec.extension,
        "decoded_int": str(decoded_val),
        "consuming_pc_hex": f"0x{spec.consuming_pc:05X}",
        "consuming_insn_hex": f"0x{actual_insn:04X}",
        "operation": spec.operation,
        "branch_polarity_and_delay": spec.branch_polarity_and_delay,
        "input_signal_provenance": spec.input_signal_provenance,
        "evidence_level": spec.evidence_level,
        "candidate_class": spec.candidate_class,
        "semantic_status": spec.semantic_status,
        "non_calibration_policy": "RESEARCH_EVIDENCE_ONLY_DO_NOT_PROMOTE_TO_XML",
        "notes": spec.notes,
    }


def _verified_endpoint_specs() -> list[OperandCheckSpec]:
    """Pinned consumer-backed endpoint specs across P0456, P0101, and 5+ monitor families."""
    return [
        # --- PILOT 1: P0456 (slot 161, EVAP small leak) ---
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x9266",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> sub_A6E1C(0xA1) / sub_71F74(0xA1)",
            callsite_pcs="0xA475A->0xA475E",
            operand_kind="literal_pool_load",
            rom_ea=0x09266,
            byte_length=2,
            width="16-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.w",
            expected_decoded=200,
            load_pool_pc=0xA475A,
            consuming_pc=0xA475E,
            expected_consuming_insn=0x6261,
            operation="mov.w @r6,r2 -> extu.w r2,r6 (local var L); tst r2,r2 @ 0xA4770",
            branch_polarity_and_delay="0xA4772 bt 0xA480A NOT TAKEN on VERSA f501 (L=0x00C8!=0); falls into 0xA4774 tst r7,r7",
            input_signal_provenance="Local gate L enabling 0x88C7 / FFFF2150+0x338 path in sub_A4664",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_CORRECTION_VS_WO65566 (WO65566 misread 0x0000; live ROM u16_be=0x00C8=200)",
            notes="Verified U16_BE 0x00C8=200 from live VERSA f501.bin; corrects prior WO65566 L=0 note",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x8AC5",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA480E..0xA493A -> FFFF2150+0x334/+0x814",
            callsite_pcs="0xA4830->0xA4834",
            operand_kind="literal_pool_load",
            rom_ea=0x08AC5,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b",
            expected_decoded=0,
            load_pool_pc=0xA4830,
            consuming_pc=0xA4834,
            expected_consuming_insn=0x6250,
            operation="mov.b @r5,r2; extu.b -> sub_22434 delta multiplier gain",
            branch_polarity_and_delay="Multiplier is 0x00 so delta term vanishes; base FFFF2150+0x332 preserved",
            input_signal_provenance="U16[FFFF2150+0x78A]-U16[FFFF2150+0x78C] clamped delta",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="conversion coefficient",
            semantic_status="OPEN_UNITS",
            notes="Zero-valued gain in EL19A suppresses added delta term",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x8EFD",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA49EA..0xA4A5C -> sub_A6E1C(r4=0xA1)",
            callsite_pcs="0xA49EA->0xA49EE",
            operand_kind="literal_pool_load",
            rom_ea=0x08EFD,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b",
            expected_decoded=6,
            load_pool_pc=0xA49EA,
            consuming_pc=0xA49EE,
            expected_consuming_insn=0x6250,
            operation="mov.b @r5,r2; extu.b @ 0xA49F0; cmp/ge r2,r6 @ 0xA49F2",
            branch_polarity_and_delay="0xA49F4 bt 0xA4A30 jumps when operand >= 6 toward sub_A6E1C(0xA1)",
            input_signal_provenance="sub_A4664 precondition input entering 0xA49EA compare chain",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Shared ROM operand at 0x08EFD across EVAP helpers (0xA3FD4,0xA402A,0xA49EA,0xA5D5C,0xA6414)",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x8607",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA49F6..0xA4A5C -> sub_A6E1C(r4=0xA1)",
            callsite_pcs="0xA49F6->0xA49FA",
            operand_kind="literal_pool_load",
            rom_ea=0x08607,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b",
            expected_decoded=50,
            load_pool_pc=0xA49F6,
            consuming_pc=0xA49FA,
            expected_consuming_insn=0x6620,
            operation="mov.b @r2,r6; cmp/hi r0,r6 @ 0xA49FE (FFFF84B4+disp)",
            branch_polarity_and_delay="0xA4A00 bt 0xA4A30 when ROM byte > RAM byte",
            input_signal_provenance="FFFF84B4 NTC temperature array element",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS (candidate NTC temp precondition threshold)",
            notes="Shared across 4 EVAP monitor sites",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x8604",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA4A04..0xA4A5C -> sub_A6E1C(r4=0xA1)",
            callsite_pcs="0xA4A04->0xA4A08",
            operand_kind="literal_pool_load",
            rom_ea=0x08604,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="none/u8",
            expected_decoded=82,
            load_pool_pc=0xA4A04,
            consuming_pc=0xA4A08,
            expected_consuming_insn=0x6250,
            operation="mov.b @r5,r2; cmp/hs r2,r0 @ 0xA4A0A (FFFF84B4+disp)",
            branch_polarity_and_delay="0xA4A0C bt 0xA4A30 when RAM >= 0x52 (82)",
            input_signal_provenance="FFFF84B4 NTC temperature array element",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Shared upper window bound paired with 0x8607 lower bound",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x866B",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA4AD4..0xA4B42 -> sub_71F74(r4=0xA1)",
            callsite_pcs="0xA4AD4->0xA4ADC->0xA4B42",
            operand_kind="literal_pool_load",
            rom_ea=0x0866B,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b",
            expected_decoded=50,
            load_pool_pc=0xA4AD4,
            consuming_pc=0xA4ADC,
            expected_consuming_insn=0x6640,
            operation="mov.b @r4,r6; extu.b @ 0xA4AEC; cmp/ge r2,r6 @ 0xA4AF2",
            branch_polarity_and_delay="0xA4AF4 bt 0xA4AFA continues fault-trip window toward sub_71F74(0xA1); bra 0xA4C0E bypasses",
            input_signal_provenance="U8[FFFF9860-0x70] pressure/level precondition",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Reached on slot-161 fault-trip path 0xA4AD4..0xA4B42 (also reused in P0442 and separate P0455 arm)",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x866A",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA4AFC..0xA4B42 -> sub_71F74(r4=0xA1)",
            callsite_pcs="0xA4AFC->0xA4B02->0xA4B42",
            operand_kind="literal_pool_load",
            rom_ea=0x0866A,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="none/u8",
            expected_decoded=110,
            load_pool_pc=0xA4AFC,
            consuming_pc=0xA4B02,
            expected_consuming_insn=0x6240,
            operation="mov.b @r4,r2; cmp/hs r2,r6 @ 0xA4B04",
            branch_polarity_and_delay="0xA4B06 bf 0xA4B0C continues when value < 110; else bra 0xA4C0E",
            input_signal_provenance="U8[FFFF9860-0x70] paired with 0x866B lower bound",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Upper bound matching 0x866B on P0456 sub_71F74(0xA1) path",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x868C",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA4B0E..0xA4B42 -> sub_71F74(r4=0xA1)",
            callsite_pcs="0xA4B0E->0xA4B12->0xA4B42",
            operand_kind="literal_pool_load",
            rom_ea=0x0868C,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="none/u8",
            expected_decoded=50,
            load_pool_pc=0xA4B0E,
            consuming_pc=0xA4B12,
            expected_consuming_insn=0x6240,
            operation="mov.b @r4,r2; cmp/hs r2,r0 @ 0xA4B14 (FFFF84B4 temp)",
            branch_polarity_and_delay="0xA4B16 bt 0xA4B1C when NTC >= 50",
            input_signal_provenance="FFFF84B4 NTC temperature array",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Temperature window lower bound before sub_71F74(0xA1)",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x868B",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA4B1E..0xA4B42 -> sub_71F74(r4=0xA1)",
            callsite_pcs="0xA4B1E->0xA4B22->0xA4B42",
            operand_kind="literal_pool_load",
            rom_ea=0x0868B,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="none/u8",
            expected_decoded=150,
            load_pool_pc=0xA4B1E,
            consuming_pc=0xA4B22,
            expected_consuming_insn=0x6240,
            operation="mov.b @r4,r2; cmp/hs r2,r0 @ 0xA4B24 (FFFF84B4 temp)",
            branch_polarity_and_delay="0xA4B26 bt 0xA4C0E bypasses fault trip when NTC >= 150",
            input_signal_provenance="FFFF84B4 NTC temperature array",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Temperature window upper bound before sub_71F74(0xA1)",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0456_0x8670",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0456",
            slot_idx=161,
            monitor_family="EVAP",
            monitor_root="sub_A4664",
            caller_helper_chain="sub_A4664 -> 0xA4B2C..0xA4B42 -> sub_71F74(r4=0xA1)",
            callsite_pcs="0xA4B2C->0xA4B30->0xA4B42",
            operand_kind="literal_pool_load",
            rom_ea=0x08670,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="none/u8",
            expected_decoded=50,
            load_pool_pc=0xA4B2C,
            consuming_pc=0xA4B30,
            expected_consuming_insn=0x6240,
            operation="mov.b @r4,r2; cmp/hs r2,r6 @ 0xA4B32 (U8[FFFF84D4+0x4C])",
            branch_polarity_and_delay="0xA4B34 bf 0xA4C0E bypasses unless >= 50 -> reaches 0xA4B42 sub_71F74(0xA1)",
            input_signal_provenance="U8[FFFF84D4+0x4C] vehicle/operating parameter",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Final window check immediately gating sub_71F74(0xA1)",
        ),
        # --- SEPARATE ARM ISOLATION: 0x9352 belongs to P0455 (slot 40) at 0xA46A0..0xA4746 ---
        OperandCheckSpec(
            endpoint_id="EP_P0455_ARM_0x9352",
            population_class="NEGATIVE_CONTROL",
            dtc_code="P0455",
            slot_idx=40,
            monitor_family="EVAP",
            monitor_root="sub_A4664 (separate 0xA46A0-0xA4746 arm)",
            caller_helper_chain="sub_A4664(0xA469E->0xA46A0) -> 0xA46A4 -> 0xA46F6 sub_71F74(r4=0x28=40)",
            callsite_pcs="0xA46A4->0xA46A8->0xA46F6",
            operand_kind="literal_pool_load",
            rom_ea=0x09352,
            byte_length=2,
            width="16-bit",
            endianness="BE",
            signedness="unsigned",
            extension="u16",
            expected_decoded=1536,
            load_pool_pc=0xA46A4,
            consuming_pc=0xA46A8,
            expected_consuming_insn=0x6251,
            operation="mov.w @r5,r2 (U16_BE 0x0600=1536); cmp/hs r2,r6 @ 0xA46AA vs U16[FFFF2150+0x338]",
            branch_polarity_and_delay="0xA46AC bt 0xA4746 skips P0455 call; falls through to 0xA46F6 sub_71F74(r4=0x28=40)",
            input_signal_provenance="U16[FFFF2150+0x338]; separate P0455 slot-40 branch",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="threshold",
            semantic_status="ISOLATED_FROM_P0456 (DO NOT ATTRIBUTE TO P0456 SLOT 161)",
            notes="WO90354 boundary control: 0x09352 raw=0600 BE (1536) in 0xA46A0..0xA4746 writes slot 0x28 (40=P0455), not 0xA1 (161=P0456)",
        ),
        # --- PILOT 2: P0101 (slot 132, MAF plausibility) ---
        OperandCheckSpec(
            endpoint_id="EP_P0101_0x08307",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0101",
            slot_idx=132,
            monitor_family="MAF_AIR_METERING",
            monitor_root="sub_7625E -> sub_76736 -> sub_762C6(r7->r12)",
            caller_helper_chain="sub_7625E(0x7625E bsr sub_76736) -> sub_76736(0x768FC->0x7690C->0x76932 sub_21AC0->0x7694A sub_22DE0) -> sub_762C6(0x76268->0x76300 sub_71F74 r4=0x84)",
            callsite_pcs="0x768FC->0x7690C->0x76932(sub_21AC0)->0x7625E->0x76268->0x76300",
            operand_kind="literal_pool_load",
            rom_ea=0x08307,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b",
            expected_decoded=179,
            load_pool_pc=0x768FC,
            consuming_pc=0x7690C,
            expected_consuming_insn=0x6250,
            operation="mov.b @r5,r2; extu.b @ 0x7690E -> signed division/scaling via sub_21AC0 feeding 0x0E4D4 sub_22DE0",
            branch_polarity_and_delay="Feeds sub_21AC0 input (0x76932) before clamp [0..255] & 0x0E4D4 lookup -> FFFF1092/FFFF1093",
            input_signal_provenance="U16[FFFF9860-0x68] load/airflow term; r0(ret sub_76736)->r7(0x76262)->r12(0x762D0)->slot 0x84(0x76300)",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="conversion coefficient",
            semantic_status="OPEN_UNITS",
            notes="Verified full return chain from sub_76736 r0 into sub_762C6 sub_71F74(0x84=132)",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0101_0x08309",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0101",
            slot_idx=132,
            monitor_family="MAF_AIR_METERING",
            monitor_root="sub_7625E -> sub_76736 -> sub_762C6",
            caller_helper_chain="sub_7625E(0x7625E bsr sub_76736) -> sub_76736(0x76C5A->0x76C5C) -> sub_762C6(0x76268->0x76300 sub_71F74 r4=0x84)",
            callsite_pcs="0x76C5A->0x76C5C->0x7625E->0x76268->0x76300",
            operand_kind="literal_pool_load",
            rom_ea=0x08309,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b",
            expected_decoded=160,
            load_pool_pc=0x76C5A,
            consuming_pc=0x76C5C,
            expected_consuming_insn=0x6250,
            operation="mov.b @r5,r2; extu.b @ 0x76C5E; cmp/ge r2,r6 @ 0x76C60",
            branch_polarity_and_delay="0x76C62 bf 0x76C8C exits sub-window unless value >= 160",
            input_signal_provenance="sub_76736 speed/RPM enable precondition",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Co-located in 0x08307..0x0830C MAF monitor constant block",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0101_0x0914C",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0101",
            slot_idx=132,
            monitor_family="MAF_AIR_METERING",
            monitor_root="sub_7625E -> sub_76736 -> sub_762C6",
            caller_helper_chain="sub_7625E -> sub_76736(0x76C68->0x76C6E) -> sub_762C6 -> sub_71F74(r4=0x84)",
            callsite_pcs="0x76C68->0x76C6E",
            operand_kind="literal_pool_load",
            rom_ea=0x0914C,
            byte_length=2,
            width="16-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.w",
            expected_decoded=727,
            load_pool_pc=0x76C68,
            consuming_pc=0x76C6E,
            expected_consuming_insn=0x6251,
            operation="mov.w @r5,r2; extu.w; shlr2 x2 @ 0x76C74/0x76C76; cmp/ge r2,r6 @ 0x76C78",
            branch_polarity_and_delay="0x76C7A bf 0x76C8C skips when shifted word < threshold",
            input_signal_provenance="U16[FFFF9860-0x68] compared against U16(0x914C)",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_UNITS",
            notes="Upper/load threshold inside P0101 enable window",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0101_0x08308",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0101",
            slot_idx=132,
            monitor_family="MAF_AIR_METERING",
            monitor_root="sub_7625E -> sub_76736 -> sub_762C6",
            caller_helper_chain="sub_7625E -> sub_76736(0x76CFA->0x76D00) -> sub_762C6(0x76300 sub_71F74 r4=0x84)",
            callsite_pcs="0x76CFA->0x76D00->0x76300",
            operand_kind="literal_pool_load",
            rom_ea=0x08308,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b",
            expected_decoded=80,
            load_pool_pc=0x76CFA,
            consuming_pc=0x76CFA,
            expected_consuming_insn=0xD580,
            operation="mov.l @(disp,PC),r5 (loads EA 0x08308 -> byte read for precondition/timer check)",
            branch_polarity_and_delay="Follows 0x76CD2 sub_223FE calculation in lower sub_76736 failure branch",
            input_signal_provenance="sub_76736 fault-qualification branch",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="threshold",
            semantic_status="OPEN_UNITS",
            notes="Direct literal-pool load verified in sub_76736 failure arm",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0101_0x08F69",
            population_class="POTENTIAL_GENERAL_ENGINE_CONTROL",
            dtc_code="P0101",
            slot_idx=132,
            monitor_family="MAF_AIR_METERING",
            monitor_root="sub_7625E -> sub_76736 -> sub_762C6",
            caller_helper_chain="sub_7625E(0x761FC) & sub_76736(0x76762 / 0x7695A->0x7695E / 0x76FEA)",
            callsite_pcs="0x76762 / 0x7695A / 0x76FEA",
            operand_kind="literal_pool_load",
            rom_ea=0x08F69,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="none/bitfield",
            expected_decoded=26,
            load_pool_pc=0x7695A,
            consuming_pc=0x7695E,
            expected_consuming_insn=0x6410,
            operation="mov.b @r1,r4 -> tst #0x20, r0 @ 0x76966 (option/config flag test)",
            branch_polarity_and_delay="Selects optional scaling/feature gate inside sub_76736 & coordinator 0x761FC",
            input_signal_provenance="ROM option/feature byte 0x08F69 (bit5=0x00 in 0x1A)",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="enable/inhibit condition",
            semantic_status="OPEN_SEMANTIC_ROLE",
            notes="Option byte tested by multiple coordinators including P0101",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0101_TABLE_0x10AA4",
            population_class="POTENTIAL_GENERAL_ENGINE_CONTROL",
            dtc_code="P0101",
            slot_idx=132,
            monitor_family="MAF_AIR_METERING",
            monitor_root="sub_76736 (diagnostic) + sub_3723C (normal engine control)",
            caller_helper_chain="sub_76736(0x767AE/0x7681C -> sub_22E7C) | normal sub_369F8 -> sub_3723C(0x372A6 -> sub_22E7C)",
            callsite_pcs="0x767AE/0x7681C (sub_76736) + 0x372A6 (sub_3723C)",
            operand_kind="direct_rom_table_pointer",
            rom_ea=0x10AA4,
            byte_length=32,
            width="16x1 UWORD",
            endianness="BE",
            signedness="unsigned",
            extension="sub_22E7C interpolation",
            expected_decoded=0x04FF,
            load_pool_pc=0x767B4,
            consuming_pc=0x767AE,
            expected_consuming_insn=0xD280,
            operation="jsr sub_22E7C(r4=0x10AA4, r5=query<<2) when query < 0x3C00; sibling 0x10A84 for >= 0x3C00",
            branch_polarity_and_delay="Split-range branch shared between normal sub_3723C (->FFFF857A) and P0101 sub_76736 (->FFFF1406/1407)",
            input_signal_provenance="query vs 0x3C00 threshold; feeds normal control + P0101 monitor",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="conversion coefficient",
            semantic_status="OPEN_PHYSICAL_UNITS (confirmed WO90366 placement; V23 candidate)",
            notes="Primary bridge between P0101 diagnostic monitor and normal control update sub_3723C",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0101_TABLE_0x0E4D4",
            population_class="POTENTIAL_GENERAL_ENGINE_CONTROL",
            dtc_code="P0101",
            slot_idx=132,
            monitor_family="MAF_AIR_METERING",
            monitor_root="sub_76736 (shared helper sub_22DE0)",
            caller_helper_chain="sub_7625E -> sub_76736(0x76932 sub_21AC0 -> 0x76948..0x7694C sub_22DE0)",
            callsite_pcs="0x76948->0x7694A->0x7694C",
            operand_kind="direct_rom_table_pointer",
            rom_ea=0x0E4D4,
            byte_length=4,
            width="4x1 UBYTE",
            endianness="BE",
            signedness="unsigned",
            extension="sub_22DE0 interpolation",
            expected_decoded=0xFF,
            load_pool_pc=0x76948,
            consuming_pc=0x7694A,
            expected_consuming_insn=0xD228,
            operation="jsr sub_22DE0(r4=0x0E4D4, r5=clamp(sub_21AC0(...),0,255)) -> FFFF1092/1093",
            branch_polarity_and_delay="Outputs multiplier -> (FFFF1093 * U8[FFFF1054+0x281]) >> 5",
            input_signal_provenance="U16[FFFF9860-0x68] scaled with 0x08307=179 via sub_21AC0",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="conversion coefficient",
            semantic_status="OPEN_PHYSICAL_UNITS",
            notes="Uses shared helper sub_22DE0 (6 callers across ROM, diagnostic + non-diagnostic)",
        ),
        # --- NEGATIVE CONTROL: 0x92CA & 0x0FA0 ---
        OperandCheckSpec(
            endpoint_id="EP_NEG_0x92CA_CTL",
            population_class="NEGATIVE_CONTROL",
            dtc_code="P0101",
            slot_idx=132,
            monitor_family="UNRELATED_CONTROL_NEGATIVE",
            monitor_root="sub_484F0_family (0x4858E / 0x4870E ONLY)",
            caller_helper_chain="sub_484F0_family(0x4858E->0x48596 / 0x4870E); ZERO P0101 callers",
            callsite_pcs="0x4858E / 0x4870E (0 callers in sub_76736)",
            operand_kind="literal_pool_load",
            rom_ea=0x092CA,
            byte_length=2,
            width="16-bit",
            endianness="BE",
            signedness="unsigned",
            extension="u16",
            expected_decoded=2000,
            load_pool_pc=0x4858E,
            consuming_pc=0x48596,
            expected_consuming_insn=0x6521,
            operation="mov.w @r2,r5; cmp/gt inside unrelated routine at 0x4858E..0x4872E",
            branch_polarity_and_delay="Zero calls or references from sub_76736 or sub_762C6",
            input_signal_provenance="Unrelated routine family consuming 0x092CA (0x07D0=2000)",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="service-test-only",
            semantic_status="NEGATIVE_CONTROL_EXCLUDED_FROM_P0101",
            notes="Explicit WO90354 s3/s7.6 negative control: U16_BE 2000 at 0x92CA is unrelated to P0101",
        ),
        # --- MULTI-MONITOR EXPANSION (>=5 DIVERSE FAMILIES) ---
        OperandCheckSpec(
            endpoint_id="EP_P0125_0x08EE4",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0125",
            slot_idx=14,
            monitor_family="COOLANT_TEMP_PLAUSIBILITY",
            monitor_root="sub_97A44 -> sub_974D0",
            caller_helper_chain="sub_97A44 -> sub_974D0(0x975DA->0x975E2->0x975EA sub_71F74 r4=0x0E=14)",
            callsite_pcs="0x975DA->0x975E2->0x975EA(sub_71F74 r4=0x0E)",
            operand_kind="literal_pool_load",
            rom_ea=0x08EE4,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="none/u8",
            expected_decoded=60,
            load_pool_pc=0x975DA,
            consuming_pc=0x975E2,
            expected_consuming_insn=0x6250,
            operation="mov.b @r5,r2; cmp/hs r2,r0 @ 0x975E4",
            branch_polarity_and_delay="0x975E6 bt 0x975F2 skips when >= 0x3C (60); fall-through trips 0x975EA sub_71F74(r4=0x0E=14)",
            input_signal_provenance="FFFF84B4+0x06 NTC coolant/temp derived RAM",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="threshold",
            semantic_status="OPEN_PHYSICAL_UNITS",
            notes="Coolant closed-loop temperature plausibility monitor",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0117_IMM_0x02",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0117",
            slot_idx=137,
            monitor_family="COOLANT_TEMP_PLAUSIBILITY",
            monitor_root="sub_708xx -> sub_97A44",
            caller_helper_chain="sub_97A44(0x97AC6->0x97AC8->0x97ADA sub_71F74 r4=0x89=137)",
            callsite_pcs="0x97AC6->0x97AC8->0x97ADA(sub_71F74 r4=0x89)",
            operand_kind="immediate",
            rom_ea=None,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="imm8",
            expected_decoded=2,
            load_pool_pc=None,
            consuming_pc=0x97AC6,
            expected_consuming_insn=0xE602,
            operation="mov #2,r6; cmp/hi r6,r2 @ 0x97AC8 vs U8[FFFF84D4+0x54]",
            branch_polarity_and_delay="0x97ACA bt 0x97AEA skips if sensor > 2; else checks debounce -> 0x97ADA sub_71F74(0x89=137)",
            input_signal_provenance="U8[FFFF84D4+0x54] coolant circuit input",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="threshold",
            semantic_status="OPEN_PHYSICAL_UNITS",
            notes="Circuit-low threshold pair with P0118 circuit-high in sub_97A44",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0118_IMM_0xF2",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0118",
            slot_idx=138,
            monitor_family="COOLANT_TEMP_PLAUSIBILITY",
            monitor_root="sub_708xx -> sub_97A44",
            caller_helper_chain="sub_97A44(0x97B10->0x97B16->0x97B26 sub_71F74 r4=0x8A=138)",
            callsite_pcs="0x97B10->0x97B16->0x97B26(sub_71F74 r4=0x8A)",
            operand_kind="immediate",
            rom_ea=None,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b_imm8",
            expected_decoded=242,
            load_pool_pc=None,
            consuming_pc=0x97B10,
            expected_consuming_insn=0xE6F2,
            operation="mov #-14,r6; extu.b @ 0x97B12 (=0xF2=242); cmp/ge r6,r2 @ 0x97B16 vs U8[FFFF84D4+0x54]",
            branch_polarity_and_delay="0x97B18 bf 0x97B2E skips if < 242; else trips 0x97B26 sub_71F74(0x8A=138)",
            input_signal_provenance="U8[FFFF84D4+0x54] coolant circuit input",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="threshold",
            semantic_status="OPEN_PHYSICAL_UNITS",
            notes="extu.b decodes #-14 imm8 to unsigned 242 (0xF2) upper rail fault limit",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0171_0x08DF6",
            population_class="CROSS_MONITOR_SHARED",
            dtc_code="P0171",
            slot_idx=152,
            monitor_family="FUEL_TRIM_CONTROL",
            monitor_root="sub_7C55C -> sub_7C9EC",
            caller_helper_chain="sub_7C55C(0x7C750) -> sub_7C880/0x7CA9A -> sub_7C9EC(0x7CA0C/0x7CA3E sub_71F74 r4=0x98/0x97)",
            callsite_pcs="0x7C750 / 0x7CA9A -> 0x7C600 -> 0x7CA0C/0x7CA3E",
            operand_kind="literal_pool_load",
            rom_ea=0x08DF6,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="extu.b",
            expected_decoded=0x1E,
            load_pool_pc=0x7C750,
            consuming_pc=0x7C750,
            expected_consuming_insn=0xD481,
            operation="Fuel-trim sub-monitor constant cluster 0x8DF6 (1E 1E 0A 64) + 0x83F4..83F7 feeding sub_7C9EC(0x98=152 P0171 / 0x97=151 P0172)",
            branch_polarity_and_delay="sub_7C55C invokes sub_7C880/0x7CA8E -> sub_7C9EC -> sub_71F74(0x98=152 P0171, 0x97=151 P0172)",
            input_signal_provenance="FFFF1054 / FFFF2150 / FFFF2F00 / FFFF1860 fuel-trim state",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="threshold",
            semantic_status="OPEN_UNITS",
            notes="Shares FFFF1054 & FFFF2150 fuel/load structs with normal fuel injection path",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0300_IMM_0x0A",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0300",
            slot_idx=10,
            monitor_family="IGNITION_MISFIRE",
            monitor_root="sub_787xx -> sub_79776",
            caller_helper_chain="sub_79776(0x79A44 jsr sub_71F74 delay 0x79A46 r4=0x0A=10); paired reader sub_5F5A8",
            callsite_pcs="0x79A42..0x79A54",
            operand_kind="immediate",
            rom_ea=None,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="slot_literal",
            expected_decoded=10,
            load_pool_pc=None,
            consuming_pc=0x79A46,
            expected_consuming_insn=0xE40A,
            operation="sub_79776 delay slot loads r4=0x0A(10) for jsr sub_71F74 @ 0x79A44/0x79A54; readers inspect FFFFA094 & FFFF3454/FFFFB5E6",
            branch_polarity_and_delay="Delay-slot argument r4=10 trips/updates slot 10 P0300 alongside cylinder slots 6..9 (P0301..P0304)",
            input_signal_provenance="Misfire monitor workspace FFFF3454 / FFFFB5E6 / FFFF859C; paired with sub_5F5A8 reading ATUII_TIOR3A_B FFFFF4AB",
            evidence_level="CALLSITE_ARGUMENT_VERIFIED",
            candidate_class="status mask",
            semantic_status="OPEN_THRESHOLDS",
            notes="Misfire monitor family converges on sub_5F5A8 reading P0300..P0304 + O2 slots & ATU-II FFFFF4AB",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P0340_0x08F1D",
            population_class="MONITOR_SPECIFIC_DIAGNOSTIC",
            dtc_code="P0340",
            slot_idx=56,
            monitor_family="CAM_CRANK_SYNCHRONIZATION",
            monitor_root="sub_84FB2 / sub_85190 / sub_8531E",
            caller_helper_chain="sub_84FB2(0x84FD2->sub_224EC) -> 0x85062 sub_71F74(r4=0x38=56)",
            callsite_pcs="0x84FD2->0x85062(sub_71F74 slot=56)",
            operand_kind="literal_pool_load",
            rom_ea=0x08F1D,
            byte_length=1,
            width="8-bit",
            endianness="BE",
            signedness="unsigned",
            extension="u8",
            expected_decoded=0x83,
            load_pool_pc=0x84FD2,
            consuming_pc=0x84FD2,
            expected_consuming_insn=0xD466,
            operation="Loads 0x8F1D (0x83) / 0x8F1E (0x4B) / 0x8430 (0x64) -> sub_224EC read checks -> sub_71F74 on cam P0340(56..58) & crank P0335(59..61)",
            branch_polarity_and_delay="Trips P0340 slot 56 at 0x85062 and P0335 slot 59 at 0x850B4",
            input_signal_provenance="Cam/crank monitor state FFFF1F9A / FFFF3370 / FFFF2150",
            evidence_level="NUMERIC_CONSUMER_VERIFIED",
            candidate_class="threshold",
            semantic_status="OPEN_UNITS",
            notes="Sibling slots 56..61 share sub_84FB2/sub_85190/sub_8531E/sub_819D8/sub_8895A reader family",
        ),
        OperandCheckSpec(
            endpoint_id="EP_P1715_0x09296_ANCHOR",
            population_class="POTENTIAL_GENERAL_ENGINE_CONTROL",
            dtc_code="P1715",
            slot_idx=90,
            monitor_family="TRANSMISSION_SPEED_INPUT",
            monitor_root="sub_862D4",
            caller_helper_chain="sub_862D4(0x86572 jsr sub_71F74 slot=90); WO90232 turbine/speed positive anchor",
            callsite_pcs="0x86572 / 0x86662 (sub_71F74 slot=90)",
            operand_kind="direct_rom_table_pointer",
            rom_ea=0x09296,
            byte_length=2,
            width="16-bit",
            endianness="BE",
            signedness="unsigned",
            extension="u16",
            expected_decoded=600,
            load_pool_pc=None,
            consuming_pc=0x86572,
            expected_consuming_insn=0x420B,
            operation="Positive anchor from WO90232 P1715 trace (U16_BE=600 at 0x09296); trips slot 90 at 0x86572 jsr sub_71F74",
            branch_polarity_and_delay="Verified ROM U16_BE=600 at 0x09296 and sub_71F74(90) callsite at 0x86572",
            input_signal_provenance="Turbine/speed callback chain per WO90232",
            evidence_level="ROM_BYTE_VERIFIED",
            candidate_class="threshold",
            semantic_status="OPEN_UNITS (WO90232 positive anchor)",
            notes="Cross-checked positive control anchored in WO90232 & WO90352 s2.2",
        ),
    ]


def _scan_shared_helper_callsites(
    rom: bytes,
    dtc_payload: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Use sh705x pool/BSR decoder + DtcProvider to index shared helper callers."""
    helper_targets = [
        (0x22E7C, "sub_22E7C", "2D UWORD BE split/range interpolator"),
        (0x22E10, "sub_22E10", "16-pt UBYTE axis-0..15 interpolator"),
        (0x22DF8, "sub_22DF8", "8-pt UBYTE interpolator"),
        (0x22DE0, "sub_22DE0", "4-pt UBYTE interpolator"),
        (0x22C00, "sub_22C00", "8x8 UBYTE 3D map lookup"),
        (0x21AC0, "sub_21AC0", "Shared fixed/signed clamp-scale arithmetic helper"),
        (0x71F74, "sub_71F74", "Primary DTC fault-trip slot writer (base FFFFA074 + 3*slot)"),
        (0x802BE, "sub_802BE", "DTC status byte-1 bitmask setter helper"),
        (0x80334, "sub_80334", "DTC status byte-1 bit7 clear / pass-reset helper"),
        (0x72A2A, "sub_72A2A", "DTC slot byte-2 readiness/bit0 RMW helper"),
        (0xA6E1C, "sub_A6E1C", "EVAP/multi-slot DTC group status clear helper"),
    ]
    ea_to_info = {ea: (name, desc) for ea, name, desc in helper_targets}
    diag_funcs = {
        str(ev.get("function", ""))
        for ev in dtc_payload.get("raw_tables", {})
        .get("dtc_198_and_writers.tsv", {})
        .get("rows", [])
        if ev.get("function")
    }
    diag_assocs: dict[str, set[str]] = {}
    for assoc in dtc_payload.get("monitor_associations", []):
        fn = str(assoc.get("caller_function", ""))
        pc_str = str(assoc.get("callsite_pc", "")).lower()
        if fn:
            diag_assocs.setdefault(pc_str, set()).add(
                f"{assoc['pcode']}(slot {assoc['slot_idx']})"
            )

    # Known verified non-diagnostic engine-control functions from catalog/MMIO indexes
    non_diag_control_ranges = [
        (0x253C0, 0x25600, "sub_253C0_ADC_ACQ"),
        (0x27720, 0x28360, "sub_27720_IGN_ATU_SCHED"),
        (0x28400, 0x288C0, "sub_28400_28794_INJ_DCNT8_DRIVER"),
        (0x36A26, 0x36E00, "sub_36A26_MAF_FILTER"),
        (0x3723C, 0x38050, "sub_3723C_AIRFLOW_SHAPING"),
        (0x4410E, 0x44500, "sub_4410E_IGN_CALC"),
        (0x463E4, 0x47290, "sub_463E4_470CC_IGN_COORD"),
        (0x4A3C4, 0x4B500, "sub_4ACC0_FUEL_INJ_COORD"),
        (0x52B6E, 0x53670, "sub_52B6E_INJ_DCNT8O"),
        (0x5425C, 0x543CC, "sub_5425C_FUEL_CORRECTION"),
    ]

    refs: dict[int, list[int]] = {ea: [] for ea, _, _ in helper_targets}
    for pc in range(0, len(rom) - 2, 2):
        w = u16(rom, pc)
        if (w >> 12) == 0xD:
            val = resolve_pc_relative_pool(rom, pc, w)
            if val in refs:
                refs[val].append(pc)
        elif is_bsr(w):
            tgt = bsr_target(pc, w)
            if tgt in refs:
                refs[tgt].append(pc)

    rows: list[dict[str, Any]] = []
    for ea, name, desc in helper_targets:
        pcs = sorted(set(refs[ea]))
        diag_pcs = []
        non_diag_pcs = []
        unresolved_pcs = []
        for pc in pcs:
            matched_ctrl = None
            for lo, hi, label in non_diag_control_ranges:
                if lo <= pc < hi:
                    matched_ctrl = label
                    break
            pc_key = f"0x{pc:05x}"
            if matched_ctrl is not None:
                non_diag_pcs.append(f"0x{pc:05X}({matched_ctrl})")
            elif (
                ea in (0x71F74, 0x802BE, 0x80334, 0x72A2A, 0xA6E1C)
                or pc_key in diag_assocs
                or any(abs(pc - int(k, 16)) < 0x10 for k in diag_assocs)
                or 0x70000 <= pc < 0xB0000
            ):
                diag_pcs.append(f"0x{pc:05X}")
            else:
                unresolved_pcs.append(f"0x{pc:05X}")
        rows.append({
            "helper_addr_hex": f"0x{ea:05X}",
            "helper_name": name,
            "role": desc,
            "total_rom_refs": len(pcs),
            "diagnostic_ref_count": len(diag_pcs),
            "non_diagnostic_control_ref_count": len(non_diag_pcs),
            "unresolved_ref_count": len(unresolved_pcs),
            "sample_diagnostic_pcs": diag_pcs[:8],
            "sample_non_diagnostic_pcs": non_diag_pcs[:8],
            "sample_unresolved_pcs": unresolved_pcs[:8],
        })
    return rows


def _verify_signal_actuator_paths(rom: bytes) -> list[dict[str, str]]:
    """Verify priority MAF, Injector, and Ignition destination chains against ROM callsites/MMIOs."""
    checks = [
        # (pc, expected_target) verifying real instructions along each priority path
        (0x2547A, None),       # sub_253C0 ADC reader (ADCSR2_B access verified by census)
        (0x369F8, 0x36A26),    # bsr sub_36A26
        (0x371AA, 0x3723C),    # bsr sub_3723C
        (0x372A6, 0x22E7C),    # sub_3723C -> sub_22E7C
        (0x4ACFA, 0x5425C),    # fuel coord -> sub_5425C
        (0x4AD16, 0x4A912),    # fuel coord -> sub_4A912
        (0x2860E, 0x28794),    # sub_28400 -> bsr sub_28794
        (0x28692, 0xFFFFF640), # sub_28400 -> ATUII_DCNT8A_W
        (0x46802, 0x4410E),    # ign coord -> sub_4410E
        (0x47288, 0x470CC),    # ign coord -> bsr sub_470CC
        (0x4717E, 0x27720),    # sub_470CC -> sub_27720
        (0x281F8, 0xFFFFF4E0), # sub_27720 -> ATUII_TCNT5/GR5A base
        (0x2823E, 0xFFFFF5C0), # sub_27720 -> ATUII_TCNT11/GR11A base
    ]
    for pc, expected in checks:
        w = u16(rom, pc)
        if expected is not None:
            if is_bsr(w):
                got = bsr_target(pc, w)
            else:
                got = resolve_pc_relative_pool(rom, pc, w)
            if got != expected:
                raise DtcEndpointTraceError(
                    f"Priority path check failed at 0x{pc:05X}: got {got!r}, expected {expected!r}"
                )

    return [
        {
            "path_id": "DEST_MAF_01",
            "destination_domain": "MAF_INPUT_AND_AIRFLOW",
            "endpoint_grade": "MAF_SIGNAL_CONSUMER_VERIFIED",
            "dtc_roots": "P0101(slot 132: sub_76736 -> r0 -> sub_762C6 -> sub_71F74@0x76300)",
            "normal_control_callers": "sub_369F8 -> sub_36A26 -> sub_371AA -> sub_3723C",
            "sensor_or_input_stage": "ADC ch 0x04 raw signal + NTC IAT/ECT inputs",
            "acquisition_or_reader": "sub_253C0 (ADCSR2_B FFFFF858 / ADCR2_B FFFFF859 -> FFFF17B6 -> FFFF848E)",
            "conditioning_or_conversion": "0x0FEE0 (64x1 UWORD BE via sub_22E98) -> FFFF84A6 -> FFFF1840 -> sub_36A26 LPF(0x87C6=26) -> FFFF1810; split lookup sub_22E7C(0x10AA4/0x10A84 @ 0x372A8 & 0x767AE)",
            "ram_signal_anchor": "FFFF848E -> FFFF1840 -> FFFF1810 -> FFFF857A (normal) | FFFF1406/1407 & FFFF1092/1093 (P0101 monitor)",
            "control_calculation": "sub_3723C normal shaping + Mode01 PID 0x10 FFFF84A8*ROM[0x8438](0x5C)",
            "scheduler_or_channel_map": "Feeds shared FFFF1054/FFFF857A load/air workspace",
            "output_driver_or_mmio": "Upstream sensor-to-control bus (no direct actuator MMIO)",
            "target_proof": "true",
            "unresolved_gap": "Exact physical g/s transfer equation for 0x0FEE0 vs 0x10AA4 remains unpromoted per WO90366",
        },
        {
            "path_id": "DEST_INJ_02",
            "destination_domain": "INJECTOR_FUEL_DELIVERY",
            "endpoint_grade": "INJECTOR_COMMAND_ENDPOINT_VERIFIED",
            "dtc_roots": "P0171(slot 152)/P0172(slot 151) sub_7C55C -> sub_7C9EC -> sub_71F74; O2 readers sub_5293C/sub_543CC",
            "normal_control_callers": "0x4ACC0 coord -> sub_5425C(@0x4ACFA) + sub_4A912(@0x4AD16) -> sub_28400 -> sub_28794(@0x2860E) & sub_52B6E",
            "sensor_or_input_stage": "FFFF1054 fuel/load struct + FFFF84B8(ECT) + FFFF85D1(AbsLoad)",
            "acquisition_or_reader": "sub_4AD54(0x0A8A2/0x10974) + sub_5425C (corrected target FFFF15C8+2*ch, NOT FFFF119C+2*ch)",
            "conditioning_or_conversion": "sub_4A912 compares 0x88CE(8)<<7=0x0400 vs signed U16[FFFF119C+2*ch] updating FFFF100E fire/skip state",
            "ram_signal_anchor": "FFFF1054 -> FFFF15C8+2*ch / FFFF1D66+2*ch / FFFF119C+2*ch -> FFFF100E -> FFFF1990 / FFFF1C6C",
            "control_calculation": "Fuel trim & per-channel injection duration calculation in 0x4A3C4..0x4B498 -> FFFF1990 pulse-width state",
            "scheduler_or_channel_map": "sub_28400 / sub_28794 4-channel downcounter load (DCNT8A..8D) & sub_52B6E (DCNT8O)",
            "output_driver_or_mmio": "ATUII_DCNT8A_W..DCNT8D_W (FFFFF640..FFFFF646) + ATUII_DCNT8O_W (FFFFF65C) + ATUII_DSTR_W (FFFFF666)",
            "target_proof": "true",
            "unresolved_gap": "Upstream writer of FFFF119C+2*ch consumed by sub_4A912/sub_4A784/sub_4B498 remains unmapped per WO90366",
        },
        {
            "path_id": "DEST_IGN_03",
            "destination_domain": "IGNITION_COIL_COMMAND",
            "endpoint_grade": "IGNITION_COIL_COMMAND_ENDPOINT_VERIFIED",
            "dtc_roots": "P0300/P0301(slots 10/9: sub_79776/sub_5F5A8->FFFFF4AB) + P0335/P0340(slots 59/56: sub_84FB2..sub_8531E)",
            "normal_control_callers": "0x467E0 coord -> sub_4410E(@0x46802) -> sub_470CC(@0x47288) -> sub_27720(@0x4717E)",
            "sensor_or_input_stage": "Cam/Crank angle edges + FFFF84B8(ECT) + FFFF1054 load/RPM",
            "acquisition_or_reader": "sub_4B5B0(0x0DE5E -> FFFF1350/FFFF1310) + sub_22CB8(0x09B2E/0x09C2E/0x09DAE 16x16 UBYTE)",
            "conditioning_or_conversion": "16x16 UBYTE ignition table lookup (axes 0x0E4AC/0x0E4BC) + bit-7 carry into FFFF1E60/FFFF1CA8/FFFF1054",
            "ram_signal_anchor": "FFFF1310 -> FFFF1E60 / FFFF1990 / FFFF1CA8 -> FFFF868C / FFFF8690",
            "control_calculation": "sub_4410E & sub_470CC timing/dwell compare preparation -> sub_27720 event scheduling",
            "scheduler_or_channel_map": "sub_27720 reads TCNT5(FFFFF4E0)/TCNT11(FFFFF5C0) & PDDR_W(FFFFF746), schedules compare channels",
            "output_driver_or_mmio": "ATUII_GR5A_W(FFFFF4E2) / ATUII_GR5B_W(FFFFF4E4) / ATUII_GR11A_W(FFFFF5C2) / ATUII_GR11B_W(FFFFF5C4)",
            "target_proof": "true",
            "unresolved_gap": "Physical spark-degree scaling (raw vs x-64 degBTDC) of 0x09B2E/0x09C2E/0x09DAE remains unpromoted per WO90366",
        },
    ]


def _check_wo90352_corpus_status(control_dir: Path, evidence_dir: Path) -> dict[str, Any]:
    wo352_path = control_dir / "WO90352.md"
    corpus_path = evidence_dir / "DTC_THRESHOLD_CORPUS_V1.json"
    status = "MISSING"
    if wo352_path.exists():
        text = wo352_path.read_text(encoding="utf-8")
        m = re.search(r'"status"\s*:\s*"([^"]+)"', text)
        if m:
            status = m.group(1)
    return {
        "wo90352_status": status,
        "corpus_artifact_present": corpus_path.exists(),
        "linkage_disposition": (
            "UNAVAILABLE_WO90352_OPEN"
            if not corpus_path.exists()
            else "LINKED"
        ),
        "note": (
            "WO90352 is currently OPEN and DTC_THRESHOLD_CORPUS_V1.json has not yet been built; "
            "no manual criteria numbers are attributed as ROM thresholds."
        ),
    }


def run_dtc_endpoint_trace(
    *,
    rom_path: str | Path = "VERSA f501.bin",
    index_dir: str | Path = "INDEX",
    control_dir: str | Path = "CONTROL",
    evidence_dir: str | Path = "EVIDENCE",
    write_outputs: bool = False,
) -> dict[str, Any]:
    """Execute deterministic WO90354 trace against pinned EL19A ROM & WO90353 DtcProvider."""
    rom_p = Path(rom_path)
    idx_p = Path(index_dir)
    ctrl_p = Path(control_dir)
    ev_p = Path(evidence_dir)

    if not rom_p.exists():
        raise DtcEndpointTraceError(f"Target ROM missing: {rom_p}")

    rom_bytes = rom_p.read_bytes()
    actual_sha = hashlib.sha256(rom_bytes).hexdigest()
    actual_md5 = hashlib.md5(rom_bytes).hexdigest()
    if actual_sha.lower() != EL19A_EXPECTED_ROM_SHA256.lower():
        raise DtcEndpointTraceError(
            f"Target ROM SHA-256 mismatch: {actual_sha} != {EL19A_EXPECTED_ROM_SHA256}"
        )
    if len(rom_bytes) != 1048576:
        raise DtcEndpointTraceError(f"Unexpected ROM byte length: {len(rom_bytes)}")

    dtc_res = DtcProvider(
        rom_path=rom_p,
        index_dir=idx_p,
        expected_rom_sha256=EL19A_EXPECTED_ROM_SHA256,
        expected_rom_md5=EL19A_EXPECTED_ROM_MD5,
        verify_rom_bytes=True,
    ).fetch()
    if not dtc_res.is_available():
        raise DtcEndpointTraceError(f"DtcProvider unavailable: {dtc_res.reason}")

    # Build slot lookup using filter_dtc_payload contract
    all_slots = filter_dtc_payload(dtc_res.payload)
    slot_lookup = {int(m["slot_idx"]): m for m in all_slots["matches"]}

    specs = _verified_endpoint_specs()
    endpoint_rows = [_verify_spec_against_rom(rom_bytes, s, slot_lookup) for s in specs]
    helper_convergence = _scan_shared_helper_callsites(rom_bytes, dtc_res.payload)
    destination_paths = _verify_signal_actuator_paths(rom_bytes)
    wo352_status = _check_wo90352_corpus_status(ctrl_p, ev_p)

    families = sorted(
        {
            r["monitor_family"]
            for r in endpoint_rows
            if r["population_class"] != "NEGATIVE_CONTROL"
        }
    )
    pop_counts: dict[str, int] = {}
    for r in endpoint_rows:
        pop_counts[r["population_class"]] = pop_counts.get(r["population_class"], 0) + 1

    bundle: dict[str, Any] = {
        "schema_version": "wo90354.dtc_scalar_endpoints.v1",
        "work_order": "WO90354",
        "tool_revision": TOOL_REVISION,
        "target": {
            "image": TARGET_IMAGE,
            "fid": TARGET_FID,
            "listing_identity": LISTING_IDENTITY,
            "size_bytes": len(rom_bytes),
            "sha256": actual_sha,
            "md5": actual_md5,
        },
        "dtc_provider_summary": dtc_res.payload["summary"],
        "wo90352_linkage": wo352_status,
        "summary": {
            "endpoint_row_count": len(endpoint_rows),
            "monitor_family_count": len(families),
            "monitor_families": families,
            "population_counts": pop_counts,
            "shared_helper_count": len(helper_convergence),
            "signal_actuator_path_count": len(destination_paths),
            "non_calibration_policy": "RESEARCH_EVIDENCE_ONLY_DO_NOT_PROMOTE_TO_XML",
        },
        "endpoint_rows": endpoint_rows,
        "shared_helper_convergence": helper_convergence,
        "signal_actuator_paths": destination_paths,
    }

    if write_outputs:
        write_wo90354_outputs(bundle, ev_p)

    return bundle


def _format_trace_markdown(bundle: Mapping[str, Any]) -> str:
    tgt = bundle["target"]
    sm = bundle["summary"]
    rows = bundle["endpoint_rows"]
    helpers = bundle["shared_helper_convergence"]
    paths = bundle["signal_actuator_paths"]
    wo352 = bundle["wo90352_linkage"]

    lines = [
        "# WO90354 — EL19A DTC Monitor-to-Scalar & Signal/Actuator Endpoint Trace (V1)",
        "",
        f"**Target:** `{tgt['image']}` (`{tgt['fid']}`, {tgt['size_bytes']:,} bytes, SHA-256 `{tgt['sha256']}`, MD5 `{tgt['md5']}`)  ",
        f"**Listing Identity:** `{tgt['listing_identity']}`  ",
        f"**DTC Provider (`WO90353`):** {bundle['dtc_provider_summary']['slot_count']} verified slots (`{bundle['dtc_provider_summary']['evidence_level']}`)  ",
        f"**WO90352 Corpus Linkage:** `{wo352['linkage_disposition']}` — {wo352['note']}  ",
        f"**Non-Calibration Policy:** `{sm['non_calibration_policy']}` (no ROM, calibration, or XML changes)  ",
        "",
        "---",
        "",
        "## 1. Pilot & Multi-Monitor Summary",
        "",
        f"- **Endpoint rows emitted:** {sm['endpoint_row_count']} across **{sm['monitor_family_count']}** monitor families (`{', '.join(sm['monitor_families'])}`)",
        f"- **Populations kept separate:** {json.dumps(sm['population_counts'], sort_keys=True)}",
        "",
        "### Key Pilot Revalidations & Corrections",
        "",
        "1. **P0456 (slot 161, `sub_A4664` -> `sub_A6E1C(0xA1)` / `sub_71F74(0xA1)`):**",
        "   - **Correction vs `WO65566`:** Live `VERSA f501.bin` read of `0x09266` via `0xA475A`/`0xA475E (mov.w @r6,r2)` is `0x00C8` (**200 U16_BE**), NOT `0x0000`. Consequently `0xA4770 tst r2,r2; bt 0xA480A` is **not taken** on `VERSA f501.bin`.",
        "   - **Branch isolation (`0xA46A0–0xA4746`):** Decoded `0xA46F6 jsr sub_71F74` delay slot `0xA46F8 mov #40,r4` (`0x28` = **slot 40 `P0455`**), NOT `0xA1` (`161 = P0456`). Constant `0x09352` (`0x0006`) is therefore isolated to the `P0455` arm.",
        "   - Verified P0456 path operands: `0x08AC5` (`0`), `0x08EFD` (`6`), `0x08607` (`50`), `0x08604` (`82`) -> `0xA4A5C sub_A6E1C(0xA1)`; and `0x0866B` (`50`), `0x0866A` (`110`), `0x0868C` (`50`), `0x0868B` (`150`), `0x08670` (`50`) -> `0xA4B42 sub_71F74(0xA1)`.",
        "",
        "2. **P0101 (slot 132, `sub_7625E -> sub_76736 -> sub_762C6`):**",
        "   - **Complete return-to-slot proof:** `0x7625E` calls `sub_76736`, `0x76262` moves `r0 -> r7`, `0x76268` calls `sub_762C6`, `0x762D0` moves `r7 -> r12`, `0x762F8` tests `r12`, and `0x76300` trips **`sub_71F74(0x84 = 132 = P0101)`** (sibling return args map to `0x86=134`, `0x85=133`, `0x87=135`).",
        "   - Verified operands & readers: `0x08307` (`179`), `0x08308` (`80`), `0x08309` (`160`), `0x0914C` (`727`), option byte `0x08F69` (`0x1A`), plus split lookup `0x10AA4`/`0x10A84` via `sub_22E7C` (`0x767AE`/`0x7681C`, shared with normal `sub_3723C` @ `0x372A8`) and `0x0E4D4` via `sub_22DE0` (`0x7694A`).",
        "   - **Negative control (`0x092CA`):** `U16_BE 2000` at `0x092CA` is referenced solely at `0x4858E` and `0x4870E` with zero path from `sub_76736`/`sub_762C6`.",
        "",
        "---",
        "",
        "## 2. Priority Destination Chains (MAF, Injector, Ignition)",
        "",
        "| Path | Domain | Grade | DTC Roots | Normal Control Chain | Hardware / MMIO Endpoint | Unresolved Boundary |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in paths:
        lines.append(
            f"| `{p['path_id']}` | `{p['destination_domain']}` | `{p['endpoint_grade']}` | "
            f"{p['dtc_roots']} | {p['normal_control_callers']} | `{p['output_driver_or_mmio']}` | {p['unresolved_gap']} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 3. Shared-Helper Caller Convergence",
        "",
        "| Helper | EA | Role | Total ROM Refs | Diagnostic Refs | Normal Control Refs | Unresolved Refs |",
        "|---|---|---|---:|---:|---:|---:|",
    ])
    for h in helpers:
        lines.append(
            f"| `{h['helper_name']}` | `{h['helper_addr_hex']}` | {h['role']} | {h['total_rom_refs']} | "
            f"{h['diagnostic_ref_count']} | {h['non_diagnostic_control_ref_count']} | {h['unresolved_ref_count']} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 4. Verified Endpoint Ledger Summary",
        "",
        "| ID | Population | DTC (Slot) | ROM EA | Decoded | Evidence | Class |",
        "|---|---|---|---|---:|---|---|",
    ])
    for r in rows:
        lines.append(
            f"| `{r['endpoint_id']}` | `{r['population_class']}` | `{r['dtc_code']} ({r['slot_idx']})` | "
            f"`{r['rom_ea_hex']}` | `{r['decoded_int']}` (`{r['width']}`) | `{r['evidence_level']}` | `{r['candidate_class']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def write_wo90354_outputs(bundle: Mapping[str, Any], evidence_dir: str | Path = "EVIDENCE") -> dict[str, dict[str, Any]]:
    """Deterministically write TSV, JSON, path TSV, and markdown report + record SHA-256s."""
    ev_dir = Path(evidence_dir)
    ev_dir.mkdir(parents=True, exist_ok=True)

    tsv_path = ev_dir / "EL19A_DTC_SCALAR_ENDPOINTS_V1.tsv"
    paths_path = ev_dir / "EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv"
    json_path = ev_dir / "EL19A_DTC_SCALAR_ENDPOINTS_V1.json"
    md_path = ev_dir / "EL19A_P0456_P0101_CONSUMER_TRACE_V1.md"

    with open(tsv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=ENDPOINT_TSV_COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in bundle["endpoint_rows"]:
            writer.writerow({k: row[k] for k in ENDPOINT_TSV_COLUMNS})

    with open(paths_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=PATH_TSV_COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in bundle["signal_actuator_paths"]:
            writer.writerow({k: row[k] for k in PATH_TSV_COLUMNS})

    md_path.write_text(_format_trace_markdown(bundle), encoding="utf-8")

    # Emit JSON cleanly with artifact manifest hashes of companion outputs
    out_bundle = dict(bundle)
    out_bundle["artifacts"] = {
        tsv_path.name: {"sha256": sha256_file(tsv_path), "bytes": tsv_path.stat().st_size},
        paths_path.name: {"sha256": sha256_file(paths_path), "bytes": paths_path.stat().st_size},
        md_path.name: {"sha256": sha256_file(md_path), "bytes": md_path.stat().st_size},
    }
    json_path.write_text(json.dumps(out_bundle, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    return {
        "tsv": {"path": str(tsv_path), "sha256": sha256_file(tsv_path), "bytes": tsv_path.stat().st_size},
        "paths_tsv": {"path": str(paths_path), "sha256": sha256_file(paths_path), "bytes": paths_path.stat().st_size},
        "md": {"path": str(md_path), "sha256": sha256_file(md_path), "bytes": md_path.stat().st_size},
        "json": {"path": str(json_path), "sha256": sha256_file(json_path), "bytes": json_path.stat().st_size},
    }


__all__ = [
    "DtcEndpointTraceError",
    "ENDPOINT_TSV_COLUMNS",
    "OperandCheckSpec",
    "PATH_TSV_COLUMNS",
    "run_dtc_endpoint_trace",
    "write_wo90354_outputs",
]
