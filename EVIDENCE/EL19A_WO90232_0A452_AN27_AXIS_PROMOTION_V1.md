# WO90232 — 0x0A452 AN27 NTC axis promotion V1

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90232.md — IN_PROGRESS  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Target callsite and query contract

The target caller at 0xAEE4C invokes sub_22C00 for the 8x8 UBYTE surface at ROM 0x0A452:
- Y/R5 axis pointer = ROM 0x0F576; query = U8[FFFF84BA].
- X/R6 axis pointer = ROM 0x0F57E; query = U8[FFFF85A4].
- Both axis searches use raw UBYTE comparison. No helper multiplier is applied.
- The return is staged at FFFF130B and enters a generic multi-curve scheduler path through FFFF16FC / FFFF16DC / FFFF16F0 / FFFF1700.
- WO65290's bounded target trace does not establish idle-state, spark timing, ignition degrees, coil output or an actuator endpoint. The inherited “Idle Ignition Advance Map” title was unsupported and is removed.

## 2. Y-axis producer and physical conversion

WO65056 establishes the AN27 channel 0x1B sensor path:
1. ADC2_B channel 0x1B is acquired and staged through U16[FFFF1798+0x1C].
2. The input is shifted into the one-byte NTC query image U8[FFFF8588].
3. \`sub_22E28\` evaluates the target ROM curve 0x0F406, whose direct output convention is raw-minus-50 degC.
4. The resulting byte U8[FFFF84C1] is copied by the seven-byte mirror into U8[FFFF84BA].

Thus this reader's actual query U8[FFFF84BA] has the target conversion:
- display: \`degC = raw - 50\`
- inverse: \`raw = degC + 50\`

This is distinct from U8[FFFF84B8], another rescaled byte representation of the same AN27 NTC measurement:
- display: \`degC = raw*0.625 - 40\`
- inverse: \`raw = (degC+40)*1.6\`

Do not substitute FFFF84B8 for FFFF84BA or reuse its scale. The current 0x0A452 callsite uses FFFF84BA.

The stored Y breakpoints at 0x0F576 are:
\`20, 24, 32, 40, 56, 72, 88, 112\`

Displayed as:
\`-30, -26, -18, -10, 6, 22, 38, 62 degC\`

The conversion is target-backed by the exact AN27/0x0F406 path; this axis does not establish whether the sensor's intended user-facing label should be ECT or IAT in every mode. The V17 title therefore uses the neutral “AN27 NTC Temperature”.

## 3. X-axis boundary

The X-axis vector at 0x0F57E is:
\`65, 80, 100, 120, 130, 140, 150, 155\`

It is queried by U8[FFFF85A4]. The current evidence records a fixed-0xFF writer path via FFFF85CC and a snapshot mirror, but alternate writers and runtime freshness/precedence remain unresolved. Therefore the X axis remains Axis_Raw; no RPM, Load, airflow or percent units are assigned.

## 4. V17 XML increment

Published additive successor:
- XML: \`CALIBRATIONS/EL19A_SH7058_tunable_v17.xml\`
- XML blob: \`e9aa71f1de6efd1b49cd014ca4dea2e4146ad8ba\`
- XML SHA-256: \`a81b091f8724b0bc5f005ad6ac1b3dc6c088d4a694d2665c1d94a060e488aaf7\`
- Reader source: \`CALIBRATIONS/EL19A_SH7058_tunable_v17_reader_source.json\`
- Reader-source blob: \`208c5270d0e4b3535ae671f99ae78745d75abd66\`
- Reader-source SHA-256: \`2798f64d495813ee60974a8bbdf92bdadd4f6f81231c0294d51e7cd6988cc908\`
- Human manifest: \`CALIBRATIONS/EL19A_SH7058_tunable_v17_manifest.md\` (blob \`c356c676eff75c35f06a6256623e23a0d00586ea\`)
- Machine manifest: \`CALIBRATIONS/EL19A_SH7058_tunable_v17_manifest.json\` (blob \`179b855172bfc6062d46737358bc1556051113f1\`)

Only 0x0A452 was renamed/re-categorized and its Y axis was changed from Axis_Raw to the already-defined target NTC raw-minus-50 conversion. Its X axis remains raw; its UBYTE data-cell scaling remains Raw_UBYTE; storage bytes, 8x8 geometry, both axis addresses and every other V16 table are unchanged. The unsupported Idle Ignition Advance identity is removed, not replaced with another unproven ignition claim.

Counts remain 356 roots / 365 axes / 722 inline scalings. Raw axes decrease 311→310; physical-domain axes increase 54→55. Root cell scaling counts do not change.

## 5. Validation boundary

The V16 baseline was validated previously; that does not constitute V17 validation. The EL19A tunable validation workflow previously stopped at V16. The workflow has now been extended to include a V17 pinned-ROM XML audit using the V17 reader-source map and will run exporter regression tests and work-order registry validation. This report does not claim those V17 checks passed until their run concludes.

## 6. Evidence and limitations

- \`CONTROL/WO65056.md\` — AN27 ADC/NTC acquisition, 0x0F406 direct curve output and separate FFFF84BA / FFFF84B8 byte representations.
- \`CONTROL/WO65290.md\` — 0x0A452 reader, axis vectors, query source and generic scheduler consumer; no idle-ignition conclusion.
- \`CONTROL/WO90232.md\` — consumer-first axis/query work and V17 increment.
- Target caller: 0xAEE4C; helper: sub_22C00.

The physical query axis is now established for Y, while the surface function remains provisional and the X query remains raw. This is an axis/tuneability improvement, not proof that the table is an ignition advance map.