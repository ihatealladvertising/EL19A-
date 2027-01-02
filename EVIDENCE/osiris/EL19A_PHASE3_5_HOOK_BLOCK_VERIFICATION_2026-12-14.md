# EM43A→EL19A Phase 3–5 hook block verification (read-only)

**Date:** 2026-12-14
**Scope:** EM43A-to-EL19A patch porting only. RECORD_ONLY. No ROM, LST, CONTROL, side, calibration, finding or tool change.
**Target:** `VERSA f501.bin`, 1,048,576 bytes, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 0. Inputs: seven named files are missing

| Requested | State |
|---|---|
| `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_15_V32_MASS_UPDATE.lst` | absent |
| `EVIDENCE/osiris/EM43A_EL19A_PHASE3_5_HOOK_DESIGN_SPEC_2026-12-14.md` | absent |
| `EVIDENCE/osiris/EM43A_EL19A_PHASE1_PHASE2_HOOK_DESIGN_SPEC_2026-12-14.md` | absent |
| `EVIDENCE/osiris/EL19A_DIAG_DISPATCH_SCI1_TX_HOOK_ALIGNMENT_2026-12-14.md` | absent |
| `EVIDENCE/osiris/EM43A_EL19A_POC_HOOK_PLACEMENT_INSPECTION_2026-12-13.md` | absent |
| `EVIDENCE/osiris/EL19A_ROM_INTEGRITY_ENFORCEMENT_2026-12-13.md` | absent |
| `EVIDENCE/osiris/EL19A_STACK_FRAME_SP_ANALYSIS_2026-12-13.md` | absent |
| `EVIDENCE/tmp_lst/EL19A.lst` | absent |

The only listing is `EL19A-/out/wo90063/el19a.lst`: 509,428 lines, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (the WO90256 pinned hash). All numbers below come from it and from the ROM bytes.

**Cross-check target actually available:** `EVIDENCE/osiris/EL19A_PHASE3_5_CAVE_POINTER_CHECKSUM_SPEC_2026-12-14.md`. It is not the file the brief names, but it is the only Phase 3–5 design note in the folder. I compared against it and found **two errors in it** (§3).

## 1. Instruction and literal-pool audit of the block

Tool: `EL19A-/out/verify_708e0_block.py` (scratch; parses the listing, decodes opcodes, checks delay slots and PC-relative targets).

| Measurement | Result |
|---|---|
| Audited window | `0x70620` (label `sub_70620`, line 228422) … `0x70B60: 6D F6` `mov.l @r15+,r13` (line 229242). The window holds `sub_70620`, its wrapper `loc_706B6`, the dispatcher body and their pools; the next function starts at `sub_70B62` (line 229244) |
| Records parsed (code + data + labels) | 580 |
| Code instructions | 475, address range `0x070620–0x070B60` |
| Branch/jump instructions with a broken or missing delay slot | **0** |
| `mov.l @(disp,PC),Rn` loads | 97 |
| Load target outside the audited window | 1: `0x70B52: mov.l off_70BA4,r2 ; h'ACBCE` → slot `0x70BA4`, which belongs to the next function `sub_70B62` (line 229244). Correct, not a fault |
| Pool words in window | 93, **0 misaligned** |
| `r15`/`PR`/`SR`/`GBR`/`MACL` uses | listed in §1.3 |

### 1.1 The call site, byte for byte

```
0x708D8  00 09      nop                     ; delay slot of sub_98A36 call
0x708DA  D2 73      mov.l off_70AA8,r2      ; 0x00098A36
0x708DC  42 0B      jsr   @r2
0x708DE  00 09      nop
0x708E0  D2 72      mov.l off_70AAC,r2      ; 0x00098A60
0x708E2  42 0B      jsr   @r2
0x708E4  00 09      nop
0x708E6  D2 72      mov.l off_70AB0,r2      ; 0x00098A70
0x708E8  42 0B      jsr   @r2
0x708EA  00 09      nop
```
Listing lines 228821–228829. ROM bytes at `0x708D8–0x708EB` read `00 09 D2 73 42 0B 00 09 D2 72 42 0B 00 09 D2 72 42 0B 00 09`.

- The call is `mov.l` from the literal pool plus `jsr @r2`; the delay slot is `nop`.
- Only `r2` is used at this site. `r2` is caller-saved, so the callee may clobber it; the dispatcher reloads `r2` for every following call.
- The site touches **no** `r15`, `PR`, `SR` or `GBR`. So the callee alone decides what to preserve.

### 1.2 The pool entry

| Address | Bytes | Value | Listing |
|---|---|---|---|
| `0x70AA8` | `00 09 8A 36` | `0x00098A36` | line 229114–229115 |
| `0x70AAC` | `00 09 8A 60` | `0x00098A60` | line 229117–229118 |
| `0x70AB0` | `00 09 8A 70` | `0x00098A70` | line 229120–229121 |

ROM bytes `0x70AA4–0x70AB7` = `00 09 86 32 00 09 8A 36 00 09 8A 60 00 09 8A 70`. `0x70AAC mod 4 = 0`, so the slot is 4-byte aligned and is a legal `mov.l` literal.

The data block for this section runs `0x709D2–0x70B28` (words `0x709D2–0x709D7`, then `.data.l` from `off_709D8`; last pool label `off_70B28` at line 229210). Code resumes at `loc_70B2C` (`0x70B2C`, line 229213). The last instruction before the block is `0x709D0: 00 09` `nop`, the delay slot of the preceding `bra`. So `0x70AAC` is 0xDA into the block, with no instruction overlap.

`0x98A60` = `00 0B 00 09` (`rts`, `nop`), label `nullsub_7` at line 331304.

### 1.3 Frame, `PR`, `SR`, `GBR`

Corrected picture — the call reaches `0x708E0` through **two** frames, not one:

| Step | Address | Instruction | SP effect |
|---|---|---|---|
| Wrapper entry | `0x706B6` (`loc_706B6`, line 228507) | `sts.l pr,@-r15`, `sts.l macl,@-r15`, `stc.l gbr,@-r15` | −12 → `0xFFFF7FF0` |
| Wrapper locals | `0x706C0` | `add #0xFFFFFFF0,r15` | −16 → `0xFFFF7FE0` |
| Dispatcher entry | `0x70620` (`sub_70620`, line 228422) | `mov.l r14,@-r15`, `sts.l pr,@-r15`, `sts.l macl,@-r15`, `stc.l gbr,@-r15` | −16 → **`0xFFFF7FD0`** |
| Dispatcher exit | `0x706B0–0x706B4` | `lds.l pr`, `rts` / `mov.l @r15+,r14` | back to `0xFFFF7FE0` |
| Wrapper exit | `0x7074C–0x70754` | `add #0x10,r15`, `ldc.l gbr`, `lds.l macl`, `lds.l pr`, `rts` | back to `0xFFFF7FFC` |

- `sub_70620` itself uses exactly **16 bytes** (four 4-byte pushes) and has no `add #imm,r15` anywhere in `0x70620–0x70B60`. The "16B frame" claim is **true for `sub_70620` only**.
- At the `0x708E0` call the live SP is `0xFFFF7FD0`, i.e. 44 bytes below `0xFFFF7FFC`, assuming the wrapper is entered with the reset SP `0xFFFF7FFC`.
- `PR` at the hook is `0x708E6`; `GBR` is `0xFFFF1054` (set at `0x70628–0x7062A`); `MACL` holds the last `mul.l` result and is saved by both frames.
- `SR`: the wrapper copies `SR` bits 4–7 to `@r15` (`0x706D8–0x706E0`), restores them at `0x7073E–0x70746`, and the dispatcher body does not touch `SR` except through callees. So `SR` at the hook is the live value, and the hook must not leave it changed.

## 2. Callers, cross-references and cadence

ROM-wide searches (all 4-byte-aligned reads, plus `grep` of the listing):

| Target | References |
|---|---|
| `0x708E0` | exactly 1, and it is the instruction itself (line 228823). **No branch, call, table or literal points at `0x708E0`.** It is reachable only by fall-through from inside `sub_70620`. |
| `off_70AAC` / `0x70AAC` | exactly 1 reference, the `mov.l` at `0x708E0` (line 228823) plus its definition at line 229117. No other reader. |
| `0x98A60` / `nullsub_7` | exactly 1 pointer in the image, the pool word at `0x70AAC`. No other user of the stub. |
| `sub_70620` / `0x70620` | exactly 1 code reference: `bsr sub_70620` at `0x70748` (line 228587), inside `loc_706B6`. No pointer to `0x70620` exists in the image. |
| `0x706B6` | exactly 1 dword in the image: `0x21A10` = `0x000706B6`. No code reference. |

### 2.1 How execution reaches the block (proved part)

`0x21A10` sits in a table of code pointers that starts at `0x21980` and ends at `0x21A63`, inside the ATU31_IMI3A handler (`0x2040C–0x2249E`). Nearby slots:

| Slot | Value | Points to |
|---|---|---|
| `0x219B4` | `0x0002B31E` | code that calls `sub_BE352` (Mechanism B) |
| `0x21A0C` | `0x00070788` | `loc_70788`, re-entry into the dispatcher body |
| `0x21A10` | `0x000706B6` | `loc_706B6`, the wrapper that runs the whole dispatcher |
| `0x21A58` | `0x0002131C` | `loc_2131C`, Mechanism A |
| `0x21A64` | table start | loaded as `off_20B20` at `0x20986` (line 21194) |

The chain is therefore: pointer table slot `0x21A10` → `0x706B6` → `bsr 0x70620` → fall-through to `0x708E0` → `jsr 0x98A60`.

### 2.2 `UNRESOLVED` items

- **Trigger and cadence:** no 32-bit pointer to the table base `0x21980` exists anywhere in the image; the only table pointer is `0x21A64` (`off_20B20`, used at `0x20986`), which is one table later. How slot `0x21A10` is indexed, and how often, is **not established**.
- **Scheduler period / source:** **UNRESOLVED**. No code in the listing sets a period for this slot.
- **ATU31 / TRAPA62 callback depth:** the containing handler is `INT_ATU31_IMI3A`, but whether a second interrupt can nest at the `0x708E0` call is **UNRESOLVED**.
- **`dword_8220`, `byte_8444`:** used only as GBR-relative flags elsewhere; no relation to this block was found. **UNRESOLVED.**
- **`sub_71F74(0x62)`:** called at `0x21696` inside Mechanism C, not from the dispatcher. **UNRESOLVED.**

## 3. Two corrections to the existing Phase 3–5 note

1. **Stack pointer.** `EL19A_PHASE3_5_CAVE_POINTER_CHECKSUM_SPEC_2026-12-14.md` §1.4 states SP at the hook is `0xFFFF7FEC`. That ignores the wrapper `loc_706B6`. Correct value: **`0xFFFF7FD0`** (44 bytes below `0xFFFF7FFC`). The 16-byte figure describes `sub_70620` alone.
2. **Call path.** That note §2.3 says the outer caller of `sub_70620` was not visible. It is visible: `loc_706B6` at `0x706B6`, reached from the pointer table slot at `0x21A10`. The scheduler above the table is still unknown.

Everything else in that note matches what I re-measured: pool value `0x00098A60`, `nullsub_7` at `0x98A60`, 4-byte-aligned slot, and the `mov.l`/`jsr`/`nop` sequence.

## 4. Conflict check for redirecting `off_70AAC` to `0x000C2CD0`

| Check | Result |
|---|---|
| Does any instruction overlap `0x70AAC`? | **No.** It is pool data; the last instruction is `0x709D0: nop` and the data block starts at `0x709D2`. |
| Is the slot 4-byte aligned and in `mov.l` range of `0x708E0`? | **Yes** (+0x1CC, inside the 1,020-byte range). |
| Does any other code read `0x70AAC`? | **No.** One reader only. |
| Does anything else call or point at `0x98A60`? | **No.** Replacing the slot orphans `nullsub_7`; nothing loses behavior. |
| Does the redirect change the frame, `PR`, `SR` or `GBR`? | **No.** Same `jsr` site, same `PR` = `0x708E6`, same frame. |
| Is `0x70AAC` inside the Mechanism A window `0x8204–0xFFFFF`? | **Yes**, so the XOR and SUM slots `0x99DC`/`0x99E4` must be recomputed. |
| Is `0x70AAC` inside `0x2040C–0x2249E` (Mechanism C)? | **No.** C is unaffected. |
| Is the cave `0x0C2CC8–0x0CFFFF` inside the A window? | **Yes**, so the cave bytes also change the A checksum. |
| Is the cave inside the C region? | **No.** |
| Does the dispatcher or wrapper touch `0xFFFF832C–0xFFFF83A7`? | **No.** It uses GBR `0xFFFF1054` (`0x7062A`) and GBR `0xFFFF1C6C` (`0x706BC`). The whole range `0xFFFF832C–0xFFFF83A7` is `UNDEFINED .res.b` and unreferenced (e.g. `0xFFFF832C` at line 474677). |
| Does the patch touch `0x2040C–0x2249E`? | **No.** But note that the pointer table which reaches the dispatcher (`0x21980–0x21A63`) lies **inside** that region, so the C checksum covers the very slot `0x21A10` that calls the hook. Leave that region alone. |

**No conflict found** between the redirect and the surrounding code, the cave, the guard range, or the checksum constraints.

## 5. Confirmed vs UNRESOLVED

**Confirmed by execution-free measurement:**
- 475 instructions, 0 delay-slot faults, 93 pool words, 0 misaligned, 97 PC-relative `mov.l` loads (1 target in the next function's pool, correct).
- `sub_70620` = `0x70620–0x70B60`, 16-byte own frame, no `r15` adjust.
- Wrapper `loc_706B6` adds 28 bytes before the call; SP at the hook is `0xFFFF7FD0`.
- One reader of `0x70AAC`; one pointer to `0x706B6`; one `bsr` to `0x70620`; zero pointers to `0x708E0`; zero other users of `0x98A60`.
- The redirect changes nothing but one 4-byte pool word.

**UNRESOLVED:**
- Which code indexes the `0x21980` table, and the resulting cadence and period.
- ATU31/TRAPA62 nesting depth at the hook.
- `dword_8220`, `byte_8444` state at the hook.
- Any `sub_71F74(0x62)` interaction with this block.
- Independent full-sweep replay of `0x99DC`/`0x99E4` (not run here).
