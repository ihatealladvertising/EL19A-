# EL19A SH7058 Tunable V8 — Two-Tier integration checkpoint

**Status:** CURRENT — WO90220 bounded release-acceptance scope closed; V8 remains the working tunable definition with unresolved raw/provisional semantics retained, 2026-12-06  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source definition: `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml`
- Source V7 Git blob: `88ef1f4490a7ca061d822a341d8183556df34e52`
- V8 definition: `CALIBRATIONS/EL19A_SH7058_tunable_v8.xml`
- V8 Git blob after axis corrections, consensus promotions, WO90221 coolant plausibility and WO90222 Tier-B increment: `1e9b9d5ba8b9d66c22bfcbbffd505921aa405047`
- Work order: `CONTROL/WO90220.md` (CLOSED / BOUNDED COMPLETE; owner `chatgpt-integrator-wo90220-20261206` retained)

## Structural and scaling inventory

| Measure | V7 baseline | V8 current checkpoint |
|---|---:|---:|
| Calibration roots | 321 | 330 |
| Child axes | 348 | 352 |
| Inline scalings | 669 | 682 |
| Root data using `Raw_*` | 311 | 310 |
| Root data using non-raw scaling | 10 | 20 |
| `[P]` / `[SH7058-CONSENSUS]` roots | 72 | 79 |
| Consensus/provisional roots still raw-scaled | 71 | 69 |
| Consensus/provisional non-raw roots | 1 | 10 |

The V7 root inventory is preserved. V8 first added the reader-confirmed soft-threshold companion `0x0EDA0` and separate four-entry floor table `0x0F02C`; the latest WO90222 Tier-B increment adds seven more target objects, bringing the working root count to 330. V8 contains the consensus title/category promotion at `0x0DE6E`, target-proven X/Y pointer corrections at `0x0CD56` and `0x11FC4`, the NTC output-scaling promotion at `0x0F406`, the provisional raw−64 degree display at `0x09B2E/0x09C2E/0x09DAE`, the coolant plausibility reclassification at `0x0ED64/0x0EDA0`, the `0x0F02C` lower-floor lookup, and comments/provenance for **63 closed Tier-A trace reports**. Coolant threshold and floor cells remain raw. The `0x0ED64/0x0EDA0` query coordinates stay raw; the floor table has only a static 0..3 index. No Celsius or physical bin conversion is applied. V8 has 310 raw-scaled roots and 20 non-raw roots; 79 roots are provisional/consensus (69 raw, 10 non-raw). The separate `0x0DE6E` donor-degree conversion remains excluded because it is an AXIS_PTS used reciprocally as data/axis in the target.

## Closed Tier-A evidence folded into V8

### WO90147 — target threshold at 0x083B8

- Evidence: `EVIDENCE/EL19A_WO90147_TRACE_V1.md`, Git blob `863702f62b34445abda2b9aaa85cd63f55553a22`.
- Direct U8 read at PC `0x09BF4C`; the raw target byte is `0x14`.
- The producer/gate context and first meaningful consumer semantics remain unresolved; no physical unit is assigned.
- V8 keeps `Raw_UBYTE` and adds an adjacent XML comment linking the trace.

### WO90154 — eight-entry response vector at 0x0E590

- Evidence: `EVIDENCE/EL19A_WO90154_TRACE_V1.md`, Git blob `5125f4869b251af93d59363debab264316f9dd84`.
- Target trace confirms an eight-entry U8 vector read through `sub_22DF8`, queried from U8 RAM `FFFF84B8`.
- V8 retains the existing eight-point raw query grid `0, 32, ..., 224`; the physical query domain and result consumer remain unresolved.
- V8 keeps `Raw_UBYTE` and adds an adjacent XML comment linking the trace.

No Tier-A WO status, owner, assignment or record-only guardrail was changed. Only the closed trace results above were consumed in this checkpoint. Continue to fold additional Tier-A results after their evidence files and closed WOs are read back from `main`.

## Consensus promotion added in this checkpoint

- **`0x0DE6E` — `[SH7058-CONSENSUS] mADVPIAT candidate`:** promoted from generic raw title/category using the exact non-constant 16-byte payload match to V6 `mADVPIAT` at `0xC882` and Juke `mADVPIAT` at `0x11569`. Both same-architecture donor declarations identify UBYTE AXIS_PTS, and EL19A target evidence independently shows `0x0DE6E` is part of a reciprocal data/axis pair with `0x0E2ED` (FND-000022 / REC-000025). Category is provisional ignition-advance / intake-air relationship; `is_target_proof=false`. **Cell scaling remains `Raw_UBYTE`**; donor `deg` conversion is not transferred. Do not rename `0x0E2ED` `mPIADVAT`: its target payload differs from the Juke donor curve.



## NTC output conversion consensus promotion — 0x0F406

V8 now displays the target 32×1 UBYTE curve at `0x0F406` using `NTC_Temperature_C_RawMinus50` (`x-50` Celsius, inverse `x+50`). The promotion is supported by the EL19A target NTC normalization path (WO65056/WO65057; FND-000006) and convergent same-architecture V6/X12C SH7058 `mTTWN` declarations with the same raw-minus-50°C COMPU_METHOD (WO65134/WO65175). It is a working consensus conversion, not target proof: provenance retains `is_target_proof=false`.

The target grid remains the fixed raw query coordinates `0,8,...,248`. The V6 donor mV grid is not transferred; actual board AVref is unresolved and WO65182 shows the nominal-5V arithmetic is 156.25mV per eight-count interval, not exactly 160mV. AN27/AN31 coolant-vs-IAT channel identity remains unresolved; donor payload identity was not verified. The table title therefore says “mTTWN-compatible; sensor role unresolved” and does not claim coolant or intake-air identity.

Evidence dossier: `EVIDENCE/EL19A_V8_CONSENSUS_PROMOTION_NTC_0F406_V1.md`.

## Newly closed Tier-A trace intake — 2026-12-06

The first V8 bridge captured 16 closed reports. A later live read through main expanded the closed set to 34 matching CLOSED WO/report pairs; 18 additional reports (WO90151–WO90153 and WO90205–WO90219) were read back and folded as comments/provenance to the relevant existing V8 roots. WO90216 is represented only by its final CLOSED report; report files for WO90146/148/149 remain excluded because those WOs are IN_PROGRESS. All Tier-A assignments remain RECORD_ONLY and their lifecycle fields were not edited.

Intake matrix and evidence pins: `EVIDENCE/EL19A_V8_TIER_A_TRACE_INTAKE_V1.md`.

## Consensus and unit boundaries preserved

- **Ignition family `0x09B2E/0x09C2E/0x09DAE`:** V8 now applies a `[P]` `COMP_0245` raw−64 degree display convention from convergent V6 and X12C/Juke SH7058 16×16 UBYTE ignition/advance map families. The transformation is full-byte reversible (`x-64` / `x+64`) to preserve bit7 on write-back. The target RPM/load axes and all three separate map placements remain intact. This is a provisional consensus display, not target proof: WO90063 still shows intermediate target values and does not prove a final spark-advance/actuator endpoint; bit7 meaning and exact map subtypes remain unresolved. Provenance is `is_target_proof=false`.
- **`0x0DE6E` / `mADVPIAT`:** promoted as a provisional same-SH7058 consensus label and functional category, with `is_target_proof=false`; raw UBYTE values retained and donor `deg` units not transferred.
- **Fuel / K-mult / injector latency:** `EVIDENCE/EL19A_WO90041_RESIDUAL_SCOPE_AUDIT_V1.md` does not establish injector pulse width, fuel quantity, target AFR, K-value or injector dead-time. The transient lookup families remain candidates; do not use donor labels as target proof or repeat the completed negative scans. WO90221's bounded Tier-B review is CLOSED; do not repeat its completed negative searches without new evidence.
- **M4R:** no EMS3110 `id_knks_thd_add` shape-only label, scaling or conversion is imported.

## Tier-B WO90221 — fuel residual review and coolant plausibility correction

The target reader findings FND-000018 / REC-000022 positively contradict the previous `0x0ED64` fuel-cut label. V8 now represents `0x0ED64` as a `[P]` strict coolant-temperature plausibility threshold and adds the directly read `0x0EDA0` soft-threshold companion. Both are 16×1 UBYTE raw curves read by `sub_22E10` on U8 `FFFF84B8` (rescaled AN27 NTC coolant-temperature image), with the `sub_22E10` coordinate sequence `0,16,...,240`. The strict/soft results feed `FFFF34D2.bit6` and a 0/1/enum-state verdict path; no fuel, injector or spark actuator endpoint is reached (FND-000018; REC-000022; WO65822; WO65831).

`0x0EE68` and `0x0F01C` are the companion coolant-temperature-indexed curves read by `sub_48D2E` on the same `FFFF84B8` query; their current raw scalings remain. Their V8 axis captions now record the actual raw query cell while leaving the physical Celsius mapping unresolved. The separate 4-entry bin-floor object `0x0F02C` is included in V8 as a raw UBYTE lookup with static indices 0..3 and values 38/48/54/62; its physical bin selector remains unresolved.

`0x0A552` remains the existing SH7058-consensus fuel-compensation multiplier candidate with its working `Data_Pct_x0p78125` presentation; it is not stripped back to raw. The neutral 128=100% display remains a candidate scaling, not proof of injector PW, fuel mass or target-AFR output. The other selector/blend/transient families, 0x0C0D6 sink, K-multiplier, and injector-latency candidates remain raw/provisional where the evidence does not converge on a fuel-specific endpoint.

Detailed address-by-address reconciliation: `EVIDENCE/EL19A_WO90221_FUEL_RESIDUAL_RECONCILIATION_V1.md`.

## Reader orientation reconciliation and direct axis corrections

The first pinned audit reported 14 reader-orientation mismatches. Reconciliation showed that 12 were representational differences between the prior reader export's helper argument order and the target-side X/Y dimension crosswalk. Their XML axis addresses already matched the V2 map × dimension × reader register; those tables were not transposed.

Two were genuine X/Y placement errors in the V7-derived XML and were corrected in V8:
- `0x0CD56`: X=`0x0FEC0` UWORD / R6 column; Y=`0x0E2C9` UBYTE / R5 row.
- `0x11FC4`: X=`0x129EE` UWORD / R6 column; Y=`0x128AE` UBYTE / R5 row.

Both assignments are directly established by WO90091 and its V2 LST reconciliation. No cell payload, cell scaling, numeric axis values or table geometry was altered. The physical query-domain units remain unresolved.

A V8-specific normalized reader source was added at `CALIBRATIONS/EL19A_SH7058_tunable_v8_reader_source.json` (blob `3915ec189866db35479f6d4a31cd2bd8bcc829f2`). It contains 14 X/Y-normalized reader records; the two direct WO90091 records are explicitly distinguished from the 12 V2 crosswalk-normalized records. The original M4R reader source and its overlay are unchanged.

## Two-Tier execution state

- **Tier A:** `WO90146–WO90219` remain local `RECORD_ONLY` / no-XML micro-traces. Open and in-progress records are not cancelled, duplicated, edited or used as blockers.
- **Tier B:** `WO90220` is IN_PROGRESS; `WO90221` is CLOSED — BOUNDED COMPLETE; `WO90222` is IN_PROGRESS under `chatgpt-integrator-wo90222-20261206`; `WO90223` remains OPEN and globally claimable. No `depends_on` execution gates were introduced.
- `WO90221`: Fuel / K-multiplier / injector latency.
- `WO90222`: Rev/speed limiters and the 97 EL13A-diff scalars.
- `WO90223`: VTC / MAF and CVT applicability pruning.

## Required validation

A dedicated workflow `.github/workflows/el19a-tunable-validation.yml` has been added to run:
1. `python3 tools/nissan_sh705x_workbench.py xml-audit --xml CALIBRATIONS/EL19A_SH7058_tunable_v8.xml --rom "$RUNNER_TEMP/VERSA_f501_pinned.bin" --reader-source CALIBRATIONS/EL19A_SH7058_tunable_v8_reader_source.json --json-out "$RUNNER_TEMP/el19a-v8-xml-audit.json"` — assert `errors=0`, `swapped=0`, `valid=True`.
2. `python3 -m unittest tools/test_romraider_xml_export.py`.
3. `python3 tools/wo_registry.py validate`.

**Validation status:** PASS — current V8 blob `57c5057010b016c848c236ccd24cb1b21fbe9039` validated in GitHub Actions run [47672024072](https://github.com/ihatealladvertising/EL19A-/actions/runs/47672024072) on `main` HEAD `cc082a92eab151896052d21a1b6944fe3cef9c2c`. Audit: 323 tables, 350 axes, `errors=0`, `swapped=0`, `valid=True`; XML-export tests PASS (22); work-order registry PASS. Revalidate after every later V8 or Tier-B change.

## WO90221 residual fuel subsystem increment — 2026-12-06

The Tier-B fuel work corrected `0x0ED64` from the contradicted Fuel Cut Bosch identity to a strict coolant-temperature plausibility threshold, and added its directly read soft-threshold companion `0x0EDA0`. Both remain raw UBYTE on the `FFFF84B8` coolant-query coordinate grid; no physical Celsius scale is assigned. The related `0x0EE68` and `0x0F01C` raw curves retain their query-proven coolant-temperature captions. `0x0A552` keeps its working multiplier display, with `is_target_proof=false`; no injector PW/fuel-mass/target-AFR endpoint is proven. Remaining table and scalar boundaries are recorded in `EVIDENCE/EL19A_WO90221_FUEL_RESIDUAL_RECONCILIATION_V1.md`. WO90221 is CLOSED — BOUNDED COMPLETE; K-multiplier/injector-latency and fuel-quantity endpoints remain explicitly unresolved.


## Expanded Tier-A ingestion — latest main readback

Current integration snapshot before publication: `fa7817c2bd99e961bd49a177fe3952d94cb83bce`. The intake now covers **34 CLOSED Tier-A reports**, including 18 additional closures since the original 16-report V8 bridge. The complete address-by-address intake and evidence blob pins are in `EVIDENCE/EL19A_V8_TIER_A_TRACE_INTAKE_V1.md`.

The added traces establish additional target reader callsites, helper pairs, query RAM/argument facts, branch/result-store facts and several table-to-table relationships. They do **not** establish physical engineering units or complete table semantics. All such roots remain raw/provisional; no unearned axes or units were imported. In particular:

- WO90205 proves `0x10BD8` contains a strictly ascending UWORD breakpoint sequence 100..1600 paired with `0x10BC8`; the misleading `NON-MONOTONIC` title tag is corrected to `MONOTONIC BREAKPOINT VECTOR`. Its cells remain Raw_UWORD and no physical unit is assigned.
- WO90206, WO90208, WO90209, WO90212, WO90213, WO90214, WO90215 and WO90216 provide bounded payload excerpts shorter than the existing V8 object extents. V8 geometry is deliberately preserved pending extent-level reconciliation; the XML comments record each mismatch rather than silently resizing tables.
- WO90213 and final CLOSED WO90216 establish a seven-call `sub_2319C` pairing between `0x128FE` and `0x12D58`, with r4/r5 argument roles swapping between calls. No fixed main/breakpoint orientation or physical axis unit is assigned.
- WO90215 records an exact payload match between `0x12B5E` and `0x10ECA`, and between `0x12B7E` and `0x105DC`; logical alias versus separate copy remains unresolved.
- Grouped WO titles are not treated as proof for unreported companion roots: WO90209's report covers `0x10EEA`, not `0x10F2A`; WO90213's report covers `0x128FE`, not `0x12C7E/0x12CBE`.

No Tier-A WO status, owner, assignment or RECORD_ONLY/no-XML instruction was edited. No Tier-A trace caused a scaling or functional category promotion. The only non-comment XML metadata correction is the directly contradicted `0x10BD8` monotonicity tag; no table geometry, axes, cell payload or scaling changed.


## Post-intake validation — 2026-12-06

<https://github.com/ihatealladvertising/EL19A-/actions/runs/47675287491> completed **SUCCESS** on commit `66f8d97b7c277ea67fe26de67bbf1e05031aad8f`, validating exact V8 XML blob `57c5057010b016c848c236ccd24cb1b21fbe9039`.

- Target ROM identity check: PASS; 1,048,576-byte pinned image with SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- `tools/nissan_sh705x_workbench.py xml-audit`: **323 tables, 350 axes, errors=0, warnings=140, unavailable=0, valid=True**; enforced orientation result **swapped=0**.
- `python3 -m unittest tools/test_romraider_xml_export.py`: **PASS — 22 tests**.
- `python3 tools/wo_registry.py validate`: **PASS**.
- The audit JSON artifact was uploaded by Actions as artifact ID `15998507151`.

This run supersedes the earlier V8-only validation checkpoint for the 34-closure intake XML blob. The exact XML hash above is the validated output; no geometry or cell-scaling change was made in the intake increment.


## Tier-B WO90220 increment — provisional ignition degree scaling

The current V8 XML now uses `P_Ign_Degrees_RawMinus64_Bit7Preserving` for `0x09B2E`, `0x09C2E` and `0x09DAE`. V6 SH7058 `mMADVTRMC/H/R` and X12C/Juke SH7058 `mMTRACEMH/MR` / MBT-trim families converge on `COMP_0245 = raw - 64 deg` for 16×16 UBYTE ignition/advance tables; target structure, reader family and axes correspond. The category/name remains a candidate-family label; no Cold/High-Octane/High-Detonation subtype is assigned.

The display and inverse are the full-byte pair `x-64` / `x+64`, preserving bit7 instead of masking it during a write. Bit7 meaning is unresolved; high-bit values are not independently certified physical degree quantities. Target-side WO90063 still limits the conclusion: the map result is an intermediate term, and final spark advance / actuator endpoint is not proven. This is a working consensus display only (`is_target_proof=false`), following the active Dec 5 Shift Tier-B rule. The prior raw-only recommendation in the first WO90220 checkpoint and REC-000045 remains preserved as historical evidence, but is superseded for the current V8 display policy by this Tier-B increment.

Evidence dossier: `EVIDENCE/EL19A_V8_IGNITION_P_DEGREE_PROMOTION_V1.md` (blob `91fbffc6f529e30d3d8795c4f0db6e03909be24a`).

### Updated structural inventory

| Measure | V7 baseline | V8 after ignition consensus |
|---|---:|---:|
| Calibration roots | 321 | 323 |
| Child axes | 348 | 350 |
| Inline scalings | 669 | 673 |
| Raw-scaled roots | 311 | 309 |
| Non-raw-scaled roots | 10 | 14 |
| [P]/consensus roots | 72 | 75 |
| [P]/consensus roots raw-scaled | 71 | 70 |
| [P]/consensus roots non-raw | 1 | 5 |

The three cell-scaling changes do not alter ROM bytes, table geometry, axes, or bit7. Prior successful V8 validation run 47675287491 applies only to XML blob `57c5057010b016c848c236ccd24cb1b21fbe9039`; the new XML blob `93157454000d2dad73558b7b63b6638d7aec9c18` is **pending** its own mandatory validation. Do not treat this increment as accepted until the dedicated validation workflow passes all three required commands.


## Validation of Tier-B ignition increment — 2026-12-06

GitHub Actions run [47676481700](https://github.com/ihatealladvertising/EL19A-/actions/runs/47676481700) completed **SUCCESS** on commit `66244ebb4efe0da05e968def32467c1f9e4f97b1`, validating exact V8 XML blob `93157454000d2dad73558b7b63b6638d7aec9c18`.

- `tools/nissan_sh705x_workbench.py xml-audit`: **323 tables, 350 axes, errors=0, warnings=140, unavailable=0, valid=True**.
- Enforced orientation result: **errors=0, swapped=0, valid=True**.
- `python3 -m unittest tools/test_romraider_xml_export.py`: **PASS — 22 tests**.
- `python3 tools/wo_registry.py validate`: **PASS**.
- Audit report artifact ID: `15999355986`.
- Target ROM identity check: PASS for the pinned 1 MiB EL19A image and expected SHA-256.

The new ignition scalings and their inverse have a 256/256 full-byte round-trip by construction. The three target axes, dimensions and placements were unchanged. Consensus provenance remains `is_target_proof=false`.

## Current-main WO90220 snapshot — 2026-12-06

V7 baseline remains **321 roots / 348 axes / 669 inline scalings / 311 raw / 10 non-raw**. Current V8 is **323 roots / 350 axes / 673 inline scalings / 304 raw / 19 non-raw**, with 80 `[P]` / `[SH7058-CONSENSUS]` roots (70 raw, 10 non-raw). Current XML blob: `93157454000d2dad73558b7b63b6638d7aec9c18`.

The latest completed Tier-A closed-report intake is 34/34 readbacks; open/in-progress Tier-A items remain unmodified. Current Tier-B state: WO90220 IN_PROGRESS (V8 integration), WO90221 CLOSED / BOUNDED COMPLETE, WO90222 IN_PROGRESS under its existing separate owner, and WO90223 OPEN. WO90223 was not claimed because WO90220 remains the P0 V8 integration priority.

Validation: run 47676481700 passed against the exact V8 XML blob above; run 47676634299 also passed on the synchronized documentation commit. The successful XML audit returned 323 tables, 350 axes, errors=0, warnings=140, unavailable=0, swapped=0, valid=True; exporter tests 22/22 PASS; work-order registry PASS.


## Current-main release provenance reconciliation — 2026-12-06

The V8 release manifest is now pinned to the live calibration interpretation and inventory authorities read back from `main`:

- **Findings index:** `FINDINGS/INDEX.md`, revision **FND-000079 / REC-000081**, Git blob `0bbcff5562e8a86c4fd21a14bf457d0b037e9bb8`. This is the current index revision; object-level interpretation remains governed by its linked current FND/REC records.
- **Calibration inventory:** `WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V58_WO65114_ThinReferenceCloseout_2026-11-21.xlsx`, Git blob `58f0599c45fc7ee032d55110d186d7a846a02234`, 1,355,957 bytes, 149 sheets, SHA-256 `a1cf31ef7c08613df0b63dec6d14683a438ceb57502f283e028d9d789c37c763`. `CALIBRATIONS/README.md` identifies V58 as current; V53–V57 are historical, while `candidate_register.csv` and `discovered_tables_catalog.csv` are not complete release inventories.
- **Build-gate authority:** `FINDINGS/README.md`, Git blob `7f731af1dd8525a8e6b543d79cf24f920202d875`, together with `CALIBRATIONS/README.md`, Git blob `e6798bbdc25ce1ac668b65c86ba7aa6d7c262523`. The manifest records the required reconciliation of affected findings, representation-critical fields, conversions, object-level finding links, and established/raw-provisional/excluded dispositions. CI remains `.github/workflows/el19a-tunable-validation.yml`.
- **Lifecycle metadata correction:** the nested Tier-B snapshot now records WO90221 as CLOSED / BOUNDED COMPLETE, consistent with the current WO90221 record and the detailed `tier_b_review` section. WO90220 remains IN_PROGRESS; WO90222 remains independently IN_PROGRESS; WO90223 remains OPEN.

### Interpretation boundary retained

The three ignition maps `0x09B2E/0x09C2E/0x09DAE` retain the full-byte reversible `x-64` / `x+64` provisional SH7058 consensus display. Their JSON provenance remains `is_target_proof=false`. This is not a claim that target execution produces final spark advance: WO90063 still establishes only an intermediate lookup result, and bit7 meaning, exact map subtype and final actuator endpoint remain unresolved. No V8 XML bytes or table geometry were changed by this documentation reconciliation.

**Release status remains IN_PROGRESS.** This reconciliation fixes provenance and manifest consistency; it does not close WO90220 or imply that the outstanding WO90222/WO90223 integration and final acceptance are complete.


## Current-main Tier-A intake extension — 2026-12-06

- Verified source main HEAD before this increment: `faa7b5d3b0a67fbd80bbd21d8ac670181d21d173`.
- Latest closed-report census: **45/45 CLOSED WO/report pairs** (previously 34; 11 new pairs: WO90150 and WO90183–WO90192).
- Updated intake register: `EVIDENCE/EL19A_V8_TIER_A_TRACE_INTAKE_V1.md` now includes each new report and its exact report-blob SHA.
- The 17 corresponding V8 object placements receive comments only. No Tier-A lifecycle state, owner or assignment was changed; local `RECORD_ONLY` / no-XML boundaries remain intact.
- Structural representation remains **323 roots / 350 axes / 673 inline scalings / 309 Raw_* / 14 non-raw**. The intake adds no table, axis, dimension, data or scaling changes.
- Extent/geometry caveats explicitly retained: WO90183 roots 0x0F2A6/0x0F39E, WO90184 root 0x0F4C2, and WO90188 root 0x0FC90 have 16-byte report excerpts while the current V8 entries are 8-point curves; WO90185 also reports an alternate lookup base 0x0F52E around the current 0x0F536 entry. These are not silently reconciled by shape or guessed geometry; current XML structure remains unchanged pending a discriminating review.
- WO90146/WO90148/WO90149 remain IN_PROGRESS despite inconsistent prose body status; WO90193–WO90204 remain IN_PROGRESS. None were treated as closed or ingested.
- WO90150 reciprocal lookup provenance remains structural only: retain provisional mADVPIAT title with Raw_UBYTE at 0x0DE6E and keep 0x0E2ED raw. WO90187 confirms result destinations but does not supply physical function/units. No new consensus conversion is justified by these RECORD_ONLY traces.
- **Disposition:** Tier-A ingestion is current to the verified source census; Tier-B execution continues independently. WO90220 remains IN_PROGRESS; WO90221 remains CLOSED / BOUNDED COMPLETE; WO90222 remains independently IN_PROGRESS; WO90223 remains OPEN.


## Live-main Tier-A extension — WO90193 (2026-12-06)

- Source main HEAD: `d37bb0df55869a7b9628b5392c7cb9a6332ec5b9`; WO90193 and its report are CLOSED and read back.
- Closed Tier-A census now **46 report/WO pairs**; report blob `8d6203bde2659cb9b0d2eba5856adf7faa1873f8`.
- V8 root `0x102FC` receives a target-side reader/result comment only. Its 16-entry UWORD_BE geometry and Raw_UWORD scaling are unchanged. The adjacent word at `0x1031C` is outside extent and the helper's top-end zero fraction prevents it contributing.
- Query producers / physical meaning remain unresolved; no units, donor semantics or cell conversion promoted. All Tier-A lifecycle and owner fields remain untouched.


**Latest V8 / Tier-A pins after WO90193:** V8 XML blob `33f995d41f6b94c2b0a39ce4da43b4d2b1159696`; Tier-A intake markdown blob `17d706a8ed2dfe5e738b1a5fa023ab7c2c69467a`; cumulative closed intake **46/46**. XML structural counts remain 323 roots / 350 axes / 673 inline scalings / 309 raw / 14 non-raw. Validation of the current XML blob is pending.


**Machine-readable intake reconciliation:** the V8 JSON manifest carries all 46 closed WOs, 44 newly ingested report records plus the two previously folded roots, and the matching 46-entry closed-ID/report census.


## Final validation readback for the 46-report V8 increment — 2026-12-06

- Exact V8 XML blob: `33f995d41f6b94c2b0a39ce4da43b4d2b1159696`.
- Validation commit: `b8e6c19d1103fadbf71cb2aec058a25abe02fe08`.
- **EL19A Tunable V8 Validation:** run **47694233857 — SUCCESS**. Steps passed: exact pinned ROM identity, `xml-audit`, enforcement of `errors=0`, `swapped=0`, `valid=True`, `python3 -m unittest tools/test_romraider_xml_export.py`, and `python3 tools/wo_registry.py validate`.
- **Work-Order Metadata Validation:** run **47694233970 — SUCCESS**.
- **Work-Order Inbound Reference Audit:** run **47694233905 — SUCCESS**.
- Structural audit: **323 tables / 350 axes**, zero XML errors, zero swapped objects, valid true. Exporter tests and work-order registry validation both passed.
- The validation applies to the exact XML blob above. This manifest/WO checkpoint update does not alter XML bytes or the validated V8 XML blob.


## Tier-B throttle-flow potential family promotion — 2026-12-06

**Disposition:** four existing V8 objects promoted to provisional `[P]` / `[SH7058-CONSENSUS]` display names and units. `is_target_proof=false` remains in all four JSON provenance records.

| EL19A address | Donor symbol | Target role retained | V8 display |
|---|---|---|---|
| `0x10EEA` | `mTTGADNV` | Reciprocal main-vector / breakpoint vector | `x*3.90625e-11` cm**2/rp |
| `0x1100A` | `mTTQH0ST` | Main vector, reciprocal breakpoint use | `x*0.001525879` % |
| `0x10F2A` | `mTTGADNVH` | Reciprocal main-vector / breakpoint vector | `x*6.25e-10` cm**2/rp |
| `0x1104A` | `mTTQH0STH` | Main vector, reciprocal breakpoint use | `x*0.001525879` % |

**Why this crosses the Tier-B consensus threshold:** V6 SH7058 and Juke/X12C SH7058 A2Ls independently declare matching 32-point UWORD curves and their AXIS_PTS partners, with the same raw payloads, widths, units and numerical conversion coefficients. The EL19A target payloads match each named donor payload byte-for-byte, and its `sub_22FAC` call records pair the exact addresses with the matching main/breakpoint register roles. CF48D contributes compatible family-name corroboration for the two curve vectors; it does not contribute their scaling definitions.

**RAT_FUNC direction handled correctly:** ASAM specifies `COEFFS` as physical-to-internal, `INT=f(PHYS)`. The RomRaider display is the inverse: the curves use `x*0.001525879` %, the low-flow axis uses `x*3.90625e-11` cm**2/rp, and the high-flow axis uses `x*6.25e-10` cm**2/rp. Write-back expressions are the corresponding reciprocal divisors. See <https://www.asam.net/standards/detail/mcd-2-mc/wiki/>.

**Limits preserved:** the EL19A target uses both vectors in reciprocal lookup directions; V8 retains both linked table views rather than describing either vector as axis-only. Query producers, first meaningful response consumers and actuator/physical endpoint remain unresolved. WO90209 reports only the 0x10EEA first call prefix; WO90212 reports only the 0x1100A first call prefix. The 32-point full extents and exact payload identities come from the independent WO65324 crosswalk and Stage-3 target inventory; neither Tier-A report is overclaimed for the other addresses. No M4R EMS3110 lead is used.

Evidence dossier: `EVIDENCE/EL19A_V8_THROTTLE_FLOW_POTENTIAL_PROMOTION_V1.md`.


## Current-main inventory and validation — throttle-flow family promotion

**V8 XML blob:** `6f8d15630a7362ff465d9256b2bf40cd55d35de9`  
**Promotion dossier blob:** `547de1d451e222b2f2d0111ba3e1074264e80e07`  
**Validation commit:** `4bc15221d3f7e40b40c00265b2a57c63bbecea61`

| Measure | V7 baseline | V8 current |
|---|---:|---:|
| Calibration roots | 321 | 323 |
| Child axes | 348 | 350 |
| Inline scaling elements | 669 | 673 |
| Raw-scaled roots | 311 | 305 |
| Non-raw-scaled roots | 10 | 18 |
| [P]/consensus roots | — | 79 |
| [P]/consensus raw-scaled | — | 70 |
| [P]/consensus non-raw-scaled | — | 9 |

The four additional non-raw roots are the reciprocal throttle-flow potential family: `0x10EEA`, `0x10F2A`, `0x1100A`, and `0x1104A`. Their target geometry and payload bytes were unchanged. All four JSON provenance records keep `is_target_proof=false`.

**Validation:** EL19A Tunable V8 run **47696061832 — SUCCESS**; Work-Order Metadata Validation run **47696061779 — SUCCESS**; Inbound Reference Audit run **47696061792 — SUCCESS**. The exact XML audit returned **323 roots / 350 axes / errors=0 / swapped=0 / valid=True**. The exporter regression test and work-order registry validation passed.


## WO90194 Tier-A intake and mTFLTSP Tier-B consensus — 2026-12-06

- WO90194 is the **47th CLOSED Tier-A report/WO pair**. Existing root `0x1033C` receives a RECORD_ONLY comment only; Raw_UWORD and its non-monotone 16-point geometry are unchanged.
- Existing root `0x0E7D0` is promoted provisionally to same-architecture SH7058 `mTFLTSP`: data display `x*0.000488282`, unit `1`; fixed input grid `0,32,...,224` displays as `x*0.00390625`, unit `1`.
- The mTFLTSP promotion is based on exact 8-byte V6/Juke SH7058 payload identity, matching UBYTE 8×1 declarations, same COMP_0149 coefficient and matching fixed-axis convention. FFFF857A physical meaning and first meaningful result consumer remain unresolved. M4R shape-only similarity is expressly excluded; provenance has `is_target_proof=false`.
- Current V8 structural inventory: **323 roots / 350 axes / 673 inline scalings / 304 raw / 19 non-raw**; **80** provisional/consensus roots (70 raw / 10 non-raw).
- V8 XML blob: `0c528b8ed3f3702217e5c9f52193b9e64a1f7209`; WO90194 report blob: `317b644e2ba23e7e510743b03b088689a9f771b5`; mTFLTSP dossier blob: `94d1cc0f97f2401a67d7dd027a70bff2ec172270`; Tier-A intake blob: `dd53dab95a514f75f86eca8c54e94cf8e6de2997`; JSON manifest blob: `77516c177e219f4f12a0f0e79deeddf626306fe0`.
- Validation is pending on this combined XML increment.


## Validation closeout — WO90194 intake and mTFLTSP consensus increment

- Exact V8 XML blob: `0c528b8ed3f3702217e5c9f52193b9e64a1f7209`.
- Validation commit: `4f0adef01b29fb95f57bfeacceb4b8a8752d1fd3`.
- EL19A Tunable V8 Validation run **47698236819 — SUCCESS**: pinned ROM identity; XML audit; enforced `errors=0`, `swapped=0`, `valid=True`; exporter tests and work-order registry validation passed.
- Work-Order Metadata Validation run **47698236763 — SUCCESS**.
- Work-Order Inbound Reference Audit run **47698236730 — SUCCESS**.
- Audit result: **323 calibration roots / 350 axes / errors=0 / swapped=0 / valid=True**.
- Exporter tests: **22 PASS**. Work-order registry: **PASS**.
- The JSON manifest records the validation against the exact XML blob above. This documentation/checkpoint update does not alter the validated XML.


## Tier-B WO90223 VTC / MAF / CVT applicability review — 2026-12-06

**Disposition:** CLOSED / BOUNDED COMPLETE. Review report: EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.md (blob 6cebb1d2e3e7f774bd4714800aaf4bb93788900b); machine-readable register: EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.tsv (blob 238e1afe85106c0e02192dbd3549179fcf942464).

- VTC: 0x0EEDE remains a target-read 8-point raw UBYTE vector; the query producer/domain and first meaningful consumer remain unresolved, and V6/Juke donor leads conflict. No cam-angle name, degree unit or conversion was added.
- MAF/ISC: no new candidate with a compatible target extent and reader/query path was found. Existing DB20/DC10 disputed and A342/A382 transient-response dispositions remain intact.
- CVT: the paired 5x9 structures and selector/configuration records do not prove CVT-exclusive ownership. WO65347 proves sequential invocation and weighted blending for the D456/D656 and 121C4/123C4 pairs, not an exclusive transmission selector. No CVT-specific XML roots were deleted.
- The V8 XML at this historical WO90223 checkpoint is blob 0c528b8ed3f3702217e5c9f52193b9e64a1f7209; current inventory remains 323 roots / 350 axes / 673 inline scalings / 304 raw / 19 non-raw, with 80 provisional/consensus roots (70 raw / 10 non-raw).
- No Tier-A artifacts or WO90222 were changed. WO90220 remains IN_PROGRESS / P0 pending WO90222 integration and final release acceptance.

The validation record remains tied to exact V8 XML blob 0c528b8ed3f3702217e5c9f52193b9e64a1f7209: run 47698236819 passed the pinned-ROM check, xml-audit (323 tables / 350 axes / errors=0 / swapped=0 / valid=True), 22 exporter tests, and work-order registry validation. The current Tier-B documentation/WO publication triggers the same V8 validation workflow; its result is checked against the new commit separately.


## Post-publication validation — WO90223 closeout — 2026-12-06

- Publication commit: 3af012089bbc128370e6ba8c3ff2553d04b85729.
- V8 Validation run 47701156235 — SUCCESS on exact XML blob 0c528b8ed3f3702217e5c9f52193b9e64a1f7209: 323 tables / 350 axes / errors=0 / swapped=0 / valid=True; 22 exporter tests PASS; work-order registry PASS.
- Work-Order Metadata Validation run 47701156283 — SUCCESS.
- Work-Order Inbound Reference Audit run 47701156273 — SUCCESS.
- No XML bytes changed in WO90223. The current-main validation confirms both the existing V8 definition and this WO90223 bounded-complete handoff.


## Tier-A trace intake extension — WO90168–WO90181 and WO90195 (2026-12-06)

Cumulative closed Tier-A intake: **62 reports**. This increment adds 15 closed reports at existing V8 raw roots, plus the companion axis reference from WO90195: `0x0EA54`, `0x0EA90`, `0x0EB30`, `0x0EB78`, `0x0EBC0`, `0x0EBC8`, `0x0EBD8`, `0x0EDF0`, `0x0EE96`, `0x0EF9C`, `0x0EFFC`, `0x0F082`, `0x0F0DE`, `0x0F0E6`, and `0x1040C` paired with `0x1046C`. All remain raw; comments record target reader/query/output observations only. WO90146, WO90148 and WO90149 remain IN_PROGRESS and are excluded. No Tier-A assignment or lifecycle field was changed. See `EVIDENCE/EL19A_V8_TIER_A_TRACE_INTAKE_V1.md` for report pins and boundaries.

**Current structural inventory:** 323 roots / 350 axes / 673 inline scalings / 304 raw / 19 non-raw. The new comment-only XML blob requires fresh validation; the prior PASS does not carry forward.


### Tier-A intake report pin — 63 closed pairs

- Intake report `EVIDENCE/EL19A_V8_TIER_A_TRACE_INTAKE_V1.md`, exact Git blob: `a9ca83ad5263f8ed0a2cae117c3ef800ac2d30f9`.
- V8 JSON manifest, exact Git blob: `6a464c2205758f60dd500eb8d046559552b63f87`.
- V8 XML remains `4595674ebfc1f18bc97fad28a60e6749ef4e56ec` for this comment-only Tier-A increment; 323 roots / 350 axes / 673 inline scalings / 304 raw / 19 non-raw.


## Tier-A intake extension — WO90196 (2026-12-06)

Cumulative CLOSED Tier-A reports: **63**. WO90196 adds a target trace for value row `0x1061C` and separate axis row `0x0F982`. The sole located call (sub_22F80 at 0x623AA) is supplied by a query path fixed from ROM[0x9270]=0x0C58; target transformations yield query zero, and the result written to U16[FFFF9072] is zero. Two internal readers are located but their invocation ordering is not established. Both rows remain raw. No RPM or other physical unit is assigned. Exact intake report blob: `a9ca83ad5263f8ed0a2cae117c3ef800ac2d30f9`.

Current V8 XML blob: `e0f1c9fbdf5ccc34846363dceffa88ba9ac7ee06`; current manifest JSON blob: `29bdd39bf26744477667e6e1d566813097362755`; counts remain 323 roots / 350 axes / 673 inline scalings / 304 raw / 19 non-raw. Fresh validation is pending for this comment-only XML revision.


## Validation closeout — exact WO90196 V8 XML blob

- XML blob: `e0f1c9fbdf5ccc34846363dceffa88ba9ac7ee06`.
- Validation commit: `a303be1dafc10781ee9c6e88a1ef8637c14f2f45`.
- **EL19A Tunable V8 Validation:** run **47706686507 — SUCCESS**. Target ROM identity passed (1,048,576 bytes; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`). XML audit: 323 tables / 350 axes / errors=0 / warnings=140 / unavailable=0 / swapped=0 / valid=True. Exporter tests: **22 PASS**. Work-order registry: **PASS**.
- **Work-Order Metadata Validation:** run **47706686506 — SUCCESS**.
- **Work-Order Inbound Reference Audit:** run **47706686465 — SUCCESS**.
- XML audit artifact ID: `16011726034`.
- This validation applies to the exact XML blob above. V8 inventory remains **323 roots / 350 axes / 673 inline scalings / 304 raw / 19 non-raw**; 80 provisional/consensus roots (70 raw / 10 non-raw). The 63-report Tier-A intake remains RECORD_ONLY/comment-only.


## Tier-B WO90222 reviewed increment — live-main publication (2026-12-06)

- Source main reviewed: `8f1c456cd462c259ad9e6ed6359baeaa4c4f3895`; frozen 97-row input `INDEX/el19a_vs_el13a_unmapped_targets.tsv`, blob `347a9fd5645607e976743811513100f3496cfbb7`.
- Complete disposition register: `EVIDENCE/EL19A_WO90222_97_SCALAR_DISPOSITION_V1.tsv`, blob `0822986ec74ee209efe0d73e1d1259d97cb16e02`. It contains **97 rows / 97 unique IDs / 97 unique start addresses**, preserves all 15 original input columns including `classification` and `evidence_notes`, and adds nine disposition / interpretation / XML / donor / scaling / confidence columns.
- Review report: `EVIDENCE/EL19A_WO90222_LIMITER_RECONCILIATION_V1.md`, blob `60393f7b5e0dc36da8cfc3a94a2832119bf85555`. Exact starting-address join to the 1,643-row donor crosswalk returns zero matches; this is not a relocated-symbol absence scan.
- V8 XML blob: `1e9b9d5ba8b9d66c22bfcbbffd505921aa405047`.
- Structural inventory: **330 roots / 352 axes / 682 inline scalings / 310 raw / 20 non-raw**; 79 provisional/consensus roots (69 raw / 10 non-raw).
- Added six raw target objects and one target-proven unitless Q16 scaling at `0x093EC` (raw/65536; 0x2000 displays as 0.125). F426 at `0x0F426` is now a generic raw U8[FFFF84B8] lookup; Juke mTTXNEL name/axis/×12.5 RPM conversion is not transferred.
- Limiter review establishes caps/counters/timer-count thresholds, not an engine-RPM or road-speed actuator limiter. No RPM or km/h conversion is introduced.
- Findings index revision FND-000084 / REC-000085, blob `b0e38b7de860cb734bff71ef993a5a972d373930`.
- V8 JSON manifest blob: `414ad67d3536edd8ed855e1dbae1ab0e8eec1862`.
- **Validation is pending** on the exact XML blob above. The prior PASS on e0f1c9… does not carry forward. WO90222 remains IN_PROGRESS / P1 until current XML audit and required checks pass.


## Final validation closeout and release acceptance — 2026-12-06

- **Current V8 XML:** `CALIBRATIONS/EL19A_SH7058_tunable_v8.xml`, exact blob `1e9b9d5ba8b9d66c22bfcbbffd505921aa405047`.
- **V8 inventory:** 330 calibration roots / 352 axes / 682 inline scalings / 310 raw / 20 non-raw; 79 provisional/consensus roots (69 raw / 10 non-raw).
- **V7 baseline:** unchanged at blob `88ef1f4490a7ca061d822a341d8183556df34e52`, 321 roots / 348 axes / 669 inline scalings / 311 raw / 10 non-raw.
- **Target ROM:** 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- **V8 validation run 47710032632 — SUCCESS:** XML audit 330 tables / 352 axes / errors=0 / warnings=145 / unavailable=0 / swapped=0 / valid=True; exporter regression tests 22 PASS; `tools/wo_registry.py validate` PASS. Audit artifact ID `16011889238`.
- **Metadata validation run 47710032584 — SUCCESS.** **Inbound-reference audit run 47710032637 — SUCCESS.** All three runs were triggered by and passed for commit `0050e75a3f204e04bd096f332498efbd18145618`, validating the exact current XML blob.
- **Tier-A:** 63 CLOSED WO/report pairs folded into V8 comments/provenance. Tier-A assignments remain RECORD_ONLY/no-XML; no owner/status was changed; open Tier-A reports remain excluded.
- **Tier-B:** WO90221, WO90222 and WO90223 are CLOSED / BOUNDED COMPLETE. WO90222 register has 97 rows / 97 unique IDs / 97 unique addresses; all 15 canonical input columns were retained plus nine review columns.
- **Semantic boundary:** the new target-proven conversion is the unitless Q16 fraction at 0x093EC (raw/65536 = 0.125). Six other new scalar objects stay raw. F426 donor-only mTTXNEL/RPM/fuel-cut semantics are removed. No engine-RPM or road-speed limiter was proven; no RPM/km/h conversion is assigned. Unknown physical units and actuator endpoints remain explicit.
- **Final status:** WO90220 **CLOSED / BOUNDED COMPLETE**. This closes the finite V8 integration/release-acceptance scope, not the broader engineering unknowns or the remaining Tier-A trace pool.
