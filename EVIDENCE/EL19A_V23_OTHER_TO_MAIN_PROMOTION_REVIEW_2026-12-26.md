# V23 Other-to-Main promotion review — 2026-12-26

**Disposition:** Applied to the canonical V23 RomRaider XML and synchronized TunerPro XDF. Eleven entries were promoted on target-side functional evidence; three additional entries were promoted provisionally under the relaxed review threshold. No table axis, storage type, calibration value or scaling expression was changed.

**Target:** Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, 1 MiB.

## Promoted entries

### Target-backed functional promotions

| Address | Role | Main category | Qualification retained |
|---|---|---|---|
| `0x10EAA` | Pedal-ratio upper envelope | ETC / Pedal Progressivity & Ratio | Raw UWORD; physical units unresolved. Exact payload twin `0x12B3E` is already Main. The M4R `mTFDMAX_S` donor label is not retained. |
| `0x10ECA` | Pedal-ratio lower baseline | ETC / Pedal Progressivity & Ratio | Raw UWORD; physical units unresolved. Exact payload twin `0x12B5E`. |
| `0x12B5E` | Mirror pedal-ratio lower baseline | ETC / Pedal Progressivity & Ratio | Raw UWORD; paired with existing Main upper mirror `0x12B3E`. |
| `0x10246` | APS progressivity Q15 multiplier | ETC / Pedal Progressivity & Ratio | Target arithmetic proves Q15; all stock cells unity `0x8000`. |
| `0x12A8E` | Mirror APS progressivity Q15 multiplier | ETC / Pedal Progressivity & Ratio | Target arithmetic proves Q15; all stock cells unity `0x8000`. |
| `0x10AC4` | QH0 throttle-flow potential upper-limit vector | ETC / Throttle Flow (QH0) & TVO Conversion | Target-active, stock-constant `0xFD50`; raw UWORD, physical units/tunability unresolved. |
| `0x10AE4` | QH0 upper-limit multiplier | ETC / Throttle Flow (QH0) & TVO Conversion | Target-active, stock-constant `0xFFFF`; raw UWORD, physical units/tunability unresolved. |
| `0x0D856` | Gated 8×8 torque-correction surface | Torque & Corrections / Active 3D & 2D Correction Surfaces | Read by `sub_6B160` under the `0x8B52.bit5` gate; staged at `FFFF1638`, blended into `FFFF164C`. Stock values neutral `0x8000`. Donor `mTEHOSMAP` identity deliberately not asserted. |
| `0x0C2D6` | Pressure/barometric compensation surface | Airflow & MAF / IAT, Pressure & Corrections | Target-active 8×8 UWORD Q12 surface; all cells `4096` (unity). Target axes remain raw; exact donor symbol/pressure units unresolved. |
| `0x10D7A` | Paired pressure/barometric compensation factor curve | Airflow & MAF / IAT, Pressure & Corrections | Target-active 16-point UWORD Q12 curve; cells `4096` (unity). Donor `mMPAMBFAC` identity/units not imported. |
| `0x10954` | Maximum engine-output torque curve, used as alternate-branch bound | Torque & Corrections / Engine Torque | Target reader `sub_22F80` verified; A2L `mTMAXPTQ` is a strong family cross-reference. Raw UWORD and raw axis retained; donor Nm conversion not target-proven. |

### Provisional promotions — relaxed threshold

| Address | Provisional role | Main category | Remaining caveat |
|---|---|---|---|
| `0x0ED44` | Minus-KTW rotation compensation (`mTMKN` family) | Fuel Delivery / Main & Enrichment | Target reader/query and warm-up enrichment family match; exact A2L name is provisional. Query physical scale unresolved; raw sample-index axis retained. |
| `0x0E46C` | Coolant-indexed splashing-noise correction (`mTADVC1`) | Ignition Timing / Correction Inputs (Provisional) | AN27 ECT query/domain matched. Paired routine stages a nonnegative byte at `FFFF108C`; stock cells all zero and final spark/timer consumer unproven. |
| `0x0E47C` | RPM-indexed splashing-noise correction (`mTADVC2`) | Ignition Timing / Correction Inputs (Provisional) | `FFFF85A9` query and 400-RPM grid matched. Paired routine stages a nonnegative byte at `FFFF108C`; stock cells all zero and final spark/timer consumer unproven. |

The `0x0E46C/0x0E47C` pair is explicitly provisional; the promotion does not claim either curve currently changes stock spark timing.

## Audited exclusions — remain in Other

- `0x0AF72/0x0ADF2`: paired state-dependent lookups; physical query domains and cam/solenoid endpoint unresolved. 350Z/CF48D dual-cam analogy is not transferable proof for this single-intake-cam target.
- `0x0A452`: live temperature-indexed surface; generic scheduler-state destination unresolved.
- `0x0B422`, `0x0B4A2`, `0x0B522`, `0x0B5A2`: signed indexed surfaces with unresolved secondary-index semantics; not promoted as knock maps.
- `0x0F256`: VSS-indexed candidate resolves to diagnostic/qualification state, not a proven speed limiter or physical actuator input.
- `0x0F4BE`, `0x0E828`, `0x0E7E0`: ETC active-window/GOV/idle candidates with unresolved consequential consumers.
- `0x0E9BC`, `0x0E9C4`, `0x0E9EC`: wall-wetting and idle pressure/IAT candidates without a proven operative destination.
- `0x0EE08/0x0EE28`, `0x0EE96`, `0x0EF9C`, `0x0F0DE`, `0x0F10E`, `0x1008E`: conditional air-quantity, barometric WOT, stack-query and fuel-learning candidates whose physical identity or consumer chain remains incomplete.
- `0x10D6A`: target axis/breakpoint object paired with absent data root `0x10BB8`; not an independent calibration surface.
- `0x1501C`, `0x1074C`, `0x1075C`, `0x1108A`: consumers/donor analogies unresolved; no Main promotion.
- Diagnostic/monitor thresholds and internal gates remain in Other, not the normal tuning catalogue.

## Cross-reference policy

M4R, V6/Juke A2Ls, XDF anchors and CF48D XML were used as symbol/function/shape maps. EL19A target reader, query, arithmetic and sink evidence governs promotion. Donor scaling and units were not imported where target code did not prove them. CF48D limitations are recorded in `CONTROL/WO70017.md`; its XML does not provide complete row values, storage widths or scaling.

## Definition and validation result

- XML root count remains 466: **328 2D**, **65 3D**, **73 1D**.
- Main/Other disposition is **235 / 231** (was 221 / 245).
- XDF title, description and category membership were synchronized against all 466 XML root items. XDF table dimensions were checked against XML; axes, addresses, storage widths, raw values and scaling math were retained.
- Export manifest refreshed: 466 items (393 tables + 73 scalars), 458 axes (216 address-backed; 242 static), 56 categories.
- 682 root/address-backed-axis extents fit within the pinned 1 MiB ROM address range. This is an address-bound check; no ROM byte was modified.

## Supporting repository evidence

- `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md`
- `EVIDENCE/EL19A_WEIGHTED_XML_TARGETED_TRACE_V1.md`
- `FINDINGS/records/FND-000024.md`
- `EVIDENCE/EL19A_V23_XDF_A2L_REFINEMENT_2026-12-23.md`
- `EVIDENCE/EL19A_V23_KF7_312_3A27_PROVISIONAL_LABEL_APPLICATION_2026-12-25.md`
- `EVIDENCE/EL19A_IGNITION_A2L_CHAIN_PROGRESS_2026-12-25.md`
- `EVIDENCE/EL19A_WO90254_0F256_FFFF2AC0_CONSUMER_V1.md`
- `CONTROL/WO70017.md`
