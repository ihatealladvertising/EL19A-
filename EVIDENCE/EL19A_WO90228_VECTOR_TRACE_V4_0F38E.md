# WO90228 Vector Trace V4 — 0x0F38E target reader and state path

**Date:** 2026-12-06  
**Work order:** WO90228 — remains `IN_PROGRESS`  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target ROM SHA-256 (project-pinned):** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Object and callsite

- Root: `0x0F38E`, 16-point UBYTE data vector.
- Bytes visible in the pinned listing at `0x0F38E`: `7D 7C 76 6E 66 60 5A 53 4D 46 40 3A 33 2D 26 20`.
- Function: `calculate_and_update_1C01`, entry `0x599F0`.
- Caller loads R4=`0x0F38E` at `0x59A36`, R13=`sub_22E10` at `0x59A38`, and calls it at `0x59A3A`.

## Query source and transform

1. R11 is set to `FFFF1CA8` at `0x59A04`.
2. UBYTE[`FFFF1CA8+0x29`] is loaded at `0x59A08` (absolute address `FFFF1CD1`).
3. UBYTE[`FFFF1CA8+0x3A`] is loaded at `0x59A0C` (absolute address `FFFF1CE2`).
4. The routine subtracts the second byte from the first at `0x59A0E`, sign-extends, and floors negative differences to zero at `0x59A12–0x59A18`.
5. The nonnegative byte difference is multiplied by four at `0x59A22`. If that value exceeds `0xFF`, query R5 is saturated to `0xFF`; otherwise the difference is shifted left by two into R5 at `0x59A30–0x59A34`.
6. The helper `sub_22E10` rejects query bytes `>=0xF0`; therefore the table is queried only when the computed value is in its accepted range. No physical unit or named sensor meaning is proven for either source byte.

## Result and downstream transforms

- Lookup return byte R0 is copied to R2 at `0x59A3E`, zero-extended at `0x59A42`, and stored at `FFFF1990+0x27D = FFFF1C0D` at `0x59A44`.
- The result is multiplied by UBYTE[`FFFF1990+0x2F = FFFF19BF`] at `0x59A46–0x59A4A`, then passed through `sub_223FC` at `0x59A4E`. That helper performs six arithmetic right shifts; the bounded output is capped at `0x80` and stored at `FFFF1990+0x28D = FFFF1C1D` at `0x59A66`.
- The derived signed/doubled offset is then used as the query for a second 16-point UBYTE lookup at `0x59A82`, with table base `0x0F092`. Its output is stored at `FFFF1990+0x28E = FFFF1C1E` at `0x59A8E`.
- The routine compares the second lookup result and related intermediates against the existing state at `FFFF1D99+0x6D = FFFF1E06`, updating bit `0x02` at `0x59ABC–0x59AC0`.
- A further comparison/selection path stores a value at `FFFF1990+0x41 = FFFF19D1` and sets or clears bit `0x00` in `FFFF1D80+1 = FFFF1D81` at `0x59B18–0x59B44`.

## Disposition

The 0x0F38E reader, its two-byte-difference query producer, table call, result RAM, fixed-point scaling and first consequential state-flag updates are target-listing proven. The sources remain anonymous state bytes; this is not a demonstrated RPM- or VSS-indexed surface. The function name in the listing and the flag/state effects do not establish a physical actuator or limiter role.

**Disposition:** target reader chain recorded; physical input domains and terminal function remain unresolved. No XML or scaling change.


## Downstream state consumer

The xref register shows `FFFF1E06` is read again by `sub_672C4` at `0x672D6`. This routine loads it into R12, then applies two threshold comparisons:

- It compares UBYTE `FFFF84B4+6 = FFFF84BA` against ROM byte `0x8EEE`, using that result to set/clear bit 0 of `FFFF1D7C+0xA5 = FFFF1E21`.
- It compares UBYTE `FFFF9860+0x8F = FFFF98EF` against ROM byte `0x8CF5`, with `FFFF1E16.bit1` affecting the comparison, and sets/clears bit 1 of `FFFF1D7C+0x9A = FFFF1E16`.
- It then conditionally sets/clears bit 2 in the saved `FFFF1E06` state byte at `0x67332`. That bit is tested again at `0x67342` and participates in a gate for a bounded calculation based on U16 `FFFF859C+0x10 = FFFF85AC`, capped at `0x700`, through helper `sub_22E60` and ROM data at `0x1108A`. The result or fallback cap is stored at `FFFF2150+0xA5A = FFFF2BAA` at `0x6737C`.

This is a proven downstream state/threshold consumer of the `0x0F38E`-derived bit in `FFFF1E06`. The additional query/source and threshold names are not assigned physical meaning here; the final `FFFF2BAA` value is not proven to be an actuator command.

The other status byte `FFFF1D81` is read at many callsites (21 rows in the published static xref), with different routines testing or modifying different bits. The byte is therefore shared state; no single meaning for the full byte or the bit written by this function is inferred from the aggregate xref alone.
