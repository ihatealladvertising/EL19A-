# EL19A FFFFB2E2 — sub_64B5C ROM-Fallback Writer (V1)

**Disposition:** RECORD_ONLY — one conditional fallback path for a multi-writer UWORD field.  
**Target:** UWORD RAM address `0xFFFFB2E2`.  
**Writer:** `sub_64B5C@0x00064BAA`.  
**Fallback source:** ROM UWORD at `0x00009190), value `0x00C8`.  
**Trace date:** 2026-12-04.

## Result

When either fallback guard is true, `sub_64B5C` reads UWORD `0x00C8` from ROM `0x9190` and writes it to UWORD `FFFFB2E2`. The 16-bit complement `0xFF37` is written to `FFFFB320), and the same `0x00C8` / `0xFF37` pair is written to `FFFFB2E4` / `FFFFB322`.

The exact fallback predicate is:

`fallback = U8[0xFFFFA1AA].bit7 OR U8[0xFFFFB5E9].bit6`

The first Boolean is returned by `sub_22986` for selector `R4=0x67`. That helper tests bit 7 at `FFFFA1AA`; its result is 1 when the bit is set. The second predicate comes from the subsequent `TST #0x40` / `BF` sequence: **bit 6 is set** branches to fallback. If both bits are clear, the routine follows its alternate serial-command path instead.

## Exact branch-polarity reconstruction

### First guard: `sub_22986(0x67)`

`sub_64B5C` loads `R4=0x67` in the delay slot of the indirect call to `sub_22986` at `0x64B66`. The helper's relevant operations are:

1. `R1=0xFFFFA074`.
2. `R4` is sign-extended; for `0x67`, the special `R4==-1` path is not taken.
3. `R2=3*0x67=0x135`; add this to `R1), giving `R6=0xFFFFA1A9`.
4. `MOV.B @(1,R6),R0` reads `U8[0xFFFFA1AA]`.
5. `TST #0x80,R0` sets T when bit 7 is clear; `MOVT` followed by `XOR #1` inverts that condition. The returned UBYTE is therefore 1 when `FFFFA1AA.bit7` is set and 0 when it is clear.

At `0x64B6A`, `TST R0,R0` followed by `BF loc_64BA2` sends a nonzero return to the fallback block.

### Second guard: `FFFFB5E9.bit6`

If the first guard does not branch, `sub_64B5C` reads `U8[FFFFB5E9]` using `R6=FFFFB5E6` plus 3 at `0x64B70`. `TST #0x40,R0` sets T when the bit is clear. The following `BF loc_64BA2` is taken when T is zero, i.e. when **bit 6 is set**. This polarity was checked against the actual TST/BF sequence and corrected in the work-order checkpoint before this report was published.

Therefore the serial-helper path is entered only when both `FFFFA1AA.bit7` and `FFFFB5E9.bit6` are clear.

## ROM fallback expression and four stores

`off_64BD8` at ROM `0x64BD8` contains pointer `0x00009190`. Raw target bytes at `0x9190` are `00 C8`, so `U16[ROM 0x9190]=0x00C8`.

At `0x64BA4`, `MOV.W @R2,R6` loads that word. At `0x64BA6`, `NOT R6,R2` forms the bitwise complement; the low 16 bits are `0xFF37`. The stores are:

| PC | Bytes | Destination | Value |
|---|---|---|---|
| `0x64BAA` | `C1 01` | UWORD `FFFFB2E2` | `0x00C8` |
| `0x64BAE` | `C1 20` | UWORD `FFFFB320` | `0xFF37` |
| `0x64BB2` | `C1 02` | UWORD `FFFFB2E4` | `0x00C8` |
| `0x64BB6` | `C1 21` | UWORD `FFFFB322` | `0xFF37` |

With GBR set to `0xFFFFB2E0`, the offsets resolve to `+2`, `+0x40`, `+4), and `+0x42` respectively. The direct target expression for this fallback is `FFFFB2E2 = U16[ROM 0x9190] = 0x00C8`.

## Alternate serial-helper path — unresolved

If both fallback guards are clear, `sub_64B5C` calls `sub_5D2AC` four times. The first call at `0x64B7C` has `R5=FFFFB2E2` and `R4=3` (set in the JSR delay slot at `0x64B7E`). The remaining calls use destination pointers `FFFFB320`, `FFFFB2E4), and `FFFFB322`.

`sub_5D2AC` saves the caller's `R5` pointer in its local stack frame at `0x5D2C4`. Its code contains a conditional register-indirect UWORD store at `0x5D408` (`MOV.W R6,@R1`) after recovering that pointer. This is a potential write to `FFFFB2E2` on the first call, but the serial payload assembly, its status conditions and the exact stored value have not been traced in this work order. The corrected RAM xref's five direct writer rows therefore do not exhaust the possible write paths.

## Caller context

Two direct references to `sub_64B5C` were found:

- `0x24216), inside `loc_241FC`. That path first calls `sub_24226`; the `EXTU.B` / `TST` / `BT loc_24220` sequence skips the later setup and `sub_64B5C` call when the byte result is zero. The caller's deeper qualification is not expanded here.
- `0x2890A), inside `sub_288B4`, after calls to `sub_52148`, `sub_317C4`, and `sub_BC3DE` and associated register setup. No runtime schedule or periodic cadence is inferred.

## Multi-writer inventory boundary

The corrected xref contains five statically resolved direct UWORD stores to `FFFFB2E2`: `sub_64B5C@0x64BAA`, `sub_64E18@0x64EE2` and `@0x64F84`, and `sub_65604@0x656C2` and `@0x656DC`. This report resolves only the ROM-fallback branch of the first routine. The four other direct store alternatives and the pointer-mediated serial path remain separate open evidence items. No global writer uniqueness claim is made.

## Evidence pins and byte validation

- Target ROM: repository-root `VERSA f501.bin`, 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes; MD5 `99635224d16ab7705445e27bf233e549`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Independent ROM/LST comparison: `[0x9190,0x9192)` — 2 emitted bytes, zero mismatches; `[0x64B5C,0x64BC8)` — 108 emitted bytes, zero mismatches; `[0x22986,0x229AA)` — 36 emitted bytes, zero mismatches; caller slices `[0x24214,0x2421A)` and `[0x28908,0x2890E)` — 6 bytes each, zero mismatches.
- Raw target bytes at `0x9190` are `00 C8`; writer opcodes at `0x64BAA`, `0x64BAE`, `0x64BB2`, and `0x64BB6` are `C1 01`, `C1 20`, `C1 02`, and `C1 21`.
- Corrected xref source: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`.

## Open boundaries

- Serial-helper output value, payload format and timing on the `sub_5D2AC` branch remain unresolved.
- Direct writer sites `0x64EE2`, `0x64F84`, `0x656C2`, and `0x656DC` remain unresolved.
- Physical meaning and units of `FFFFB2E2` and its source values remain unresolved.
- Other register-indirect or initialization paths outside the reviewed interval are not excluded.

## Change controls

This is additive evidence only. No ROM, listing, calibration XML, calibration inventory, workbook, donor A2L, shared query crosswalk, or Findings file was changed.
