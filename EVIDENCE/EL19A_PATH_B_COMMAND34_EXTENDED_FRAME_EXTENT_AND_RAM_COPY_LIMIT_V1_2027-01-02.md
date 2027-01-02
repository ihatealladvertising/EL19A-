# Path-B SCI1 command-0x34 extended-frame extent and RAM-copy loop limit — V1 (2027-01-02)

## Scope and disposition

This addendum reconciles the Path-B SCI1 byte receiver, the phase-zero State-5 selector-0x34 route, the segmented checksum, and the generic RAM-copy helper. It is a static listing analysis only. It does not establish an accepted live frame, a valid flash-kernel image, successful RAM stores, or execution of the flash primitive.

**Key result:** the phase-zero parser has a conditional 255-byte third-segment receive extent. With the command-0x34 five-byte destination/count descriptor, that leaves 250 fresh payload bytes in one frame, from `FFFF800A` through `FFFF8103`. That exactly matches the largest copy length for which the byte-indexed copy loop can terminate normally.

**Safety correction:** the copy helper does not cleanly reject a count above 250. Counts 251–255 make its 8-bit source index wrap while the 32-bit end index remains above 255; the loop's completion comparison then appears unreachable. Treat `250` as the largest *terminating* copy length, not as an enforced input-validation cap.

## 1. Phase-zero route and 255-byte third segment

### 1.1 Control-byte-derived segment length

In `sub_2B8FC` (Stage-16 listing PCs `0x2B8FC–0x2B9A2`), the phase-zero branch is selected when `U32[FFFF8220] == 0`. On the first relevant byte (`U8[FFFF8109] == 1`), the routine reads `U8[FFFF8000]`.

- If that first control byte is nonzero, the early branch writes `2` to `FFFF8105` and returns; it does not take the zero-control-byte length derivation.
- If it is zero, execution reaches the `loc_2B91E` path. The low six bits are therefore zero, `FFFF8108 = 0`, and the routine writes the phase/class length state through `FFFF8105`. The precise `FFFF8105` value follows the `FFFF82E0` flag branch; the zero value in `FFFF8108` is the relevant fact for the third segment.

For selector `0x34` in phase zero, the header-width logic in `sub_2B9A4` selects a one-byte header (`R6=1`). The routine calculates and stores:

```
U8[FFFF8107] = U8[FFFF8108] - R6  (byte-width arithmetic)
             = 0 - 1
             = 0xFF
```

This is an intentional/structural wrap candidate, not a signed negative length. The parser stores the result as a byte.

### 1.2 Receive loop extent

The phase/state-2 receive loop in `sub_2B9A4` writes each newly received byte at `FFFF8005 + U8[FFFF8109]`, increments the index, and compares the incremented byte index with `U8[FFFF8107]`. With the threshold `0xFF`, the loop can store indices `0x00..0xFE` (255 bytes) and exits when the next index reaches `0xFF`, before the index itself wraps.

Therefore the staged third-segment interval is:

- start: `FFFF8005`
- final fresh byte: `FFFF8103`
- length: `0xFF` = 255 bytes

The one-byte-header phase-zero selector-0x34 path is consistent with the corrected State-4 → State-3 → State-5 route in `CONTROL/WO90391.md`: phase zero can select State 5, and State-5 selector `0x34` dispatches to `sub_2C574`. This is static control-flow reachability; no live accepted frame or state transition was observed.

## 2. The 250-byte descriptor/payload fit

The `sub_2C574` caller invokes `sub_2BD74` with `R4=0` in the delay slot at `0x2C57E`. `sub_2BD74` consequently reads the four-byte big-endian destination pointer from `FFFF8005..FFFF8008`.

The command handler then reads the one-byte count at `FFFF8009` and calls `sub_2BDA6` with source offset `R5=5`. The source base is `FFFF8005`, so the first copied payload byte is `FFFF800A`.

| Third-segment offsets | Use | Bytes |
|---|---|---:|
| `0..3` (`FFFF8005..8008`) | Destination pointer | 4 |
| `4` (`FFFF8009`) | Copy count | 1 |
| `5..254` (`FFFF800A..8103`) | Fresh payload in the 255-byte case | 250 |
| **Total** | | **255** |

Thus a 255-byte third segment contains exactly the five-byte descriptor plus 250 fresh payload bytes. It ends at `FFFF8103`, immediately before the checksum byte/workspace at `FFFF8104`. The HCAN1 seven-byte mailbox refresh is a separate path and does not impose this SCI1 stream-parser extent.

## 3. Copy-loop upper boundary: termination, not input validation

At `sub_2BDA6` (Stage-16 listing PCs `0x2BDA6–0x2BDC6`):

1. `R5` is zero-extended as the source start offset; `R6` is zero-extended as the requested count.
2. `R1 = R5 + R6` is calculated in a general register.
3. The first `cmp/ge` / `bt/s` pair returns for the zero-count case; it is not a test that the end index is at most `0xFF`.
4. In the copy loop, the source index in `R6` is repeatedly zero-extended to a byte after increment. The loop exits only when this byte index compares greater than or equal to the non-wrapped `R1` end value.

For the caller's `R5=5`:

- Counts 1–250 give end values 6–255. The byte index can reach each end value, so the loop can terminate normally.
- Count 250 copies source offsets 5 through 254: exactly `FFFF800A..FFFF8103`.
- Counts 251–255 give end values 256–260. The loop index is reduced to an unsigned byte on each iteration and therefore cannot reach any of those end values. It wraps from 255 to 0 and the termination comparison appears unreachable.

No explicit upper-bound reject, no comparison against `FFFF8107` (the received third-segment length), and no destination-region allowlist appears in this helper or the traced `sub_2C574` call sequence. This yields two safety caveats:

- A count above 250 is not an ordinary clean rejection; the static loop appears capable of stalling the caller indefinitely.
- A count that exceeds the number of freshly received payload bytes could make the helper read old/unreceived tail bytes unless another, still-unidentified gate guarantees the descriptor count matches the actual received extent.

These are instruction-level risks, not a claim that malformed input has been observed or that the ECU is exploitable.

## 4. Additive checksum is not authorization

`sub_2BD18` checksums the three segments beginning at `FFFF8000`, `FFFF8003`, and `FFFF8005`, using lengths `FFFF8105`, `FFFF8106`, and `FFFF8107`; it compares the result with the byte at `FFFF8104`. This confirms the third-segment extent participates in the integrity calculation, including the 255-byte value. The algorithm is an additive segmented checksum, not a keyed authentication mechanism.

The checksum routine does not, by itself, prove that a command-0x34 transfer was admitted, that the pointer/count pair passed independent policy validation, or that the bytes are a valid SH7058 RAM flash kernel.

## 5. Implication for the RAM flash overlay

The static flash primitive at ROM `0x4B34` calls RAM entrypoints `FFFF1820` (Init) and `FFFF1810` (Erase/Program). Both lie within the previously identified `FFFF1800..FFFF1848` (72-byte) dual-use RAM overlay range.

A single correctly framed Path-B SCI1 command-0x34 copy has enough *payload capacity* to write that 72-byte span, should an appropriate destination and complete image be supplied. This closes the narrow question of whether the receive-buffer extent is inherently too small. It does **not** close any of the following:

- actual receipt/admission of such a frame;
- a real destination pointer targeting the flash overlay;
- existence, length, integrity, and validity of the intended RAM code image;
- whether the 72-byte overlay is the complete required image or whether code/data elsewhere is also needed;
- any successful RAM store;
- the custom `FFFF85FC` vector pointer and handler execution;
- a dynamic control-flow edge from that handler to ROM `0x4B34`;
- an actual flash operation.

The existing `NO-GO` disposition for treating the complete flash route as understood remains unchanged.

## 6. Required next static discriminator

Do not repeat the completed generic helper inventory or attempt to infer a protocol script. The remaining narrow software discriminator is to reconcile the command-0x34 descriptor count against the actual staged third-segment length on every caller path and determine whether a separate caller-side bound exists outside the currently traced `sub_2C574 → sub_2BD74 → sub_2BDA6` sequence. In parallel, identify the exact source and required extent of the RAM code image at `FFFF1810/FFFF1820`.

## Source anchors

- Pinned Stage-16 listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, `sub_2B8FC` (`0x2B8FC–0x2B9A2`); `sub_2B9A4` (`0x2B9A4–0x2BB6C`); `sub_2BD18` (`0x2BD18–0x2BD70`); `sub_2BD74` / `sub_2BDA6` (`0x2BD74–0x2BDC6`); `sub_2C574` (`0x2C574–0x2C5B2`).
- `CONTROL/WO90391.md`: corrected phase-zero State-4 → State-3 → State-5 branch, selector-0x34 dispatch, Path-B receive-buffer/copy calling convention, and flash handoff boundary.
- `EVIDENCE/EL19A_STATIC_FLASH_CHAIN_AND_TRANSPORT_SAFETY_RECONCILIATION_V1_2027-01-02.md`: separate Path-B SCI1, HCAN1 descriptor loader, custom TRAPA vector, and ROM flash primitive conclusions.

**Disposition:** static finding recorded; WO90391 remains OPEN/P1; complete flash chain remains NO-GO. No ECU request, live capture, J2534 action, pin/RAM/SFR probe, ROM/calibration modification, or programming operation was performed.
