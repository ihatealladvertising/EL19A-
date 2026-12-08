# EL19A SH7058 Tunable V17 — AN27 NTC axis refinement on 0x0A452

**Build status:** XML, reader source, exporter regression and work-order registry validated  
**Policy profile:** `dec5-shift` (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §§9–9.5)  
**Date:** 2026-12-08  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v16.xml` (blob `5a6da00a23d96820f6fed34569925f075b8dcf15`)
- Source reader source: `CALIBRATIONS/EL19A_SH7058_tunable_v16_reader_source.json` (blob `e4f0c28933aedbc7805ee0f6f8cf060fcb9aa1cd`)
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v17.xml` (SHA-256 `a81b091f8724b0bc5f005ad6ac1b3dc6c088d4a694d2665c1d94a060e488aaf7`)
- Output reader source: `CALIBRATIONS/EL19A_SH7058_tunable_v17_reader_source.json` (SHA-256 `cdf907b9a54ed6f290c2bdcaea7e4d785cc4f8e780375977133ec66bbdf77921`)
- Output manifest: `CALIBRATIONS/EL19A_SH7058_tunable_v17_manifest.md/.json`

## V17 delta

Only root `0x0A452` is updated:
- Previous title `Idle Ignition Advance Map [SH7058-CONSENSUS]` removed because the target trace does not establish idle-state or spark-angle semantics.
- New title: `[P] AN27 NTC-Indexed 8x8 Control Surface (0x0A452)`.
- Data cells remain `Raw_UBYTE`.
- Y axis `0x0F576` is now AN27 NTC temperature in degC, using the existing target-backed `NTC_Temperature_C_RawMinus50` conversion.
- X axis `0x0F57E` remains raw U8 query domain `FFFF85A4`; fixed-255 writer evidence exists but alternative writers/freshness remain unresolved.

## Target evidence for Y axis

WO65056 resolves the source path:
1. AN27 channel `0x1B` is acquired via ADC2_B.
2. ADC raw word is shifted into U8[FFFF8588].
3. ROM curve `0x0F406` converts the input to direct NTC byte U8[FFFF8589]/U8[FFFF84C1].
4. The seven-byte mirror copies U8[FFFF84C1] to U8[FFFF84BA].
5. That direct output uses raw-minus-50°C convention: `degC = raw - 50`.

The ROM breakpoints at `0x0F576` are `20,24,32,40,56,72,88,112`, which display as `-30,-26,-18,-10,6,22,38,62 degC`.

The sibling byte FFFF84B8 is a different, rescaled representation of the same AN27 channel: `degC = raw*0.625 - 40`. It is **not** the query used by this 0x0A452 reader; this reader uses FFFF84BA. The two representations are not interchangeable without their distinct formulas.

WO65290 traces the 0x0A452 result into generic multi-curve scheduler staging, including FFFF130B / FFFF16FC-family intermediates. It does not prove an idle-ignition, spark-angle, or terminal actuator role. The table therefore remains [P] and the cells remain raw.

## Preservation and counts

- Top-level roots: 356 (unchanged)
- Child axes: 365 (unchanged)
- Inline scaling elements: 722 (unchanged)
- Raw axes: 310 (V16: 311)
- Physical-domain axes: 55 (V16: 54)
- Root cell scalings: unchanged
- No ROM bytes or table geometry changed.
- V16 and V1–V16 baselines remain immutable.

## Validation

V17 pinned-ROM XML audit, exporter regression tests and work-order registry validation passed in push workflow commit bf4cb0bd20de4046cba1f996296edf42bd9f8324. The V8–V17 workflow now includes the V17 pinned-ROM audit; its run result has not yet been confirmed by this session. V16's previously recorded validation remains historical and is not a V17 pass. V17 must pass:
- pinned-ROM `xml-audit` with errors=0, swapped=0, valid=True;
- `python3 -m unittest tools/test_romraider_xml_export.py`;
- `python3 tools/wo_registry.py validate`;
- repository inbound-reference audit.

## Evidence

- `CONTROL/WO65056.md` — AN27 NTC acquisition and FFFF84BA / FFFF84B8 transformation.
- `CONTROL/WO65290.md` — 0x0A452 target reader/query and generic scheduler boundary.
- `CONTROL/WO90232.md` — consumer-first axis/query investigation and V17 update.
