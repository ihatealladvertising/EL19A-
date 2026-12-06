# EL19A UNM_116 — zero vector and gated two-threshold state update V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** target-read 8×1 UBYTE all-zero vector; helper output is identically zero; the zero result participates in a gated state-bit threshold update. No physical semantics promoted.

## Target object and reader

The frozen `INDEX/el19a_vs_el13a_unmapped_targets.tsv` row UNM_116 records:
- Address: `0x0E658–0x0E65F`
- Geometry: 8×1 UBYTE
- EL19A bytes: `00 00 00 00 00 00 00 00`
- EL13A comparison bytes: `1B 1B 1B 1B 1B 1B 1B 1B`
- Reader: `sub_5A48C`, helper call at `0x5A6CE` to `sub_22DF8`.

`sub_5A48C` is called at `0x5BF3A` from the shared caller sequence in the region around `sub_5BF04`; the call is after `sub_5A3BA` and before `sub_5AACA`. The table pointer is loaded directly into R4 from `off_5A900` = `0x0E658` at `0x5A6C8`.

## Query construction and helper contract

- GBR is set to `FFFF1D7C` at `0x5A4A0`.
- At `0x5A6A8–0x5A6C6`, the routine reads UBYTE `FFFF84C8+0x4E = FFFF8516`, multiplies it by `0xCCCD`, shifts the product right 15 bits, and caps the resulting UBYTE query at `0xFF`.
- The exact query is therefore `q = min(255, floor(U8[FFFF8516] × 0xCCCD / 0x8000))`. This is an arithmetic query-coordinate transform (approximately ×1.6), not a physical-unit conversion.
- At `0x5A6C8–0x5A6CE`, R4 is the data pointer `0x0E658`, R5 is the UBYTE query, and R2 is `sub_22DF8`. The JSR delay slot at `0x5A6D0` zero-extends R5 after the helper returns; it does not create the query.
- `sub_22DF8` uses an implicit eight-point UBYTE grid `0,32,64,96,128,160,192,224`. For queries below 224 it performs byte interpolation between adjacent entries; for queries at or above 224 it returns entry 7. Since all eight data entries at `0x0E658–0x0E65F` are zero, the helper result is exactly zero for every UBYTE query, including the endpoint branch.

The UBYTE result is copied from R0 to R2 at `0x5A6D2` and stored at `FFFF1054+0x137 = FFFF118B` at `0x5A6D8`.

## First consumer and state transition

The first consumer is later in the same `sub_5A48C` routine:
- At `0x5A76C–0x5A770`, the code tests bit 7 of ROM option byte `0x87C8`; the threshold/state update path is taken when that bit is clear. If bit 7 is set, control branches to the alternate path at `loc_5A81A`.
- On the enabled path, `0x5A7A6–0x5A7B0` loads UBYTE `FFFF8531` into R4 and the just-stored UBYTE `FFFF118B` into R6; R5 is the zero-extended result.
- At `0x5A7B2–0x5A7BE`, the prior state is read from `FFFF1D7C.bit5`. R7 becomes 1 when the prior bit was set and 0 when it was clear; R6 is set to 2.
- `sub_224C6` at `0x224C6` computes a boolean comparison: if R7 is zero, it compares `R4−R6` against R5; if R7 is nonzero, it compares R4 directly against R5. With this vector's R5=0, the predicate is:
  - prior `FFFF1D7C.bit5=1`: `U8[FFFF8531] > 0`;
  - prior `FFFF1D7C.bit5=0`: `U8[FFFF8531] > 2`.
- The return boolean is staged on the stack at `0x5A7C2`; `0x5A7CA–0x5A7D8` sets or clears `FFFF1D7C.bit5` to that predicate result.

Thus the zero table does **not** simply mean that its entire reader path is a no-op. It supplies a constant-zero comparison operand and the caller implements a two-threshold state transition (threshold 0 when the prior bit is set; threshold 2 when it is clear). This is hysteresis-like state logic; no physical sensor, actuator or named engine-control function is established.

## Unresolved boundaries

- Producers and operating domains of `FFFF8516` and `FFFF8531` are unresolved. The inspected LST contains their RAM declarations; this does not exclude indirect or base-pointer writers.
- The purpose of `FFFF1D7C.bit5` is unresolved. Do not assign a physical meaning to the two-threshold state transition.
- The `0x87C8.bit7` option gate is proven at the target reader; its system-level meaning is not.
- No V7 XML object currently exists at `0x0E658`. The vector is a strong constant/non-tunable candidate, but no XML edit is made in this trace.

**Confidence:** HIGH for target reader, query arithmetic, fixed helper grid, all-zero result, result store and state-bit predicate; LOW / unresolved for producer domains and physical meaning.

**No-repeat boundary:** do not repeat the eight-zero payload or fixed-grid helper contract. Continue only if new evidence identifies the query producers or the physical role of `FFFF1D7C.bit5`; otherwise retain this as a raw constant vector and move to the next diff family.
