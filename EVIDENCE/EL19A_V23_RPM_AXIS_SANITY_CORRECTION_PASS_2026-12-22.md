# V23 RPM Axis Sanity Correction Pass — 2026-12-22

**Disposition:** REVIEW BRANCH ONLY; do not release or use for tuning.  
**Base:** `main` at `0257b0d70e79b8e5fd445104c439f736a8f79891`.  
**Original V23 preview blob:** `f28730250c752c9d5db3a9749fc63178b5ae7be7`.  
**Edited preview:** `out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml`.  
**Branch:** `review/v23-rpm-axis-corrections-20261222`.  
**Latest preview blob:** `ea8256073bf9bd2480216c25e4b2137f6837ce3f` (GOV/GOV3 working-definition promotion to main, 2026-12-25).  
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

## Follow-up: wider consumers of the ADC0-derived query byte — 2026-12-23

**Disposition:** RECORD_ONLY / REVIEW-BRANCH EVIDENCE ADDENDUM. No XML, ROM, LST, A2L, calibration payload, work-order lifecycle or `main` change. This follow-up asks whether the additional consumers narrow the physical identity of the ADC0-derived input.

### 1. Source chain retained

The target-side chain remains:

```text
U16[FFFFF800] (ADDR0)
  -> INT_TRAPA62: >> 5 -> U16[FFFF17BA]
  -> sub_35A02: >> 2, saturate to UBYTE -> U8[FFFF858A]
  -> 96-byte snapshot FFFF8534 -> FFFF84D4 (+0x56)
  -> U8[FFFF852A]
```

Combined expression:

```text
U8[FFFF858A] = min(U16[FFFFF800] >> 7, 0xFF)
U8[FFFF852A] = snapshot(U8[FFFF858A])
```

This is the target's ADDR0 result register, not a physical pin name. The existing A2L label on FFFF17BA (`vSTBICN`) is not adopted: A2L declares UBYTE storage while the target producer/consumer chain reads FFFF17BA as UWORD.

### 2. Independent consumer evidence

**Snapshot byte FFFF852A**

- The WO65118 exact-address index contains 81 byte-width reads and zero indexed writes for FFFF852A. Representative reader functions include `sub_38592`, `sub_3C590`, `sub_45160`, `sub_772D6`, `sub_7D006`, `sub_839BC`, `sub_952EC` and `sub_9881E`.
- The zero-write index result is not a producer contradiction: that index does not model the 96-byte structure-copy transport. The subsequently verified source is FFFF858A, copied to FFFF852A at offset +0x56.
- In the P1715 callback paths, FFFF852A is required to be at least 0x64 (100). The source report explicitly leaves this as a raw threshold, not a temperature, pressure, speed or load test.
- In the separate 0x110DA eligibility path, `sub_90EA4` passes FFFF852A as R6 to `sub_91802`. The callee emits a composite Boolean result through the caller's FFFF97D0 output pointer. Its other inputs include FFFF84BE, FFFF84C1 (the separately identified AN27/F406 NTC-derived byte), FFFF1CD8, and multiple state/threshold fields. The report calls FFFF852A an auxiliary byte; it does not assign an individual physical meaning or establish which predicate test, if any, uniquely identifies it.

**Source byte FFFF858A before the snapshot**

The P1715 source-lineage addendum also records three other consumers reading the source-bank byte directly:

- `sub_34A90`, PC 0x34AAE: unsigned comparison against 0x64, with a separate U16[FFFF85DA] > 0x18 condition.
- `sub_34B10`, PC 0x34B26: corresponding 0x64 / FFFF85DA threshold pair under a separate mode branch.
- `sub_B7890`, PC 0xB79DE: unsigned comparison U8[FFFF858A] >= ROM[0x8F22] (0x83), with additional guards on FFFF99F1, FFFF860D, FFFF1D48 and FFFF8602; passing sets bit 5 in FFFF3F3F.

These are real threshold/state consumers, but the evidence does not establish a voltage-specific fault code, sensor type or engineering unit. The two 0x64 checks and the 0x83 check are not, by themselves, a voltage window.

### 3. ADC-register distinction

Do not conflate the ADC0 peripheral bank with result register ADDR0:

- The FFFF852A source chain reads U16[FFFFF800], i.e. ADDR0.
- The separately documented polled helper `sub_2AA64` uses selector 0x07 to select ADC0-bank channel 7 and read ADDR7 at FFFFF80E; selector 0x16 selects ADC1-bank channel 10 / ADDR22 at FFFFF834. Those callsites do not identify the physical source of ADDR0.
- The static descriptor-like ROM records beginning at 0x13B50 were independently found to have no code consumer in this calibration. They cannot supply a channel-to-pin mapping for this input.
- The currently inspected evidence does not resolve the board net/pin, ADC configuration or acquisition contract responsible for the ADDR0 sample consumed by INT_TRAPA62.

### 4. Assessment

The added consumers strengthen the functional description from “a byte used in one timer-offset calculation” to **an ADC0/ADDR0-derived internal byte reused by timer-offset arithmetic and multiple threshold/eligibility gates**.

The decreasing timer-offset formula is directionally compatible with a voltage-dependent compensation input: a larger raw sample produces a smaller offset term. That is only a compatibility observation, not a unique signature. The separate threshold and eligibility consumers do not discriminate battery voltage from another analog input or scaled state variable. The input's physical identity, board net, engineering units and fault interpretation therefore remain **UNRESOLVED**. Battery voltage remains a candidate hypothesis, not a verified label.

### 5. Next discriminating evidence

The next useful target-side discriminator is the acquisition/configuration provenance for ADDR0 itself: establish whether/how channel 0 is selected or continuously converted, which routine/configuration owns the ADC0 control state, and whether the conversion is refreshed independently of the periodic INT_TRAPA62 reader. If the firmware does not encode that mapping, a board schematic or measured pin-to-ADDR0 correlation will be required. Repeating the M4R A2L name comparison or importing a voltage scale from another ECU would not resolve this boundary.

### 6. Reused evidence

- `EVIDENCE/EL19A_WO90228_INJECTOR_OFFSET_PRODUCER_V11.md`
- `EVIDENCE/EL19A_WO90232_P1715_QUERY_SOURCE_LINEAGE_V1.md` and `EVIDENCE/EL19A_WO90232_P1715_QUERY_SOURCE_MATRIX_V1.tsv`
- `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_110DA_TARGET_ROLE_V1.md`
- `CONTROL/ARCHIVE/2026-12-13/WO65329.md` and `CONTROL/ARCHIVE/2026-12-13/WO65170.md`
- `EVIDENCE/ARCHIVE/2026-12-13/EL19A_WO104_SUB_2AA64_SELECTOR_MAP_V1.md`

No new WO was created. No merge or PR was opened. This branch remains a review-only branch.


## Follow-up: AN0 acquisition, scan setup and PID 0x42 scaling — 2026-12-23

**Disposition:** REVIEW-BRANCH EVIDENCE ADDENDUM. This supersedes the earlier statement in the 2026-12-23 wider-consumer follow-up that the ADC0 physical role was wholly unresolved. Firmware-level meaning is now strongly established as the control-module-voltage measurement used by OBD PID 0x42. Board-net/pin conditioning remains unresolved. No ROM, LST, A2L or work-order lifecycle change.

### 1. SH7058 hardware register semantics (Renesas manual)

The SH7058 Hardware Manual, Rev. 3.00, §17.2.1 / page 625 and Table 17.3, establishes:

- ADDR0..ADDR31 are 16-bit read-only conversion-result registers corresponding one-to-one to analog inputs AN0..AN31; specifically **AN0 → ADDR0**.
- The A/D converter result is 10-bit. Its upper eight bits occupy the upper byte of ADDR; the lower two result bits occupy bits 7..6 of the lower byte. The other six lower-byte bits are invalid.
- Therefore, for the 10-bit conversion code `C0`, the register representation is `U16[ADDR0] = C0 << 6`, and `U16[ADDR0] >> 6 = C0`.

Section 17.4.2 / page 640 describes scan mode: ADCSR ADM1:ADM0 selects 4-, 8- or 12-channel scans; channel selection is in low-to-high AN order. ADCR.ADCS=0 with ADST=1 performs one scan cycle; ADCS=1 with ADST=1 performs continuous scanning. ADST clears automatically after the single cycle.

Reference: [Renesas SH-2E SH7058 Hardware Manual](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual), §17.2 and §17.4, printed pages 625–640.

### 2. Target-side ADC0 selection and conversion path

Pinned listing SHA-256 remains `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**`sub_2AA64` selector 0 (AN0 single conversion):**

- Selector 0 enters the helper's ADC0 branch. The routine constructs result base `FFFFF800`, ADCR0 pointer `FFFFF819`, ADCSR0 pointer `FFFFF818), and channel-select byte 0.
- It clears ADCR0.ADST, writes selector 0 to ADCSR0, clears the stale ADCSR0.ADF flag, sets ADCR0.ADST, polls ADCSR0.ADF until conversion completes, clears ADF/ADST, and reads the UWORD at `FFFFF800 + 2×0 = FFFFF800` (ADDR0).
- The helper then writes `0x13` to ADCSR0 and sets ADCR0.ADST again. `0x13` is ADM1:ADM0 = `01` (4-channel scan) plus channel field `0011`, selecting the AN0–AN3 group. This is a code-proven scan-group setup, not an inferred register name.
- The helper leaves ADCR0.ADCS (bit 4) unchanged. Its reset value is `0x0F`, where ADCS=0; on that reset-default state, the initiated group scan is single-cycle. The code examined does not set ADCS to 1, so **continuous AN0–AN3 scanning is not established**. A separate/aliased writer to that control bit outside the reviewed access path is not globally excluded.

**Four-sample AN0 averaging path:**

- `sub_25732` initializes selector R4=0, calls `sub_2AA64` four times, accumulates each UWORD result after `>>5`, then shifts the sum right four and returns the low byte.
- With the SH7058 ADDR layout above, each `ADDR0 >> 5` is twice the 10-bit code. Four samples summed and divided by 16 yield approximately the average 10-bit AN0 code divided by two (integer truncation).
- `sub_AA460` calls `sub_25732` in its selector/state branches (including call PCs `0xAA52E`, `0xAA618` and `0xAA712`) and stores the returned byte in its internal status structure. The wider application-specific function of that comparator remains outside this trace.

**Periodic snapshot path:**

- `INT_TRAPA62`'s `loc_25220` reads ADDR0, ADDR1, ADDR2 and ADDR3 at offsets 0, 2, 4 and 6 from `FFFFF800`. ADDR0 is shifted right seven and stored to UWORD `FFFF17BA).
- `sub_35A02` then reads that UWORD, shifts right another two, caps at 255 and writes `FFFF858A). Thus the exact byte is `min(ADDR0 >> 7, 255) = min(C0 >> 1, 255)`.
- The subsequent 96-byte snapshot maps `FFFF858A` to `FFFF852A` (+0x56).

The fixed ADDR0..ADDR3 reader itself does not select a channel; the explicit selector-0 path above proves that AN0 is also sampled on demand by the shared ADC helper. The post-conversion `0x13` write explains how the same helper configures the AN0–AN3 scan group used by the fixed result-register reader. The exact trigger cadence of every scan cycle is not claimed.

### 3. OBD PID 0x42 provides the physical-domain discriminator

The repository's `INDEX/obd_mode01_pid_map.tsv` identifies PID `0x42` as **Control module voltage**, unit V, formula `(256*A+B)/1000`, and records the source read at `0xB9A94` from `FFFF858A`.

The pinned target listing at `sub_B89FE` / PC `0xB9A94` confirms the source and serializer:

- It reads `U8[FFFF858A]`.
- It forms `r4 = 80 × sample` using the shift/add sequence (`×5`, then `×4), splits that UWORD into high byte A and low byte B, and writes those two bytes to the PID response buffer.
- Therefore `256×A+B = 80×U8[FFFF858A]`, and the emitted OBD voltage is exactly `0.08 × U8[FFFF858A]` volts.

Combining the target producer and the SH7058 register layout:

```text
C0 = U16[ADDR0] >> 6                 ; 10-bit AN0 conversion
sample = min(C0 >> 1, 255)           ; FFFF858A
PID42_raw = 80 × sample
PID42_voltage_V = PID42_raw / 1000
               = 0.08 × sample
               = 0.04 × min(C0, 510) V
```

**Verdict:** AN0/ADDR0 is the ECU's firmware input for the OBD control-module-voltage measurement. This is strong target evidence for an ECU/module supply-voltage sense channel (commonly the vehicle supply/battery monitor), not an arbitrary temperature, MAF or RPM input. The upper clamp means the PID value saturates at 20.4 V.

This OBD contract resolves the software measurement domain; it does not identify the physical board net, connector pin, resistor-divider ratio, analog reference voltage or exact point at which the supply is sensed. Those remain unverified without schematic/board tracing or measurement.

### 4. V23 object 0x0E708 axis-domain consequence

`0x0E708` is queried with `max(U8[FFFF852A],1)`; FFFF852A is the snapshot of the same FFFF858A byte used by PID 0x42. Its input axis is therefore now supportable as **control-module voltage**, at 0.08 V per raw query count. The eight stored query knots `0,32,64,96,128,160,192,224` correspond to `0.00,2.56,5.12,7.68,10.24,12.80,15.36,17.92 V`. The runtime floor of one makes the effective minimum query 0.08 V.

This does not resolve the table's Z/output unit or terminal function. Keep the table category conservative and the Z scaling raw pending its consumer path; do not transfer an M4R dwell/alternator meaning.

### 5. Evidence files reused

- `EVIDENCE/EL19A_WO90228_INJECTOR_OFFSET_PRODUCER_V11.md`
- `EVIDENCE/EL19A_WO90232_P1715_QUERY_SOURCE_LINEAGE_V1.md`
- `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_110DA_TARGET_ROLE_V1.md`
- `EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.json`
- `INDEX/obd_mode01_pid_map.tsv`
- `EVIDENCE/EL19A_WO104_SUB_2AA64_SELECTOR_MAP_V1.md`
- `CONTROL/ARCHIVE/2026-12-13/WO65170.md`

No new work order was created. No change to `main`, no merge or PR, and no ROM/LST/A2L edits.


## Follow-up: 0x0E708 live result, alias-mediated Timer5 consumer and semantic reclassification — 2026-12-23

**Disposition:** REVIEW-BRANCH ADDITIVE CORRECTION. The earlier “internal-only / no timer-output endpoint” interpretation for the 0x0E708 composite is superseded at the whole-dataflow level. The direct-write/direct-read census at `FFFF1D4D` remains accurate (no direct indexed read was found), but it missed a structure-copy alias to `FFFF1CE3), which is read by the Timer5 interval calculation. No change to `main`, no new work order, no ROM/LST/A2L changes.

### 1. What the 0x0E708 bytes and voltage axis say

- Target payload at `0x0E708..0x0E70F`: `FF FF FF FF B2 8F 7F 4F` = `[255,255,255,255,178,143,127,79]`.
- Fixed query grid: `[0,32,64,96,128,160,192,224]`.
- The already established target query is `U8[FFFF11BC] = max(U8[FFFF852A],1)). `FFFF852A` snapshots `FFFF858A), the AN0/ADDR0-derived byte used by OBD PID 0x42; PID 0x42 establishes 0.08 V per query count.
- Therefore the query knots display as `[0.00,2.56,5.12,7.68,10.24,12.80,15.36,17.92] V`.
- The output is flat at its maximum through the first four knots, then decreases as control-module voltage rises. That shape is consistent with a voltage-dependent compensation multiplier; by itself it does not establish a dwell unit or physical actuator.

### 2. The E708 lookup result is live, even though FFFF11BD is not

Pinned target listing SHA-256 remains `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

At `sub_45160`:
- `0x452EE` calls `sub_22DF8` with table `0x0E708) and query `U8[FFFF11BC]`.
- `0x452F6` (JSR delay slot) zero-extends the returned E708 byte into R5. `0x452F8` writes a copy to `FFFF11BD`; the RAM staging byte has no identified reader.
- Crucially, the register value in R5 remains live. At `0x45308`, it multiplies the product already formed from R12 and the separate E700 lookup result. `sub_21AC0` at `0x4530A` applies divisor `0x14000`; the quotient is byte-clamped and staged at `FFFF14F7). It is min-qualified against `FFFF14F6` and the selected byte is stored at `FFFF1D12+0x3B = FFFF1D4D` at `0x45332`. A conditional `FFFF3632.bit3` override can replace it with `0x18` at `0x45340`.
- Thus `FFFF11BD` is a dead *copy*, not evidence that the E708 lookup result is dead. This corrects the overly broad dead-store conclusion repeated in earlier bounded reports.

The companion E700 curve is called separately at `0x452DA`; it is not the same lookup. Existing WO65302 evidence records that the E700 query is forced to 8 in this target by ROM bytes `0x85B0=0xA0` and `0x85B1=0x08`. The two lookup results nevertheless participate in the same product.

### 3. Copy alias closes the Timer5 GR5A/GR5B consumer

The producer and alias are in the same recurring state-update sequence:

1. `sub_20DCE` loads callback-table base `0x2187C` at `0x2120E` and iterates 122 callback entries at `0x21210–0x21218).
2. The callback list contains `loc_467CE` at ROM data `0x21980). `loc_467CE` runs a series of update routines and calls `sub_45160` at `0x4686C). Therefore the E700/E708 composite update occurs within the callback phase.
3. After the callback loop, `sub_20DCE` sets `R0=0x6A`, `R1=FFFF1CA8` and `R2=FFFF1D12`, then calls `sub_2245C) at `0x21234`. The helper performs a bytewise structure copy. This carries source offset `+0x3B): `FFFF1D12+0x3B (FFFF1D4D) -> FFFF1CA8+0x3B (FFFF1CE3)`.
4. `INT_ATU11_IMI11B` at `0x27EB4–0x27EBA` reads `U8[FFFF1CA8+0x3B] = U8[FFFF1CE3]`. The byte is summed with ROM UBYTEs `0x8BA8` and `0x8ABD`, saturated to 255, multiplied by `U32[FFFF85C4+0x20] = U32[FFFF85E4]`, scaled through `sub_21BE4) with divisor `0x708`, and clamped by UWORD ROM value `0x9434`. The resulting interval term contributes to the GR5 compare-time calculation.
5. `INT_ATU11_IMI11B` writes Timer5 `GR5A` (`FFFFF4E2), `GR5B` (`FFFFF4E4`). WO65106 independently establishes that Timer5 A/B events schedule Timer11 `GR11A` and conditionally update APC pulse-control bits at `FFFFF700), gated by Port D direction bits at `FFFFF746).

This is a target-proven, alias-mediated contribution from the E708 result to a Timer5/Timer11/APC pulse-timing path. It is not a direct write from E708 to an output register; it is one input to a state- and timer-dependent interval calculation.

### 4. Donor evidence and best current function label

- The target's exact 8-byte E708 payload matches the V6 A2L curve `mTDWLVB` at donor address `0x0000D036). The donor description is **“Dwell battery (-2/3) power table”**, type UBYTE CURVE, with a donor compu-method. The crosswalk explicitly marks this as a **donor hypothesis**, not target proof.
- The companion E700 payload matches V6 `mTDWLNE` (“Dwell speed 2/three power table”). This pair plus the E708 voltage query and descending curve shape supports a dwell-family interpretation.
- M4R `ip_cur_ad_sp` remains rejected as a direct match: its declared axis is `n_32` engine speed, whereas the target E708 query is module voltage. No M4R axis, scale or symbol is transferred.

**Recommended semantic description:** `Control-module-voltage-dependent pulse-timing compensation factor [dwell-family hypothesis]`.

**Confidence separation:**
- **High:** voltage query domain; E708 lookup result is live in the composite; alias to FFFF1CE3; Timer5 GR5A/GR5B interval contribution; downstream Timer5→Timer11/APC pulse-control chain.
- **Medium:** it is a voltage-dependent timing correction factor in the APC pulse-scheduling path; the exact V6 `mTDWLVB` donor strongly supports a dwell-battery family resemblance.
- **Not established:** ignition-coil dwell, actual coil driver, dwell time in ms, Port D pin assignment, physical load/device, and board-level sensor divider/net.

### 5. Reconciliation of earlier negative results

- WO65851's zero direct/indexed reads at `FFFF1D4D` are not disproven as a direct-address census. The omitted edge is the explicit `sub_20DCE` structure copy, followed by the read of its alias `FFFF1CE3`.
- WO65839/WO65851's broader `internal-only` conclusion is too restrictive once that alias path is included. `FFFF1D4D` is an intermediate RAM field that feeds timer compare scheduling; it is not simply unused internal state.
- The output path remains generically identified as APC/Port-D pulse control. WO65106 explicitly rejects assigning it to injector, ignition, ISC, fan or MIL without Port D pin-mux/harness evidence.

### 6. Updated artifacts and stop boundary

- Updated V23 preview table `0x0E708` to name its control-module-voltage timing-compensation role as a dwell-family hypothesis, retain the volts input axis, and keep Z raw.
- Evidence sources reused: `CONTROL/WO65106.md`, `CONTROL/ARCHIVE/2026-12-13/WO65257.md`, `CONTROL/ARCHIVE/2026-12-13/WO65839.md`, `CONTROL/ARCHIVE/2026-12-13/WO65851.md`, `CONTROL/WO65290.md`, `EVIDENCE/EL19A_WO90228_INJECTOR_OFFSET_PRODUCER_V11.md`, and `EVIDENCE/EL19A_V20_COMPU_AUDIT/EL19A_WO90262_FINAL_8_ROW_CLOSURE_V1.md`.
- No new work order created; no main-branch update, merge or PR. No RomRaider import test performed. Board pin and external-device attribution remain open.


## Follow-up: Port D APC pinmux, ignition scheduler cross-link and dwell-family confidence update — 2026-12-23

**Disposition:** REVIEW-BRANCH ADDITIVE CORRECTION. This corrects the Port D interpretation inherited from WO65106 and raises the 0x0E708 dwell-family hypothesis from generic APC timing to a strong ignition pulse/charge-timing candidate. No closed WO body is rewritten. No target ROM, LST, A2L, or `main` change.

### 1. Target initialization proves Port D pins PD8–PD11 are APC PULS outputs

Pinned LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

The target calls `sub_258A4` from initialization at `0x2470C` (and again at `0x24F4C` and `0x31126`). Its actual stores, resolved from the base pointer `R2=FFFFF730`, are:
- `PCCR` at `FFFFF73C` = `0x0055` (store at `0x258E8`). This is a **Port C** control register, not Port D.
- `PDIOR` at `FFFFF740` = `0x30EF` (store at `0x258F0`).
- **Superseded first-pass error:** `0x30EF` was initially attributed to PDCRH. Instruction-level effective-address reconstruction shows the store at `0x258F0` targets PDIOR; the actual PDCRH store is at `0x258F4` and writes `0x0055`.
- `PDCRL` at `FFFFF744` = `0x0104` (store at `0x258FA`).
- `PDDR` at `FFFFF746` = `0x0F02` (store at `0x258EC`).

An earlier `sub_258C` setup writes `PDCRH=0` at `0x25D4`; `sub_258A4` later writes `PDCRH=0x0055` at `0x258F4`. The `0x30EF` value is written to PDIOR at `0x258F0`. The static MMIO census lists the two PDCRH write sites.

Renesas SH7058 Hardware Manual Rev. 3.00, §21.3.9, Table 21.3 (printed pp. 760–761), defines PDCRH function-select bits:
- PD11MD=1 → APC pulse output `PULS3`.
- PD10MD=1 → APC pulse output `PULS2`.
- PD9MD=1 → APC pulse output `PULS1`.
- PD8MD=1 → APC pulse output `PULS0`.

The preliminary `PDCRH=0x30EF` decode was incorrect because it used the PDIOR value. The actual `PDCRH=0x0055` sets selector bits 6/4/2/0, selecting **all four APC outputs: PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3**. Their SH7058 package pins are E4, D3, D4 and C3 respectively (manual Table 1.3); package pin identity is not a vehicle harness connector assignment.

### 2. Correct Port D register semantics and Timer5 gate

**Correction:** `FFFFF746` is the Port D Data Register (`PDDR`), not the direction register. `PDIOR` is at `FFFFF740`; `PDIOR+6` is not a direction register. WO65106's description of the Timer5 gate as testing “Port D direction bits” is incorrect and its statement that the Port D pin-function mux was not established is now superseded by the initialization trace above.

The target Timer5 A/B handlers:
- Load `PDIOR_W` base `FFFFF740` at `0x2820E` / `0x2834C).
- Read `PDDR` at `FFFFF746` at `0x28214` / `0x28352`.
- Load dynamic mask bytes `FFFF114F` / `FFFF1150`, shift them into the upper nibble (`<<8`), and test them against `PDDR & 0x0F00`.
- On the qualified pin-state path, OR the same selected mask into the low byte of `APC_POPCR` at `FFFFF700` (`0x2824E), `0x28256), `0x2838E), `0x28398), or the associated low-byte update site).

Renesas manual §22 / Table 22.8 (printed p. 812) defines PDDR as a data register whose read/write behavior depends on pin direction and alternate-function selection. In this use it is **not a direction test**: the PD8–PD11 functions have already been selected as APC outputs. Retain the observed test as a Port-D data/pin-state qualification against a dynamic channel mask; do not relabel it as a PDIOR direction check.

The APC manual section (§12, printed p. 430) defines `FFFFF700` / APC_POPCR: low-byte PULSxSOE bits enable output of the logical 1 state on the corresponding PULSx pin at a Timer11 compare match; high-byte ROE bits control the logical 0 state. Therefore the Timer5 ISR's low-byte mask write is an actual APC pulse-output enable operation, not merely a RAM event flag.

### 3. Cross-link to the normal EL19A ignition scheduler

Independent target report `WO90357_IGNITION_TRACE.md` and follow-up `EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md` establish:
- `sub_470CC` computes the final ignition advance byte and calls `sub_27720` at `0x47180`.
- `sub_27720` programs Timer11 compare registers `GR11A/GR11B` (`FFFFF5C2/FFFFF5C4`) and updates the same `APC_POPCR` word at `FFFFF700).
- Thus the normal spark-firing scheduler and the E708→Timer5→Timer11 pulse-timing path converge on the same SH7058 Timer11/APC pulse-output hardware. The target's `sub_258A4` writes `PDCRH=0x0055`, selecting all four outputs PULS0–PULS3 on PD8–PD11.

This closes the MCU-side pin-function boundary. The runtime one-hot selector sequence and ROE-to-SOE handoff are detailed in §6; they establish the four-channel APC selection mechanism but do not provide a cylinder-to-channel mapping or PCB driver/harness destination.

### 4. Bounded `sub_25D36` check: not a dwell-time routine on the normal spark path

The routine called by `sub_27720` at `0x27746` was inspected:
- `sub_27720` passes R4=final advance, R5=`FFFF1054+0x216`, R6=`FFFF1054+0x218`.
- `sub_25D36` multiplies the advance by ROM scalar `0x199A`, shifts the product right 16 to obtain an approximately one-tenth quotient, stores that quotient as a UWORD at R5, and stores the remainder (`advance - 10×quotient`) as a UBYTE at R6.
- This is a quotient/remainder split for the normal compare scheduling representation, **not** a dwell-time calculation or a voltage multiplier.

The prior WO90357 bounded negative remains correct: no separate dwell-time calculation has been proven inside `sub_472DC → sub_470CC → sub_27720`. The voltage curve sits on the separate Timer5/APC timing path, which nevertheless shares the Timer11/APC pulse-output subsystem.

### 5. Updated semantic assessment for 0x0E708

Combined evidence:
1. AN0/ADDR0 and OBD PID 0x42 establish the input as control-module voltage at 0.08 V per raw query count.
2. The payload `FF FF FF FF B2 8F 7F 4F` is a high/flat low-voltage region followed by descending correction at higher voltage.
3. The lookup result is live in the composite multiplier, copied by `sub_20DCE` from `FFFF1D4D` to `FFFF1CE3), and read by `INT_ATU11_IMI11B` in Timer5 GR5A/GR5B interval computation.
4. Timer5 A/B handlers schedule Timer11 and conditionally enable APC PULS SOE bits.
5. Target sub_258A4 writes PDCRH=0x0055, selecting PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3.
6. Normal ignition `sub_470CC → sub_27720` uses the same Timer11 compare/APC_POPCR subsystem.
7. The target curve is an exact payload/geometry match to V6 `mTDWLVB`, whose donor description is “Dwell battery (-2/3) power table”.

**Best current identification:** **Ignition APC pulse/charge timing compensation factor vs control-module voltage [dwell-family hypothesis]**.

**Confidence:** Strong/medium-high functional hypothesis, not a fully proven exact calibration symbol:
- **High:** voltage query; live target lookup and timer interval path; APC output-control usage; all four Port D APC pulse muxes PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3; runtime ROE-to-SOE mask handoff with PDDR pin-state qualification; normal ignition scheduler also uses Timer11/APC.
- **Medium-high:** this is a battery-voltage-dependent ignition coil dwell/charge compensation factor, supported by the exact V6 dwell-battery donor match plus shared target ignition/APC subsystem.
- **Still unproven:** that the E708-derived interval is specifically coil dwell rather than another ignition-synchronous APC pulse timing correction; the mapping of the four PULS channel masks to cylinders; external driver/harness destination; dwell time in milliseconds or any physical Z-axis conversion.

The XML preview reflects all four Port D APC pulse muxes (PULS0/PULS1/PULS2/PULS3), keeps Z raw, and qualifies the exact dwell semantics. No new WO created; historical closed WOs were not edited. No merge/PR and no `main` changes. RomRaider import remains untested.

### 6. Dynamic APC channel-mask trace and Port D pin-mux correction (2026-12-23)

This section supersedes the earlier three-channel-only pin-mux interpretation in this report. The earlier reading assigned 0x30EF to PDCRH; instruction-level effective-address reconstruction shows that value belongs to PDIOR, while PDCRH receives 0x0055.

**Register-value audit — sub_258A4 at ROM PC 0x258A4:**
- r2 is set to FFFFF730 (the Port B/C/D register block base).
- PC 0x258E6 loads 0x0055; PC 0x258E8 stores it at r2+0x0C = FFFFF73C: PCCR=0x0055 (Port C).
- PC 0x258EA–0x258EC loads/stores 0x0F02 at r2+0x16 = FFFFF746: PDDR=0x0F02.
- PC 0x258EE–0x258F0 loads/stores 0x30EF at r2+0x10 = FFFFF740: PDIOR=0x30EF.
- PC 0x258F2–0x258F4 loads/stores 0x0055 at r2+0x12 = FFFFF742: PDCRH=0x0055.
- PC 0x258F6–0x258FA produces/stores 0x0104 at r2+0x14 = FFFFF744: PDCRL=0x0104.

In PDCRH=0x0055, selector bits 6, 4, 2 and 0 are all one. Per the SH7058 PDCRH definitions, these select PD11/PULS3, PD10/PULS2, PD9/PULS1 and PD8/PULS0 respectively. The PD8–PD11 nibble of PDIOR=0x30EF is zero. In this alternate-function configuration, reading PDDR returns the live pin states for those pins, rather than a direction setting or an ordinary output latch.

**Dynamic channel selection and edge handoff:**
- The five-byte selector sequence at ROM 0x13C2D is [0x00, 0x04, 0x01, 0x08, 0x02]. The four nonzero values are one-hot PULS masks: bit 2=PULS2, bit 0=PULS0, bit 3=PULS3, bit 1=PULS1. This is a four-channel selection sequence; it does not identify cylinder numbering or wiring.
- The scheduler path sub_27720 uses the current FFFF1151 channel mask when programming the upper byte of APC_POPCR at FFFFF700 (ROE).
- In the Timer11 interrupt path around 0x27DB0–0x27DBE, the upper byte of APC_POPCR is extracted and saved as FFFF114E, then the ROE half is cleared while the lower SOE half is preserved.
- The same Timer11 path copies that captured mask into FFFF114F or FFFF1150 at PC 0x27F32 / 0x27FA4, according to the bit-7 state of FFFF868C+9. These are dynamic per-phase copies, not fixed compile-time masks.
- INT_ATU51_IMI5A consumes FFFF114F; INT_ATU51_IMI5B consumes FFFF1150. Each aligns the mask with PDDR bits 11:8, tests it against the live PDDR pin-state bits at FFFFF746, and, when qualified, ORs the unshifted channel mask into the lower byte of APC_POPCR (SOE). The handlers also schedule Timer11 compare events.
- The SH7058 APC register definition distinguishes upper-byte ROE from lower-byte SOE: ROE controls the reset/low output edge on the GR11B compare; SOE controls the set/high output edge on the GR11A compare. Thus the target code shows a dynamic per-channel APC pulse edge/enable handoff, gated by observed Port D pin state.

**Revised semantic assessment:** the E708-derived voltage-dependent result is demonstrably in a Timer5/Timer11/APC pulse-timing path with all four PULS channels configured. This strengthens the ignition pulse/charge timing interpretation and remains consistent with a dwell-battery compensation family. It still does not prove that the correction is coil dwell specifically, assign a particular channel to a cylinder, identify the board driver/harness destination, or establish milliseconds / a physical Z-axis scale. Keep Z raw.

No historical closed WO text was edited. This correction is in the V23 evidence report and staging XML only; no new WO was created, main was not changed, and no merge/PR was created.

## Merge reconciliation audit — 2026-12-23

The Port D/APC mux discrepancy was rechecked against the pinned target disassembly, not inferred from the earlier narrative. In the LST listing at lines 33139–33148, `sub_258A4` has `R2=0xFFFFF730` and executes:

- `0x258EE–0x258F0`: load `0x30EF` and store at `R2+0x10 = FFFFF740` → `PDIOR=0x30EF`.
- `0x258F2–0x258F4`: load `0x0055` and store at `R2+0x12 = FFFFF742` → `PDCRH=0x0055`.
- `0x258EA–0x258EC`: store `0x0F02` at `R2+0x16 = FFFFF746` → `PDDR=0x0F02`.
- `0x258F6–0x258FA`: load `0x41`, shift left two, and store `0x0104` at `R2+0x14 = FFFFF744` → `PDCRL=0x0104`.

Therefore `PDCRH=0x0055` selects PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3. The earlier three-channel interpretation resulted from assigning the PDIOR value `0x30EF` to PDCRH; that interpretation is withdrawn. The preview XML's main table description and nested description now both state PULS0/PULS1/PULS2/PULS3. The E708 Z axis remains raw; the dwell/charge interpretation remains a strong functional hypothesis, not a verified millisecond quantity or cylinder mapping.

This merge reconciliation preserves the current `main`-branch evidence while carrying forward the review-branch follow-up material. It does not modify historical closed WOs, create a new WO, or claim a RomRaider import test.


## GOV/GOV3 working definitions promoted to main — 2026-12-25

The GOV/GOV3 working-definition update has now been selectively applied to the current `main` version of the V23 staging preview (not by merging the stale review branch). Main commit: `14028ba166e88a8a605947c19af82f08abe2dce9`; resulting XML blob: `ea8256073bf9bd2480216c25e4b2137f6837ce3f`.

The promotion preserves the newer main-branch PULS0/PULS1/PULS2/PULS3 APC reconciliation. It retains the EL13A sister-ROM-difference category on `0x0E840` and separately defines `0x0E848` as mTGOV3, `0x0E858` as a dormant constant override, and `0x875D-0x8760` as the working GOV selector scalars. `0x0E828` remains a separate load-indexed GOV-family correction candidate. See [EL19A_GOV_WORKING_DEFINITIONS_2026-12-25.md](EL19A_GOV_WORKING_DEFINITIONS_2026-12-25.md).

This was a selective file-level promotion because the older review branch is 296 commits behind main and its previous PR was closed as superseded by the reconciled PR #92. No stale branch history or unrelated preview changes were merged. The XML remains marked STAGING PREVIEW ONLY / DO NOT RELEASE; no production/release calibration was changed.
