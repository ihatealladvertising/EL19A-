# WO90228 Vector Trace V5 — RPM-query candidate reconciliation

**Date:** 2026-12-07  
**Work order:** WO90228 — remains `IN_PROGRESS`  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Scope

This is a narrow reconciliation of the RPM-labelled query candidates surfaced by the 377-call static lookup export. It reuses existing target-side work and corrects a resolver-only PID association; it does not repeat WO90222's 97-scalar census, re-run the 129-root structural denominator, or claim the 43-vector cohort is complete.

The semantic-context export contains 52 lookup-call records across 42 of the 43 `DATA_CURVE_16PT` roots. Its PID joins are explicitly `is_target_proof=false`; they are candidate coordinates only. The one missing root from that export, `0x0EDA0`, is independently covered by FND-000018. The canonical V10/V7 cohort remains the authority for the full 43-root set.

## 1. Corrected candidate: 0x1064C is not a proven RPM input

The resolver export joins `0x1064C` call `0x450C8` in `sub_44FDA` to Mode 01 PID `0x0C` through U16 `FFFF84F8`. This join is not accepted as target proof.

The closed target trace WO90197 independently checked the only callsite and its full local branch/dataflow:

- `0x1064C` is 16 × UWORD BE at `0x01064C–0x01066B`, 32 bytes, payload SHA-256 `aac4bfddc7cf168ca00cb2b895ce704b83db9806d73622dbc9613a13536b7343`.
- The sole call is `sub_22E7C` at `0x0450C8` in `sub_44FDA`. It is entered only when U8 `FFFF84B7 <= 0x23` and U16 `FFFF84F8 < 0x10`. The U16 word is converted to query `word << 8`; the separate helper query for the adjacent `0x01063C` row is U8 `FFFF84B8 << 8`.
- The adjacent `0x01063C` row is a distinct 8-point UWORD constant row, all cells `0x0100`. On every accepted `0x1064C` query, its helper result is `0x0100`. The `0x1064C` helper result is at most 106, so the caller's `max(root_result, adjacent_row_result)` always selects `0x0100`. Thus **the values stored in 0x1064C cannot affect the result on this call path**.
- The resulting byte is stored at `FFFF14BD` (`0x045106`). `sub_45114` selects it under status gates and stores a selected byte to `FFFF1D4C`; two later routines form `FFFF1D3B - FFFF1D4C` and pass that delta to the separate `0x0E2ED/0x0DE6E` correction lookup. This does not establish a rev-cut actuator.
- WO90197's bounded target search found no writer for U16 `FFFF84F8`; its two resolver alias links through `FFFF8558`/`FFFF85DA` are absent from target operands. The resolver's PID-0C join is therefore **not adopted**. The physical identity of `FFFF84F8`, gate `FFFF84B7`, and shared scale word `FFFF12F2` remains unresolved.

**Disposition:** `0x1064C` is not a target-verified RPM-indexed limiter. Its data payload is numerically dominated by the separate constant floor on its only confirmed call path. Keep raw/provisional; no name or scaling promotion.

## 2. Confirmed RPM-conditioned vector: 0x0EB30

The V2 target-listing trace remains the surviving PID-0C path among the PID-tagged calls identified in this 52-call subset:

- `sub_480A4` calls 16-point UBYTE vector `0x0EB30` at `0x048120` through `sub_22E10`.
- U16 `FFFF85B2` is the OBD Mode 01 PID-0C engine-speed word in the reviewed target query path. The caller subtracts `0x60`, arithmetic-shifts right once, and bounds the query. U8 `FFFF860B` also participates as a load/status condition; it is not a substitute for the RPM query.
- The lookup result is offset by `0x80`, accumulated with U16 `FFFF1382`, bounded and stored at `0x048150`. The accumulator is compared with ROM UWORD `0x9318`; under additional state conditions the routine sets/clears `FFFF1DC0.bit4`.
- `sub_447D4` reads that state and participates in subsequent branch/threshold logic affecting `FFFF105C`. The reviewed path establishes RPM-conditioned correction/feedback state, **not** an engine rev-cut actuator or fuel/ignition shutoff.

**Disposition:** retain as a real RPM-conditioned software feedback path. No limiter semantics, RPM table scale or cut endpoint is assigned.

## 3. Other PID-tagged roots in this subset are not RPM candidates

| Root | Target query source / evidence | Bounded interpretation |
|---|---|---|
| `0x0E800` | U8 `FFFF860B`, PID 0x43 Absolute Load Value in the resolver join; target call `0x46ABA` | Load/status-conditioned lookup, not an RPM query |
| `0x0E974` | Three target calls; WO90141 V2 confirms U16 `FFFF85D6` (two paths) and U16 `FFFF85AE` (one path), with same-routine state consumers | Query cells proven; physical source domains and terminal state effect unresolved; no RPM label |
| `0x0ED64` / `0x0EDA0` | FND-000018: both are queried by U8 `FFFF84B8`, the rescaled AN27 NTC coolant-temperature image | Strict/soft coolant plausibility thresholds publish only a verdict bit and status return; no RPM operand or actuator sink |
| `0x0F062` | U16 `FFFFA338`, cross-joined to Mode 01 PID 0x32 evap-system vapor pressure (Pa); target call `0xAAAF0` | Pressure-domain candidate, not RPM/VSS; downstream consumer remains open |
| `0x1033C` | U8 `FFFF860B` / load-domain path with additional U8 `FFFF85A9`; target call `0x75C36` | Not evidence for an RPM query; physical source of the other operand remains separate |

The V2/V4 evidence remains unchanged for `0x0F072`/`0x0F082` and `0x0F38E`: their downstream paths remain state/correction paths with physical meaning or terminal consumers unresolved. No RPM or VSS meaning is inferred from these rows.

## 4. Shared query-source boundaries carried forward

- `FFFF85AC` is timer/counter-derived through `FFFF8596 → FFFF85D4 → FFFF85AC`; its hardware timebase/event identity and RPM conversion are unresolved. The prior provisional `3.125 RPM/count` interpretation is withdrawn. Do not reintroduce it.
- `FFFF85A4` is a fixed-query-255 candidate in the separately reconciled paths in `EL19A_85A4_QUERY_CONSTANT_RECONCILIATION_V1.tsv`; those entries contradict prior RPM axis labels, but callback execution, alternate writers and snapshot freshness/order remain open. Do not generalize that bounded producer trace to unrelated readers.
- `FFFF8567` is a confirmed `0x0A272` result store and is mirrored to `FFFF84D7`; direct static-xref search still has no resolved read at `FFFF84D7`. Computed-pointer/callback use remains unresolved.
- The `0x0AB22 → FFFF1302 → FFFF1C9C` chain reaches further state and record aggregation, but no terminal actuator is proven.
- No target-verified vehicle-speed query or VSL endpoint has been established.

## 5. Bounded conclusion and stop line

Within the 52 exported lookup-call records, the two PID-0C resolver joins have been reconciled: `0x0EB30` survives as target RPM-conditioned feedback; `0x1064C` does not survive independent producer/alias validation and its data values are dominated on its only confirmed path. This does not imply that unjoined query sources among the remaining vector roots have all been physically classified.

The 43-root reader/consumer cohort remains incomplete. Existing completed work is reused for `0x1064C`, `0x0EB30`, `0x0E974`, `0x0ED64/0x0EDA0`, `0x0F062`, `0x0F072/0x0F082`, and `0x0F38E`; the remaining unresolved vector callsites and map consumers still require their own target-side closure. There is still no bounded whole-cohort negative for rev limiting or VSL.

**No XML, calibration, ROM, LST, finding, tool-source or owner/lifecycle changes were made. WO90228 remains `IN_PROGRESS`.**

## Pinned source evidence

- WO90197 target trace: `EVIDENCE/EL19A_WO90197_TRACE_V1.md` (blob `b9abe740b700650ef842e5800a5df93dfc306017`); path register `EVIDENCE/EL19A_WO90197_TRACE_V1.tsv` (blob `a15b16da5c4c6b884a6d14426beecb7d6ed33998`); WO metadata `CONTROL/WO90197.md` (closed).
- WO90228 V2: `EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md` (blob `67f16f9d07d3eb4b0158bf4b4d1f41cd60988800`).
- WO90141 correction: `EVIDENCE/EL19A_WO90141_CORRECTION_V2.md` (blob `965e4852fb1a27df52801b0b9057f6d49a67b540`).
- FND-000018 coolant verdict: `FINDINGS/records/FND-000018.md` (blob `65c1c9872f34ef30bddb943ff3af4947d03f9b2f`).
- Semantic-context export: `EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json` (blob `a828255183360eb167021983ccc2084f0ccf19d1`); its PID/alias rows are search coordinates only, not target proof.
- FFFF85AC domain correction: `EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V1.md` (blob `0ea9a53fe7ff017dfa65f2aea3ee08956001b10a`) and `CONTROL/WO65099.md`.
