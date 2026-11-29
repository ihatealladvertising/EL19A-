#!/usr/bin/env python3
"""
Stage 2 Deterministic Triage for the 15 Missing-XML Caller-Backed EL19A Tables
(`tools/el19a_release2_triage.py`).

Audits the 15 non-trivial caller-backed EL19A tables documented in FND-000027 / REC-000028
as absent from `CALIBRATIONS/EL19A_release1_conservative.xml`:
    0x0DAB6, 0x0DE6E, 0x0E2ED, 0x0E434, 0x0E590, 0x0E8B0, 0x0EB78, 0x0F536,
    0x10266, 0x102FC, 0x1064C, 0x10CC2, 0x12A4E, 0x12D18, 0x10FFA

Maintains strict epistemic separation across three classes:
  - `target_proof` (`is_target_proof=True`): geometry, SHA-256, raw bytes reconstructed from
    the pinned Stage-16 annotated listing and verified against
    `EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json`,
    `.data.l` literal-pool offsets, caller PCs, resolved GBR bases, queries, axes, and sinks.
  - `donor` (`evidence_class="donor"`, `is_target_proof=False`): Stage-1 expanded XML
    definitions, `nissan_xml_table_payload_crosswalk.tsv.gz`, local SH705x donor ROMs
    (`Juke_1TV1B`, `GTR_1JF51A`) + `CONTROL/WO70017_DONOR_METADATA.tsv`, and `FND-000027`
    pinned conservation anchors.
  - `cross_arch_donor` (`evidence_class="cross_arch_donor"`, `sh705x_compatible=False`,
    `is_target_proof=False`): Continental/Siemens EMS3110 (`m4r746`) shape/Pearson leads.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import re
import struct
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from reader_trace_listing_source import (  # noqa: E402
    DEFAULT_ARCHIVE as DEFAULT_LST_ARCHIVE,
    extract_verified_member,
)
from romraider_ref_index import (  # noqa: E402
    collect_xml_documents,
    compute_normalized_shape_signature,
    extract_ems3110_shape_bucket,
    parse_a2l_bytes_relational,
)
from sh705x_discovery_v2 import atomic_write_json  # noqa: E402
from sh705x_rom_loader import (  # noqa: E402
    extract_winols_sh705x_rom,
    load_ems3110_cal_bytes,
)

SCHEMA_STAGE2_TRIAGE = "el19a-stage2-15table-triage-v1"

MISSING_15_ADDRESSES: Tuple[int, ...] = (
    0x0DAB6,
    0x0DE6E,
    0x0E2ED,
    0x0E434,
    0x0E590,
    0x0E8B0,
    0x0EB78,
    0x0F536,
    0x10266,
    0x102FC,
    0x1064C,
    0x10CC2,
    0x12A4E,
    0x12D18,
    0x10FFA,
)

CALIBRATION_SLICE_LIMIT = 0x25000

DEFAULT_REGISTER_JSON = Path(
    "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json"
)
DEFAULT_RELEASE1_XML = Path("CALIBRATIONS/EL19A_release1_conservative.xml")
DEFAULT_BEST_GUESS_XML = Path("CALIBRATIONS/EL19A_best_guess_provisional_full_definition.xml")
DEFAULT_PROVISIONAL_TIERED_XML = Path("CALIBRATIONS/EL19A_WO65325_provisional_tiered_v1.xml")
DEFAULT_FRAGMENT_XML = Path("EVIDENCE/EL19A_ETC_Dashpot_Limiters_fragment-2.xml")
DEFAULT_SCOPE_MATRIX_CSV = Path("CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R1.csv")
DEFAULT_CATALOG_CSV = Path("CALIBRATIONS/discovered_tables_catalog.csv")
DEFAULT_CONSUMER_TSV = Path("INDEX/catalog_179_consumer_summary.tsv")
DEFAULT_XML_CROSSWALK_TSV = Path(
    "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv.gz"
)
DEFAULT_WO70017_TSV = Path("CONTROL/WO70017_DONOR_METADATA.tsv")
DEFAULT_REN_ZIP = Path("EVIDENCE/renault new/ren.zip")
DEFAULT_GTR_OLS = Path(
    "EVIDENCE/Nissan GT-R R35 3.81  V6 BiTurbo DOHC Hitachi  1JF51A SH705822N 7KMOQSUW Original.ols"
)
DEFAULT_M4R_A2L = Path("EVIDENCE/renault new/m4r/RD9A0200_INV.A2L")
DEFAULT_M4R_S19 = Path("EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19")
DEFAULT_STAGE1_XML_INPUTS: Tuple[Path, ...] = (
    Path("EVIDENCE/CF48D.xml"),
    Path("EVIDENCE/NissanDefinitions-master.zip"),
    Path("EVIDENCE/NissanDefs-master.zip"),
    Path("EVIDENCE/NissanDefs-master(1).zip"),
)

_LST_BYTES_RE = re.compile(r"^([0-9A-Fa-f]{8})\s+((?:[0-9A-Fa-f]{2}\s+)+)")
_LST_DATA_L_RE = re.compile(
    r"^([0-9A-Fa-f]{8})\s+([0-9A-Fa-f]{2}\s+[0-9A-Fa-f]{2}\s+[0-9A-Fa-f]{2}\s+[0-9A-Fa-f]{2})\s+DATA\s+(.*)$"
)

# Verified target-side disassembly facts anchored directly to the pinned Stage-16 LST
# (EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip)
# and previously recorded FND/REC evidence. No donor semantics promoted here.
CURATED_TARGET_PROVENANCE: Dict[int, Dict[str, Any]] = {
    0x0DAB6: {
        "triage_bucket": "INDEXED_BANK_HOLD_REVIEW",
        "release2_disposition": "HOLD_STRUCTURAL_CONFLICT_BANK0",
        "pointer_provenance": "indexed_base_offset_from_0x0DAD6",
        "base_pointer_addr_hex": "0x0DAD6",
        "derived_offset_expr": "0x0DAD6 - 0x20 + 32*UBYTE[0xFFFF85C4] (bank index 0 -> 0x0DAB6)",
        "caller_function": "sub_434C4",
        "call_pcs": ["0x434FE"],
        "helper_addr": "0x22E7C",
        "gbr_base": "0xFFFF85C4",
        "gbr_note": "word_43522 = 0xFFFF85C4 (sign-extended SH-2 RAM address, not ROM 0x85C4)",
        "axis_kind": "implicit_16pt_scaled_u16",
        "axis_addr_hex": "",
        "query_expr": "min(0xFFFF, max(0, U16[0xFFFF85DA] - 0x20) << 4)",
        "sink_expr": "U16[0xFFFF1990 + 0x13E + 2*UBYTE[0xFFFF85C4]] (= U16[0xFFFF1ACE + ...])",
        "release1_companion_hex": "0x0DAD6",
        "release1_relation": "Bank 0 immediately preceding Release-1 0x0DAD6 (Bank 1, +0x20); register v1 flags HOLD_STRUCTURAL_CONFLICT",
        "fnd_refs": [],
        "rec_refs": [],
        "target_notes": "Keep HOLD for bank-index vs 0x0DAD6 boundary review before auto-promoting into Release 2.",
    },
    0x0DE6E: {
        "triage_bucket": "LINKED_RECIPROCAL_PAIR",
        "release2_disposition": "READY_RELEASE2_LINKED_PAIR",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x0DE6E",
        "derived_offset_expr": "",
        "caller_function": "sub_5B1D0+",
        "call_pcs": ["0x5B26A"],
        "helper_addr": "0x22F28",
        "gbr_base": "0xFFFF1054",
        "gbr_note": "",
        "axis_kind": "reciprocal_explicit_u8_16pt",
        "axis_addr_hex": "0x0E2ED",
        "query_expr": "see FND-000022/REC-000025 reciprocal pair mechanics at 0x05B23A/0x05B26A",
        "sink_expr": "paired reciprocal output with 0x0E2ED",
        "release1_companion_hex": "0x0E2ED",
        "release1_relation": "Reciprocal edit-coupled vector pair with 0x0E2ED (FND-000022 / REC-000025); mark [LINKED]",
        "fnd_refs": ["FND-000022", "FND-000027"],
        "rec_refs": ["REC-000025", "REC-000028"],
        "target_notes": "Constant-step +3 ramp [0,3,6..45]; matches multiple unrelated donor scalars/curves by raw bytes.",
    },
    0x0E2ED: {
        "triage_bucket": "LINKED_RECIPROCAL_PAIR",
        "release2_disposition": "READY_RELEASE2_LINKED_PAIR",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x0E2ED",
        "derived_offset_expr": "",
        "caller_function": "sub_5AB00..sub_5C300",
        "call_pcs": ["0x5AB5A", "0x5ABFA", "0x5B240", "0x5C01E", "0x5C3F0"],
        "helper_addr": "0x22F28",
        "gbr_base": "0xFFFF1054",
        "gbr_note": "",
        "axis_kind": "reciprocal_explicit_u8_16pt",
        "axis_addr_hex": "0x0DE6E",
        "query_expr": "reciprocal partner of 0x0DE6E at 0x5B240 plus four additional 0x5AB5A..0x5C3F0 sites",
        "sink_expr": "paired reciprocal output with 0x0DE6E (REC-000025 limits outside 0x5AB5A to target verification)",
        "release1_companion_hex": "0x0DE6E",
        "release1_relation": "Reciprocal edit-coupled vector pair with 0x0DE6E (FND-000022 / REC-000025); mark [LINKED]",
        "fnd_refs": ["FND-000022", "FND-000027"],
        "rec_refs": ["REC-000025", "REC-000028"],
        "target_notes": "Also referenced as axis for 0x0DE6E; FND-000027 notes non-trivial cross-family conservation in 6/7 families.",
    },
    0x0E434: {
        "triage_bucket": "ACTIVE_CURVE_IMPLICIT_AXIS",
        "release2_disposition": "READY_RELEASE2_RAW_PROVISIONAL",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x0E434",
        "derived_offset_expr": "",
        "caller_function": "sub_449C2",
        "call_pcs": ["0x449F2"],
        "helper_addr": "0x22DF8",
        "gbr_base": "0xFFFF1054",
        "gbr_note": "",
        "axis_kind": "implicit_8pt_u8",
        "axis_addr_hex": "",
        "query_expr": "min(255, U16[0xFFFF8494] >> 7)",
        "sink_expr": "UBYTE[0xFFFF1054 + 0x0A] (= UBYTE[0xFFFF105E])",
        "release1_companion_hex": "0x0E424",
        "release1_relation": "Precedes +8 branch partner 0x0E43C (call 0x44A0E) and sits after Release-1 0x0E424 inside sub_449C2",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Active sub_22DF8 curve in sub_449C2 with distinct sink UBYTE[0xFFFF105E].",
    },
    0x0E590: {
        "triage_bucket": "ACTIVE_CURVE_IMPLICIT_AXIS",
        "release2_disposition": "READY_RELEASE2_RAW_PROVISIONAL",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x0E590",
        "derived_offset_expr": "",
        "caller_function": "sub_44FDA",
        "call_pcs": ["0x44FEE"],
        "helper_addr": "0x22DF8",
        "gbr_base": "0xFFFF84B4",
        "gbr_note": "",
        "axis_kind": "implicit_8pt_u8",
        "axis_addr_hex": "",
        "query_expr": "UBYTE[0xFFFF84B4 + 0x04] (= UBYTE[0xFFFF84B8], rescaled NTC coolant temp)",
        "sink_expr": "stack slot @r15 -> product at 0x450DE..0x45102 with min(0x1063C, 0x1064C) * U16[0xFFFF12F2], clamped 0..0x7F",
        "release1_companion_hex": "0x1063C",
        "release1_relation": "Co-factor inside sub_44FDA multiplying 0x1063C / 0x1064C result",
        "fnd_refs": ["FND-000018", "FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Confirmed coolant-keyed UBYTE curve in sub_44FDA feeding bounded factor product.",
    },
    0x0E8B0: {
        "triage_bucket": "ACTIVE_CURVE_IMPLICIT_AXIS",
        "release2_disposition": "READY_RELEASE2_RAW_PROVISIONAL",
        "pointer_provenance": "offset_from_base_pool_literal",
        "base_pointer_addr_hex": "0x0E8A8",
        "derived_offset_expr": "0x0E8A8 + 8 (pool literal 0x4A764 -> 0x0E8A8, add #8 before sub_22DF8)",
        "caller_function": "sub_4A580",
        "call_pcs": ["0x4A5A0"],
        "helper_addr": "0x22DF8",
        "gbr_base": "0xFFFF84B4",
        "gbr_note": "sub_4A580 sets GBR for query read UBYTE[0xFFFF84B8]",
        "axis_kind": "implicit_8pt_u8",
        "axis_addr_hex": "",
        "query_expr": "UBYTE[0xFFFF84B4 + 0x04] (= UBYTE[0xFFFF84B8], rescaled NTC coolant temp)",
        "sink_expr": "blended via sub_22448 into UBYTE[0xFFFF1054 + 0x1FD] (= UBYTE[0xFFFF1251]); interacts with 0xE888 -> 0xFFFF124A",
        "release1_companion_hex": "0x0E8A8",
        "release1_relation": "Implicit +8 companion table immediately following Release-1 0x0E8A8 inside sub_4A580",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Strict monotonic curve [120,100,80,65,55,45,40,40]; cross-arch M4R Pearson lead is non-authoritative.",
    },
    0x0EB78: {
        "triage_bucket": "ACTIVE_CURVE_EXPLICIT_AXIS",
        "release2_disposition": "READY_RELEASE2_RAW_PROVISIONAL",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x0EB78",
        "derived_offset_expr": "",
        "caller_function": "sub_5FA86",
        "call_pcs": ["0x5FBB4"],
        "helper_addr": "0x22F28",
        "gbr_base": "0xFFFF8E54",
        "gbr_note": "",
        "axis_kind": "explicit_u8_16pt",
        "axis_addr_hex": "0x1500C",
        "query_expr": "UBYTE[0xFFFF84D4 + 0x46] (= UBYTE[0xFFFF851A])",
        "sink_expr": "UBYTE[0xFFFF90F0]",
        "release1_companion_hex": "",
        "release1_relation": "Standalone explicit-axis curve in sub_5FA86 using explicit 16pt axis 0x1500C",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Complete reader + explicit axis 0x1500C verified on target.",
    },
    0x0F536: {
        "triage_bucket": "TWIN_OR_COMPANION_OF_RELEASE1",
        "release2_disposition": "READY_RELEASE2_TWIN_OR_COMPANION",
        "pointer_provenance": "offset_from_base_pool_literal",
        "base_pointer_addr_hex": "0x0F52E",
        "derived_offset_expr": "0x0F52E + 8 (pool literal 0x97654 -> 0x0F52E, add #8 on conditional branch)",
        "caller_function": "sub_973FC",
        "call_pcs": ["0x97436"],
        "helper_addr": "0x22DF8",
        "gbr_base": "0xFFFF2150",
        "gbr_note": "",
        "axis_kind": "implicit_8pt_u8",
        "axis_addr_hex": "",
        "query_expr": "selected when UBYTE[0xFFFF9860 - 0x70 (= 0xFFFF97F0)] < UBYTE[0x08F08 (= 0)] (stock ROM skips bt branch unless 0x08F08 > 0)",
        "sink_expr": "UBYTE[0xFFFF2150 + 0xAA5] (= UBYTE[0xFFFF2BF5])",
        "release1_companion_hex": "0x0F52E",
        "release1_relation": "Conditional +8 branch twin paired with Release-1 0x0F52E at 0x97436",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Pinned FND-000027 / WO70026 confirms exact 8x1 UBYTE payload match at CF48D 0x0C374.",
    },
    0x10266: {
        "triage_bucket": "TWIN_OR_COMPANION_OF_RELEASE1",
        "release2_disposition": "READY_RELEASE2_TWIN_OR_COMPANION",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x10266",
        "derived_offset_expr": "",
        "caller_function": "sub_66CE6",
        "call_pcs": ["0x66D0E"],
        "helper_addr": "0x22E7C",
        "gbr_base": "0xFFFF1054",
        "gbr_note": "sub_66CE6 sets GBR = 0xFFFF1054",
        "axis_kind": "implicit_16pt_scaled_u16",
        "axis_addr_hex": "",
        "query_expr": "min(0xFFFF, U16[0xFFFF1000] * 0x51)",
        "sink_expr": "paired [lo, hi] bounds with Release-1 0x10D42 -> FFFF1054+0xA2 (0xFFFF10F6) / +0x432 (0xFFFF1486) interpolated over U16[0xFFFF929C..0xFFFF929E]",
        "release1_companion_hex": "0x10D42",
        "release1_relation": "Bound pair partner called at 0x66D0E right before byte-identical companion Release-1 0x10D42 at 0x66D18",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Release 1 included 0x10D42 while omitting its paired bound 0x10266 in the same sub_66CE6 block.",
    },
    0x102FC: {
        "triage_bucket": "ACTIVE_CURVE_EXPLICIT_AXIS",
        "release2_disposition": "READY_RELEASE2_RAW_PROVISIONAL",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x102FC",
        "derived_offset_expr": "",
        "caller_function": "sub_39FC8",
        "call_pcs": ["0x3A07E", "0x3A090"],
        "helper_addr": "0x22F80",
        "gbr_base": "0xFFFF86D4",
        "gbr_note": "",
        "axis_kind": "explicit_u16_16pt",
        "axis_addr_hex": "0x112CA",
        "query_expr": "two calls reading U16[0xFFFF86D4 + 0x14 (= 0xFFFF86E8)] and U16[0xFFFF86D4 + 0x16 (= 0xFFFF86EA)]",
        "sink_expr": "ULONG[0xFFFF86D4] and ULONG[0xFFFF86D8], summed at 0x3A0DA+ inside same routine as 0x0E934 / FND-000007 context",
        "release1_companion_hex": "0x0E934",
        "release1_relation": "Verified active sub_22F80 curve with explicit axis 0x112CA; fills WO65813/WO65825 undocumented-WO65288-reader gap",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Closes the WO65288 reader-documentation gap noted in WO65813/WO65825; physical meaning still unpromoted.",
    },
    0x1064C: {
        "triage_bucket": "ACTIVE_CURVE_IMPLICIT_AXIS",
        "release2_disposition": "READY_RELEASE2_RAW_PROVISIONAL",
        "pointer_provenance": "offset_from_base_pool_literal",
        "base_pointer_addr_hex": "0x1063C",
        "derived_offset_expr": "0x1063C + 0x10 (pool literal 0x45268 -> 0x1063C, add #0x10 on call at 0x450C8)",
        "caller_function": "sub_44FDA",
        "call_pcs": ["0x450C8"],
        "helper_addr": "0x22E7C",
        "gbr_base": "0xFFFF84B4",
        "gbr_note": "",
        "axis_kind": "implicit_16pt_scaled_u16",
        "axis_addr_hex": "",
        "query_expr": "min(0xFFFF, U16[0xFFFF84B4 + 0x44 (= 0xFFFF84F8)] << 8)",
        "sink_expr": "min(result_0x1064C, var_from_0x1063C) * @r15_from_0x0E590 * U16[0xFFFF12F2], clamped 0..0x7F at 0x45102",
        "release1_companion_hex": "0x1063C",
        "release1_relation": "Co-called min-pair partner at +0x10 off Release-1 0x1063C inside sub_44FDA alongside 0x0E590",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Companion +0x10 curve paired with Release-1 0x1063C and Stage-2 0x0E590 in the same min/product chain.",
    },
    0x10CC2: {
        "triage_bucket": "TWIN_OR_COMPANION_OF_RELEASE1",
        "release2_disposition": "READY_RELEASE2_TWIN_OR_COMPANION",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x10CC2",
        "derived_offset_expr": "",
        "caller_function": "sub_6F6CC",
        "call_pcs": ["0x6F6FE"],
        "helper_addr": "0x22F80",
        "gbr_base": "0xFFFF2150",
        "gbr_note": "",
        "axis_kind": "explicit_u16_16pt",
        "axis_addr_hex": "0x109B4",
        "query_expr": "gated by UBYTE[0xFFFF1D99 + 0x7A (= 0xFFFF1E13)].bit3 == 1; queries U16[0xFFFF9860 + 0x18 (= 0xFFFF9878)]",
        "sink_expr": "U16[0xFFFF2150 + 0x9FE] (= U16[0xFFFF2B4E])",
        "release1_companion_hex": "0x10CE2",
        "release1_relation": "First 16pt curve (+0x20 partner of Release-1 0x10CE2) on explicit axis 0x109B4; byte-identical to Release-1 0x10206; present in EL19A_WO65325_provisional_tiered_v1.xml",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Corrects legacy diff-block mislabeling ('Axis_0x10CC2'): code confirms data table via sub_22F80 on axis 0x109B4.",
    },
    0x12A4E: {
        "triage_bucket": "TWIN_OR_COMPANION_OF_RELEASE1",
        "release2_disposition": "READY_RELEASE2_TWIN_OR_COMPANION",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x12A4E",
        "derived_offset_expr": "",
        "caller_function": "sub_6F8C0",
        "call_pcs": ["0x6F92A"],
        "helper_addr": "0x23170",
        "gbr_base": "0xFFFF2150",
        "gbr_note": "",
        "axis_kind": "explicit_u16_16pt",
        "axis_addr_hex": "0x12C3E",
        "query_expr": "selected when UBYTE[0xFFFF1E13].bit3 == 0 (vs 0x12D18 when bit3 == 1)",
        "sink_expr": "interpolated pair partner with Release-1 0x12A6E",
        "release1_companion_hex": "0x12A6E",
        "release1_relation": "First 16pt curve (+0x20 partner of Release-1 0x12A6E) on explicit axis 0x12C3E; byte-identical variant trio with 0x10CC2/0x12D18",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Shares identical 32B payload SHA 98ee09bf... with 0x10CC2 and 0x12D18 (REC-000028).",
    },
    0x12D18: {
        "triage_bucket": "TWIN_OR_COMPANION_OF_RELEASE1",
        "release2_disposition": "READY_RELEASE2_TWIN_OR_COMPANION",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x12D18",
        "derived_offset_expr": "",
        "caller_function": "sub_6F8C0",
        "call_pcs": ["0x6F914"],
        "helper_addr": "0x23170",
        "gbr_base": "0xFFFF2150",
        "gbr_note": "",
        "axis_kind": "explicit_u16_16pt",
        "axis_addr_hex": "0x12C3E",
        "query_expr": "selected when UBYTE[0xFFFF1E13].bit3 == 1 (vs 0x12A4E when bit3 == 0)",
        "sink_expr": "interpolated pair partner with Release-1 0x12D38",
        "release1_companion_hex": "0x12D38",
        "release1_relation": "First 16pt curve (+0x20 partner of Release-1 0x12D38) on explicit axis 0x12C3E; byte-identical variant trio with 0x10CC2/0x12A4E",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Corrects legacy diff-block mislabeling ('Axis_0x12D18'): code confirms data table via sub_23170 on axis 0x12C3E.",
    },
    0x10FFA: {
        "triage_bucket": "CONSTANT_INDEX_STUB_DEFER",
        "release2_disposition": "DEFER_CONSTANT_INDEX_STUB",
        "pointer_provenance": "direct_pool_literal",
        "base_pointer_addr_hex": "0x10FFA",
        "derived_offset_expr": "",
        "caller_function": "sub_A8A00",
        "call_pcs": ["0xA8A36"],
        "helper_addr": "0x22E60",
        "gbr_base": "0xFFFF2150",
        "gbr_note": "",
        "axis_kind": "constant_hardcoded_zero_index",
        "axis_addr_hex": "",
        "query_expr": "hardcoded mov #0, r0 -> r5 = 0 at 0xA8A26; always selects element[0] = 0xFFFF",
        "sink_expr": "U16[0xFFFF2150 + 0x9FC] (= U16[0xFFFF2B4C]), compared vs U16[0xFFFF14A0]",
        "release1_companion_hex": "",
        "release1_relation": "Inactive constant-index stub ([65535, 28930*7]); defer from active Release 2 curve promotion",
        "fnd_refs": ["FND-000027"],
        "rec_refs": ["REC-000028"],
        "target_notes": "Retain as DEFER_CONSTANT_INDEX_STUB so Release 2 does not misrepresent an always-index-0 constant read as a live curve.",
    },
}

# Pinned FND-000027 / WO70026 conservation summary anchors (already published in FINDINGS/records/FND-000027.md)
PINNED_FND27_DONOR_SUMMARY: Dict[int, Dict[str, Any]] = {
    0x0DE6E: {
        "outside_c11": True,
        "summary": "Conserved in all 7 named families (EL13A 0x0DE6E, 8W83B 0x0DE52, EE310 0x09328, EL58B 0x0AAEE, E1B 0x09242, E1JD81D 0x097FA, Qashqai 0x0ED3A, Juke/Tiida 0x11569)",
    },
    0x0E2ED: {
        "outside_c11": True,
        "summary": "Conserved in 6/7 non-C11 families (EL13A 0x0E2ED, 8W83B 0x0E2D1, EE310 0x0959D, EL58B 0x0AD51, E1B 0x094DF, E1JD81D 0x09A6F, Qashqai 0x0F191)",
    },
    0x0F536: {
        "outside_c11": True,
        "summary": "Exact 8x1 UBYTE match at CF48D 0x0C374 (FND-000027 §6 / REC-000028)",
    },
    0x10CC2: {
        "outside_c11": True,
        "summary": "Exact 16x1 UWORD match at EL58B raw 0x0CE98 / EL59B 0x0BE6A and Juke06 raw 0x16454 / Juke08 0x13DDA; differs in EL13A/8W83B/8W94B",
    },
    0x12A4E: {
        "outside_c11": True,
        "summary": "Byte-identical trio to 0x10CC2 (EL58B/EL59B/Juke06/Juke08 exact payload)",
    },
    0x12D18: {
        "outside_c11": True,
        "summary": "Byte-identical trio to 0x10CC2 (EL58B/EL59B/Juke06/Juke08 exact payload)",
    },
}


def reconstruct_cal_slice_from_lst(lst_bytes: bytes, *, limit: int = CALIBRATION_SLICE_LIMIT) -> bytes:
    """Reconstruct target ROM bytes in `[0, limit)` from IDA annotated `.lst` hex records."""
    buf = bytearray([0xFF] * limit)
    text = lst_bytes.decode("utf-8", errors="replace")
    for ln in text.splitlines():
        m = _LST_BYTES_RE.match(ln)
        if not m:
            continue
        addr = int(m.group(1), 16)
        if addr >= limit:
            continue
        raw = bytes.fromhex(m.group(2))
        end = addr + len(raw)
        if end <= limit:
            buf[addr:end] = raw
    return bytes(buf)


def scan_lst_data_l_pools(lst_bytes: bytes, watched_values: Sequence[int]) -> Dict[int, List[Dict[str, str]]]:
    """Scan `.lst` 4-byte DATA lines for exact big-endian literal references to watched addresses."""
    hits: Dict[int, List[Dict[str, str]]] = {v: [] for v in watched_values}
    text = lst_bytes.decode("utf-8", errors="replace")
    for ln in text.splitlines():
        m = _LST_DATA_L_RE.match(ln)
        if not m:
            continue
        val = int.from_bytes(bytes.fromhex(m.group(2)), "big")
        if val in hits:
            pc = int(m.group(1), 16)
            hits[val].append({"pool_pc": f"0x{pc:05X}", "asm": m.group(3).strip()})
    return hits


def decode_raw_values(blob: bytes, elem_type: str) -> List[int]:
    if elem_type == "uint8":
        return list(blob)
    if elem_type == "int8":
        return list(struct.unpack(f"{len(blob)}b", blob))
    if elem_type == "uint16":
        return list(struct.unpack(f">{len(blob) // 2}H", blob))
    if elem_type == "int16":
        return list(struct.unpack(f">{len(blob) // 2}h", blob))
    raise ValueError(f"Unsupported elem_type: {elem_type!r}")


def _is_constant_step_ramp(vals: Sequence[int]) -> bool:
    if len(vals) < 3:
        return False
    diffs = {b - a for a, b in zip(vals, vals[1:])}
    return len(diffs) == 1 and next(iter(diffs)) != 0


def _pearson(xs: Sequence[float], ys: Sequence[float]) -> float:
    if len(xs) != len(ys) or len(xs) < 4:
        return 0.0
    n = float(len(xs))
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs)
    dy = sum((y - my) ** 2 for y in ys)
    den = math.sqrt(dx * dy)
    return (num / den) if den > 0.0 else 0.0


def _load_target_register_records(register_path: Path) -> Dict[int, dict]:
    reg = json.loads(register_path.read_text(encoding="utf-8"))
    by_addr: Dict[int, dict] = {}
    for rec in reg.get("records", []):
        if rec.get("record_class") not in ("TARGET_CANDIDATE", "TARGET_SUPPLEMENTAL_OBJECT"):
            continue
        addr_s = rec.get("address")
        if not addr_s:
            continue
        by_addr[int(addr_s, 16)] = rec
    return by_addr


def _load_xml_storage_addresses(xml_path: Path) -> set[int]:
    if not xml_path.exists():
        return set()
    docs = collect_xml_documents([xml_path], resolve_inheritance=False)
    out: set[int] = set()
    for doc in docs:
        for tbl in doc.get("tables", []):
            sa = tbl.get("storageaddress")
            if isinstance(sa, int):
                out.add(sa)
            for ax in tbl.get("axes", []):
                asa = ax.get("storageaddress")
                if isinstance(asa, int):
                    out.add(asa)
    return out


def _load_csv_hex_addresses(csv_path: Path, *, delimiter: str = ",", column: str = "address") -> set[int]:
    if not csv_path.exists():
        return set()
    out: set[int] = set()
    with csv_path.open(newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        for row in reader:
            val = (row.get(column) or "").strip()
            if val.lower().startswith("0x"):
                try:
                    out.add(int(val, 16))
                except ValueError:
                    pass
    return out


def _index_wo70017_by_donor_addr(wo70017_tsv: Path) -> Dict[Tuple[str, int], List[dict]]:
    if not wo70017_tsv.exists():
        return {}
    out: Dict[Tuple[str, int], List[dict]] = {}
    with wo70017_tsv.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            try:
                addr = int(row["address"], 16)
            except (KeyError, ValueError):
                continue
            out.setdefault((row["donor_rom"], addr), []).append(
                {
                    "donor_rom": row["donor_rom"],
                    "object_name": row["object_name"],
                    "object_kind": row["object_kind"],
                    "address_hex": f"0x{addr:05X}",
                    "dimensions": row["dimensions"],
                    "value_units": row["value_units"],
                    "value_conversion": row["value_conversion"],
                    "function_group": row.get("function_group", ""),
                }
            )
    return out


def _index_crosswalk_by_sha(crosswalk_tsv: Path) -> Dict[str, List[dict]]:
    if not crosswalk_tsv.exists():
        return {}
    by_sha: Dict[str, List[dict]] = {}
    opener = gzip.open if crosswalk_tsv.suffix.lower() == ".gz" else open
    with opener(crosswalk_tsv, "rt", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            for key in ("payload_sha256", "counterpart_payload_sha256"):
                sha = (row.get(key) or "").strip().lower()
                if sha:
                    by_sha.setdefault(sha, []).append(
                        {
                            "crosswalk_id": row.get("crosswalk_id", ""),
                            "xml_source_path": row.get("xml_source_path", ""),
                            "xml_ecuid": row.get("xml_ecuid", ""),
                            "table_name": row.get("table_name", ""),
                            "storageaddress_hex": row.get("storageaddress_hex", ""),
                            "matched_field": key,
                        }
                    )
    return by_sha


def _find_all_bytes(haystack: bytes, needle: bytes) -> List[int]:
    if not haystack or not needle:
        return []
    hits: List[int] = []
    pos = 0
    while True:
        idx = haystack.find(needle, pos)
        if idx == -1:
            break
        hits.append(idx)
        pos = idx + 1
    return hits


def _load_m4r_curves_and_shapes(
    a2l_path: Optional[Path],
    s19_path: Optional[Path],
) -> Tuple[Dict[int, List[dict]], Dict[str, List[dict]], dict]:
    if not a2l_path or not s19_path or not a2l_path.exists() or not s19_path.exists():
        return {}, {}, {"available": False, "shape_entries": 0, "curve_vectors": 0}
    a2l_raw = a2l_path.read_bytes()
    s19_raw = s19_path.read_bytes()
    a2l_rec = parse_a2l_bytes_relational(a2l_raw, source_path=a2l_path.as_posix())
    cal_bytes, cal_meta = load_ems3110_cal_bytes(s19_raw)
    shape_bucket = extract_ems3110_shape_bucket(
        a2l_rec,
        cal_bytes,
        cal_label="m4r746",
        cal_source_path=s19_path.as_posix(),
        a2l_source_sha256=hashlib.sha256(a2l_raw).hexdigest(),
    )
    shapes_by_key: Dict[str, List[dict]] = {}
    for e in shape_bucket["entries"]:
        shapes_by_key.setdefault(e["shape_key"], []).append(e)

    dtype_spec = {"UBYTE": ("B", 1), "SBYTE": ("b", 1), "UWORD": ("H", 2), "SWORD": ("h", 2)}
    curves_by_len: Dict[int, List[dict]] = {}
    for sym in a2l_rec.get("symbols", []):
        if sym.get("char_type") != "CURVE":
            continue
        dt = sym.get("datatype_hint") or ""
        if dt not in dtype_spec:
            continue
        axes = sym.get("axes") or []
        if len(axes) != 1:
            continue
        pts = axes[0].get("max_points") or 0
        if pts not in (8, 16):
            continue
        addr = sym.get("address")
        if addr is None:
            continue
        off = addr - 0xA0000000 if addr >= 0xA0000000 else addr
        fc, w = dtype_spec[dt]
        if off < 0 or off + pts * w > len(cal_bytes):
            continue
        vals = list(struct.unpack(f"<{pts}{fc}", cal_bytes[off : off + pts * w]))
        if len(set(vals)) < 3 or _is_constant_step_ramp(vals):
            continue
        curves_by_len.setdefault(pts, []).append(
            {
                "name": sym["name"],
                "desc": sym.get("desc", ""),
                "unit": sym.get("unit", ""),
                "address_hex": sym.get("address_hex"),
                "datatype": dt,
                "points": pts,
                "values": vals,
            }
        )
    meta = {
        "available": True,
        "a2l_path": a2l_path.as_posix(),
        "s19_path": s19_path.as_posix(),
        "shape_entries": len(shape_bucket["entries"]),
        "curve_vectors": sum(len(v) for v in curves_by_len.values()),
        "cal_populated_bytes": cal_meta.get("populated_bytes", 0),
    }
    return curves_by_len, shapes_by_key, meta


def _summarize_stage1_xml_corpus(xml_inputs: Sequence[Path]) -> dict:
    existing = [p for p in xml_inputs if p.exists()]
    if not existing:
        return {"available": False, "docs_total": 0, "docs_ok": 0, "tables_total": 0, "target_addr_name_hits": {}}
    docs = collect_xml_documents(list(existing), resolve_inheritance=True)
    ok_docs = [d for d in docs if d.get("status") == "ok"]
    by_addr: Dict[int, List[dict]] = {}
    tables_total = 0
    for d in ok_docs:
        for tbl in d.get("tables", []):
            tables_total += 1
            sa = tbl.get("storageaddress")
            if isinstance(sa, int) and sa in MISSING_15_ADDRESSES:
                by_addr.setdefault(sa, []).append(
                    {
                        "xmlid": (d.get("romid") or {}).get("xmlid", ""),
                        "ecuid": (d.get("romid") or {}).get("ecuid", ""),
                        "table_name": tbl.get("name", ""),
                    }
                )
    return {
        "available": True,
        "docs_total": len(docs),
        "docs_ok": len(ok_docs),
        "tables_total": tables_total,
        "target_addr_name_hits": by_addr,
    }


def _load_local_sh705x_donor_roms(
    *,
    ren_zip_path: Optional[Path],
    gtr_ols_path: Optional[Path],
) -> Dict[str, bytes]:
    roms: Dict[str, bytes] = {}
    if ren_zip_path and ren_zip_path.exists():
        with zipfile.ZipFile(ren_zip_path) as zf:
            for name in zf.namelist():
                if name.lower().endswith(".ols") and "juke" in name.lower():
                    extracted = extract_winols_sh705x_rom(zf.read(name))
                    if extracted:
                        roms["Juke_1TV1B"] = extracted
                        break
    if gtr_ols_path and gtr_ols_path.exists():
        extracted = extract_winols_sh705x_rom(gtr_ols_path.read_bytes())
        if extracted:
            roms["GTR_1JF51A"] = extracted
    return roms


def build_stage2_triage(
    *,
    lst_archive: Path = DEFAULT_LST_ARCHIVE,
    register_json: Path = DEFAULT_REGISTER_JSON,
    release1_xml: Path = DEFAULT_RELEASE1_XML,
    best_guess_xml: Path = DEFAULT_BEST_GUESS_XML,
    provisional_tiered_xml: Path = DEFAULT_PROVISIONAL_TIERED_XML,
    fragment_xml: Path = DEFAULT_FRAGMENT_XML,
    scope_matrix_csv: Path = DEFAULT_SCOPE_MATRIX_CSV,
    catalog_csv: Path = DEFAULT_CATALOG_CSV,
    consumer_tsv: Path = DEFAULT_CONSUMER_TSV,
    xml_crosswalk_tsv: Path = DEFAULT_XML_CROSSWALK_TSV,
    wo70017_tsv: Path = DEFAULT_WO70017_TSV,
    ren_zip: Optional[Path] = DEFAULT_REN_ZIP,
    gtr_ols: Optional[Path] = DEFAULT_GTR_OLS,
    m4r_a2l: Optional[Path] = DEFAULT_M4R_A2L,
    m4r_s19: Optional[Path] = DEFAULT_M4R_S19,
    stage1_xml_inputs: Sequence[Path] = DEFAULT_STAGE1_XML_INPUTS,
) -> dict:
    """Build deterministic Stage-2 triage payload for all 15 missing-XML caller-backed tables."""
    lst_bytes, lst_meta = extract_verified_member(lst_archive)
    cal_slice = reconstruct_cal_slice_from_lst(lst_bytes)

    reg_by_addr = _load_target_register_records(register_json)
    watched_pool_addrs = list(MISSING_15_ADDRESSES) + [
        int(CURATED_TARGET_PROVENANCE[a]["base_pointer_addr_hex"], 16)
        for a in MISSING_15_ADDRESSES
        if CURATED_TARGET_PROVENANCE[a]["base_pointer_addr_hex"]
    ]
    pool_hits = scan_lst_data_l_pools(lst_bytes, sorted(set(watched_pool_addrs)))

    r1_xml_addrs = _load_xml_storage_addresses(release1_xml)
    bg_xml_addrs = _load_xml_storage_addresses(best_guess_xml)
    tiered_xml_addrs = _load_xml_storage_addresses(provisional_tiered_xml)
    frag_xml_addrs = _load_xml_storage_addresses(fragment_xml)
    scope_addrs = _load_csv_hex_addresses(scope_matrix_csv, delimiter=",", column="address")
    cat_addrs = _load_csv_hex_addresses(catalog_csv, delimiter=",", column="table")
    cons_addrs = _load_csv_hex_addresses(consumer_tsv, delimiter="\t", column="table_address")

    crosswalk_by_sha = _index_crosswalk_by_sha(xml_crosswalk_tsv)
    wo70017_idx = _index_wo70017_by_donor_addr(wo70017_tsv)
    donor_roms = _load_local_sh705x_donor_roms(ren_zip_path=ren_zip, gtr_ols_path=gtr_ols)
    stage1_xml_summary = _summarize_stage1_xml_corpus(stage1_xml_inputs)
    m4r_curves, m4r_shapes, m4r_meta = _load_m4r_curves_and_shapes(m4r_a2l, m4r_s19)

    entries: List[dict] = []
    bucket_counts: Counter = Counter()
    disp_counts: Counter = Counter()

    for addr in MISSING_15_ADDRESSES:
        rec = reg_by_addr.get(addr)
        if rec is None:
            raise KeyError(f"Address 0x{addr:05X} missing from {register_json}")

        byte_len = int(rec["byte_length"])
        elem_type = str(rec["element_type"])
        dim1 = int(rec["dim1"])
        dim2 = int(rec["dim2"])
        expected_sha = str(rec["payload_sha256"]).lower()
        blob = cal_slice[addr : addr + byte_len]
        actual_sha = hashlib.sha256(blob).hexdigest().lower()
        if actual_sha != expected_sha:
            raise ValueError(
                f"SHA-256 mismatch at 0x{addr:05X}: register={expected_sha}, lst={actual_sha}"
            )
        decoded_vals = decode_raw_values(blob, elem_type)
        curated = CURATED_TARGET_PROVENANCE[addr]

        base_addr = int(curated["base_pointer_addr_hex"], 16)
        direct_pools = pool_hits.get(addr, [])
        base_pools = pool_hits.get(base_addr, [])
        tsig = compute_normalized_shape_signature(
            blob, datatype=elem_type, endian="big", dim1=dim1, dim2=dim2
        )

        target_proof = {
            "evidence_class": "target_proof",
            "is_target_proof": True,
            "address": f"0x{addr:05X}",
            "address_numeric": addr,
            "address_space": "rom_ea",
            "element_type": elem_type,
            "element_width_bytes": int(rec["element_width_bytes"]),
            "byte_order": rec["byte_order"],
            "dim1": dim1,
            "dim2": dim2,
            "byte_length": byte_len,
            "payload_sha256": actual_sha,
            "payload_hex": blob.hex(),
            "raw_values": decoded_vals,
            "distinct_values": len(set(decoded_vals)),
            "is_constant_step_ramp": _is_constant_step_ramp(decoded_vals),
            "normalized_shape_key": tsig["shape_key"] if tsig else None,
            "register_structural_disposition": rec["structural_disposition"],
            "helper_addr": curated["helper_addr"],
            "caller_function": curated["caller_function"],
            "call_pcs": curated["call_pcs"],
            "pointer_provenance": curated["pointer_provenance"],
            "base_pointer_addr_hex": curated["base_pointer_addr_hex"],
            "derived_offset_expr": curated["derived_offset_expr"],
            "direct_pool_literals": direct_pools,
            "base_pool_literals": base_pools,
            "gbr_base": curated["gbr_base"],
            "gbr_note": curated["gbr_note"],
            "axis_kind": curated["axis_kind"],
            "axis_addr_hex": curated["axis_addr_hex"],
            "query_expr": curated["query_expr"],
            "sink_expr": curated["sink_expr"],
            "release1_companion_hex": curated["release1_companion_hex"],
            "release1_relation": curated["release1_relation"],
            "fnd_refs": curated["fnd_refs"],
            "rec_refs": curated["rec_refs"],
            "target_notes": curated["target_notes"],
            "local_inventory_presence": {
                "release1_conservative_xml": addr in r1_xml_addrs,
                "best_guess_xml": addr in bg_xml_addrs,
                "wo65325_provisional_tiered_xml": addr in tiered_xml_addrs,
                "etc_dashpot_fragment_xml": addr in frag_xml_addrs,
                "release1_scope_matrix_r1": addr in scope_addrs,
                "discovered_tables_catalog_185": addr in cat_addrs,
                "catalog_179_consumer_summary": addr in cons_addrs,
            },
        }

        # Donor matches (strictly non-target-proof)
        juke_raw_hits = _find_all_bytes(donor_roms.get("Juke_1TV1B", b""), blob)
        gtr_raw_hits = _find_all_bytes(donor_roms.get("GTR_1JF51A", b""), blob)
        juke_syms = [
            sym
            for off in juke_raw_hits
            for sym in wo70017_idx.get(("Juke", off), [])
        ]
        gtr_syms = [
            sym
            for off in gtr_raw_hits
            for sym in wo70017_idx.get(("V6", off), [])
        ]
        # Ambiguity guard: tiny linear constant-step ramps matching multiple unrelated units/maps
        unit_set = {s["value_units"] for s in (juke_syms + gtr_syms) if s.get("value_units")}
        donor_ambiguity = (
            "AMBIGUOUS_CONSTANT_STEP_RAMP"
            if target_proof["is_constant_step_ramp"] and len(juke_syms + gtr_syms) >= 2 and (len(unit_set) > 1 or len({s['object_name'] for s in (juke_syms + gtr_syms)}) > 1)
            else "NONE"
        )

        crosswalk_hits = crosswalk_by_sha.get(actual_sha, [])
        donor_section = {
            "evidence_class": "donor",
            "is_target_proof": False,
            "fnd27_conservation": PINNED_FND27_DONOR_SUMMARY.get(addr, {"outside_c11": None, "summary": "Matched in FND-000027 donor corpus (WO70026)"}),
            "stage1_xml_crosswalk_sha_hits": crosswalk_hits,
            "juke_1tv1b_exact_byte_offsets": [f"0x{o:05X}" for o in juke_raw_hits],
            "juke_1tv1b_wo70017_symbols": juke_syms,
            "gtr_1jf51a_exact_byte_offsets": [f"0x{o:05X}" for o in gtr_raw_hits],
            "gtr_1jf51a_wo70017_symbols": gtr_syms,
            "ambiguity_flag": donor_ambiguity,
        }

        # Cross-architecture EMS3110/M4R leads (strictly isolated)
        exact_shape_hits = [
            {
                "name": e["name"],
                "desc": e["desc"],
                "unit": e["unit"],
                "address_hex": e["address_hex"],
                "shape_key": e["shape_key"],
            }
            for e in (m4r_shapes.get(tsig["shape_key"], []) if tsig else [])
        ]
        pearson_hits: List[dict] = []
        if len(set(decoded_vals)) >= 3 and not target_proof["is_constant_step_ramp"]:
            for mc in m4r_curves.get(dim1, []):
                pr = _pearson(decoded_vals, mc["values"])
                if pr >= 0.98:
                    pearson_hits.append(
                        {
                            "pearson_r": round(pr, 4),
                            "name": mc["name"],
                            "desc": mc["desc"],
                            "unit": mc["unit"],
                            "address_hex": mc["address_hex"],
                        }
                    )
            pearson_hits.sort(key=lambda x: (-x["pearson_r"], x["name"]))
            pearson_hits = pearson_hits[:5]

        cross_arch_section = {
            "evidence_class": "cross_arch_donor",
            "sh705x_compatible": False,
            "is_target_proof": False,
            "m4r746_exact_shape_hits": exact_shape_hits[:5],
            "m4r746_pearson_ge_0_98": pearson_hits,
        }

        bucket = curated["triage_bucket"]
        disp = curated["release2_disposition"]
        bucket_counts[bucket] += 1
        disp_counts[disp] += 1

        entries.append(
            {
                "address": f"0x{addr:05X}",
                "triage_bucket": bucket,
                "release2_disposition": disp,
                "target_proof": target_proof,
                "donor": donor_section,
                "cross_arch_donor": cross_arch_section,
            }
        )

    return {
        "schema": SCHEMA_STAGE2_TRIAGE,
        "source_wo_context": "Stage 2 — WO66032 closeout & FND-000027/REC-000028 15-table Release-2 triage",
        "pinned_sources": {
            "lst_archive": lst_meta,
            "address_register_json": register_json.as_posix(),
            "stage1_xml_corpus": {
                "available": stage1_xml_summary["available"],
                "docs_total": stage1_xml_summary["docs_total"],
                "docs_ok": stage1_xml_summary["docs_ok"],
                "tables_total": stage1_xml_summary["tables_total"],
            },
            "local_sh705x_donor_roms": sorted(donor_roms.keys()),
            "m4r746_cross_arch": m4r_meta,
        },
        "counts": {
            "tables_total": len(entries),
            "by_triage_bucket": dict(sorted(bucket_counts.items())),
            "by_release2_disposition": dict(sorted(disp_counts.items())),
            "in_release1_conservative_xml": sum(
                1 for e in entries if e["target_proof"]["local_inventory_presence"]["release1_conservative_xml"]
            ),
            "in_wo65325_provisional_tiered_xml": sum(
                1 for e in entries if e["target_proof"]["local_inventory_presence"]["wo65325_provisional_tiered_xml"]
            ),
            "direct_pool_literal_count": sum(
                1 for e in entries if e["target_proof"]["direct_pool_literals"]
            ),
            "offset_or_indexed_count": sum(
                1 for e in entries if not e["target_proof"]["direct_pool_literals"]
            ),
        },
        "tables": entries,
    }


def render_triage_tsv(payload: dict) -> str:
    cols = [
        "address",
        "triage_bucket",
        "release2_disposition",
        "element_type",
        "dim1",
        "dim2",
        "byte_length",
        "payload_sha256",
        "in_provisional_tiered_xml",
        "pointer_provenance",
        "base_pointer_addr_hex",
        "pool_pcs",
        "caller_function",
        "call_pcs",
        "helper_addr",
        "gbr_base",
        "axis_kind",
        "axis_addr_hex",
        "query_expr",
        "sink_expr",
        "release1_companion_hex",
        "juke_1tv1b_symbols",
        "gtr_1jf51a_symbols",
        "donor_ambiguity_flag",
        "m4r746_top_pearson_lead",
    ]
    lines = ["\t".join(cols)]
    for e in payload["tables"]:
        tp = e["target_proof"]
        dn = e["donor"]
        ca = e["cross_arch_donor"]
        j_str = "; ".join(f"{s['object_name']}@{s['address_hex']}({s['value_units']})" for s in dn["juke_1tv1b_wo70017_symbols"])
        g_str = "; ".join(f"{s['object_name']}@{s['address_hex']}({s['value_units']})" for s in dn["gtr_1jf51a_wo70017_symbols"])
        m_top = ca["m4r746_pearson_ge_0_98"][0] if ca["m4r746_pearson_ge_0_98"] else None
        m_str = f"r={m_top['pearson_r']} {m_top['name']} ({m_top['unit']})" if m_top else ""
        pools = tp["direct_pool_literals"] or tp["base_pool_literals"]
        pool_str = "; ".join(p["pool_pc"] for p in pools)
        row = [
            e["address"],
            e["triage_bucket"],
            e["release2_disposition"],
            tp["element_type"],
            str(tp["dim1"]),
            str(tp["dim2"]),
            str(tp["byte_length"]),
            tp["payload_sha256"],
            str(tp["local_inventory_presence"]["wo65325_provisional_tiered_xml"]),
            tp["pointer_provenance"],
            tp["base_pointer_addr_hex"],
            pool_str,
            tp["caller_function"],
            "; ".join(tp["call_pcs"]),
            tp["helper_addr"],
            tp["gbr_base"],
            tp["axis_kind"],
            tp["axis_addr_hex"],
            tp["query_expr"],
            tp["sink_expr"],
            tp["release1_companion_hex"],
            j_str,
            g_str,
            dn["ambiguity_flag"],
            m_str,
        ]
        lines.append("\t".join(v.replace("\t", " ").replace("\n", " ") for v in row))
    return "\n".join(lines) + "\n"


def render_triage_markdown(payload: dict) -> str:
    cnt = payload["counts"]
    ps = payload["pinned_sources"]
    lines = [
        "# EL19A Stage 2 Triage — 15 Missing-XML Caller-Backed Tables (`FND-000027` / `REC-000028`)",
        "",
        "> **Epistemic boundary:** `target_proof` columns come strictly from the SHA-256-verified EL19A annotated `.lst` and `EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json`. `donor` and `cross_arch_donor` (`m4r746` EMS3110) leads are hypothesis context only (`is_target_proof=False`).",
        "",
        "## Corpus & Summary Counts",
        "",
        f"- **Target tables triaged:** `{cnt['tables_total']}` (`{cnt['in_release1_conservative_xml']}` in Release 1 XML; `{cnt['in_wo65325_provisional_tiered_xml']}` in `EL19A_WO65325_provisional_tiered_v1.xml` -> `0x10CC2` only)",
        f"- **Pointer provenance:** `{cnt['direct_pool_literal_count']}` direct `.data.l` literals, `{cnt['offset_or_indexed_count']}` offset/indexed derivations (`0x0DAB6`, `0x0E8B0`, `0x0F536`, `0x1064C`)",
        f"- **Stage 1 XML corpus scanned:** `{ps['stage1_xml_corpus']['docs_ok']}/{ps['stage1_xml_corpus']['docs_total']}` XMLs (`{ps['stage1_xml_corpus']['tables_total']}` `<table/>` rows); local SH705x donor ROMs: `{', '.join(ps['local_sh705x_donor_roms']) or 'none'}`",
        f"- **EMS3110 Cross-Arch (`m4r746`):** `{ps['m4r746_cross_arch'].get('shape_entries', 0)}` shape entries, `{ps['m4r746_cross_arch'].get('curve_vectors', 0)}` non-linear 8/16pt curve vectors (`sh705x_compatible=False`)",
        "",
        "### Triage Buckets & Release 2 Dispositions",
        "",
        "| Bucket | Count | Release 2 Disposition | Addresses |",
        "|---|---:|---|---|",
    ]
    by_b: Dict[str, List[dict]] = {}
    for e in payload["tables"]:
        by_b.setdefault(e["triage_bucket"], []).append(e)
    for b, items in by_b.items():
        addrs = ", ".join(f"`{i['address']}`" for i in items)
        disp = items[0]["release2_disposition"]
        lines.append(f"| `{b}` | {len(items)} | `{disp}` | {addrs} |")

    lines.extend([
        "",
        "## Per-Table Target Proof vs. Donor / Cross-Arch Leads",
        "",
        "| Address | Geometry | Target Reader / GBR / Query / Sink (Proven) | Donor & Cross-Arch Leads (`is_target_proof=False`) | Release 2 Disposition |",
        "|---|---|---|---|---|",
    ])
    for e in payload["tables"]:
        tp = e["target_proof"]
        dn = e["donor"]
        ca = e["cross_arch_donor"]
        geom = f"{tp['element_type']} {tp['dim1']}x{tp['dim2']} ({tp['byte_length']}B)"
        ax = f"axis `{tp['axis_addr_hex']}`" if tp["axis_addr_hex"] else tp["axis_kind"]
        ptr = (
            f"direct pool {tp['direct_pool_literals'][0]['pool_pc']}"
            if tp["direct_pool_literals"]
            else f"`{tp['derived_offset_expr']}`"
        )
        t_desc = (
            f"{tp['caller_function']} `{','.join(tp['call_pcs'])}` -> `{tp['helper_addr']}` ({ptr}); "
            f"GBR `{tp['gbr_base']}`; {ax}; Q: {tp['query_expr']}; Sink: {tp['sink_expr']}"
        )
        leads: List[str] = []
        if dn["juke_1tv1b_wo70017_symbols"]:
            leads.append("Juke_1TV1B: " + ", ".join(f"{s['object_name']}({s['value_units']})" for s in dn["juke_1tv1b_wo70017_symbols"]))
        if dn["gtr_1jf51a_wo70017_symbols"]:
            leads.append("GTR_1JF51A: " + ", ".join(f"{s['object_name']}({s['value_units']})" for s in dn["gtr_1jf51a_wo70017_symbols"]))
        if dn["ambiguity_flag"] != "NONE":
            leads.append(f"**{dn['ambiguity_flag']}**")
        if ca["m4r746_pearson_ge_0_98"]:
            m0 = ca["m4r746_pearson_ge_0_98"][0]
            leads.append(f"M4R Pearson r={m0['pearson_r']} `{m0['name']}` ({m0['unit']})")
        if dn["fnd27_conservation"].get("summary"):
            leads.append(dn["fnd27_conservation"]["summary"])
        lead_str = "; ".join(leads) if leads else "FND-000027 donor match only"
        lines.append(
            f"| `{e['address']}` | {geom} | {t_desc} | {lead_str} | `{e['release2_disposition']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def write_triage_outputs(
    payload: dict,
    *,
    out_json: Path,
    out_tsv: Path,
    out_md: Path,
) -> None:
    atomic_write_json(out_json, payload)
    out_tsv.parent.mkdir(parents=True, exist_ok=True)
    out_tsv.write_text(render_triage_tsv(payload), encoding="utf-8")
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(render_triage_markdown(payload), encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Stage 2 triage for the 15 missing-XML caller-backed EL19A tables.")
    ap.add_argument("--out-json", type=Path, default=Path("EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.json"))
    ap.add_argument("--out-tsv", type=Path, default=Path("EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.tsv"))
    ap.add_argument("--out-md", type=Path, default=Path("EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.md"))
    args = ap.parse_args(argv)

    payload = build_stage2_triage()
    write_triage_outputs(payload, out_json=args.out_json, out_tsv=args.out_tsv, out_md=args.out_md)
    print(
        f"Stage 2 triage complete: {payload['counts']['tables_total']} tables -> "
        f"{args.out_json}, {args.out_tsv}, {args.out_md}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
