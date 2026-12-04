# EL19A Scalar Consumer Trace — 0x14ED4 and 0x14EF4 (V1)

**Status:** FIRST TARGET CONSUMER ROLES RECOVERED — wider ECU subsystem semantics remain open.  
**Date:** 2026-12-04  
**Disposition:** RECORD_ONLY; no donor symbol/unit transfer.

## Pinned target

- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. 0x14ED4 — conditional fallback word in a two-word output pair

Target candidate `SC-2680` is a UWORD at ROM `0x14ED4`, raw decimal 25,600 (`0x6400`). In `sub_562D4`:

- The routine loads a stack-passed byte argument into R1 at `0x0562F4` (from `@(0x40,r15)` after the prologue/locals) and later compares it with `0xFF` at `0x056432`.
- On the equal path, it loads the address `0x14ED4` at `0x056436`, reads the UWORD at `0x056438`, and stages it at the GBR-relative local word `FFFF8B04` at `0x05643A`.
- The branch at `0x05643C` has a delay-slot load at `0x05643E` of the adjacent UWORD at `0x14ED6`. This is a two-word fallback pair, not an isolated scalar.
- The pair is loaded from `FFFF8B04/FFFF8B06` at `0x056496/0x05649E` and written through the caller-supplied output pointer at `0x0564A0/0x0564A2`.

The non-sentinel path derives the corresponding words from runtime inputs and working values before writing the same output pair. Therefore `0x14ED4` is used as the first member of a conditional fallback/output pair when the corresponding argument byte is `0xFF`. The caller-level meaning of that sentinel and the physical domain of the output pair remain unresolved.

Donor coincidence remains only numeric: M4R-746 and M4R-712 both contain `Cxx_max_n_tco_toil_dft` with donor conversion `x*4`, and M4R-712 also contains `Cxx_max_n_gear_dft`. This does not identify the target's unit or meaning. The earlier report's arithmetic `25,600 × 4 = 6,400` was wrong; no such physical calculation is carried forward here.

## 2. 0x14EF4 — upper clamp bound in a paired, two-channel calculation

Target candidate `SC-2684` is a UWORD at ROM `0x14EF4`, raw decimal 25,000 (`0x61A8`). It is read in the long calculation path beginning at `sub_56AAA` (the routine branches into the body at `0x056B3C`):

- At `0x057BE2`, R12 is loaded with the address `0x14EF4`; at `0x057BEA`, the UWORD is loaded into R6.
- The first computed signed intermediate is in R13. At `0x057C02`, the routine compares R13 against R6. When R13 exceeds the `0x14EF4` value, the value held in R6 is selected as the upper clamp result.
- Otherwise, the routine loads the word at `0x14EF8` (`0x057C0E–0x057C12`) and applies the corresponding lower clamp. Thus `0x14EF4` and `0x14EF8` form an upper/lower bound pair for this first computed channel.
- The second channel uses the adjacent upper word `0x14EF6` at `0x057C20` and the adjacent lower word `0x14EFA` at `0x057C2A–0x057C2E`. The same signed upper/lower clamp pattern is applied to R14.
- The selected values are retained in the routine's GBR working fields and later stored as two UWORD results at `FFFF8B70` and `FFFF8B72` (`0x057E20` and `0x057E24`, with GBR=`FFFF8B64`).

This establishes `0x14EF4` as the first channel's upper limit in a paired, two-channel clamp operation. It is not used as an index or direct lookup query in this path. The runtime calculation's physical domain and the downstream consumer of the two output words remain unresolved.

Donor values at the same raw number collide with `Cxx_l_v_lamb_thd` (mV, `x*1`) in both donor A2Ls and with `Cxx_h_thd_tra_acel_ok` (m/s²) in M4R-746. Their conflicting donor domains are a good illustration of why numeric equality alone cannot label the EL19A scalar.

## Combined assessment

| Target address | Direct target role now established | Still unresolved |
|---|---|---|
| `0x14ED4` | First UWORD of a two-word fallback/output pair selected when an argument byte is `0xFF` | Sentinel meaning, caller purpose, physical units/domain |
| `0x14EF4` | Upper clamp limit for the first of two calculated signed channel values; paired with lower bound `0x14EF8` | Physical domain of calculations, downstream use of results at `FFFF8B70/72` |

## Next bounded action

Trace the caller and downstream use of the `sub_562D4` output pair, and follow the two final words at `FFFF8B70/FFFF8B72` from the `sub_56AAA` path to their first independent readers. Preserve each branch and arithmetic transform. Do not promote the M4R RPM, mV or acceleration labels.
