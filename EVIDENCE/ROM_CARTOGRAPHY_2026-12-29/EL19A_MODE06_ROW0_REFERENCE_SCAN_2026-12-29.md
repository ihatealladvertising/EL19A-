# EL19A Mode 06 Row 0 Reference Scan

The target-binary scan followed the concrete Row 0 references from `0x16750`.

## Direct reference results

| Value | Occurrences | Result |
|---|---|---|
| `FFFFB41A` | `0x16758`, `0x16778` | Appears in descriptor rows; no direct code literal found in this scan |
| `FFFFB41E` | `0x16760` | Appears in Row 0 descriptor data; no direct code literal found in this scan |
| `0x00016748` | `0x16768`, repeated row-family locations, `0x0BAE2C` | Descriptor-family reference; `0x0BAE2C` is a strong shared-reader/code-region anchor |
| `0x00016750` | `0x0BB000` | Descriptor-base reference in the diagnostic region |

## Architectural implication

The absence of direct code literals for `FFFFB41A` and `FFFFB41E` supports the existing conclusion that these addresses are consumed indirectly through descriptor-row arithmetic. The row data is not necessarily read by a routine containing each RAM address as an immediate operand.

The references at `0x0BAE2C` and `0x0BB000` place the descriptor reader/dispatcher in the Z22 diagnostic region. This supports the path:

`Z22 descriptor reader/dispatcher → row offsets → FFFFB41A/FFFFB41E-class RAM fields`

It does not yet identify which field is measured value, limit, status, or readiness state.

## Next exact step

Disassemble the code windows around `0x0BAE2C` and `0x0BB000`, recover the row-field offsets used by the reader, and then search for writers to the computed RAM addresses. The direct-literal scan alone cannot recover the dynamic writer relationship.
