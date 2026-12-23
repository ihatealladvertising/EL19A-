# V23 RPM Axis Sanity Correction Pass — 2026-12-22

**Disposition:** REVIEW BRANCH ONLY; do not release or use for tuning.  
**Base:** `main` at `0257b0d70e79b8e5fd445104c439f736a8f79891`.  
**Original V23 preview blob:** `f28730250c752c9d5db3a9749fc63178b5ae7be7`.  
**Edited preview:** `out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml`.  
**Branch:** `review/v23-rpm-axis-corrections-20261222`.  
**Latest preview blob:** `084b1c781c9954976dca24a4e6f5dfb4a1be6817`.  
**Target ROM:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Summary

The pass checked the stored breakpoint bytes in the pinned target ROM rather than treating existing XML axis captions as evidence. Several V23 RPM axes had 400 RPM/bin applied to values whose resulting ranges were far outside a plausible engine-speed domain. Other axes were reversed or mislabeled as RPM despite being raw query vectors.

### Corrections made

| Address | V23 presentation | Review-branch presentation | Basis |
|---|---|---|---|
| `0x0E2A1` | 400 RPM/bin | 50 RPM/point, provisional | Bytes `[16,24,56,64]` -> 800..3200 RPM; 400/bin implied 6400..25600. Prior target-axis work identifies this as an RPM-indexed idle correction axis. |
| `0x0F54E` | 400 RPM/bin | 50 RPM/point, provisional | `[0,44,70,80]` -> 0..4000 RPM; 400/bin implied 0..32000. |
| `0x0F49E` | 400 RPM/bin | 50 RPM/point, provisional | `[24,40,56,64,72,80,88,104]` -> 1200..5200 RPM; 400/bin implied 9600..41600. |
| `0x0F4AE` | 400 RPM/bin | 50 RPM/point, provisional | Same plausible 1200..5200 RPM sequence. The paired `0x0F4CA` remains the raw query-index axis. V20 evidence corrected the earlier V19 axis/query association; the 400-RPM multiplier remains implausible. |
| `0x0E5CC` | 400 RPM/bin | 50 RPM/point | `[14,40,96,136]` -> 700..6800 RPM; 400/bin implied 5600..54400. |
| `0x0F186` | 400 RPM/bin | 50 RPM/point, provisional | Shared eight-point vector `[20,36,52,68,84,100,116,132]` -> 1000..6600 RPM; 400/bin is implausible. Six conditional-family roots share this vector. Their Z payloads remain unchanged. |
| `0x0F576` / `0x0F57E` | RPM / raw AN27 ADC, respectively | provisional RPM at 50 RPM/point / raw ADC counts | Follow-up corrected the first-pass reversal: `0x0F576=[20,24,32,40,56,72,88,112]` is queried by U8[FFFF85A4] and displays 1000..5600 RPM; `0x0F57E=[65,80,100,120,130,140,150,155]` is queried by U8[FFFF84BA] and remains raw AN27 ADC. Do not label the raw ADC axis as temperature. |
| `0x0F226` / `0x0F22E` | RPM at 400/bin / raw-X | RPM at 50/point, provisional / raw-X | Retained the later V23 query-role assignment (Y queried by the `FFFF85A4` snapshot; X derived from `U16[FFFF8494]`) but rejected 400/bin: `0x0F226=[14,24,32,42,53,63,74,84]` gives a plausible 700..4200 RPM at 50/point, versus 5600..33600 at 400/bin. The physical relationship of the final `FFFF85A4` byte remains unresolved under WO90260, so this presentation is explicitly provisional. |
| `0x0ECEE` inline static grid | 3200..51200 RPM | 400..6400 RPM, provisional | The query transform is `q=min(max(U8[FFFF85A4]-8,0)<<1,255)`. Under the plausible 50-RPM/count interpretation, the inverse is `RPM=400+25*q`, not `3200+200*q`. Keep provisional because WO90260 leaves the final byte's physical unit unresolved. |
| `0x0E678` / `0x0E688` inline grids | Named RPM, raw scale | 0..6000 RPM at 25 RPM/point, provisional | Both dashpot tables use the explicit monotonic grid `0,16,...,240`; 25 RPM/point gives the normal 0..6000 RPM range. No target reader/unit proof was added in this pass. |

### Deliberately retained

- `0x0F8F2` remains `Axis_RPM_x3p125`: re-reading the exact ROM bytes gives `[0,25,50,100,150,200,300,400,500,600,675,700,725,750,775,800]`, which maps to a plausible 0..2500 RPM range. A preliminary parser pass had accidentally read the parent table's payload instead of this nested axis; that false lead was reverted.
- The known `Axis_RPM_x50`, `Axis_RPM_x25`, `Axis_RPM_x12p5`, `Axis_RPM_u16_shll8`, and other already plausible axes were not globally rescaled.
- Z-cell scalings, table payloads, and the V22 baseline were not changed.
- No semantic promotion was made from donor shape alone.

## Evidence boundaries

- `EVIDENCE/EL19A_V19_RPM_AXIS_BATCH_V1.md` records the earlier target RPM axis sweep, including the `0x0F576` AN27 temperature association, `0x0F57E` RPM association, `0x0E5CC` 50-RPM axis, and the 50-RPM examples at `0x0E2A1`, `0x0F54E`, and `0x0F49E`.
- `CONTROL/WO90260.md` and its evidence report explicitly leave the final physical interpretation of `FFFF85CC/FFFF85A4` unresolved. Therefore breakpoint-range corrections tied to that byte are marked provisional, not target-verified.
- WO90246/V18–V21 evidence records the ROM-resident `0x0F226` / `0x0F22E` pair and the later query-role assignment. The 50-RPM scale on `0x0F226` remains a range-based provisional inference in this patch.
- This pass does not claim that every RPM-labelled axis has been semantically traced, nor that the entire V23 XML is ready for tuning.

## Validation performed

- Target ROM was fetched from the repository and its decoded length was exactly 1,048,576 bytes.
- The edited XML still contains 763 table nodes and 385 axis nodes.
- XML tag nesting check: 0 mismatches, 0 unclosed tags.
- No remaining `Axis_RPM_x400_P` or `Axis_RPM_x200_plus3200_Static` assignments.
- No axis still has an RPM title paired with `Raw_UBYTE` or `Raw_UWORD` scaling.
- This was a structural/tag-balance check, not a RomRaider application import or full project regression run.

**No changes were made to `main`. No PR has been opened.**


## Follow-up correction and A2L hypothesis pass (2026-12-22)

This section supersedes the earlier first-pass interpretation of `0x0F576/0x0F57E`.

### Idle and ETC axes

- Idle Speed Correction Maps `0x0AC12` and `0x0A652` use `0x0E2A1=[16,24,56,64]`, provisionally displayed as **800, 1200, 2800, 3200 RPM** at 50 RPM/breakpoint. Their previous 400-RPM/bin display was wrong.
- ETC diagnostic maps `0x0AB62` and `0x0AB72` are paired 4x4 UBYTE **ETC diagnostic threshold maps**, not fuel-cut timing maps. They share payload and axes but use different query-1 sources and result cells.
  - RPM axis `0x0F54E=[0,44,70,80]` -> **0, 2200, 3500, 4000 RPM** at a provisional 50 RPM/breakpoint.
  - Second axis `0x0F552=[0,23,40,45]` is `Q(TVO)/16`. `FFFF33EC` is `Q(TVO)` from `0x10F8A(FFFF14C8)>>2`; the map call queries `min(U16[FFFF33EC]>>2,255)`.
  - Map A query-1 is `U8[FFFF33E6+8]`, result `FFFF2B4B`; Map B query-1 is `U8[FFFF859C+8]`, result `FFFF2BF7`. Z values remain raw threshold counts; the threshold's physical unit is unresolved.
- The `0x0A452` roles are corrected: `0x0F576` is the RPM axis with a provisional 50 RPM/breakpoint scale; `0x0F57E` is the raw AN27 ADC axis from `FFFF84BA`, not a temperature-scaled vector.

### 0x0C0D6 working interpretation

The 16x16 UWORD surface is now named **Engine Torque Model / Monitor Correction Surface** as a provisional function hypothesis:
- X `0x0FBF0`: 0.1953125 RPM/count gives a plausible 800..7200 RPM range.
- Y `0x0FB02`: 1/128 per count gives a plausible normalized-load range 0.25..3.75.
- Z: 0.1 Nm/count gives a plausible 14.3..160.0 Nm range.
- This fits the 16x16 torque-family Nissan A2L candidate set recorded in WO65133 (`mMRDRTQSP`, `mMRDTSP_S`, `mMTFDD`, `mMTFDDS`, `mMTFDDS_S`) and the target cylinder-cut gate / bounded monitor-state chain. Exact A2L identity, reader/query scaling, and physical output endpoint remain unproven. All three scales are explicitly provisional.

### M4R A2L hypothesis status

All 31 former `M4R-QUARANTINED` V23 objects are now represented as **M4R A2L hypotheses**, not quarantined items. The XML carries explicit provenance flags: `architecture_transfer_allowed=false`, `is_target_proof=false`, and `semantic_equivalence_asserted=false`. The donor is used for source-local semantic/conversion hypotheses only; no EMS3110 RAM layout or execution behavior is transferred to SH7058. The exact LPG-suffixed symbol `Ctp_eal_l_ti_i_cor_lpg` was not found in the checked `RD9A0200_INV.A2L`; the related `Ctp_eal_l_ti_i_cor_alco` characteristic provides the matching `Ctb_eal` domain and factor-conversion family. Therefore the LPG wording is a family-level hypothesis, not an exact symbol match.

A2L-guided conversions added where target vectors, queries, and storage geometry align include:
- Engine-air-load correction: `0x0E082/0x0E934`, `0x0F072`, `0x0FA42/0x105FC`, and the `0x1031C` engine-air-load conversion curve.
- Intake-air-temperature linearization: `0x0F38E`, `0x1109A`, `0x12D98`.
- Coolant-temperature voltage axis: `0x10EAA`.
- Key-off throttle-closure temporization: `0x100BE`, `0x12A0E`, displayed in seconds.
- After-start fuel-mass decrement: `0x10AF4`, `0x10B14`, displayed in mg/stroke.
- Oil-temperature conversion curves: `0x0E6F8`, `0x0EC08`, `0x104EC`, `0x12B0E`.
- Idle start/after-start offset candidates: `0x0F48E`, `0x0EF94`, `0x0EC30`.
- Additional candidate scalings: `0x0E708` ADC0-derived query response (physical role unresolved; see follow-up below), `0x0F21E` P/D share factor, `0x0F12E` initial integral power, and `0x1501C` injector-cut dead-zone factor.

Contradicted or weak donor matches remain raw or explicitly provisional; examples include `0x0E634`, `0x0E898`, `0x0F0FE`, `0x0F12E` axis context, `0x1003E`, `0x10B34`, `0x10B44`, and `0x110DA`. The XML does not claim all 31 have verified target semantics.

### Alternate rev-limiter gate

`0x095DC` and `0x095E4` contain `0xFFFE`, treated as the disabled alternate entry/recovery gate sentinel. They are now raw UWORD values; applying the normal RPM scale would produce a fictitious 819175 RPM.

### Follow-up validation

- V23 remains 763 tables / 385 axis nodes.
- XML tag nesting check: 0 mismatches, 0 unclosed tags.
- No `M4R-QUARANTINED` labels/categories remain.
- No `Axis_RPM_x400_P` or `Axis_RPM_x200_plus3200_Static` assignments remain.
- The review branch remains separate from `main`; no PR has been opened.
- These are review-branch hypotheses and definitions; no RomRaider application import/regression run has been performed.

## Follow-up: 0x0E708 query provenance and M4R comparison — 2026-12-23

**Disposition:** REVIEW-BRANCH XML UPDATE ONLY. `main`, the V22 baseline, ROM, LST and calibration payloads are unchanged.

### Target-side query source

The `0x0E708` reader is `sub_22DF8` at PC `0x452EE`. Its query byte is written to `FFFF11BC` at PC `0x4521A`:

- `FFFF852A` is read at `0x451FE`.
- `FFFF852A` is a snapshot of `FFFF858A`, copied in the 96-byte `FFFF8534 -> FFFF84D4` snapshot.
- `FFFF858A` is written at `0x35A2C` as `min(U16[FFFF17BA] >> 2, 0xFF)`.
- `FFFF17BA` is written by `INT_TRAPA62` from the SH7058 ADC0 data register `FFFFF800`, with a right shift of five. Combined source expression: `U8[FFFF852A] = min(U16[FFFFF800] >> 7, 0xFF)`.

The physical signal connected to ADC0, and its engineering units, are **not established**. The A2L calls `FFFF17BA` a UBYTE measurement, while the target reads it as a UWORD; its A2L conversion must not be transferred to the target operation.

### Exact 0x85B3 clamp direction

Pinned LST lines 115168–115183 show:

- `0x451FE`: `mov.b @(r0,r2), r7` reads `FFFF852A`.
- `0x45200`: `mov.b @(6,r10), r0` reads ROM `0x85B3`.
- `0x45206`: `cmp/ge r6,r7`; `0x45208`: `bt loc_4520E`.
- When the sample is below the ROM byte, `0x4520A/0x4520C` replace it with the ROM byte; otherwise the sample is retained.
- ROM `0x85B3 = 1`. Therefore `U8[FFFF11BC] = max(U8[FFFF852A], 1)`.

This establishes a floor of one, **not** the upper cap of one stated in the older WO65302 correction summary. The V4 static query-register formula is consistent with the instruction sequence. The corrected formula is used in the V23 preview description.

### Why the M4R names do not transfer

The M4R-712/-746 A2Ls declare:

- `ip_cur_ad_sp` under `IGRE_Dwell_time_ad_appl_inci`, with its own `n_32` engine-speed axis.
- `ip_td` as a battery-voltage × engine-speed dwell-correction map.
- `ip_td_fac` as a dwell boost factor, also with battery-voltage and engine-speed axes.

EL19A `0x0E708` is an 8-point UBYTE curve queried by an ADC0-derived byte. Its one-dimensional input contract does not match M4R's RPM-only `ip_cur_ad_sp` axis or the two-dimensional battery-voltage × RPM `ip_td` contract. The CF48D V6 `mTDWLVB` payload resemblance remains morphology-only. No target-side evidence proves alternator current, amperes, dwell time, battery voltage, or a coil endpoint.

### Result path and XML disposition

The lookup result is staged at `FFFF11BD`, but it is also held in a register and used in the product with the `0x0E700` result and a ROM-selected multiplier. The product passes through the `/0x14000` helper path, is clamped and contributes to internal byte `FFFF1D4D`. The bounded trace does not reach a coil command, dwell accumulator, timer compare or alternator-control output. The stored `FFFF11BD` cell itself has no indexed reader; this does not make the in-register result unused.

The review preview now presents `0x0E708` as **ADC0-Derived Query Response Curve [physical role unresolved]**, with raw UBYTE values and a raw `0..224` query grid at 32-count intervals. The unsupported amp conversion and RPM axis are removed. No donor symbol is assigned.

**Review-only:** edited preview blob is recorded by the branch commit; no merge, PR or change to `main` was made.