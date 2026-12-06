# WO98 Trace v1 — 0x0B422 signed-word 8x8 surface query-source trace

## Target and verification

- Target ROM (verified): `VERSA f501.bin`, 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (matches WO pin).
- Annotated listing (verified present): `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.lst` (Stage 16), 27,045,080 bytes, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (matches WO pin).
- Target surface bytes (ROM, verified): `0x0000B422..0x0000B4A1` (128 bytes = 8x8 signed 16-bit words, big-endian, row-major). First row: `-6733, -7003, -6704, -6654, -6740, -6717, -6816, -6816`. Full 8x8 and raw bytes recorded in `EL19A_WO98_TRACE_V1.tsv`/this report body.
- Contiguous related surfaces (same geometry, same read loop; listed as prior-evidence siblings, not re-traced here): `0x0B4A2` (128 B), `0x0B522` (128 B), `0x0B5A2` (128 B). Contiguity: 128-byte spacing (`0xB4A2-0xB422 = 0x80`, etc.). These are the WO99–WO101/FND-000039 family members; no function/units inferred.

## Existing evidence / no-repeat boundary

Per WO98: FND-000039 / WO90043 establish four related direct-indexed 8x8 signed-word surfaces and their known first sinks; geometry/16-byte row stride and known first consumer are prior evidence. This trace does not redo that geometry proof and does not infer units/function from shape. It focuses on the still-open caller-supplied axis-pointer and query producer(s) for `0x0B422`.

## Callsite / caller

- Single direct code-site read of table `0x0B422` found in the listing: `0x00096C3E  mov.l off_96E3C,r14 ; h'B422` (loads table base into `r14`), used at `0x00096C7A  mov.w @(r0,r14),r6` (`sub_969C2`, file lines ~326391/326423 in the pinned LST).
- Reachable caller (direct JSR): `0x00070880  mov.l off_70A74,r2 ; h'969C2` / `0x00070882  jsr @r2 ; sub_969C2` / `0x00070884  nop` (delay slot). `sub_969C2` is also referenced as a data pointer at `0x00070A74` (`.data.l sub_969C2`, line 229076). No other in-ROM code callsite to `sub_969C2` was found by literal search; indirect dispatch through the `0x70A74` pointer table is not excluded but no alternate caller was evidenced.
- `sub_969C2` prologue/GBR: `0x969C2-0x969D4` saves `r8-r14/pr/macl/gbr`; `0x969D6 mov.w word_96A6E,r0 ; h'FFFF9C10` / `0x969D8 ldc r0,gbr` sets `GBR = 0xFFFF9C10` for the routine. Frame: `add #-0x48,r15` at `0x969DA`.

## Axis pointers (literal sources) and query producers

`sub_969C2` contains two index-selection loops (one per axis domain) followed by four direct table reads (one per surface, including `0x0B422`). The axis tables are ROM literal pointer loads:

| Role | ROM table base (literal) | Entry size | Axis kind (from compare/load) | Index variable | Selected-index store |
|---|---:|---:|---|---|---|
| Row/first axis scan table | `0x0000FEA0` (`off_96BD4`, loaded at `0x96B32`) | u16 (`mov.w @(r0,r5),r6; extu.w`) | unsigned word compare | `r4` (byte, 0..7) | `0x96B50 mov.b r0,@(8,gbr)` => `byte[GBR+8] = byte[0xFFFF9C18] = r4` |
| Column/second axis scan table | `0x0000FD9C` (`off_96E30`, loaded at `0x96C0E`) | u16 (`mov.w @(r0,r14),r2; extu.w`) | unsigned word compare | `r4` (byte, 0..7) | `0x96C2C mov.b r0,@(0xA,gbr)` => `byte[GBR+0xA] = byte[0xFFFF9C1A] = r4` |
| Sibling value table (indexed by selected row `r4`) | `0x0000F5D2` (`off_96BD8`) | s16 (`mov.w`) | direct indexed read (not searched) | selected row `r4` | stored to `FFFF22CC` (`0x96B60`) |
| Sibling value table | `0x0000F5C2` (`off_96BDC`) | s16 | direct indexed read | selected row `r4` | stored to `FFFF22CA` (`0x96B6E`) |
| Sibling value table (negated) | `0x0000F5B2` (`off_96BE0`) | s16, then `neg` | direct indexed read | selected row `r4` | stored to `FFFF22C8` (`0x96B7C`) |
| Sibling value table (negated) | `0x0000F5A2` (`off_96BE4`) | s16, then `neg` | direct indexed read | selected row `r4` | stored to `FFFF22C6` (`0x96B8C`) |
| Target surface (WO98) | `0x0000B422` (`off_96E3C`, loaded at `0x96C3E`) | s16 (`mov.w`) | direct 2D index (row major, 16-byte row stride) | row=`r13` (selected), col=`r4` (selected) | stored to `FFFF2898` (`0x96C7E`) |
| Sibling surface | `0x0000B4A2` (`off_96E44`) | s16 | direct 2D index | row=`r13`, col=`r4` | stored to `FFFF289A` (`0x96C76`) |
| Sibling surface | `0x0000B522` (`off_96E40`) | s16 | direct 2D index | row=`r13`, col=`r4` | stored to `FFFF289C` (`0x96C62`) |
| Sibling surface | `0x0000B5A2` (`off_96E34`) | s16 | direct 2D index | row=`r13`, col=`r4` | stored to `FFFF289E` (`0x96C4C`) |

Axis table contents (ROM-verified): `FEA0` = `[200,550,900,1100,1400,1800,2200,5000]` (u16). `FD9C` = `[80,112,144,176,208,240,272,800]` (u16). (Values reported as raw ROM words; no physical unit is asserted.)

## Query producers / dataflow (exact)

### A. Row-index query producer (selects `r4` -> later moved to `r13`)

- `0x96B24  mov.l off_96BD0,r3 ; h'FFFF1D12` (RAM base pointer literal)
- `0x96B26  mov #h'30,r0`
- `0x96B28  mov.w @(r0,r3),r6` => loads **word** from `RAM 0xFFFF1D12 + 0x30 = 0xFFFF1D42` (query source value, width 16-bit).
- `0x96B2E  extu.w r6,r14` => `r14 = zero-extended query` (unsigned compare domain).
- `0x96B2A  mov #0,r4` / `0x96B2C  mov #7,r13` initialize index/limit.
- Loop `0x96B30..0x96B46`: for index `r4` (extu.b), load axis `word[FEA0 + r4*2]` (`extu.w`), `cmp/ge r2,r14` compares `query(r14) >= axis[r4]`; while `>=` and index < 7 it increments `r4` (`add #1`, `extu.b`) and repeats (`bf loc_96B30`). On `query < axis[r4]` or index reaches limit, loop exits.
- Selected index: `r4` stored to `GBR+8` (`0x96B50`). `r4` is preserved through the sibling loads and then used as the column index; row index is carried in `r13` after the second loop (see below: `r13` is the selected row index from the first loop's counter at exit). 
  - Precise register role: the first loop uses `r4` as the running index and exits with selected row index in `r4`; `0x96C28 extu.b r13,r13` / `0x96C30 mov r13,r0` uses `r13` as row index for 2D addressing. `r13` was set to `7` as the first-loop limit (`0x96B2C`) but is overwritten by the first loop's running counter only via the loop structure? (see note below).
  - **Register-role note (bounded):** At `0x96B2C` `r13=7` (limit) and `r4=0` (index). The loop increments/tests `r4` against `r13` and exits with `r4` = selected index; `r13` remains `7` (limit) unless modified elsewhere. The 2D indexing later uses `r13` at `0x96C28/0x96C30/0x96C4E/0x96C64/0x96C78` as row index (`shll2;shll2` => *16). That implies `r13` must hold selected row index by `0x96C28`. The instruction at `0x96BEC` enters this block as a fall-through/bra target (`bra loc_96BEC` at `0x96B8E` after the sibling-table reads) and the row index is actually the value in `r13` at entry to the row-selection result use: `r4` (selected) is saved to GBR+8 at `0x96B50`, then `r4` is reloaded for later use; `r13` is separately used as row index. Reading the exact flow: after first loop exits, `r4` holds selected row index; `0x96B50` stores it (`mov.b r0,@(8,gbr)` with `r0=r4`); then code loads sibling 1D tables indexed by `r4` (`0x96B52..0x96B8C`) and ends with `bra loc_96BEC`/`mov #0x30,r0` (delay). At `loc_96BEC` (`0x96BEC`) `r13` is set to `0` (`mov #IVECT1,r13`) — this is the **second loop init**, not row use. Therefore the row index used for the 2D tables is the value of `r13` at `0x96C28` onward: `r13` was re-initialized to 0 at `0x96BEC` and then incremented by the second loop (`loc_96BF2..0x96C06`) as the **column-search index**? That contradicts names — see "axis/query role resolution" below.

### B. Axis/query role resolution (from exact instruction flow)

To avoid a register-name guess, the actual roles are:

1. **First search (0x96B30..0x96B46):** index = `r4` (init 0), limit = `r13` (7), query = `r14` = `extu.w(word[0xFFFF1D42])`, axis table = `FEA0` (u16). Selected index left in `r4`, stored to `GBR+8 (0xFFFF9C18)`. Then four 1D sibling tables (`F5D2/F5C2/F5B2/F5A2`) are indexed by `r4` (`0x96B52-0x96B8C`) and their values stored to `FFFF2150+0x17C/0x17A/0x178/0x176`.
2. **Second search (0x96BF2..0x96C06):** index = `r13` (re-init 0 at `0x96BEC`), limit = `r10` (7, set at `0x96B4E`), query = `r14` = `extu.w(word[FFFF1D12 + 0x2E])` loaded at `0x96BEE/0x96BF0` (`mov.w @(r0,r3),r6; extu.w r6,r14` with `r0=0x30` set earlier at `0x96B90` delay? Actually `0x96B8E bra loc_96BEC` / `0x96B90 mov #h'30,r0` sets `r0=0x30` in delay slot; `0x96BEC mov #0,r13`; then `0x96BEE mov.w @(r0,r3),r6` reads `r3+0x30 = 0xFFFF1D42`). Selected index left in `r13`, stored to `GBR+9 (0xFFFF9C19)`.
3. **Third search (0x96C12..0x96C26):** index = `r4` (re-init 0 at `0x96C0C`), limit = `r10` (7), query = `r12` (loaded earlier at `0x96A14` as `extu.w(word[0xFFFF859C+0x16])` and preserved in `r12`? Confirmed: `0x96A12 mov.w @(h'16,r13),r0` where `r13=0xFFFF859C` at that point; `0x96A14 extu.w r0,r12`; `r12` is later clobbered by `0x96C36 mov.l off_96E34,r12` etc., so third-loop query must be re-established — see below).

But `r12` is overwritten before `loc_96C12` (`0x96C36 loads table base into r12`). Therefore the third loop's compare uses `r12` as query at `0x96C1C cmp/ge r2,r12`; `r12` must have been set to the query before `0x96C0E/0x96C12`. Tracing up: `0x96A12-0x96A14` computed `r12 = extu.w(word[0xFFFF859C+0x16])` (and `r13` at that point was `0xFFFF859C`). `r13` was later repurposed (becomes `0xFFFF2150` at `0x96B56` etc.). The query `r12` survives until `0x96C36` clobbers it — but `0x96C36` is after the third loop (`0x96C12-0x96C26` ends at `0x96C28`). Yes: loop 3 runs at `0x96C12..0x96C26`, then `0x96C28` follows. So `r12` holds `extu.w(word[0xFFFF859C + 0x16]) = extu.w(word[0xFFFF85B2])` during loop 3. Confirmed.

### C. 2D index computation for 0xB422 (WO98 target)

At `0x96C28` (after all three searches): `r13` = selected index from second search (stored to GBR+9 at `0x96C0A` as `r0=r13` before re-init? Wait — re-read carefully):

- `0x96C08  mov r13,r0` / `0x96C0A  mov.b r0,@(9,gbr)` stores second-search selected index (`r13`) to `GBR+9 = 0xFFFF9C19`.
- `0x96C0C  mov #0,r4` / `0x96C0E  mov.l off_96E30,r14 ; h'FD9C` / `0x96C10  mov #7,r10` initializes third search.
- Third search exits with selected index in `r4`.
- `0x96C28  extu.b r13,r13` (row index from second search), `0x96C2A  mov r4,r0` / `0x96C2C  mov.b r0,@(h'A,gbr)` stores third-search index to `GBR+0xA = 0xFFFF9C1A`.
- `0x96C2E  extu.b r4,r4` (col index = third-search result).
- `0x96C30  mov r13,r0` / `0x96C32  shll2 r0` / `0x96C38  shll2 r0` => `r0 = row_index * 16` (16-byte row stride = 8 signed words).
- `0x96C34  mov r4,r2` / `0x96C3C  shll r2` => `r2 = col_index * 2` (word offset).
- `0x96C3A  mov.l off_96E38,r3 ; h'FFFF2150` (result RAM base).
- `0x96C3E  mov.l off_96E3C,r14 ; h'B422` (target table base).
- `0x96C40  add r2,r0` => `r0 = row*16 + col*2`.
- `0x96C42  mov r4,r2` / `0x96C46  shll r2` (recompute col*2 for next table).
- `0x96C44  mov.w @(r0,r12),r10` reads `B5A2[row,col]` (r12 was loaded with `B5A2` at `0x96C36`).
- ...
- `0x96C64-0x96C6E` reads `B4A2[row,col]` into `r8` (`r12 = B4A2` loaded at `0x96C60`).
- `0x96C78  mov r13,r0` (row index *16 still in r13 after `shll2;shll2;add r4,r13` at `0x96C6C-0x96C74`? careful) — see exact sequence.
- `0x96C7A  mov.w @(r0,r14),r6` reads **`B422[row,col]`** into `r6` (r14 = `0xB422` from `0x96C3E`).
- `0x96C7C  mov.w word_96D36,r0 ; h'748` / `0x96C7E  mov.w r6,@(r0,r3)` stores to `r3+0x748 = 0xFFFF2150+0x748 = 0xFFFF2898`.

Index arithmetic for B422 read (exact): `0x96C6C shll2 r13` / `0x96C72 shll2 r13` / `0x96C74 add r4,r13` gives `r13 = original_row_index*16 + col_index`? Wait: after `0x96C28 extu.b r13,r13`, r13=row index. `0x96C6C shll2 r13` (row*4), `0x96C72 shll2 r13` (row*16), `0x96C74 add r4,r13` (row*16 + col_index) — but col must be *2 for byte offset. That would be off by factor 2. But also observe `0x96C5E shll r4` made r4 = col*2 earlier, then `0x96C74 add r4,r13` would add col*2 — yes: `r4` was `shll`'d at `0x96C5E` (col*2), so `r13 = row*16 + col*2`. Then `0x96C78 mov r13,r0` / `0x96C7A mov.w @(r0,r14),r6` uses byte offset `row*16 + col*2` into `B422` (word table) — correct for 8 columns * 2 bytes = 16-byte row stride.

## First consumer / downstream staging

- `0x96C7E` stores selected `B422` value (s16) to `0xFFFF2898` (`unk_FFFF2150 + 0x748`). This is the first RAM staging write for the WO98 target value.
- Sibling surfaces stored in same block: `B5A2 -> 0xFFFF289E` (`0x96C4C`), `B522 -> 0xFFFF289C` (`0x96C62`), `B4A2 -> 0xFFFF289A` (`0x96C76`).
- Selected row/col indices stored: `GBR(0xFFFF9C10)+8 = 0xFFFF9C18` (row-search-1 index, from FEA0 scan) at `0x96B50`; `GBR+9 = 0xFFFF9C19` (row-search-2 index, from FEA0 scan) at `0x96C0A`; `GBR+0xA = 0xFFFF9C1A` (col-search index, from FD9C scan) at `0x96C2C`.
- Downstream consumers of `0xFFFF2898` are **not** traced in this WO (first consumer = the staging store itself is identified; broader consumer chain is out of scope / not required by this WO's acceptance text). No consumer claim beyond the staging write is made.

## Query-source RAM producers (bounded)

The three axis-query values used by the selection loops are RAM-resident:

| Query (loop) | RAM source | Width | Producer evidence (this trace) |
|---|---|---:|---|
| Row-search 1 (FEA0) | `word[0xFFFF1D42]` (`0xFFFF1D12 + 0x30`) | u16 (`extu.w`) | **Unresolved in this WO.** No defining word write to `0xFFFF1D42` was found by listing pattern scan for `mov.w ..., @(h'30,r*)` / direct symbol; the address sits in `unk_FFFF1D12` region (many refs to base `0xFFFF1D12`, but the specific +0x30 word producer was not isolated). Bounded negative: producer not identified within this trace's scan. |
| Row-search 2 (FEA0) | `word[0xFFFF1D42]` (`0xFFFF1D12 + 0x30`) | u16 | Same unresolved source as row-search 1 (same address read at `0x96BEE`). |
| Col-search (FD9C) | `word[0xFFFF85B2]` (`0xFFFF859C + 0x16`) | u16 (`extu.w`) | Loaded at `0x96A12/0x96A14` in same function (`r13` held `0xFFFF859C` at `0x96A00`/`0x96A12` context; literal `word_96A78 = h'859C`). Producer not traced in this WO (out of target scope). |

## Alternatives / branch conditions

- Row-search 1: `bf loc_96B48` exits when `query < axis[r4]`; else increments while `r4 < 7` (`cmp/ge r10/r13-limit`, `bf loc_96B30`). Bound: max 8 entries.
- Row-search 2: same shape over `FEA0` with index `r13`, limit `r10=7`, exits at `bf loc_96C08`.
- Col-search: same shape over `FD9C` with index `r4`, limit `r10=7`, exits at `bf loc_96C28`.
- No alternate table base, no indirect base, no runtime-selected table pointer for `0xB422` observed in this block; table base is an immediate literal (`off_96E3C = .data.l h'000B422`). `sub_969C2` itself has an early branch on `GBR+4` / `GBR+3` (`0x96A50/0x96A5C`) affecting local counters/state but not the table-base selection; the B422 read occurs later in the same linear body (not inside those conditional counter branches).
- `sub_96918` (same file region, `GBR=0xFFFF2150`) computes/stores `FFFF22C0`/`FFFF28F6` values but does not write `0xFFFF1D42` or `0xFFFF85B2` and does not reference `0xB422`.

## Unresolved boundary (explicit)

- The producer(s) of `word[0xFFFF1D42]` (row-axis query for both FEA0 searches) are **not identified** here; only the read site and width/compare semantics are proven.
- The producer of `word[0xFFFF85B2]` (col-axis query) is **not traced** here.
- Downstream consumers of `0xFFFF2898` beyond the staging store are **not traced**.
- No physical name/unit/semantic role is assigned to `0xB422`, its axes, or the staged RAM values.

## Evidence handling notes

- SH-2 delay slots respected: `bra loc_96BEC` executes `mov #h'30,r0` in delay slot (`0x96B90`); `bf/s loc_96964` executes `mov.b r0,@(h'C,r4)` (`0x9695C`) in delay slot; `jsr @r2` sites use `nop`/arg in delay slots as shown.
- Pointer literals distinguished from reads: `off_96E3C` is a literal table base loaded into `r14` (not a RAM read of the table contents); actual table content read is `mov.w @(r0,r14),r6` at `0x96C7A`.
- No XML edits. No donor semantics.
