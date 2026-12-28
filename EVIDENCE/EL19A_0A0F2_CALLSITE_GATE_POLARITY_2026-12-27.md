# 0x0A0F2 call-site gate polarity and bypass reconciliation

**Date:** 2026-12-27  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM repository blob:** `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`  
**Pinned Stage-16 LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Scope:** instruction-level re-decode of the existing `0x46D04–0x46D5A` gate window and branch destinations; no lookup-helper rediscovery, no semantic promotion, no XML/XDF/ROM changes.

## Result

The map call at `0x46D38` executes only when **both bit-7 conditions are set**:

1. `ROM[0x08CD3].bit7 = 1).
2. `U8[FFFF1E54 + 0x14].bit7 = U8[FFFF1E68].bit7 = 1).

The first condition is statically satisfied in stock `f501.bin`: the byte at ROM `0x08CD3` is `0x80`. Therefore, on this stock image, the live activation discriminator is `FFFF1E68.bit7`.

This supersedes the earlier statement that the `0x08CD3.bit7` branch polarity was unresolved. The physical/operating meaning and producer of `FFFF1E68.bit7` remain unassigned.

## Decisive instruction window

ROM bytes were read directly from the pinned `VERSA f501.bin` blob and interpreted as SH-2 instructions:

```text
PC        Bytes     Instruction / interpretation
46BDC     DE 86     mov.l @(disp,PC),r14 ; literal at 46DF8 = FFFF1E54
46D04     DD 42     mov.l @(disp,PC),r13 ; literal at 46E10 = 00008CD3
46D06     67 23     mov r2,r7           ; preserve pre-existing candidate
46D08     2F 20     mov.l r2,@-r15      ; save R2
46D0A     60 D0     mov.b @r13,r0       ; ROM[08CD3]
46D0C     C9 80     and #80,r0
46D0E     20 08     tst r0,r0
46D10     8D 23     bt/s 46D5A
46D12     66 03     mov r0,r6           ; executes before a taken branch; also executes sequentially if not taken
46D14     E0 14     mov #14,r0
46D16     00 EC     mov.b @(r0,r14),r0 ; U8[FFFF1E54+14] = U8[FFFF1E68]
46D18     C8 80     tst #80,r0
46D1A     89 1E     bt 46D5A
...
46D38     42 0B     jsr @r2             ; sub_22AB8, with table pointer 0A0F2
```

Register provenance for `R14` is reused from the same function: `0x46BDC` loads the PC-relative literal `FFFF1E54`; the prior register trace records this value at `0x46BDE` (WO65287). The R13 literal at `0x46E10` is `00008CD3`. The table-reader call is at `0x46D38`; the two branches both target `0x46D5A`.

SH-2 `TST` sets T when the masked result is zero. `BT/S` and `BT` branch when T=1. The `0x46D12` instruction runs on either execution path: as the delay-slot instruction if `BT/S` is taken, or as the next sequential instruction if it is not. This follows the Renesas SH-1/SH-2 software manual's TST and BT/S definitions (REJ09B0171-0500O, pp. 102 and 151).

## Branch truth table

| ROM `08CD3.bit7` | RAM `FFFF1E68.bit7` | Result |
|---:|---:|---|
| 0 | X | First `BT/S` branches to `46D5A`; the runtime gate is skipped and the lookup is bypassed. |
| 1 | 0 | Second `BT` branches to `46D5A`; lookup is bypassed, with `R6=0x80` carried into the common continuation. |
| 1 | 1 | Neither branch is taken; query preparation and the `0x0A0F2` lookup at `46D38` execute. |

### The two bypasses are not interchangeable

- **ROM gate clear:** `and #0x80` produces zero, `mov r0,r6` leaves `R6=0`, and control reaches `46D5A`. The common `tst r6,r6` at `46D5E` then branches to `46DDE`. The earlier working candidate copied from R2 to R7 at `46D06` is preserved and is stored through the `FFFF1054+0x34` output path at `46DE2`. This is a bypass to the pre-existing candidate, **not a proven forced-zero output**.
- **Runtime gate clear:** the first gate has already passed, so `R6=0x80`. The second `BT` branches to `46D5A), skipping the table call. Since `R6` is nonzero, the `46D5E` zero test does not take the `46DDE` path; execution continues through the shared post-selection path. Treat `0x80` as the observed bypass marker supplied to that path, not as evidence that the final signed output is necessarily zero.
- **Both gates set:** the code reaches `sub_22AB8 @ 0x46D38` with ROM table `0x0A0F2`; the result is then centered and processed by the existing clamp/selection logic.

For stock `f501.bin`, the first row is not the active branch case because `ROM[0x08CD3]=0x80). The practical call/no-call split is therefore controlled by the live `FFFF1E68.bit7` state.

## Post-lookup bounds and later selection (reconciled, not rediscovered)

The established post-call path remains:

- The UBYTE lookup result is centered by `0x80` and enters the signed correction path, with the existing payload/query evidence giving a possible raw contribution range of `−12..+44`.
- A runtime signed bound is formed from `FFFF1CA8+0x3A` and `FFFF1CA8+0x1C` and applied through the stack-held `@r15` operand.
- A further minimum bound using ROM curve `0xE850` is selected only when `FFFF860D.bit3=1`, `FFFF8602+1.bit7=1`, and `FFFF1C6C+4=0`.
- The later `FFFF1E54.bit4` selection at `0x46EA6–0x46EAA) is a **separate downstream working-value selection**, not the `FFFF1E68.bit7` map-call gate. Its set/clear polarity must not be transferred to the activation gate.
- Likewise, `FFFF9BC0.bit2` controls the optional `FFFF9B22` contribution in the following state calculation; it is not an activation condition for the table call.

These bounds and later selectors still do not identify the physical engineering units of the signed correction or make `0x0A0F2` an established ignition-degree map.

## Open boundary

- The writer/producer and physical operating meaning of `FFFF1E68.bit7` are not established.
- The exact physical conversion of `FFFF85D1` remains a timer-capture reciprocal index, not a confirmed RPM axis.
- Existing evidence for the `@r15` bound and `0xE850` conditional minimum is reused; this spot-check does not expand their full upstream producer lineage.
- No change to calibration bytes, axes, scalings, XML/XDF definitions, or physical labels is supported.

## Sources / no-repeat

- `CONTROL/WO65287.md` — R14 base `FFFF1E54` in the same function.
- `CONTROL/WO65058.md` — map query, centered result, runtime bound and conditional `0xE850` minimum.
- `CONTROL/ARCHIVE/2026-12-13/WO65835.md` — downstream correction/state selection.
- `EVIDENCE/EL19A_VARIANT_BANKS/variant_selector_register_v1.tsv`, SEL-032 — selector audit; its earlier polarity/semantics field is superseded here by the instruction-level byte decode.
- `FINDINGS/records/FND-000087.md` and `FINDINGS/reconciliations/REC-000092.md` — downstream path and corrected optional-correction predicate.

**Disposition:** bounded gate-polarity check complete. No broad scan, no XML/XDF promotion, no change to the physical-name confidence boundary.
