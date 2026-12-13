# EL19A UNM_083 UWORD Threshold / State Update Trace (V1)

## Scope and pinned inputs

Bounded read-only trace of the changed byte at ROM `0x09687` in `VERSA f501.bin` (EL19A, FID `8CMCKRN5`). No existing repository files, ROMs, listings, XMLs, inventories, tools, or Findings records were modified.

- Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
- Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
- Comparator: `23710-EL13A-08-C11-MR18DE-CVT.bin` from `EVIDENCE/mr18bin.zip`

## Object correction

The inventory row labels `0x09687` as a one-byte UBYTE. The actual reader at `0x59FA8` executes `mov.w @r4,r6` with `r4=0x00009686`; therefore the changed byte is the low byte of a two-byte big-endian word:

| Address | Target | EL13A comparator |
|---|---:|---:|
| `0x09686–0x09687` | `00 80` = UWORD_BE `0x0080` | `00 36` = UWORD_BE `0x0036` |

The adjacent word at `0x09684–0x09685` is `0x0600` in both ROMs. It is separately read by `sub_6F5E8` at `0x6F642`; that path does not read `0x09687`. Its pointer load is at `0x6F63E`, not the target byte's reader.

A second inventory attribution, `sub_599AE@0x59FA4`, is also not the actual function attribution. The code at `0x59FA4` is the pointer load for the `loc_59FA2` branch; the actual UWORD data read is `0x59FA8`. The separately labelled routine `sub_599AE` at ROM `0x599AE` is unrelated and initializes bytes/words in the `FFFF8D5C` block.

## Selector and branch

The dispatch at `0x59F1A–0x59F42` reads a selector byte from effective address `FFFF1104` (base `FFFF1054`, offset `0xB0`).

- Selector 0 branches to the zero-result path.
- Selector 1 branches to the `U8[FFFF869A] << 8` path.
- Selector 2 branches to the separate `loc_59FC4` path, which reads `FFFF1D36` and `FFFF859C+0x1A`; it does not read `0x09686`.
- **Selector 3 branches to `loc_59FA2` and reads UWORD_BE `0x09686` at PC `0x59FA8`.**
- Selector 4 branches to the direct `U8[FFFF869A]` path.
- Selectors 5 and 6 take other paths.

This trace establishes the selector-3 behavior, not that selector 3 is active in every operating mode. The producer/freshness of `FFFF1104` was not traced.

## Selector-3 calculation and sink

At `loc_59FA2`:

1. `U8[FFFF869A]` is read at `0x59FA6` and zero-extended into R5.
2. `U16[0x09686]` is read at `0x59FA8` and zero-extended into R3.
3. `U16[FFFF1D36]` is read at `0x59FAA` and zero-extended into R6.
4. The code adds the ROM word to the current RAM word, then compares the sum unsigned against `U8[FFFF869A] << 8`. If the sum is greater than that cap, it substitutes the cap.
5. The selected result is stored back to UWORD `FFFF1D36` at `0x59FF2`.

The resulting target-side expression is:

```text
cap = U8[FFFF869A] << 8
candidate = U16[FFFF1D36] + U16[ROM 0x09686]
U16[FFFF1D36] = min(candidate, cap)
```

For EL19A, the increment term is `0x0080`; the EL13A comparator uses `0x0036`. The add and comparison operate on zero-extended values; the comparison is unsigned. This is a selector-conditioned bounded state update. No physical signal, unit, calibration meaning, or timing/cadence is assigned.

Within the pinned listing, the only direct references to `FFFF1D36` found in this local path are the selector-3 read at `0x59FAA`, the selector-2 read at `0x59FC4`, and the store at `0x59FF2`. No claim is made about indirect aliases or global writer uniqueness.

## Verification and boundaries

- Target bytes at `0x09684–0x09689`: `06 00 00 80 00 20`.
- EL13A bytes at the same offsets: `06 00 00 36 00 20`.
- Listing bytes for `[0x59FA2,0x59FF4)`: 82/82 bytes matched the target ROM.
- Listing bytes for `[0x6F63E,0x6F644)`: 6/6 bytes matched the target ROM.
- The separately labelled `sub_599AE` prologue/body at `[0x599AE,0x599CE)` was also checked; it is distinct from the `loc_59FA2` reader block.

Unresolved:
- Producer, initialization and freshness of selector `FFFF1104`.
- Runtime reachability/frequency of selector value 3.
- Other indirect aliases or writers for `FFFF1D36`.
- Physical meaning of the `FFFF869A` cap and of the threshold/increment word.

No XML or calibration interpretation changes are proposed. No formal FND/REC records are created. Existing repository files remain unchanged.
