# EL19A A/F second-word and LTFT updater adjudication — V3

**Date:** 2026-12-31  
**Disposition:** Additive target-evidence reconciliation; RECORD_ONLY. This report corrects the active A/F commit-boundary interpretation where newer target-side evidence narrows the two open edges.  
**Target:** Stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive result

The two open A/F commit questions are now more tightly bounded, but neither can honestly be declared fully closed:

1. `FFFF33CE` is the second UWORD in the `sub_55518` arbitration/result pair. Existing target trace describes the pair as the two-channel/Bank-1-and-Bank-2 result pair. The callback at `loc_55264` consumes the first word and commits it to `FFFF1C6C`. The second word is snapshotted to `FFFF33D2`; no proven persistent destination from that word to `FFFF1C6E` is joined. The same RAM address is also read as a dynamic copy-length field in a separate `sub_20DCE` path, so address identity alone cannot supply a stable semantic label or a trim destination.
2. The active evidence does not support retaining `sub_915A4` as an established LTFT updater. Its inspected target path is a lookup/threshold/status helper operating through caller-supplied `FFFF97xx` work pointers. It queries `0x10984`, stages results in the work area, and copies comparator state `FFFF9728` to `FFFF976C`; its tail self-echoes the source. The tempting post-call store at `0x910EE` is to `FFFF337A`, not `FFFF1C82`. No adaptive runtime writer to the typed `FFFF1C82` field has been joined.

The typed LTFT field, neutral initialization and downstream use remain established. Its live adaptive writer remains **unresolved**.

## 2. Second arbitration word: what is and is not established

### 2.1 Producer and first-word commit

- `sub_55518` produces the UWORD pair at `FFFF33CC/FFFF33CE`; the output stores are recorded at PCs `0x55EFC` and `0x55EFE`.
- The open-loop override branch at `0x55CE8) can place unity `0x6400` into the two-member working pair under the recorded permission/state gates. The target trace describes the two output members as the two bank/channel values.
- The scheduler callback table entry at ROM `0x21960` points to `loc_55264` (inside `sub_54D1A`). That callback sets GBR=`FFFF33CC` at `0x55276–0x55278`, binds R10=`FFFF1C6C` at `0x55286`, calls `sub_55518` at `0x55306), and writes the selected/override result to `FFFF1C6C` at `0x55378/0x5537E`.
- The inspected callback continuation uses the first word at `FFFF33CC`. It does not demonstrate a corresponding store from `FFFF33CE` to `FFFF1C6E`.

### 2.2 Snapshot and context reuse

- The scheduler copy at `0x20F5E` transfers the pair `FFFF33CC/FFFF33CE` to `FFFF33D0/FFFF33D2`. This is a snapshot/copy route, not a persistent trim commit.
- Separately, `sub_20DCE)'s variable-length copy setup at `0x20F64–0x20F70` reads its runtime length from `[FFFF33CC+2]` (effective address `FFFF33CE`), then prepares source `FFFFA34C` and destination `FFFFA324` for `sub_21FFC`. The copy of the `+0x14` field occurs only if the runtime length reaches `0x18` bytes.
- This is a distinct use/context of the same scratch address. It does not prove that the PI result is itself a copy length during the arbitration callback, nor does it identify a persistent trim destination. It is a warning against assigning one permanent meaning to `FFFF33CE` from its address alone.

### 2.3 Disposition

**Established:** second arbitration/result word exists; it participates in the paired output/snapshot flow.  
**Not established:** its final functional consumer, a live persistent write to `FFFF1C6E`, or any other persistent trim destination.  
**Do not claim:** `FFFF33CE` is a second persistent STFT word, or that the separate `sub_20DCE` length read resolves its meaning in the PI callback.

## 3. LTFT updater identity: correction to the active model

### 3.1 What the target path actually establishes

- `sub_90EA4` establishes GBR=`FFFF9714` and calls `sub_915A4` as one of several descendants. It prepares caller-supplied output pointers in the `FFFF97xx` work area.
- `sub_915A4` performs the `0x10984/0x0FBC8` lookup at `0x9162E`; the result is staged at `FFFF97F8` and used in local multiply/divide and threshold logic. The returned result and the caller's other outputs remain in the working/qualification area.
- At `0x917D0`, `sub_915A4` reads `U32[FFFF9728]`; at `0x917DA`, it copies that value through the caller's output pointer to `FFFF976C`; at `0x917EA`, it writes the unchanged value back to `FFFF9728`. That final write is a self-echo, not a learned-trim update.
- The reset helper `sub_91A4A` initializes `FFFF9728`; no independent direct writer to that comparator source was found in the bounded review.
- The caller's post-call store at `0x910EE` is `mov.w r0,@(0x0A,r8)`. Since `sub_90EA4` explicitly loads R8=`FFFF3370` at `0x90F6C`, the effective destination is `FFFF337A`. This rejects the earlier candidate interpretation as a write to `FFFF1C82` or `FFFF1C84`.

The target-side Gemini operating-notes audit also explicitly says the available material does not prove the STFT/LTFT update/write algorithm and does not promote the broad claim that `sub_915A4` updates LTFT.

### 3.2 Persistent LTFT field remains real

- The RAM declaration identifies `FFFF1C82–FFFF1C83` as the typed LTFT correction word. The adjacent `FFFF1C84–FFFF1C8B` bytes are not declared as a second LTFT word in the pinned map.
- `sub_51E48` initializes `FFFF1C82` to neutral `0x6400` at PC `0x51E84`.
- `sub_706B6` reads `FFFF1C82` at PC `0x7070A) and combines it with the STFT factor around the `0x6400` neutral reference in the downstream fuel-related calculation.
- OBD PID 0x07 reads the field for reporting; that serializer is not an adaptive writer.

### 3.3 Corrected disposition

Withdraw `sub_915A4 = LTFT updater` as an established target fact. Retain it as a threshold/qualification helper in the `sub_90EA4` callback path. The actual adaptive LTFT update law and live writer/copyout to `FFFF1C82` remain **unlocated**. Do not infer the missing writer from PID serialization, initialization, downstream reads, or adjacent RAM addresses.

## 4. Current A/F state-commit register

| Edge | Current result |
|---|---|
| PI calculation `sub_56B3C` → `FFFF2118/FFFF211A` | Established working controller model; physical units remain unassigned. |
| First arbitration word `FFFF33CC` → persistent STFT `FFFF1C6C` | Established through `loc_55264`. |
| Second arbitration word `FFFF33CE` | Produced and snapshotted; persistent destination/final consumer not joined. |
| `FFFF1C82` LTFT field | Typed, initialized to `0x6400`, and consumed by fuel correction. |
| Adaptive LTFT writer | Unlocated. `sub_915A4` is not accepted as that writer on current target evidence. |
| `FFFF1C84` / second LTFT word | Not a typed field in the pinned RAM map; do not promote from PID naming or adjacency alone. |

## 5. Scope and stop boundary

RECORD_ONLY. No ROM bytes, LST, A2L, calibration XML/XDF, axes/scalings, calibration values, scanner/tooling, live ECU state or hardware tests were changed or used. No physical AFR, lambda, fuel-mass, injector-time, electrical or pin-level conversion is inferred.

Next A/F work, if continued, should search only for a target-proven indirect/indexed writer to the typed `FFFF1C82` field and the final consumer of the second `FFFF33CE` arbitration output. Do not restart broad scans or re-open already established PI arithmetic.
