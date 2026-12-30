# EL19A Physical Region R01 Neighborhood Atlas

R01 is the first physical ROM region in the 31-region atlas. This pass maps its internal neighborhoods without conflating physical placement with the functional Z01–Z22 overlay.

## R01 initial physical map

| Neighborhood | Span | Evidence-backed character | Confidence |
|---|---:|---|---|
| R01-N01 vector table | `0x000000–0x000400` | 256 four-byte vector entries; dominant target `0x00264C`, with reset/startup vector entry including `0xFFFF7FFC` stack target | High |
| R01-N02 startup entry | `0x000400–0x000460` | executable startup/dispatch prologue; reads GBR-relative state, builds a 32-bit value from four bytes, and calls `0x000830` | High for code; medium for semantic role |
| R01-N03 startup branch continuation | `0x000460–…` | branch target from the startup prologue; requires complete function-boundary recovery | Pending |
| R01-N04 literal/data islands | within post-vector R01 span | constants, vector-adjacent references, or sparse non-code bytes to be separated from startup code | Pending |

## N01 — vector table

The first 0x400 bytes are structurally regular: four-byte entries repeat `0x0000264C` across most vectors. The first entries include `0xFFFF7FFC`, consistent with a reset-time stack or special vector target, while the dominant handler target is `0x0000264C`.

This is a physical interrupt/vector neighborhood. It should not be labeled as a single software subsystem merely because many entries share one handler.

## N02 — startup entry

At `0x000400`, the target decodes as executable SH7058 code. The initial sequence reads GBR-relative state, branches on a startup/state byte, assembles a four-byte value, and calls the helper at `0x000830`.

The sequence establishes a startup-context reader and a call edge to `0x000830`. It does not yet prove whether the assembled value is a ROM address, configuration word, checksum input, or startup parameter.

## Physical-to-functional edges

The vector table is an entry mechanism into the firmware. The startup code is infrastructure that may later feed multiple functional zones. No Z01 ownership claim is made from physical location alone.

## R01 solving criteria

R01 will be considered solved when the exact physical R01 end boundary is confirmed, the complete startup function is bounded, helper `0x000830` is classified, literal/data islands are separated, vector targets are grouped, and cross-region startup calls are recorded.

## Next granular exercise

Continue from `0x000400` through the first startup helper boundary, then enumerate every distinct vector target in `0x000000–0x0003FF`. The first high-payoff question is whether `0x0000264C` is a common trampoline, interrupt fan-in, or reset/runtime entry shared by multiple vector classes.
