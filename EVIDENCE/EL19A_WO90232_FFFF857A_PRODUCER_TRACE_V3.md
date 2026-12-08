# WO90232 — FFFF857A Query Producer Trace V3

**Date:** 2026-12-08  
**Work order:** WO90232 — IN_PROGRESS  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Copy direction correction

The earlier unresolved producer search identified a 0x60-byte block copy with:
- R2 = FFFF8534 (source)
- R1 = FFFF84D4 (destination)
- R0 = 0x60 byte length

copy_longwords_by_size branches to loc_21FDC for lengths >=0x40. There it initializes the end pointer from R2, executes mov.l @r2+,r0, and writes each value to @r1 / @(4,r1), advancing the destination. Therefore this copy direction is FFFF8534 -> FFFF84D4. The byte FFFF851A (= FFFF84D4+0x46) is a copied destination image, not the writer/source of FFFF857A. This supersedes the preliminary source-direction assumption.

## 2. Exact writer of FFFF857A

The byte writer is in sub_3723C (entry 0x3723C), with GBR explicitly set to FFFF8534 at 0x37246–0x37248:
- Reads previous U8[GBR+0x46] = U8 FFFF857A at 0x3724C, saves it on stack at 0x37254.
- Computes a bounded U16 intermediate from U16[FFFF1860] and U16[GBR+0x12] = U16 FFFF8546:
  U32 product = U16(FFFF1860) * U16(FFFF8546); first scaled term is product >> 9 (0x3725E–0x37264).
- If the first term has not saturated, adds a second product involving U16[FFFF1054+0x68] and the same U16 FFFF8546, scaled by a further right shift (0x3726E–0x37280). The combined intermediate is capped to U16 maximum at 0x37282–0x37286.
- Branches at 0x37288–0x372A4 around threshold 0x3C00:
  - For value >= 0x3C00, passes ROM pointer 0x10A84 and query (value - 0x3C00).
  - For value < 0x3C00, passes ROM pointer 0x10AA4 (= 0x10A84+0x20) and query (value << 2).
- Calls sub_22E7C at 0x372A8. This helper returns a fallback UWORD from table+0x1E when the query is >=0xF000; otherwise it enters the table-address/index path and calls interpolation helper sub_231C8.
- Takes the high byte of the returned UWORD at 0x372B0 and writes it to U8[GBR+0x46] = FFFF857A at 0x372B2.
- Computes new byte minus previous byte and stores the signed UWORD difference at U16[GBR+0x14] = FFFF8548 at 0x372BA.

Thus FFFF857A is a branch-selected, curve-shaped internal byte state with an explicit previous-value/change companion at FFFF8548. It is not a direct PID, raw RPM value or unscaled physical coordinate.

## 3. Upstream state construction and selector

The enclosing update sequence at loc_3719C calls four routines in order:
1. sub_371B2 at 0x3719E.
2. sub_371DC at 0x371A2.
3. sub_3720E at 0x371A6.
4. sub_3723C at 0x371AA.
It then continues at loc_372CA.

sub_371B2:
- Reads U8 ROM[0x8F67].
- Reads U16[FFFF85C4+0x16] = U16 FFFF85DA (the established RPM snapshot).
- Multiplies these and caps the result to U16, storing it at U16 FFFF1860 (0x371B4–0x371D6).

sub_371DC:
- Reads U16 FFFF1860.
- If nonzero, calls sub_21BE4 with the fixed dword parameter 0x00DC1D00 and stores the returned bounded U16 at U16[FFFF8534+0x26] = FFFF855A.
- If zero, stores the invalid sentinel.
This is a separate RPM-scaled intermediate; it is not the FFFF857A query itself.

sub_3720E then conditionally overwrites U16 FFFF1860:
- Reads U8[FFFF3616+6], tests bit 1.
- Reads ROM byte 0x8CC4, tests bit 6.
- Depending on the two gates, selects either U16[FFFF9916+0x28] (= U16 FFFF993E) or U16 ROM[0x9362], and writes it to U16 FFFF1860 at the RTS delay slot 0x3723A.
Therefore sub_3723C's query-generation formula consumes the post-selector FFFF1860 value. It is not valid to label FFFF857A as directly proportional to RPM based only on sub_371B2; the later branch can replace that initial RPM-derived intermediate.

The static routine-pointer table at ROM 0x217E8 contains the address loc_3719C. This establishes that the update sequence is registered in a table-driven execution list, but the scheduler's cadence/conditions were not traced here.

## 4. Updated axis-query disposition for the maps

The callsites at 0x37BF8 (0x0A342) and 0x29194 / 0x37CD0 (0x0A552) pass U8[FFFF8534+0x46] = FFFF857A as their second/column-axis query.

Newly supported lineage:
U16 FFFF85DA (RPM snapshot) × ROM[0x8F67] -> U16 FFFF1860 -> sub_21BE4/0x00DC1D00 -> U16 FFFF855A; then branch selects U16 FFFF993E or ROM U16[0x9362] into FFFF1860; FFFF1860/FFFF8546/optional FFFF1054+0x68 -> selected interpolation table 0x10A84 or 0x10AA4 -> sub_22E7C/sub_231C8 -> high byte FFFF857A; delta -> FFFF8548.

**What is now known:** the producer is target code, the output is a stateful filtered/curve-shaped byte, two curve regions are branch-selected, and the output has a change/delta companion.

**What is not known:** engineering domain of FFFF8546, FFFF1054+0x68, FFFF993E, ROM[0x9362], or the 0x10A84/0x10AA4 curve values; whether the byte is airflow, pressure, load, temperature, throttle or another controller state. The RPM snapshot is one upstream seed only and is not enough to name the query physical unit.

Keep the X axes for 0x0A342 and 0x0A552 raw/provisional. Do not relabel them RPM or Load and do not transplant donor axes. WO90232 remains IN_PROGRESS.

## 5. Evidence boundary

Instruction blocks read from the pinned target listing:
- 0x3719C–0x3723A: ordered producer/selector sequence.
- 0x3723C–0x372BA: previous value, arithmetic, curve selection, table lookup, FFFF857A store and delta store.
- 0x21F3C–0x21FF8: 0x60-byte source-to-destination copy direction.
- 0x22E7C–0x22E8C and 0x234EC–0x2353C: high-query sentinel and table interpolation helper.
- Static routine pointer at 0x217E8 references loc_3719C.
No XML, ROM, LST, or calibration values were modified. This is a bounded producer trace, not global source/consumer closure.
