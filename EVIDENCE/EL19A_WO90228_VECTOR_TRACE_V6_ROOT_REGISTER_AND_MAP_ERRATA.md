# WO90228 V6 — 43-root register, target-call corrections and map-output follow-through

**Date:** 2026-12-07  
**Work order:** WO90228 — remains `IN_PROGRESS` (P0)  
**Target:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Baseline:** V10/V7 129-root cohort manifest `EVIDENCE/EL19A_WO90228_129_TABLE_COHORT_V1.tsv`; 43 `DATA_CURVE_16PT` roots.

## 1. Scope and accounting

This checkpoint adds a target-LST pass over exact callsites, corrects an address/query attribution in V5, joins existing completed evidence for every member of the cohort where available, and extends the two open map-output paths. It does not repeat WO90222's 97-row scalar disposition, the 129-root structural census, or work already closed by another assignment.

The pinned semantic-context export records **52 lookup-call observations across 42 of the 43 data-vector roots**. That export is a navigation index, not the complete target reader census. In particular:
- `0x0EDA0` is not represented in those 52 rows, but FND-000018 directly verifies the second target call at `0x048948` (the `0x0ED64` call is `0x04893A`).
- `0x0DE6E` has an additional target helper call at `0x05AB5A` recorded by REC-000039 in addition to the `0x05B26A` call represented in the semantic export.
- The 52-row export must therefore not be used to infer no-reader results for any address missing from it.

The additive per-address status register is `EVIDENCE/EL19A_WO90228_VECTOR_TRACE_V6_43_ROOT_REGISTER.tsv`. It preserves the 43-root denominator and marks unresolved first-consumer, source-producer or physical-domain work explicitly. It is a checkpoint register, not a closure statement.

## 2. V5 erratum — 0x0E424 query source corrected

V5's per-root disposition said `0x0E424` was queried by `U16[FFFF8494] >> 7`. That statement was wrong and is superseded here.

The exact target sequence in `sub_449C2` is:

- `0x0449D0–0x0449E8`: read `U16[FFFF8494]`, shift right seven, cap to UBYTE, and call `sub_22DF8` with base `0x0E434`; result is stored at `FFFF105E`.
- `0x0449FA`: read `U8[FFFF85A9]`; `0x0449FC` loads table `0x0E424`; `0x044A00` calls `sub_22E10`; result is stored at `FFFF105D` at `0x044A08`.
- `0x044A0A–0x044A0E`: read `U8[FFFF84B8]` (the AN27 NTC coolant-temperature image used by the ECT findings) and call `sub_22E10` with the incremented pointer `0x0E43C`; result is stored at `FFFF105F`.

The three outputs are multiplied with the separate byte at `FFFF105C` and a coefficient in the `FFFF1D99` block; the bounded product is published at `FFFF1C78`. Therefore `FFFF8494 >> 7` belongs to the `0x0E434` axis-search path, **not** the `0x0E424` query. The actual `0x0E424` query source is `FFFF85A9`, whose physical domain remains unresolved (WO65736 found no static writer in its bounded addressing-form scan). `FFFF8494` itself has no static producer and remains a read-only query block with unresolved physical identity (WO65164).

**Disposition:** keep `0x0E424` raw/provisional; no RPM/VSS identity or conversion. Correct this attribution anywhere V5 is reused.

## 3. New target-listing follow-through

### 3.1 0x0EA2C — confirmed ECT query, composite internal result

In `sub_4DC32`, call `0x04DC52` uses table `0x0EA2C` through `sub_22E10`. The caller first tests `FFFF99F0.bit6`; on the active path, its query is `U8[FFFF84B8]`, the shared AN27 NTC ECT image. The returned byte is staged at `FFFF1366`.

That byte is subsequently combined with the separate `0x0E63C` lookup result at `FFFFB648` and a `0x0F2B2` lookup result at `FFFF15C5`. The multiply / fixed-point correction sequence uses `sub_223FE`, adds a prior UWORD at `FFFF1656), saturates, and stores the bounded result at `FFFF12F0`. An alternate `FFFF99F0.bit6` branch uses a different state/constant path.

This establishes the input domain as coolant-temperature-keyed and the table as one term in an internal composite calculation. The physical meaning of the Y values and the downstream physical endpoint of `FFFF12F0` remain open. No RPM/VSS input or engine-cut actuator is present in this bounded path.

### 3.2 0x0EE08 / 0x0EE28 — conditional pair, composite local query

The target LST shows a family of `sub_22E10` calls in `sub_3BC70` at `0x03BEAC`, `0x03BEB8`, `0x03BEC6` and `0x03BED6`. Their query is a caller-computed UBYTE in R5, capped to the helper's 0..240 / 16-point grid. The local calculation draws on `U8[FFFF8490]`, `U8[FFFF1C71]`, state/mode gates, and prior arithmetic/lookup results. Outputs are initially kept in stack locals and enter further correction arithmetic; the complete physical source for the composite query and terminal function are not established.

A separate call in `sub_3F390` at `0x03F3C8` uses a conditional pointer: `0x0EE08` is the default; `FFFF85FF` bit `0x40` selects `0x0EE28`. Its query is `min(255, 2 × U8[FFFF1C71])`. The result is doubled and stored at `FFFF1420`. This is a state-selected software correction output; neither `FFFF1C71` nor the composite `sub_3BC70` index has a proven RPM/VSS conversion.

The companion `0x0ED8C` call in `sub_3BC70` is separately closed as all-zero: it contributes zero, so it does not supply the `0xEE08/0xEE28` query or an active limiter term. Do not propagate a physical meaning across these adjacent roots.

### 3.3 0x0F33E — two ECT-keyed calls

The LST confirms calls at `0x04F8C8` (`sub_4F8BA`) and `0x04FBE0` (`sub_4FBCC`). Both pass `U8[FFFF84B8]` to `sub_22E10`; the second path multiplies the result with a separate UWORD at `FFFF134E), scales it, and caps the result before later state/correction handling. This is an ECT-keyed lookup, not an RPM/VSS query. The first consequential external consumer and physical function remain open; legacy donor names are not adopted.

## 4. Reused completed evidence — no-repeat dispositions

The following address-level results are reused, not re-investigated:

- `0x0DE6E`: reciprocal data/axis relationship with `0x0E2ED`; target calls are recorded at `0x05AB5A` and `0x05B240` (REC-000039 corrected the earlier call-PC reference). Keep linked and semantically unresolved.
- `0x0E678/0x0E688`: runtime helper query is `min(U16[FFFF85AE] >> 1, 0xFF)`; `FFFF85AE` is on a timer-capture-derived chain. User-finalized 0–6000 RPM screenshot axes are a UI/display exception only; no runtime timer-to-RPM conversion is established. Keep the existing display exception but do not use it as target runtime proof.
- `0x0E800`: `U8[FFFF860B]` / PID 0x43 absolute-load query; not RPM.
- `0x0E904`: explicit UWORD ROM axis at `0x0FA62`, dynamic stack-derived query and dynamic result destination; physical axis/query units unknown (FND-000005).
- `0x0E914`: direct ROM-axis search in its reader family; preserve raw axis/query units (FND-000008).
- `0x0E974`: three target calls. WO90141 remains `IN_PROGRESS`; its V2 correction is reused and its terminal-consumer work is left to that active assignment.
- `0x0E9FC`: `U8[FFFF85A9]` query; physical input and first result consumer remain unresolved.
- `0x0EB30`: the surviving direct engine-speed vector path in this 43-root population: query uses PID 0x0C `U16[FFFF85B2]), with caller transform and load/status gates. Its result feeds accumulator/threshold/feedback and `FFFF1DC0.bit4` / `FFFF105C) state; no engine rev-cut endpoint is established.
- `0x0ECEE`: query `U8[FFFF85A4]`; fixed-255 producer evidence applies only to separately bounded paths; callback/alternate-writer/snapshot boundary remains open.
- `0x0ED64/0x0EDA0`: shared ECT query `U8[FFFF84B8]); one-sided plausibility thresholds compare against `FFFF85A9` and publish verdict/status bit `FFFF34D2.bit6), not a cut command (FND-000018 / REC-000022).
- `0x0ED8C) and `0x0EE48`: all-zero vectors, no data contribution to their bounded paths (FND-000051 / FND-000052).
- `0x0EDF0), `0x0F10E), `0x0F426): target query `U8[FFFF84B8]`; respectively an ECT-keyed lookup, an internal zero/nonzero qualification, and internal status-record output. Donor names such as `mTTXNEL` / fuel-cut do not transfer (WO90175, FND-000026, FND-000081).
- `0x0EE68/0x0F01C`: both ECT keyed; `0x0F01C) uses a separate four-entry bin-floor table `0x0F02C`; results publish `FFFF1441` / `FFFF1384) with no proven actuator sink (FND-000019 / REC-000023).
- `0x0EFA4`: sequential QDSPT-family contribution; `FFFF85AE) timer-derived query; result `FFFF13EA) feeds ×4 arithmetic and UWORD `FFFF1014); physical units and actuator remain unresolved (FND-000038).
- `0x0F062`: input UWORD `FFFFA338) is cross-joined to PID 0x32 evap vapor pressure, but the source/copy chain is unresolved. Result `FFFF2998) has bounded arithmetic/branch consumers, not a proven actuator (WO65000).
- `0x0F072/0x0F082`: use the read-only `FFFF8494) block and associated state inputs; no RPM identity is established.
- `0x0F10E): ECT query and internal qualification only; no fuel/injector endpoint (FND-000026).
- `0x0F256): computed query from a byte in the `FFFF84BA) block scaled by four; result staged at `FFFF2AC0), no established physical unit or terminal consumer (WO90182).
- `0x0F38E): difference of state bytes `FFFF1CD1 - FFFF1CE2), floor/scale and status-bit path; no rev-cut endpoint (V4).
- `0x0FEC0): linked Y-axis role for surface `0x0CD56); query uses `FFFF1D72), itself lookup-derived. Preserve linked/edit-coupled relationship; no engineering unit (REC-000021).
- `0x100BE): ECT input; `0x100DE): mixed ECT / `FFFF85A9) path; outputs go to internal RAM staging, physical domain unresolved (WO90191).
- `0x10266/0x10D42): shared query derived from `U16[FFFF1000] × 0x51), normalized through a state/governor path; physical units unresolved, not proof of RPM/VSS (WO90192).
- `0x1033C): load and `FFFF85A9) state inputs are present; first consumer and physical meaning remain unresolved.
- `0x1064C`: V5/WO90197 correction stands. Resolver PID-0C association through `FFFF84F8) is rejected because no target writer/alias was established; on its only verified call path the result is dominated by the separate `0x01063C) constant floor `0x0100). Its stored data values cannot affect that result.
- `0x108B4`: one stepped 16-point UWORD interpolation indexed by `U8[FFFF85A9]); it feeds filter/history state, not a proven mode selector or physical RPM value. WO65736 found no static writer for this input; keep its domain unresolved.
- `0x10A84`: two target call paths; first-consumer/physical-domain closure remains bounded by WO90202.
- `0x1109A) and `0x12D98): UWORD fixed-grid correction lookups using composite state/rate calculations; M4R similarity is not a physical-unit proof.
- `0x12A0E): direct `U8[FFFF84B8]` ECT-keyed call.
- `0x12A2E): all-zero UWORD vector indexed by `U8[FFFF85A9]`; result `FFFF1728) remains zero, so no contribution; input domain still unknown (WO90214).

## 5. Map-output follow-through and residual boundary

### 5.1 0x0A272 → FFFF8567 / FFFF84D7

V3's mirror/copy trace remains unchanged: the `0x0A272` result is stored at `FFFF8567) and mirrored through the `sub_20DCE` 0x60-byte copy to `FFFF84D7). The exact-address global RAM xref contains no static read at `FFFF84D7); no direct read is established at `FFFF8567) either. Computed-pointer/callback use and snapshot ownership remain open. The V6 root pass does not convert that negative literal-xref result into a whole-program negative.

### 5.2 0x0AB22 → FFFF1302 → FFFF1C9C

V3's downstream readers remain valid: the value feeds `FFFF12FA), status marker `FFFF1E9C), and the record/output path that publishes `FFFF33CC/FFFF33CE). V6 adds the exact use of the latter pair: `sub_20DCE` reads `FFFF33CC) as a descriptor/pointer and `FFFF33CE) as a dynamic copy length; it calls `sub_21FFC` at `0x020F70`. If the runtime length is at least `0x18), it copies source field `FFFFA360) to `FFFFA338). WO65000 found no writer for `FFFFA360) and did not establish that the length condition occurs in the relevant runtime path.

`FFFFA338) is then consumed by the `0x0F062) PID-0x32 lookup (query high byte), and that result has multiple numeric arithmetic/branch consumers. No terminal vehicle-speed actuator, engine rev-cut actuator or physical endpoint is established by this copy path.

### 5.3 Independent limiter source candidates

- `FFFF85AC) remains timer/counter-derived with event/timebase and RPM conversion unresolved; the earlier provisional `3.125 RPM/count` interpretation is withdrawn.
- `FFFF85A4) has a bounded constant-255 producer in specific paths, but callback execution, alternate writers and snapshot freshness/order remain open.
- `FFFF85A9) has no static writer established in WO65736; multiple lookup consumers do not prove its numeric domain.
- `FFFF8494) is read-only in the bounded listing scan (WO65164); its physical identity remains unresolved.
- No target-verified vehicle-speed query or VSL endpoint has been found.

## 6. Limiter assessment and stop line

Within the 43-root population, `0x0EB30) is the only vector with a verified direct PID-0C engine-speed query in the reviewed target call set. It is a feedback/state contribution, not a proven rev-cut actuator. The eight previously identified RPM-query map placements remain software lookup/correction/feedback paths; their terminal output functions are not proven as cut actuators. The `0x1064C) PID alias is rejected. The remaining inputs are ECT, evap-pressure, timer/counter, fixed-grid, composite-state or unresolved sources; several first-consumer and physical-domain paths remain open.

**This is not a whole-cohort negative.** The 43-root reader/consumer cohort is not closed as a set, particularly the `0x0E974) terminal paths (WO90141 remains active), `0x0ECEE) source/callback boundary, `0x0E9FC), `0x0F072/0x0F082), `0x0F33E), `0x0F256) consumers, `0x10A84) first consumers, the `FFFF8567/FFFF84D7) computed-pointer boundary, the physical endpoint of `FFFF1302/FFFF1C9C), and the independent `FFFF85AC/FFFF85A4/FFFF85A9) source domains.

**Disposition:** keep WO90228 `IN_PROGRESS`. No calibration XML/V10, ROM, LST, A2L, Findings/index, tool source, or other worker's work order was changed. This checkpoint reuses closed evidence and leaves open assignments untouched.
