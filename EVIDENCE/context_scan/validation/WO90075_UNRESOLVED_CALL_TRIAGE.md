# WO90075 — Triage of the 15 unresolved EL19A scanner call observations

**Work order:** WO90075 (P2) · **Owner:** `chatgpt-worker-wo90075-2026-12-05`
**Date:** 2026-12-05 · **Scope:** classification only; no scanner, XML, Findings or definition change.

## Inputs and method

| Input | Identity | Verified |
|---|---|---|
| `VERSA f501.bin` | SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, 1,048,576 B | `sha256sum` on the working copy |
| Stage-16 listing | SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, 27,045,080 B | extracted member, `sha256sum` |
| Façade `tools/context_aware_scantool.py` | Git blob `b83651d73b80f1bc3d0c0a01eb61f6dc2dcb1173` | `git hash-object` |
| Claim commit | `91928a4f` (WO90075 → `IN_PROGRESS`, owner above) | remote readback |

Execution (fresh, this session, from repository root, Python 3.12.10):

```
python tools/context_aware_scantool.py --rom "VERSA f501.bin" --out-dir out/wo90075/run1 --profile SH7058
```

`run_status = success`, exit 0, target decoded SHA-256 `bfe037e8…f64fd6a`, 291 candidates, 377 observations,
146 axes, 34 helpers, 377 calls, 362 resolved, 15 unresolved — matching WO90067 exactly. The 15 unresolved
`call_pc` values are identical to the already-published `EVIDENCE/context_scan/validation/EL19A_minimal_run_2026-12-05/scan_export.json`
(`table` is null on exactly those 15 records), so the set is reproducible across two independent runs and two workers.

Layout is the scanner's inferred heuristic: calibration window `[0x04000, 0x20000)`, code start `0x20000`.
Scanner status `unresolved_r4_in_bounded_register_window` means the façade found no `r4` definition inside its
56-byte linear register window (plus delay slot); it is a window limitation, not a statement that the base is unknown.

Each row was traced by hand in the hash-pinned listing. Register chains were followed through the actual
instructions recorded below.

## Result — all 15 rows

| # | call PC | caller | helper (kind) | geometry | resolution found by trace | classification |
|---|---|---|---|---|---|---|
| 1 | `0x28B6E` | `0x28B16` | `sub_22E28` (2D_IMPL) | 32×1 u8 | **`0x0F406`** (32 B) | scanner window miss — duplicate of already-resolved `0x28B38` |
| 2 | `0x372F4` | `0x372D0` | `sub_22FAC` (2D_AXIS) | 32×1 u16 | **`0x10EEA`** (64 B) | gbr-relative base not modelled |
| 3 | `0x3730E` | `0x372D0` | `sub_22FAC` (2D_AXIS) | 32×1 u16 | **`0x10F2A`** (64 B) | gbr-relative base not modelled |
| 4 | `0x3C55E` | `0x3C554` | `sub_22E10` (2D_IMPL) | 16×1 u8 | **`0x0EDC8` / `0x0EDD8`** (16 B each) | inherited `r4` across a thin wrapper |
| 5 | `0x4734C` | `0x472E8` | `sub_22CB8` (3D_AXIS) | 16×16 u8 | **`0x09DAE` / `0x09C2E`** | **WO90063 ignition family — excluded** |
| 6 | `0x47386` | `0x472E8` | `sub_22CB8` (3D_AXIS) | 16×16 u8 | `0xFFFF1054` (RAM) | non-ROM base (runtime staging) — correctly unresolved |
| 7 | `0x4756A` | `0x472E8` | `sub_22CB8` (3D_AXIS) | 16×16 u8 | **`0x09C2E` / `0x09DAE`** | **WO90063 ignition family — excluded** |
| 8 | `0x475CA` | `0x472E8` | `sub_22CB8` (3D_AXIS) | 16×16 u8 | **`0x09C2E` / `0x09DAE`** | **WO90063 ignition family — excluded** |
| 9 | `0x5AFDA` | `0x5ADE8` | `sub_22DF8` (2D_IMPL) | 8×1 u8 | `{0x0F1AA, 0x0F1B2, 0x0F1BA, 0x0F1C2}` | genuinely ambiguous 4-way indirect base |
| 10 | `0x5CB2A` | `0x5CAAE` | `sub_22E60` (2D_IMPL) | 8×1 u16 | **`0x10C42`** (16 B) | inherited `r4` spill + `+0x1A` |
| 11 | `0x5F4F6` | `0x5F478` | `sub_22DF8` (2D_IMPL) | 8×1 u8 | `r15` (stack) | non-ROM base (stack workspace) — correctly unresolved |
| 12 | `0x657CC` | `0x65756` | `sub_22FAC` (2D_AXIS) | 32×1 u16 | **`0x10F8A`** (64 B) | duplicate of already-resolved `0x65774` (same `r12`) |
| 13 | `0x69472` | `0x692C6` | `sub_23170` (2D_AXIS) | 16×1 u16 | **`0x129EE`** (32 B) | gbr-relative base not modelled |
| 14 | `0x6AA5A` | `0x6A9E8` | `sub_22E44` (2D_IMPL) | 4×1 u16 | **`0x10D1A`** (8 B) | base loaded before a conditional branch (cross-block) |
| 15 | `0x6C77E` | `0x6C55E` | `sub_22F80` (2D_AXIS) | 16×1 u16 | **`0x0FCBC`** (32 B) | gbr-relative base not modelled |

## Evidence per row

**1 — `0x28B6E` (duplicate of `0x28B38`).**
`0x28B2E mov.l off_28E00,r13 ; h'F406`; `0x28B6C extu.b r0,r5`; `0x28B6E jsr @r7`; delay `0x28B70 mov r13,r4`.
So `r4 = 0xF406`. The identical call at `0x28B38` (same `r13`, delay `0x28B3A mov r13,r4`) already resolves to
`candidate 0x0F406` (in the 291-candidate catalogue). The definition at `0x28B2E` is 64 bytes before the second call,
just outside the 56-byte window.

**2 — `0x372F4` and 3 — `0x3730E`.**
`0x372D6 mov.l off_3740C,r0 ; h'10EEA`; `0x372D8 ldc r0,gbr`. Then `0x372EE stc gbr,r5`, `0x372F0 stc gbr,r4`,
`0x372F2 shll2 r2` (`r2 = 0x48<<2 = 0x120`), delay `0x372F6 add r2,r5`. Call 1 base = gbr = `0x10EEA`; call 2
(`0x37302` branch target) `0x37304 mov #h'58,r2`, `0x37308 stc gbr,r5`, `0x3730A shll2 r2`, `0x3730C add #h'40,r4`
→ base `0x10F2A`. Both bases exist in the catalogue from other call sites (32-entry u16 axes: `0,503,1007,…` and
`2824,2873,2922,…` — monotonic, consistent with an axis pair).

**4 — `0x3C55E` (wrapper `sub_3C554`, body `0x3C554`–`0x3C562`).**
The wrapper never writes `r4`: `0x3C554 sts.l pr,@-r15`, `0x3C556 sts.l macl,@-r15`,
`0x3C558 mov.w word_3C65A,r5 ; h'FFFF84B4`, `0x3C55A mov.l off_3C6FC,r2 ; h'22E10`, `0x3C55C mov.b @(4,r5),r0`,
`0x3C55E jsr @r2`, delay `0x3C560 extu.b r0,r5`. All four call sites are direct `bsr sub_3C554` and each sets `r4`
first: `0x3C7B8 mov.l off_3C9D4,r4 ; h'EDC8` (call `0x3C7BA`), `0x3C802` same `0xEDC8` (call `0x3C804`),
`0x3C8C4 mov.l off_3C9E0,r4 ; h'EDD8` (call `0x3C8C6`), `0x3C8DC mov.l off_3C9D4,r4 ; h'EDC8` (call `0x3C8DE`).
Bounded base set `{0x0EDC8, 0x0EDD8}`, 16 u8 each, adjacent. Payloads are identical
(SHA-256 prefix `b775fd106af1bc7a…`, `40 40 40 40 40 40 40 40 40 40 40 30 …`). Neither base appears in the catalogue,
so this is genuine new structural coverage rather than a duplicate.

**5, 7, 8 — `0x4734C`, `0x4756A`, `0x475CA` (WO90063 scope, excluded).**
`0x472FA mov.l off_47598,r14 ; h'9DAE`; `0x47300 mov.b @(1,r5),r0` (`r5 = FFFF1D7C`); `0x47302 tst #h'80,r0`;
`0x47304 bf loc_47308`; `0x47306 mov.l off_4759C,r14 ; h'9C2E`. So `r14 ∈ {0x09DAE, 0x09C2E}` depending on one RAM flag
bit. Call 5 reads it directly (`0x47346 mov r14,r4`). Call 7 is reached by `0x4731A bra loc_4753A` with the same `r14`
(`0x47558 mov r14,r4`). Call 8 is reached by `0x47544 bt/s loc_475B4` (`0x475B6 mov r14,r4`). All three are 16×16 u8
reads (256 B) of the ignition-family tables `0x09B2E`/`0x09C2E`/`0x09DAE` already traced by **WO90063**
(the catalogue already holds `0x09B2E` from sibling calls `0x473C0`, `0x47430`, `0x4761E`). Observed side note:
the 256-byte payloads at `0x9C2E` and `0x9DAE` are byte-identical (SHA-256 prefix `f3fe03f015ea7f76…`).
No new tracing is performed here; per WO90075 §5 this scope is left to WO90063.

**6 — `0x47386` (non-ROM).**
`0x47352 mov.l off_475A8,r14 ; h'FFFF1054`; block `loc_47370` (`0x47370`–`0x47380`) reaches `0x47386` with that
`r14`; `0x47372/0x4737A` prepare the query and `0x47386 jsr @r3` uses `r4 = r14 = 0xFFFF1054`. This is a RAM staging
region, outside `[0x04000,0x20000)`; the scanner status `r4_value_outside_inferred_calibration_window_or_excluded_helper_band`
is accurate. Not a ROM calibration object.

**9 — `0x5AFDA` (genuine 4-way ambiguity).**
Four branches pick a constant into `r2`, which is stored at `0x5AFD6 mov.l r2,@r15` and reloaded in the delay slot
`0x5AFDC mov.l @r15,r4`: `0x5AFAE → 0x0F1BA`, `0x5AFBC → 0x0F1C2`, `0x5AFC6 → 0x0F1AA`, `0x5AFD4 → 0x0F1B2`
(flags from `byte_84C8+2` and `[FFFF99F4+0xA]`). Bounded candidate set of four adjacent 8-byte u8 tables:
`0x0F1AA` = `00…`, `0x0F1B2` = `1A…`, `0x0F1BA` = `00…`, `0x0F1C2` = `1A…`. The exact base is runtime-state
dependent and is **not** resolvable statically; only the set is.

**10 — `0x5CB2A` (inherited spill + offset).**
`0x5CAEA mov.l r4,@r15` saves the inbound `r4`; the first call `0x5CAEC` (delay `0x5CAEE add #h'A,r4`) resolves to
`0x10C32`, so inbound `r4 = 0x10C28`. The second call restores it (`0x5CB22 mov.l @r15,r4`) and adds
`0x5CB28 add #h'1A,r4` → `0x10C42`, 8×u16 (16 B, all-zero payload), not in the catalogue.

**11 — `0x5F4F6` (stack workspace).**
`0x5F4F2 mov.l off_5F680,r2 ; h'22DF8`; `0x5F4F4 extu.b r5,r5`; `0x5F4F6 jsr @r2`; delay `0x5F4F8 mov r15,r4`.
`r4` is the frame pointer, so the helper reads a stack-local buffer produced by the surrounding code
(`0x5F4CC mov.b r0,@(…,r15)`), not ROM. Correctly unresolved; classified non-ROM.

**12 — `0x657CC` (duplicate of `0x65774`).**
`0x65766 mov.l off_65924,r12 ; h'10F8A`; first call `0x65774` already resolves to `0x10F8A` (32×u16) via
`0x6576C mov r12,r4`. `r12` is never rewritten before the second call (`0x657CA mov r12,r4`, delay `0x657CE mov r13,r5`),
so the second read targets the same `0x10F8A` axis with a different query register.

**13 — `0x69472` (gbr-relative).**
`0x692CC mov.l off_6952C,r0 ; h'128AE`; `0x692CE ldc r0,gbr`. At the call: `0x6946A stc gbr,r4`,
`0x69468 mov #h'50,r2`, `0x6946C shll2 r2` (`0x140`), `0x6946E add r2,r4` → `0x129EE`, 16×u16 (32 B,
`0,2048,4096,8192,12288,16384,24576,32768,…`). Not in the catalogue.

**14 — `0x6AA5A` (cross-block base).**
`0x6AA40 mov.l off_6AAC4,r4 ; h'10D12`; `0x6AA42 cmp/hs r2,r6`; `0x6AA44 bf/s loc_6AA58`; at `loc_6AA58`
(`0x6AA58 mov.l off_6AAC8,r2 ; h'22E44`) the delay slot `0x6AA5C add #8,r4` makes the base `0x10D1A`, 4×u16
(`1638,1147,655,164`). The sibling call `0x6AA4A` resolves to `0x10D12` because it uses `r4` before the `+8`; the
scanner loses the chain when the definition precedes a conditional branch.

**15 — `0x6C77E` (gbr-relative).**
`0x6C564 mov.l off_6C7CC,r0 ; h'FCBC`; `0x6C566 ldc r0,gbr`. At the call `0x6C774 stc gbr,r4` → base `0x0FCBC`,
16×u16 (32 B, `0,9,18,36,55,73,91,136,182,227,273,364,455,545,636,727`). Not in the catalogue.

## Classification totals

| Classification | Rows | Count |
|---|---|---|
| Resolvable by trace, duplicate of an already-resolved base | 1, 12 | 2 |
| Resolvable by trace, **new** structural coverage (not in catalogue) | 4, 10, 13, 14, 15 | 5 |
| gbr-relative — resolvable (subset of the rows above) | 2, 3, 13, 15 | 4 |
| Inherited `r4` / cross-function (subset) | 4, 10 | 2 |
| WO90063 ignition-family scope — excluded from new tracing | 5, 7, 8 | 3 |
| Genuinely ambiguous indirect base (bounded set only) | 9 | 1 |
| Non-ROM base (RAM staging / stack workspace) — correctly unresolved | 6, 11 | 2 |
| Scanner false positive | 0 | 0 |

Every one of the 15 is now instruction-anchored. None is a missing helper alias or an unknown helper variant: all 15
target helpers (`sub_22E28`, `sub_22FAC`, `sub_22E10`, `sub_22CB8`, `sub_22DF8`, `sub_22E60`, `sub_23170`,
`sub_22E44`, `sub_22F80`) are already in the 34-helper inventory. No new calibration semantics, units, axis meaning
or table names are asserted here; the resolved bases are raw structural candidates only.

## Structural extents recorded (target bytes only)

| Base | Extent | Bytes | SHA-256 (prefix) | Note |
|---|---|---|---|---|
| `0x0F406` | 32×u8 | 32 | `971c3575dc85be43…` | already a catalogue candidate |
| `0x10EEA` | 32×u16 | 64 | `1d234d4a0a359ae8…` | already a catalogue candidate |
| `0x10F2A` | 32×u16 | 64 | `f13ca487bdc730b9…` | already a catalogue candidate |
| `0x0EDC8` | 16×u8 | 16 | `b775fd106af1bc7a…` | new; identical payload to `0x0EDD8` |
| `0x0EDD8` | 16×u8 | 16 | `b775fd106af1bc7a…` | new; identical payload to `0x0EDC8` |
| `0x10C42` | 8×u16 | 16 | `374708fff7719dd5…` | new; all-zero payload |
| `0x10F8A` | 32×u16 | 64 | `55319d90b8e00136…` | already a catalogue candidate |
| `0x129EE` | 16×u16 | 32 | `47619a7e4ac9d0f6…` | new |
| `0x10D1A` | 4×u16 | 8 | `f2a40b7cebc0b068…` | new |
| `0x0FCBC` | 16×u16 | 32 | `7f44b230c4d272e4…` | new |
| `{0x0F1AA,0x0F1B2,0x0F1BA,0x0F1C2}` | 8×u8 each | 8 each | `af5570f5…`, `7f04ef9b…`, `af5570f5…`, `7f04ef9b…` | bounded set; base depends on runtime flags |

Hashes are SHA-256 over the exact target-ROM byte range. "New" means the base is absent from the 291-candidate
catalogue of this run; it is not a semantic promotion.

## Proposed follow-up scanner rule change (separate WO requested)

Four narrow, independently testable rules would resolve 14 of the 15 without weakening the evidence standard:

1. **gbr-relative base.** Treat `stc gbr, rN` as a base definition when a dominating `ldc rM, gbr` with a constant
   `rM` exists in the same function, and carry that constant through `add #imm, rN` / `shll2` address arithmetic.
   Fixes rows 2, 3, 13, 15.
2. **Nearest-definition fallback.** When the 56-byte window contains no definition for the base register, extend to
   the nearest dominating definition inside the same function (recording the distance and whether a branch crosses).
   Fixes rows 1, 12, 14.
3. **One-level caller inheritance.** For a `bsr`/`jsr` target whose body never writes `r4` before the helper call,
   record the caller's `r4` value set (multi-site union) as `inherited_base_set` instead of unresolved.
   Fixes row 4 and the cross-function half of row 10.
4. **Non-ROM base class.** When the resolved base is in RAM (`0xFFFFxxxx`) or is the stack pointer, emit
   `resolution_status = non_rom_base` rather than `unresolved_*`. Rows 6 and 11 would stop inflating the
   unresolved count without being promoted as calibration objects.

Row 9 (runtime-selected constant) should stay unresolved but could record the bounded candidate set and the
selection instructions, which is more useful than a bare failure. Rows 5, 7 and 8 belong to WO90063 and need no
scanner change.

No production scanner code, XML, Findings record or definition file was modified by this work order.

## Boundaries and limitations

- `caller_start_candidate` remains the scanner's nearest-`0x4F22` heuristic; the traces above use it only to name
  the enclosing function, and every value claim is anchored to a specific instruction PC.
- Rows 4 and 9 are **sets**, not single bases; no unique base is asserted for them.
- Rows 6 and 11 are asserted to be non-ROM from the instructions alone; no attempt was made to prove what the
  runtime buffer contains.
- The ignition-family rows are cited, not re-derived; WO90063 owns that analysis.
- No CI run or repository test suite was executed for this triage; only the façade run described above was run.


### Classification-count clarification (2026-12-05)

The exclusive classification counts are 2 duplicate existing bases + 2 already-catalogued bases confirmed by GBR-relative trace + 5 new structural-base call observations + 3 WO90063 ignition-family observations + 1 ambiguous indirect observation + 2 non-ROM observations = **15**. The separate GBR-relative (4), inherited-r4 (2) and cross-block (1) rows in the summary are overlapping mechanism tags, not additional observations.

The four proposed scanner rules improve 11/15 classifications (2 existing-base confirmations, 5 new-base call observations, 2 duplicates, 2 non-ROM statuses). They do not resolve the three ignition-scope observations anew, and they do not choose one of the four runtime alternatives in row 9.
