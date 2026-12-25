# EL19A VVT and D/N air-quantity candidate classification — 2026-12-25

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Scope:** Target-side classification reconciliation for the curated V23 XML. Donor labels are retained only as hypotheses; donor units/conversions are not applied to EL19A. No ROM, LST, A2L, calibration-value or tool changes.

## 1. Executive disposition

- **No EL19A VVT calibration table is confirmed by the reviewed evidence.** `0x0EEDE` remains the one live lookup worth retaining as a *possible intake-cam/VTC-context lead*, but its query domain and first consequential consumer are unresolved. It is deliberately named as an unclassified raw lookup in V23, not as a VVT control table.
- The other VVT-looking candidates are either constant in the pinned stock ROM, have query/consumer evidence that does not establish cam timing, or have stronger target-side assignments to airflow/flow conversion or unrelated computed-state functions.
- `0x0EE08` and `0x0EE28` are now classified as a **conditional sibling air-quantity correction pair**. Target lookup mechanics and selector polarity are established, but the selector's physical meaning is not: the target evidence does not prove Drive/Neutral, direct NSET0 indexing, or a physical airflow endpoint. `mTNQD1` and `mTNQN1` remain donor analogues only.
- All cells and index values for the air-quantity pair remain raw. No donor L/min unit or ×4 conversion has been transferred.

## 2. D/N air-quantity pair — what target evidence proves

Both roots are 16-point UBYTE curves read by `sub_22E10`. The fixed implicit index grid is raw UBYTE `0, 16, 32, …, 240`; lookup inputs are bounded/clamped to the supported grid. The two payloads are similar but not identical (the prior target-value comparison records differences at two interior points).

| Target root | Target-side selection | Donor analogue retained | Classification |
|---|---|---|---|
| `0x0EE08` | In `sub_3F390` at `0x03F3C8`, selected when `FFFF85FF.bit6` is **clear** | `mTNQD1` / D-range basic-air-quantity hypothesis | Conditional air-quantity correction candidate A; D-range assignment unproven |
| `0x0EE28` | Same callsite selects this root when `FFFF85FF.bit6` is **set** | `mTNQN1` / N-range basic-air-quantity hypothesis | Conditional air-quantity correction candidate B; N/Neutral assignment unproven |

Additional target paths in `sub_3BC70` call the pair at `0x03BEAC`, `0x03BEB8`, `0x03BEC6` and `0x03BED6`. Their query values are composed from `U8[FFFF8490]`, `U8[FFFF1C71]`, state/mode gates and preceding lookup arithmetic. In the separate `sub_3F390` path, the numeric query is `min(255, 2 × U8[FFFF1C71])`; the returned byte is doubled and stored at `FFFF1420`. The chained `0x03BED6` call uses the preceding `0x0EE08` result at fixed query `0x80`, so the pair does not have one universal query formula.

**Critical D/N boundary:** the target proves only that `FFFF85FF.bit6` chooses A versus B. The bit's physical source/meaning has not been tied to a transmission-range input. Do not rename the selector Drive/Neutral, and do not assert that A is D or B is N as a target fact. The donor symbol labels make those mappings plausible hypotheses, but they do not close the target semantics. This selector is `FFFF85FF.bit6`; it is not the separate `FFFF8600.bit6` QDSPT flag.

The curves' first physical output endpoint is also not established. Results enter further internal correction arithmetic; the stored intermediate at `FFFF1420` does not by itself establish a delivered airflow quantity, idle-air command or actuator sink. Accordingly:
- retain `Raw_UBYTE` for Z cells and the raw 0–240 index grid;
- do not apply donor L/min or ×4;
- do not call these throttle actuator motor-rate/slew tables;
- keep the D/N terminology in the XML title strictly as a donor-analogue hypothesis.

The adjacent `0x0EE48` vector is all zero in the target and contributes zero in its bounded path. It is not a second active D/N curve; its donor `mTNQND` bracket is not transferred. The weaker `mTNQNCN`, `mTQENST` and `mTREC` alternatives also remain unselected.

## 3. VVT candidate register

| Target object(s) | Target-side classification | VVT disposition |
|---|---|---|
| `0x0EEDE` / raw query vector `0x0E04A` | Live 8×1 UBYTE lookup. `sub_5FA70` calls `sub_22EFC` at `0x626A2`; result stages at `FFFF2150+0x798` and `FFFF9026), then participates in a comparison against `FFFF91AE`. Query producer/domain and first consequential consumer remain open. | **Possible VTC-context lead only.** V6 `mTPDNSLIM` and Juke `mTVTCKTN` donor brackets conflict; target payload does not match the cited Juke payload. No name or physical unit adopted. |
| `0x0F952`, `0x103AC`, `0x1063C` | Flat 8-point UWORD vectors in the pinned stock target: respectively 32, 58 and 256 repeated. | Constant/non-tunable-in-stock-image dispositions; no active VVT curve is demonstrated. |
| `0x1074C`, `0x1075C` | Flat 8-point UWORD vectors, each `0x8000` repeated. Their current catalyst O2 storage/release donor descriptions are not evidence of VVT. | Constant vectors; no VVT promotion. |
| `0x1037C` | Flat 4-point UWORD vector, all 20. The donor VTC-knock bracket has incompatible storage width/geometry. | Constant; not a target VTC-knock table. |
| `0x0F536` (selected from `0x0F52E` / `0x0F536`) | Target path selects between two 8-byte bases with identical stock bytes; query is derived from `U8[FFFF2150+0xA90]` and doubled/clamped; result stages at `FFFF2BF5`. | Raw state-dependent lookup, not two independent surfaces; no cam-phase link. The ambiguous donor `mTVTBASE` label is not adopted. |
| `0x0F48E`, `0x0F4C2` | Non-flat candidates, but bounded target evidence does not tie their query/result to cam phase, phaser feedback, setpoint or actuator duty. `0x0F4C2` has a reader and result staging at `FFFF16F6`, with its exact function unresolved. | Unknown/non-VVT on present evidence; keep their existing raw/provisional treatment. |
| `0x10EEA ↔ 0x1100A`, mirrors `0x12BDE ↔ 0x12CBE`; `0x10F2A ↔ 0x1104A`, mirrors `0x12B9E ↔ 0x12C7E` | Correlated 32-point reciprocal QH0/flow vector families with stronger target and donor-family support for low/high airflow conversion. | Reject weak VVT-labelled brackets; classify as airflow/flow family. No donor physical units transferred here. |
| `0x0F712 ↔ 0x10F8A`, mirrors `0x128FE ↔ 0x12D58` | Reciprocal TVO/airflow conversion family with target lookup/shift/clamp evidence. | Throttle/flow conversion, not a cam-angle surface. |
| `0x1109A` | Target `sub_22E7C` call at `0x6AF50`; computed UWORD query derives from `U16[FFFF13D8]`, `U16[FFFF8502]`, `U16[FFFF1288]`, `sub_21BE4` and ROM U16 `0x93F4`. Physical meaning of inputs and final function remain unresolved. | No cam/VVT input or consumer established. M4R `mTTRQRT_S` is a structure-only cross-architecture hypothesis, not an EL19A identity. |
| `0x10266` / `0x10D42` | Target query is computed from `U16[FFFF1000] × 0x51`, saturated to UWORD; the pair is byte-identical. The surrounding path is a state/governor calculation with unresolved physical units. | No cam/VVT axis or VVT consumer; no temperature/throttle unit transfer. `0x10D42` is not independent corroboration. |
| `0x09B2E`, `0x09C2E`, `0x09DAE` | Ignition family uses RPM/load lookups; the blend input `FFFF84BA` is AN27/NTC-derived. | Temperature-conditioned ignition family, not evidence of interpolation by measured intake-cam angle. |

The donor M4R/EMS3110 VVT acquisition, phaser-feedback, command-PWM and off/on/warm ignition maps remain useful functional reference material, but they do not establish EL19A table addresses, units, control flow or VVT map equivalence. The target is the single-intake-cam MR18 application; 350Z dual-cam CF48D/CF49A material is not used as a positive or negative calibration-pattern comparator.

## 4. V23 XML changes in this classification pass

Updated `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`:

1. `0x0EE08` and `0x0EE28` are now titled conditional air-quantity correction candidates A/B. The mTNQD1 and mTNQN1 names are explicitly donor-analogue hypotheses, not adopted target symbols. Both moved under the unknown/unconfirmed air-quantity and idle-control category. Cells and index grid remain raw.
2. The descriptions now state the exact `FFFF85FF.bit6` polarity, distinguish the `sub_3BC70` composed/chained query paths from the separate `sub_3F390` query, and retain the unresolved selector meaning and physical endpoint.
3. `0x0EEDE` is now an unclassified raw lookup with a possible intake-cam/VTC context only. The conflicting donor labels were removed from the root title and retained only in its evidence description. Raw UBYTE cells and raw axis remain.
4. `0x1109A` was removed from the M4R-donor-hypothesis folder/name and is now a raw computed-state lookup with no proven VVT identity. The target query lineage is documented; the M4R torque-ratio label remains an unadopted hypothesis.
5. `0x10266` and its byte-identical copy `0x10D42` now explicitly state that no cam/VVT query or consumer is established.

No cell scaling, RPM scale, airflow conversion, donor unit, or calibration value was changed.

## 5. Remaining proof gaps and lifecycle

- `0x0EEDE`: establish the producer and physical domain of query vector `0x0E04A`, then identify the first consequential consumer of the returned value.
- `0x0EE08/0x0EE28`: identify the source and physical meaning of `FFFF85FF.bit6`; independently establish whether either curve is D/N-specific, whether its query represents NSET0, and where its doubled output is consumed.
- Establish a target-side cam-position/VVT feedback or actuator-control chain before assigning any EL19A VVT calibration identity.
- The M4R donor signal names/scalings and donor L/min / ×4 air-quantity conversion remain quarantined.

No new work order was created. `WO90375` remains **OPEN** for its existing bounded VVT trace and other acceptance criteria. `WO90358` remains **IN_PROGRESS**; this classification does not close its integration/release gates or change any work-order lifecycle.

## 6. Source records

- `EVIDENCE/EL19A_VVT_CANDIDATE_VALUE_PATTERN_REVIEW_2026-12-22.md`
- `EVIDENCE/EL19A_VVT_CANDIDATE_VALUE_PATTERN_TRIAGE_2026-12-22.tsv`
- `EVIDENCE/EL19A_VVT_XML_GOV_CROSSCHECK_2026-12-22.md`
- `EVIDENCE/EL19A_THROTTLE_FUELCUT_VVT_INVESTIGATION_2026-12-23.md`
- `EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.md`
- `EVIDENCE/EL19A_WO90228_VECTOR_TRACE_V6_ROOT_REGISTER_AND_MAP_ERRATA.md`
- `EVIDENCE/EL19A_WO90258_V21_SWEEP_QUERY_REGISTER_RESOLUTION_V1.md/.tsv`
- `EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V2.md`
- `CONTROL/WO90375.md`, `CONTROL/WO90358.md`, `CONTROL/WO90228.md`
- `CONTROL/WO64877.md`, `CONTROL/WO65281.md` (separate selector path only; not the air-quantity bit).
- `EVIDENCE/EMS3110_M4R_VVT_SIGNAL_MAP_V1.md/.tsv`
