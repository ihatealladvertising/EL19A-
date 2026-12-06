# Shared EL19A RAM query producer crosswalk v1

**Purpose:** additive recovery index joining recurring reader-query RAM cells to target-side producer and transfer evidence. It contains eight original query cells plus six dependencies discovered while tracing the FFFF345E -> FFFF2284 path.

- Target ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
- Machine-readable TSV: EVIDENCE/EL19A_AXIS_COMPLETION/map_query_ram_producer_crosswalk_v1.tsv
- Source manifest: EVIDENCE/EL19A_AXIS_COMPLETION/map_query_ram_producer_crosswalk_v1.json
- Original map_reader_query_register_v1.tsv is unchanged; later producer evidence is maintained additively here.

## Current producer status

| RAM cell | Producer / transfer result | Physical-domain disposition |
|---|---|---|
| FFFF85DA | Timer-rate-derived from FFFF8596; exact >>3 store at 0x3477A | PID 0x0C same-cell association exists, but table-query RPM conversion is not established |
| FFFF85B2 | 40-byte snapshot from FFFF85DA at 0x20F08, offset +0x16 | Timer-derived mirror; raw for table use |
| FFFF849A | Ten-byte snapshot from FFFF84A4 at 0x20E36; source writer at 0x3798E | PID $43 Absolute-Load-associated byte; engineering units unresolved |
| FFFF8494 | Shadow copy from A552-derived FFFF8496 at 0x20E34 | Physical domain unresolved |
| FFFF84B8 | ADC2 AN27 NTC curve/filter/rescale chain, then mirror copy | Temperature-derived; exact vehicle sensor identity unassigned |
| FFFF85A4 | Producer not found in reviewed direct/transport neighborhoods; 0x3605C actually writes FFFF856C | Scope-limited producer gap; physical meaning unresolved |
| FFFF85AC | Snapshot from FFFF85D4; FFFF85D4 = FFFF8596 >> 4 | Timer-derived; units unresolved |
| FFFF345E | Direct UWORD writer at 0x7002C; active expression max(U16[FFFF84E0], U16[FFFF98D8]) | Internal selector/query state; physical domain unresolved |
| FFFF98D8 | 0x20F48 copy from FFFF998E; source has separate FFFF2284-copy and FFFF1908/190A clamp writer paths | Internal UWORD state; physical domain unresolved |
| FFFF2284 | Direct UWORD writer at 0x6F866 after weighted curve blend, optional 0x10246 factor, scaling/clamp and selection | Internal weighted lookup state; physical domain unresolved |
| FFFF28F8 | Direct UWORD writer at 0x6F696; max(0x8000, min(FFFF28FA, lookup 0x10A34 queried by FFFF9878 on axis 0x109B4)) | Internal lookup/scale state; input semantics unresolved |
| FFFF9878 | Snapshot from FFFF992E via 0x20F48 at offset +0x18; FFFF992E is capped from FFFF9858 at 0x65226; FFFF9858 is written at 0x6512C | Internal UWORD query/selector state; physical domain unresolved |
| FFFF278C | Writer alternatives at 0x6EAD4 and 0x6EB1A; first may source FFFF9878, second ROM[0x956E] or zero | Internal selector state; physical domain unresolved |
| FFFF278A | Writer at 0x6EB3A chooses 0x03E8 or ROM[0x956A] according to sub_228F0(0x5D) | Internal selector state; physical domain unresolved |

## FFFF345E source graph

The pinned ROM has ROM[0x8405] = 0x0C. The SH-2 TST #2 at 0x6FFE4 sets T when bit 1 is clear; the BT at 0x6FFE6 therefore takes the 0x70000 path. The active expression is:

U16[FFFF345E] = max(U16[FFFF84E0], U16[FFFF98D8])

FFFF98D8 is copied at 0x20F48 by sub_20DCE. The 0xB6-byte copy from FFFF9916 to FFFF9860 carries source UWORD FFFF998E at offset +0x78 into destination UWORD FFFF98D8. FFFF998E has two separate conditional writers: 0x6CA36 copies UWORD FFFF2284; 0x6CACA stores the clamped sub_21AC0 result from FFFF1908/FFFF190A paths.

FFFF2284 is written by the loc_6F69E weighted lookup/clamp cascade. The normal/Trustful curve pair is blended using Q15 weight FFFF28E6; the blend is stored at FFFF2286 at 0x6F7D0. An optional 0x10246 factor, FFFF28F8 scaling, 0x320 bound and FFFF9878/FFFF278A/FFFF278C selection feed the FFFF2284 store at 0x6F866. Its upstream physical meanings remain unassigned.

## FFFF9878 source chain and address correction

Two readers use UWORD FFFF9878:
- At 0x6F66A in sub_6F5E8, it is the query to table 0x10A34 / axis 0x109B4.
- At 0x6EACC in sub_6EAAC, it is the conditional source for FFFF278C when FFFF362F.bit3 is set and sub_228F0(0x5C) returns zero.

At 0x20F48, sub_20DCE copies 0xB6 bytes from FFFF9916 to FFFF9860. Offset +0x18 transfers UWORD FFFF992E to UWORD FFFF9878.

The direct source writer is sub_65174 at 0x65226. The opcode-validated instruction is `mov.w r0,@(h'18,r13)` with R13=FFFF9916; WO65803 corrected_ea is FFFF992E. The older uncorrected FFFF9946 address double-scaled the displacement.

WO65087 establishes the value written to FFFF992E:

```text
base = max(0, U16[FFFF9858] - U16[ROM 0x942E](8) - 6)
ceiling = ROM[0x8405].bit0 ? 1000 : 800
if U8[FFFF361B].bit2 != 0: ceiling = 800
U16[FFFF992E] = min(base, ceiling)
```

WO65086 identifies the same runtime override as FFFF35C8+0x53.bit2; WO65112 reconciles it to the same byte FFFF361B as the sibling FFFF3616+5 expression. The later ×727/800 conversion occurs after the FFFF992E store and is a separate result.

**MOV.W displacement rule used here:** the instruction opcode encodes raw displacement 0x0C, scaled once to byte offset 0x18. The LST's `h'18` annotation is already that effective byte offset. Thus R6=FFFF9860 reads FFFF9878; it is not multiplied again to produce FFFF9890.

FFFF9858 has a direct UWORD writer at 0x6512C in sub_6502C (GBR=FFFF9858). Its final store is the lower of U16[FFFF10FC] and a branch-adjusted R5 value derived from U16[FFFF9932]/U16[FFFF9936] plus status/ROM-threshold logic. This supersedes WO65088's earlier bounded no-direct-writer conclusion, which missed this GBR-relative store. Upstream producers and refresh timing of FFFF9932, FFFF9936 and FFFF10FC remain unresolved.

## Other important distinctions

- FFFF85DA has an OBD PID 0x0C same-cell association, but the timer-rate-derived table query has no proven target conversion to RPM.
- FFFF849A is associated with the PID $43 Absolute-Load response, but the physical meaning of its quotient-derived byte is not established. The exact M4R TCO/Celsius breakpoint match is not permission to transfer coolant semantics.
- FFFF84B8 is temperature-derived through the AN27 NTC path; the exact vehicle sensor identity is not assigned.
- FFFF85A4 remains a producer gap in reviewed scope only.
- No donor names, units, conversions or physical calibration meanings are transferred into the target XML.

## Detailed evidence and no-repeat

- EL19A_FFFF345E_QUERY_SOURCE_PROVENANCE_V3.md — active FFFF345E writer expression.
- EL19A_FFFF98D8_QUERY_SOURCE_PROVENANCE_V2.md — FFFF998E writers and snapshot source.
- EL19A_FFFF2284_2286_GBR_ADDRESS_CORRECTION_V1.md — corrected FFFF2284/2286 destinations and reader context.
- EL19A_FFFF28F8_QUERY_SOURCE_PROVENANCE_V1.md — FFFF28F8 writer and lookup expression.
- EL19A_FFFF278A_278C_QUERY_SOURCE_PROVENANCE_V1.md — selector writer alternatives.
- EL19A_FFFF9878_QUERY_SOURCE_PROVENANCE_V1.md — FFFF992E -> FFFF9878 path and capped source expression.
- WO65087 / WO65086 / WO65088 / WO65103 / WO65112 / WO65803 — ceiling calculation, override bit, bounded FFFF9858 producer review, block-copy mechanics, alias reconciliation and corrected EAs.

No broad RAM census was repeated. No calibration XML, address register, donor A2L, tool source or physical-unit naming was changed.

## Next recoverable work

1. Trace upstream producers and refresh conditions for UWORD FFFF9932, UWORD FFFF9936 and UWORD FFFF10FC using exact writer/transfer evidence; do not repeat WO65088's completed FFFF9858 direct/literal review.
2. Determine callback/snapshot freshness only if required to establish when FFFF992E becomes visible at FFFF9878.
3. Keep all physical-domain interpretations unresolved unless target-side producer arithmetic supports a conversion.


## Additive continuation checkpoint — paired source words FFFF2CAC / FFFF2CAE (2026-12-05)

The prior open boundary for the immediate producers of the FFFF9932/FFFF9936 source words is narrowed by FND-000070 / REC-000072 and `EL19A_FFFF2CAC_2CAE_PAIRED_PERIPHERAL_SAMPLE_TRACE_V1.md`.

Within `loc_252E4`, two separate `sub_2AA64` calls feed adjacent UWORD fields:

- `FFFF2CAC = U16(sub_2AA64(0x07)) >> 6`, stored at `0x25388`.
- `FFFF2CAE = U16(sub_2AA64(0x16)) >> 6`, stored at `0x25398).

The second effective address is `R5+2`, with `R5=FFFF2CAC`. The target ROM/listing interval `[0x252E4,0x253A0)` was checked (188 emitted bytes, zero mismatches). This closes the immediate producer for FFFF2CAE that FFFF9936 V1 had left open; it does not identify either peripheral signal or establish runtime cadence.

The downstream equations remain distinct:

- `FFFF9932 = U16(S16[FFFF2CAC] - S16[FFFFB2E2])`.
- `FFFF9936 = U16((2 × U16[FFFF2CAE]) - S16[FFFFB2E4])).

**Revised open boundary:** peripheral selector-to-signal mapping and refresh cadence; FFFFB2E2's serial/indirect writer alternative and FFFFB2E4's upstream writer/refresh path; initial/reset state and out-of-routine writers for FFFF10FC; and the timing of the snapshot `FFFF992E → FFFF9878). No physical-domain label is assigned.


## FFFFB2E4 state update — additive continuation (2026-12-05)

FND-000071 / REC-000073 and `EL19A_FFFFB2E4_STATE_UPDATE_TRACE_V1.md` establish a conditional state update in `sub_65604`: only when `U16[FFFFB2E2] < 0x0190), `U8[FFFFB600].bit4` selects `U16(B2E4+2)` or `min(0xFFFF,U16(B2E4)+24)`. A separate guarded `sub_64B5C` fallback writes ROM `U16[0x9190]=0x00C8` to B2E4. The pointer-mediated `sub_5D2AC` path to B2E4 remains unresolved and is explicitly outside WO90047's bounded scope. No physical meaning, units, cadence or XML promotion.
