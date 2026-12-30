# EL19A R12 Direct-Index Caller Contract

The direct-index quartet has been refined at instruction level. The common reader begins at `0x096BEC` and uses two independently selected indices.

## Closed index contract

```text
caller-supplied row-axis pointer in R3
    → row query in R14
    → row index R13, bounded 0..7

literal X-axis pointer 0x0FD9C in R14
    → query in R12
    → column index R4, bounded 0..7

row-major offset = R13*16 + R4*2
    → one of four signed-word surfaces
```

The reader selects the four surfaces through literal bases:

- `0x096C36 → 0x0B5A2`
- `0x096C3E → 0x0B422`
- `0x096C4A → 0x0B522`
- `0x096C60 → 0x0B4A2`

The resulting words are staged into the `FFFF2150` state family at offsets `+0x74E`, `+0x748`, `+0x74C`, and `+0x74A`. Signed consumption is confirmed downstream by `exts.w` at `0x096D0A` and `0x096D0C`.

## What remains unresolved

The row-axis pointer is genuinely caller-supplied through R3; the current evidence does not identify the caller that loads R3 immediately before this block or the physical ROM vector that supplies it. Therefore the four surfaces are structurally solved as an 8×8 signed-word family, but their Y-axis payload and engineering domain remain open.

## Physical disposition

R12 should record:

1. four separate 128-byte signed-word objects;
2. one explicit 8-point X axis at `0x0FD9C`;
3. one unresolved caller-supplied Y-axis contract;
4. one common reader and four distinct output staging offsets;
5. no physical table names or units until the R3 producer is traced.

## Next discriminator

Search all callers of the function containing `0x096BEC`, then follow the last write to R3 before entry. The first ROM object loaded into R3 is the candidate Y-axis source; its own geometry and query producer must be recorded before the surfaces can be promoted beyond provisional status.
