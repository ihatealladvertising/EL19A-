# EL19A WO90278 — selector-writer and DAD6 bank reconciliation (V2)

**Status:** ADDITIVE RECORD_ONLY continuation. WO90278 remains **IN_PROGRESS**.
**Target ROM:** `VERSA f501.bin` · 1 MiB · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
**LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. ROM and LST were read-only. No A2L, calibration XML, workbook, Findings record, or analysis-tool source was changed.

## 1. Purpose

This continuation follows the existing Gemini-led discriminator: reconcile every observed producer of selector byte `FFFF85C4`, resolve the GBR-relative staging state used by those producers, and compare the resulting selector domain with the target-side DAD6 row reader.

It supersedes neither the bounded V1 ranking analysis nor the corrected-EA inventory. It narrows the writer set and makes the remaining first-use uncertainty explicit.

## 2. Exact-base writer census for FFFF85C4

A whole-listing search and register/displacement review of the pinned LST found 113 CODE lines containing the literal `FFFF85C4` base reference. Tracking the loaded base register through subsequent stores identifies three confirmed byte stores to base+0:

| PC | Store | Source | Source expression |
|---|---|---|---|
| `0x268CA` | `mov.b r2,@r7`, `r7=FFFF85C4` | `r2` | `ROM[0x13C23 + U8[GBR+0xF2]]` |
| `0x26D00` | `mov.b r4,@r7`, `r7=FFFF85C4` | `r4` | `ROM[0x13C14 + U8[GBR+0xF2]]` |
| `0x27562` | `mov.b r2,@r5`, `r5=FFFF85C4` | `r2` | `ROM[0x13C1E + clamped U8[GBR+0xAD]]` |

The `0x268CA` store is the delay-slot instruction of `bt/s loc_268DC`; it executes for both zero and nonzero lookup results. Zero then skips the following `sub_220C0` call. It is still a real write of selector zero.

The following apparent writes are not selector-byte writes:

- `0x208BC` and `0x21102` use displacement `0x1A`, so their effective destination is `FFFF85DE`, not `FFFF85C4`.
- `0x26D46` writes through a register already reloaded with `FFFF8682`; it is not a write through the earlier `FFFF85C4` base.
- Other indexed/base-relative stores in the reviewed references resolve to nonzero offsets (including `+0x20)), or to a base register overwritten before the store.

**Bounded conclusion:** the three PCs above are the only confirmed exact byte+0 stores in the pinned listing's direct-literal/base/indexed review. This closes that direct-base set; it does not claim that every arbitrary pointer-mediated alias in the entire image has been disproved.

## 3. Resolve GBR+F2 to the actual RAM byte

Both relevant ATU interrupt entries explicitly establish the same GBR base:

- `INT_ATU02_ICI0A`, entry `0x25D5A`: `0x25D7E` loads `GBR=FFFF1054`.
- `INT_ATU12_IMI1AE`, entry `0x26F46`: `0x26F68` loads `GBR=FFFF1054`.

Therefore, in these handlers:

`GBR+0xF2 = FFFF1054 + 0xF2 = FFFF1146`.

The selector staging byte is **`FFFF1146`**, not `FFFF85F2`. The LST RAM map marks `FFFF1146` as `UNDEFINED .res.b 1`; this pass did not identify a reset-time initializer for it.

The other `GBR+F2` references in the listing are separate contexts and do not alias `FFFF1146): examples include the `FFFF1E54`, `FFFF1D80`, `FFFF8E54`, `FFFF363C), and `FFFF92A8` GBR bases. In particular, the byte/word F2 accesses in later routines such as `0x29438`, `0x60ECE`, `0x6436C`, `0x746E8`, `0x8E22E), and `0x9002A` are not additional writers to `FFFF1146`.

Within the two ATU handlers, the observed writers to `FFFF1146` are:

| PC | Operation | Value path |
|---|---|---|
| `0x26A9E` | byte write to `GBR+F2` | feedback/mode path described in §4.1 |
| `0x26C9E` | byte write to `GBR+F2` | bounded selector/helper path described in §4.2 |
| `0x27560` | byte write to `GBR+F2` | clamped `GBR+AD` through `0x13C1E` |

## 4. Reconcile the producer domains

The relevant ROM lookup prefixes are:

| Table | First five bytes | Result |
|---|---|---|
| `0x13C14` | `00 02 04 01 03` | 0, 2, 4, 1, 3 |
| `0x13C19` | `00 01 02 03 04` | 0, 1, 2, 3, 4 |
| `0x13C1E` | `00 03 01 04 02` | 0, 3, 1, 4, 2 |
| `0x13C23` | `00 01 02 03 04` | 0, 1, 2, 3, 4 |
| `0x13C40` | `00 04 03 02 01` | 0, 4, 3, 2, 1 |
| `0x13C45` | `00 02 04 01 03` | 0, 2, 4, 1, 3 |
| `0x13C4A` | `00 03 01 04 02` | 0, 3, 1, 4, 2 |

### 4.1 ATU02 feedback writer at 0x26A9E

At `0x26A6E–0x26A84`, the bit-4 test of the state byte at `FFFF8694` chooses between:

- bit 4 clear: read `U8[FFFF1146]` and map it through `0x13C1E`;
- bit 4 set: use `U8[FFFF1144]` (the `GBR+F0` state).

The normal path that reaches the F0 alternative has already passed the `0x2695A–0x26980` update: `GBR+AD` is clamped to zero when it is at least five, mapped through `0x13C1E), and written to `GBR+F0` at `0x26980`. Thus this F0 alternative is in the 0–4 domain on that path. The alternate state branch that bypasses this normalization does not reach this F0 read.

The routine then calls `sub_25B5C`. Its candidate index is clamped to 0–4; the returned value is selected from the `0x13C4A` prefix, the normalized F0/F1 state, or the clamped index. Those sources are also in 0–4. If bit 7 of `FFFF3613` is set, the helper result replaces the earlier `r14` value; otherwise the earlier mapped F2/F0 value is retained. The final byte is written to `FFFF1146` at `0x26A9E`.

**Residual:** when bit 4 of `FFFF8694` is clear, this path indexes `0x13C1E` with the prior `FFFF1146` byte without an upper-bound check. It is a permutation of 0–4 only if the incoming F2 value is already in 0–4. This is a feedback-preserving path, not an independent first-use bound.

### 4.2 ATU02 bounded writer at 0x26C9E

The state switch at `0x26C64–0x26C82` assigns `r14` only from 0, 1, 2, 3, or 4. The call to `sub_25A9C` at `0x26C88` returns zero or a byte from the first five entries of `0x13C40`/`0x13C45); its index is clamped to 0–4. If bit 7 of `FFFF3613` is set, that helper result replaces `r14`; otherwise the switch result remains. The selected value is written to `FFFF1146` at `0x26C9E`.

The subsequent `0x26CEE–0x26D00` path reads this updated F2 value. Its `0x13C14` lookup therefore produces one of `0,2,4,1,3` for this branch, and the exact-base store at `0x26D00` is bounded to 0–4. The parallel `0x13C19` lookup is `0,1,2,3,4` over the same valid five-entry prefix.

### 4.3 ATU12 explicitly clamped writer at 0x27560

At `0x27546–0x27558`, the handler reads `GBR+AD`, compares it with five, and routes values greater than or equal to five to a zero-valued delay slot. Only indexes 0–4 reach `0x13C1E`. The result is written to `FFFF1146` at `0x27560` and to `FFFF85C4` at `0x27562`. This path is independently bounded to 0–4 and can produce every value in that set.

### 4.4 Overall invariant and first-use gap

After F2 has been seeded to 0–4, all three observed F2 writers preserve or produce 0–4. The `0x26C9E` and `0x27560` paths independently produce a bounded value. The `0x26A9E` feedback path preserves the bound only when its incoming F2 is already valid.

The first-use value of `FFFF1146` is not established by this static pass. The LST marks the cell undefined, and the `0x268CA` selector writer reads F2 and writes `FFFF85C4` before any F2 update in that status branch. That path is gated by status value `0x0B` and `FFFF8684.bit7=0), but this pass has not proved that the ATU12 bounded writer at `0x27560` must execute before that first ATU02 use. Do not silently assume zero initialization or interrupt ordering.

**Selector bound disposition:** steady-state domain 0–4 is strongly supported; the global runtime maximum is **not yet proven** because the first-use seed/event-order join remains open.

## 5. Target-side DAD6 consumer and bank membership

At `sub_434C4`, the target reads the selector byte at `FFFF85C4` and constructs:

`row_ptr = 0x0DAD6 - 0x20 + (U8[FFFF85C4] × 0x20)`
`        = 0x0DAB6 + (selector × 0x20)`.

The arithmetic is explicit at `0x434EC–0x434FA`: the selector is zero-extended, shifted by `4×4×2 = 32), added to the `0x0DAD6` anchor, then `0x20` is subtracted. The resulting pointer is passed to `sub_22E7C` at `0x434FE`. The helper consumes a 16-point UWORD row; it has no selector upper-bound check. The query is derived from `U16[FFFF85DA]`, as already recorded in WO64931.

This resolves an important bank-membership point: **selector zero is actually consumed as row `0x0DAB6`**. It is not an unused header or an unreachable row in this target path. The reset fill also places `0x00` in the first byte at `FFFF85C4` (the longword fill value is `0x0000264C`), so selector zero is the reset-time byte value.

### 5.1 Observed rows

Each row is 0x20 bytes / 16 big-endian UWORDs:

| Selector | Row address | First / last UWORD | Observed content |
|---:|---:|---|---|
| 0 | `0x0DAB6` | `7DB6 / 8512` | Monotonic values with a repeated `8512` tail |
| 1 | `0x0DAD6` | `FFFF / 3C00` | Structured nonconstant row |
| 2 | `0x0DAF6` | `FFFF / 51E6` | Structured nonconstant row |
| 3 | `0x0DB16` | `FFFF / 549A` | Structured nonconstant row |
| 4 | `0x0DB36` | `FFFF / 39E6` | Structured nonconstant row |
| 5–8 | `0x0DB56–0x0DBB6` | `FFFF / FFFF` | Four consecutive all-`FFFF` rows |
| 9–11 | `0x0DBD6–0x0DC16` | `0000 / 0000` | Three observed zero-filled rows |

The `0x27562` producer's mapping table is a permutation of 0–4, so the target contains a direct producer path capable of selecting all five rows. This proves a five-row minimum for the observed selector family, not a maximum: the DAD6 consumer has no upper-bound check, and the first-use F2 path remains unresolved.

### 5.2 Why selector-0 remains held as a standalone object

The 32-byte row at `0x0DAB6` has SHA-256 `7f8fa86afee605c58c0b9f28320044314d2cd14fffe107bc2b2c338d18f64ff6`. The existing WO70026 donor-conservation register records exact-payload matches at EL13A `0x0DAB6`, 8W83B `0x0DA9A`, and EE310 `0x091F8`. Those are payload matches only; donor names, units and semantics are not transferred.

The target-side reader now proves that `0x0DAB6` is the selector-zero member of the dynamic 0x20-stride bank. That clarifies its structural use, but does not establish that it should be exposed as an independent standalone calibration object separate from the bank. Retain `HOLD_STRUCTURAL_CONFLICT_BANK0` for standalone promotion while recording that the row is actively consumed by selector zero.

## 6. Disposition and next discriminator

**Resolved in this continuation:**
- Three exact byte+0 writers to `FFFF85C4` identified and their source expressions recorded.
- The relevant ATU-handler staging byte corrected to `FFFF1146` from the explicit `GBR=FFFF1054` setup.
- Other `GBR+F2` accesses in unrelated contexts excluded from the `FFFF1146` writer set.
- Bounded producer equations for `0x26C9E` and `0x27560`, plus the conditional feedback equation at `0x26A9E`.
- Selector-zero row `0x0DAB6` confirmed as a consumed member of the dynamic bank.
- Five-row minimum established for selector values 0–4; no maximum promoted.

**Still open:**
- First-use initialization or event-order proof for `FFFF1146`, especially whether the ATU12 writer at `0x27560` must seed it before the ATU02 status-`0x0B` path at `0x268CA`.
- Any arbitrary pointer-mediated alias to `FFFF85C4` outside the reviewed direct-literal/base/indexed stores.
- Full logical bank extent beyond the five-row minimum.
- Physical meaning, units, sensor/actuator mapping, and calibration identity of the rows and downstream ranked values.

**Next target-side discriminator:** trace the state/status producer for the ATU02 status-`0x0B` branch and the initialization/enable ordering of the ATU02/ATU12 event pair. Stop at the first unsupported runtime-order claim.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**. No ROM, LST, A2L, calibration XML, workbook, Findings record, or tool source was modified.
