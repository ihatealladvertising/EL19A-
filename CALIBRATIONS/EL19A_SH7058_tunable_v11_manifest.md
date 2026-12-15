# EL19A SH7058 Tunable V11 — ETC/Torque Signed-Offset Representation

**Build status:** XML AND EXPORTER VALIDATED — repository registry has an unrelated WO90199 status blocker  
**Work order:** WO90231 (CLOSED — BOUNDED COMPLETE; external registry blocker documented)  
**Date:** 2026-12-06  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source / output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v10.xml`, blob `72d1b8838ec381a273323006712c11415c92ae6b`
- Source JSON manifest: `CALIBRATIONS/EL19A_SH7058_tunable_v10_manifest.json`, blob `1621f3d92f64bdbfe3b4cdce51e2b7b0ec6a7524`
- Source Markdown manifest: `CALIBRATIONS/EL19A_SH7058_tunable_v10_manifest.md`, blob `f14062b027e6a54addef5da0b69f9a5068d57faf`
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v11.xml`, blob `37689a82dd1c1baa6024888571534abcea223b13`
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v11_manifest.md/.json`
- Evidence report: `EVIDENCE/EL19A_WO90231_ETC_TORQUE_SCALING_REVIEW_V1.md`
- Reconciliation: `FINDINGS/reconciliations/REC-000087.md`

## Structural inventory

| Measure | V10 | V11 |
|---|---:|---:|
| Top-level roots | 346 | 346 |
| Child axes | 364 | 364 |
| Inline scaling elements | 710 | 710 |
| Raw-scaled roots | 329 | 328 |
| Non-raw roots | 17 | 18 |

## Address-level result

Only `0x0CD56` receives a new display transform. Target code subtracts `0x8000` from its UWORD lookup result, sign-extends it, clamps and stages it as signed `FFFF1D72`. V11 displays the stored UWORD as signed raw using `x−32768`, with exact inverse `x+32768`.

No `×1/32768`, `×100/32768`, `×0.00305` or torque-ratio-percent scaling is supported for the listed cells. The mirror `0x11FC4` remains raw. B756/B956 RPM×12.5 conversions remain only on the axes already confirmed from `FFFF85B2`.

The remaining C756/C956 and D456/D656 families and their mirrors remain Raw_UWORD. Their target arithmetic supports generic correction/staging or Q16 weighted blending, not a physical normalized fraction.

## Final automated validation — 2026-12-06

GitHub Actions workflow run #194 / `47724037188`:

| Check | Result |
|---|---|
| Pinned target ROM identity | PASS |
| V8 audit | PASS — 330 tables / 352 axes; 0 errors; 0 swapped |
| V9 audit | PASS — 346 tables / 364 axes; 0 errors; 0 swapped |
| V10 audit | PASS — 346 tables / 364 axes; 0 errors; 0 swapped |
| V11 audit | PASS — 346 tables / 364 axes; 0 errors; 0 swapped; valid true |
| V11 warnings / unavailable | 150 / 0 |
| V11 audit artifact | `16018374491` |
| RomRaider XML exporter tests | PASS — 22 tests |
| Inbound-reference audit | PASS — run #412 / `47724037461` |
| Global work-order registry | BLOCKED — unrelated existing `WO90199.md` has invalid metadata status `COMPLETE`; allowed states are BLOCKED, CLAIMED, CLOSED, IN_PROGRESS, OPEN, RESERVED |

The metadata validation workflow run #1703 / `47724037244` reports the same single WO90199 status error. WO90199 is still assigned to `kilo-worker-wo90199-20261207`, has unchecked acceptance items and no required trace report in its current file. No change was made to its status, owner or content. This does not invalidate the V11 XML audit or exporter test results, but keeps the repository-wide registry check red until its assigned owner resolves the lifecycle state.

