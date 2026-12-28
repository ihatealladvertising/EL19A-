# Nissan ignition symbol-family label promotion — V24 preview checkpoint

**Date:** 2026-12-27  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** four provisional Nissan A2L family labels added to a noncanonical V24 preview. No cell values, axes, extents or scalings changed.

## Result

The current V23 pair already contains the frozen `mMADVTRM*` ignition-trim labels, plus earlier target/A2L labels for `mTADVC1/2`, `mTTRADV*`, `mTCRADV` and the provisional `mTFNCRADV` family. This checkpoint adds the four remaining supported objects below. It does not change the current canonical V23 pair.

| Target address | Nissan A2L symbol | A2L family / description | Target correlation | Confidence |
|---|---|---|---|---|
| `0x0EA0C` | `mTKADVA` | K2Y table; `KF7-320A.15[4]` | First lookup in target `sub_45AB6`; its result is used as the second lookup's query; staged at `FFFF12EF` | Provisional family match |
| `0x0EA14` | `mTKADVR` | K1 table; `KF7-320A.15[4]` | Second lookup in the same two-stage target routine; staged at `FFFF12EE` | Provisional family match |
| `0x0EAB8` | `mTKMRTRQH` | Torque-going-down stage retard quantity, high-octane; `KF7-320A.17[N]` | `FFFF1D7D.bit7` clear selects this curve; result staged at `FFFF1306` | Strong family match |
| `0x0EAC8` | `mTKMRTRQR` | Torque-going-down stage retard quantity, regular; `KF7-320A.17[N]` | `FFFF1D7D.bit7` set selects this curve; result staged at `FFFF1307` | Strong family match |

### Evidence for the two-stage K2Y/K1 pair

The V6 Nissan A2L places `mTKADVA` and `mTKADVR` in the same `KF7-320A.15[4]` acceleration ADV phase-control group. The donor describes them as K2Y and K1 tables. The EL19A target has two eight-point UBYTE objects matching the pair geometry and a `sub_45AB6` call sequence that reads `0x0EA0C` first and uses that first result as the `0x0EA14` query. The target stores the two stage results separately at `FFFF1054+0x29B` and `FFFF1054+0x29A`.

The target's current displayed query points (0, 32, 64, ... 224) are raw lookup-grid coordinates. The donor's fixed 0..56-degree axis and identity Z conversion are not transferred. `0x0EA0C` is all zero in stock; `0x0EA14` contains `05 05 08 0B 0B 0B 0B 0B`. The downstream consumer of `FFFF12EF/FFFF12EE` and any join to final timing/ATU-II scheduling remain unproven.

### Evidence for the torque-down stage retard pair

The V6 Nissan A2L declares matching 16-point UBYTE characteristics `mTKMRTRQH` and `mTKMRTRQR` under `KF7-320A.17[N]`. EL19A target code selects the matching 16-byte curves with `FFFF1D7D.bit7` and stages their lookup results at `FFFF1306` and `FFFF1307`. This is a strong target-family/selector match, but the donor's descriptions and conversion metadata are not used to assign target units.

Both stock payloads are all zero. The pinned image initializes `FFFF1D7D.bit7` clear via `ROM[0x87CB].bit7`; no conclusion about active runtime fuel-octane detection or switching between numerically distinct target payloads follows. There is no proven def-use connection from these staged values to `FFFF1992`, `FFFF85CB` or the ATU-II Timer11 programming path.

## Relation to the previously discussed trim maps

The V23 frozen trim family remains unchanged:

- `0x09B2E` — `mMADVTRMC` analogue, cold-engine trim.
- `0x09C2E` — `mMADVTRMH` analogue, warm/high-octane trim.
- `0x09DAE` — `mMADVTRMR` analogue, warm/regular-fuel trim.

Their cells remain raw UBYTE. The pointer chooser is `FFFF1D7D.bit7`; its initial clear state selects `0x09C2E`, and `0x09C2E/0x09DAE` are byte-identical. This is not evidence of a currently active numeric octane switch.

Earlier labels for `0x0E46C/0x0E47C` (`mTADVC1/2`), `0x0F312–0x0F322` (`mTTRADV*`), `0x0E590` (`mTCRADV`) and `0x1064C` (`mTFNCRADV`) were not rewritten in this checkpoint.

## Nissan patent context — architecture only

Two Nissan patents support the plausibility of a layered ignition strategy, but neither establishes these EL19A object correspondences:

1. [US5884605A — Controller and control method for engine ignition timing](https://patents.google.com/patent/US5884605A/en), assigned to Nissan Motor Co., Ltd. It describes setting a basic ignition timing, calculating a correction amount from a target-torque proportion, and applying that correction to the basic timing. Its disclosure also describes basic timing offset from MBT and trimming-map retard for knock, surge, combustion-pressure-rise and torque-transition considerations. This supports the general distinction between a base timing and separate correction stages.
2. [US4630584A — Fuel octane responsive internal combustion engine ignition system](https://patents.google.com/patent/US4630584A/en), assigned to Nissan Motor Co., Ltd. It describes regular- and high-octane ignition schedules and a knock-based determination that can select a higher-octane schedule. This provides historical Nissan context for the A2L's regular/high-octane naming, not proof of EL19A runtime octane adaptation.

These patents are strategy examples, not software specifications for the 2008 Versa. No patent passage is used as proof of a target address, RAM variable, map unit, selector predicate or spark result.

## Remaining boundary

The earlier four staged bytes `FFFF108D`, `FFFF108E`, `FFFF108F` and `FFFF1D13` are still only proven local staging/derived state from `sub_4410E`. This label promotion does not connect the newly identified K2Y/K1 or torque-down lookup outputs to those bytes, nor to `sub_46E42` / `FFFF1992` / `FFFF85CB`. The forward reader trace remains the correct next discriminator.

## Sources

- `CONTROL/WO65312.md` — original V6 A2L metadata extraction and family/function descriptions.
- `EVIDENCE/EL19A_IGNITION_A2L_CHAIN_PROGRESS_2026-12-25.md` — target match, reader sequence, staging fields and raw-scaling cautions.
- `EVIDENCE/EL19A_IGNITION_DEFINITION_RECONCILIATION_2026-12-25.md` — frozen trim labels and selector correction.
- `CONTROL/WO90274.md` / `EVIDENCE/EL19A_MR18_MR20_IGNITION_SIGNAL_PATH_V1.md` — terminal timing/coil boundary and remaining open joins.
- Pinned target ROM SHA-256 and annotated Stage-16 listing SHA-256 as stated above and in the cited work order.
