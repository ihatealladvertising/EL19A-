# EL19A R12 Direct-Index Runtime Axis Writers

This pass follows the runtime side of the direct-index Y-axis source at `FFFF1D12`.

## Confirmed writer edge

The query-variable inventory records a concrete write chain:

```text
U8[FFFF859C+0x0D] and related state
    → sub_22E60 / sub_5C470 path at 0x5C556
    → U16[FFFF1054+0x4F0] at 0x5C562
    → U16[FFFF1D12+0x3C] at 0x5C57A
```

The value is formed as a non-negative, clamped difference against `U16[FFFF1054+0x50A]`, with the effective path beginning when the relevant speed byte reaches 32. This proves that at least part of the `FFFF1D12` runtime block is a continuously updated derived state, not a static ROM axis.

## Updated interpretation

The direct-index surfaces use a runtime state vector at `FFFF1D12`. The known writer at `+0x3C` is a strong example of the block’s dynamic nature, but it does not prove that every one of the eight Y-axis elements is written by the same routine or has the same physical meaning.

The contract is therefore:

`R12 surfaces + ROM X axis 0x0FD9C + dynamic FFFF1D12 state vector + R14 query producer`

## Remaining gap

The exact producer of R14 immediately before the row-index search in `sub_969C2` remains unresolved. The next trace should identify whether R14 is sampled from one `FFFF1D12` element, another runtime state field, or a transformed query passed into the reader.

## Calibration consequence

The four surfaces should not be exported with a fabricated physical Y axis. A correct interim representation is an 8-row runtime/sample-index placeholder with a description referencing `FFFF1D12`, while the engineering domain remains quarantined.
