# WO90203 Trace V1 — 0x10BAE direct-index UWORD coefficient vector

**Date:** 2026-12-07  
**Work order:** WO90203 — bounded complete  
**Target:** Nissan EL19A / VERSA f501.bin / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f9d64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Disposition

**Bounded complete for WO90203.** The target object, direct reader, selector snapshot, selector writer/gate set, multiplier input and its initialization/snapshot provenance, arithmetic, staged result and first status consumers are traced or bounded below. Physical function, units of the multiplier source, identity of the threshold input and meanings of the status bits remain unresolved. These semantic unknowns do not invalidate the structural raw-vector definition.

No XML, ROM, LST, A2L, calibration payload, scanner/tool source or unrelated work order was changed. V7 already contains `0x10BAE` as an 8×1 raw UWORD vector with a static selector axis 0–7; that representation is retained.

## 2. Target object, bytes and geometry

The resolver's unhelpered-array row at PC `0x5C934` was treated only as a search coordinate (`is_target_proof=false`). The target listing verifies the actual memory access:

- `0x5C934`: loads the literal pointer at ROM `0x5CAA0`; the pointer value is `0x00010BAE`.
- `0x5C936`: reads UBYTE `FFFF84AE) (base `FFFF84AC+2`).
- `0x5C938–0x5C93C`: zero-extends and doubles the selector, producing a byte offset.
- `0x5C93E`: `mov.w @(r0,r4),r2`; effective address is `0x10BAE + 2×U8[FFFF84AE]`.

A search of the target ROM for the big-endian 32-bit pointer `0x00010BAE` found one occurrence, at `0x5CAA0`. The pinned listing likewise identifies the direct indexed read at `0x5C93E`; no interpolation-helper call is keyed to this root. This is a positive direct-reader trace, not a negative based on the missing resolver call.

The ROM bytes at `0x10BAE–0x10BBD` are:

`91 3E 5C 7C 3C 21 28 F5 22 3E 00 00 00 92 01 24`

The checked big-endian UWORD values are:

| Selector | ROM address | Raw UWORD |
|---:|---:|---:|
| 0 | `0x10BAE` | `0x913E` |
| 1 | `0x10BB0` | `0x5C7C` |
| 2 | `0x10BB2` | `0x3C21` |
| 3 | `0x10BB4` | `0x28F5` |
| 4 | `0x10BB6` | `0x223E` |
| 5 | `0x10BB8` | `0x0000` |
| 6 | `0x10BBA` | `0x0092` |
| 7 | `0x10BBC` | `0x0124` |

**Geometry:** 8×1, big-endian UWORD, extent `0x10BAE–0x10BBD` (16 bytes). The five-word EL13A-diff span `0x10BAE–0x10BB7` is not the full object extent; the final three words are consumed by the same direct-index instruction when selectors 5–7 are selected.

## 3. Selector source, range and snapshot

### Actual reader path

The table read is in `sub_5C91A`, reached by the wrapper sequence at `0x5CBA8–0x5CBAE` (the wrapper first invokes `sub_5C870), then `sub_5C91A`). The table reader does not receive a stack-supplied axis value; it consumes global selector/state bytes.

The branch gate at `0x5C92C–0x5C930` tests ROM byte `0x87C8.bit7`. The target ROM byte is `0x00`, so the tested bit is clear and the branch to the alternate path is not taken. The direct table path at `0x5C932–0x5C93E` is therefore the target-selected path.

### Selector producer census

The selector register is UBYTE `FFFF84B0`. The indexed RAM xref identifies four code-store PCs; their effective stores and target gates are:

| PC | Routine | Value written | Gate / target disposition |
|---|---|---|---|
| `0xB1B64` | `sub_B1A24` | `U8[FFFF301D] & 7` | Masked selector path; writes only 0–7 |
| `0xB3B08` | `sub_B3AB2` | zero | Writes when `FFFF3616+6.bit2` is set |
| `0xB0EE4` | `sub_B0E6C` | `(U8[FFFF2FD5] >> 3) & 7` | Requires `0x8CD3.bit7=0` and `0x87C8.bit7=0`; target `0x8CD3=0x80` disables at the first gate |
| `0xB3888` | `sub_B3864` | zero | Requires `0x8CD3.bit7=0`, `0x87C8.bit7=0`, and `FFFF3616+6.bit2=1`; target `0x8CD3=0x80` disables at the first gate |

Target ROM bytes are `0x8CD3=0x80` (bit 7 set) and `0x87C8=0x00` (bit 7 clear). The `0xB0EE4` and `0xB3888` stores both require `0x8CD3.bit7=0`, so those paths are disabled in this target. The `0xB3B08` zero writer is conditional on `FFFF3616+6.bit2=1`. The masked `0xB1B64` writer and this conditional zero path constrain target-eligible selector values to **0–7**; selector identity remains unknown.

The selector stores are not all equivalent: the two statically disabled paths remain in the source code and are retained in the evidence as gate-bounded alternatives, not counted as live target writers.

### Snapshot alias and shared readers

`sub_20DCE` copies the selector state as follows:

- At `0x20EB0`, the prior UBYTE `FFFF84AE` is saved to `FFFF84B2`.
- At `0x20EC4`, current UBYTE `FFFF84B0` is copied to `FFFF84AE`.

This occurs in the same routine that snapshots RAM bank `FFFF8534 → FFFF84D4` with a `0x60)-byte copy. The selector is therefore a copied state value, not an independently identified physical axis.

The same `FFFF84AE` byte is read by other paths: `sub_5C91A` also uses it to index a separate vector at `0x10C28` (read at `0x5CB70`), and `sub_6B484` reads it at `0x6B830` for a different comparison/update path. Those shared-selector consumers do not turn the separate objects into the `0x10BAE` vector or prove a common physical function.

## 4. Q15-style multiplier operand and its source boundary

The selected table UWORD is multiplied by UWORD `FFFF8510` in `sub_5C91A`.

### Initialization and snapshot

- The initialization routine `sub_275C` loads base `r7=FFFF8500`; after its fill loop, PC `0x27FE` executes `mov.l r2,@(4,r7)` with the SH7058 longword displacement, targeting `FFFF8510`. At that point `r2=FFFF7FFC`, so the initialization store is `U32[FFFF8510]=0xFFFF7FFC`. The preceding fill loop writes `U32=0x0000264C` across `FFFF8500..FFFF889C`; at source `FFFF8570`, the first big-endian UWORD is `0x0000` and the following UWORD at `FFFF8572` is `0x264C`.
- Later, `sub_20DCE` copies `0x60` bytes from `FFFF8534` to `FFFF84D4` at `0x20EF0`; the delay slot at `0x20EF2` supplies size `0x60`. Offset `+0x3C` maps source UWORD `FFFF8570` to destination UWORD `FFFF8510`.

Thus `FFFF8510` has an initialization write and a later snapshot-refresh path. The static code does not establish that the snapshot always dominates every possible reader or identify a physical unit for the value.

### Source writers for `FFFF8570`

The published RAM xref lists six direct UWORD writer PCs for `FFFF8570`:

| PC | Routine | Source expression / value | Gate / disposition |
|---|---|---|---|
| `0xB0EBC` | `sub_B0E6C` | `U8[FFFF2FDA] << 8 | U8[FFFF2FD9]` | Requires `0x8CD3.bit7=0` and `0x87C8.bit7=0`; target `0x8CD3=0x80` disables it |
| `0xB0FA2` | `sub_B0F3E` | `U8[FFFF31A2] << 8 | U8[FFFF31A1]` | Requires `0x8CD3.bit7=0` before the `0x87C8` check; target `0x8CD3=0x80` disables it |
| `0xB19C4` | `sub_B199A` | `U8[FFFF30A7] << 8 | U8[FFFF30A8]` | Store block is skipped when `0x8CD3.bit7=1`; target `0x8CD3=0x80` disables it |
| `0xB38DE` | `sub_B38B2` | zero | Requires `0x8CD3.bit7=0`, `0x87C8.bit7=1`, and `FFFF3616+6.bit2=1`; target `0x8CD3=0x80` disables it |
| `0xB3A40` | `sub_B3A0E` | zero | Requires `FFFF3616+6.bit2=1` |
| `0xB3A86` | `sub_B3A74` | zero | Requires `FFFF3616+6.bit2=1` |

The `0xB0EBC`, `0xB0FA2`, `0xB19C4`, and `0xB38DE` code stores are present but are skipped on this target because their paths require `0x8CD3.bit7=0`, while ROM contains `0x80`. The two remaining indexed `FFFF8570` writers, `0xB3A40` and `0xB3A86`, conditionally write zero when `FFFF3616+6.bit2=1`. The initialization fill seeds the longword at `FFFF8570` as `0x0000264C`, so the UWORD at `FFFF8570` is initially `0x0000` (the following UWORD at `FFFF8572` is `0x264C`). Within this bounded indexed direct-writer set, no target-enabled nonzero computed UWORD update was identified; conditional zeroing remains. Other indirect, bulk-structure, or pointer-derived writes are not globally excluded. The copied multiplier `U16[FFFF8510]` therefore has raw initialization/snapshot provenance only; do not assign RPM, speed, load, temperature, voltage or torque units.

## 5. Arithmetic and first meaningful consumers

The target arithmetic is:

`result = min(0xFFFF, (U16[0x10BAE + 2×U8[FFFF84AE]] × U16[FFFF8510]) >> 15)`

Target instruction sequence:

- `0x5C944–0x5C946`: zero-extends the selected table UWORD and reads UWORD `FFFF8510`.
- `0x5C94A`: multiplies the two UWORD operands using `mul.l`.
- `0x5C952–0x5C95A`: arithmetic/logical shift sequence totals 15 bits.
- `0x5C95C–0x5C960`: caps the result to `0xFFFF`.
- `0x5C96C`: stores the result at `FFFF2150+0x72E = FFFF287E`.

The first consequential consumer is the in-routine threshold/status logic, controlled by `U8[FFFF3526].bit1). Under its branch alternatives the result is compared with UWORD `FFFF85AC` and a second ROM/query-derived bound (including ROM word `0x972A)); the routine sets or clears state bits `FFFF3515.bit0` and `FFFF34B6.bit7` at the traced paths `0x5C984`, `0x5C9A4`, `0x5CA24` and `0x5CA68`.

This is a coefficient multiply followed by bounded state/threshold logic. The terminal meanings of `FFFF85AC`, `FFFF3515.bit0` and `FFFF34B6.bit7` are not proved here. No physical actuator, rev-cut or vehicle-speed-limit endpoint was found or is claimed.

## 6. Shared-reader and no-promotion disposition

- The direct `0x10BAE` table read is the single target callsite at `0x5C93E`; the ROM pointer literal at `0x5CAA0` is not itself a table read.
- The `FFFF84AE` selector has separate consumers (`0x5CB70`, `0x6B830)); their vector and control semantics are kept separate.
- `FFFF8510` is a mixed initialization/snapshot operand with multiple candidate source writes; its physical units are unresolved.
- The root remains a raw/provisional 8×1 UWORD direct-index vector in V7. No XML edit or semantic promotion is justified.

## 7. Source pins and validation

- ROM identity: size 1,048,576; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 above. Raw payload was read directly from the materialized original ROM.
- Annotated LST identity: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 above.
- RAM xref: `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` (blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`).
- Resolver context: `EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json` and its audit; retained only as search-coordinate provenance.
- Existing finding/reconciliation: `FND-000043` / `REC-000046`; FND-000043 receives the additive source-writer/gate clarification in this closeout.
- Existing V7 object: `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` (blob `88ef1f4490a7ca061d822a341d8183556df34e52`); read-only, no delta made.

**Final boundary:** WO90203 is closed as a bounded structural/first-consumer trace. The physical meaning of the vector, selector label, multiplier input, threshold source and resulting status flags remains unresolved and must stay raw/provisional.
