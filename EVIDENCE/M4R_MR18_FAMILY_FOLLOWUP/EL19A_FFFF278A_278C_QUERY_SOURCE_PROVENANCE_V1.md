# EL19A query-source provenance — UWORD FFFF278A and FFFF278C

**Status:** Both direct UWORD writer expressions are confirmed from the pinned V16 listing. Status/helper gates are recorded; sub_228F0's internal selector meaning and all physical domains remain unresolved.

## Pinned target and listing

- Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
- ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Annotated V16 LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
- Listing length verified at 27,045,080 bytes.

## Function and writer bases

Function entry: sub_6EAAC at 0x6EAAC. The prologue saves R14, PR and GBR.
- 0x6EAB2 loads GBR = FFFF34C1.
- 0x6EAC8 loads R6 = FFFF9860.
- 0x6EACA loads R7 = FFFF2150.
- The stores use register-offset word addressing `mov.w Rm,@(R0,Rn)`, so the byte offset loaded into R0 is added once (no extra ×2 or ×4 scaling).

## FFFF278C — two conditional writer alternatives

### Writer A: UWORD FFFF9878

At 0x6EAB8–0x6EAD4:

```text
0006EAB6  D6 27       mov.l   off_6EB54, r6 ; h'FFFF3628
0006EAB8  84 67       mov.b   @(7,r6), r0
0006EABA  C8 08       tst     #8, r0
0006EABC  8B 21       bf      loc_6EB02
0006EABE  DE 26       mov.l   off_6EB58, r14 ; h'228F0
0006EAC0  4E 0B       jsr     @r14 ; sub_228F0
0006EAC2  E4 5C       mov     #h'5C, r4
0006EAC4  20 08       tst     r0, r0
0006EAC6  8B 1C       bf      loc_6EB02
0006EAC8  96 3C       mov.w   word_6EB44, r6 ; h'FFFF9860
0006EACA  D7 24       mov.l   off_6EB5C, r7 ; h'FFFF2150
0006EACC  85 6C       mov.w   @(h'18,r6), r0
0006EACE  D5 24       mov.l   off_6EB60, r5 ; h'FFFF1E6E
0006EAD0  62 03       mov     r0, r2
0006EAD2  90 38       mov.w   word_6EB46, r0 ; h'63C
0006EAD4  07 25       mov.w   r2, @(r0,r7)
```

Gate: UBYTE FFFF362F.bit3 must be set, and `sub_228F0(0x5C)` must return zero (R0==0). On this branch, the word at FFFF9860+0x18 is read into R0; opcode 0x856C encodes raw displacement 0x0C; MOV.W scales that raw field once to byte offset 0x18. The LST annotation h'18 is already the byte offset, so FFFF9860+0x18=FFFF9878; do not scale the annotation a second time. That UWORD is written to FFFF2150+0x63C = FFFF278C at 0x6EAD4.

### Writer B: zero or ROM UWORD 0x956E

If the FFFF362F.bit3 gate is clear, or `sub_228F0(0x5C)` returns nonzero, execution reaches 0x6EB02:

```text
0006EB02  96 21       mov.w   word_6EB48, r6 ; h'FFFF860B
0006EB04  DE 14       mov.l   off_6EB58, r14 ; h'228F0
0006EB06  60 60       mov.b   @r6, r0
0006EB08  C8 08       tst     #8, r0
0006EB0A  89 01       bt      loc_6EB10
0006EB0C  A0 03       bra     loc_6EB16
0006EB0E  E2 00       mov     #IVECT1, r2
0006EB10  D6 14       mov.l   off_6EB64, r6 ; h'956A
0006EB12  85 61       mov.w   @(2,r6), r0
0006EB14  62 03       mov     r0, r2
0006EB16  D7 11       mov.l   off_6EB5C, r7 ; h'FFFF2150
0006EB18  90 15       mov.w   word_6EB46, r0 ; h'63C
0006EB1A  07 25       mov.w   r2, @(r0,r7)
```

Here `U8[FFFF860B].bit3` selects the source: clear writes zero (IVECT1); set loads UWORD ROM[0x956E] (`R6=0x956A`, word displacement +2 scales to byte +4). At 0x6EB1A the selected word is stored to FFFF278C.

Combined writer expression:

```text
if U8[FFFF362F].bit3 != 0 and sub_228F0(0x5C) == 0:
    U16[FFFF278C] = U16[FFFF9878]
else:
    U16[FFFF278C] = (U8[FFFF860B].bit3 != 0) ? U16[ROM 0x956E] : 0
```

## FFFF278A — constant/ROM selection writer

After the FFFF278C branch, the routine updates the FFFF355E / FFFF34F7 status flags, then calls `sub_228F0` with R4=0x5D at 0x6EB26. Its zero/nonzero return selects the UWORD to store:

```text
0006EB22  E0 36       mov     #h'36, r0
0006EB24  CF 80       or.b    #h'80, @(r0,gbr)
0006EB26  4E 0B       jsr     @r14 ; sub_228F0
0006EB28  E4 5D       mov     #h'5D, r4
0006EB2A  20 08       tst     r0, r0
0006EB2C  89 02       bt      loc_6EB34
0006EB2E  D6 0D       mov.l   off_6EB64, r6 ; h'956A
0006EB30  A0 01       bra     loc_6EB36
0006EB32  62 61       mov.w   @r6, r2
0006EB34  92 09       mov.w   word_6EB4A, r2 ; h'3E8
0006EB36  D7 09       mov.l   off_6EB5C, r7 ; h'FFFF2150
0006EB38  90 08       mov.w   word_6EB4C, r0 ; h'63A
0006EB3A  07 25       mov.w   r2, @(r0,r7)
```

At 0x6EB2A, `tst r0,r0` sets T when the helper return is zero. Therefore:
- If `sub_228F0(0x5D)` returns zero, branch to 0x6EB34 selects constant UWORD 0x03E8.
- If it returns nonzero, execution loads UWORD ROM[0x956A] at 0x6EB32.

The store at 0x6EB3A writes the selected value to FFFF2150+0x63A = FFFF278A.

Combined writer expression:

```text
U16[FFFF278A] = (sub_228F0(0x5D) == 0) ? 0x03E8 : U16[ROM 0x956A]
```

## Relationship to the FFFF2284 selection chain

The later loc_6F69E calculation reads UWORD FFFF278A at 0x6F848 as one input to its maximum/selection step, and conditionally reads UWORD FFFF278C at 0x6F862 when UBYTE FFFF355E.bit3 is set. These values can affect the UWORD stored at FFFF2284 at 0x6F866. The precise comparison and selector logic remains as recorded in the FFFF2284 source report; this report does not infer physical semantics for either input.

## Cross-check against prior bounded work

- WO65425 already established the two FFFF278C writer sites (0x6EAD4 and 0x6EB1A), two reader sites (0x6F862 and 0x6FFB0), and their first consequences. This report reuses those findings and records the full local source expressions from the pinned LST.
- WO65458 established three FFFF2150+0x63A accesses: write at 0x6EB3A; reads at 0x6F848 and 0x6FA34. FFFF278A was previously a stop-note input, not a resolved source; this report fills that local writer path.
- WO65413 records the FFFF355E.bit3 comparator gate and its relation to the FFFF278C read. Its comparator census is not repeated.
- WO65305 / WO65275 provide the FFFF278A/278C role in the FFFF2284 cascade; their older FFFF23B8 and FFFF23BC destination addresses are superseded by EL19A_FFFF2284_2286_GBR_ADDRESS_CORRECTION_V1.md.

## Remaining boundary

1. `sub_228F0` internal meaning and state/argument semantics are unresolved; preserve calls by exact argument 0x5C or 0x5D.
2. Physical meaning and units of UWORD FFFF9878, ROM[0x956E], ROM[0x956A], and constant 0x03E8 are unassigned.
3. The upstream producer of FFFF9878 and the runtime ordering/freshness of these writer paths relative to readers at 0x6F848/0x6F862 are not established.
4. No donor semantic or conversion is transferred; no XML/calibration definition is modified.

**Disposition:** both direct writer formulas confirmed; software-state roles only; physical-domain semantics unresolved.
