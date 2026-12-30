# WO90366 — Final-Consumer Backslice Report (EL19A / VERSA f501.bin)

**Work Order:** WO90366 (CLOSED — bounded read-only final-consumer backslice)  
**Target ROM:** `VERSA f501.bin` (`8CMCKRN5`, SH705822N big-endian, 1,048,576 bytes)  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Target MD5:** `46991697c502052752a2cabcb84c9e27`  
**V22 Baseline (untouched):** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`)

> **Provenance note:** This report and its companion `WO90366_NEW_CALIBRATION_INPUTS.tsv` / `WO90366_BACKSLICE_MANIFEST.json` were restored from the pinned closure summary in `CONTROL/WO90366.md`, the committed consumer traces (`WO90355_scratch/`, `WO90356_INJECTOR_*`, `WO90357_IGNITION_*`), and live byte verification against `VERSA f501.bin` after the prior copy was absent from the workspace snapshot.

---

## 1. Summary of Verified Findings

1. **New Target Placement (`0x10AA4`) — Absent from V22:**
   - **Geometry & Storage:** 16×1 UWORD big-endian (32 bytes, `0x10AA4–0x10AC3`, `IN_BOUNDS`, distinct from adjacent constant surface `0x10AC4`).
   - **Verified Target Bytes:** `04FF 3FFF 6CFF 8DFF A1FF AEFF B6FF BCFF C1FF C5FF C7FF C9FF CAFF CBFF CCFF CCFF`.
   - **Consumer Chain:** Shared branch-selected `sub_22E7C` lookup: `query < 0x3C00` calls `0x10AA4` with `query << 2`, while `query >= 0x3C00` calls existing V22 sibling `0x10A84` with `query - 0x3C00`. Reached from normal update `sub_3723C` (call PC `0x372A8` -> `FFFF857A`) and P0101 monitor `sub_76736` (`0x76786–0x767C8` -> `FFFF1406`/`FFFF1407`).
   - **Disposition:** Emit raw 16×1 UWORD BE candidate reusing the `0x10A84` static 0..0xF000 step 0x1000 raw grid; retain unresolved physical domain and tunability boundaries.

2. **New Target Scalars (`0x87C6`, `0x8811`, `0x88CE`) — Absent from V22:**
   - **`0x87C6` (`0x1A` = 26, UBYTE):** One-pole filter coefficient in `sub_36A26` (`0x36A3A–0x36A76`): `state' = (FFFF1840 * K + FFFF1810 * (256 - K)) >> 8` with `±1` endpoint change rule, gated by `FFFF861A+2.bit0`. Physical signal domain and tunability unresolved.
   - **`0x8811` (`0x04` = 4, UBYTE):** Weighted-update branch selector/depth in `sub_388B4` (`0x38B3A–0x38BA6`): non-zero passes `value - 1 = 3` to `sub_220C0`, clamped into `FFFF9992`. Tunability intent unproven (hold tunability).
   - **`0x88CE` (`0x08` = 8, UBYTE):** Per-channel threshold in `sub_4A912` (`0x4A922`, `0x4A942`): zero-extended and shifted left 7 (`0x0400`), compared against signed `U16[FFFF119C+2*ch]` affecting `FFFF100E` fire/skip state. Producer of `FFFF119C+2*ch` and physical units remain unresolved (do not promote donor `mLASNIA` milliseconds).

3. **Existing V22 Reconciliations & Trace Corrections:**
   - **Section 3.1 — Material Trace Correction (`sub_5425C`):** Target disassembly at `0x54326–0x5433C` resolves base `FFFF1054 + 0x574 = FFFF15C8`. `sub_5425C` stores to `FFFF1D66+2*ch` and **`FFFF15C8+2*ch`**, **not** `FFFF119C+2*ch`. The producer of `FFFF119C+2*ch` (read by `sub_4A784`, `sub_4A912`, `sub_4B498`) remains unresolved; do not link `0x88CE` to `sub_5425C` output.
   - **`0x0FEE0` (64×1 UWORD BE, V22 root):** Confirmed target lookup path via ADC selector `0x04` -> `FFFF17B6` -> `FFFF848E` -> `FFFF184C << 4` -> `sub_22E98` -> `FFFF84A6` -> `FFFF1840` -> `sub_36A26` -> `FFFF1810` -> `sub_36E02`; Mode 01 PID `0x10` serializer separately reads `FFFF84A8 * ROM[0x8438](0x5C)`. Represents an internal level/target-shaping contribution, not a proven physical MAF transfer function.
   - **`0x10A84` (16×1 UWORD BE, V22 root):** Reconciled as the `query >= 0x3C00` branch sibling paired with `0x10AA4`.
   - **Section 3.4 — Ignition `x-64` Scaling Flag (`0x09B2E`, `0x09C2E`, `0x09DAE`):** Geometry (`16×16 UBYTE`), `sub_22CB8` reader contract, axes (`X=0x0E4AC`, `Y=0x0E4BC`), scheduler (`sub_4410E -> sub_470CC -> sub_27720`), and bit-7 carry from sampled `P00` corner are confirmed; however, direct `x-64` spark-degree scaling (`P_Ign_Degrees_RawMinus64_Bit7Preserving`) is **not** target-proven and is flagged for raw `Raw_UBYTE` presentation in V23 staging.

4. **Provisional Operands Retained Outside XML (`0x8307`, `0x830B`, `0x8578`, `0x8E64`):**
   - `0x8307` (`0xB3`), `0x830B` (`0x2D`): AFM-labelled provisional operands; `FFFF1820` writer unmapped.
   - `0x8578` (`0x5C`), `0x8E64` (`0x4B`): observed in `((0xAF - U8[FFFF852A]) * 92) / 75 + 75` (`sub_50088`); architectural constant vs tunable calibration scalar unproven.


## Post-report supersession note — 2026-12-24

Two statements in this report are superseded by later instruction-level evidence and reconciliation:

1. The statement that sub_5425C writes FFFF15C8 but not FFFF119C is superseded by EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md. sub_5425C writes the gated baseline to FFFF15C8+2*ch and the signed/clamped difference to FFFF119C+2*ch.
2. The 0x8578/0x8E64 arithmetic shorthand is corrected by REC-000095: sub_223FC executes six SHAR instructions, so the calculation is ASR6((0xAF−U8[FFFF852A])×92)+75, floored at zero. The result is stored at FFFF1D6E and added by sub_4A784.

See FND-000088/089, REC-000094/095 and EVIDENCE/EL19A_FUEL_ENRICHMENT_LATENCY_TARGET_TRACE_V1.md. This note is additive; the original bounded work-order status remains CLOSED.

## 2026-12-30 erratum — superseding the ASR6 and unscaled-input statements

The earlier ASR6 equation in this record is superseded by the exact target instruction count in EVIDENCE/EL19A_FUEL_ENRICHMENT_LATENCY_TARGET_TRACE_V1.md (2026-12-24 follow-up) and later WO90228 V11 evidence. sub_223FC has six SHAR instructions in its main body plus one additional SHAR in the RTS delay slot at 0x2240A. The caller's resulting expression is:

    D = max(0, 75 + ASR7((175 - U8[FFFF852A]) * 92))

The input's physical scale is also now established: U8[FFFF852A] is the AN0/ADDR0-derived byte staged from FFFF858A. OBD Mode 01 PID 0x42 represents this same byte at 0.08 V/count. Therefore the 175-count pivot is 14.00 V. This identifies the control-module-voltage input representation; it does not calibrate the electrical board net independently.

U16[FFFF1D6E] remains an internal additive timer/duration correction used by sub_4A784. The downstream DCNT clock is EXTAL/32, but the actual board EXTAL frequency and pin-level injector-on-time relation are not established. Do not assign ms/us or a calibrated dead-time curve.

Use the current metrology row in REFERENCE_POOL/target_metrology_register_v2.tsv and the correction in EVIDENCE/EL19A_TARGET_METROLOGY_REASSESSMENT_V2_2026-12-30.md. The original historical text and lifecycle disposition are preserved; this erratum supersedes the old calculation and input-scale boundary.