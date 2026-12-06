# EL19A SH7058 Tunable V8 — Two-Tier integration checkpoint

**Status:** IN_PROGRESS — first additive V8 checkpoint, 2026-12-06  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source definition: `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml`
- Source V7 Git blob: `88ef1f4490a7ca061d822a341d8183556df34e52`
- V8 definition: `CALIBRATIONS/EL19A_SH7058_tunable_v8.xml`
- V8 Git blob after axis correction and consensus promotion: `f925d39c419af071d49604c6262a654e3e5ce838`
- Work order: `CONTROL/WO90220.md` (IN_PROGRESS; claimed by `chatgpt-integrator-wo90220-20261206`)

## Structural and scaling inventory

| Measure | V7 baseline | V8 initial checkpoint |
|---|---:|---:|
| Calibration roots | 321 | 321 |
| Child axes | 348 | 348 |
| Inline scalings | 669 | 669 |
| Root data using `Raw_*` | 311 | 311 |
| Root data using non-raw scaling | 10 | 10 |
| `[P]` / `[SH7058-CONSENSUS]` roots | 72 | 72 |
| Consensus/provisional roots still raw-scaled | 71 | 71 |

The 321-root structure and root data scaling references remain V7-derived, with a consensus title/category promotion at 0x0DE6E. Two target-proven X/Y pointer assignments were corrected at 0x0CD56 and 0x11FC4; axis numeric values and table payloads were not changed. The two closed Tier-A trace results are retained as comments. No cell conversion was introduced in this checkpoint; the 0x0DE6E donor degree conversion remains excluded. All existing non-raw scalings and working provisional/consensus objects are retained.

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

## Consensus and unit boundaries preserved

- **Ignition family `0x09B2E/0x09C2E/0x09DAE`:** V7 already contains the three working `[P]` candidate-family objects, target-derived load/RPM axes, and raw U8 cells. This V8 increment does not demote or rename them. It also does not reinstate a degrees conversion: FND-000030 supports family correspondence, while FND-000032 / WO90063 document target reader mechanics and raw intermediate outputs, not final ignition advance degrees. Donor-derived family/unit provenance remains `is_target_proof=false`.
- **`0x0DE6E` / `mADVPIAT`:** promoted as a provisional same-SH7058 consensus label and functional category, with `is_target_proof=false`; raw UBYTE values retained and donor `deg` units not transferred.
- **Fuel / K-mult / injector latency:** `EVIDENCE/EL19A_WO90041_RESIDUAL_SCOPE_AUDIT_V1.md` does not establish injector pulse width, fuel quantity, target AFR, K-value or injector dead-time. The transient lookup families remain candidates; do not use donor labels as target proof or repeat the completed negative scans. WO90221 owns the Tier-B review.
- **M4R:** no EMS3110 `id_knks_thd_add` shape-only label, scaling or conversion is imported.

## Reader orientation reconciliation and direct axis corrections

The first pinned audit reported 14 reader-orientation mismatches. Reconciliation showed that 12 were representational differences between the prior reader export's helper argument order and the target-side X/Y dimension crosswalk. Their XML axis addresses already matched the V2 map × dimension × reader register; those tables were not transposed.

Two were genuine X/Y placement errors in the V7-derived XML and were corrected in V8:
- `0x0CD56`: X=`0x0FEC0` UWORD / R6 column; Y=`0x0E2C9` UBYTE / R5 row.
- `0x11FC4`: X=`0x129EE` UWORD / R6 column; Y=`0x128AE` UBYTE / R5 row.

Both assignments are directly established by WO90091 and its V2 LST reconciliation. No cell payload, cell scaling, numeric axis values or table geometry was altered. The physical query-domain units remain unresolved.

A V8-specific normalized reader source was added at `CALIBRATIONS/EL19A_SH7058_tunable_v8_reader_source.json` (blob `3915ec189866db35479f6d4a31cd2bd8bcc829f2`). It contains 14 X/Y-normalized reader records; the two direct WO90091 records are explicitly distinguished from the 12 V2 crosswalk-normalized records. The original M4R reader source and its overlay are unchanged.

## Two-Tier execution state

- **Tier A:** `WO90146–WO90219` remain local `RECORD_ONLY` / no-XML micro-traces. Open and in-progress records are not cancelled, duplicated, edited or used as blockers.
- **Tier B:** `WO90220` is IN_PROGRESS; `WO90221`, `WO90222` and `WO90223` are OPEN and independently claimable. No `depends_on` execution gates were introduced.
- `WO90221`: Fuel / K-multiplier / injector latency.
- `WO90222`: Rev/speed limiters and the 97 EL13A-diff scalars.
- `WO90223`: VTC / MAF and CVT applicability pruning.

## Required validation

A dedicated workflow `.github/workflows/el19a-tunable-validation.yml` has been added to run:
1. `python3 tools/nissan_sh705x_workbench.py xml-audit --xml CALIBRATIONS/EL19A_SH7058_tunable_v8.xml --rom "VERSA f501.bin" --reader-source CALIBRATIONS/EL19A_SH7058_tunable_v8_reader_source.json` — assert `errors=0`, `swapped=0`, `valid=True`.
2. `python3 -m unittest tools/test_romraider_xml_export.py`.
3. `python3 tools/wo_registry.py validate`.

**Validation status:** PASS — GitHub Actions run [47669180258](https://github.com/ihatealladvertising/EL19A-/actions/runs/47669180258) completed successfully. The pinned target hash check passed; XML audit reported `errors=0`, `swapped=0`, `valid=True` (321 tables, 348 axes); `python3 -m unittest tools/test_romraider_xml_export.py` passed; `python3 tools/wo_registry.py validate` passed. The separate work-order metadata validation also passed in run [47669180280](https://github.com/ihatealladvertising/EL19A-/actions/runs/47669180280). WO90220 remains IN_PROGRESS while WO90221–WO90223 subsystem reviews and subsequent V8 increments remain open.
