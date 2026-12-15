# EL19A FFFF196C query lineage — V5 consolidated producer trace

Date: 2026-12-05  
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V5 extends V4 by resolving the software producer for UDWORD FFFF1C64. It supersedes V4's statement that FFFF1C64's producer was unknown. Physical units and cross-interrupt freshness remain unresolved.

## 1. End-to-end chain to the trust-map query

1. `sub_25804` produces UDWORD FFFF1C64 from a timer/counter difference or invalid marker.
2. `loc_347C4` reads FFFF1C64 and ROM byte 0x8A0A, calculates a quotient (or uses IVE​​CT1), shifts the UWORD result right one, and writes UWORD FFFF85EA.
3. `sub_20DCE` copies 40 bytes from FFFF85C4 to FFFF859C; source UWORD FFFF85EA at +0x26 is copied to destination UWORD FFFF85C2 at +0x26.
4. `sub_3964C` reads UWORD FFFF85C2, floors it to 0x20, and stores UWORD FFFF196C.
5. Trust-map reader `sub_230E8` consumes UWORD FFFF196C as its R7/Y query; its Y-axis helper applies the proven UBYTE ×16 query-coordinate multiplier.

FFFF196C also has a separate default UWORD 0x20 write at 0x29048 in `sub_28C36`. All query words remain raw UWORD values; no physical unit is promoted.

## 2. FFFF1C64 producer: sub_25804

The exact instruction sequence at 0x25804–0x25844:

- 0x25804 loads R1 = FFFF8654 (previous UDWORD sample).
- 0x25806 loads base FFFF1E63; 0x25808 reads UBYTE FFFF1E64; 0x2580A tests bit 0; 0x2580C branches to return when bit 0 is set. Thus **FFFF1E64.bit0 set suppresses this update**; bit clear proceeds.
- 0x2580E loads base FFFF20B8; 0x25810 reads UBYTE FFFF20C4.
- If FFFF20C4 is nonzero, R2 is set to 0xFFFFFFFF and stored at 0x2581E through base FFFF1990 + offset 0x2D4 = **FFFF1C64**.
- If FFFF20C4 is zero:
  - 0x25820 loads base FFFF1054; 0x25824 reads UDWORD at +0x48C = **FFFF14E0** (current sample).
  - 0x25826 reads previous UDWORD at R1 = **FFFF8654**.
  - 0x25828–0x2582E subtract previous from current. The delay-slot subtraction at 0x2582C executes on both paths; if current < previous, 0x2582E adds -1 to account for the borrow/underflow path.
  - 0x25830, 0x25834 and 0x25838 shift right by 2, 2 and 1 respectively: net unsigned right shift by 5.
  - 0x2583A stores the resulting UDWORD at FFFF1990+0x2D4 = **FFFF1C64**.
- Both the invalid-marker and calculated paths converge at 0x2583C. 0x25840 reloads current UDWORD FFFF14E0; the RTS delay slot at 0x25844 writes it to [R1] = **FFFF8654**. Therefore the previous-sample field is refreshed after either non-early-return path.
- The early return when FFFF1E64.bit0 is set bypasses both FFFF1C64 write and FFFF8654 refresh.

Supported machine expression for the calculated path:
```
if U8[FFFF1E64] & 0x01:
    no update to FFFF1C64 or FFFF8654
else:
    current = U32[FFFF1054 + 0x48C]  # FFFF14E0
    previous = U32[FFFF8654]
    if U8[FFFF20C4] != 0:
        U32[FFFF1C64] = 0xFFFFFFFF
    else:
        d = (current - previous) mod 2^32
        if current < previous:
            d = (d - 1) mod 2^32
        U32[FFFF1C64] = d >> 5
    U32[FFFF8654] = current
```

## 3. Invocation path

`sub_2088C` is called from:
- `INT_ATU02_ICI0A` at 0x268E0;
- `INT_ATU12_IMI1AE` at 0x276A8.

Within `sub_2088C`, `sub_257AC` is called at 0x208A6 and `sub_25804` at 0x208AC. The nine-entry callback table at 0x21A64 is dispatched only after both routines. Thus the FFFF1C64 update is performed before the later callback group in the same `sub_2088C` entry, if its FFFF1E64 and FFFF20C4 gates permit. The exact interrupt cadence and physical source of FFFF14E0 are not assigned.

The companion `sub_257AC` uses the same current sample FFFF14E0 but a distinct previous-sample field FFFF8650 and writes a separate timer-delta result FFFF85E4. Do not conflate FFFF8650/FFFF85E4 with FFFF8654/FFFF1C64.

## 4. Producer-to-query calculation at loc_347C4

`loc_347C4` is callback-table entry 2 in `off_21858` and runs in the separate `INT_ATU31_IMI3A → sub_209A6` callback group under the previously documented status gates.

At 0x347D4–0x347D6 it tests FFFF99E9.bit3:
- bit 3 set: branch to 0x347EE and use IVE​​CT1 = 0x044E;
- bit 3 clear: read UDWORD FFFF1C64 and UBYTE[ROM 0x8A0A], multiply into 32-bit MACL, then call `sub_21BE4` with R1 = 0x00B71B00 and R0 = MACL product. The helper performs unsigned R1/R0 division. Its zero-divisor branch also returns IVE​​CT1 (0x044E).
- The intermediate UWORD is written to FFFF1C60 at 0x347F4, then zero-extended, shifted right one, and stored to UWORD FFFF85EA at 0x347FE.

Thus the calculated path is:
```
p = low32(U32[FFFF1C64] * U8[ROM 0x8A0A])
intermediate = sub_21BE4(0x00B71B00, p)  # unsigned R1/R0; zero divisor -> 0x044E
U16[FFFF85EA] = U16(intermediate) >> 1
```
The explicit bit-set fallback also uses 0x044E before the same right shift. ROM byte 0x8A0A and constant 0x00B71B00 are arithmetic inputs only; no calibration/sensor/physical meaning is established.

## 5. Snapshot and downstream query

In `sub_20DCE`, 0x20F08 calls `sub_21FFC` with source FFFF85C4, destination FFFF859C and length 0x28 (40 bytes in delay slot 0x20F0A). The unrolled copy transfers ten longwords. It maps:
- source FFFF85C4+0x26 = FFFF85EA
- destination FFFF859C+0x26 = FFFF85C2

This snapshot runs in the separate INT_TRAPA62 wait/service path. It is not synchronized statically with the INT_ATU02/INT_ATU12 producer or INT_ATU31 callback. Therefore FFFF85C2 may represent the most recently copied FFFF85EA, not necessarily the latest value from the other interrupt context.

The `sub_3964C` callback reads UWORD FFFF85C2, applies a lower floor of 0x20, and stores FFFF196C at 0x39678. The earlier default write at 0x29048 remains a separate initialization path.

## 6. Writer/census boundaries

- The two explicit FFFF1C64 writes are at 0x2581E (invalid marker) and 0x2583A (calculated result). Both are indexed stores using base FFFF1990 and index 0x2D4. WO65118 classifies them as `index_not_provable`; manual instruction tracing resolves both effective addresses.
- The same fixed-offset routine refreshes FFFF8654 at 0x25844; it reads FFFF8654 at 0x25826. No independent producer/initialization of FFFF8654 is established here.
- FFFF14E0 is read as UDWORD at 0x25824 from FFFF1054+0x48C. Its upstream producer/clock is not established here.
- The pinned LST has one code read reference to FFFF1C64 (0x347DA) and the two indexed stores above. Dynamic aliases, block-copy paths and peripheral/DMA/external writes remain outside a complete global census.
- No physical timer frequency, elapsed-time unit, RPM, speed or sensor identity is assigned to FFFF1C64, FFFF85EA, FFFF85C2 or FFFF196C.

## 7. v7 integration constraints

- Treat FFFF196C as raw UWORD with 0x20 default/floor. Its immediate producer chain is established through FFFF85C2 → snapshot FFFF85EA → loc_347C4 → FFFF1C64 → sub_25804.
- Preserve the reader-specific helper multiplier; do not convert to RPM/load/temperature.
- Keep map × dimension × reader × exact query operand joins.
- Mandatory successor-only affected views remain 0x0A0E2 Y; 0x0AFF2 X/Y; 0x0B012 Y; 0x0B112 Y; 0x0B212 Y.
- 0x0ADF2 remains unchanged with static raw axes.
- No v6 or production XML changes.
