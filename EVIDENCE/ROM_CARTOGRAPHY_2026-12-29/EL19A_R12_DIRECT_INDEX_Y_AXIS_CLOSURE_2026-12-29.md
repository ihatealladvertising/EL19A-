# EL19A R12 Direct-Index Y-Axis Closure

The previously unresolved caller-supplied Y-axis source is now identified.

## Closed contract

The common reader resides in `sub_969C2` at `0x096BEE`. Its GBR setup establishes:

`R3 = FFFF1D12`

The reader then uses the runtime vector/state at `FFFF1D12` as the row-axis source, while `0x0FD9C` remains the explicit ROM X/column axis.

```text
runtime Y-axis/state vector at FFFF1D12
    → query R14
    → row index R13, bounded 0..7

ROM X axis at 0x0FD9C
    → query R12
    → column index R4, bounded 0..7

offset = R13*16 + R4*2
    → signed-word cell from one of four R12 surfaces
```

## Updated disposition

The four surfaces at `0x0B422`, `0x0B4A2`, `0x0B522`, and `0x0B5A2` are now structurally closed as runtime-indexed 8×8 signed-word surfaces. Their Y dimension is not a standalone ROM axis object; it is driven by a RAM-resident vector/state block at `FFFF1D12`.

The physical engineering domain of `FFFF1D12` remains open. It must be identified from its writers and the producer of the query in R14. The correct XML representation, if exported, should therefore use a runtime/sample-index Y axis placeholder rather than inventing a ROM Y-axis table.

## Cross-zone implication

These are not self-contained calibration maps. Their effective lookup contract spans:

`R12 ROM surface + R12 ROM X axis + runtime FFFF1D12 Y state + caller query transforms`

That makes the four surfaces calibration candidates with a runtime-dependent axis, not conventional two-ROM-axis maps.
