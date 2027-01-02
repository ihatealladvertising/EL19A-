# EL19A SH705x discovery scan — 8 unresolved indirect calls

**Date:** 2027-01-02  
**Workstream:** WO90394 / SH705x discovery  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Scan output:** `C:\Users\Vivian\AppData\Local\Temp\kilo\sh705x_discovery_v2.json`  
**Deterministic ID:** `454320277ba988955ae27574a06c2296411ce3de5cee3f09b5139128d8511778`

## Scan result

The SH705x standalone catalogue scan found 293 table candidates, 377 indirect `JSR @R4`-style calls, 369 resolved calls, 8 unresolved calls, 34 helpers, and 147 axes. There were no table geometry conflicts. This file records only the eight observations the scanner could not resolve to a ROM base.

## Unresolved calls

| Call PC | Resolution status | Helper | Register evidence | Why unresolved |
|---:|---|---|---|---|
| `0x03C55E` | `unresolved_r4_in_bounded_register_window` | `0x22E10` (`2D_IMPL`) | R4/R5/R6 not materialized | Bounded-register candidate; no exact ROM base. |
| `0x047386` | `non_rom_base` | `0x22CB8` (`3D_AXIS`) | R4 = `0xFFFF1054` | Value is outside the ROM base; no ROM target established. |
| `0x04756A` | `non_rom_base` | `0x22CB8` (`3D_AXIS`) | R4 = `0xFFFF1054`; R5 = `0x0E4BC`; R6 = `0x0E4AC` | Non-ROM base with additional window candidates. |
| `0x0475CA` | `non_rom_base` | `0x22CB8` (`3D_AXIS`) | R4 = `0xFFFF1054`; R5 = `0x0E4BC`; R6 = `0x0E4AC` | Non-ROM base with additional window candidates. |
| `0x05AFDA` | `unresolved_r4_in_bounded_register_window` | `0x22DF8` (`2D_IMPL`) | R6 = `0x00000002` | Bounded-register candidate; no exact ROM base. |
| `0x05CB2A` | `unresolved_r4_in_bounded_register_window` | `0x22E60` (`2D_IMPL`) | R5 = `0x00000000`; R6 = `0x00000000` | Bounded-register candidate; no exact ROM base. |
| `0x05F4F6` | `unresolved_r4_in_bounded_register_window` | `0x22DF8` (`2D_IMPL`) | R5 = `0x00000000` | Bounded-register candidate; no exact ROM base. |
| `0x06AA5A` | `unresolved_r4_in_bounded_register_window` | `0x22E44` (`2D_IMPL`) | R4/R5/R6 not materialized | Bounded-register candidate; no exact ROM base. |

The scanner's own limits state that these are static-window candidates, not full control-flow/data-flow proofs; caller-start boundaries are nearest-prologue heuristics, and signedness, downstream consumers, and register/query semantics were not inferred by this export.

No WO65120 graph, summary, unresolved register, master index, node index, relationship graph, manifest, or README was changed by this scan record.
PY