# EL19A SH7058 Tunable V20 — Target-Proven Q0.16 Unitless Z Scaling

**Build status:** XML transformation and structural checks passed; real-ROM XML audit, exporter regression and work-order registry validation pending.  
**Policy profile:** `dec5-shift` (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §§9–9.5)  
**Date:** 2026-12-09  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v19.xml` (SHA-256 `166e68c12a70e247a2641f30f54dd470e8d406c5dd43282a63222db76e9b1d24`; Git blob `298ae400e65e28c5b93fc052a8fae1bfcb9b3835`)
- Source reader source: `CALIBRATIONS/EL19A_SH7058_tunable_v19_reader_source.json` (SHA-256 `c8b2ab0f80680c88c6cbab8536781bf376ff9217fc1436b442a3b5349a304c82`; Git blob `0a043ea1c5f2a1646b8c95aff1e7c46f709fa51b`)
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v20.xml` (SHA-256 `3e39174829c3ee30788fb501609ec681d8f6a21b29202f9d107c3afd25e8f454`)
- Output reader source: `CALIBRATIONS/EL19A_SH7058_tunable_v20_reader_source.json` (byte-identical to V19; SHA-256 `c8b2ab0f80680c88c6cbab8536781bf376ff9217fc1436b442a3b5349a304c82`)
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v20_manifest.md/.json`
- Work orders: `CONTROL/WO90262.md` (audit, remains IN_PROGRESS) and `CONTROL/WO90263.md` (V20 integration)

## Exact V19 → V20 delta

Only two root-level data-value scalings and their names/categories/descriptions change. V19 remains immutable.

| Address | Target-proven role | V20 display conversion | Preserved axis/query |
|---|---|---|---|
| `0x10286` | Q0.16 interpolation/blend weight `w` in `((A*(65536-w))+(B*w))>>16` | `Coeff_Q16_Unitless`: `w/65536`, units `1` | ROM axis `0x1072C) and query `U16[FFFF16C2]` remain raw/separate |
| `0x108B4` | Q0.16 IIR coefficient `a` in `y_new=(a*x+(65536-a)*y_prev)>>16` | `Coeff_Q16_Unitless`: `a/65536`, units `1` | Existing static RPM query grid `U8[FFFF85A9]<<8` (0..6000 RPM step 400) unchanged |

Both roots reuse the already-present V19 scaling definition:

`expression="x/65536"`, `to_byte="x*65536"`, `units="1"`.

The conversions describe the target's numeric interpolation/filter coefficients only. They do not assign a physical role to the surrounding signal, map or subsystem. The candidate donor symbols/formulas are not used to transfer any physical unit.

### Evidence

- **`0x10286`:** `CONTROL/WO65278.md` records the target call at `0x66E60`, exact arguments `sub_22F80(0x10286,0x1072C,U16[FFFF16C2])`, result stored as blend weight, and consumer arithmetic using complementary weights summing to `65536`.
- **`0x108B4`:** `EVIDENCE/EL19A_WO90198_TRACE_V1.md` records the table result used as `a) in the recursive IIR expression, with exact `0x10000-a) complement and final right shift by 16. Its query axis is the separate U8 RPM-derived coordinate, not the Z conversion.
- **Audit denominator:** `CONTROL/WO90262.md` plus `v20_candidate_callsite_dispositions_remaining73_v1.tsv`. The eight explicitly `NOT_RECHECKED` rows remain raw. `0x10954` remains unscaled pending physical-unit evidence.

## Inventory accounting

| Measure | V19 | V20 expected |
|---|---:|---:|
| Calibration roots | 356 | 356 |
| Child axes | 365 | 365 |
| Inline scaling declarations | 721 | 721 |
| Raw-scaled roots | 329 | 327 |
| Non-raw-scaled roots | 27 | 29 |
| Raw axes | 275 | 275 |
| Physical-domain axes | 90 | 90 |
| Active non-`[CONST]` raw axes | 158 | 158 |
| Orientation consistent | 139 | 139 |
| Orientation swapped | 0 | 0 |
| Orientation unresolved | 0 | 0 |
| Duplicate axis-name warnings | 0 | 0 |

**Expected diff:** 2 roots updated; 354 roots preserved; 0 roots added/removed; 0 axes added/removed/promoted; 2 root-cell scaling changes; 2 descriptions updated. No calibration bytes changed.

## Explicit exclusions

- No physical dimensional units were promoted (no %, degrees, milliseconds, RPM, L/min, °C, Nm or N).
- No donor A2L physical symbol or unit was transferred.
- No signed-centering conversion was added to `0x10954`.
- No changes to any other V19 root, child axis, reader-source observation, storage width, byte order, geometry or query transform.
- The eight `NOT_RECHECKED` candidates remain raw and unresolved.
- V1–V19 and the strict conservative release line remain untouched.

## Validation

- XMLID, two-root block checks, root/axis scaling separation and inventory counts: **PASS**.
- SHA-256: computed for V19 source, V20 XML and byte-identical reader-source copy; source hash agrees with V19 manifest.
- Real-ROM `xml-audit`: **PENDING**.
- Exporter regression: **PENDING**.
- Work-order registry: **PENDING**.
- GitHub branch readback: **PENDING**.

V20 is not a validated release until the pending integration checks pass and the exact artifacts are fetched back from main.
