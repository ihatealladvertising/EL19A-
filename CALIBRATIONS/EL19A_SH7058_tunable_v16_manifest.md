# EL19A SH7058 Tunable V16 — Target-Proven Speed-Indexed RPM Threshold Candidate

**Build status:** XML, reader source, exporter, registry, and inbound-reference audit validated  
**Policy profile:** `dec5-shift` (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §§9–9.5)  
**Date:** 2026-12-08  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v15.xml` (blob `5dfb14e006289dbb7741cf7ca0f7277e2969c8c9`)
- Source reader map: `CALIBRATIONS/EL19A_SH7058_tunable_v15_reader_source.json` (blob `9827048aa88d3f7e1a281ecbaf026441219a270b`)
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v16.xml`, SHA-256 `6dea6ead268b281227dbc1d0bf41b69f1745f08c6e29b607e7418c6ec876a5ad`
- Output reader map: `CALIBRATIONS/EL19A_SH7058_tunable_v16_reader_source.json`, SHA-256 `c89b7c2f977fa608e86e98dd55844ab62d3795ce8eeefa0ede87f79f625126c9`
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v16_manifest.md/.json`
- Evidence: `EVIDENCE/EL19A_WO90228_0F0B2_VSS_RPM_THRESHOLD_V19.md`
- Work order: `CONTROL/WO90228.md` (remains IN_PROGRESS)

## Inventory and delta

| Measure | V15 | V16 |
|---|---:|---:|
| Top-level roots | 356 | 356 |
| Child axes | 365 | 365 |
| Inline scaling elements | 721 | 722 |
| Raw-scaled roots | 330 | 329 |
| Non-raw-scaled roots | 26 | 27 |
| Raw axes | 311 | 311 |
| Physical-domain axes | 54 | 54 |
| Updated roots | 0 | 1 |

Only `0x0F0B2` changes. No object, axis, geometry, ROM bytes, or existing VSS breakpoint data is added, removed, or modified. V15 and all earlier XMLs remain untouched.

## Target-side conversion basis

At `sub_49558` (call PC `0x47BB4` from `sub_47B54`):

1. The code reads `U8[FFFF8531]`, clamps it to `0..63`, then multiplies it by four to form the query coordinate passed to `sub_22DF8` for table `0x0F0B2` at `0x4960E`.
2. The existing static axis is `0, 32, 64, ..., 224`, presented in V15 as `0..112 km/h` at `0.5 km/h` per axis count. This is consistent with target VSS at `2 km/h/count` followed by the `<<2` query transform.
3. The lookup returns a UBYTE. At `0x49618`, the byte is shifted left one; at `0x4961A`, the resulting UWORD is stored to `U16[FFFF1054+0x41E] = U16[FFFF1472]`.
4. The code compares this threshold against `U16[FFFF859C+0x16] = U16[FFFF85B2]`, the engine-speed register at `12.5 RPM/LSB`. Therefore one stored cell count represents `2 × 12.5 = 25 RPM`.
5. The state is `U8[FFFF1E12].bit3` (GBR `FFFF1D98`). When inactive, ROM word `0x973E` is added to measured RPM before comparison; when active, the offset is not added. This is an entry/recovery distinction, not proof of a final actuator action.

## V16 representation

- Name: `[P] Vehicle-Speed-Indexed Engine-Speed Threshold Candidate (0x0F0B2)`
- Category: `Engine Control//Speed-Indexed RPM Thresholds (Provisional)`
- Cell type: UBYTE
- Data scaling: `P_Engine_RPM_Threshold_x25` — `display = raw × 25 RPM`
- Axis: existing V15 static vehicle-speed breakpoints, unchanged
- Provenance: direct target-side callsite and arithmetic; not M4R-derived

## Functional boundary

**Established:** target code queries the table using vehicle speed, converts each result into an engine-speed threshold, and sets or clears an internal hysteresis state bit.

**Not established:** terminal road-speed-limiter action, injector cut, ignition cut, throttle intervention, or another physical actuator relationship. A consequential consumer of `FFFF1E12.bit3` beyond the state logic in `sub_49558` has not been established in this bounded trace. Accordingly this is a provisional threshold candidate, not a proven VSL map.

## Validation (GitHub Actions, 2026-12-08)

- V16 `xml-audit` against the pinned target ROM and V16 reader source: **356 tables, 365 axes, errors=0, swapped=0, warnings=159, unavailable=0, valid=True** (run `48067218695`).
- RomRaider XML exporter regression suite: **23 tests PASS** (run `48067218695`).
- Work-order metadata/registry validation: **PASS** (run `48067218569`).
- Repository-wide inbound-reference audit: **PASS** (run `48067218472`).

The V16 XML and reader-source SHA-256 values above were independently recomputed from the remote readback and match the manifest.

## Preservation

V15 remains immutable. No ROM, LST, A2L, conservative XML, or prior V1–V15 baseline is modified.
