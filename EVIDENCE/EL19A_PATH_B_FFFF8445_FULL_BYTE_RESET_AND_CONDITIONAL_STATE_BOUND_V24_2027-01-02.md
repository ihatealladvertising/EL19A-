# Path-B FFFF8445 full-byte reset and conditional selector-0x37 return bound — V24

Date: 2027-01-02  
Status: **RECORD_ONLY**; full flash chain remains **NO-GO**.  
Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Primary listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Correction to V23

V23 identified `sub_312BC` as the direct runtime producer of the low status bits in `FFFF8445`, and incorrectly left the upper six bits without an identified whole-byte initializer. A second writer uses a GBR-relative base pointer plus offset rather than the literal `byte_8444+1` symbol:

- `sub_31070@0x31070` writes the full `R11` byte to `FFFF8445` at `0x31130`.
- It writes that same byte to `FFFF8444` at `0x31132`.

The writer is now traced fully. It is a confirmed whole-byte reset of the pair `FFFF8444/FFFF8445` to zero whenever this path executes.

## Why the write is definitely zero

Within `sub_31070`:

1. `R11` is explicitly set to `IVECT1` (zero) at `0x3110E`.
2. The next call is `sub_5CF44` at `0x31112`.
3. `sub_5CF44` saves incoming `R11` to the stack at `0x5CF44` and may use `R11` internally as a temporary mask (for example `0x5CFBE`).
4. Its epilogue restores `R11` from the saved stack slot in the `RTS` delay slot at `0x5D0D2` (`RTS` at `0x5D0D0`).
5. The caller therefore still has `R11=0` at `0x3112A–0x31132`. It moves R11 to R0 and writes it first to `@(1,R6)` with `R6=FFFF8444`, then to `@R6`.

The result is unambiguous:
- `FFFF8445 = 0x00` at `0x31130`.
- `FFFF8444 = 0x00` at `0x31132`.

The earlier R11 values used to fill the two RAM ring/work-buffer ranges are also initialized to zero. More importantly, the immediate `0x3110E` assignment occurs unconditionally on every route reaching the common `loc_31108` tail, so the pair write does not depend on the earlier selector-specific buffer-fill branches.

## Caller reachability and limits

The only direct call sites to `sub_31070` in this listing are both inside `sub_30B2C`, the State-6 selector-`0x34` child:

- **Call 1: `0x30BFA`.** In the count-2 branch, after the response/status path reaches `loc_30BBE`, the code checks `U32[FFFF8440]` at `0x30BEC). If it is below 3, it stores 3 to that count word and calls `sub_31070`.
- **Call 2: `0x30CCE`.** In the other response/status route, after the staged response is constructed, it checks `U32[FFFF8440]` at `0x30CC6–0x30CCC). If it is below 3, it calls `sub_31070`.

V18 maps `sub_30B2C` to the State-6 primary-selector-`0x34` family (the count-below-2 `FFFF8004==0x83` route and the count-dependent `0x34` route). Thus V24 establishes a real **conditional State-6 initialization path**, not a universal initialization that necessarily precedes every selector-`0x37` execution.

## Combined FFFF8445 producer/consumer contract

The identified runtime writes now separate into three behaviors:

| Routine / site | Operation | Effect |
|---|---|---|
| `sub_31070@0x31130` | Full-byte write of R11=0 | Initializes FFFF8445 to 0; paired write clears FFFF8444 too |
| `sub_312BC@0x31336/0x3133A/0x3133E` | Read/modify/write OR bit0 or bit1 after gates and sum comparison | Equality sets bit1; mismatch sets bit0; preserves bits2–7 |
| `sub_30DAC@0x30E1E/0x30E22` and `0x30E3A–0x30E3E` | AND masks `0xFD` or `0xFE` | Clears selected bit1 or bit0; preserves remaining bits |

The apparent `0x8445` read at `0x38F98` remains a separate ROM constant via literal pointer `0x00008445`, not a read of RAM `FFFF8445`. The separate `sub_3F478` GBR-relative helper does not access offset +1.

### Conditional bound for selector 0x37

V22 showed that `sub_30DAC` has special branches returning literal 10 or `FFFF82E4|0x80`; those remain out-of-domain and are not changed by this finding.

For the other branches, the child returns `FFFF8445 & 0xFD`. If the V24 `sub_31070` reset has occurred since the last whole-byte overwrite, then:
- E5 starts at zero;
- `sub_312BC` can subsequently set only E5.bit0 (mismatch) or E5.bit1 (equality);
- `sub_30DAC` clears bit1 before returning on the relevant E5-derived paths.

Under those explicit sequencing conditions, the returned E5-derived byte is bounded to:
- `0x01` when bit0 was set, or
- `0x00` when bit1 was set or no result flag was set.

Both are valid outer-state values (State 1 and State 0 respectively). This is a **conditional return-domain proof**, not an unconditional guarantee for all selector-`0x37` entry paths. If selector 0x37 is entered without a preceding `sub_31070` reset, or if an untraced indirect/bulk writer changes E5, upper bits are not yet globally bounded.

## Exact listing anchors

- `sub_31070` entry and common initialization: `0x31070–0x310B8`.
- Selector-34-specific clear/fill branch and common tail: `0x310C6–0x31108`.
- R11=0 assignment and `sub_5CF44` call: `0x31108–0x31114`.
- Full-byte writes to E5 and E4: `0x3112A–0x31132`.
- `sub_5CF44` R11 save: `0x5CF44`; its R11 temporary and cleanup: `0x5CFBE` onward; R11 restore in RTS delay slot: `0x5D0D0–0x5D0D2`.
- First `sub_30B2C` call site: `0x30BEC–0x30BFC`.
- Second `sub_30B2C` call site: `0x30CC6–0x30CD0`.
- Low-bit result writer: `sub_312BC@0x312BC–0x3133E`.
- Selector-`0x37` masked return paths: `sub_30DAC@0x30DF8–0x30E22` and `0x30E1E–0x30E22).

**Disposition:** V24 supersedes V23's open whole-byte-initializer gap for the `sub_30B2C → sub_31070` path. It proves a conditional zero initialization of both FFFF8445 and FFFF8444; with the traced sub_312BC low-bit result and sub_30DAC mask, the corresponding E5-derived selector-0x37 return is 0 or 1. The special selector-0x37 error/status returns (10 or bit7-set E2) remain out-of-domain, and the reset is not proven to precede every selector-0x37 transaction. RECORD_ONLY; full flash chain NO-GO.
