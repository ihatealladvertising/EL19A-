# EL19A 0x0F0B2 — provisional Nissan symbol correlation: mTSENNRPM

**Date:** 2026-12-27  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** provisional donor-symbol alias recorded; EL19A target mechanics remain controlling.

## Result

Retain **`mTSENNRPM`** as the provisional Nissan donor-symbol alias for EL19A table `0x0F0B2`. The Juke/X12C SH7058 source crosswalk describes an 8-byte UBYTE curve named `mTSENNRPM`, with a 25 RPM/count conversion and a fixed vehicle-speed axis. Its payload is an exact unique match to EL19A `0x0F0B2`. The V6 A2L symbol inventory also contains `mTSENNRPM`, at a different source address.

This is meaningful cross-ROM corroboration of the *candidate name and intended family*, not proof that the EL19A binary itself declares that symbol or implements the same complete control strategy. Keep the table title provisional and preserve the target-derived conditional-cut and lower-side-polarity caveats.

## Donor evidence

1. **Juke/X12C SH7058 A2L crosswalk:** `EVIDENCE/JUKE_1TV1B_CROSS_ROM_LEADS_V1.tsv` records:
   - symbol `mTSENNRPM`, 8×1 UBYTE;
   - Juke source address `0x1273A`;
   - donor conversion `25rpm`;
   - fixed vehicle-speed axis;
   - `EXACT_BYTES_UNIQUE` match to EL19A `0x0F0B2`;
   - evidence tier `DONOR_HYPOTHESIS_ONLY`.
   
   The lead row also records one of six MR20 corpus hits and a Qashqai candidate at `0x0FF37`; these are additional corpus leads, not independent target-runtime proof.

2. **Paired Juke image confirmation:** `EVIDENCE/WO70027_PAYLOAD_COMPARE.tsv` records the eight-byte payload at Juke `0x1273A` as `IDENTICAL` between the paired BIN and S19 images, with zero differing bytes. The recorded payload SHA-256 is `ed54517089396067b28be3c281cde8549d4cd419119b617d45ea4ff9c971b951`.

3. **V6 A2L symbol reuse:** `CONTROL/WO65285.md` records `mTSENNRPM` at V6 address `0x0000D8B2` and Juke address `0x0001273A`. The addresses differ; this is symbol-name reuse across Nissan source definitions, not address equivalence.

4. **Interpretive source description:** the Nissan/Juke donor material identifies `mTSENNRPM` as an engine-speed limiter table. This translation is retained as donor description only; it must not override the EL19A target-side branch polarity.

## EL19A target evidence remains authoritative

The target ROM independently establishes the lookup contract:

- `U8[FFFF8531]` is the vehicle-speed query (2 km/h/count), clamped to 0..63 and multiplied by four for the eight-point grid.
- The physical axis is 0, 16, 32, 48, 64, 80, 96 and 112 km/h.
- The returned UBYTE is doubled into `U16[FFFF1472]` and compared with `U16[FFFF85B2]` at 12.5 RPM/count; therefore target cell conversion is 25 RPM per stored count.
- The comparator sets `FFFF1E12.bit3` at/above the threshold and clears it below. The table-specific return contributor is on the below-threshold side, subject to the `FFFF1E6F.bit6` / `FFFF1E77.bit7` gate.
- That return joins the wider cut-request aggregate; it is not a direct table-to-actuator command, and other return predicates and downstream per-cylinder gates remain relevant.

The stock decoded values remain:

| Vehicle speed (km/h) | 0 | 16 | 32 | 48 | 64 | 80 | 96 | 112 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Threshold (RPM) | 2500 | 2500 | 2900 | 3600 | 4400 | 4500 | 4500 | 4500 |

The lower-side return polarity is not the straightforward “cut when RPM exceeds the limiter” behavior suggested by the donor’s short description. Do not infer Neutral/Park selection, stationary no-load-only operation, or a conventional high-side VSL function from the symbol alone.

## Definition-file handling

The live main V23 RomRaider XML already displays the root as:

`mTSENNRPM — [P] VSS-Indexed RPM Threshold / Conditional Cut-Request State (0x0F0B2)`

The matching V23 TunerPro XDF title also displays `mTSENNRPM`; the curated V23 coverage record marks the row `is_target_proof: false`. This checkpoint therefore formalizes the existing provisional alias and its provenance; it does not invent a new target symbol.

No XML/XDF bytes were changed or regenerated here. The current repository records a V23 source/manifest/builder/workflow/test-baseline mismatch and requires the separately gated V24 release-integration pass before definition regeneration. Preserve that gate rather than making an isolated edit that would further desynchronize the XML, XDF and manifest.

## Confidence and disposition

- **HIGH — target-side mechanics:** VSS query, axis, 25 RPM/count conversion, comparator/state transition, lower-side return contribution and its gated aggregate route; established from the pinned EL19A ROM/listing records.
- **HIGH — donor payload correspondence:** exact unique eight-byte Juke payload match; paired BIN/S19 payload equality.
- **MEDIUM — provisional Nissan symbol alias:** same symbol appears in V6 and Juke A2L source sets, with an exact Juke payload correspondence to the target object.
- **NOT ESTABLISHED:** EL19A ECU-native symbol identity, full OEM feature purpose, selector/mode identity, ordinary-running state, and whether the target is a conventional vehicle-speed limiter.

**Disposition:** retain `mTSENNRPM` as a **provisional Nissan donor-symbol alias** on `0x0F0B2`. Keep the target description, 25 RPM/count scaling, VSS axis and lower-side conditional-cut caveat. No calibration values, ROM bytes, XML/XDF files, axes or scaling definitions changed.
