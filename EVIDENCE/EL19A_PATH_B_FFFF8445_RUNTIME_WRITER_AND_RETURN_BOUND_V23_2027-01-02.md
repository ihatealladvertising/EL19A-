# Path-B FFFF8445 runtime writer inventory and return bound — V23

Date: 2027-01-02  
Status: **RECORD_ONLY**; full flash chain remains **NO-GO**.  
Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Primary listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Purpose

V22 left the selector-`0x37` return `FFFF8445 & 0xFD` unbounded. This pass inventories the directly identified runtime readers/writers of the +1 byte in the `GBR=FFFF8440` structure, and distinguishes them from the ROM constant at address `0x8445`.

## Runtime field and direct access inventory

When `GBR=FFFF8440`:
- `byte_8444` is runtime byte `FFFF8444` (offset +4).
- `byte_8444+1` is runtime byte `FFFF8445` (offset +5).

The bounded direct access inventory in the pinned listing is:

| Routine | Access | Effect on FFFF8445 |
|---|---|---|
| `sub_30DAC@0x30DAC` | Read at `0x30DBE`; AND `0xFE`/write at `0x30E3A–0x30E3E` or AND `0xFD`/write at `0x30E1E–0x30E22` | Reads E5 flags; clears bit0 in one branch and bit1 in two branches. Preserves all other bits. |
| `sub_312BC@0x312BC` | Read/gate at `0x312CA–0x312D4`; read/modify/write at `0x31330–0x3133E` | Under strict preconditions, sets bit0 or bit1 according to a computed checksum comparison; preserves all other bits. |
| `sub_38F62@0x38F62` via `off_390C8` | Literal pointer `0x00008445` at `0x38F98` | **ROM constant read**, not runtime `FFFF8445`. The distinction is essential: this is not a third RAM reader or writer. |

The other nearby use, `sub_3F478@0x3F478`, sets `GBR=FFFF8444` but reads the base byte at offset 0 and a separate field at offset `0xF9); it does not access offset +1 / `FFFF8445`.

No other direct reference to `byte_8444+1` is identified in the listing's textual cross-reference search. This is a direct-reference inventory, not a proof against arbitrary pointer-based or bulk-copy access elsewhere in the ROM.

## sub_312BC: checksum-result flag producer

The caller sequence at `0x31272–0x31284` runs:
1. `sub_2BEAC`,
2. `sub_2B414`,
3. `sub_2B4A4`,
4. then `sub_312BC` at `0x31284`.

`sub_312BC` sets `GBR=FFFF8444`. Its gates are:
- `0x312C4–0x312C8`: `FFFF8444.bit1) must be set; BT skips when clear.
- `0x312CA–0x312CE`: `FFFF8445.bit1) must be clear; BF skips when set.
- `0x312D0–0x312D4`: `FFFF8445.bit0) must be clear; BF skips when set.

Only when those conditions hold does it calculate a byte sum over a variable-length span associated with the table at `off_13B00`, comparing the accumulated value against `FFFF8454`:
- If the calculated sum equals `FFFF8454` (`CMP/EQ` at `0x3132C`), the delay-slot read of E5 is followed by OR `0x02` at `0x3133A), then stored to E5 at `0x3133E`.
- If they differ, the branch path ORs `0x01` at `0x31336), then stores to E5 at `0x3133E`.

Therefore this producer selects one of two low-bit result flags:
- equality → set E5.bit1,
- mismatch → set E5.bit0.

It does not assign a new whole-byte value. All bits 2–7 survive unchanged from the prior E5 value. The entry gates guarantee only that bits 0 and 1 were clear immediately before this update; they do not constrain the upper six bits.

## Consequence for selector-0x37 return

V22's selector-`0x37` child has two return classes:
- special paths call `sub_2B792(R4=0x37,R6=0)) and return literal 10 or `FFFF82E4 | 0x80`; both are guaranteed outside outer states 0–8;
- remaining paths return `FFFF8445 & 0xFD).

V23 closes the second class only as a field transformation:
- bit1 is always cleared before it is returned;
- every other bit, including bits 2–7, is preserved;
- `sub_312BC` can set bit0 or bit1 but does not mask/initialize the upper bits.

It is therefore **not proven** that `FFFF8445 & 0xFD` is constrained to 0–8. The lower result bit may carry the equality/mismatch flag from `sub_312BC`, while upper bits depend on the still-unresolved initialization/other indirect write path.

Do not label the child return as a clean Boolean flag. Do not promote it to a valid outer state until the FFFF8445 upper-bit initialization/whole-byte provenance is established.

## Important ROM/RAM address distinction

`off_390C8` contains literal pointer `0x00008445`. The load at `0x38F9C` reads the ROM byte at that address. It does not access `0xFFFF8445`. The listing's ROM data at address `0x8445` is a static byte value; sharing the low address suffix does not make it the runtime GBR-relative field.

This avoids conflating:
- ROM address `0x8445`, a static threshold byte used by `sub_38F62`; and
- runtime RAM address `FFFF8445`, the +1 byte in the `FFFF8440` structure used by `sub_30DAC` / `sub_312BC`.

## Exact listing anchors

- `sub_312BC` caller chain: `0x31272–0x31288`.
- Producer entry gates: `0x312BC–0x312D4`.
- Sum accumulation and compare: `0x312D6–0x3132E`.
- Result bit selection and E5 write: `0x31330–0x3133E`.
- Selector-`0x37` E5 read and branch: `0x30DB6–0x30DC4`.
- Selector-`0x37` E5 bit0/bit1 clearing and final return: `0x30E1E–0x30E22`, `0x30E3A–0x30E3E`.
- ROM constant pointer and read: `off_390C8@0x390C8`, `0x38F98–0x38F9E`.
- Separate FFFF8444-relative arithmetic helper: `sub_3F478@0x3F478`.

**Disposition:** the direct FFFF8445 producer is now identified: `sub_312BC` sets exactly one of bits 0/1 after a checksum-like comparison and preserves upper bits; `sub_30DAC` clears selected low bits and preserves the rest. The runtime upper-bit source/initialization is still open. The ROM byte at `0x8445` is a separate constant. RECORD_ONLY; full flash chain NO-GO.


## V24 superseding correction — 2027-01-02

V23's direct symbol/GBR-relative inventory missed a whole-byte writer using a loaded base pointer and indexed store. `sub_31070@0x31130` writes R11 to `FFFF8445` through base R6=`FFFF8444`, then writes the same R11 byte to `FFFF8444`. The caller sets R11=0 at `0x3110E`; `sub_5CF44` preserves/restores R11 (restore in the RTS delay slot at `0x5D0D2)), so both writes are zero. Its two guarded call sites in `sub_30B2C` are `0x30BFA` and `0x30CCE`.

See V24, `EL19A_PATH_B_FFFF8445_FULL_BYTE_RESET_AND_CONDITIONAL_STATE_BOUND_V24_2027-01-02.md`, for the corrected writer inventory and the conditional E5-derived return bound. The V23 statement that runtime upper-bit initialization remained wholly unresolved is superseded for executions that pass through this reset path; it remains unproven that this reset precedes every selector-0x37 transaction.
