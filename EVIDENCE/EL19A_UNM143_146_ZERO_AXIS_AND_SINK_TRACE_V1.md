# EL19A UNM_143 / UNM_146 — paired zero 8-point lookups clear a stored state flag and signed-difference input V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** two separate 8×1 UBYTE zero vectors share an explicit raw axis and query. UNM_143 persists a zero flag; UNM_146 stores a zero UWORD used in a signed-difference calculation. Physical meaning unresolved.

## Target objects and common axis

- UNM_143: `0x0F276–0x0F27D`, 8×1 UBYTE, EL19A `00 × 8`; EL13A `0E 0D 0C 0A 0A 09 08 08`.
- UNM_146: `0x0F326–0x0F32D`, 8×1 UBYTE, EL19A `00 × 8`; EL13A `00 00 00 00 09 15 24 37`.

The pinned LST data blocks verify:
- UNM_143 at `dword_F254+0x22 = 0x0F276` is eight zero bytes.
- UNM_146 at `dword_F310+0x16 = 0x0F326` is eight zero bytes.

Both calls use the same explicit raw UBYTE axis pointer `0x0E2C1 = dword_E294+0x2D`. Its eight values are:
`3C 44 4C 54 5C 64 6C 74` (hex), strictly increasing.

## Query and helper contract

Both queries are direct UBYTE reads from `FFFF859C+0x0C = FFFF85A8`:
- UNM_143 query read at `0x40B5E`;
- UNM_146 query read at `0x40B84`.

The helper is `sub_22EFC`, which uses `sub_233CC` to search the raw UBYTE axis and `sub_231C8` to interpolate adjacent UBYTE table values. Since both table vectors are all zero, the helper returns exactly zero for any query handled by the helper.

**Reader-PC correction:** inventory references `0x40B4A` and `0x40C80` are not helper call PCs:
- UNM_143 table pointer `0x0F276` is loaded at `0x40B4A`; actual helper call is `0x40B60`.
- UNM_146 table pointer `0x0F326` is loaded at `0x40B78`; actual helper call is `0x40B88`.
Both axis pointers are loaded from `off_40C78` at `0x40B4E` / `0x40B7C`.

## UNM_143 result and first consumer

The zero result is copied to:
- UBYTE `FFFF1054+0x563 = FFFF15B7` at `0x40B6A`;
- UBYTE `FFFF1F9A+0xBC = FFFF2056` at `0x40B72`.

The first consumer found for `FFFF2056` is at `0x40BE0`, in the later `r14.bit4=0` branch. The routine tests the stored byte at `0x40BE2`:
- nonzero branches to `loc_40BF6`;
- zero falls through, clears bit 4 of the state byte `FFFF1D99+0x47` at `0x40BEE), and writes UWORD zero to `FFFF1054+0x5D2 = FFFF1626` at `0x40BF4`.

Thus UNM_143's persisted zero flag causes the bit4-clear branch to clear that state bit and initialize the second sink to zero. The other duplicate destination `FFFF15B7` has no further direct read found in the pinned listing.

The first `FFFF2056` consumer is not on the same invocation path that sets bit4 at `0x40B7A–0x40B82`; it is a later/alternate state path.

## UNM_146 result and first consumer

The second lookup result is zero-extended, shifted left one, and stored as UWORD at `FFFF1054+0x5D2 = FFFF1626` at `0x40B94`.

The first consumer is at `0x40BFA–0x40C02`: it reads UWORD `FFFF1626` and subtracts it from UWORD `FFFF147C`, clamps to signed 16-bit range, and stores at `FFFF1054+0x426 = FFFF147A` at `0x40C16`.

On the path where UNM_121 has already set `FFFF147C=0` (FND-000051) and this UNM_146 call stores `FFFF1626=0`, the final `FFFF147A` result is exactly zero. If the lookup path is bypassed before either initialization, prior RAM state may survive; do not generalize the zero result to every invocation.

## Branch relationship to UNM_122

UNM_122's zero curve produces signed `FFFF101E=-128` (FND-000053). The `cmp/pl` at `0x40B3A` is therefore false, allowing execution to reach the next gate. If `r14.bit4` is clear, the routine executes UNM_143 and then UNM_146; if bit4 is already set, it branches around these lookups.

## Conclusion and disposition

UNM_143 and UNM_146 are separate zero 8×1 UBYTE vectors sharing raw axis `0x0E2C1–0x0E2C8` and query `U8[FFFF85A8]`. Both return zero. UNM_143 persists a false flag at `FFFF2056` which later clears a state bit and zeroes `FFFF1626`; UNM_146 independently writes zero to `FFFF1626`, which feeds the signed difference stored at `FFFF147A`.

Keep both eight-byte storage objects separate and preserve the explicit raw axis. No physical units or function name are assigned. No V7 XML change is made.

**Confidence:** HIGH for payloads, axis, query, helper, result stores and first consumers; MEDIUM for invocation freshness and state chronology; LOW / unresolved for physical meaning.

**No-repeat boundary:** do not repeat the zero payloads, axis or helper contract. Reopen only if the state-bit producer/freshness or terminal meaning of `FFFF147A` is established.
