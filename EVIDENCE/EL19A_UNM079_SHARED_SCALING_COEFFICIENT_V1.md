# UNM_079 — shared UWORD scaling coefficient with five reads in three functions

Date: 2026-12-05
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90043.

## Value and actual readers

UNM_079 is UWORD_BE at 0x09534–0x09535:
- Target: 0x4937
- EL13A donor: 0x46A1

There are five actual data-read instructions across three functions:
- sub_36012: 0x36054 and 0x3606C
- sub_69B24: 0x69B3E and 0x69C10
- sub_831DC: 0x833D6

The pointer literal off_361B8 at 0x361B8 is loaded at 0x3604C; it is not a read PC. The inventory's sub_36166 attribution is incorrect: sub_36166 reads byte 0x8399 and word FFFF848A, not 0x9534. The other pointer literals are off_69C40 and off_83450.

Direct callers:
- loc_35CF8 calls sub_36012 at 0x35CFC.
- loc_69C2A calls sub_69B24 at 0x69C2C.
- sub_C1F78 calls sub_831DC at 0xC1BD0.

## Consumer paths and RAM sinks

1. sub_36012 reads the coefficient twice and passes it to sub_21AC0 in two calculations. The path uses intermediate U16[FFFF856C] and writes the resulting state at U16[FFFF857C] at 0x360BA.

2. sub_69B24 first uses the coefficient with U32[FFFF2BF8] in a scaled sub_21AC0 calculation; the result is stored at U16[FFFF8570] at 0x69B6E. Its second read multiplies the coefficient by U16[FFFF196A], shifts right 16, and stores the result at U16[FFFF855E] at 0x69C24.

3. sub_831DC multiplies the coefficient by U16[FFFF1CD8], passes the product through sub_21BE4, clamps/scales the result and uses it in a gated status path. The first direct state write from this path is U8[FFFF1CB7] at 0x8360C.

The same ROM word is therefore a shared scaling input in several independent calculations. The consumers do not establish one common physical unit or a single table/axis role.

## Disposition

Correct the inventory to five actual read PCs in three functions; remove sub_36166 as a reader. Keep U16[0x9534] as a raw shared scaling coefficient. No physical unit and no XML change.
