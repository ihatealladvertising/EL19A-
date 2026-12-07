# EL19A SH7058 Tunable V10 — Target-Evidence Reconciliation

**Build status:** VALIDATION PENDING — initial run #187 caught an unescaped XML category ampersand; corrected in this revision.  
**Work order:** WO90226 (IN_PROGRESS)  
**Date:** 2026-12-06  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v9.xml`, blob `07dfb9d3eeea731c66dc6a1344b658c8bd2b349b`
- Source JSON manifest: `CALIBRATIONS/EL19A_SH7058_tunable_v9_manifest.json`, blob `60add831f72f0d46dace234e8efe7beab5283c26`
- Source Markdown manifest: `CALIBRATIONS/EL19A_SH7058_tunable_v9_manifest.md`, blob `a8f841823aa97eb08cb5396a61e37aa17122d462`
- Output XML blob: `72d1b8838ec381a273323006712c11415c92ae6b`
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v10.xml`
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v10_manifest.md/.json`
- Formal reconciliation: `FINDINGS/reconciliations/REC-000086.md`
- Evidence: `EVIDENCE/EL19A_V10_TARGET_CONFLICT_RECONCILIATION_V1.md`

## Structural inventory

| Measure | V9 | V10 |
|---|---:|---:|
| Top-level roots | 346 | 346 |
| Child axes | 364 | 364 |
| Inline scaling declarations | 710 | 710 |
| Raw-scaled roots | 326 | 329 |
| Non-raw roots | 20 | 17 |
| Provisional / consensus roots | 95 | 95 |

No addresses, data bytes, extents, root count, geometry or axes are changed.

## Reconciled entries

- `0x09B2E`, `0x09C2E`, `0x09DAE`: V9's provisional `raw−64 deg` cell conversion is removed. WO90063 directly establishes a low-seven-bit internal selector/correction result with bit 7 preserved as a separate flag; the traced target path contains no degree conversion. V10 uses Raw_UBYTE and neutral provisional internal-lookup titles/categories.
- `0x0AB62`, `0x0AB72`: V9's stale Fuel Cut Timing titles/categories are replaced by neutral provisional 4×4 UBYTE lookup titles and `Unassigned//Lookup Surfaces`. REC-000042 / WO90221 establish distinct query-1 sources and do not prove Fuel Cut, MBT or Fresh Air Rate meaning. Both remain Raw_UBYTE with separate placements and unchanged raw axes.

## Preserved prior decisions

- `0x0ED64`: raw coolant-temperature strict plausibility threshold; not Fuel Cut.
- `0x0F426`: raw internal qualification lookup; donor-only RPM/fuel-cut identity remains rejected.
- `0x0F406`: existing provisional raw−50°C NTC output conversion retained; channel identity and AVref unresolved.
- No new unit claim is made for transient, injector/K-multiplier, airflow, barometric or ETC/torque candidates.

## Validation

V10 validation is pending the newly extended GitHub Actions workflow. The workflow retains the V8/V9 audits and now adds V10 pinned-ROM XML audit, followed by exporter tests and work-order registry validation.
