# WO90260 — FFFF85CC source-value and mirror-path reconciliation (bounded)

## Scope / constraints
- Bounded local trace only; RECORD_ONLY; no XML/ROM/LST/scanner/donor-definition edits.
- Target ROM: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (1048576).
- Pinned Stage-16 listing: `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- No runtime evidence / no RAM dump. No M4R shape evidence.

## Question
What is the actual value written to U8[FFFF85CC]? What is source/return path, alternate writers, and propagation to U8[FFFF85A4]? Distinguish intermediate RPM-derived candidate from final stored byte. Apply SH-2 BF/BF/S delay-slot rules.

## Method / denominator
- Pinned-listing instruction-by-instruction read of 0x3470C..0x347A8 (producer context) and sub_3459C / sub_3466A / sub_34680 / sub_346E0.
- Exhaustive listing scan for stores to `@(h'38,gbr)` (mov.b/mov.w) and for FFFF85CC symbol/disp forms (`h'98,gbr` with gbr=8534, 859C+0x30, 85C4+8 copy path). Each store hit checked for gbr base provenance.
- Reused proven copy: sub_20DCE/sub_21FFC @0x20F08 copies 0x28 bytes FFFF85C4->FFFF859C (source +0x08 FFFF85CC -> dest +0x08 FFFF85A4) (WO90245 evidence).
- Denominator: pinned-listing symbol/disp/gbr-store hits + direct block reads. Not a global computed-pointer/callback/alt-base proof.

## Base provenance (producer)
- `loc_3470C` @0x34716: `mov.w word_347AA,r0` (= `h'FFFF8594`); @0x34718: `ldc r0,gbr`. **GBR = FFFF8594 proven** for 0x3471A..0x3479E (until `ldc.l @r15+,gbr` @0x3479E restores prior GBR).

## Instruction-by-instruction reconciliation (0x3471A–0x34798)

| PC | opcode | effect (effective addr / meaning) |
|---|---|---|
| 0x3471A | `mov.w @((word_8596-h'8594),gbr),r0` | read U16 `FFFF8594+0x02 = FFFF8596` (RPM-related source candidate, raw) |
| 0x3471E | `extu.w r0,r2` | r2 = zero-extended 8596 |
| 0x34722/24 | `shlr2; shlr` r2 | r2 = r2 >> 3 |
| 0x34726 | `extu.w r2,r13` | r13 = (U16[FFFF8596] >> 3) & 0xFFFF (intermediate) |
| 0x34728 | `mov.b @r6,r2` (r6=h'87FC literal) | r2 = byte at ROM 0x87FC (cal/table byte) |
| 0x3472A | `mov r13,r0` | r0 = r13 |
| 0x3472C | `mov.w r0,@((dword_85CC+2-h'8594),gbr)` | store U16 r13 to `FFFF8594+0x3A = FFFF85CE` (intermediate U16[FFFF85CE] = 8596>>3). **Not 85CC.** |
| 0x3472E | `extu.b r2,r4` | r4 = ROM_87FC byte |
| 0x34730 | `mov.w @(h'C,r12),r0` (r12=FFFF1990) | r0 = U16[FFFF1990+0x0C = FFFF199C] |
| 0x34732/34 | `mov #1,r2; shll8 r2` | r2 = 0x100 |
| 0x34736/38 | `sub r4,r2` | r2 = 0x100 - r4 |
| 0x3473A-0x34744 | mul/add/shlr8 | r4 = blended word result from r13 (8596>>3), r5 (199C), r4 (87FC): r6=( (0x100-r4)*r5 + r4*r13 ) >> 8 (with MACL sequence) |
| 0x34748-0x34750 | cmp/eq, cmp/gt, bf/bf/add #1 | rounding/adjust: if r4==r5 and r13>r4 then r4++ |
| 0x34754 | `mov.w r0,@(h'C,r12)` | store r4 to `FFFF199C` |
| 0x34756-0x3475A | `mov r13,r0; shlr r0` | r0 = r13>>1 |
| 0x3475C | `mov.w r0,@((byte_85D4-h'8594),gbr)` | store U16 to `FFFF8594+0x40 = FFFF85D4` |
| 0x3475E-0x3476A | compute r2=r13>>3, clamp to 0xFF if >0xFF (BF/S delay slot executes `mov.w r2,@(r0,r12)` to FFFF1990+0x20E before branch) | stores clamped byte-value as word to FFFF1990+0x20E; BF/S means delay slot executes regardless of branch |
| 0x3476E-0x34776 | clamp path sets r2=r5(0xFF) when taken; `mov.w r0,#0x273; mov.b r2,@(r0,r12)` stores byte to FFFF1990+0x273 | FFFF1990+0x273 = clamped (r13>>3) byte |
| 0x34778-0x3477A | `bsr sub_34680; mov.w r0,@(h'46,gbr)` (delay slot) | calls sub_34680 (stores FFFF85C4+0x0C-related value; see below); delay-slot stores r0 (=r13>>2) to `FFFF8594+0x46 = FFFF85DA` |
| 0x3477C-0x3477E | `bsr sub_346E0; nop` | calls sub_346E0; returns r0 = clamp(U16[FFFF85CE]>>6,0xFF) in r0 and also writes FFFF85C4+0x0D (see below) |
| 0x34780-0x34792 | read `@(h'3A,gbr)` = U16[FFFF85CE]; r6 = (r6>>5); clamp to 0xFF if >0xFF (`cmp/hi r5,r6; bf loc_34794; mov r5,r6`) | r6 = min(U16[FFFF85CE]>>5, 0xFF). **BF (not BF/S)** at 0x34790: delay slot NOT used; no delay-slot side effect. |
| 0x34794 | `mov r6,r0` | r0 = clamped final byte candidate |
| 0x34796-0x34798 | `bsr sub_3459C; mov.b r0,@(h'38,gbr)` | **SH-2 delayed branch:** delay slot executes BEFORE subroutine entry. So `mov.b r0,@(h'38,gbr)` stores r0 (= clamped FFFF85CE>>5 byte) to `FFFF8594+0x38 = FFFF85CC`. Then control transfers to sub_3459C (side-effect routine). |

## Final stored value (FFFF85CC) — EVIDENCED
- **Final byte written to FFFF85CC** is `r0` at 0x34798 delay slot = `min((U16[FFFF85CE] >> 5) & 0xFFFF, 0xFF)` (unsigned byte clamp). This is computed from U16[FFFF85CE] (which was stored at 0x3472C as `U16[FFFF8596] >> 3`).
- Therefore the final stored FFFF85CC value is derived from FFFF8596 (RPM-related candidate input per WO context) via: `FFFF85CE = U16[FFFF8596] >> 3` (word); then `FFFF85CC = min(FFFF85CE >> 5, 0xFF) = min((U16[FFFF8596] >> 8), 0xFF)` effectively (subject to integer shift sequence as coded: >>3 stored as word, then read back and >>5). Exact arithmetic: ((8596_u16 >> 3) & 0xFFFF) >> 5 = 8596_u16 >> 8 (for values where no overflow matters).
- **Not a constant 0xFF write. Not sub_3459C return value.** sub_3459C is called after the store (BSR delay slot).

## sub_3459C role (side-effect, called after store)
- Entry 0x3459C. Reads FFFF20A4+1 status byte; if nonzero returns early (r0 = that nonzero byte). Otherwise checks FFFF1E54+5 bit 0x04.
- If bit 0x04 clear: initializes FFFF85C4+1=0, copies FFFF85C4+0x0D to 0x0E and fans it out to FFFF1990+{0x1F4,0x1FB,0x1FA,0x1F9,0x1F8,0x1F7,0x1F6,0x1F5,0x1F4} (history buffer seed), sets FFFF20A5=0x0A, then falls to loc_345EE where r2==0 => returns. r0 ends as 0x0A on this path.
- If bit 0x04 set (bf/s to loc_345EE with r2=4): computes delta between FFFF85C4+0x0D and +0x0E, stores to FFFF85C4+1 (or 0), shifts history buffer down (1F4<-1FC? sequence) and writes r4 (old 0x0D value) into 0x1F4, sets FFFF20A5=0x0A, returns r0=0x0A.
- sub_3459C does **not** write FFFF85CC and does **not** supply the stored 85CC value. It mutates history/state (FFFF20A5, FFFF85C4+0x01/0x0E, FFFF1990 history words/bytes). Its return r0 is irrelevant to 85CC (store already happened).

## sub_3466A (side-effect, after sub_3459C)
- Sets FFFF1E54+5 bit 0x04 if clear (idempotent). No FFFF85CC write.

## sub_34680 / sub_346E0 (called earlier in same routine)
- sub_34680 computes min((U16[FFFF85C4+0x0A]>>3),0xFF) as r6; conditionally copies FFFF1990+0x274/275 / FFFF85C4+0x0C depending on FFFF35CB+0x33 bit0; stores r6 to FFFF85C4+0x0C and may set FFFF1990+0x1F0 bit-like byte to 1. No FFFF85CC.
- sub_346E0 computes min((U16[FFFF85C4+0x0A]>>6),0xFF), stores to FFFF85C4+0x0D, returns it in r0. No FFFF85CC.

## Mirror / propagation path (reused, WO90245)
- `sub_20DCE` @0x20F06-0x20F08: loads r2=FFFF85C4 (src), r1=FFFF859C (dst), r0=0x28; calls sub_21FFC. Copies 0x28 bytes FFFF85C4..FFFF85EB -> FFFF859C..FFFF85C3. Therefore `FFFF85CC (src+0x08) -> FFFF85A4 (dst+0x08)`.
- This is the only evidenced propagation to FFFF85A4 (WO90245). Freshness depends on sub_20DCE execution (INT_TRAPA62 context).

## Alternate writers / readers (bounded)
- FFFF85CC (`FFFF8594+0x38`, gbr=8594): only store found is 0x34798 (delay slot of bsr sub_3459C). Exhaustive `@(h'38,gbr)` mov.b store scan found 4 stores total: 0x34798 (gbr=8594, =FFFF85CC), 0x44C96 (gbr=FFFF1054, =FFFF108C, different object), 0x6441C (gbr not 8594 in local context; different struct), 0x9140C (gbr not 8594; different struct). No other gbr=8594 +0x38 store.
- FFFF85CC via 8534+0x98: no store found (scanned; hits were other gbr bases).
- FFFF85CC via 85C4+8 / 859C+0x30: no direct store found.
- Symbol refs: only def line 475375 and header comment line 68 (copy note). No code symbol.
- Reader: sub_39B2E @0x39B40 reads FFFF85CC (gbr=8534, disp 0x98) and copies to FFFF855C under FFFF864A bit7 gate (WO90245). Also source in sub_20DCE block copy.

## Disposition
- **Intermediate U16:** FFFF85CE = U16[FFFF8596] >> 3 (stored 0x3472C). EVIDENCED.
- **Final FFFF85CC byte:** min(U16[FFFF85CE] >> 5, 0xFF) stored 0x34798 (BSR delay slot). EVIDENCED. Derived from 8596/85CE chain; not 0xFF constant; not sub_3459C return.
- **Mirrored FFFF85A4 byte:** copy of FFFF85CC by sub_20DCE@0x20F08 (0x28-byte block). EVIDENCED (WO90245).
- **Physical axis interpretation:** unresolved. 8596 is an RPM-related candidate input by context but this WO does not assign physical unit/scaling beyond the traced arithmetic.

## Limits
- No runtime correlation/timing proof. No global computed-pointer/alt-base proof beyond scanned forms.
- sub_3459C internal state semantics (history buffer purpose) not fully named; only mutation targets evidenced.
