# UNM_143 / UNM_146 — paired explicit-axis zero lookups in sub_40790

Date: 2026-12-05  
Target: Nissan EL19A / MR18DE / SH7058 / FID 8CMCKRN5  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Source WO: WO90043.

## 1. Objects and source bytes

Two separate 8×1 UBYTE vectors are read by `sub_40790`:

| Inventory | Data address | Target bytes | EL13A comparison |
|---|---:|---|---|
| UNM_143 | `0x0F276–0x0F27D` | `00 00 00 00 00 00 00 00` | `0E 0D 0C 0A 0A 09 08 08` |
| UNM_146 | `0x0F326–0x0F32D` | `00 00 00 00 00 00 00 00` | `00 00 00 00 09 15 24 37` |

The shared explicit axis is the 8×1 UBYTE vector at `0x0E2C1–0x0E2C8`:

`3C 44 4C 54 5C 64 6C 74`

It is stored within `dword_E294` at offset `+0x2D`. It is strictly increasing as raw bytes. No physical axis name or unit is established.

The adjacent-byte boundary matters because `sub_22EFC` can interpolate from data index 7 to index 8:
- UNM_143's adjacent bytes `0x0F27E–0x0F27F` are also `00 00`.
- UNM_146's adjacent bytes `0x0F32E–0x0F32F` are `8C 8C`; they are outside the 8-byte inventory object and must not be silently included in its declared extent.

## 2. Reader, pointer loads and actual helper calls

`sub_40790` is called from `sub_4110C` at PC `0x41116`.

UNM_143:
- Data pointer load: `0x40B4A` → `R4=0x0F276`.
- Axis pointer load: `0x40B4E` → `R5=0x0E2C1`.
- Query load: `0x40B5E` reads `U8[FFFF859C+0x0C]`.
- Actual helper call: `0x40B60` → `sub_22EFC`.

UNM_146:
- Data pointer load: `0x40B78` → `R4=0x0F326`.
- Axis pointer load: `0x40B7C` → `R5=0x0E2C1`.
- Query load: `0x40B84` reads the same `U8[FFFF859C+0x0C]`.
- Actual helper call: `0x40B88` → `sub_22EFC`.

Thus the shared query operand is raw UBYTE `U8[FFFF85A8]`. Its producer, physical domain and units remain unresolved.

The frozen inventory PCs `0x40B4A` and `0x40C80` are not helper calls: `0x40B4A` is the UNM_143 data-pointer load, and `0x40C80` is a literal-pool location for another pointer. The actual UNM_146 helper call is `0x40B88`.

## 3. Helper contract and output proof

`sub_22EFC` passes the raw UBYTE axis and query to `sub_233CC`, then uses `sub_231C8` to interpolate adjacent UBYTE data values. The axis search is a descending index scan over the eight raw breakpoints; the interpolation uses the high word of the product, without rounding. Exact/range-edge paths can retain the raw query as the fraction.

Both objects return zero throughout the UBYTE query domain:

- **UNM_143:** all eight declared data bytes and both adjacent bytes read by the endpoint path are zero. Every adjacent pair used by the helper is therefore zero.
- **UNM_146:** every in-object adjacent pair is zero. For the above-maximum endpoint, the helper can use `data[7]=0` and adjacent `data[8]=0x8C`; even at the largest UBYTE query, `0x8C × 0xFF = 35700 < 65536`, so the high-word interpolation contribution is still zero. The output remains zero. The extra byte does not enlarge the declared object.

No physical meaning is assigned to either vector or to the shared query.

## 4. Result sinks and consumers

UNM_143's UBYTE result is stored without further scaling:
- `0x40B6A`: `FFFF1054+0x563 = FFFF15B7`.
- `0x40B72`: `FFFF1F9A+0xBC = FFFF2056`.

The first statically observed read of `FFFF2056` in this routine is `0x40BE0`, conditional on `FFFF1DE0.bit4` being clear. If that byte is zero, the branch clears `FFFF1DE0.bit4` and writes zero to `FFFF1626` at `0x40BF4`. The calculation path that performs the two lookups sets `FFFF1DE0.bit4` at `0x40B82`, then reads it at `0x40BC6`; the set-bit path branches around the `0x40BE0` read. Therefore the `FFFF2056` read is a conditional persisted/alternate-path consumer, not a guaranteed same-invocation consumer. No direct read of the duplicate sink `FFFF15B7` was established in this pass.

UNM_146's result is zero-extended, doubled and stored as UWORD:
- `0x40B94`: `FFFF1054+0x5D2 = FFFF1626`.

Its first direct consumer is `0x40BFA`. The routine subtracts that UWORD from `U16[FFFF1054+0x428] = U16[FFFF147C]`, clamps to signed 16-bit range, and stores at `FFFF1054+0x426 = FFFF147A`. Because the UNM_146 result is zero, this lookup contributes zero to the subtraction. On the alternate bit4-clear path, `0x40BF2–0x40BF4` explicitly zeroes the same `FFFF1626` sink before the common subtraction.

## 5. Disposition and no-repeat boundary

Keep UNM_143 and UNM_146 as two distinct 8×1 UBYTE objects. They share an explicit raw axis and query operand, but have separate pointers, calls, result sinks and downstream paths. They are constant-zero/non-tunable candidates in this target; do not add physical labels, units, or XML entries.

**Established:** target extents and bytes; shared axis bytes; actual pointer-load and helper-call PCs; shared query RAM operand; helper mechanics; output values; result sinks; conditional state path and first direct consumer for UNM_146.

**Unresolved:** producer/domain of `FFFF85A8`; physical meaning of the axis and state bit; complete external consumer census for `FFFF15B7` and `FFFF2056`.

**No-repeat boundary:** do not repeat the payload, axis, helper attribution, query operand or sinks for UNM_143/146. Reopen only for the unresolved producer/consumer/semantic boundaries above. No XML change.
