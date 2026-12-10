# WO90232 Axis / Query Dependency Checkpoint V1

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90232.md — IN_PROGRESS  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst; SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Working definition baseline:** EL19A_SH7058_tunable_v16.xml; blob 5a6da00a23d96820f6fed34569925f075b8dcf15  
**Reader-source baseline:** EL19A_SH7058_tunable_v16_reader_source.json; blob e4f0c28933aedbc7805ee0f6f8cf060fcb9aa1cd

## 1. Checkpoint purpose and discovery method

This checkpoint records the first consumer/query-side pass for WO90232. It does not claim that all 35 originally estimated non-constant 3D maps, all 2D curves, or all SH-2 lookup calls have been closed. The scope of this pass is the named map and curve families, plus additional tables exposed by their shared query producers.

Discovery used the pinned annotated SH-2 listing, starting at actual callers and their call arguments. The reusable helper contracts were checked in the target listing, not inferred from table geometry or donor names. The axis crosswalk V3 was used for reconciliation only:
- EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V3.tsv, blob 39b39c3479a7c0cfac2449f687081e95ffa3332b, 181 rows.
- EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v3.tsv, blob 21a1b9e63aec271b5dd385d561600b8a960ea175.
- EVIDENCE/EL19A_AXIS_COMPLETION/map_query_ram_producer_crosswalk_v1.tsv, which records the specific FFFF85A4 and FFFF8494 producer caveats.
- WO70078 / WO70079 / WO90144 results were reused; no table or axis inventory was treated as a complete consumer universe.

## 2. Reader contracts verified from target code

The relevant SH7058 3D helpers normalize the map orientation as X = R6 / column and Y = R5 / row. The target helper entry points show these specific query contracts:

| Helper | Geometry | First query | Second query | Axis search |
|---|---|---|---|---|
| sub_22C38 | 8x8 UBYTE | R7 / UWORD to first axis via sub_2344C | stack UBYTE to second axis via sub_233CC | first axis breakpoints multiplied by 4; second raw |
| sub_22C78 | 16x16 UBYTE | R7 / UWORD to first axis via sub_2344C | stack UBYTE to second axis via sub_233CC | first axis breakpoints multiplied by 4; second raw |
| sub_22B44 | 4x4 UBYTE | R7 / UBYTE to first axis via sub_233CC | stack UBYTE to second axis via sub_233CC | both raw |
| sub_22C00 | 8x8 UBYTE | R7 / UBYTE to first axis via sub_233CC | stack UBYTE to second axis via sub_233CC | both raw |
| sub_22DA8 | 16x16 UBYTE | R7 / UBYTE to first axis via sub_233CC | stack UBYTE to second axis via sub_233CC | both raw; separate 0x80 handling in the helper tail |
| sub_22E10 | 16-point UBYTE curve | caller query byte | fixed/static grid supplied by helper | dynamic query against the fixed 0,16,...,240 grid in the paths below |

The helper contracts remain caller-specific. In particular, sub_22C38 and sub_22C78 are not interchangeable with sub_22C00; the ×4 axis multiplier belongs only to the sub_2344C side of those callers. Do not transfer that multiplier to a different map dimension or to the query.

## 3. Target-side map findings

### 3.1 0x0A342 — RPM Y is supported; X remains raw

Caller 0x37BF8 invokes sub_22C38. The caller sets the row/Y axis pointer to 0x0DFF2 in R5 and the column/X pointer to 0x0DFFA in R6. Immediately before the call:
- U16[FFFF85DA] is loaded from FFFF85C4 + 0x16 and passed in R7 for the R5 / Y axis lookup.
- U8[FFFF857A] is obtained from FFFF8534 + 0x46, stored as the stack query for the R6 / X axis lookup.
- The first lookup uses sub_2344C, so the 0x0DFF2 stored breakpoints are multiplied by four while the query is not.
- U16[FFFF85DA] has the established OBD PID 0x0C domain of 12.5 RPM/LSB. This supports the existing V16 Y-axis display of the 0x0DFF2 vector at x50 RPM. The X query U8[FFFF857A] remains raw; its upstream physical domain is not established in this pass.

The V16 X/Y orientation is correct. Do not swap these axes or describe X as RPM.

### 3.2 0x0A452 — the inherited idle-ignition name is contradicted

Caller 0xAEE4C invokes sub_22C00 from sub_AEE10:
- First/Y axis pointer R5 = 0x0F576; first/Y query R7 = U8[FFFF84BA], read from FFFF84B4 + 6.
- Second/X axis pointer R6 = 0x0F57E; second/X stack query = U8[FFFF85A4].
- Both axis searches are raw one-byte comparisons (×1). The stored vectors are 0x0F576 = 20,24,32,40,56,72,88,112 and 0x0F57E = 65,80,100,120,130,140,150,155.
- WO65290 establishes that the 0x0A452 result stages at FFFF130B and feeds generic multi-curve arithmetic through FFFF16FC / FFFF16DC / FFFF16F0 / FFFF1700. The bounded call/consumer review did not establish idle-state, crank-state, battery-voltage, RPM, spark-angle or coil-output semantics.
- FFFF84BA is NTC-derived / temperature-like, but its exact conversion is not interchangeable with FFFF84B8. FFFF85A4 has fixed-255 writer evidence and unresolved alternate-writer/freshness precedence.

Therefore “Idle Ignition Advance Map” is too strong. The next definition should use a [P] generic 8x8 control-surface title and retain raw axes unless new target evidence resolves the exact physical query conversions. This is a semantic correction; no ignition function is inferred.

### 3.3 0x0A552 — RPM Y and raw X

Caller 0x29194 invokes sub_22C78 (a second call exists at 0x37CD0):
- First/Y axis pointer R5 = 0x0E291; query R7 = U16[FFFF85DA].
- Second/X axis pointer R6 = 0x0E339; query stack byte = U8[FFFF857A].
- sub_2344C multiplies the Y breakpoints by four. With the established 12.5 RPM/LSB UWORD query, V16's x50 RPM Y display is consistent.
- X remains a raw query domain. The lookup's functional role and the physical meaning of FFFF857A are not independently established by this axis pass.

Reuse the current V16 Y axis. Do not infer a physical X unit or convert the X breakpoint vector from morphology alone.

### 3.4 0x0A652 and 0x0AC12 — shared 4x4 axes and query domains

Both tables use sub_22B44 with:
- Y / first axis pointer 0x0E2A1 and X / second axis pointer 0x0E0A2.
- Y / first query U8[FFFF85A4], which has bounded fixed-0xFF producer evidence through FFFF85CC and the sub_20DCE snapshot copy. Alternate writers and freshness precedence remain open; it is not an RPM axis.
- X / second query derives from U8[FFFF849A] and is doubled (with a caller-state cap). The V16 X presentation of the 0x0E0A2 vector at x0.390625% is consistent with the target's doubled byte query and the existing PID-0x43-associated Load display evidence. Keep its [P] provenance where applicable; do not treat FFFF8494 as a generic Load alias.
- 0x0A652 call PC is 0x4DB7C; 0x0AC12 call PC is 0x4B60E.

The axes are shared and the current V16 orientation is correct. Neither table has a defensible physical Y domain from this evidence.

### 3.5 Transient lookup family 0x0AC62 / 0x0ACA2 / 0x0ACE2 / 0x0AD22 — corrected runtime-axis interpretation

The initial V1 wording incorrectly treated the literal helper offsets 0x0F226 and 0x0F22E as ROM-resident breakpoint vectors and over-specified some caller-stack query provenance. That interpretation is superseded by the target-side WO90065 evidence and the completed WO90227 closeout. The four maps are dynamic-axis lookups.

Authoritative prior trace:
- EVIDENCE/EL19A_FUELING_AXES/EL19A_fueling_transient_axes_evidence_v1.md (WO90065; blob 4cf02d063d932a8b73e4efeafd621cd2e36a2f4d).
- EVIDENCE/EL19A_WO90227_FUEL_TRANSIENT_INJECTOR_RECONCILIATION_V1.md (WO90227; blob 8f461fff759fc4decc0255e3f8ad37ef9edadbba).

Target calls and common path:
- 0x0AC62 at 0x96300 and 0x0ACE2 at 0x9632E in sub_962B8.
- 0x0ACA2 at 0xAC4CE and 0x0AD22 at 0xAC4FC in sub_AC488.
- All four invoke sub_22C00, whose X/R6 and Y/R5 axes are both searched by raw sub_233CC. Do not assign a physical temperature or other unit from the Juke mMTEX1 shape correspondence; that remains donor-only.

Axes:
- Y breakpoint vector is dynamically supplied from RAM base FFFF83FA, associated with the reader label/offset 0x0F226.
- X breakpoint vector is dynamically supplied from RAM base FFFFA074, associated with the reader label/offset 0x0F22E.
- These are runtime RAM axis vectors, not ROM-resident arrays at 0x0F226/0x0F22E. The literal code references/labels are not themselves evidence of ROM calibration breakpoints. Their producer/value-population chains remain a separate dependency to resolve.
- No physical units or raw breakpoint sequences are claimed in this checkpoint because the values are runtime RAM vectors.

First query and result staging:
- All four callsites load the first query byte from FFFF859C+8 (numerically FFFF85A4) before the call. This is a shared query across all four surfaces. The fixed-0xFF writer evidence for FFFF85A4 remains a candidate, but alternate writers, freshness and runtime precedence are not completely resolved; do not treat it as globally constant.
- AC62/ACE2 results are staged at FFFF2150+0x920.
- ACA2/AD22 results are staged at FFFF2150+0x921.
- These are internal result staging cells. The completed WO90227 review did not establish a fuel-quantity, target-AFR, injector-pulsewidth or physical actuator endpoint.

Caller-specific second query:
- sub_962B8 (AC62/ACE2) constructs a second byte query on the stack from UWORD FFFF84A0 at PC 0x962D8, followed by sign/byte extraction operations (0x962DA–0x962F6). The exact physical domain of that derived query is unresolved.
- sub_AC488 (ACA2/AD22) reads UWORD FFFF8494 at 0xAC4A6 and performs separate sign/byte extraction operations (0xAC4A8–0xAC4C4 / 0xAC4D6–0xAC4F2) to prepare the caller-stack query. FFFF8494 is a periodic shadow of the A552-derived FFFF8496 state; it has no established physical unit. Preserve this query as caller-specific and raw.
- A separate alternate branch in sub_AC488 (when the FFFF1C70 gate diverts execution) bypasses the map lookups and calls sub_22EFC using a FFFF84BA-derived input. Do not conflate that branch with the four map lookups.

Thus the four maps share the same runtime breakpoint vectors and first query input, but they have two distinct caller contexts for the second query and separate output staging slots. Do not substitute ROM axis values, transfer one second-query source to the other caller, or assign donor temperature units. Keep all four raw/provisional and retain separate addresses.
### 3.6 Knock Slice maps 0x0B012 / 0x0B112 / 0x0B212

The actual target selection path is at 0x77C90–0x77CE2:
- B212 is looked up at 0x77CAA and its numeric UBYTE result is stored at FFFF2870.
- A selector at GBR+0xFC bit 1 chooses B012 (call 0x77CC8) or B112 (call 0x77CE2); those alternatives write the selected numeric result to FFFF2871.
- All three use sub_22DA8. Y / R5 axis = 0x0E0BE with raw bytes 8,16,20,24,32,40,48,56,64,72,80,88,96,104,112,120; X / R6 axis = 0x0E0E2 with raw bytes 16,20,24,28,32,40,48,56,64,72,80,88,96,104,112,120.
- Y / first query R7 = U8[FFFF85A4], with fixed-0xFF writer evidence and unresolved alternate/freshness paths.
- X / second stack query = the high byte of UWORD[FFFF8494]. FFFF8494 is a shadow copy of FFFF8496 from sub_20DCE, refreshed on the periodic INT_TRAPA62 tick. FFFF8496 is A552-derived runtime state; its physical unit/meaning is not established. The query is raw high-byte coordinate, not proven Load.
- The result at FFFF2870 is subsequently used numerically (coefficient read at ROM 0x8880, multiply, sub_223FC, saturation / centering). It is not proven to be a Boolean bit or physical knock retard. The current consumer trace does not establish spark-angle or actuator units.

This corrects the earlier loose “Load / RPM” descriptions. Both dimensions remain raw query domains. The selector and the shared result slot are now explicit.

## 4. ECT-indexed one-dimensional curves

The following calls directly use U8[FFFF84B8] as the query input to sub_22E10 and the fixed 16-point grid 0,16,...,240:
- 0x0ED64 at 0x4893A.
- 0x0EDA0 at 0x48948.
- 0x0F01C at 0x48E60.
- 0x0EE68 at 0x48E70.
- 0x0F10E at 0x85B2E (under FFFF3614 / FFFF3615 state gates).

FFFF84B8 is the established AN27 NTC-derived temperature image. V16 already displays the common ECT conversion used by ED64 / EE68 / F01C as x*0.625−40 °C. EDA0 and F10E still have Raw_UWORD static grids in V16, but their actual query byte is the same FFFF84B8 input. Therefore the same ECT axis-domain mapping is supported for those two curves, independently of their cell semantics:
- 0x0ED64 / 0x0EDA0 are strict/soft coolant plausibility thresholds. Their output contributes to a verdict/status path, not fuel/injector/spark.
- 0x0EE68 / 0x0F01C / 0x0F10E are conditional internal curves; their output is staged and combined with state, and no physical fuel/injector/spark endpoint is inferred here.
- 0x0F406 is the 32-point NTC linearization curve itself and must not be confused with these 16-point ECT-indexed output curves.
- 0x10FEA already has the V16 AN27-derived UWORD / <<8 axis presentation; reuse its existing evidence.

The ECT query domain is established. The axis presentation's inverse conversion requires a separate formula audit before changing the XML: V16's existing 8-bit axis declaration uses forward expression x*0.625−40 with to_byte x*1.6+64, which is not the algebraic inverse of that forward expression. Do not propagate that inconsistency to new axes. Use the mathematically inverse conversion (temperature + 40) * 1.6 if the current exporter/RomRaider scaling contract permits it; record and test the correction before publishing a successor.

## 5. Shared dependency discoveries outside the initial source list

The V3 axis/query crosswalk confirms:
- U8[FFFF85A4] is shared across 0x0A0E2, 0x0ADF2, 0x0AFF2, 0x0AF72, and the three Knock Slice maps. This is a fixed-0xFF candidate with no physical RPM or Load identity. Do not omit zero/identical surfaces simply because they do not differ in a variant matrix.
- UWORD[FFFF8494] is shared by 0x0ADF2, 0x0AF72, the Knock Slice maps, 0x0B756, 0x0B956 and 0x0B7D6. Its +0 value is a periodic shadow of FFFF8496; A552-derived state is the upstream source, but physical meaning remains unresolved.
- U16[FFFF85B2] is reused by the ignition family, 0x0AB22, 0x0B756, 0x0B956 and 0x0B7D6. Its source is the FFFF85DA RPM snapshot. The reader-specific multiplier remains caller-specific.
- U8[FFFF84B8] is shared by these ECT curves and other maps such as 0x0A412 / 0x0A8A2. The AN27 source evidence should be reused, but query role and output semantics remain per-caller.

These additional shared consumers are not automatically fully resolved by this checkpoint. They are recorded to prevent the initial candidate list becoming a false completeness boundary.

## 6. Current disposition and next actions

**Resolved or reconciled in this checkpoint:**
- 0x0A342, 0x0A552, 0x0A652, 0x0AC12 axis orientations and query operands; their existing V16 physical/raw treatments are consistent where noted.
- 0x0A452 axes/query operands and generic scheduler role; the “Idle Ignition Advance” identity is unsupported.
- Four transient 8x8 callsites and their shared axis vectors; different X-query sources preserved.
- Knock Slice selector topology, shared raw axes and both query inputs; previous Load/RPM implication rejected.
- ECT query input / fixed grid for EDA0 and F10E matches already-established ECT domain used by ED64/EE68/F01C.

**Still open:**
1. Trace the actual producer/physical domain of U8[FFFF857A] for A342/A552 and other consumers.
2. Identify whether FFFF84BA has a conversion equivalent to FFFF84B8; until then retain A452 query/axes raw.
3. Resolve alternate writers and runtime freshness/precedence for FFFF85A4; retain the fixed-255 candidate qualification.
4. Trace the full source/meaning of U16[FFFF84A0] and U16[FFFF8494] beyond the observed intermediate/periodic shadow chain; do not attach physical labels.
5. Continue the broader lookup-callsite inventory and any consumers outside the rows in the accompanying matrix.
6. Audit the 8-bit ECT axis forward/inverse conversion and make an additive V17 XML/manifest update only after the formula contract and tests are verified.

**Coverage statement:** This checkpoint resolves the named callsite families and the shared dependencies described above. It is not a full enumeration of every sub_22xxx / sub_23xxx call, all 35 originally estimated non-constant maps, or the entire deferred 1D cohort. No global consumer-completeness claim is made. WO90232 remains IN_PROGRESS.


## Correction V2 — transient map runtime axes and caller query lineage (2026-12-08)

This correction supersedes the V1 section 3.5 and its four transient-map rows in the original domain/callsite matrices. V1 incorrectly described 0x0F226 / 0x0F22E as ROM-resident axes and overgeneralized the second-query source. The authoritative WO90065 evidence EVIDENCE/EL19A_FUELING_AXES/EL19A_fueling_transient_axes_evidence_v1.md and WO90227 final report establish:
- runtime Y axis at FFFF83FA (reader label/offset 0x0F226);
- runtime X axis at FFFFA074 (reader label/offset 0x0F22E);
- common first query U8[FFFF859C+8] (numeric FFFF85A4);
- caller-specific second-query byte prepared on the stack;
- AC62/ACE2 result staging FFFF2150+0x920; ACA2/AD22 staging FFFF2150+0x921.

The corrected callsite matrix also records the actual operand preparation in each caller: AC62/ACE2 start from UWORD FFFF84A0 and ACA2/AD22 start from UWORD FFFF8494, then perform signed/byte extraction. The physical unit of either second query remains unresolved. This does not establish target temperature, fuel quantity, AFR or injector pulsewidth semantics. The Juke mMTEX1 Celsius correspondence remains donor-hypothesis-only.

This is an explicit correction, not a silent replacement. The V1 evidence blobs remain in Git history. No XML was changed by this correction.


## Correction V3 — target writer for the FFFF857A query (2026-12-08)

This addendum supersedes the V1 “producer/physical domain not established” wording for the source lineage only. It does not assign an engineering unit.

The earlier 0x60-byte block-copy direction is now confirmed as FFFF8534 (R2 source) -> FFFF84D4 (R1 destination). FFFF851A (= FFFF84D4+0x46) is therefore a mirrored destination byte, not the writer of FFFF857A. This is explicit correction of the earlier tentative interpretation.

The actual target writer is sub_3723C@0x3723C:
- GBR=FFFF8534 at 0x37246–0x37248.
- previous U8[GBR+0x46] = FFFF857A is read at 0x3724C and saved at 0x37254.
- query intermediate uses U16 FFFF1860 and U16[GBR+0x12] = FFFF8546; the first product is shifted right 9. A conditional second product uses U16 FFFF1054+0x68 and the same U16 FFFF8546; the sum is U16-bounded.
- if the combined value is >=0x3C00, R4=ROM 0x10A84 and R5=value−0x3C00; otherwise R4=ROM 0x10AA4 (=0x10A84+0x20) and R5=value<<2.
- sub_22E7C@0x22E7C guards queries >=0xF000 with the fallback U16 at table+0x1E; valid queries enter the table interpolation path through sub_231C8.
- the returned UWORD's high byte is stored to FFFF857A at 0x372B2; new byte minus saved prior byte is stored at U16 FFFF8548 (GBR+0x14) at 0x372BA.

The producer sequence at loc_3719C calls sub_371B2, sub_371DC, sub_3720E and sub_3723C in that order:
- sub_371B2 seeds U16 FFFF1860 from U8 ROM[0x8F67] × U16 FFFF85DA (the established RPM snapshot), capped to U16.
- sub_371DC transforms a nonzero FFFF1860 through sub_21BE4 with fixed dword 0x00DC1D00 into U16 FFFF855A; zero takes the invalid path.
- sub_3720E then conditionally overwrites FFFF1860 with either U16 FFFF993E (FFFF9916+0x28) or U16 ROM[0x9362], selected by U8[FFFF3616+6].bit1 and ROM[0x8CC4].bit6.
Therefore RPM is an upstream seed for one branch/intermediate, not enough to call FFFF857A “RPM”. The value consumed by sub_3723C is post-selector and also depends on FFFF8546 and optional FFFF1054+0x68, followed by a branch-selected lookup curve. The query's physical domain remains unresolved.

The static table at ROM 0x217E8 contains pointer loc_3719C. This supports registration through a routine-pointer table; scheduler cadence/conditions were not traced.

Durable detail: EVIDENCE/EL19A_WO90232_FFFF857A_PRODUCER_TRACE_V3.md (blob 0873d9c863e3303612eb49defe6252cecdd6e0d9) and EVIDENCE/EL19A_WO90232_FFFF857A_QUERY_MATRIX_V3.tsv (blob 786aeaa6ad4540948d353a3fb8327d009e79dfb0).

Disposition remains RAW_QUERY for the X axes of 0x0A342 and 0x0A552. Do not relabel them RPM, Load, airflow, pressure, temperature or throttle based on the RPM seed or curve shape.

## Correction V4 — ROM transient axes, A452 query direction, and FFFF85A4 RPM bucket (2026-12-10)

This correction supersedes the V1/V2 transient-axis passages above and the V1 A452 query-to-axis assignment. It also reconciles the V20 x50 presentation of FFFF85A4 against the later bounded writer trace and the target's Mode 01 PID 0x0C encoding. The pinned ROM and annotated listing identities are unchanged.

### 1. Four transient maps: ROM axes, not runtime vectors

At the four actual sub_22C00 callsites, the target passes the same two literal ROM pointers:

| Map | Call PC | Y / R5 | X / R6 | First-query byte |
|---|---:|---:|---:|---|
| 0x0AC62 | 0x96300 | 0x0F226 | 0x0F22E | U8[FFFF85A4] |
| 0x0ACE2 | 0x9632E | 0x0F226 | 0x0F22E | U8[FFFF85A4] |
| 0x0ACA2 | 0xAC4CE | 0x0F226 | 0x0F22E | U8[FFFF85A4] |
| 0x0AD22 | 0xAC4FC | 0x0F226 | 0x0F22E | U8[FFFF85A4] |

ROM bytes at 0x0F226 (Y) are 0E 18 20 2A 35 3F 4A 54. ROM bytes at 0x0F22E (X) are 18 24 2E 38 46 58 68 78. The pointers are loaded from the ROM literals referenced by off_964C0/off_AC68C and passed to sub_22C00. R5 is the row/Y axis; R6 is the column/X axis. FFFF83FA is a separate three-byte state/counter area (offsets +0,+1,+2 observed in sub_2B268/sub_2EF6C); it is not the transient breakpoint vector. FFFFA074 is not passed as the transient X pointer either.

All four first queries are U8[FFFF859C+8] = U8[FFFF85A4], and this is the Y/R5 query against 0x0F226. The X/R6 query is a caller-stack byte derived from U16[FFFF8494], with caller-specific extraction. In sub_962B8, the effective read at 0x962D8 is FFFF8494 because GBR=FFFF8494 and the displacement expression resolves to zero; it is not FFFF84A0. In sub_AC488, the word read is at 0xAC4A6 from FFFF8494 before the caller-specific stack preparation. The physical X domain remains raw/unresolved. Output staging remains FFFF2150+0x920 for AC62/ACE2 and FFFF2150+0x921 for ACA2/AD22. No fuel quantity, AFR target, injector pulsewidth, or physical actuator endpoint is proved.

### 2. 0x0A452: corrected query-to-X/Y assignment and bounded AN27 source

At 0xAEE4C / sub_22C00, R5=Y=0x0F576 receives U8[FFFF85A4]. R6=X=0x0F57E receives the stack byte read from U8[FFFF84B4+6] = U8[FFFF84BA] at 0xAEE34. Therefore the V1 query assignment is reversed: FFFF85A4 belongs to Y, and FFFF84BA belongs to X.

WO90248 traces FFFF84BA as byte +6 in the seven-byte FFFF84BB..FFFF84C1 -> FFFF84B4..FFFF84BA snapshot. Its source FFFF84C1 is generated by ADC channel 0x1B / AN27, linearized through ROM curve 0x0F406, then filtered/held/failsafe-managed. FFFF84B8 is a different sibling and its rescale is not transferable. The temperature presentation is raw-minus-50 Celsius from the 0x0F406 path; physical ECT-versus-IAT sensor wiring remains unresolved. The table result continues into the generic multi-curve scheduler. No idle-ignition, spark-angle, coil, or actuator identity is established; Z cells and generic [P] title/category remain.

### 3. FFFF85A4: direct writer-to-PID arithmetic gives a 400-RPM floor bucket

WO90260's final-writer trace identifies the following path in loc_3470C:
- GBR is FFFF8594. The source U16[FFFF8596] is shifted right three and stored to U16[FFFF85DA] in the delay slot at 0x3477A (the BSR delay slot executes before sub_34680).
- The same value is staged at U16[FFFF85CE]. At 0x34780..0x34794 it is shifted right five, compared with 0xFF and saturated; the BSR delay slot at 0x34798 stores U8[FFFF85CC] = min(U16[FFFF85CE]>>5,255). This is not a constant 0xFF and not sub_3459C's return.
- sub_20DCE/sub_21FFC copies 0x28 bytes from FFFF85C4 to FFFF859C; source +8 FFFF85CC therefore becomes destination +8 FFFF85A4.

The PID 0x0C handler at 0xB905E..0xB9096 reads U16[FFFF85DA], multiplies it by 50 and emits the resulting two-byte value. SAE RPM = (A*256+B)/4, so RPM = 12.5 * U16[FFFF85DA] on the unsaturated PID response path. Combining the two target paths gives:

**U8[FFFF85A4] = min(U16[FFFF85DA] >> 5, 255) = min(floor(RPM / 400), 255).**

Accordingly, the V20 x50 display attached to direct U8[FFFF85A4] queries is superseded by a 400-RPM floor-bin display (V21 Axis_RPM_x400_P). This applies to the 23 direct query axes represented in the V20 definition: 0x0A0E2, 0x0A452, 0x0A652, 0x0AB62, 0x0AB72, 0x0AC12, 0x0AC62, 0x0ACA2, 0x0ACE2, 0x0AD22, 0x0ADF2, 0x0AF72, 0x0AFF2, 0x0B012, 0x0B112, 0x0B212, 0x0F16E, 0x0F176, 0x0F17E, 0x0F18E, 0x0F196, 0x0F19E, and 0x0F4C2. The six 0x0F16E-family objects remain flat 0x4D constants/quarantined; this axis correction does not make them tunable surfaces.

The related 0x0ECEE query is not a direct 85A4 axis. Its code computes q=min(max(U8[FFFF85A4]-8,0)<<1,255). With the 400-RPM bucket relation, the static q grid 0,16,...,240 maps as RPM=3200+200*q; V21 corrects that static Y-axis conversion separately.

### 4. Evidence boundary and V21 definition delta

The 400-RPM calculation is proven for the traced loc_3470C -> FFFF85CC -> periodic mirror path and cross-checked against the target PID 0x0C encoder. It is not a global single-writer/freshness claim. WO90260's bounded scan did not globally exclude computed-pointer/callback/alternate-base writers; sub_20DCE is a periodic snapshot and need not be simultaneous with the live source word. PID 0x0C also saturates its 16-bit encoded response at the limit checked by its target handler. The physical query scale is therefore documented as a known-path floor bucket with these limitations, not as an unconditional continuously fresh value.

V21 is an additive derivative of validated V20: 362 roots, 372 child axes and 734 inline scalings remain unchanged. It updates 24 existing root/axis definitions: 23 direct 85A4 axis displays to RPM x400 and the 0x0ECEE transformed static grid to RPM=3200+200*q. The four transient X axes are restored to raw caller-stack query labels; their Y axes carry the 85A4 RPM display. 0x0A452's X label no longer asserts ECT wiring. No Z scaling, calibration payload byte, map geometry, storage extent or functional map identity changes. V20 and all earlier baselines remain immutable.

The V21 XML, reader source and manifests are pending the pinned-ROM CI audit, exporter regression and registry validation. This correction is limited to the current V20 definition inventory and the parent-listed query dependencies; it does not close the broader consumer census or the Population A/B dependency join.

## Correction V5 — V21 CI validation result (2026-12-10)

The pending-validation statement in Correction V4 is superseded. V21 passed the repository's pinned-ROM workflow run 48651610957 (head a086645c8f7475af80196bc43ba0a23c004b8543):

- V21 XML SHA-256: 53758f390e29444efced5058fc6d00f506350d3433424d809e21aa3882100e47; Git blob a1ca96459a5a917c4e37c00214011d9ffdba3e0f.
- XML audit: valid=True; error_count=0; swapped=0; unresolved=0; duplicate_axis_name=0; 362 tables; 372 axes; unavailable=0.
- Orientation: 140 consistent and 222 unverified (static-grid/no-storage cases); 193 decoded monotonic axes; 163 diagnostics/warnings.
- RomRaider XML exporter regression: 27/27 PASS.
- Work-order registry: PASS.
- Audit artifact: el19a-v21-xml-audit, artifact ID 16457818871.

The first V21 attempt exposed an XML syntax issue: the left-shift operator in the 0x0ECEE child label/description had been emitted literally. V21's XML text now escapes that operator as &lt;&lt;; the corrected XML was fetched back, re-audited, and passed. The 0 errors and valid=True above refer only to the corrected V21 blob a1ca96459a5a917c4e37c00214011d9ffdba3e0f.

V21 is now CI-validated. This does not close WO90232's wider consumer census, unresolved query inputs, remaining Population A sinks, or the 158-axis Population B/bidirectional A/B acceptance boundary.
