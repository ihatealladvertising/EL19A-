# EL19A Phase 3–5 cave / pointer / checksum design specification (read-only)

**Date:** 2026-12-14
**Scope:** EM43A-to-EL19A patch porting only. RECORD_ONLY. No ROM, LST, CONTROL, side, calibration, finding or tool change.
**Target image:** `VERSA f501.bin`, 1,048,576 bytes (0x100000), FID `8CMCKRN5`, SH705822N, big-endian.
**Target decoded SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (recomputed from the working-tree file, matches WO90256).

## 0. Source inventory and one blocking identity finding

**Requested but not present in this workspace (checked by name and by `git log --all --name-only`):**

| Requested file | State |
|---|---|
| `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_15_V32_MASS_UPDATE.lst` | absent |
| `EVIDENCE/osiris/EL19A_ROM_INTEGRITY_ENFORCEMENT_2026-12-13.md` | absent |
| `EVIDENCE/osiris/EL19A_DIAG_DISPATCH_SCI1_TX_HOOK_ALIGNMENT_2026-12-14.md` | absent |
| `EVIDENCE/osiris/EM43A_EL19A_POC_HOOK_PLACEMENT_INSPECTION_2026-12-13.md` | absent |
| `EVIDENCE/osiris/EL19A_GBR_REACH_HOLE_ANALYSIS_2026-12-13.md` | absent |
| `EVIDENCE/osiris/EL19A_STACK_FRAME_SP_ANALYSIS_2026-12-13.md` | absent |
| `EVIDENCE/osiris/EL19A_ROM_CHECKSUM_RIPEMD_CROSSCHECK_2026-12-13.md` | absent |
| `EVIDENCE/tmp_lst/EL19A.lst` | absent (no `tmp_lst` directory) |

**The only EL19A listing in the workspace** is `EL19A-/out/wo90063/el19a.lst`:
- 27,045,080 bytes, 509,428 lines.
- SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- That hash is exactly the **WO90256 pinned LST hash** (`CONTROL/WO90256.md`, line 34), so this is the pinned baseline, not a differently named V32 file.
- Its own banner (lines 9–11) reads `V3 NEXT6.15 — V32 MASS ANNOTATION UPDATE (2026-11-07)`.

**Consequence:** every fact below comes from the pinned baseline listing plus the ROM bytes. Nothing could be cross-checked against the six named evidence notes. Items that those notes would normally settle are marked `UNRESOLVED` and are not guessed.

`CONTROL/WO90256.md` forbids ROM/LST/XML/A2L edits and M4R donor evidence, and requires base/register provenance for each access. `side/*.txt` were read only to confirm they hold ignition-tuning forum text and a scan dump; none is used as evidence here. Both boundary rules are met.

---

## 1. ROM cave layout, 0x0C2CC8–0x0CFFFF, entry 0x0C2CD0

### 1.1 Verified ground truth

| Fact | Evidence |
|---|---|
| `0x0C2CC8–0x0CFFFF` is 54,072 bytes, **all 0xFF** (54,072 × 0xFF, zero 0x00) | ROM bytes read directly |
| The listing **does** cover the code up to the cave mouth and then stops: last instruction `0x0C2CBE: 68 F6` `mov.l @r15+,r8` / `0x0C2CBC: 00 0B` `rts` (line 439515) | listing 439405–439516 |
| Last data before the cave: `off_C2CC0` = `0x0C2CC0: 00 01 5D 6C` = `dword_159B4+h'3B8`; `off_C2CC4` = `0x0C2CC4: 00 02 24 5C` = `sub_2245C` (lines 439518–439522) | listing + ROM bytes |
| After `0x0C2CC4` the listing emits one reserved run `0x0C2CC8: FF FF …` (line 439523) and then resumes at `dword_D0000` (line 439525). No instruction is decoded inside `0x0C2CC8–0x0CFFFF` | listing 439523–439525 |
| Entry `0x0C2CD0` is 4-byte aligned (0xC2CD0 mod 4 = 0) | arithmetic |
| `0x0C2CC8–0x0C2CCF` (8 bytes) are free and stay free in this design | ROM bytes |

The cave is inside the checksum window of Mechanism A (0x8204–0xFFFFF, §3), so **every byte written there changes both the XOR and the SUM value**.

### 1.2 Layout rules (SH-2, mandatory)

1. **Instruction alignment:** instructions are 2 bytes. A branch or `jsr` target must be 2-byte aligned; `0x0C2CD0` is 4-byte aligned, which satisfies every case.
2. **Delay slots:** every `bra`, `bf`, `bt`, `bf/s`, `bt/s`, `bsr`, `jsr`, `jmp` has one delay slot that always executes. Never end a pool or a block on a branch; put `nop` (`00 09`) in the slot, as the existing dispatcher does at 0x708E2/0x708E4.
3. **Literal pool range:** `mov.l @(disp,PC),Rn` has an 8-bit `disp` and reads `(PC+4) & 0xFFFFFFFC + disp*4`, so a literal must be **at most 1,020 bytes ahead** of the instruction. `mov.w @(disp,PC)` reaches 510 bytes; `mova @(disp,PC),r0` 1,020 bytes. **One pool at the end of the cave cannot serve the whole function.** Use one 4-byte-aligned pool per ≤1 KB band.
4. **Pools are data, never fall-through:** place each pool after a `bra`/`rts` and jump over it. Do not let execution enter a pool.
5. **Pool alignment:** `.data.l` entries must be 4-byte aligned (the listing pads with `.align 4`, e.g. at 0x216D2, line 23321). A misaligned literal loads rotated garbage on SH-2.
6. **No self-modifying writes into the cave at run time.** The region is ROM.

### 1.3 Concrete band layout (reserved, code not yet written)

54,072 bytes from 0x0C2CD0 to 0x0CFFFF. Reserve one pool per band:

| Band | Range | Content |
|---|---|---|
| 0 | `0x0C2CD0–0x0C2CFF` | 48 B: prologue (`mov.l rN,@-r15` ×4, `sts.l pr,@-r15`, `stc.l gbr,@-r15`) + entry block |
| head pad | `0x0C2CC8–0x0C2CCF` | stays `FF`; do not use, it keeps the cave mouth aligned and the `rts` at 0x0C2CBE is 8 bytes before it |
| 0 pool | `0x0C2D00–0x0C2D2F` | 4-byte-aligned literals used by band 0; reachable from any PC ≤ 0x0C2CFF |
| 1…51 | `0x0C2D30–0x0CFFBF` | 51 further 1,020-byte-max bands, each: code, then aligned pool, then branch over the pool |
| tail | `0x0C2FFC0–0x0CFFFF` | 64 B reserved: final block, `rts` + `nop` in the delay slot |

Rules that make the bands safe: no band may contain more than 1,020 bytes between a `mov.l @(disp,PC)` and its literal; each band starts 2-byte aligned; each pool starts 4-byte aligned; the last instruction before a pool is `bra` with `nop` in the delay slot.

### 1.4 Stack frame and SP

- At `0x708E0` the dispatcher runs on a **16-byte frame**: `sub_70620` pushes exactly `r14`, `PR`, `MACL`, `GBR` (`0x70620–0x70626`, lines 228423–228429) and never adjusts `r15` again (no `add #imm,r15` anywhere in 0x70620–0x70AC0).
- With SP entry `0xFFFF7FFC`, SP at the hook call is **`0xFFFF7FEC`**.
- The hook must: keep an even count of 4-byte pushes/pops, restore SP exactly, preserve `r8–r14`, `PR` and `GBR` if it uses them, and never read below its own frame.
- `MOVML`-style wide saves are not used, so a 4-byte-aligned SP is guaranteed. A 32-bit access to `@r15` is therefore safe.

### 1.5 Register and GBR state at the hook

- Caller-saved and free to clobber: `r0–r7`.
- Must be preserved: `r8–r14` (the dispatcher keeps live values in them), `PR` (it holds 0x708E6), `GBR`.
- `GBR` is set to `0xFFFF1054` at `0x70628–0x7062A` and every callee that uses it saves and restores it (`0x21408`, `0x2147E`, `0x21576`, `0x215A0`, `0x215D0`…). The hook should still save `GBR` itself rather than trust the chain.
- `SR` is live: `sub_21642` masks `SR` bits 4–7 and restores them (`0x21660–0x21672`), so interrupts are enabled here. The hook must not leave `SR` changed.

### 1.6 RAM 0xFFFF832C–0xFFFF83A7 (guard / staging)

- The listing maps this range as **`UNDEFINED .res.b 1`**, one byte per line, all `FF`; `0xFFFF832C` is line 474677.
- No instruction in the listing references `0xFFFF832C–0xFFFF83A7`. The nearest live references are `0xFFFF83AC` and `0xFFFF83AE` (lines 570, 1411, 1485, 1551, 1609…).
- So the hook must not write 0xFFFF832C–0xFFFF83A7: no owner is recorded, and the range is undefined in the map. **`UNRESOLVED`:** the "guard/staging" role named in the brief cannot be confirmed from the listing or from any present note. Do not rely on this range for state, and do not assume a guard object exists there.

### 1.7 Entry contract for 0x0C2CD0

- Reached by `jsr @r2` from `0x708E2`; the delay slot at `0x708E4` is `nop`.
- Must be a normal function: save what it uses, return with `rts` and `nop` in the slot.
- Return address in `PR` is `0x708E6` (the next dispatcher call is `nullsub_9` at `0x708E6–0x708EA`).
- Arguments: none are set up by the dispatcher (`r0–r7` hold whatever the previous callee left). Do not read arguments.

---

## 2. `off_70AAC` pointer update and dispatcher interaction

### 2.1 Exact current state (closed)

| Item | Value | Evidence |
|---|---|---|
| Dispatcher call site | `0x708E0: D2 72` `mov.l off_70AAC,r2`; `0x708E2: 42 0B` `jsr @r2`; `0x708E4: 00 09` `nop` | listing line 228823–228825; ROM `d2 72 42 0b 00 09` |
| Literal pool entry | `0x70AAC: 00 09 8A 60` = `0x00098A60` | listing lines 229117–229118 |
| Target | `nullsub_7` at `0x98A60`: `00 0B` `rts`, `00 09` `nop` | listing lines 331304–331306; ROM `00 0b 00 09` |
| Pool alignment | `0x70AAC` is 4-byte aligned (0x70AAC mod 4 = 0) | arithmetic |
| Neighbours | `0x70AA8 → 0x00098A36`, `0x70AB0 → 0x00098A70`, both `nullsub`-class stubs | listing 229112–229124 |
| Containing function | `sub_70620`, entry line 228422; frame 16 B; prologue pushes `r14, PR, MACL, GBR` only | listing 228422–228429 |
| Execution position | runs between the `sub_98A36` call (`0x708DC`) and the `nullsub_9` call (`0x708E6`) | listing 228819–228829 |

### 2.2 The update

- Write `0x000C2CD0` as one big-endian 32-bit word at `0x70AAC`: bytes `00 0C 2C D0`.
- Keep it 4-byte aligned and keep it a `mov.l`-loadable literal: the `mov.l @(disp,PC)` at 0x708E0 reaches this address (0x708E0 → 0x70AAC is +0x1CC, inside range).
- No size change: the pool slot stays 4 bytes, so `off_70AB0` and later entries do not move.
- This is a ROM write inside the Mechanism A window, so it forces a checksum recomputation (§3).
- Do not patch the `jsr` site; the pointer swap is the whole change. The call sequence, `PR` value and frame stay identical.

### 2.3 Caller and scheduler assumptions

- `r0–r7`, `r8–r14`, `PR`, `GBR`: same rules as §1.5. The hook is a drop-in replacement for a 4-byte stub, so it must be equally transparent.
- The dispatcher body re-enters itself: the only reference to `0x70620` in the listing is `bsr sub_70620` at `0x70748` (line 228587), inside the same body. The outer caller (interrupt or vector entry) is not visible in this listing. **`UNRESOLVED`:** the scheduler period and source.
- **`UNRESOLVED`:** ATU31 / TRAPA62 callback depth. Nothing in the listing establishes how many dispatcher passes are nested when the hook runs.
- **`UNRESOLVED`:** `dword_8220` and `byte_8444` semantics. Both are used only as GBR-relative flags/bytes (e.g. `0x291A`, `0x34D4`), and no present note states what they gate.
- **`UNRESOLVED`:** the `sub_71F74(0x62)` purpose. It is called at `0x21696` with `r4 = 0x62`, inside Mechanism C, after `SR` bits 4–7 are copied and restored; the call's semantics are not documented in the listing.

---

## 3. Checksum recomputation at `0x99DC` and `0x99E4`

### 3.1 Slot facts (verified)

| Slot | Address | Current value | Aligned |
|---|---|---|---|
| XOR accumulator result | `0x99DC` | `0x4A7ADC08` (`4A 7A DC 08`) | 4-byte |
| SUM accumulator result | `0x99E4` | `0x73560FFE` (`73 56 0F FE`) | 4-byte |

Surrounding ROM: `0x99D0: 0000DAC0`, `0x99D4: 0000DAC0`, `0x99D8: 000B85C4`, `0x99DC: 4A7ADC08`, `0x99E0: 00C0B022`, `0x99E4: 73560FFE`, `0x99E8: 002D82D8`, `0x99EC: 0012BFFF`.

Slot addresses come from the literal pool: `off_21568` at `0x21568` = `.data.l dword_99CC+h'10` = `0x000099DC` (listing line 23161–23163); the SUM slot is `+8`, i.e. `0x99E4`, loaded as `mov.l @(8,r4),r6` at `0x214B8`.

### 3.2 Mechanism A — `loc_2131C`, full-window XOR and SUM

| Step | Address | Instruction | Effect |
|---|---|---|---|
| A1 | `0x21366–0x21374` | `mov.l r9..r14,@-r15`, `sts.l pr`, `stc.l gbr` | saves 9 words |
| A2 | `0x21376–0x21378` | `mov.l off_21560,r0` (`0xFFFF2150`); `ldc r0,gbr` | GBR base |
| A3 | `0x2137C` | `mov.l @(0x2B4,gbr),r0` → `0xFFFF2404` | ROM cursor |
| A4 | `0x2137E` | `mov.w word_21438,r5` = `0x5E6C` | window size 24,172 bytes per call |
| A5 | `0x21380` | `mov.l @(4,r9),r11`, `r9 = 0x13B44` → `*(0x13B48)` = `0x000FFFFF` | clamp |
| A6 | `0x21384–0x2138E` | `r4 = min(start+0x5E6C, 0x100000)` | window end (`mov #0x10; shll16` = 0x100000) |
| A7 | `0x21396`, `0x2139C` | `r14 = *(0x8D8,gbr)` = `0xFFFF2A28`; `r7 = *(0x7C4,gbr)` = `0xFFFF2914` | SUM and XOR running values |
| A8 | `0x213A6–0x213C4` | loop, `r6 += 4` | see skip list |
| A9 | `0x213BA–0x213BE` | `mov.l @r6,r2`; `xor r2,r7`; `add r2,r14` | accumulate |
| A10 | `0x213CC`, `0x213D2` | store `r7→0xFFFF2914` (XOR), `r14→0xFFFF2A28` (SUM) | write-back |
| A11 | `0x213C6–0x213D2` | `r11 = *(0x13B48)+1 = 0x100000`; `cmp/eq r11,r6` | last window? |
| A12 | `0x213D4–0x213E2` | `bsr sub_2149E`, `sub_214D0`, `sub_214F4`, `sub_21510`, `sub_2147C`, `sub_21526` | verify + publish |
| A13 | `0x213F2` | `mov.l r0,@(0x2B4,gbr)` | cursor = next window |
| A14 | `0x213F4–0x21404` | restore 9 words, `rts` | return |

**Skip test inside the loop (A8):**

| Compare | Address | Value |
|---|---|---|
| `cmp/eq r6,r5` | `0x213A6` | `r5 = 0x99DC` → skip |
| `r2 = r5+8` | `0x213AA–0x213B0` | `0x99E4` → skip |
| `cmp/eq r13,r6` | `0x213B2` | `r13 = 0x8200` → skip |
| `cmp/eq r12,r6` | `0x213B6` | `r12 = 0x20000` → skip |

So the swept set is `{0x8204 … 0xFFFFF}` in 4-byte words, **excluding** `0x99DC`, `0x99E4`, `0x8200` and `0x20000`. The `0x8200` skip is dead code while the cursor stays ≥ 0x8204; keep it anyway.

`0x13B44` holds `0x00008204` and `0x13B48` holds `0x000FFFFF` (line 19420); `0x13B3C` holds `.data.l INT_ATU31_IMI3A` = `0x0002040C` (line 19414) and `0x13B40` holds `.data.l off_2249E` = `0x0002249E` (line 19417) — see §3.4.

**Verification (A12 → `sub_2149E`, `0x2149E–0x214CE`):**
- `r5 = *(0x7C4,gbr)` (XOR), `r6 = *(0x99DC)`. Not equal → `or #8` into `byte_FFFF3581`.
- Else `r6 = *(0x99E4)`, `r5 = *(0x8D8,gbr)` (SUM). Equal → `and #0xF7` (clear bit 3).
- So **bit 3 of `0xFFFF3581` is the integrity-fail flag**: set = mismatch, clear = match. `sub_214D0` then reads `0xFFFF3577` and that flag to raise the diagnostic.

### 3.3 Mechanism B — `sub_BE352`, two passes

1. **16-bit pass** `0xBE754–0xBE780`: `cmp/hi r14,r6` with `r14 = 0x5FFF`; skip word if `r6 == 0x5FFE`; also skip if `r6 == 0x6EFE`; else `mov.w @r6,r2; add r2,r4` (`0xBE75C–0xBE760`, `0xBE766–0xBE76A`). Constants `word_BE77C = 0x5FFE`, `word_BE77E = 0x6EFE` at lines 428368–428371.
2. **32-bit pass** `0xBE782–0xBE7AC`: skips `0x99DC`, `0x99E4`, `0x8200` and `0x20000` (`0xBE782–0xBE794`), then `xor` into `*(0x7C0,gbr)` and `add` into `*(0x8C4,gbr)` (`0xBE798–0xBE7AC`). Same skip set as Mechanism A, different RAM accumulators (`0xFFFF2910`, `0xFFFF2A14`).

### 3.4 Mechanism C — `sub_21574` / `sub_215C6` / `sub_21642`, region 0x2040C–0x2249E

- Region limits come from `0x13B3C` = `.data.l INT_ATU31_IMI3A` = `0x0002040C` (line 19414) and `0x13B40` = `.data.l off_2249E` = `0x0002249E` (line 19417). **The C region is the ATU31_IMI3A interrupt handler**, not an anonymous code block.
- `sub_21574` (`0x21574–0x215A2`) seeds the cursor `*(0x60C,gbr)` = `0xFFFF275C` with `*(0x13B3C)` = `0x2040C` (`0x2157C–0x21584`), passes the length `0x2249E − 0x2040C = 0x2092` to `sub_21BE4` (`0x21586–0x2158E`), and writes `0x13` to `*(0x618,gbr)` = `0xFFFF2768` (`0x21590–0x2159A`).
- `sub_215C6` (`0x215C6–0x21640`): walks 4-byte words from `0xFFFF275C` for `0xFFFF2768` bytes (`0x215D6–0x215DE`), clamps the end to `*(0x13B40)` = `0x2249E` plus 1 (`0x215E0–0x215EC`), skips the words at `0x20404` and `0x20408` (`0x215FC–0x21606`), then `xor r2,r14` into `0xFFFF2764` (`word_216CA` = `0x614`) and `add r2,r7` into `0xFFFF276C` (`word_216C8` = `0x61C`), storing both at `0x21614–0x21620`. On completion it calls `sub_21642` and `sub_216A0` (`0x21622–0x21628`) and resets the cursor from `*(0x13B3C)` (`0x2162A–0x21630`).
- `sub_21642` (`0x21642–0x2169E`) moves `SR` bits 4–7 to a local copy (`0x21660–0x21672`), masks `PFIOR` via `0xFFFFF748+6` (`0x21674–0x2167E`), restores them, and calls `sub_71F74` with `r4 = 0x62` at `0x21692–0x21696`.
- `0x20404` is `loc_20404` (line 20290), the code that runs just before the vector entry: `BD 50` `bsr dword_1FEA8`, `28 8C` `cmp/str r8,r8`, `73 AA` `add #0xAA,r3`, `53 32` `mov.l @(8,r3),r3`. Its two words at `0x20404` and `0x20408` are skipped by address in the C loop only; A and B do not skip them.
- `INT_ATU31_IMI3A` starts at `0x2040C` (line 20296) with `2F 06` `mov.l r0,@-r15` and ends at `locret_2249A` / `0x2249C: 60 43` (lines 24927–24929). `off_2249E` at `0x2249E` is `.data.l unk_FFFF677C` (line 24932).
- **Region 0x2040C–0x2249E starts with real code:** `0x2040C: 2F 06` = `mov.l r0,@-r15` (listing line 20297).
- **Region 0x2040C–0x2249E is inside Mechanism A's window**, and A does not skip it. Any write there changes the A XOR and SUM as well as the C value. The patch must leave it untouched, as the brief requires.

### 3.5 Exact recomputation procedure for a cave/pointer patch

Because A is a plain XOR and a plain 32-bit SUM over 4-byte words, the patch does not need a full re-sweep. Use the delta form, and use the full form only as an independent check.

**Delta form (per changed 4-byte word at ROM address `a`):**
1. Skip nothing: confirm `a` is 4-byte aligned and `a` is not in `{0x99DC, 0x99E4, 0x8200, 0x20000}`.
2. `X = X ^ old_dword[a] ^ new_dword[a]` — XOR is its own inverse, so the slot drops out.
3. `S = (S - old_dword[a] + new_dword[a]) mod 2^32` — big-endian 32-bit add, wrap allowed.
4. Repeat for every changed word, then write `X` big-endian at `0x99DC` and `S` big-endian at `0x99E4`.

**Full form (independent check):** start `X = 0`, `S = 0`; for each 4-byte word `w` at `a` from `0x8204` to `0xFFFFF` step 4 in ascending order, skip `a ∈ {0x99DC, 0x99E4, 0x8200, 0x20000}`, then `X ^= w; S += w`. Result must equal the two slots exactly.

**Worked check on current ROM:** the two slots currently hold `0x4A7ADC08` and `0x73560FFE`. Any writer must reproduce these values on an unmodified image. I did not run the full 260,000-word sweep; **`UNRESOLVED`:** independent recomputation of the current slot values.

**Order matters:** the pointer at `0x70AAC` and the cave bytes are both in the window. Compute all deltas, write the ROM changes first, then the two slots last, so the image never holds a stale pair.

### 3.6 Items the brief asks to confirm

| Item | State |
|---|---|
| `0x99DC` = XOR slot, `0x99E4` = SUM slot | **CONFIRMED** (`0x214AC–0x214BC`, `0x21458–0x2146C`, `0x213BA–0x213D2`) |
| Skip set `{0x99DC, 0x99E4, 0x8200, 0x20000}` | **CONFIRMED** in both A (`0x213A6–0x213B8`, `0x2143E–0x21456`) and B (`0xBE782–0xBE794`) |
| Sweep spans `0x8204–0xFFFFF`, clamped to `0x100000` | **CONFIRMED** (`0x13B44`/`0x13B48` table, `0x21380–0x2138E`); one window is `0x5E6C` bytes, about 17 calls per sweep |
| `0x5FFE` / `0x6EFE` are separate 16-bit slots and are unaffected | **CONFIRMED**: both are below `0x8204`, so the 32-bit pass never reads them; the 16-bit pass at `0xBE754` skips them and is not touched by this patch |
| `0x2040C–0x2249E` is real code and must stay untouched | **CONFIRMED**: it is `INT_ATU31_IMI3A` (line 20296) through `locret_2249A` (line 24927) |
| Integrity flag location | **CONFIRMED**: bit 3 of `0xFFFF3581`, set on mismatch, clear on match (`0x214C0–0x214C8`, `0x214A4`) |
| External / programmer-side check (RIPEMD, tool-side, flash-tool CRC) | **`UNRESOLVED`**: the crosscheck note is absent, and no listing code computes a RIPEMD value |
| ROM-side full-sweep equality of the current slots | **`UNRESOLVED`**: not independently recomputed here |
| Scheduler period, ATU31/TRAPA62 depth, `dword_8220`, `byte_8444`, `sub_71F74(0x62)` | **`UNRESOLVED`**: no source present |
| Guard/staging object at `0xFFFF832C–0xFFFF83A7` | **`UNRESOLVED`**: range is `UNDEFINED .res.b` and unreferenced |

---

## 4. Compliance

- Read only: the listing, the ROM and `CONTROL/WO90256.md`. No existing file was modified. No git commit, merge or push.
- New file: this note only, under `EVIDENCE/osiris/`, scoped to EM43A-to-EL19A porting.
- `CALIBRATIONS/`, `FINDINGS/`, `CONTROL/`, `side/*.txt`, ROMs, LSTs and shared tools were not written.
- Every address above is a listing line or a ROM value that I read, not a value recalled from memory.
