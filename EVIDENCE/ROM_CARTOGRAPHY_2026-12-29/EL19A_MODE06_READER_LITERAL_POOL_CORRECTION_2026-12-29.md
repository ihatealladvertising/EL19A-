# EL19A Mode 06 Reader Literal-Pool Correction

The SH7058 decode pass refined the previous anchor interpretation.

## Corrected classification

- `0x0BAE30` begins a decodable executable sequence in the Z22 diagnostic area.
- The byte location `0x0BAE2C` should not be treated as a standalone function entry; the earlier `0x00016748` hit is a literal/data reference in the surrounding region.
- The `0x00016750` occurrence at `0x0BB000` is likewise best treated as a descriptor-base literal/data-pool reference, not as a code entry at `0x0BB000`.

The nearby executable sequence includes indexed loads such as:

```text
mov.l @(r0,r2),r1
mov.b @r1,r4
...
mov.w @r1,r4
mov.w @(r0,r5),r2
```

This is consistent with indirect descriptor/state access, but the short window alone does not identify the complete row-field offset contract.

## Architectural update

The corrected path is:

`Z22 executable reader region near 0x0BAE30 → literal pool / descriptor base references near 0x0BAE2C and 0x0BB000 → calculated row/field access`

This strengthens the indirect-access conclusion while removing the incorrect implication that both addresses are direct reader entry points.

## Next exact decode target

Decode the complete function containing `0x0BAE30`, including its prologue and all branches to the descriptor helper. Then identify where the row base, row index, and field offsets enter the indexed loads. The descriptor data and literal pool should be kept separate from executable function boundaries in the final atlas.
