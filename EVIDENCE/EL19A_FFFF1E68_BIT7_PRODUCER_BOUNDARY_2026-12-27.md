# EL19A — FFFF1E68.bit7 producer boundary

Date: 2026-12-27
Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / SH705822N
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
ROM Git blob: `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`
Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
IDA export archive SHA-256: `91c80dc17e7c39407becadfcad4b0fe664ea3340d384c8a106bdd419206ce3b9`
Disposition: ADDITIVE RECORD_ONLY. The bit-7 setter and physical/control meaning remain OPEN.

## 1. Question and established consumer

The call site at `0x46D16` reads `U8[FFFF1E54+0x14] = U8[FFFF1E68]`; `0x46D18` tests mask `0x80`. With the stock ROM option byte `ROM[0x08CD3] = 0x80`, `FFFF1E68.bit7` is the live activation gate for the `0x0A0F2` lookup call at `0x46D38`. The activation and bypass polarity is documented separately in `EL19A_0A0F2_CALLSITE_GATE_POLARITY_2026-12-27.md`.

## 2. Reset state

The pinned Path-B reset trace runs `sub_24EA8`, whose zero-fill descriptor covers `[FFFF1000, FFFF2118)` (end-exclusive). `FFFF1E68` lies inside this interval at offset `0x0E68`; it is therefore initialized to zero on this selected Path-B startup route. This is only the reset value: it does not identify any later setter.

Source: `EL19A_FFFF1E6F_BIT6_FFFF1E77_BIT7_PATH_B_FIRST_PASS_V3.md`, §3. That report's same startup span independently establishes the zero-fill; it does not itself assign semantics to FFFF1E68.

## 3. The byte is consumed as a multi-bit runtime state field

At `0x3BFD8–0x3BFDA`, `sub_3BFC8` sets GBR to `FFFF1E54`. Within that function, the following reads address `FFFF1E68`:

| PC | Test | Meaning established by the instruction only |
|---|---|---|
| `0x3C160`, `0x3C18C`, `0x3C1D8` | `TST #1,R0` | bit 0 tested |
| `0x3C196` | `TST #2,R0` | bit 1 tested |
| `0x3C2C6` | `TST #8,R0` | bit 3 tested |

Other base aliases provide independent reads:

| PC | Effective address | Test |
|---|---|---|
| `0x59BF6`, `0x59C52` | `FFFF1E63+5 = FFFF1E68` | `TST #4,R0` (bit 2) |
| `0x7C340` | `FFFF1E63+5 = FFFF1E68` | `TST #0x10,R0` (bit 4) |
| `0x46D16–0x46D18` | `FFFF1E54+0x14 = FFFF1E68` | bit 7 call-site gate |

These paths establish that different routines inspect bits 0, 1, 2, 3, 4 and 7 in the same byte. They support describing it as a multi-bit runtime state/control byte, but do not establish names or physical meanings for any bit.

## 4. Direct-write checks and alias traps

- The direct `GBR+0x14` stores in the annotated listing were enumerated. Where the GBR base is explicitly established in the same routine, the known destinations resolve to other RAM regions (examples: `FFFF8000+0x14`, `FFFF1798+0x14`, `FFFFA34C+0x14`, `FFFFB2E0+0x14`, `FFFF8534+0x14`, `FFFFA378+0x14`, `FFFF1054+0x14`, and `FFFF3B88+0x14`). None of those known-base examples writes `FFFF1E68`.
- The `sub_3BFC8` path that explicitly sets GBR to `FFFF1E54` reads `@(0x14,GBR)` at the PCs above; the reviewed path does not store to `@(0x14,GBR)`. Its writes to the same structure are to other offsets, including `FFFF1E58` and `FFFF1EC6`.
- Literal pointer references to `FFFF1E63` were checked for `@(5,Rn)` accesses. The confirmed target-byte references are readers; the apparent store candidates resolve to other live register bases after the register is repointed. In particular, `sub_3C2FA` uses `FFFF1E54+5 = FFFF1E59`, not `FFFF1E68`.
- The annotated listing marks `FFFF1E68` as an undefined byte (`.res.b 1`) and the export has no exact-address direct xref entry. That absence does not cancel the alias-based reads above.

Important boundary: not every `GBR+0x14` store in the whole image has a self-contained base assignment within its immediate routine window. Caller-inherited GBR state, general indexed writes, block copies, and other computed aliases are not globally eliminated. The current evidence therefore does **not** prove that no writer exists; it only fails to identify a setter for bit 7.

## 5. Disposition

- Path-B startup value: **0**.
- Runtime consumer: **confirmed**; bit 7 gates the `0x0A0F2` lookup call when the stock ROM option bit is enabled.
- Other observed consumers: bits 0, 1, 2, 3 and 4 are tested by separate routines.
- Producer/setter of bit 7: **OPEN**.
- Physical/operating meaning of the byte and individual flags: **OPEN**.
- No calibration label, axis, scaling, ROM byte, XML/XDF definition, or work-order status is changed by this record.

Next discriminator: resolve the caller-inherited GBR contexts and dynamic/block-copy writes that can address the `FFFF1E54` status block, rather than repeating the settled call-site or reset trace.

## 6. Follow-up — literal GBR stores and dynamic aliases (2026-12-28)

### Complete literal `GBR+0x14` store census

Every literal `mov.b/w/l source,@(0x14,GBR)` store in the pinned annotated listing was recovered (33 instruction sites). The nearest in-routine `LDC ...,GBR` establishes a base other than `FFFF1E54` for every site:

| Store PC(s) | Proven GBR base |
|---|---|
| `0x02D7E` | `FFFF8000` |
| `0x2530C` | `FFFF1798` |
| `0x28938` | `FFFFA34C` |
| `0x36500` | `FFFFB2E0` |
| `0x372BA` | `FFFF8534` |
| `0x5179A` | `FFFF897C` |
| `0x5608E` | `FFFF8A40` |
| `0x57E00` | `FFFF8B64` |
| `0x582A0`, `0x5830E` | `FFFF8C98` |
| `0x586D4` | `FFFF8CC8` |
| `0x58A42` | `FFFF8D18` |
| `0x6416C` | `FFFF8E54` |
| `0x74B16` | `FFFFA378` |
| `0x767E6` | `FFFF1054` |
| `0x7AD9C`, `0x7AE2A` | `FFFF2D2C` |
| `0x83EE4`, `0x83F1E`, `0x83F38` | `FFFF38DF` |
| `0x8BF42` | `FFFF9424` |
| `0x8C98A` | `FFFF9350` |
| `0x8F28A`, `0x8F34E` | `FFFF92A8` |
| `0x90D46`, `0x90DB4` | `FFFF9694` |
| `0x970DE`, `0x970F8`, `0x97112` | `FFFF9C10` |
| `0xB432E` | `FFFF3B88` |
| `0xBADC4` | `FFFFA058` |
| `0xC0308` | `FFFF2150` |

Thus no literal fixed-offset `GBR+0x14` store in the annotated listing directly targets `FFFF1E68`. This is an instruction-site census for that addressing form, not a claim about computed pointers or bulk copies.

### Dynamic/indexed store leads resolved as different destinations

- `sub_470CC`: it reads `FFFF1E63+1` at `0x4719E`, but reloads `r6=FFFF1990` at `0x471B6`, sets `r0=0x0204` at `0x471BA`, and stores at `0x471BC`. Effective destination is `FFFF1B94`, not `FFFF1E68`.
- `sub_B3064`: it reads `FFFF1E63+6` at `0xB3162`; before the later stores, `r6` is rebuilt from `r1=FFFF2F00` plus `r4=0x016B`. The stores at `0xB3174` onward are in the `FFFF30xx` structure, not the `FFFF1E54` block.
- `sub_25D36` caller path at `0x27740`: although `r12=FFFF1E63` is kept for a later status read, the called helper's indexed write path reloads `r4=FFFF34C1` and uses index `0x7E` at `0x268E4–0x268E8` / `0x2691E–0x26920`. It does not write through the earlier `FFFF1E54` pointer.
- `sub_4CF88`, `sub_50106`, `sub_396CC`, `sub_65376`, `sub_83B2C`, `sub_B29C8`, and `sub_C1C24` contain apparent stores in windows after a `FFFF1E63` pointer load; the store-path register is reassigned first (respectively to `FFFF1990`, `FFFF1990`, `FFFF85C4/FFFF9916`, `FFFF35CB`, `FFFF371E`, a `FFFF2F00`-derived base, and `FFFF371E`). They are not stores to the target byte.
- `sub_65548` reads `FFFF1E63+8/+9`; its indexed UWORD writes use `FFFF8534+0x50`, and the final byte write is to `FFFF84BB+2`.
- `sub_B29C8` reads through the `FFFF1E63` pointer, then obtains its store base from GBR=`FFFF2F00` plus `0xD5`; its indexed and fixed stores remain in that other structure.
- `sub_83B2C` reads through `FFFF1E63`; its later `@r6` stores follow explicit reloads of `FFFF371E`.
- `sub_3B2B0` writes a UWORD at `FFFF1E63+0x14`, which is `FFFF1E77–FFFF1E78`, not `FFFF1E68`.
- `sub_3C2FA` writes at `FFFF1E54+5 = FFFF1E59`; that is not the `+0x14` target.

### Result and residual boundary

The combined checks now close the literal `GBR+0x14` store form and the reviewed pointer-rooted indexed-store candidates listed above. They do not globally eliminate caller-inherited indirect pointers, arbitrary computed aliases not present in those reviewed paths, opaque helper side effects, DMA/peripheral writes, or whole-region copies whose source/destination has not been connected to this block.

No setter for `FFFF1E68.bit7` has been identified. The correct disposition remains **OPEN / producer not located**, not “no writer exists”. No physical name or control meaning is assigned to the bit. No ROM, XML, XDF, calibration values/scalings, or work-order lifecycle changed; RECORD_ONLY.