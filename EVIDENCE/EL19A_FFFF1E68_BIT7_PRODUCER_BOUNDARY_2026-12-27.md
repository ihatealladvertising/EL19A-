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