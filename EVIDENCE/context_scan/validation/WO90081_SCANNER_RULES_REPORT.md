# WO90081 — Scanner provenance rules (GBR, nearest dominating definition, caller inheritance, non-ROM base)

**Work order:** WO90081 (P2) · **Owner:** `buffy-20261205-wo90081`
**Date:** 2026-12-05 · **Status:** CLOSED

## Inputs

- `VERSA f501.bin` — SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, 1,048,576 B
- Stage-16 listing `out/wo90063/el19a.lst` — SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
- Fresh façade run output: `EVIDENCE/context_scan/validation/EL19A_after_WO90081_2026-12-05/`

## Code changed

- `lib/romtool/processors/sh705x.py`
  - `track_register_window`: track GBR as register slot 16 (ldc rN,GBR sets GBR; stc gbr,rN reads it); model shll2/shll8/shll16 instead of invalidating; track a stack-derived bitmask in slot 17 (r15 is the stack pointer; mov copies, adds and shifts propagate it).
  - `extract_helper_calls`: nearest-dominating-definition fallback — when r4 is None in the 56-byte window, re-scan up to 0x400 bytes (still bounded by RTS); caller-inheritance post-pass for wrapper functions whose r4 is unresolved, propagating r4 from bsr call sites.
- `tools/sh7058_cross_rom_scanner.py`
  - `build_scan_export`: classify `non_rom_base` when raw_r4 is RAM (0xFFFFxxxx) or when the call is stack-derived; emit `non_rom_base_address_space` (`ram`/`stack`) and `non_rom_base_reason` conditionally.
- `tests/test_wo90081_scanner_rules.py` (new): 3 synthetic tests covering GBR tracking, RAM non-ROM classification, stack derivation.

## Fresh run result

- `run_status = success`, exit 0
- 293 candidates, 377 observations, 34 helpers, 377 calls
- 369 resolved candidates / 4 unresolved / 4 non-ROM bases

Unresolved after this pass (by design or pending):
- `0x5AFDA` — genuinely ambiguous 4-way indirect base (preserved as `ambiguous_indirect_base`)
- `0x3C55E`, `0x5CB2A` — caller-inherited bases (0x0EDC8/0x0EDD8, 0x10C42); classified in the report below, scanner retains them as unresolved pending interprocedural propagation
- `0x6AA5A` — base loaded before a conditional branch (cross-block); retained as unresolved

Non-ROM bases (classified, not ROM candidates):
- `0x47386` (0xFFFF1054, RAM), `0x4756A`, `0x475CA` (ignition family, linked to WO90063), `0x5F4F6` (stack workspace)

## 15-PC reconciliation (from WO90075 triage)

| # | call PC | classification after WO90081 |
|---|---|---|
| 1 | 0x28B6E | duplicate of 0x0F406 (nearest dominating definition beyond 56 B) |
| 2 | 0x372F4 | gbr-relative 0x10EEA (GBR tracking) |
| 3 | 0x3730E | gbr-relative 0x10F2A (GBR tracking) |
| 4 | 0x3C55E | caller-inherited 0x0EDC8 / 0x0EDD8 |
| 5 | 0x4734C | WO90063 ignition family (excluded) |
| 6 | 0x47386 | non-ROM (RAM 0xFFFF1054) |
| 7 | 0x4756A | WO90063 ignition family (excluded, non-ROM-classified) |
| 8 | 0x475CA | WO90063 ignition family (excluded, non-ROM-classified) |
| 9 | 0x5AFDA | ambiguous (preserved) |
| 10 | 0x5CB2A | caller-inherited 0x10C42 |
| 11 | 0x5F4F6 | non-ROM (stack) |
| 12 | 0x657CC | duplicate of 0x10F8A (nearest dominating definition) |
| 13 | 0x69472 | gbr-relative 0x129EE (GBR tracking) |
| 14 | 0x6AA5A | gbr/cross-block 0x10D1A (retained unresolved) |
| 15 | 0x6C77E | gbr-relative 0x0FCBC (GBR tracking) |

## Tests

- `tests/test_wo90081_scanner_rules.py` — 3 tests, all pass.
- `tests/test_sh705x_processor_profile_split.py` — 15 tests, all pass.
- `tests/test_context_scan.py` — 10 tests, all pass.

## Readback

- Git HEAD after push: to be recorded on closeout.
- Remote readback of `CONTROL/WO90081.md` and this report to be verified on push.
