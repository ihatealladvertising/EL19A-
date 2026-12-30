# EL19A Physical Region R02 Neighborhood Atlas

R02 is being examined as a physical ROM region. Its functional interpretation is deliberately kept separate from the Z01/Z02 labels. The binary evidence shows a startup/infrastructure district with several local code neighborhoods and a likely code-to-data transition near `0x2C00`.

## Outer-boundary status

The 31-region boundary table is not present in the current checkout, so the exact R02 outer start/end remains an atlas-level item to recover. The internal addresses below are target-backed physical neighborhoods within the early startup district.

## Neighborhood map

| Neighborhood | Physical span | Evidence-backed character | Confidence |
|---|---:|---|---|
| R02-N01 startup state gate | `0x000400–0x000460` | GBR-relative startup byte test, branch gate, four-byte assembly, helper call setup | High |
| R02-N02 startup continuation / helper return | `0x000460–0x000830` | continuation and return paths leading to the helper boundary at `0x000830` | Medium |
| R02-N03 common startup helper | `0x000830–0x000C00` | executable helper with register restore/return sequence and subsequent GBR-state access | High for code; medium for role |
| R02-N04 initialization state machine | `0x000C00–0x001800` | GBR flag tests, state writes, mode/initialization branches, and byte/word state assembly | Medium-high |
| R02-N05 startup validation / dispatch loop | `0x001800–0x002400` | comparisons, flag branches, indexed state handling, and loop-like control flow | Medium |
| R02-N06 early table/array processing | `0x002400–0x002C00` | indexed byte/word operations and loop counters; likely initialization or metadata processing | Medium |
| R02-N07 sparse/data transition | around `0x002C00` | decoder loses stable instruction flow; likely literal/data island or boundary requiring object classification | Pending |
| R02-N08 continuation district | `0x002C00–R02 end` | not yet bounded; must be recovered from the physical region table and cross-references | Pending |

## N01 — startup state gate

The sequence at `0x000400` begins with a GBR-relative byte read and a comparison against `1`. It conditionally branches to `0x000460`, reads four bytes through `r12`, assembles them into a 32-bit value in `r14`, and calls the helper at `0x000830`.

This is startup infrastructure. The assembled value cannot yet be labeled as a pointer, configuration word, checksum, or calibration address.

## N02/N03 — helper corridor

The `0x000460–0x000830` corridor is the first startup continuation. At `0x000800`, the code contains a branch/nop followed by a register restore sequence, strongly indicating a function epilogue or shared helper return boundary. The helper entry at `0x000830` should be treated as a key cross-neighborhood anchor.

## N04 — initialization state machine

At `0x000C00` and `0x001000–0x001800`, the code repeatedly accesses GBR-relative bytes and sets/clears individual bits. The observed behavior supports initialization/state qualification, but not a physical subsystem label. This neighborhood should be cross-referenced by RAM fields and callers rather than named “engine,” “diagnostic,” or “communication” from location alone.

## N05/N06 — validation and indexed processing

The `0x001800–0x002C00` district contains comparisons, conditional branches, indexed byte/word stores, and loop counters. It is a candidate for startup validation and metadata/array processing. The distinction between code and embedded literal pools must be made from actual branch targets and literal references.

## Physical edges

- `0x000400 → 0x000830`: startup helper call.
- `0x000400 → 0x000460`: startup-state branch.
- `0x002C00` neighborhood: probable code/data classification edge.
- The entire district remains outside the later Z01 functional scheduler boundary; physical proximity does not imply Z01 ownership.

## R02 solving criteria

R02 will be solved when its exact outer boundary is recovered, the complete functions around `0x000400` and `0x000830` are bounded, the initialization state fields are enumerated, the `0x002C00` transition is classified, and every cross-region call/data edge is recorded.

## Next granular exercise

Recover the physical region table first, then decode the complete helper at `0x000830` and classify the `0x002C00` neighborhood using branch-target and literal-pool evidence. This will determine whether R02 ends inside the current startup corridor or continues into the next infrastructure district.
