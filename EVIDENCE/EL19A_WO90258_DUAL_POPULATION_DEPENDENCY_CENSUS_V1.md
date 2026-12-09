# WO90258 — Dual-population dependency census V1 (Population A primary, Population B reconciliation)

**Status:** IN_PROGRESS — Population B complete; Population A partial (4-sink envelope). This document does not close WO90258 or parent WO90232 and makes no whole-ECU completeness claim.

## Pins

- Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB; ROM SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (306,688 CODE instructions parsed).
- Population B baseline (read-only): `CALIBRATIONS/EL19A_SH7058_tunable_v19.xml` + V19 reader-source JSON.

## Population B — V19 158-axis reconciliation (complete within its denominator)

Denominator: 365 total axes = 275 raw (117 `[CONST]` + **158 active**) + 90 physical.

Artifacts: `EL19A_WO90258_V19_RAW_AXIS_QUERY_REGISTER_CENSUS_V1.md` (§6 extension) + `EL19A_WO90258_V19_QUERY_REGISTER_GROUPS_V1.tsv` + `EL19A_WO90258_V19_AXIS_CALLSITE_CENSUS_V1.tsv` (158 rows).

Coverage (separate metric): 94 axes via reader-source observations, 40 via pinned-LST helper-family sweep only (434 callsites), 24 with no helper-family reader (static grids / sample-index / direct-index vectors). All 37 tracker zero-query observation callsites plus 10 sweep-only zero-query axes were resolved by manual LST reads (arg-derived, computed/clamped, stack-slot, indexed, chained) — zero unresolved. 79 distinct query RAM EAs traced; largest groups FFFF85A4 (×21), FFFF1000 (×12), FFFF84EA (×11), FFFF85A9 (×11), FFFF8494 (×8).

Delegated groups now closed upstream and integrated: FFFF85A4 producer (WO90260), FFFF8494/8496 rolling pair (WO90261), FFFF857A producer (WO90259), PID-10 numerator (WO90257).

## Population A — consumer-derived sink inventory (primary, partial)

Artifacts: `EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv` (4 sink roots), `EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv` (73 input rows), `EL19A_WO90258_POPULATION_A_ROM_SOURCE_INVENTORY_V1.tsv` (24 ROM/literal sources), checkpoints V2/V3.

Envelope: (1) ATU-II per-channel compare scheduling (`sub_28794`/`sub_4A784`/`sub_4A912`), (2) ignition-timing ATU-II channel-11 compare (`sub_27720`/`sub_470CC`), (3) Mode 01 PID 0x44 response, (4) full Mode 01 PID dispatch in `sub_B89FE` (43 PID blocks incl. staging blocks). Inputs include non-axis state, selectors, status bytes, indexed/computed RAM reads, hardware timer state, ROM scalars/thresholds, literal divisors and helper scaling — not only lookup queries.

Method limits: sink discovery so far targets peripheral-compare and diagnostic-buffer store idioms found by LST scan. Port writes, SCI output, ADC sampling triggers, interrupt/callback command sinks and DTC storage sinks are not yet enumerated; function-pointer/callback resolution beyond the traced snapshot/copy paths (WO90235–WO90244 lineage) remains a stated blind spot. Cross-ROM identity of the 24 ROM sources is NOT_TESTED (reachability established target-side only).

## A/B join — preliminary, current envelope

`EL19A_WO90258_POPULATION_A_B_RECONCILIATION_V1.tsv` (182 rows, exact axis/table-start address join):

- A→B matched: 1 (`0x093DA` parameter vector). A sources absent from B: 23 (scalar/threshold/literal objects, retained by reachability).
- B axes with an A-envelope consumer: 0/158 yet — B maps/curves mostly feed software-state sinks outside the current A envelope. This is the principal join residual driving further sink discovery, not evidence B axes are dead.
- Classification (a)–(g) per WO90258 §C.11–12 is represented row-wise; indirect/conditional sources are flagged in matrix guard/provenance fields.

## Completion claims (kept separate)

1. **Within enumerated A envelope:** 4 sinks, 73 inputs, 24 ROM sources inventoried with per-input dispositions; named residuals are the unresolved producers and GBR-frame inputs listed in the matrix.
2. **For the 158-object B cohort:** complete per-axis/per-callsite census with zero unresolved zero-query callsites.
3. **Broader ECU/system coverage:** not claimed. Sink denominator is not established; A/B join is preliminary.

## Next actions

1. Expand A sink discovery (SCI, ports, remaining ATU-II channels, callback/interrupt command state, DTC/freeze storage).
2. Resolve `sub_B89FE` caller GBR frame; trace staging-block downstream handlers.
3. Re-run join per tranche with extent-aware matching; only then consider source-specific follow-up WOs for concrete unresolved dependencies.

No XML/ROM/LST/reader-source/manifest changes. WO90247 untouched. WO90258 and WO90232 remain IN_PROGRESS.
