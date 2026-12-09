# WO90233 Fuel / MAF / Injector Dependency Checkpoint V5

Date: 2026-12-08
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
XML baseline: V17; unchanged

## 1. Scope and outcome

V5 continues from the V4 unresolved-input boundary. It confirms the producer of U32 FFFF1310 and checks three superficially matching GBR-relative stores against their actual GBR bases. This is a target-listing follow-through only. No XML, ROM, LST, A2L, calibration disposition, Findings, or unrelated work-order files were changed.

**New closure at the software-graph layer:** sub_4B5B0 writes FFFF1310 from the return value of sub_4B94E. The helper’s target-side gate and RAM inputs are now enumerated. The value remains an internal, fixed-point-derived term; its physical meaning and units remain unknown.

**Still open:** producers of FFFF124C, FFFF119C+2*ch, FFFF1D3E and FFFF1822; physical MAF input and air/fuel-mass endpoint; units of the injector timer path.

## 2. Confirmed writer of FFFF1310

### 2.1 Direct store and call relationship

The pinned listing decodes the relevant sub_4B5B0 sequence as:

| PC | Instruction / effect |
|---|---|
| 0x4B5C4–0x4B5C6 | GBR := FFFF1054 |
| 0x4B91C | R0 := 0x02C2 |
| 0x4B91E | R7 := R7 − R6 |
| 0x4B920 | BSR sub_4B94E |
| 0x4B922 (BSR delay slot) | U16[FFFF1054+0x2C2] := R7 (FFFF1316) before helper entry |
| 0x4B924 | U32[FFFF1054+0x2BC] := R0 (FFFF1310) after helper return |

The store at 0x4B924 is a longword GBR-relative store, not a word or a neighbouring-cell alias. sub_4B5B0’s GBR setup proves its effective address exactly: FFFF1054 + 0x2BC = FFFF1310.

sub_4B94E establishes its own GBR=FFFF1054 at 0x4B95C–0x4B95E and returns its calculated result in R0 at 0x4BB12–0x4BB22. Therefore the producer chain is:

`sub_4B5B0 -> sub_4B94E return R0 -> U32[FFFF1310]`

The preceding delay-slot write to FFFF1316 is significant: the helper reads U16[FFFF1054+0x2C2] after that store, so it consumes the just-updated value rather than a stale prior word.

### 2.2 Helper input and branch contract

The helper begins by reading these target RAM fields and gates:

- UBYTE[FFFF1D99+0x39] = FFFF1DD2; bit 1 is tested at 0x4B96A–0x4B978.
- UBYTE[FFFF1D7C]; bit 3 is tested at 0x4B970–0x4B974.
- UBYTE[FFFF1D99+0x5D] = FFFF1DF6; bit 6 is tested at 0x4B97A–0x4B982.
- UWORD[FFFF1C78+0x24] = FFFF1C9C is compared with 0x4000 when the FFFF1DF6.bit6 path is selected (0x4B986–0x4B994).

On the main gated branch, the helper:
1. Optionally reduces U16[FFFF1054+0x140] = FFFF1194 by ROM UWORD 0x9274, with a zero floor, and writes the adjusted word back to FFFF1194 (0x4B996–0x4B9B0).
2. Reads U16[FFFF1054+0x29C] = FFFF12F0 and U16[FFFF1054+0x2C2] = FFFF1316, forms their sum, and compares it with the helper result of sub_21AC0 (0x4B9B2–0x4B9D4).
3. Uses the U16 multiplier FFFF1194 when nonzero; fixed-point multiply, rounding and extraction occur at 0x4B9D6–0x4BA28 or 0x4BA02–0x4BA2A.

The alternate path at 0x4BA2C onward uses UBYTE fields FFFF12F9 (+0x2C5), FFFF12FF (+0x2AB), FFFF1350 (+0x2FC), FFFF1366 (+0x312), FFFF15B8 (+0x564), and a UWORD from FFFF2150+0x606. It combines the byte terms with multiply/shift operations, applies bounds and stores an auxiliary byte at FFFF12C4 before returning a UWORD-style result. The default/bypass path returns zero at 0x4BB10–0x4BB14.

The exact function-level writer, helper call, delay-slot ordering, branch gates and consumed RAM fields are target-proven. However, no known physical sensor, engineering quantity or calibration unit follows from these arithmetic relationships. In particular, do not rename FFFF1310 as fuel mass, airflow, injector K, AFR, lambda or a pressure/temperature term on the strength of this trace.

### 2.3 Downstream use retained from V3/V4

sub_4E034 consumes U32[FFFF1310] as the +0x2BC additive term in:

`FFFF1C9E = clamp_u16(0x4000 + U32[FFFF1310] + U16[FFFF1C8C] + U16[FFFF12FA])`

The resulting FFFF1C9E then enters loc_4E144 together with FFFF1054+0x4F4, FFFF1C9C and further state/gates before FFFF1C9A is written. V5 closes only the FFFF1310 producer; it does not assign physical semantics to any part of that arithmetic chain.

## 3. Targeted candidate-address checks for FFFF119C and FFFF124C

The pinned LST contains several GBR-relative displacements numerically matching the offsets used by sub_4A784. The base has to be resolved before treating them as stores to the target timer-builder fields.

| Candidate PC | Instruction | GBR provenance | Actual effective address | Disposition |
|---|---|---|---|---|
| 0x5FDDC | mov.w r0,@(0x148,gbr) | sub_5FA70 sets GBR=FFFF8E54 at 0x5FA84–0x5FA86 | FFFF8E54+0x148 = FFFF8F9C | Not FFFF119C |
| 0x61088 | mov.w r0,@(0x1F8,gbr) | Still inside sub_5FA70 (function range through 0x644B2); no intervening GBR reload; GBR remains FFFF8E54 | FFFF8E54+0x1F8 = FFFF9052 | Not FFFF124C |
| 0x8CE96 | mov.l r0,@(0x1F8,gbr) | sub_8C490 sets GBR=FFFF9350 at 0x8C4A4–0x8C4A6 | FFFF9350+0x1F8 = FFFF9548 | Not FFFF124C |

Therefore these three same-displacement instructions do not produce the timer-builder inputs. This is a bounded correction of false-positive candidates, not a global proof that no computed-pointer, indexed, copy-based or external writer exists.

The actual inputs remain:
- U16[FFFF119C+2*ch], sign-extended by sub_4A784 at 0x4A7FC–0x4A806. Producer still unresolved; the V12 attribution to sub_5425C remains unsupported because the decoded stores from that routine target FFFF1D66+2*ch and FFFF1054+0x574+2*ch.
- UBYTE FFFF124C, read by sub_4A784 at 0x4A7B2 and multiplied by FFFF1247. Producer still unresolved.

## 4. V5 disposition

- **Promote the software producer edge only:** FFFF1310 has a target-proven writer and function-level arithmetic/gate path via sub_4B5B0/sub_4B94E.
- **Do not promote physical meaning or scaling:** the helper inputs and output remain internal fixed-point state. No MAF or fuel-specific semantic follows.
- Preserve V4 timer-builder correction: FFFF1D6E is a single shared word, not an indexed channel array; FFFF119C+2*ch remains a separate signed channel term.
- Preserve V4 snapshot correction: FFFF1CD4 mirrors FFFF1D3E through the 0x6A-byte sub_20DCE copy; FFFF1D3E producer remains unresolved.
- Injector K, battery/dead-time, base fuel quantity, target AFR/lambda and physical MAF transfer remain NOT ESTABLISHED.
- V17 XML and the V4 calibration-disposition ledger remain unchanged.

## 5. Next exact work

1. Continue the producer/alias search for FFFF119C+2*ch and FFFF124C, but treat the three GBR candidates in §3 as excluded and do not repeat them.
2. Trace writers/copy sources for FFFF1D3E and FFFF1822; keep the FFFF1CD4 snapshot alias as the source-side entry point for the PID 0x10 path.
3. Join the calculated PID 0x10 source to a target-proven physical MAF input and a downstream air-mass/fuel-mass consumer before naming any MAF curve.
4. Keep the timer command’s timebase and physical duration unit unresolved until a target hardware clock/prescaler relationship or equivalent calibration evidence is established.

WO90233 remains IN_PROGRESS. This checkpoint makes no whole-program no-producer or no-MAF-sensor claim.
