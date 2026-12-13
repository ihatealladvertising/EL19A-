# WO90256 — FFFF8534 snapshot bank: source audit of offsets +0x16 (FFFF854A), +0x4A (FFFF857E), +0x56 (FFFF858A)

**Status:** CLOSED — BOUNDED COMPLETE (RECORD_ONLY; no XML/A2L/ROM/LST/finding/tool changes)
**Owner:** local-worker-wo90256-2026-12-09
**Parent:** WO90232 (umbrella); reuses WO65739 (snapshot copy) and WO90252 (ADC0 chain)
**Target:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Method and scope

This WO audits the three source-side members of the 96-byte snapshot bank at `FFFF8534` that are mirrored to `FFFF84D4` by the `0x20EF0` copy in `sub_20DCE`:

| Member (source) | Mirror (dest) | Offset | Width | Role examined |
|---|---|---|---|---|
| `FFFF854A` | `FFFF84EA` | `+0x16` | U16 | source writer beyond the one-hop copy (WO65739 already closed the copy itself) |
| `FFFF857E` | `FFFF851E` | `+0x4A` | U8 | source writer + the confirmed read at `0x40FCC` |
| `FFFF858A` | `FFFF852A` | `+0x56` | U8 | producer/conversion revalidation, reusing WO90252 |

Denominator for this report: the pinned annotated listing only (symbol/literal hits, base-register displacement, GBR-relative, register-indexed, and block-copy forms). No global RAM graph, no second-hop producer chase, no physical-unit inference, no donor transfer.

## 2. Common mechanism — the snapshot copy

`sub_20DCE` at `0x20EEA`–`0x20EF2`:

```
0x20EEA  mov.w  word_21024, r2   ; r2 = 0xFFFF8534 (source base)
0x20EEC  mov.w  word_21026, r1   ; r1 = 0xFFFF84D4 (destination base)
0x20EEE  mov.b  r0, @(1,r14)     ; (unrelated delay)
0x20EF0  jsr    @r9              ; copy_longwords_by_size (sub_21F3C)
0x20EF2  mov    #0x60, r0        ; r0 = 0x60 (length)
```

Because `r0 = 0x60 >= 0x40`, the helper takes the generic path at `0x21FDC`: end = source + 0x60, copies longwords in 8-byte pairs, advancing both pointers by 8. Destination span `FFFF84D4–FFFF8533`; source span `FFFF8534–FFFF8593`. Therefore each destination byte at `FFFF84D4 + k` is copied from source byte `FFFF8534 + k`, for `k = 0..0x5F`. In particular:

- `U16[FFFF84EA]` (k = +0x16) ← `U16[FFFF854A]`
- `U8[FFFF851E]` (k = +0x4A) ← `U8[FFFF857E]`
- `U8[FFFF852A]` (k = +0x56) ← `U8[FFFF858A]`

No conditional branch exists between argument setup and the call; the copy executes on the path through `sub_20DCE`. This matches WO65739 (blob `b9abe740`/`a15b16da`).

## 3. Member +0x16 — `FFFF854A` (U16) → `FFFF84EA`

### 3.1 Direct-addressing writers
- Literal `FFFF854A`: 0 code lines (only the `.res.b` data definition at the bank).
- GBR-relative store `@(h'16,gbr)` with `gbr = FFFF8534` or `FFFF84D4`: 0 functions (scan over all `C0/C1/C2 16` store forms where the function sets gbr to either base).
- Register-indexed / displacement store with base register holding `FFFF8534` (or a tracked copy): 0 confirmed; candidate functions that load `FFFF8534` and store at `+0x16` were checked and all resolve to other bases or non-target offsets.
- Block-copy writer other than `0x20EF0`: none (the only `FFFF8534`-involving block copy is `0x20EF0` itself, where `FFFF8534` is the *source*).

### 3.2 Consumers (from WO65724 / WO65739)
`FFFF84EA` (the mirror) is read in `sub_703A8` (`r6 = FFFF84D4` at `0x703E8`, U16 read at `0x703EA` before the `0x104EC` lookup) and in `sub_70168` (`r11 = FFFF84D4` at `0x7019E`, reads at `0x701A6` and `0x701B2`). Tables `0x104EC`, `0x12B0E`, `0x12B3E`, `0x12B5E`.

### 3.3 Verdict
Unresolved identity; one-hop copy from unnamed `FFFF854A`. `FFFF854A` itself is unmatched in the current crosswalk (two consumer rows). No named/derived promotion. No source chasing beyond that hop (per WO65739 stop boundary). No XML/A2L change.

## 4. Member +0x4A — `FFFF857E` (U8) → `FFFF851E`

### 4.1 Confirmed read at `0x40FCC`
In the function containing `0x40FCC`:

```
0x40FC6  mov.w  word_4100E, r5   ; r5 = 0xFFFF84D4
0x40FC8  mov    #0x4A, r0        ; r0 = 0x4A
0x40FCA  mov.l  off_4115C, r4    ; r4 = 0x0000E9EC  (table base)
0x40FCC  mov.b  @(r0,r5), r6     ; r6 = U8[FFFF84D4+0x4A] = U8[FFFF851E]
0x40FCE  mov.l  off_41160, r2    ; r2 = sub_22DF8 (16-point UBYTE lookup)
0x40FD0  jsr    @r2              ; sub_22DF8
0x40FD2  extu.b r6, r5           ; r5 = r6 (query)
```

Thus the mirror byte `FFFF851E` (i.e. source `FFFF857E`) is consumed as the query to the 16-point UBYTE table at `0xE9EC` via `sub_22DF8`. The surrounding code (gbr = `FFFF2150` region) is a separate status path (`FFFF2150 + 0x5F0`/`0x5F1` byte stores, `FFFF2150 + 0x56` gbr OR). The `0x40FCC` read is the confirmed, bounded consumer of member +0x4A.

### 4.2 Rejected false base match — `0x4125A`
The candidate `0x4125A` (`mov.w r0, @(h'4A,gbr)`) is **not** a writer to `FFFF857E`. In its function `sub_411FC`, gbr is loaded with `0xFFFF1054` (at `0x41230`–`0x41232`: `mov.l off_412A0, r0 ; h'FFFF1054` then `ldc r0, gbr`), so `@(h'4A,gbr)` resolves to `FFFF109E`, not `FFFF857E`/`FFFF851E`. Rejected per WO90256 stop boundary. No other `@(h'4A,gbr)` store resolves to base `FFFF8534`/`FFFF84D4` (scan over all `C0/C1/C2 4A` store forms: 0 matching functions).

### 4.3 Direct-addressing writers
- Literal `FFFF857E`: 0 code lines (only `.res.b`).
- GBR-relative store with gbr = `FFFF8534`/`FFFF84D4` at offset `0x4A`: 0 functions.
- Displacement/register-indexed store with a tracked base register holding `FFFF8534`: 0 confirmed.
- Block-copy writer other than `0x20EF0`: none.

### 4.4 Verdict
Source writer for `FFFF857E` not located by symbol/literal/base/GBR/indexed/block-copy search. The only established path is the snapshot copy to `FFFF851E` and its consumption at `0x40FCC` (query to table `0xE9EC`). `FFFF857E` remains an unnamed byte; no physical-unit or named-variable claim. The `0x4125A` candidate is explicitly rejected as a false base match.

## 5. Member +0x56 — `FFFF858A` (U8) → `FFFF852A`

### 5.1 Reused WO90252 (ADC0 chain)
WO90252 (closed, blob `08201bb3…`/`ea1b7fee…`) and WO90228 V11 (checkpoint) establish the producer chain:

```
ADDR0 @ FFFF800  →  FFFF17BA  →  FFFF858A  →  (snapshot copy)  FFFF852A
                                    ↓
                              callback loc_50088 reads byte FFFF84D4+0x56 = FFFF852A
                                    ↓
                              computes FFFF1D6E
                                    ↓
                              later 0x6A-byte sub_2245C copy in sub_20DCE (FFFF1D12 → FFFF1CA8)
                              maps FFFF1D6E → FFFF1D04  (FFFF1CA8 + 0x5C)
```

Confirmed at `loc_50088`:

```
0x50088  (entry)
0x5008E  mov.w  word_500D4, r2   ; r2 = 0xFFFF84D4
0x50090  mov    #0x56, r0        ; r0 = 0x56
0x50092  mov.l  off_500D8, r5    ; r5 = 0x00008578 (ROM constant)
0x50094  mov.b  @(r0,r2), r6     ; r6 = U8[FFFF84D4+0x56] = U8[FFFF852A]
```

`FFFF852A` (the mirror) is also widely read; the upstream producer `FFFF858A` is reached through `FFFF17BA`/`FFFF800` (ADC0-derived), not through a direct store to `FFFF858A` in the pinned listing (symbol/literal search yields only the `.res.b` definition for `FFFF858A`/`FFFF852A`).

### 5.2 Revalidation performed here
- Literal `FFFF858A` / `FFFF852A`: 0 code lines (only `.res.b` definitions) — consistent with WO90252.
- GBR-relative store `@(h'56,gbr)` with gbr = `FFFF8534`/`FFFF84D4`: 0 functions (scan over `C0 56` store forms: 4 actual `@(h'56,gbr)` stores, all in functions whose gbr bases are `FFFF8E54`, `FFFF34C1`, `FFFF3628`, `FFFF8E54`-region — none is `FFFF8534`/`FFFF84D4`).
- The `0x40FCC`-adjacent `0x40FB4`/`0x40FEA` stores (`or.b #h'10/#1, @(h'56,gbr)`) target gbr = `FFFF2150` region (status byte), not member +0x56 — distinct address, not conflated.
- Block-copy writer other than `0x20EF0`: none.

### 5.3 ADC0/physical boundary
The chain is ADC0-derived (`FFFFF800` → `FFFF17BA` → `FFFF858A` → snapshot `FFFF852A` → `loc_50088` → `FFFF1D6E` → `FFFF1D04`). Per WO90252/WO90228 V11, ADC0 board-signal identity, channel mux, sample/hold, scaling, filtering, offset, clamp, fault substitution, battery-voltage units, dead-time units, and pulse-width/fuel-quantity endpoint remain unproven. No MAF/airflow/fuel-mass/injector/AFR/voltage claim is made here. The `0x8578`/`0x8E64` ROM constants at `loc_50088` are board constants; their physical meaning is not inferred.

### 5.4 Verdict
Member +0x56 producer is the ADC0-derived chain (verified through `FFFF1D04`); no direct literal/GBR/displacement/indexed/block store to `FFFF858A` in the pinned listing. Physical sensor identity and units remain unresolved. `FFFF852A`/`FFFF858A` stays unnamed/raw.

## 6. Rejected / false-candidate register

| Candidate PC | Form | Why rejected |
|---|---|---|
| `0x4125A` | `mov.w r0, @(h'4A,gbr)` | gbr = `FFFF1054` in `sub_411FC` (`0x41230`–`0x41232`); resolves to `FFFF109E`, not `FFFF857E`. False base match. |
| `0x40FB4` / `0x40FEA` | `or.b #…, @(h'56,gbr)` | gbr = `FFFF2150` region; status byte, not member +0x56. |
| Any `@(h'16/4A/56,gbr)` store in functions with gbr ≠ `FFFF8534`/`FFFF84D4` | GBR-relative | base mismatch; not counted as writers. |

## 7. Addressing-form counts (target-specific)

| Member | Literal refs | GBR-relative writes (base = FFFF8534/FFFF84D4) | Displacement/indexed writes (tracked base) | Block-copy writers | Confirmed consumer(s) |
|---|---:|---:|---:|---:|---|
| `FFFF854A` (+0x16) | 0 | 0 | 0 | 0 (only as source of `0x20EF0`) | `FFFF84EA` readers at `0x703EA`/`0x701A6`/`0x701B2` |
| `FFFF857E` (+0x4A) | 0 | 0 | 0 | 0 (only as source of `0x20EF0`) | mirror read at `0x40FCC` (query to table `0xE9EC`) |
| `FFFF858A` (+0x56) | 0 | 0 | 0 | 0 (only as source of `0x20EF0`) | `loc_50088` (`0x50094`) → `FFFF1D6E` → `FFFF1D04` |

Counts are target-specific, not counts of all store instructions in the ROM. The `0x20EF0` block copy is reported separately because it writes through a helper rather than a literal/GBR/displacement/indexed store at the caller, and here `FFFF8534` is its *source* (not destination).

## 8. Stop boundary / unresolved

- No named physical identity established for any of the three members; no crosswalk row promoted; `INDEX/calibration_query_variable_names.tsv` unchanged.
- No XML, A2L, ROM, LST, catalogue, workbook, index (other than this report), finding, REC, or tool source changed.
- No second-hop producer chase (FFFF8544/FFFF854A remain unnamed; FFFF857E remains unnamed; FFFF858A's ADC0 chain stops at the ADC0 board-signal boundary per WO90252).
- `FFFF85A9` (WO65736) and `FFFF85AC`/`FFFF85A4` (WO90228) are not re-scanned.
- No physical-unit inference from shape, M4R correlation, resolver aliases, or offset collisions.

## 9. Deliverables

- `EVIDENCE/EL19A_WO90256_SNAPSHOT_BANK_8534_OFFSETS_16_4A_56_V1.md` (this file)
- `EVIDENCE/EL19A_WO90256_SNAPSHOT_BANK_SOURCE_MATRIX_V1.tsv`
- WO90256 status → CLOSED with checkpoint (commit SHAs + remote readback) appended.

*Generated by local-worker-wo90256-2026-12-09. RECORD_ONLY.*
"