# EL19A FFFF97C8 — Selector Source Trace V1

**Status:** Bounded negative — broad zero-fill proven; no post-reset nonzero writer or resolved bulk-copy update found. Computed/aliased writes remain possible.  
**Date:** 2026-12-04  
**Disposition:** RECORD_ONLY. No semantic name, unit, or XML change.

## Pinned target

- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Target: `U32[FFFF97C8]`, byte range `FFFF97C8..FFFF97CB`.

## Exact read / direct-reference audit

The only exact literal address match in the pinned annotated listing is the RAM map declaration at line 479979:

`FFFF97C8  FF  UNDEFINED .res.b 1`

The only direct code reference is the reader at `0x0910F2`:

`mov.l @(h'B4,gbr),r0`

At that point `sub_90EA4` has GBR=`FFFF9714`, so the effective address is:

`FFFF9714 + 0xB4 = FFFF97C8`.

The loaded longword is moved to R7. A nonzero value permits entry to the `0x110DA / 0x0FC40` threshold branch; zero skips that branch. This is a selector/guard role only. No application-specific name is established.

## Direct GBR-relative store coverage

### Longword offset +0xB4

All four literal `mov.l r0,@(h'B4,gbr)` CODE stores were resolved:

| PC | Active GBR | Effective destination |
|---|---|---|
| `0x0519CA` | `FFFF897C` | `FFFF8A30` |
| `0x056FE0` | `FFFF8B64` | `FFFF8C18` |
| `0x06231E` | `FFFF8E54` | `FFFF8F08` |
| `0x0917D4` | `FFFF9728` | `FFFF97DC` |

None has GBR=`FFFF9714`; none writes `FFFF97C8`.

### Byte offset +0xB4

All direct byte-store sites at the same offset were also resolved:
- `0x0566B8`: GBR=`FFFF8A88` → `FFFF8B3C`.
- `0x0765E4`: GBR=`FFFF38DC` → `FFFF3990`.
- `0x0A045A` and `0x0A0FB2`: GBR=`FFFF34B0` → `FFFF3564`.

No byte writer targets any byte in `FFFF97C8..FFFF97CB`.

### Nearby alternate offsets

To rule out a nearby-base alias, stores using other common longword offsets were resolved:
- Offset +0xB8 stores at `0x056FE8`, `0x062C66`, `0x062CA4`, `0x063FA8`, `0x0917C4` and `0x0917CA` resolve respectively to `FFFF8C1C`, `FFFF8F0C` (three sites), and `FFFF97E0` (two sites).
- Offset +0xC8 stores at `0x00057D0C`, `0x0009169E), and `0x000917A6` resolve to `FFFF8C2C` and `FFFF97F0) (two sites). Other byte/word +0xC8 stores use unrelated bases.
- Offset +0xA0 longword stores in the relevant code resolve to other objects, including `FFFF87AC`, `FFFF8AD4`, `FFFF8B28`, `FFFF8EF4`, `FFFF97B4`, and `FFFF2DAC`. None resolves to `FFFF97C8`.

The adjacent-offset check is corroborative only; the exact selector target is +0xB4 with GBR=`FFFF9714`.

## Reset/fill coverage and ordering

The main interrupt entry calls `sub_24EA8` at `0x025066`. That helper:
- obtains RAM fill start `FFFF8478` and exclusive end `FFFF9840) from its descriptor;
- loads `IVECT1` at `0x024EBA` (opcode `E6 00`, value zero);
- stores zero longwords through the range in the loop `0x024EBC..0x024EC4`.

This definitely includes the selector word:
- `FFFF97C8 - FFFF8478 = 0x1350`;
- offset `0x1350` is longword index `0x4D4` (decimal 1236);
- `FFFF97C8..FFFF97CB` is fully inside the fill range.

The interrupt then calls `sub_24E42` at `0x02506A), which reaches the reset path `loc_29500 -> sub_7434C -> sub_91A4A). `sub_91A4A` performs specific initialization writes, including the known `FFFF9728=0` write at `0x091A8E), but has no specific store to `FFFF97C8`. After `sub_24F42` returns, the interrupt enters `sub_20DCE` at `0x0250A8`, beginning the callback sweep.

Thus the known initialization value for `FFFF97C8` before the callback sweep is zero. This does **not** establish the runtime value remains zero: a callback, computed pointer, or aliased store could change it.

## Bulk-copy audit

The source/destination ranges for the static copy-helper callsites that could plausibly touch this state block were resolved.

### `sub_2245C` — 91 static CODE callsites

Helper contract from the implementation:
- R0 = byte count;
- R2 = source;
- R1 = destination;
- copies bytes forward from R2 to R1.

The 91 callsites fall into these address-resolved groups:
- Interrupt/state-copy group around `0x020AC2..0x020FE2`: explicit source/destination pointers in `FFFF1Exx`, `FFFF35xx`, `FFFF84xx`, `FFFF85xx`, `FFFF98xx), `FFFF99xx), and nearby state blocks. No range intersects `FFFF97C8..CB`.
- `0x0319FC`: source ROM `0x148A4`, destination current stack pointer R15, count 9.
- `0x05F488`: source ROM `0x14FC4`, destination current stack pointer R15, count 8.
- `0x07546E`: source ROM `0x15030`, destination current stack pointer R15, count `0x16`.
- `0x0825DC` and `0x082604`: active GBR=`FFFF34B0`; destination `GBR+0xAFC = FFFF3FAC`, source `GBR+0x1CB = FFFF36BB), count 3.
- `0x0858E4` and `0x085908`: explicit base R6=`FFFFA074`; destination `FFFFA317), source `FFFFA23F), count 3.
- The large `sub_8A3A0` family: GBR=`FFFFA074`; copies are between that object family and stack-local buffers. No destination or source resolves into `FFFF97C8..CB`.
- `0x0C234C` and `0x0C2358`: destination stack-local buffers, ROM sources `0x15D38` and `0x15D50), counts `0x18` and `0x1C`.
- `0x0C2B88`: destination is the current stack frame R15, source is the current R12 pointer, count 8; it reads a source range but does not write to the selector.

All 91 calls were counted from CODE `jsr ... ; sub_2245C` records. The non-obvious pointer-derived callers above were resolved from their active GBR or explicit R1/R2 setup. No resolved destination overlaps the selector word.

### Other copy helpers

The additional static copy helpers already inventoried for WO90038 were checked for selector-range overlap:
- `sub_21FFC`: four resolved calls; all source/destination pairs are in `FFFF180C/181C`, `FFFF2CEC/2D0C`, `FFFF85C4/859C), or `FFFFA34C/A324`. No overlap.
- `copy_longwords_by_size`: one call, `FFFF8534 -> FFFF84D4`, 0x60 bytes. No overlap.
- `sub_22008`: one call, `FFFF2118 -> FFFF2134`, 0x1C bytes. No overlap.
- `sub_24EA8`: three callsites; the relevant broad operation is the zero-fill `FFFF8478..FFFF983F` described above. Its separate descriptor copy writes to `FFFFB61C..FFFFBA63), no overlap.
- `sub_224EC` is a state/table predicate helper, not a buffer-copy writer; its call path does not create an additional destination range for the selector.

## Caller-path output-pointer audit

The `0x110DA` caller chain has these relevant pointer outputs:
- `sub_915A4` copies `U32[FFFF9728]` through the supplied pointer to `FFFF976C).
- `sub_91802` writes its composite 0/1 predicate through the supplied pointer to `FFFF97D0).
- `sub_91510` writes status outputs via `FFFF97C2`, `FFFF97C3`, `FFFF9768), and `FFFF97C4); the caller copies these to `FFFF97A4`, `FFFF97AD`, `FFFF33A8), and `FFFF97AE).

None of these resolved output addresses aliases `FFFF97C8..CB). No other exact caller output pointer to the selector was found.

## Bounded conclusion

**No post-reset nonzero update to U32[FFFF97C8] is proven.** The known interrupt initialization explicitly zeroes this word, and the direct GBR-relative store coverage plus the resolved copy-helper destinations disclose no later update. The only direct code reader is the nonzero selector test at `0x0910F2).

This is not a claim that the field is permanently zero or that the guarded table path is impossible. A computed/aliased pointer write, a non-copy indirect store in a callback, or an external hardware/shared-state update not represented as a direct static address remains the irreducible boundary. No semantic label, physical unit, donor interpretation, calibration value or XML edit is assigned.
