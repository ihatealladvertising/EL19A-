# EL19A — FFFF3551.bit5 producer and sub_49558 return-seed trace (V1)

**Date:** 2026-12-27  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** additive runtime-state evidence; no ROM, LST, A2L, XML/XDF, or calibration bytes changed.

## 1. Result

The initial local-return seed used by `sub_49558` is target-proven to be `U8[FFFF3551].bit5`. Its producer is `sub_74C20`. That producer calculates the bit from the UWORD snapshot at `FFFF9854`, conditionally adds 25 according to `FFFF3552.bit5`, then compares the result against `0x0222` (546 decimal):

```text
v = U16[FFFF9854]
if (U8[FFFF3552].bit5 == 0):
    v = v + 25

U8[FFFF3551].bit5 = (v >= 546)
```

This establishes the target arithmetic and its state dependency. It does **not** establish a physical unit for `FFFF9854`, a Neutral/P-or-N gear signal, or a direct transfer of the donor A2L `fTRCCTRLN` identity. Keep the bit as an internal threshold-qualified state flag with unresolved physical semantics.

## 2. Exact producer: sub_74C20

At function entry, `sub_74C20` sets GBR to `FFFF34B3` and performs the following operations:

| PC | Target operation | Meaning |
|---|---|---|
| `0x74C34` | Load UWORD base `FFFF9854` into R11 | Snapshot value to test |
| `0x74C38` | Load byte `FFFF3552` | Selects the adjustment |
| `0x74C3A` | Load UWORD `[FFFF9854]` into R5 | Base value |
| `0x74C3C` | Test `FFFF3552.bit5` | Branch on bit 5 |
| `0x74C42` | `add #0x19,R13` on the bit-clear path | Add 25 when bit 5 is clear |
| `0x74C44–0x74C46` | Load `0x0222`; unsigned `cmp/hs` | Compare adjusted value against 546 |
| `0x74C4C–0x74C52` | Clear or set mask `0x20` at `FFFF3551` | Write the result to bit 5 |

The comparison is unsigned: the result bit is set when the adjusted UWORD is at least 546 and cleared otherwise. This conclusion is from the target instructions, not a donor symbol or value-shape guess.

The routine then proceeds through additional state-machine gates and state/counter updates in the same `0x74C54–0x74E38` region. The threshold result is therefore part of a larger qualification sequence, not proof that the bit is a direct gear-position input.

## 3. Relationship to the sub_49558 return seed

The runtime qualification trace for `sub_49558` records that the local return slot is initialized from `U8[FFFF3551].bit5` at `0x4956A–0x4957E`:

```text
local_return := U8[FFFF3551].bit5
```

The `0x0F0B2` VSS-indexed RPM-threshold test later in the same routine has a separate return setter, with its previously documented lower-side polarity and suppressor conditions. The bit-5 seed is an independent initial contribution; it must not be conflated with the table-specific setter or interpreted as the table's RPM comparator state.

`sub_74C20` is reached from `sub_756A8` after `sub_756B8`. The enclosing service routine is scheduled; this identifies the software call relationship but does not, by itself, establish a physical sampling cadence or the normal-driving value of the flag.

## 4. Proven input lineage: FFFF9854 is a snapshot of FFFF9858

The `sub_20DCE` transfer at `0x20F36–0x20F44` copies the two UWORD fields beginning at `FFFF9858` into the corresponding fields beginning at `FFFF9854`. Thus `FFFF9854` is a copied snapshot of `FFFF9858` (with the adjacent word at `FFFF985A` copied to `FFFF9856`); freshness relative to every consumer invocation is not established here.

Importantly, `FFFF9858` is **not** an unresolved no-writer RAM cell. Its direct UWORD writer was already established at `sub_6502C@0x6512C`. The existing query-source provenance report documents the store and local clamp expression: `U16[FFFF9858] = min(R5_branch_value, U16[FFFF10FC])`. The branch-selected R5 value depends on `FFFF9932` / `FFFF9936` and status/ROM-threshold conditions. Their upstream physical meanings remain unresolved.

This record reuses, and does not supersede, that writer trace. It also does not infer RPM, pressure, temperature, load, or gear units for the word at `FFFF9858`.

## 5. Neutral / donor-symbol boundary

The donor A2L symbol `fTRCCTRLN` is a lead describing an N-range control judgement flag in that donor definition. Its recorded RAM address is `FFFF24D9`, not `FFFF3551`. The target producer established here computes `FFFF3551.bit5` from `FFFF9854` and `FFFF3552.bit5`; there is no target evidence in this trace that identifies the bit as Neutral, Park, or a transmission-range input.

Accordingly:
- Do not label `FFFF3551.bit5` as Neutral or N-range on this evidence.
- Do not transfer the donor `fTRCCTRLN` symbol/address to EL19A.
- Retain the target-proven threshold expression and its unresolved semantic/physical boundary.

## 6. Effect on the 0x0F0B2 investigation

The established `0x0F0B2` table lookup, RPM conversion, state polarity, caller aggregation, and later per-channel gates are unchanged. This update adds the source of one independent seed in `sub_49558`; it does not change the provisional identity of the table or prove that the service-manual no-load protection, 2,400-RPM entry, delay, or 1,500-RPM recovery behavior has been fully mapped.

No calibration edit is justified by this evidence. In particular, the distinction between an internal request/compare path and an actual physical injector-pulse consequence remains in force.

## 7. Evidence reused

- `EVIDENCE/EL19A_SUB49558_RUNTIME_QUALIFICATION_AND_P2135_P2138_PAIR_V1.md` — existing sub_49558 seed and return-contributor trace.
- `EVIDENCE/EL19A_WO90228_0F0B2_CUT_AGGREGATE_PATH_V22.md` and `EVIDENCE/EL19A_WO90228_0F0B2_VSS_RPM_THRESHOLD_V19.md` — existing target table mechanics and caller aggregation.
- `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFF9858_QUERY_SOURCE_PROVENANCE_V1.md` — direct writer at `sub_6502C@0x6512C`, local clamp and upstream-source caveats.
- `CONTROL/ARCHIVE/2026-12-13/WO65452.md` — bounded effective-address and state-machine access inventory for the `FFFF3551/FFFF3552` region.

**Disposition:** `FFFF3551.bit5` producer and its connection to the `sub_49558` return seed are confirmed. The physical meaning, normal-driving state, and any Neutral/P-or-N interpretation remain unresolved. No calibration or definition promotion.
