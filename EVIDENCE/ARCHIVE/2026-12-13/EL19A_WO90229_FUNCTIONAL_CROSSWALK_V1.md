# WO90229 — VTC, cam-phasing, MAF transfer and sensor/airflow scaling
**Disposition:** CLOSED — BOUNDED COMPLETE  
**Date:** 2026-12-06  
**Target:** EL19A Versa F501, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`

## Executive result

All WO90229 acceptance artifacts are complete. The work establishes a 36/36 target-reader functional comparison, individual dossiers for the four named 32-point vectors, a seven-address triage matrix and a six-address sensor/airflow conversion matrix.

**No M4R name, unit, semantic role or control interpretation was transferred.** The only existing provisional SH7058 consensus encountered in the 36-root set is `0x0E7D0` / `mTFLTSP`, already present in V8. It is preserved unchanged. The four large vectors also confirm the existing V8 provisional `mTTQH0ST` / `mTTQH0STH` scaling on `0x1100A` and `0x1104A`; no new XML object was added.

The remaining candidate classes are deliberately left raw or provisional where target query identity, first meaningful consumer, physical endpoint or sensor wiring is not proven. That is a completed bounded disposition, not a claim that the underlying physical semantics have been solved.

## Input and comparison pins

| Input | Repository identity | Use |
|---|---|---|
| Target `VERSA f501.bin` | Git blob `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`; 1,048,576 bytes; SHA-256 above | Exact target payload bytes |
| V6 SH7058 A2L `EVIDENCE/64811000p2_m.a2l` | Git blob `017f82c337667ead4780eb24316eae5420d88d54`; SHA-256 `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88` | Typed donor declarations and conversion metadata |
| V6 SH7058 paired HEX `EVIDENCE/64810223F121200000.hex` | Git blob `db81a94ee93efe2331c0ac5be02d5f8f89ee4b0d` | Donor image validation / prior payload screen |
| M4R quarantine reader census | `EVIDENCE/EL19A_M4R_QUARANTINE_VALIDATION_V1.tsv`, blob `13188623a08bed7dde0c29740c9c2aaa79b07239` | 36 target root call/query/sink rows |
| UWORD exact-payload screen | `EVIDENCE/EL19A_M4R_SH7058_UWORD_EXACT_PAYLOAD_SCREEN_V1.tsv`, blob `9e9521b03562f873589b086c8f7528c1e4dcbb89` | 17 UWORD target roots, no-repeat exact screen |

The V6 HEX contains 32,736 data records mapping 1,047,552 bytes in the 1 MiB analysis window; all record checksums validate. The V6 A2L parse yielded 600 `CURVE` / `AXIS_PTS` declarations. The UBYTE pass compared all 19 UBYTE target vectors with same-count UBYTE declarations: 191 8-point declarations and 97 16-point declarations. Five exact declared payload matches were found. The UWORD result reuses the prior 17-root screen: 83 same-width/count V6 declarations per 16-point root, 98 per 8-point root; zero exact typed payload matches.

The method distinguishes a byte match from a function match. A donor declaration with identical bytes is reported as a typed donor candidate; it is not promoted unless target caller/query/consumer behavior also agrees. Short raw byte-sequence hits without a typed A2L declaration are not counted as matches.

## 1. Thirty-six-root functional comparison

The full row-level result is `EL19A_WO90229_36_ROOT_FUNCTIONAL_MATRIX_V1.tsv`.

| Result class | Count | Decision |
|---|---:|---|
| Exact V6 typed UBYTE declaration payload | 5 | Donor analogue only; no semantic transfer except existing `0x0E7D0` V8 consensus |
| Exact V6+Juke typed payload already in V8 | 1 (within the five) | `0x0E7D0` retained as existing [P]/[SH7058-CONSENSUS] |
| No exact declared V6 UWORD payload | 17 | Keep raw; no M4R transfer |
| No exact declared V6 UBYTE payload | 14 | Keep raw; no M4R transfer |
| Raw image-only hit | 1 (UWORD `0x1501C`, not a typed declaration) | Not a donor match |

### Exact UBYTE donor matches and their limits

- **`0x0E708` → V6 `mTDWLVB` (`0xD036`).** Exact 8-byte UBYTE CURVE payload. Target query `FFFF11BC` is staged from `U8[FFFF852A]`; target output `FFFF11BD` is never read. The V6 donor description “dwell battery power” cannot establish the target's role. Retain raw.
- **`0x0E7D0` → V6/Juke `mTFLTSP`.** Exact payload and compatible 8×1 UBYTE declaration/conversion in both SH7058 donors. V8 already carries the provisional unitless display `raw*0.000488282` and fixed axis `raw*0.00390625`. Query `FFFF857A` and first meaningful result consumer remain unresolved. No change.
- **`0x0E934` → V6 `mTHPAMB` (`0xD222`).** Exact 16-byte UBYTE CURVE payload, but the target axis is `0x0E082`, not the donor's `mLHPAMB` COM_AXIS. Target query is the high byte of UWORD `FFFFA338`, copied from CAN1 mailbox MB12. WO64836 records MB12 as inactive in the inspected target and rejects pressure semantics. No pressure/kPa assignment.
- **`0x0E9BC` → V6 `mTINWFT` (`0xD29A`).** Exact 8-byte UBYTE CURVE payload. Target readers query `FFFF84BF`, but WO65200 shows all results are dead stores (`FFFF18CE` / `FFFF1854` have no downstream readers). The donor's TWF-initial-value function does not transfer.
- **`0x0F12E` → V6 `mTTAMBHK` (`0xD93A`).** Exact 8-byte UBYTE CURVE payload. Target query `FFFF851E` has no supported physical identity; output `FFFF14C4` has a single internal read in `sub_76736`. The donor intake-air-temperature compensation label is not target proof.

### Important query-lineage correction to preserve

WO65056 and WO65227 trace `FFFF84BF` directly from AN27 / ADC2 channel `0x1B`: `0x0F406` output at `FFFF84C1` is normalized by `sub_35570` and stored at `FFFF84BF`. The same WO65056 mirror copy places that byte at `FFFF84B8`. WO65239 and its join-only successor WO65724 label `FFFF84BF` as AN31/IAT; that label conflicts with the instruction-level writer trace. WO65182 establishes the MCU inputs AN27 and AN31 but does not establish which vehicle sensor is wired to either input. Accordingly, this closeout records `FFFF84BF` as **AN27-derived NTC data with vehicle sensor identity unresolved**, not as IAT. No table output unit follows from this query relationship.

All other 14 UBYTE roots and all 17 screened UWORD roots have no exact same-width/count declared V6 payload. Their M4R symbol strings remain search keys only. The matrix preserves each target caller, query expression, first sink and downstream-reader field from the source census rather than collapsing byte-identical or similarly named rows.

## 2. Four large UWORD vector dossiers

The full structured rows are in `EL19A_WO90229_LARGE_VECTOR_DOSSIER_V1.tsv`.

| Data vector | Axis | Target reader / result | Donor and disposition |
|---|---|---|---|
| `0x1100A` | `0x10EEA` | `sub_22FAC` at `0x68AA4–0x68AA8` (alternate `0x68F40–0x68F46`); result `FFFF1054+0x5C4` | Exact V6/Juke `mTTQH0ST`; existing V8 [P] display `raw*0.001525879 %`. Keep. |
| `0x1104A` | `0x10F2A` | `sub_22FAC` at `0x68AC4–0x68ACA`; result `FFFF1054+0x5C4` | Exact V6/Juke `mTTQH0STH`; existing V8 [P] display `raw*0.001525879 %`. Keep. |
| `0x12CBE` | `0x12BDE` | `sub_2319C` in `sub_68BB2` at `0x68BD0–0x68BD4`; first result `FFFF1054+0x72A`; further callsites remain distinct | Exact V6 payload candidates `mTTQH0ST` / `mTQH0ST_S`; do not transfer the primary `sub_22FAC` scaling. Keep raw. |
| `0x12C7E` | `0x12B9E` | `sub_2319C` in `sub_68BB2` at `0x68BF0–0x68BF6`; first result `FFFF1054+0x72A`; further callsites remain distinct | Exact V6 payload candidates `mTTQH0STH` / `mTQH0SH_S`; do not transfer the primary `sub_22FAC` scaling. Keep raw. |

The target payload twin relationships are `0x1100A = 0x12CBE` and `0x1104A = 0x12C7E`; their paired axis payloads also twin. This does not merge their call contexts. The first pair is consumed through `sub_22FAC` and stages `FFFF1054+0x5C4`; the second pair enters `sub_2319C` and stages `FFFF1054+0x72A`. Some helper callers reverse data/breakpoint argument roles. Further `sub_2319C` callers use separate query paths; one later path derives R6 through `sub_21BE4` from `FFFF196C` and timer inputs, still without a physical-unit contract. The exact donor payload is real; a global torque/throttle-flow semantic transfer is not.

## 3. Named triage rows

The seven requested triage addresses are fully tabulated in `EL19A_WO90229_TRIAGE_V1.tsv`.

- **`0x10286`:** 16-point UWORD `sub_22F80` blend-weight lookup on U16 `FFFF16C2`, a gated copy of Y-query `FFFF84FE`. It supplies the weighted blend of `0x0D456` and `0x0D656`; `FFFF158C` is staged as a blend weight. Not injector latency or fuel quantity.
- **`0x10EAA`:** paired `sub_22F80` lookup with `0x10ECA`, query `FFFF854A`, internal result `FFFF2150+0x924`; physical meaning/endpoint unresolved. Its separate Trustful placement does not establish an M4R timing role.
- **`0x1109A`:** `sub_22E7C` result is staged at `FFFF1624` and read by internal functions. Its payload twin `0x12D98` is a separate `sub_23128` path. The M4R intake-air label is not transferred.
- **`0x12A0E`:** 16-point UWORD `sub_23128` queried by AN27-derived/rescaled `FFFF84B8`, result `FFFF1726`; exact target twin `0x100BE`. The input source does not establish a close-idle-timing output role.
- **`0x12B0E`:** 8-point UWORD with explicit axis `0x1297E`, queried by UWORD `FFFF84EA`, via `sub_23144`. It is byte-identical to `0x104EC`; paired axes `0x1297E` and `0xF932` are also identical. Function and units remain unassigned.
- **`0x12D98`:** 16-point UWORD `sub_23128`, result `FFFF1782`, read by `sub_6A0D4` / `sub_6A2A4`; exact target twin `0x1109A`. No M4R intake-air label transfer.
- **`0x1501C`:** 8-point UWORD query `min(0xFFFF, U16[FFFF33E6+0x06]<<7)`. The result is accumulated into `FFFF279A`, which WO65198 finds has no external reader or first consumer. The lone V6 image occurrence at `0x238BC` is not a declared A2L curve/axis match. No injector-efficiency or physical-unit assignment.

## 4. Sensor / airflow conversion decisions

The detailed six-row conversion matrix is `EL19A_WO90229_SENSOR_AIRFLOW_CONVERSION_MATRIX_V1.tsv`.

- **`0x0F406`:** preserve the current provisional raw−50°C presentation. AN27 and AN31 both use the same NTC lookup, but firmware proves only MCU input numbers, not which vehicle sensor is connected. AVref is external; the actual board value is absent from ROM evidence. No 20 mV/count or 160 mV/point claim is promoted.
- **`0x0A8A2`:** exact query pair is `FFFF84B8` (AN27-derived/rescaled NTC image) and `FFFF851A` (physical domain unresolved). It multiplies the `0x10974` output and feeds LPF state `FFFF1340`. This supports a temperature-indexed multiplier structure, not an IAT label or an output unit.
- **`0x0E904`:** target axis is `0x0FA62` UWORD. Query is `min((U8[FFFF859C+0x0D] * U16[FFFF8494]) >> 4, 0xFFFF)`; the result enters monitor state and a threshold bit. No pressure source or kPa conversion is established.
- **`0x0E914`:** target axis is `0x0FA82` UWORD. It consumes a similarly formed/clamped derived query and writes monitor/threshold state. No pressure or AFR physical conversion is established.
- **`0x10974`:** query is `min(0xFFFF, U16[FFFF1010]<<5)`; its UWORD output is multiplied with `0x0A8A2`. The shift is an index transformation, not evidence of g/s or ms.
- **`0x10F8A`:** belongs to the reciprocal `0x0F712` / `0x10F8A` 32-point UWORD interpolation family. Query variants include `FFFF1630`, `FFFF10CC`, and `FFFF14C8`; they lack a supported physical diagnostic identity. No g/s or ms conversion.

## VTC / cam-phasing outcome

WO90223's closed broad VTC/MAF/CVT review is reused and not repeated. It found no convergent EL19A cam-timing identity, query/domain and donor conversion; the 8-byte VTC-context `0x0EEDE` donor leads disagree (V6 `mTPDNSLIM` versus Juke `mTVTCKTN`) and its query/consumer domain remains raw. WO90229 adds no new target proof to overturn that boundary. No cam timing or crank-angle units are assigned.

## XML / release impact

No XML, ROM, LST, A2L, parser, workbook, findings index, or protected legacy work-order file was changed. No V10 increment is justified: the donor candidates either lack a target query/consumer match, have dead outputs, or are already represented in V8. Existing V8 objects and scaling decisions are unchanged.

## Source reports reused (no-repeat)

- `CONTROL/WO90223.md` and `EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.md`
- `CONTROL/WO65056.md`, `WO65057.md`, `WO65058.md`, `WO65123.md`, `WO65182.md`, `WO65200.md`, `WO65227.md`, `WO65239.md`, `WO65278.md`, `WO65293.md`, `WO65724.md`
- `CONTROL/WO64867.md`, `WO64907.md`, `WO64920.md`, `WO65060.md`, `WO65198.md`, `WO65201.md`, `WO65203.md`, `WO65290.md`, `WO65324.md`, `WO90220.md`
- Target trace records: `EVIDENCE/EL19A_WO112_TRACE_V1.md`, `WO113_TRACE_V1.md`, `WO114_TRACE_V1.md`, `WO115_TRACE_V1.md`, `WO116_TRACE_V1.md`, `WO90138_TRACE_V1.md`
- `EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_2_donor_target_crosswalk.tsv`
- `EVIDENCE/EL19A_22_FINGERPRINT_JOIN_2026-11-26.md`
- `EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v2.tsv`

**Closeout:** bounded analysis and all machine-readable acceptance outputs complete. Remaining items are physical identity/endpoint questions with absent target evidence, not incomplete reader discovery. No semantic promotion is warranted.
