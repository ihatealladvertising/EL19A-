
# WO90233 Fuel / MAF / Injector Dependency Checkpoint V7

Date: 2026-12-08
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
XML baseline: V17; unchanged

## 1. Purpose and disposition

V7 follows the newly identified non-OBD reader of U16 FFFF84A8 in sub_49CD0. It resolves the exact accumulator fields, gates, rollover arithmetic and threshold comparison, and bounds the status output.

This establishes a second target-side use of the calculated PID 0x10 value. It is a mode/state-gated accumulation and threshold-monitor path. It does not establish a physical MAF sensor transfer, air-mass sensor input, or downstream fuel-mass command. No XML, ROM, LST, A2L, tool, calibration disposition or unrelated WO was changed.

## 2. FFFF84A8 reaches a gated U32 accumulator in sub_49CD0

At 0x4A128–0x4A13C:

- R14 is set to FFFF1054.
- R0 = 0x440, so U32[FFFF1054+0x440] = U32[FFFF1494] is read.
- R7 is FFFF84A4; the instruction at 0x4A130 reads U16[FFFF84A4+4] = FFFF84A8.
- The UWORD is zero-extended and added to the U32 accumulator.
- A carry check saturates FFFF1494 to 0xFFFFFFFF on overflow; otherwise the sum is stored back to FFFF1494.

This accumulation branch is reached only under both conditions:
- UBYTE FFFF860B.bit5 is set. If bit5 is clear, the branch at 0x4A11A skips the accumulation block.
- UBYTE FFFF864A.bit7 is clear. If bit7 is set, the branch at 0x4A126 skips the accumulator update.

Thus the calculated PID 0x10 word is accumulated as an unsigned U32 value under target status gates. This is an actual program-side consumer of FFFF84A8, distinct from its CAN/K-line response serialization.

## 3. Window rollover, accumulation and threshold test

After the current-sample addition, sub_49CD0 checks UBYTE FFFF864A.bit5 at 0x4A142–0x4A146. If clear, it skips the rollover/threshold path. If set, it reads UBYTE FFFF1D99+0x7D = FFFF1E16 at 0x4A148 and tests bit5.

- If FFFF1E16.bit5 is already set, the path preserves/sets that flag and skips the rollover arithmetic.
- If FFFF1E16.bit5 is clear, the routine forms a new U32 total:
  - U32[FFFF1494] at 0x4A154 is the current accumulated value.
  - U32[FFFF1498] at 0x4A15A is the previous window value.
  - Their sum is stored to U32[FFFF149C] at 0x4A164, saturating to 0xFFFFFFFF on unsigned overflow.
  - The previous current value is copied to U32[FFFF1498] at 0x4A16C.
  - U32[FFFF1494] is reset to 0xFFFFFFFF at 0x4A172 as a sentinel.
  - The routine compares U32[FFFF149C] with U32[FFFF99D8] at 0x4A26E–0x4A274.
  - If the accumulated total is greater than or equal to the threshold, it sets bit 4 at UBYTE FFFF1D99+0x66 = FFFF1DFF (R12 is explicitly initialized to 0x66 at 0x4A064; the set occurs at 0x4A278–0x4A27A).

This is a bounded accumulated-value threshold monitor. The code does not encode the threshold in RPM, grams/second, fuel mass or another physical unit in this path.

**GBR correction retained:** sub_49CD0 establishes GBR=FFFF1D99 at 0x4A04E–0x4A050. Therefore its +0x7D cell is FFFF1E16, and its +0x66 cell is FFFF1DFF. Do not misresolve either offset under the nearby FFFF1E6E structure.

## 4. Threshold record source boundary: U32 FFFF99D8

The threshold comparison reads a longword from address FFFF99D8, but the pinned RAM xref records byte-level activity in sub_20FEA:

- 0x2100E reads UBYTE FFFF99D8.
- 0x21016 writes UBYTE FFFF99DA.
- 0x2101A reads UBYTE FFFF99D9.
- 0x21080 writes UBYTE FFFF99D8.
- 0x21086 writes UBYTE FFFF99DB.

This demonstrates byte-level update/record movement in the four-byte region used as the U32 comparison operand. It does not identify engineering units or prove that the longword is a fixed calibration scalar. Treat U32[FFFF99D8] as a dynamic/internal threshold input with incomplete source semantics.

## 5. Accumulator and status-field boundary

The fixed-offset instructions for FFFF1494, FFFF1498 and FFFF149C in the complete pinned listing are the reads/writes described above in sub_49CD0:
- FFFF1494: current U32 accumulator, read/add/write and reset to sentinel.
- FFFF1498: previous U32 window value, read and updated from FFFF1494.
- FFFF149C: saturated U32 combined total, written and compared against FFFF99D8.

No other fixed U32 accesses to offsets 0x440, 0x444 or 0x448 from FFFF1054 are present in the pinned listing. The pinned RAM xref does not resolve these indexed longword accesses to named symbol rows, so this is an exact instruction-based result, not a claim that every possible computed-pointer transport is absent.

The output bit FFFF1DFF.bit4 is set by the comparison path. The available exact xref has one read of FFFF1DFF in sub_49CD0 at 0x4A05A, where it tests bit5; it does not show a reader of the bit4 result. No downstream actuator or fuel-scheduling consumer of this monitor output is established here.

## 6. MAF / fueling interpretation

- FFFF84A8 is still the calculated diagnostic PID 0x10 value written by sub_3709C and serialized by CAN/K-line handlers using ROM byte 0x8438 = 0x5C.
- V7 adds a genuine non-OBD consumer: sub_49CD0 accumulates that UWORD into U32 FFFF1494, rolls it into FFFF1498/FFFF149C under state gates, and compares the result to U32 FFFF99D8 before setting FFFF1DFF.bit4.
- This supports an internal accumulated-value monitor, but it does not reveal the external input or identify an actual physical MAF voltage/frequency signal. There is still no proven air-mass-to-fuel-mass endpoint, injector-K relationship or target AFR/lambda calculation.
- The sub_5FA70 path in V6 remains a separate previous-state comparison using the FFFF1D3E snapshot value; do not conflate its FFFF8E18 state with FFFF1494/1498/149C.

## 7. Integrated open boundary

| Item | V7 status |
|---|---|
| FFFF84A8 | PID 0x10 calculated output; second consumer sub_49CD0 accumulation/threshold monitor now confirmed |
| FFFF1494 / FFFF1498 / FFFF149C | Internal U32 accumulation/window fields used only by the traced sub_49CD0 flow in fixed-offset scan |
| FFFF99D8 | U32 comparison threshold; byte-level record updates in sub_20FEA; physical meaning unresolved |
| FFFF1DFF.bit4 | Set when rolled total FFFF149C >= FFFF99D8; no bit4 downstream reader established |
| FFFF1D3E | Five reads characterized; producer unresolved |
| FFFF1822 | Two reference reads characterized; producer unresolved |
| FFFF1310 | Producer confirmed in V5 via sub_4B5B0 -> sub_4B94E |
| FFFF124C | Producer unresolved |
| FFFF119C+2*ch | Producer unresolved; V12 sub_5425C attribution superseded |
| FFFF1276 -> sub_28794 | Injector timer compare path confirmed; unit/timebase unresolved |
| Physical MAF input / air-mass-to-fuel-mass endpoint | NOT ESTABLISHED |
| Injector K / dead-time / base fuel / AFR / lambda | NOT ESTABLISHED |

## 8. Next exact work

1. Continue source-side work on FFFF124C and FFFF119C+2*ch using exact writer/copy evidence.
2. Resolve whether U32 FFFF99D8 is populated from a target calibration/configuration, a dynamically assembled record, or another copied state; keep it as an unscaled threshold until its source and units are known.
3. Look for a target-proven physical MAF signal and an air/fuel-mass consumer. The FFFF84A8 monitor is not sufficient to assign a physical sensor transfer.
4. Keep the injector timer's timebase and physical duration units unresolved until a target clock/prescaler relationship is proved.

WO90233 remains IN_PROGRESS. V17 remains the XML baseline. This checkpoint makes no whole-program no-producer, no-MAF-sensor or no-actuator claim.
