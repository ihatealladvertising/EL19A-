# EL19A FFFFB4A8 / FFFFB374 timing input and FFFF9B22 producer resolution — 2026-12-27

**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB, big-endian  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** RECORD_ONLY. Static target trace. No ROM, A2L, XML/XDF, calibration values, axes/scalings, tools, or work-order lifecycle changed.

## 1. Result

The competing `FFFFB4A8[0]` writers are now separated by their caller and exact callback order. The serial response builder writes a duplicated-byte UWORD from request `0x1FAC`; the per-cycle timing callback `loc_467CE` separately writes a signed correction byte through `sub_43CA0`. However, a later callback `loc_2B31E` can conditionally invoke `sub_BE352 → sub_2391A → sub_23B50`, writing the serial UWORD after the correction callback. The final byte copied to `FFFFB374` is therefore conditional on whether that later serial-refresh path is enabled and reaches `sub_23B50`.

`FFFFB374` is not a raw physical sensor sample. It is a copied staging block; its byte zero is consumed as a signed additive timing-state correction term that feeds `FFFF1992` and the Timer11 scheduling path. The code establishes an internal signed count, but not degrees, milliseconds, or another physical engineering unit.

`FFFF9B22` is a separate optional signed correction operand. Its consumer clamps it to [-10, 0]. The producer audit finds initialization and clear/sentinel writers plus a conditional message-parser writer. In the parser's mode-1 / selector-3 path, the byte written is `0xC0`, obtained as the low byte of a lookup-derived pointer to `FFFF9BC0`; the consumer interprets it as -64 and clamps it to -10. This is not a direct sensor conversion and does not establish a physical unit.

## 2. Resolve the two FFFFB4A8 writers

### 2.1 Serial response/UWORD staging writer

`sub_23B50`, reached through `sub_2391A`, builds five UWORDs in the `FFFFB4A0` block from serial response bytes. The fifth UWORD at `FFFFB4A8` duplicates the byte associated with request `0x1FAC`: response byte `V` becomes `0xVVVV`. This is a serial response/staging representation, not intrinsically a signed correction value. The routine has two callers: `sub_238A4`, reached from `INT_TRAPA62` through `sub_24C70` before the callback loop; and `sub_BE352`, which is conditionally called by the later 122-callback entry `loc_2B31E` (callback 79). The call at `0xBF044` is inside `sub_BE352`, not a third independent caller.

The explicit `INT_TRAPA62` entry calls `sub_24C70` (which reaches the serial-population route) before it enters `sub_20DCE`. That pre-loop value is later replaced by callback 73 unless the separate, in-loop callback-79 route refreshes it after callback 73. The two statically identified callers of `sub_2391A` are `sub_238A4` (pre-loop setup) and `sub_BE352` (callback 79); no additional asynchronous caller is required to explain the competing last-writer behavior.

### 2.2 Per-cycle correction writer

The 122-entry callback list contains `loc_467CE`, which calls `sub_43CA0` at `0x467D4–0x467D8`. `sub_43CA0` directly writes byte zero of `FFFFB4A8`:

- `0x43D1E`: stores the selected correction byte.
- `0x43D38`: stores zero on the alternate path.

The source selection is controlled by the state bits in `FFFF3628`. The routine selects among the signed/clamped `FFFF9BD8[0]` input, the `FFFF2150+0x91` input, the piecewise `FFFF8506` input, or a zero path. Those source operands' physical identities remain unresolved; the output of this routine is nevertheless demonstrably a correction byte, not a duplicated serial UWORD.

### 2.3 Writer precedence at the timing snapshot

After the callback dispatch, `sub_20DCE` executes the copy setup:

- `0x2124E`: length `0x5C`.
- `0x21250`: source `FFFFB4A8`.
- `0x21252`: destination `FFFFB374`.
- `0x21254`: calls the copy helper.

The order matters, but the last writer is not always `sub_43CA0`. The 122-entry table begins at `off_2187C = 0x2187C`, with four-byte pointers in ascending order. Its entry at `0x2199C` is `loc_467CE`, at zero-based index 72 (callback 73); this calls `sub_43CA0`. Its later entry at `0x219B4` is `loc_2B31E`, at zero-based index 78 (callback 79); this can call `sub_BE352`, which may call `sub_2391A` and then `sub_23B50`. When the later path reaches `sub_23B50`, its word store to `FFFFB4A8` occurs after `sub_43CA0` and is therefore the last writer before the snapshot. If the later path is gated off or the serial routine does not reach `sub_23B50`, the `sub_43CA0` byte remains. The earlier `INT_TRAPA62 → sub_24C70 → sub_238A4 → sub_2391A` serial population occurs before the callback loop and is overwritten by callback 73 unless callback 79 refreshes it again.

**Scheduling boundary:** the later serial writer is not an unexplained asynchronous interleave: its second caller `sub_BE352` is reached from callback 79 (`loc_2B31E`), after callback 73 (`loc_467CE`). The normal callback ordering itself explains the competing last-writer outcome. No live execution trace has yet captured which gates are set on the user's ECU or how often the late serial refresh succeeds.



### 2.4 Conditions for the later serial refresh

Callback 79's gate and the internal serial-refresh gate are now identified at the byte/bit level:

- At `0x2B342–0x2B348`, `loc_2B340` reads `FFFF34C1+0x7A = FFFF353B` and tests bit 3. **Bit 3 set skips `sub_BE352`; bit 3 clear permits the call.**
- `sub_2B268` explicitly clears this bit at `0x2B2E2–0x2B2EA`, after its `sub_BE2B8` work. The routine is called from the message/control path around `0x2B6CC` and from `sub_B84BA` around `0xB84C6`. This proves a clear writer and two call paths, but does not identify every possible set writer or the live cadence.
- Inside `sub_BE352`, at `0xBF03A–0xBF044`, the routine tests `FFFF2150+0x21 = FFFF2171`, bit 6. **Bit 6 set skips `sub_2391A`; bit 6 clear calls it.** After the call, `0xBF048–0xBF052` clears bit 6 in the same byte.
- Reaching `sub_2391A` is necessary but not alone sufficient for the serial UWORD store: its staged status/result checks must take the `sub_23AF0 → sub_23B50` route. When `sub_23B50` is reached, it writes the duplicated-byte request-`0x1FAC` UWORD to `FFFFB4A8` after callback 73's `sub_43CA0` store.

The resulting condition for serial last-writer precedence is therefore: callback 79's `FFFF353B.bit3` is clear; `sub_BE352` is entered; `FFFF2171.bit6` is clear at its internal test; and `sub_2391A`'s staged result reaches `sub_23B50`. Failure at any gate leaves the callback-73 correction as the current `FFFFB4A8[0]` value before the snapshot.

**Still open:** the complete producer/set-side census for `FFFF353B.bit3` and `FFFF2171.bit6`, their live values/cadence, and the serial-result condition in a real execution. This is a targeted producer/live-state question, not evidence for an asynchronous race.

## 3. Physical meaning of FFFFB374

The copy is exactly 0x5C bytes, spanning `FFFFB374–FFFFB3CF`. It is a snapshot of the `FFFFB4A8` staging structure, not a separately calculated sensor variable.

The timing consumer reads `FFFFB374[0]` as a signed byte in `sub_46E42` and adds it to the existing term based at `FFFF1054+0x34`. The `FFFF9BC0.bit2` gate controls the *additional* `FFFF9B22` term; it does not suppress the `FFFFB374[0]` addition. The resulting state is written through `FFFF1992` and enters the Timer11 scheduling path.

**Best-supported label:** `FFFFB374[0]` = *signed timing-state correction increment* (internal count).  
**Not established:** crank-angle degrees, milliseconds, timer ticks per unit, raw knock amplitude, knock count, or direct AN26 sensor data. The label applies to byte zero only; the remaining copied structure has not been assigned a single physical meaning.

## 4. FFFF9B22 producer and unit

### 4.1 Consumer contract

At `0x46E84–0x46E9E`, `sub_46E42` reads `U8[FFFF9B20+2]`, sign-extends it, replaces positive values with zero, floors values below -10 at -10, then adds the result to the timing-state term. This optional contribution is taken only when `FFFF9BC0.bit2` is clear.

The consumer contract is therefore a signed 8-bit correction code with an effective range of **[-10, 0]**. The clamp defines the effective arithmetic range, not a physical engineering unit.

### 4.2 Producers and update paths

| Path | Selector-3 effect at FFFF9B22 | Evidence / interpretation |
|---|---:|---|
| Initialization, `sub_2B18E`, `0x2B1DA–0x2B1EA` | `0xFF` | Fills `FFFF9B20–FFFF9B3F` with `0xFF`. As a signed byte, the default is -1, not zero. |
| Message command `0x30`, `sub_2D450`, `0x2D500–0x2D50A` | `0xFF` on the sentinel path | Writes to `FFFF9B1F + selector`; selector 3 therefore addresses `FFFF9B22`. The generic payload route excludes this low selector; the verified selector-3 write is the `0xFF` sentinel. |
| Message parser, entry around `0xB5DEC`, mode 1 | `0xC0` | Selector is read from `FFFF2F00+0x32E`. The routine indexes the lookup at `0x144E8), derives a pointer in the `FFFF9BC0` block, then stores the low byte of that pointer to `FFFF9B1F+selector`. |
| Message parser clear mode, `sub_B65C0`, called from the `0x11` branch at `0xB5FBA` | `0x00` | Clears `FFFF9B1F+selector`; selector 3 clears `FFFF9B22`. |

### 4.3 Selector-3 mode-1 value

For the mode-1 parser path:

1. The selector is loaded from `FFFF2F00+0x32E` and multiplied by two.
2. The table base `0x144E8` is adjusted by -2 before indexed access. Selector 3 therefore reads the UWORD at `0x144EC`, which is `0x0004` in the target listing.
3. The high byte of that UWORD is zero. The code adds that value to the RAM base `FFFF9BC0`, yielding pointer `FFFF9BC0`.
4. The write at `0xB602E` stores the low byte of that pointer to `FFFF9B1F + 3`, i.e. `FFFF9B22`. The stored byte is therefore `0xC0`.

The consumer sign-extends `0xC0` to -64 and clamps it to -10. This is a lookup-/pointer-derived internal code, not a sensor value expressed in a physical unit. The fact that it ultimately contributes to timing arithmetic does not make the source a knock sensor, temperature, voltage, or measured ignition angle.

### 4.4 Unit and semantic disposition

**Best-supported label:** `FFFF9B22` = *optional signed timing-correction code* (internal count; consumer range [-10, 0]).  
**Producer class:** initialization plus message-/selector-controlled correction configuration, including a table-derived pointer-low-byte write.  
**Not established:** degrees, milliseconds, volts, knock amplitude, knock count, physical sensor identity, or the external message's user-facing semantic name.

The two timing operands remain independent: `FFFFB374[0]` is added on both `FFFF9BC0.bit2` outcomes; `FFFF9B22` is an optional second term enabled only when that bit is clear.

## 5. Evidence boundary and next useful discriminator

The writer and consumer paths are statically resolved to a degree that supports neutral software labels. The remaining bounded work is the set-side producer census for `FFFF353B.bit3` and `FFFF2171.bit6`, followed by a live capture of those gate values and whether the serial-result path reaches `sub_23B50`. For `FFFF9B22`, a captured incoming message frame / selector / mode can verify whether the parser writes `0xC0`, `0xFF`, or zero. The static callback order already explains the competing `FFFFB4A8` last-writer outcomes; no asynchronous interleave is needed to explain them.

**RECORD_ONLY.** No calibration definition, ROM payload, physical pin assignment, or knock-control meaning is promoted by this checkpoint.
