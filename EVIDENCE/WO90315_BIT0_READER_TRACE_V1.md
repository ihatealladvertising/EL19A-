# WO90315 — Direct bit-0 reader trace (one-path checkpoint)

**Date:** 2026-12-15  
**Work order:** `WO90315`  
**Target image:** `E1JD60D.dat` decoded SH705520N image; executable bytes are shared with JD80D–JD87D as established by WO90314.  
**Scope:** One direct `0x06D6B.bit0` reader and its immediate branch logic only.

## 1. Verified instruction sequence

The decoded JD60D image contains this sequence:

| PC | Opcode | Operation / operand | Result |
|---|---|---|---|
| `0x05EB2C` | `9E8C` | PC-relative `MOV.W` via literal at `0x05EC48` | Loads `0x6D6B` into R14 |
| `0x05EB2E` | `60E0` | `MOV.B @R14,R0` | Reads byte `[0x06D6B]` |
| `0x05EB30` | `C901` | `AND #1,R0` | Isolates bit 0 |
| `0x05EB32` | `2008` | `TST R0,R0` | Sets T when bit 0 is clear |
| `0x05EB34` | `8F02` | `BF/S` | Branches to `0x05EB3C` when bit 0 is set |
| `0x05EB36` | `6603` | `MOV R0,R6` | Delay-slot instruction; executes on either outcome |
| `0x05EB38` | `A12E` | `BRA` | Clear-bit path goes to `0x05ED98` |
| `0x05EB3A` | `0009` | `NOP` | BRA delay slot |

This is a confirmed direct read of `0x06D6B.bit0`, not merely a PC-relative address load. Branch polarity is verified against SH-2 T-bit behavior: `TST #1` leaves T=1 when bit 0 is clear, and `BF/S` takes the branch only when T=0, i.e. when bit 0 is set.

## 2. What the set-bit path does next

The set-bit destination continues:

| PC | Opcode | Operation / operand | Result |
|---|---|---|---|
| `0x05EB3C` | `9785` | PC-relative `MOV.W` via literal at `0x05EC4A` | Loads signed word `0xBBAD` into R7; sign extension gives `0xFFFFBBAD` |
| `0x05EB3E` | `6070` | `MOV.B @R7,R0` | Reads runtime byte at `0xFFFFBBAD` |
| `0x05EB40` | `C840` | `TST #0x40,R0` | Tests bit 6 of that RAM byte |
| `0x05EB42` | `8B01` | `BF` | Branches to `0x05EB48` if bit 6 is set |
| `0x05EB44` | `A128` | `BRA` | If bit 6 is clear, goes to `0x05ED98` |
| `0x05EB46` | `0009` | `NOP` | BRA delay slot |
| `0x05EB48` | `C820` | `TST #0x20,R0` | Tests bit 5 of the same RAM byte |
| `0x05EB4A` | `8901` | `BT` | Branches to `0x05EB50` if bit 5 is clear |
| `0x05EB4C` | `A124` | `BRA` | If bit 5 is set, goes to `0x05ED98` |
| `0x05EB4E` | `0009` | `NOP` | BRA delay slot |

Therefore, this path reaches `0x05EB50` only when all three conditions hold:

1. `[0x06D6B].bit0 = 1`
2. `[0xFFFFBBAD].bit6 = 1`
3. `[0xFFFFBBAD].bit5 = 0`

Otherwise the path converges at `0x05ED98`.

## 3. Interpretation boundary

This is the first direct runtime-use evidence for `0x06D6B.bit0` in this checkpoint. It proves that the ASCD-correlated configuration bit selects whether the routine evaluates a pair of bits in RAM state byte `0xFFFFBBAD`, and can therefore change the subsequent control-flow path.

It does **not** yet identify the routine as ASCD initialization, availability, or operating strategy. The name/meaning and writer(s) of `0xFFFFBBAD` remain unknown. The byte's role must not be inferred from the address or this single use.

The reader trace is intentionally stopped at `0x05EB50` / `0x05ED98`; no unrelated callees or full 41-reference census were opened.

## 4. Next bounded discriminator

Identify the writer(s) and initialization source for `0xFFFFBBAD`, then determine whether its bits 6 and 5 are initialized or updated by a path associated with ASCD. Limit the search to direct writes/initialization and only the function context necessary to classify those writes. Do not trace every reader of `0x06D6B`.

## 5. Evidence limits

- Executable bytes are common across the matched JD60–JD87 cohorts; the configuration byte selects behavior in shared code.
- The matched cohort covariance makes bit 0 ASCD-associated, but not a proven OEM-named flag.
- No `FASCD` label, ASCD physical strategy, or calibration semantics are asserted.
- No ROM, A2L, XML, calibration, scanner, or semantic-definition files were changed.
