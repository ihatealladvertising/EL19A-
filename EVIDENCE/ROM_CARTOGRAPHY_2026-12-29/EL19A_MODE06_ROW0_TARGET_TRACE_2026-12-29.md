# EL19A Mode 06 Descriptor Row 0 Target Trace

Direct inspection of `VERSA f501.bin` closes the first concrete descriptor-row template in the target ROM.

## Row geometry

- Descriptor base: `0x16750`
- Observed row stride: `0x20` bytes
- Row 0 address: `0x16750`
- Row 1 address: `0x16770`
- The first rows form a regular structured population rather than a flat byte array.

## Row 0 raw bytes

```text
01 83 0B 02 00 05 00 00 FF FF B4 1A 02 00 00 05
FF FF B4 1E 02 00 00 01 00 01 67 48 00 00 00 10
```

## Offset-level contract

| Offset | Raw value | Evidence-backed description |
|---:|---|---|
| `+0x00` | `01 83` | identifier field; likely MID/TID pair, semantic byte order still reader-dependent |
| `+0x02` | `0B 02` | descriptor/type field; do not assign physical meaning without reader confirmation |
| `+0x04` | `00 05` | count/format/qualification field candidate |
| `+0x06` | `00 00` | flags/reserved/qualification field candidate |
| `+0x08` | `FF FF B4 1A` | target RAM pointer/reference candidate |
| `+0x0C` | `02 00 00 05` | field descriptor or format/offset metadata candidate |
| `+0x10` | `FF FF B4 1E` | second target RAM pointer/reference candidate |
| `+0x14` | `02 00 00 01` | second field descriptor or status/format metadata candidate |
| `+0x18` | `00 01 67 48` | ROM/table reference candidate; exact interpretation requires reader arithmetic |
| `+0x1C` | `00 00 00 10` | mask, width, limit, or response metadata candidate |

The raw values establish that row 0 carries at least two target-space references (`FFFFB41A`, `FFFFB41E`) and two additional descriptor words. They do not, by themselves, prove which reference is the measured value, limit, status, or readiness source.

## Row-to-consumer path

The target-backed row now fits the previously established architecture:

`row 0 at 0x16750 → shared calculated-field reader → monitor/RAM state → Mode 06 formatter`

The same monitor/RAM state may also enter `sub_ABD58` for DTC qualification, but that overlap requires a reader/writer trace and is not inferred from the row bytes alone.

## Next discriminator

The exact field semantics can now be closed by tracing the reader’s accesses to offsets `+0x08`, `+0x10`, `+0x18`, and `+0x1C`, then locating writers for `FFFFB41A` and `FFFFB41E`. Row 1 and subsequent rows can use the same 0x20-byte template.
