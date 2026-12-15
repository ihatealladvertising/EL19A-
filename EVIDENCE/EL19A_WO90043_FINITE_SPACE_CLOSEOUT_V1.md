# WO90043 — Finite-space parent closeout V1

**Disposition:** CLOSED — BOUNDED COMPLETE  
**Date:** 2026-12-07  
**Target:** EL19A / `VERSA f501.bin` / FID `8CMCKRN5` / SH7058/SH705822N / big-endian / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`  
**Current additive definition:** `CALIBRATIONS/EL19A_SH7058_tunable_v12.xml`, blob `93b1e47c31a45bd3ed16e3b57872abf0c3cd8129`

This closes WO90043's parent finite-space inventory, target-evidence reconciliation and additive raw/provisional definition objective. It does **not** assert that every retained surface has a final physical function, unit or complete hardware endpoint. Exact remaining investigations stay in their existing independently owned work orders; none is cancelled or implicitly closed here.

## 1. Byte-difference denominator — fully accounted

The pinned EL19A-versus-EL13A partition covers **3,708 of 3,708 differing bytes (100%)** across the calibration region `0x08200..0x12E37`. The canonical partitioner output is **203 contiguous diff blocks**, not the older approximate “98 regions” wording in the original WO. The original byte denominator is unchanged. The tool's range assertion records zero byte differences in code space at or above `0x20000`.

| Diff-block class | Blocks | Diff bytes |
|---|---:|---:|
| Cat179 table | 19 | 1,955 |
| Already catalogued XML table | 16 | 860 |
| Uncatalogued table | 50 | 336 |
| Variant structure | 5 | 246 |
| Scalar/flag run | 97 | 149 |
| Cat179 axis | 6 | 108 |
| Uncatalogued axis | 3 | 39 |
| 32-bit checksum | 2 | 8 |
| CALID header | 4 | 6 |
| Option byte | 1 | 1 |
| **Total** | **203** | **3,708** |

The accompanying 168-row `INDEX/el19a_vs_el13a_unmapped_targets.tsv` accounts for the non-catalogued and special target records separately: 97 scalar/flag runs, 50 uncatalogued table rows, 6 Cat179 axes, 3 uncatalogued axes, 5 variant structures, 4 CALID/header records, 2 checksum words and 1 option byte.

The latest pattern reconciliation is **107 calibrated-diff, 36 EL19A-zeroed, 5 EL19A-FF-disabled, 9 EL13A-zeroed, 4 EL13A-FF-disabled, 4 CALID strings, 2 checksum and 1 bitflag-flip row**. This corrects the earlier 34-versus-36 zero-pattern count by UNM_155/`0x11370` and UNM_156/`0x113C4`; it does not treat all-zero or all-FF patterns alone as proof of dead code.

**Evidence:** `EVIDENCE/EL19A_REMAINING_ACTIVE_SURFACES_V1.md`; `EVIDENCE/el19a_remaining_active_surfaces_v1.json`; `INDEX/el19a_vs_el13a_diff_blocks.tsv`; `INDEX/el19a_vs_el13a_unmapped_targets.tsv`; `EVIDENCE/EL19A_WO90230_VARIANT_RECONCILIATION_V1.md`.

## 2. Uncatalogued tables, axes and scalar dispositions

The 50-row uncatalogued-table reconciliation is complete and read back:

- 18 inventory rows have exact V8 placements (17 table roots and child axis `0x0F186`); UNM_110 is a subspan of an already represented child axis, not another independent root.
- 15 rows are flat, non-tunable, control or record structures and remain addressable; they are not deleted merely because they are constant-like.
- 16 structurally established raw/provisional table roots were added in V9 from the pinned V8 baseline. V9 remains additive; V8 and older baselines are unchanged.
- The remaining three source-local UWORD reader contexts `0x095A6`, `0x095B4` and `0x0971A` were completed in WO90224 (18 actual dereferences); no physical units were promoted.
- The 97 scalar/flag runs were frozen and dispositioned by WO90222. WO90230 reuses that register; those scalar traces were not repeated.

The original V10 129-table root population has also been reconciled independently by address + end-exclusive extent + byte count: **129 unique roots, zero duplicate placements**. The canonical four-ROM run-30 crosswalk has a matching target table-base row for 123; the other six are explicitly marked `NO_TARGET_SCAN_ROW`. Those six are not converted into no-reader or no-match claims.

**Evidence:** `EVIDENCE/EL19A_UNCATALOGUED_50_ROW_RECONCILIATION_V1.md/.tsv`; `EVIDENCE/EL19A_WO90224_TRACE_V1.md/.tsv`; `EVIDENCE/EL19A_WO90222_97_SCALAR_DISPOSITION_V1.tsv`; `EVIDENCE/EL19A_WO90230_129_ROOT_FOUR_ROM_CROSSWALK_V1.tsv.gz` and `EVIDENCE/EL19A_WO90230_VARIANT_PATTERN_DISPOSITION_V1.tsv`.

## 3. Dynamic raw surfaces and cross-architecture quarantine

The denominator correction for the V7 `Unresolved Dynamic Surfaces (SH7058 Raw)` category is **86 roots**: 83 table/vector roots plus three SH7058-consensus scalar/control candidates (`0x083A4`, `0x083B8`, `0x08620`). The previous 84-root statement is stale. The actual-ROM V3 resolver is executed and published (WO90144): 377 lookup calls, 120 target register rows, 120 target crosswalk matches, zero unmatched target keys and 24 snapshot-copy records. Resolver context remains `is_target_proof=false`; it is a join/navigation aid, not target proof by itself.

Those 86 roots were decomposed into **74** small, independent trace assignments. Current live metadata on main is:

| Child assignment state | Count | Detail |
|---|---:|---|
| CLOSED | 68 | Deliverables/status records are closed |
| IN_PROGRESS | 5 | WO90203 and WO90204 are actively owned; WO90146, WO90148 and WO90149 have body text claiming “CLOSED (bounded)” but metadata still says IN_PROGRESS |
| Unsupported legacy COMPLETE | 1 | WO90199; this is not an allowed lifecycle value and the acceptance boxes remain unchecked |
| **Total** | **74** | No child owner or status is changed by this parent closeout |

The three body/metadata mismatches and WO90199 remain explicit repository hygiene exceptions. The two actively owned dynamic-root traces, WO90203 (`0x10BAE`) and WO90204 (`0x10BC8`), remain with their current worker. WO90199 remains with its current owner; this closeout does not repair or reassign it.

The separate V7 M4R-quarantined population is **36 distinct roots**. All 36 now have EL19A target-side reader evidence (33 Reader-Verified, two Query-Traced, and `0x0E8B0` covered by separate Stage-2 evidence). This rejects the blanket claim that no EL19A reader exists. It does **not** establish M4R EMS3110 semantic equivalence: names, units, scalings, axes and control roles remain quarantined from transfer. WO90133–WO90138 are individually CLOSED; raw-only status is preserved where target semantics are not independently established.

**Evidence:** `EVIDENCE/EL19A_84_SURFACE_ASSIGNMENT_MANIFEST_V1.md/.tsv`; `EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json/.md`; `EVIDENCE/EL19A_M4R_QUARANTINE_VALIDATION_V1.md/.tsv`; `EVIDENCE/EL19A_M4R_SH7058_UWORD_EXACT_PAYLOAD_SCREEN_V1.md/.tsv`; `EVIDENCE/EL19A_M4R_UWORD_TARGET_CALLER_TRACE_V1.md/.tsv`; `EVIDENCE/EL19A_M4R_UWORD_RESULT_CONSUMER_TRACE_V2.md/.tsv`.

## 4. Core subsystem checklist — dispositions and precise remaining limits

All original core prerequisite investigations WO90040, WO90041, WO90042 and WO90085 are CLOSED. The later Track-2/Track-1 subsystem batches are reconciled below.

| Area | Current disposition | Remaining boundary / independent owner |
|---|---|---|
| Ignition / timing | WO90040 and WO90085 closed; V6 ignition family restored and current release retains its supported presentation | No physical spark-angle/coil endpoint or degree-valued strategy is claimed where target evidence does not establish it |
| Fuel / transient / injector | WO90041, WO90221 and WO90227 closed; V12 removes two donor-only labels while preserving raw/provisional cells | No target-proven K multiplier, injector deadtime/latency, pulse-width, fuel quantity or AFR endpoint; WO90094 separately retains the unresolved FFFF1C7A feeder |
| ETC / torque / dashpot | WO90042 and WO90231 closed; general Q15/torque-ratio promotions are rejected; `0x0CD56` keeps only its target-proven signed raw offset representation | No generic torque-percent conversion; separate VSL/rev-limit map sink work remains in WO90228 |
| VTC / cam phasing | WO90223 and WO90229 closed | No convergent target-side cam-angle map/query/consumer identity; the conflicting donor labels for `0x0EEDE` remain hypotheses |
| MAF / airflow | WO90229 closed | No proven g/s transfer function or physical endpoint; `0x10F8A` and associated UWORD paths remain raw |
| Coolant / IAT / sensor curves | WO90229 closed; `0x0F406` is an NTC lookup and the existing provisional raw−50°C display is retained; AN27/AN31 are MCU inputs, not vehicle sensor identities | Board AVref, fitted wiring/sensor identity and the alternate `FFFF9B20+0` source remain unresolved; no unsupported voltage/temperature scaling transfer |
| Battery voltage / cranking / warmup | Reviewed by WO90227 | No proven battery-voltage-indexed injector-latency or cranking/warmup fuel table |
| RPM / vehicle-speed limiting | WO90228 remains IN_PROGRESS | The 43-root cohort still has first-consumer/source/sink gaps; the verified PID-0C feedback path is not a demonstrated rev-cut actuator; no target-verified VSS query or VSL endpoint |
| Idle / QDSPT | Existing E678/E688/EFA4 reader/query and source traces reused | Query is timer-capture-derived reciprocal index; actual physical event/timebase and RPM mapping are not established |

The 0x0E974 root formerly left open by WO90228 is now closed separately by WO90141 V3: three target readers, the common gated ATU-II ICR0A-derived query lineage and the first result/state consumers are traced. The earlier WO90228 text that says WO90141 is still in progress is superseded for this root only; WO90228's other residuals remain active. No limiter or cam semantics are inferred from the 0x0E974 capture-derived index.

## 5. Current additive definition and validation

The active additive line has advanced from the original V6 baseline through V7–V12. The current checked-in `EL19A_SH7058_tunable_v12.xml` has **346 table roots, 364 axes and 710 inline scaling declarations** (V12 manifest records 328 raw roots and 18 non-raw roots). The 16 structurally established raw/provisional additions from the 50-row reconciliation are preserved. V12 also removes unsupported donor-only titles at `0x0E424` and `0x0F10E` without changing their cell data or scaling. Earlier V6/V8 baselines and the conservative release line remain immutable.

**Validation readback:**
- Actions run `47729245768` completed with overall conclusion FAILURE, but each V8, V9, V10, V11 and V12 target-ROM XML audit step passed; the V12 check reported errors=0, swapped=0 and valid=True. The RomRaider XML exporter regression step also passed (22 tests).
- The only failed step in that run was “Validate work-order registry”.
- Inbound-reference audit run `47729245702` passed.
- Metadata/registry run `47729245699` failed on the same unrelated invalid `WO90199.md` metadata state `COMPLETE`. This parent closeout does not claim that the repository-wide registry is green.
- RomRaider desktop GUI import is not verified. No claim of a fully green scanner/workbench suite or GUI validation is made.

No XML, ROM, LST, A2L, workbook, scripts, scanner tools, Findings index or other active worker's file is changed by this closeout. It only consolidates published evidence and closes the parent work-order lifecycle.

## 6. Remaining independently owned work — preserved, not cancelled

The finite-space inventory and V12 raw/provisional release are complete as a parent deliverable. The following exact boundaries remain in existing independent work orders:

- `WO90228` — rev-limiter / vehicle-speed-limiter 43-root residual trace, still IN_PROGRESS.
- `WO90094` — FFFF1C7A feeder provenance for OBD PID 0x44, still IN_PROGRESS under its existing owner.
- `WO90203` and `WO90204` — remaining dynamic-root traces for `0x10BAE` and `0x10BC8`, still IN_PROGRESS under their existing owner.
- `WO90146`, `WO90148` and `WO90149` — reports contain bounded-closed technical findings, but their structured metadata remains IN_PROGRESS; this is a status/readback reconciliation item, not authorization to change another worker's records.
- `WO90199` — structured status COMPLETE is invalid and its closeout remains unverified; preserve the current owner and do not treat it as closed.

The 36-root M4R semantic-transfer quarantine remains a deliberate hold. Unresolved physical units, board wiring, external capture/timebase facts and distant actuator functions stay as explicit raw/provisional boundaries, not omissions from the inventory. The flat work pool means these child work orders can continue independently after the parent closes; parent closure does not imply their completion.

## 7. Final disposition

**WO90043: CLOSED — BOUNDED COMPLETE.** The full 3,708-byte EL19A/EL13A difference is partitioned and accounted; all 168 unmapped-target records and the separate 129-root roster have explicit disposition; the 50-row uncatalogued-table census and 97-row scalar census are reconciled; the V7 86-root dynamic population is enumerated and assigned; the 36-root M4R cross-architecture hold is validated; core subsystem work has either produced an additive raw/provisional V12 definition or a precise, separately owned boundary.

**Findings disposition: RECORD_ONLY.** This parent checkpoint consolidates existing technical evidence and lifecycle state; it makes no new physical semantic or scaling claim and therefore creates no new FND/REC record.
