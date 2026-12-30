# EL19A Mode 06 Descriptor Reader Anchor Trace

The reader-anchor pass followed the target references from the Row 0 descriptor into the Z22 region.

## Anchors

- `0x0BAE2C` contains a reference to descriptor-family address `0x00016748`.
- `0x0BB000` contains a reference to descriptor base `0x00016750`.
- The surrounding code bytes at `0x0BAE00` are in the Z22 diagnostic region and include the descriptor-family reference near the start of the inspected window.

## Result

The target confirms that the descriptor table is reached from Z22 through code-side anchors rather than through direct literals for each RAM field. `FFFFB41A` and `FFFFB41E` remain table-resident references consumed through dynamic row/field logic.

The current evidence closes the reader location and descriptor-base relationship, but not the instruction-level field offsets. Recovering those offsets requires a SH7058 disassembly of the code windows around `0x0BAE2C` and `0x0BB000`; the checked-in repository does not include a ready target disassembly for those windows.

## Updated path

`Z22 reader/dispatcher at 0x0BAE2C–0x0BB000 → descriptor base 0x16750 → row stride 0x20 → dynamic field references`

## Next bounded action

Use an SH7058 decoder to annotate the two windows, then search the decoded effective addresses for offsets `+0x08`, `+0x10`, `+0x18`, and `+0x1C`. Those four accesses should identify the Row 0 RAM references, descriptor metadata, and any response-format field.
