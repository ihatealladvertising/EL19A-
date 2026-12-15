# EL19A SH7058 Tunable V12 — Fuel/Injector Semantic-Label Reconciliation

**Build status:** XML AND EXPORTER VALIDATED — global registry blocked by unrelated WO90199  
**Work order:** WO90227 (CLOSED — BOUNDED COMPLETE)  
**Date:** 2026-12-06  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v11.xml`, blob `37689a82dd1c1baa6024888571534abcea223b13`
- Source JSON manifest: `CALIBRATIONS/EL19A_SH7058_tunable_v11_manifest.json`, blob `0bcd883ab8bb465c7d7e1d5cf9ffc1e98bd76c20`
- Source Markdown manifest: `CALIBRATIONS/EL19A_SH7058_tunable_v11_manifest.md`, blob `82ef36d55ccc5217d236073124d2e5d38fbd0dcc`
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v12.xml`, blob `93b1e47c31a45bd3ed16e3b57872abf0c3cd8129`
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v12_manifest.md/.json`
- Evidence: `EVIDENCE/EL19A_WO90227_FUEL_TRANSIENT_INJECTOR_RECONCILIATION_V1.md`
- Reconciliation: `FINDINGS/reconciliations/REC-000088.md`

## Inventory and delta

| Measure | V11 | V12 |
|---|---:|---:|
| Top-level roots | 346 | 346 |
| Child axes | 364 | 364 |
| Inline scaling elements | 710 | 710 |
| Raw-scaled roots | 328 | 328 |
| Non-raw roots | 18 | 18 |

V12 changes only two root labels/categories:
- `0x0E424`: remove unsupported `mTA5N` and `SH7058-CONSENSUS`; retain raw provisional UBYTE candidate.
- `0x0F10E`: remove unsupported `Cranking Fuel Value vs Coolant`, `mTSTNGTM` and cranking-control category; retain raw provisional UBYTE lookup on target query `FFFF84B8`.

No table/axis bytes, data scalings, dimensions or ROM contents are altered.

## Fuel / injector findings

- No K-multiplier, injector deadtime, injector latency, injector pulse-width or fuel-quantity map is proven by the target evidence reviewed.
- `0x0FB32/0x10A74` and `0x0FC40/0x110DA` are the two `FFFF84BE`-query lookup pairs. WO90037 proves the active source path is AN27/`0x0F406` NTC-derived, with a previous-cycle hold path and an alternate `FFFF9B20+0` source whose upstream meaning remains unresolved. They are not proven battery-voltage or injector-latency lookups.
- `0x10206/0x10CC2` and `0x12A4E/0x12D18` are separate selector-dependent Family A UWORD correction curves using `FFFF9878`; they are not `FFFF84BE` query lookups and feed internal correction staging, not injector pulse width.
- `0x10286` is a blend-weight lookup, not a K multiplier.
- `0x0AC62/0x0ACA2/0x0ACE2/0x0AD22` retain raw provisional transient-response roles and raw runtime axes; donor-only Celsius identity is not promoted.
- `0x0AB62/0x0AB72` retain neutral raw lookup titles and distinct query-source provenance.
- `0x0ED64` remains the strict coolant-temperature plausibility threshold; `0x0F426` remains raw internal qualification.
- `0x0E424` remains raw provisional; donor `mTA5N` is hypothesis only.
- `0x0F10E` remains raw provisional; target evidence supports internal zero/nonzero qualification only, not cranking fuel.

## Final automated validation — 2026-12-06

GitHub Actions workflow run #198 / `47729245768`:
- Pinned ROM identity: PASS.
- V8 audit: 330 tables / 352 axes, 0 errors, 0 swapped.
- V9/V10/V11/V12 audits: each 346 tables / 364 axes, 0 errors, 0 swapped, `valid=True`.
- V12 warnings / unavailable: 150 / 0.
- V12 audit artifact: `16020129758`.
- RomRaider exporter tests: 22 PASS.
- Inbound-reference audit run #416 / `47729245702`: SUCCESS.
- Metadata / registry run #1707 / `47729245699`: FAILED on the single unrelated `WO90199.md` invalid status `COMPLETE`.

WO90199 remains assigned to `kilo-worker-wo90199-20261207`; no edit, reassignment or false closure was made. V12 XML audit and exporter validation are successful; global registry status remains blocked until its existing owner resolves that record.



## Query-source correction — REC-000089

The earlier “voltage-candidate” wording for `0x0FB32/0x10A74` and `0x0FC40/0x110DA` is withdrawn. WO90037 and the FFFF84BE writer trace establish that the byte is sourced from AN27 / ADC channel 0x1B through NTC curve 0x0F406 on the active current-input branch, with a previous-cycle hold and an alternate FFFF9B20+0 input path whose upstream physical meaning is unknown. The two curve pairs use the same FFFF84BE query, but no battery voltage, 14-V point, injector deadtime or latency unit is established. See `FINDINGS/reconciliations/REC-000089.md`.
