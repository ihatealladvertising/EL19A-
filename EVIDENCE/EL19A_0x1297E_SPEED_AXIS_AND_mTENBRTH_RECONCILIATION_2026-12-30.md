# EL19A — 0x1297E vehicle-speed axis / mTENBRTH reconciliation

Date: 2026-12-30
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
Disposition: V24 preview-only definition update; no ROM bytes or calibration-cell values changed.

## Result

`0x1297E` is an explicit 8-point, unsigned UWORD big-endian axis, not a scalar:

- Raw values: `0, 250, 500, 750, 1000, 1250, 1500, 1750`
- Byte extent: `0x1297E–0x1298D`
- Reader: `sub_23144` at `0x70540`, query `U16[FFFF84EA]`
- Consumer: `0x12B0E`

The axis is byte-identical to the normal-bank axis at `0x0F932`, used by curve `0x104EC`. The corresponding 8-point curves at `0x104EC` and `0x12B0E` are byte-identical, and both axis payloads are byte-identical.

## Donor correlation and display decision

Nissan Juke Nismo RS `1TV1B` DAMOS cross-ROM evidence identifies matching 8-point curve payloads as `mTENBRTH` / `mTEBRTH_S`. The donor metadata declares an axis unit of `0.1 km/h` per count and an ordinate unit of `0.125%` per count. Exact target placements include `0x104EC` and `0x12B0E`.

The match list names six MR20 comparison ROMs, but `3HN8A` is excluded from this project’s MR20 cohort because it is HR12DE. The five remaining comparators (`4ME6B`, `9AH3E`, `9SA1A`, `BB13D`, and `Qashqai`) retain the match.

The V24 XML therefore now presents both axis copies as:

`displayed km/h = raw UWORD × 0.1`

with inverse conversion `raw = displayed km/h × 10`. The XML/XDF axis unit and breakpoints are aligned for both roots.

## Target-side qualification

- Normal-bank `0x104EC`: queried at `0x703EE` through `sub_22F54`.
- Trustful mirror `0x12B0E`: queried at `0x70540` through `sub_23144`.
- The mirror result is staged at `FFFF2C82` and used in a ratio calculation producing `FFFF2C80`.

`U16[FFFF84EA]` is a periodic mirror of `U16[FFFF854A]`. The source is populated through service-fed work-buffer handlers and participates in the software path for OBD distance accumulation. This is consistent with a vehicle-speed-like query, but it does **not** prove the external signal identity, physical source, update cadence, or target-side units. Consequently, the speed conversion is presented as a donor-scale inference, not as a target-proven sensor mapping.

The curve’s functional identity as an engine-brake-region accelerator-ratio threshold remains a cross-ROM hypothesis, not a proven target semantic. The donor’s `0.125%/count` ordinate conversion is recorded as evidence but is **not** applied to the curve Z values; both roots remain `Raw_UWORD`. The M4R `Ctp_owe_toil` association remains quarantined and is not transferred.

## V24 definition changes

- `0x0F932` and `0x1297E` axis scalings: `Raw_UWORD` → `Axis_VehicleSpeed_kmh_x0p1_DonorHyp`.
- `0x104EC` and `0x12B0E` titles: `mTENBRTH` now explicitly carries the `Juke 1TV1B cross-ROM hypothesis` qualifier.
- Curve Z scaling: unchanged (`Raw_UWORD`).
- Calibration payloads and ROM bytes: unchanged.
- Canonical V23 definitions: unchanged.
- V24 release status: remains `NONCANONICAL_PREVIEW_NOT_APPROVED`.

## Evidence sources

- `EVIDENCE/JUKE_1TV1B_CROSS_ROM_LEADS_V1.tsv` — target payload placements and donor symbol/unit leads.
- `EVIDENCE/JUKE_1TV1B_DAMOS_CROSS_INDEX_V1.md` — DAMOS symbol and cross-ROM evidence.
- `CONTROL/WO65060.md` — normal/Trustful table and axis pairing; helper/callsite geometry.
- `EVIDENCE/EL19A_WO90136_TRACE_V1.md` — target callsite for `0x12B0E`.
- `CONTROL/WO65739.md` — `FFFF84EA` snapshot-copy lineage from `FFFF854A`.
- `EVIDENCE/EL19A_THEORY_CONFIRMATION_SPOTCHECK_Z14_FFFF84EA_PEDAL_BLEND_2026-12-27.md` — independent source path and OBD distance-counter relationship.

No physical vehicle test or live ECU access was used. RomRaider GUI validation previously confirmed for the prior V24 preview does not automatically validate this updated revision; the XML/XDF structural workflow must pass after regeneration, and a fresh desktop GUI load remains unclaimed.
