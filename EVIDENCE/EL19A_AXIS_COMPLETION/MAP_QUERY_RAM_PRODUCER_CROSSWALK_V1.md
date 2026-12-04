# Shared EL19A RAM query producer crosswalk v1

**Purpose:** compact, additive index joining recurring reader-query RAM cells to their best currently published target-side producer or transfer evidence. The register now contains the eight original shared query cells plus six source-side dependencies, FFFF98D8, FFFF2284, FFFF28F8, FFFF9890, FFFF278A and FFFF278C, found while tracing FFFF345E.

- Target ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
- Machine-readable register: EVIDENCE/EL19A_AXIS_COMPLETION/map_query_ram_producer_crosswalk_v1.tsv
- Source manifest: EVIDENCE/EL19A_AXIS_COMPLETION/map_query_ram_producer_crosswalk_v1.json
- The original map_reader_query_register_v1.tsv is unchanged. Historical producer-status strings in that earlier register are not silently rewritten.

## Current producer status

| RAM cell | Producer / transfer result | Physical-domain disposition |
|---|---|---|
| FFFF85DA | Timer-rate-derived from FFFF8596; exact >>3 store at 0x3477A | OBD PID 0x0C same-cell mapping is recorded, but table-query RPM conversion is not established |
| FFFF85B2 | 40-byte snapshot copy from FFFF85DA at 0x20F08 | Timer-derived mirror; raw for table use |
| FFFF849A | Ten-byte snapshot from FFFF84A4 at 0x20E36; source-byte writer at 0x3798E | PID $43 Absolute-Load-associated derived byte; engineering units unresolved |
| FFFF8494 | Shadow copy from A552-derived FFFF8496 at 0x20E34 | Physical domain unresolved |
| FFFF84B8 | ADC2 AN27 NTC curve/filter/rescale chain, then mirror copy | Temperature-derived; exact vehicle sensor identity remains unassigned |
| FFFF85A4 | No producer in the reviewed direct/transport neighborhoods; apparent 0x3605C writer is actually FFFF856C | Physical meaning unresolved; producer gap is scope-limited |
| FFFF85AC | Copied from FFFF85D4; FFFF85D4 = FFFF8596 >> 4 | Timer-derived; physical units unresolved |
| FFFF345E | Direct UWORD writer at 0x7002C; active pinned-ROM expression is max(U16[FFFF84E0], U16[FFFF98D8]) | Physical domain unresolved |
| FFFF98D8 | Snapshot from FFFF998E at 0x20F48; source has a FFFF2284 copy path and separate FFFF1908/FFFF190A clamp path | Internal UWORD state; physical domain unresolved |
| FFFF2284 | Direct UWORD writer at 0x6F866 after weighted curve blend, optional 0x10246 factor, scaling/clamp and selection; intermediate FFFF2286 is written at 0x6F7D0 | Internal weighted lookup/filter state; physical domain unresolved |
| FFFF28F8 | Direct UWORD writer at 0x6F696; value is max(0x8000, min(FFFF28FA, lookup 0x10A34 queried by FFFF9890 on axis 0x109B4)) | Internal lookup/scale state; input producers and physical meanings unresolved |
| FFFF9890 | Snapshot field from FFFF9946 through 0x20F48; used as the 0x10A34 query and as a conditional FFFF278C source | Internal UWORD state; FFFF9946 producer unresolved |
| FFFF278C | Two conditional writers: FFFF9890 if FFFF362F.bit3 and sub_228F0(0x5C)==0; otherwise ROM[0x956E] or zero by FFFF860B.bit3 | Internal selector state; physical domain unresolved |
| FFFF278A | Writer selects 0x03E8 when sub_228F0(0x5D)==0, otherwise ROM[0x956A] | Internal selector state; physical domain unresolved |

## FFFF345E and FFFF98D8 current source graph

The pinned ROM has ROM[0x8405] = 0x0C. The SH-2 TST #2,R0 at 0x6FFE4 sets T when bit 1 is clear; therefore the BT at 0x6FFE6 is taken into 0x70000. The active block reads UWORDs FFFF84E0 and FFFF98D8, selects the unsigned maximum and stores it at 0x7002C:

U16[FFFF345E] = max(U16[FFFF84E0], U16[FFFF98D8])

FFFF98D8 is not an independent direct-writer gap. sub_20DCE copies 0xB6 bytes from FFFF9916..FFFF99CB to FFFF9860..FFFF9915 at 0x20F48. At offset +0x78, that transfers UWORD FFFF998E to UWORD FFFF98D8.

FFFF998E has two documented conditional writer paths:
- At 0x6CA36, a gated branch copies UWORD FFFF2284 into FFFF998E.
- At 0x6CACA, a separate convergent output path writes the clamped sub_21AC0 result reached from the FFFF1908 or FFFF190A branches.

FFFF2284 now has a confirmed target-side writer at 0x6F866. It is formed by the loc_6F69E weighted curve/clamp cascade: FFFF28E6 weights the normal/Trustful curve pair, whose blend is written to FFFF2286 at 0x6F7D0; optional map 0x10246, FFFF28F8 scaling, a 0x320 bound and the FFFF9890/FFFF278A/FFFF278C selection path lead to the FFFF2284 store. FFFF28F8 itself is written at 0x6F696 in sub_6F5E8: it is the floor-bounded minimum of updated FFFF28FA and lookup 0x10A34 queried by UWORD FFFF9890 on axis 0x109B4, with a floor of 0x8000. The query load at 0x6F66A is `mov.w @(h'18,r6)` with R6=FFFF9860; the word displacement scales ×2, so the EA is FFFF9890. FFFF28FA is updated by adding or subtracting ROM UWORD[0x9684] according to FFFF1E07.bit4. The upstream meanings of those fields and the freshness/order relationship between both FFFF998E writers, the 0x20F48 snapshot and the FFFF345E reader remain unresolved. FFFF84E0 is a separate source branch: the 96-byte copy at 0x20EF0 transfers FFFF8540 to FFFF84E0; one direct zero-initialization of FFFF8540 is recorded at 0xC2318, without a global uniqueness claim.

Detailed source traces:
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFF345E_QUERY_SOURCE_PROVENANCE_V3.md
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFF98D8_QUERY_SOURCE_PROVENANCE_V2.md
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFF2284_2286_GBR_ADDRESS_CORRECTION_V1.md
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFF28F8_QUERY_SOURCE_PROVENANCE_V1.md
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFF278A_278C_QUERY_SOURCE_PROVENANCE_V1.md

## Other important distinctions

- FFFF85DA has an OBD PID 0x0C same-cell diagnostic association in WO65239. WO64841 separately establishes a timer-rate-derived table query and explicitly says no target-side RPM conversion factor is proven. Do not label every table using it as RPM-indexed.
- FFFF84B8 is derived through the AN27 NTC processing chain. Its arithmetic supports a temperature-derived coordinate; the direct same-cell OBD PID 0x05 ECT identity is rejected because that PID maps different source cells. Do not equate it automatically with a particular vehicle sensor.
- FFFF85A4 is not written by the often-cited 0x3605C site. That word displacement reaches FFFF856C; the FFFF85A4 producer remains unknown only in the reviewed scope.
- The FFFF345E source fields, FFFF98D8 snapshot, FFFF9890 and FFFF278A/278C remain raw internal state; no donor name, unit or conversion is transferred.

The TSV records each field's width, consumers, query use, producer/copy lineage, context, conversion status, source anchors and exact next boundary. No XML naming, physical units, or calibration semantics are promoted.

## Next recoverable work

1. Trace the source side of FFFF9890 through the 0x20F48 transfer; its source field is UWORD FFFF9946. Reuse the confirmed word-displacement arithmetic (0x18×2 = 0x30).
2. Trace the upstream producer of FFFF9946 only from an exact write/transfer site; do not repeat broad RAM indexing.
3. Keep the two conditional FFFF998E writer paths separate and determine whether either path executes before the 0x20F48 snapshot and later FFFF98D8 read.
4. Investigate sub_228F0(0x5C/0x5D) only to a bounded caller-visible contract, without assigning its internal physical meaning.
5. Keep the FFFF84E0 / FFFF8540 path separate from the FFFF998E snapshot branch, and retain physical domains as unresolved until target-side producer arithmetic supports a conversion.
