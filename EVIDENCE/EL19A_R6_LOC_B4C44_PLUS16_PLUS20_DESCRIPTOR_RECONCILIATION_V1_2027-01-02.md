# EL19A R6 loc_B4C44 descriptor +16 / +20 reconciliation V1

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Supporting RAM crosswalk:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` and `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv`
**Raw target ROM verification:** Library `VERSA f501.bin`, 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Disposition:** PARTIALLY BOUNDED / RECORD_ONLY. Both R6 observations remain unresolved because the initialized `0xFF` selector indexes outside the proven descriptor extent.

## Scope and static region

This note covers the two remaining dispatch instructions in the `loc_B4C44` static region:

- `0xB4CB6`: R6 loaded from descriptor field `+16`, with a local null check.
- `0xB4DE2`: R6 loaded from descriptor field `+20`, with no local null check.

This is not attributed to `sub_B4B86`: that routine returns at `0xB4C12`. The dispatch code begins at the separate listing label `loc_B4C44`; its broader function boundary / entry ownership is not adjudicated here.

## Selector origin and value set

The per-channel selector bytes used in this region are:

- channel 0: `FFFF3DA9`
- channel 1: `FFFF3DAD`

The reset routine `sub_B4B86` writes `0xFF` to both selectors at `0xB4BCE` and `0xB4BFA). It is called from `0x29D48` in the initialization path.

A successful command translation in `sub_B49D0` writes the non-sentinel map result to the selected channel's selector at `0xB4AF6`. The caller argument is bounded by the two direct callers already enumerated for `sub_B49D0` (R4=1 at `0xB4D86`, R4=0 at `0xB4DB8`), so the selector write chooses `FFFF3DAD` or `FFFF3DA9`. The 128-byte ROM translation at `0x165F0..0x1666F` emits only IDs `0` and `2..23`; `0xFF` is rejected before the selector write and follows the `sub_B512A` path. A rejected command leaves the previous selector unchanged.

Within the traced writer/lifecycle set, each selector therefore holds either the initialization sentinel `0xFF` or a previously accepted ID from `{0} ∪ [2,23]`. This is not a claim that the sentinel cannot persist until a valid command arrives.

## Shared descriptor table

The callback records begin at `0x163B0), have stride `0x18`, and the evidenced table extent is `[0x163B0,0x165F0)` (24 records). The translated IDs are bounded to `0` and `2..23`; index 1 is never emitted by the map.

The relevant pointers are:

- `+16`: `U32[0x163C0 + 24*ID]`
- `+20`: `U32[0x163C4 + 24*ID]`

Extracted values for every map-reachable ID:

| ID | `+16` pointer | `+20` pointer |
|---:|---:|---:|
| 0 | `0x000B54B8` | `0x00000000` |
| 2 | `0x00000000` | `0x00000000` |
| 3 | `0x00000000` | `0x00000000` |
| 4 | `0x00000000` | `0x00000000` |
| 5 | `0x00000000` | `0x00000000` |
| 6 | `0x00000000` | `0x00000000` |
| 7 | `0x00000000` | `0x00000000` |
| 8 | `0x000B86C0` | `0x00000000` |
| 9 | `0x00000000` | `0x00000000` |
| 10 | `0x00000000` | `0x00000000` |
| 11 | `0x00000000` | `0x00000000` |
| 12 | `0x00000000` | `0x00000000` |
| 13 | `0x00000000` | `0x00000000` |
| 14 | `0x00000000` | `0x00000000` |
| 15 | `0x00000000` | `0x00000000` |
| 16 | `0x00000000` | `0x00000000` |
| 17 | `0x00000000` | `0x00000000` |
| 18 | `0x00000000` | `0x00000000` |
| 19 | `0x00000000` | `0x00000000` |
| 20 | `0x00000000` | `0x00000000` |
| 21 | `0x00000000` | `0x00000000` |
| 22 | `0x00000000` | `0x00000000` |
| 23 | `0x00000000` | `0x00000000` |

The two nonzero `+16` targets, `0xB54B8` and `0xB86C0`, each begin a CODE row in the pinned listing. Destination function extent and semantics are not assigned by this note.

## Site `0xB4CB6` — +16 field, null-guarded

At `0xB4C60–0xB4CBE`, the routine iterates R14=1 then R14=0. It tests the corresponding channel status byte at `FFFF3DAC` / `FFFF3DA8`; if bit 2 is set it skips that channel. Otherwise it reads the selector at `FFFF3DAD` / `FFFF3DA9`, scales the byte by 24, and loads the `+16` pointer at `0xB4CB0). The local `tst R6` / `bt loc_B4CBA` at `0xB4CB2–0xB4CB4` suppresses a zero pointer before `JSR @R6` at `0xB4CB6`.

For a valid translated selector (ID 0 or 2..23), the only possible call targets are:

- ID 0 → `0xB54B8`
- ID 8 → `0xB86C0`

All other valid IDs load zero and are skipped by the null guard.

**Sentinel value now verified:** with selector `0xFF`, the load address is `0x163C0 + 24*0xFF = 0x17BA8`, outside the evidenced 24-record table. The hash-verified target ROM gives `U32[0x17BA8]=0xFFFFFFFF`. This is nonzero, so the local null check does **not** suppress the call; the JSR target value is `0xFFFFFFFF`, not a valid in-table callback pointer.

## Site `0xB4DE2` — +20 field, no null guard

The later path tests `FFFF3DB9.bit4` at `0xB4DBE). If bit 4 is clear, it branches to `loc_B4DE6` and skips the R6 call. If set, it reads the channel-0 selector `FFFF3DA9` at `0xB4DCC`, multiplies it by 24, loads `U32[0x163C4 + 24*ID]` at `0xB4DE0`, and immediately executes `JSR @R6` at `0xB4DE2`; there is no local null test.

The bit-4 gate is not an invariantly clear bit. `sub_B4B86` clears bit 4 during initialization via `AND #0x8B` on `FFFF3DB9), but `sub_B4F4E` can set it at `0xB50D2/0xB50D6) on the branch where `U16[FFFF3DC4]` is less than `U16[FFFF3DC6]`. The alternate branch sets bit 3 and clears bit 4 at `0xB50D8–0xB50DE`. Therefore the `0xB4DE2` call path cannot be discarded as unconditionally unreachable.

For every valid translated selector ID (0 or 2..23), the `+20` pointer is exactly zero. If the bit-4 branch is taken with a valid selector, the instruction executes `JSR @0`. That is a target-proven null indirect transfer, not a valid ROM destination. Whether the control condition and selector state coincide in a runtime execution is not established.

For selector `0xFF`, the read address is `0x163C4 + 24*0xFF = 0x17BAC`, outside the evidenced table. The hash-verified target ROM gives `U32[0x17BAC]=0xFFFFFFFF`; the call has no null guard and therefore issues an indirect transfer using the invalid target value `0xFFFFFFFF`.

## Disposition and open discriminators

- `0xB4CB6`: in-range target set is exactly `{0xB54B8, 0xB86C0}`; other valid IDs are locally suppressed. Keep unresolved because initialization sentinel `0xFF` indexes `0x17BA8), whose dword is unavailable.
- `0xB4DE2`: for valid IDs, the loaded pointer is zero and the JSR is unguarded; the gate can be set. For sentinel `0xFF`, it loads `0xFFFFFFFF` from `0x17BAC` and issues an indirect transfer with that invalid/OOB target value.
- Exact raw values are now established from the Library ROM after hash verification: `U32[0x17BA8]=0xFFFFFFFF` and `U32[0x17BAC]=0xFFFFFFFF`. Remaining question is call-entry state qualification, not pointer-value uncertainty.

## Reconciliation boundary

The latest generated call graph remains **Batch 14**: 6,443 resolved edges; 119 unresolved observations (11 R6 +108 non-R6); 2,068 summary rows; 1,878 function-index rows; 7,851 nodes; 10,722 typed relationships.

This note is evidence-only; `0xB4CB6` and `0xB4DE2` remain in the published unresolved register. No ROM, calibration, XML/XDF/A2L, annotated listing, ECU state, hardware, or tooling was changed.
