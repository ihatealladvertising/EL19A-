# EL19A A/F snapshot consumers and LTFT writer boundary — V4

**Date:** 2026-12-31  
**Disposition:** Additive target-evidence reconciliation; RECORD_ONLY. This V4 corrects the V3 description of `FFFF33CE` and follows its explicit snapshot readers.  
**Target:** Stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated listing source consulted:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_WO64683_64684_CHECKPOINT_2026-11-11.lst` (Library copy; instruction PCs cross-checked against the repository's corrected RAM xref).

## 1. Executive result

This pass closes the **explicit snapshot transport and its currently resolved readers** for the second `sub_55518` output. It does not identify a second persistent trim field.

- `sub_55518` writes the paired words to `FFFF33CC` and `FFFF33CE` at `0x55EFC/0x55EFE`.
- `sub_20DCE` copies those words explicitly to `FFFF33D0) and `FFFF33D2` at `0x20F62–0x20F6E`. It then calls `sub_21FFC` with a fixed `0x28)-byte length in the delay slot.
- Therefore V3's statement that `0x20F64` reads `FFFF33CE` as a dynamic copy-length field is **withdrawn**. The word is the second data member of the snapshot pair.
- The corrected RAM xref identifies two resolved readers of the snapshot second word `FFFF33D2`: `sub_56AAA@0x56F00` and `sub_8B98C@0x8BDEC`. Their paths are a callback lookup/qualification path and a monitor/counter path respectively.
- `FFFF1C82` remains a typed correction field, but the corrected xref shows only one resolved writer, its neutral initialization at `sub_51E48@0x51E84`. No adaptive writer is identified. `FFFF1C84) is read by the callback but remains undefined in the pinned RAM declaration; this does not justify promoting it to a second LTFT field.

## 2. Corrected pair transport: FFFF33CC/FFFF33CE → FFFF33D0/FFFF33D2

### 2.1 Producer

At `sub_55518`:
- `0x55EF8` loads R2=`FFFF33CC`.
- `0x55EFC` stores R12 to `[R2]` → `FFFF33CC`.
- `0x55EFE` stores R0 to `[R2+2]` → `FFFF33CE`.

This is the established two-word arbitration/result pair.

### 2.2 Snapshot copy

At `sub_20DCE`:
- `0x20F5E`: R6=`FFFF33CC`.
- `0x20F60`: R4=`FFFF33D0`.
- `0x20F62`: load first word from `[R6]` (FFFF33CC).
- `0x20F64`: load second word from `[R6+2]` (FFFF33CE).
- `0x20F66`: store first word to `[R4]` (FFFF33D0).
- `0x20F6E`: store second word to `[R4+2]` (FFFF33D2).
- `0x20F70`: call `sub_21FFC`; delay slot `0x20F72` sets R0=`0x28`, the fixed byte length for the separate `FFFFA34C → FFFFA324` copy.

The actual code makes the roles unambiguous: the read at `0x20F64` is the second pair value, immediately written to `FFFF33D2`. It is not the copy length. The `0x28)-byte copy length is an immediate.

### 2.3 V3 correction

Withdraw the V3 sentence that described `FFFF33CE` as a dynamic copy-length field in `sub_20DCE`. It was a misread of the snapshot-pair copy. Do not reuse that false interpretation.

## 3. Resolved readers of FFFF33D2

The corrected RAM xref has two resolved word-read sites for the snapshot second word.

### 3.1 Callback lookup/qualification path: sub_56AAA

- `0x56EC4` reads the first snapshot word `FFFF33D0`.
- `0x56EDC` reads `FFFF1C82`.
- `0x56F00` reads the second snapshot word `FFFF33D2`.
- `0x56F04` reads the raw UWORD at `FFFF1C84`.
- The first pair is processed through a helper selected by the stack-staged function pointer and lookup domain around `0x9C00); the second uses the paired table pointers `0x14EEC/0x14EF0`.
- The returned values are bounded against the local table endpoints and staged into the callback's GBR-relative working/status fields (including offsets `+0x62/+0x64/+0xA2/+0xA4)); further qualification follows in the same callback.

**What this establishes:** the second arbitration result participates in a separate target-side lookup/qualification calculation. It is not discarded at snapshot time.

**What it does not establish:** a direct store to `FFFF1C6E`, an adaptive write to `FFFF1C82), physical AFR/fuel units, or a typed meaning for `FFFF1C84). The pinned RAM declaration marks `FFFF1C84) undefined even though this callback reads it. Preserve it as an untyped/raw input until its writer and role are proven.

### 3.2 Monitor/counter path: sub_8B98C

- The direct caller is `sub_8B87E@0x8B956`; its delay slot stores returned R2 to `[FFFFA378+0xC50]` at `0x8B958`.
- In `sub_8B98C`, `0x8BDE8` loads R2=`FFFF33D0`; `0x8BDEC` reads the second word `FFFF33D2`.
- The routine adds the zero-extended snapshot value to U32 `[FFFF930C+4]`, applies an unsigned-overflow/saturation check, and stages the result at GBR+4 and `FFFF2150+0x8C0).
- It then calls `sub_8CF66@0x8BF96`. The existing bounded WO65065 trace establishes that `sub_8CF66` updates the separate `FFFF2150+0xA70/+0xA72` monitor-counter pair from `FFFF937C/FFFF937E), with descriptor gates and saturation. Do not claim the snapshot word itself is the source of those A70/A72 counters; the direct input to those counters is the 937C/937E pair.

**What this establishes:** `FFFF33D2` also feeds a monitor/counter processing path. The exact monitor semantics and service cadence remain unassigned.

## 4. FFFF1C82 adaptive writer boundary

The corrected `WO65803_ram_byte_bit_xref_corrected.tsv` contains:
- One resolved write to `FFFF1C82–FFFF1C83`: `sub_51E48@0x51E84`, the neutral `0x6400) initialization.
- Multiple reads, including `sub_56AAA@0x56EDC) and the downstream fuel-correction consumer `sub_706B6@0x7070A`.
- No second resolved write to the typed word.

The accompanying `WO65118_ram_byte_bit_xref_unresolved.tsv` contains no unresolved store targeting `FFFF1C82). Its nearby `FFFF1C78)-based unresolved indexed operation at `0x52AAE` is a **read** (`mov.w @(r0,r2),r5`), not a candidate writer. The other unresolved references in that region are reads at other addresses.

This narrows the search substantially but is not a global proof against an unmodelled hand-written copy, a dynamic pointer outside the resolved xref, or another callback/service path. The adaptive writer remains **unlocated**.

### 4.1 FFFF1C84 caution

The RAM declaration still marks `FFFF1C84) and following bytes undefined. The new `sub_56AAA@0x56F04` read shows that undefined does not mean never accessed. It remains an untyped UWORD input with no established writer or semantic identity. Do not label it LTFT Bank 2.

## 5. Current A/F commit register

| Edge | Result |
|---|---|
| `sub_56B3C` PI output pair → `FFFF2118/FFFF211A` | Existing controller model retained; physical units unassigned. |
| `sub_55518` first output → `FFFF33CC` → `FFFF1C6C` | Persistent STFT commit established. |
| `sub_55518` second output → `FFFF33CE` → snapshot `FFFF33D2` | Explicit transport established; two resolved downstream reader paths identified. |
| Second output → persistent STFT field `FFFF1C6E` | Not established; `FFFF1C6E` remains alignment, not a typed second STFT word. |
| `FFFF1C82` LTFT field | Typed, neutral-initialized, and consumed by downstream fuel correction. |
| Adaptive writer to `FFFF1C82` | Not located; only resolved writer is initialization. |
| `FFFF1C84) | Read in callback lookup path; still undefined/untyped, not promoted to a second LTFT field. |

## 6. Scope and next discriminator

RECORD_ONLY. No ROM bytes, LST, A2L, calibration XML/XDF, axes/scalings, calibration values, scanner/tooling, live ECU state or hardware tests were changed or used. No physical AFR, lambda, fuel-mass, injector-time, electrical or pin-level conversion is inferred.

The second arbitration result is now closed to explicit snapshot transport and its two resolved reader paths, but not to a persistent trim commit. The remaining A/F software gap is the adaptive writer to `FFFF1C82`. Next work should prioritize computed-pointer/copy paths outside the current corrected xref, starting with the existing `sub_90EA4` work-record outputs and any callback/service path that can commit into the typed field. Do not reopen PI arithmetic or infer `FFFF1C84) semantics.
