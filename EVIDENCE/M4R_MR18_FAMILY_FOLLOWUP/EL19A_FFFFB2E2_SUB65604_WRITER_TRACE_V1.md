# EL19A FFFFB2E2 — sub_65604 Direct Writer Trace (V1)

**Disposition:** RECORD_ONLY — two conditional UWORD update alternatives in one routine.
**Target:** UWORD RAM address `FFFFB2E2`.
**Routine:** `sub_65604@0x00065604`.
**Direct writer PCs:** `0x000656C2` and `0x000656DC`.
**Trace date:** 2026-12-04.

## Result

The routine loads `GBR=FFFFB2E0`, reads current state `S=U16[FFFFB2E2]`, and only reaches either direct state store when `S<0x0190` (400 decimal). It then tests bit 4 of `U8[FFFFB600]`:

- **Bit 4 set:** add 2 to S and store `S'=S+2` at `0x656C2`.
- **Bit 4 clear:** add 24 to S, clamp to `0xFFFF`, and store `S'=min_u16(S+24,0xFFFF)` at `0x656DC`.

Both branches update companion UWORD `FFFFB320` with the low-16-bit complement of the new state. Under the outer `S<0x0190` gate, the +24 path cannot overflow UWORD: its greatest possible input is `0x018F`, so `S+0x18<=0x01A7`. The target-side saturation instructions are present, but their clamp is unreachable under this path's state threshold.

These are two alternatives of one routine, not unconditional writes. No physical semantics or units are assigned.

## Base register, current state and threshold gate

At `0x65604`, the routine saves the caller's GBR. At `0x65606`, it loads data word `word_656FE`; the literal bytes at `0x656FE` are `B2 E0`, which sign-extend to `R0=FFFFB2E0`. The `LDC R0,GBR` at `0x65608` establishes the base used by both target stores.

At `0x65624`, the routine reads `U16[FFFFB2E2]`; `EXTU.W` at `0x65628` places the current unsigned state in R5. The threshold is constructed from `R4=0x64` at `0x65622` and `SHLL2` at `0x65626`, giving `R4=0x0190`.

The routine compares `R5>=R4` at `0x6562A`. That first branch at `0x6562C` bypasses an earlier update to the neighbouring `FFFFB2E4/FFFFB322` pair when S is at least the threshold. At `0x65676`, it repeats the comparison using the retained S in R5. The `BT/S loc_656F8` at `0x656B2` bypasses the target update when `S>=0x0190`; its delay-slot write at `0x656B4` still executes. Therefore the target writer block is reachable only for `S<0x0190`.

## Selector byte and branch

The selector base literal `word_65700` at `0x65700` is `B5 FE`, sign-extending to `FFFFB5FE`. The byte read at `0x656B8` uses offset 2, so the effective source is `U8[FFFFB600]`. The routine tests mask `0x10` at `0x656BA`.

The `BT loc_656CE` at `0x656BC` takes the +24 branch when bit 4 is clear. When bit 4 is set, execution falls through to the +2 branch. No other branch occurs between this selector and the respective target store.

## +2 path — direct store at 0x656C2

When `S<0x0190` and `U8[FFFFB600].bit4==1`:

1. `ADD #2,R5` at `0x656BE` computes `S+2`.
2. `MOV R5,R0` at `0x656C0` prepares the store value.
3. `MOV.W R0,@(2,GBR)` at `0x656C2` writes UWORD `FFFFB2E2`, because `GBR=FFFFB2E0` and displacement is 2.

Exact expression: `S'=S+2`.

The companion path reads UWORD `FFFFB320` at `0x656C4`, inverts it, adds 2, then inverts the result in the `0x656CC` delay slot of the branch at `0x656CA`. The low word is stored back to `FFFFB320` at `0x656F6`. Given the companion invariant established by the other direct writer path, this maintains `low16(NOT(S'))`.

## +24 path — direct store at 0x656DC

When `S<0x0190` and `U8[FFFFB600].bit4==0`:

1. `ADD #0x18,R5` at `0x656D0` computes `S+24`.
2. The unsigned comparison against `0xFFFF` at `0x656D4` and clamp move at `0x656D8` implement `min_u16(S+24,0xFFFF)`.
3. `MOV R5,R0` at `0x656DA` prepares the value.
4. `MOV.W R0,@(2,GBR)` at `0x656DC` writes UWORD `FFFFB2E2`.

Exact expression: `S'=min_u16(S+24,0xFFFF)`. Because the path also requires `S<0x0190`, the +24 sum is at most `0x01A7`; the saturation comparison cannot take its clamp branch on this reachable path.

The companion path reads UWORD `FFFFB320` at `0x656DE`, inverts and zero-extends the recovered low word, adds `0x18`, checks the upper-word mask at `0x656EA`, and forms the complement before the common store at `0x656F6`. Under the reachable state threshold, the overflow branch is not taken and the companion value is `low16(NOT(S'))`.

## Static caller

The annotated listing identifies a static call inside `sub_28C36`: at `0x297D2`, `MOV.L off_298B8,R2` loads the callee pointer; `JSR @R2` at `0x297D4` calls `sub_65604`; `0x297D6` is the NOP delay slot. The pointer-table word at `0x298B8` is `0x00065604`. This establishes a static invocation reference only, not runtime cadence or scheduling frequency.

## Evidence pins and byte validation

- Target ROM: repository-root `VERSA f501.bin`, 1,048,576 bytes; pinned SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; Git blob SHA `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes; locally recomputed SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Fresh comparison of listing-emitted bytes against the target ROM blob: `[0x65604,0x656FE)` — 250 bytes, zero mismatches; `[0x297D2,0x297D8)` — 6 bytes, zero mismatches; `[0x298B8,0x298BC)` — 4 bytes, zero mismatches.
- Target store opcodes are `C1 01` at both `0x656C2` and `0x656DC`; companion store opcode is `C1 20` at `0x656F6`. The routine interval includes both writer instructions, both selector paths, the companion logic and the epilogue.

## Boundaries

- No physical meaning, unit, sensor identity, donor mapping or calibration interpretation is assigned to `FFFFB2E2`, `FFFFB600` or the threshold.
- No upstream producer tree for current state S or selector byte `FFFFB600` is traced.
- The earlier neighbouring `FFFFB2E4/FFFFB322` update in this routine is not expanded.
- The separate `sub_5D2AC` pointer-mediated writer path, reset/initialization paths and arbitrary indirect aliases remain unresolved.
- One static caller is documented; no runtime cadence, periodicity or global writer uniqueness is claimed.

## Change controls

Additive evidence only. No source ROM/LST, calibration XML, workbook, donor A2L, calibration inventory, shared query crosswalk or Findings file was modified.
