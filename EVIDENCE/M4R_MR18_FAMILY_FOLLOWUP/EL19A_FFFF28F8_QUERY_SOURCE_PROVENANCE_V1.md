# EL19A query-source provenance — UWORD FFFF28F8

**Status:** Direct writer and immediate value expression confirmed from the pinned V16 listing. The upstream physical meaning of the selector, state word, lookup output and query remains unresolved.

## Pinned target and listing

- Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
- ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Annotated V16 LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
- Extracted from the repository V16 archive; listing length verified at 27,045,080 bytes.

## Role in the FFFF2284 source chain

UWORD FFFF28F8 is the scale factor used after the weighted curve blend and optional 0x10246 lookup in the loc_6F69E calculation. The value participates in the later 0x320-bound stage that feeds the selected UWORD stored at FFFF2284 (PC 0x6F866). This report traces the immediate producer of FFFF28F8; it does not assign physical units.

## Direct writer at 0x6F696

The preceding routine begins at sub_6F5E8. It saves R14 and PR, then loads R14 with FFFF2150 at 0x6F638. The relevant instructions are:

```text
0006F638  DE 38       mov.l   off_6F71C, r14 ; h'FFFF2150
0006F63C  90 65       mov.w   word_6F70A, r0 ; h'7AA
0006F640  06 ED       mov.w   @(r0,r14), r6
0006F642  62 51       mov.w   @r5, r2       ; r5 -> ROM 0x9684
0006F644  66 6D       extu.w  r6, r6
0006F646  8D 07       bt/s    loc_6F658
0006F648  62 2D       extu.w  r2, r2
0006F64A  36 2C       add     r2, r6
0006F64C  E2 FF       mov     #h'FFFFFFFF, r2
0006F64E  62 2D       extu.w  r2, r2
0006F650  36 26       cmp/hi  r2, r6
0006F652  89 07       bt      loc_6F664
0006F654  A0 06       bra     loc_6F664
0006F656  62 63       mov     r6, r2
0006F658  D5 3A       mov.l   off_6F744, r5 ; h'8000
0006F65A  36 28       sub     r2, r6
0006F65C  36 53       cmp/ge  r5, r6
0006F65E  89 00       bt      loc_6F662
0006F660  66 53       mov     r5, r6
0006F662  62 63       mov     r6, r2
0006F664  90 51       mov.w   word_6F70A, r0 ; h'7AA
0006F666  96 51       mov.w   word_6F70C, r6 ; h'FFFF9860
0006F668  0E 25       mov.w   r2, @(r0,r14)
0006F66A  85 6C       mov.w   @(h'18,r6), r0
0006F66C  D4 36       mov.l   off_6F748, r4 ; h'10A34
0006F66E  D5 37       mov.l   off_6F74C, r5 ; h'109B4
0006F670  66 0D       extu.w  r0, r6
0006F672  D2 37       mov.l   off_6F750, r2 ; h'22F80
0006F674  42 0B       jsr     @r2 ; sub_22F80
0006F676  67 03       mov     r0, r7
0006F678  62 0D       extu.w  r0, r2
0006F67A  90 48       mov.w   word_6F70E, r0 ; h'A02
0006F67C  0E 25       mov.w   r2, @(r0,r14)
0006F67E  90 44       mov.w   word_6F70A, r0 ; h'7AA
0006F680  04 ED       mov.w   @(r0,r14), r4
0006F682  66 4D       extu.w  r4, r6
0006F684  32 67       cmp/gt  r6, r2
0006F686  89 00       bt      loc_6F68A
0006F688  66 23       mov     r2, r6
0006F68A  D2 2E       mov.l   off_6F744, r2 ; h'8000
0006F68C  66 6D       extu.w  r6, r6
0006F68E  36 23       cmp/ge  r2, r6
0006F690  8B 00       bf      loc_6F694
0006F692  62 63       mov     r6, r2
0006F694  90 3C       mov.w   word_6F710, r0 ; h'7A8
0006F696  0E 25       mov.w   r2, @(r0,r14)
```

Because R14 is FFFF2150 and the word-register offset is added once, the store at 0x6F696 writes:

**UWORD[FFFF2150 + 0x7A8] = UWORD[FFFF28F8].**

The earlier state update at 0x6F668 writes UWORD FFFF28FA (`FFFF2150 + 0x7AA`). The corrected xref's old double-scaled GBR rows are not applicable here: these are register-offset word accesses, and the immediate register offsets are added once.

## Value expression for FFFF28F8

### 1. Update FFFF28FA from its previous state and ROM word 0x9684

- `r6` receives UWORD FFFF28FA at 0x6F640.
- `r2` receives the ROM UWORD at 0x9684 at 0x6F642.
- The branch at 0x6F646 is controlled by T from `tst #0x10,r0` at 0x6F63A. That T flag is based on bit 4 of UBYTE FFFF1D99+0x6E = FFFF1E07.
- If FFFF1E07.bit4 is clear, the `bt/s` takes the subtraction path: FFFF28FA is reduced by ROM[0x9684], then floored to 0x8000.
- If FFFF1E07.bit4 is set, the addition path runs: ROM[0x9684] is added to FFFF28FA and the result is saturated to UWORD 0xFFFF.
- The result is written back to UWORD FFFF28FA at 0x6F668.

Thus the first-stage update is:

```text
if FFFF1E07.bit4 == 0:
    FFFF28FA = max(0x8000, U16[FFFF28FA_previous] - U16[ROM 0x9684])
else:
    FFFF28FA = min(0xFFFF, U16[FFFF28FA_previous] + U16[ROM 0x9684])
```

This describes the executed arithmetic. The upstream producer and scheduling of FFFF1E07.bit4 are not established here.

### 2. Compare updated FFFF28FA with lookup 0x10A34

- At 0x6F666, R6 is loaded with base FFFF9860.
- At 0x6F66A, `mov.w @(h'18,r6),r0` reads UWORD FFFF9878. The instruction opcode 0x856C encodes raw displacement 0x0C; word addressing scales it once to byte offset 0x18. The listing annotation h'18 is already that byte offset, so FFFF9860 + 0x18 = FFFF9878. Do not multiply the annotated h'18 a second time. That zero-extended word is the lookup query.
- R4 is set to ROM table 0x10A34; R5 is set to ROM axis 0x109B4.
- The call at 0x6F674 invokes helper sub_22F80 with the table, axis and query.
- The UWORD return value is retained in R2 and staged at UWORD FFFF2B52 by 0x6F67C.
- UWORD FFFF28FA is read at 0x6F680. The comparison at 0x6F684–0x6F688 selects the lower of that state value and the lookup return.
- At 0x6F68A–0x6F692, the selected value is floored at 0x8000.

The value stored at 0x6F696 is therefore:

```text
lookup_value = U16(sub_22F80(table=0x10A34, axis=0x109B4, query=U16[FFFF9878]))
FFFF28F8 = max(0x8000, min(U16[FFFF28FA], lookup_value))
```

### 3. Branch and source status

The function updates FFFF1E07.bit4 before choosing the +ROM-word or -ROM-word update to FFFF28FA. Its preceding gate logic inspects UBYTE FFFF8617, FFFF1D99+0x7A (FFFF1E13), ROM byte 0x8405 bit 6, and FFFF34C1+0x10 (FFFF34D1). It can set or clear FFFF1E07.bit4. This pass records those branch inputs but does not assign them physical meaning or extend all their producers.

## Relationship to FFFF2284

FFFF28F8 is consumed later by the loc_6F69E calculation after the FFFF2286 weighted-curve blend and optional 0x10246 factor. Its multiplier/limit role is a target software relationship only. The FFFF2284 / FFFF2286 address correction remains documented separately in EL19A_FFFF2284_2286_GBR_ADDRESS_CORRECTION_V1.md.

## Reused evidence and remaining boundary

- WO65193: C3D6 query, Q15 weight and crossfade context.
- WO65305: FFFF28F8 use in the post-blend clamp cascade; older address claims at 0x6F7D0/0x6F866 are superseded by the GBR correction report.
- WO65275: prior deferral of the source dependencies feeding the FFFF1000 / FFFF2284 cascade.
- Pinned V16 LST windows 0x6F5E8–0x6F69C, 0x6F6AE–0x6F6B0 and 0x6F7B0–0x6F880.

**Still unresolved:** the physical or calibration meaning of ROM word 0x9684, FFFF28FA, FFFF9878, map 0x10A34, axis 0x109B4, and selector FFFF1E07.bit4; upstream production/scheduling of the state word and selector; and the producer of FFFF9878. No M4R label, unit, conversion, or XML name is transferred.

**Disposition:** direct FFFF28F8 writer and raw software expression confirmed; physical semantics remain unassigned.
