# EL19A V8 consensus promotion dossier — NTC curve 0x0F406

**Date:** 2026-12-06
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`
**Target ROM:** `VERSA f501.bin`, 1 MiB, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**V8 status:** `[SH7058-CONSENSUS]`; **`is_target_proof=false`**

## Promoted representation

- Address: `0x0F406`
- Geometry/storage: 32×1 UBYTE, fixed target query grid `0, 8, 16, …, 248`
- Functional category: `Sensors//NTC Temperature Normalization`
- V8 display name: `NTC Temperature Normalization Curve (mTTWN-compatible; sensor role unresolved)`
- Cell conversion: physical display `raw − 50 °C`; inverse encoder `°C + 50`
- V8 data COMPU_METHOD: `NTC_Temperature_C_RawMinus50`
- No mV query-axis scaling is added; the target grid remains raw sample-coordinate values.

## Convergent same-architecture support

### EL19A target-side output path

FND-000006 and reused target traces WO65056/WO65057 establish the target NTC normalization mechanics:
- ADC2 channel `0x1B / AN27` and `0x1F / AN31` are each acquired as raw 10-bit results, shifted by two bits into U8 staged query values, and evaluated through target `0x0F406` using `sub_22E28`.
- Known reader sites are `0x28B38`, `0x28B6E`, `0x354AE`, and `0x3572C`.
- The target path performs NTC normalization with the Nissan raw-minus-50°C output convention; the same curve feeds two NTC acquisition paths and filtering/diagnostic/failsafe processing.
- FND-000006 distinguishes the target output-encoding family from physical sensor identity and exact voltage-grid calibration.

### V6 and X12C SH7058 donor convergence

WO65134 and WO65175 document compatible, independent same-architecture declarations:
- V6 A2L `EVIDENCE/64811000p2_m.a2l`, SHA-256 `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88`.
- X12C A2L `EVIDENCE/RFCC_2XHK19BDF1.a2l`, SHA-256 `0ad173da11676ef6504bfde507f4c172c45ca3adda1d466a6b13dd61ee5a5d9d`.
- Both define `mTTWN` as a 32×1 UBYTE curve and share the normalized raw-minus-50°C output conversion; WO65175 reports identical normalized characteristic signatures in both donors.
- V6 and X12C donor addresses are metadata only, not EL19A addresses. Donor payload bytes were not available for exact bytewise comparison; this promotion does not claim payload identity.

The output scaling convergence is compatible with the target observed normalization path, so the useful Celsius working conversion is enabled in tunable V8. The donor label is presented as “mTTWN-compatible” rather than a proven EL19A symbol or physical sensor identity.

## Boundaries deliberately not promoted

1. **ADC voltage / mV axis:** target raw query spacing is eight staged counts. The tempting 20mV/count and 160mV/step composition is not proven. WO65182 records the SH7058 external AVref boundary: actual board AVref is not available in the repository; at nominal 5.0V an ideal 10-bit then `>>2` chain gives about 19.53125mV/count and 156.25mV per eight-count step; exact 160mV requires AVref=5.12V, which is permitted but not established. No mV axis is imported.
2. **Coolant vs intake-air role:** target channels AN27 and AN31 feed the same curve; WO65182 does not establish board wiring or distinguish their physical sensor assignment. The table name intentionally remains NTC normalization / sensor role unresolved.
3. **Exact donor payload identity:** WO65134 reports V6 mTTWN payload was not present in the pinned workspace. The cross-reference is signature and output-conversion convergence, not bytewise identity.
4. **Target proof status:** this promotion follows the active Dec5-shift same-architecture consensus policy. It is not a claim that the donor declaration itself is target proof. Machine-readable provenance keeps `is_target_proof=false`.

## XML and validation record

V8 changes only the table title/category/scaling reference and adds an adjacent provenance comment at `0x0F406`. Geometry, raw payload bytes, the fixed 0..248 step-8 target query grid and all 669 inline scaling elements are retained.

The promotion was validated against the hash-pinned target ROM in GitHub Actions run `47669436323`: XML audit 321 tables, 348 axes, `errors=0`, `swapped=0`, `valid=True`; 22 exporter tests passed; and `python3 tools/wo_registry.py validate` returned `VALIDATION PASS`.