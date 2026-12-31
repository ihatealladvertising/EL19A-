# EL19A closed-loop A/F PI, STFT and LTFT state-commit reconciliation — V2

**Date:** 2026-12-31  
**Disposition:** Target-side software reconciliation; RECORD_ONLY. V2 supersedes V1 where V1 assigned an unproven second bank to the adjacent alignment/padding and assumed a matching Bank 2 LTFT field.  
**Target ROM:** Stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Working baseline:** Gemini's `sub_56B3C` A/F PI and `sub_915A4` LTFT-update routine identities are retained. This V2 adjudicates state memory layout and commit endpoints, not physical AFR units.

## 1. Corrected state layout and current result

The target RAM map at the end of the pinned LST identifies **one typed 16-bit short-term correction field** at `FFFF1C6C` and **one typed 16-bit long-term correction field** at `FFFF1C82`.

- `FFFF1C6E` is emitted as `.align h'10`, not a declared second STFT word.
- `FFFF1C84–FFFF1C8B` are emitted as `UNDEFINED` bytes, not a declared second LTFT word.
- Therefore the earlier V1 labels “Bank 2 STFT at FFFF1C6E” and “Bank 2 LTFT at FFFF1C84” are withdrawn. Do not infer a two-bank persistent trim layout from adjacent addresses or from the two-word temporary arbitration pair.

| Software edge | Target evidence | Disposition |
|---|---|---|
| A/F PI computation | `sub_56B3C` calculates the two signed controller channels and bounded outputs `FFFF2118/FFFF211A`. | Established as the working A/F PI model. |
| Temporary two-word arbitration pair | `sub_55518` stores words to `FFFF33CC/FFFF33CE`. | Both words produced; second word's final functional destination is unresolved. |
| Persistent STFT correction | `loc_55264` binds R10 to `FFFF1C6C`; stores at `0x55378/0x5537E`. | One typed STFT-factor commit established. No second typed STFT field is declared at `FFFF1C6E`. |
| Persistent LTFT correction | `sub_51E48` writes neutral `0x6400` to `FFFF1C82` at `0x51E84`; `sub_706B6` reads it at `0x7070A`. | Typed LTFT-factor field, neutral initialization and downstream consumption established. |
| Live adaptive LTFT commit | `sub_915A4` computes through caller-supplied working pointers; its traced caller writes a working record at `FFFF3370+`. | Runtime update-to-`FFFF1C82` commit still unjoined. |
| Earlier PC `0x910EE` candidate | R8 is reloaded as `FFFF3370` at `0x90F6C`; store at `0x910EE) is `FFFF337A`. | Rejected as an `FFFF1C82` or `FFFF1C84` commit. |

## 2. PI calculation and arbitration retained

The existing target trace remains the source for the control arithmetic:

- `sub_56B3C` forms signed P terms from `S16[FFFF1054+0x420]` and `S16[FFFF1054+0x422]`.
- Both normal divisions use `D422 = abs(e422)+500), while the first path's zero guard tests `D420`. Preserve this observed asymmetry.
- The shaping term is `50 × ROM[0x8C8A]` (`10`) = 500; P gains are `ROM[0x89E2/0x89E3]=120`.
- Integral increments use bank-specific rate-map results and multipliers with `ROM[0x8D5F/0x8D60]=36), followed by division by 125. Accumulators are `U32[FFFF1688]` and `U32[FFFF168C]`; /200 terms combine with P terms into `FFFF1696/FFFF1698`.
- The bounded two-channel controller outputs are at `FFFF2118/FFFF211A`; the open-loop unity arbitration reference is `0x6400`.

The two output words are not evidence of two persistent trim words. `sub_55518` stores R12 to `FFFF33CC` and R0 to `FFFF33CE`; the traced direct caller `loc_55264` has R10 bound to `FFFF1C6C` and uses the selected/calculated and override stores at `0x55378/0x5537E`. The scheduler copy at `0x20F5E` transfers the pair to `FFFF33D0/FFFF33D2`, which is a snapshot route, not a proven write to a second persistent trim field.

The signed controller inputs are target-generated model/interpolation values. No AFR, lambda, percent-fuel, sensor-voltage or other physical conversion is assigned here.

## 3. STFT factor at FFFF1C6C

At `0x55276`, `loc_55264` establishes GBR=`FFFF33CC`. At `0x55286`, it loads R10=`FFFF1C6C`. It calls `sub_55518` at `0x55306`. The selected/calculated output is committed by `mov.w r6,@r10` at `0x55378`; the alternate override writes to the same address by `mov.w r0,@r10` at `0x5537E`.

The RAM declaration is explicit:
- `word_FFFF1C6C`: two bytes at `FFFF1C6C–FFFF1C6D`;
- `FFFF1C6E–FFFF1C6F`: alignment to `0x10`, not a typed field.

The generic diagnostic extraction path reads a word at base+`2` in a separate diagnostic case, but a reader and adjacent alignment bytes do not establish a second correction field or a writer. The second word produced at `FFFF33CE` remains functionally unresolved beyond the snapshot route.

**Disposition:** `STFT_FACTOR_AT_FFFF1C6C_WRITER_AND_CONSUMER_ESTABLISHED; SECOND_ARBITRATION_WORD_DESTINATION_OPEN`.

## 4. LTFT factor at FFFF1C82

The RAM declaration identifies `word_FFFF1C82` at `FFFF1C82–FFFF1C83`. The following `FFFF1C84–FFFF1C8B` bytes are marked `UNDEFINED`; no Bank 2 LTFT label is justified.

### 4.1 Neutral initialization

The setup routine `sub_51E48` is called from the surrounding setup path at PC `0x290BA`. It sets R7 to `FFFF1C6C` at `0x51E5A`, forms `0x6400` in R2 at `0x51E78/0x51E7E), then writes:
- PC `0x51E88`: R2 to `[R7] = FFFF1C6C`;
- PC `0x51E84`: R0 (= `0x6400`) to `[R7+0x16] = FFFF1C82`.

This is an explicit neutral initialization of both the STFT and LTFT correction words. It is not evidence of the live adaptive LTFT writer.

### 4.2 Downstream use

`sub_706B6` sets GBR=`FFFF1C6C` at `0x706BC`, reads the STFT factor at `0x70700` and LTFT factor at `0x7070A`. It adds them and subtracts the `0x6400` neutral baseline before multiplying into the downstream correction calculation. This confirms that the two declared fields are used together as centered correction factors in the fuel-related path.

### 4.3 Adaptive-update path remains an open commit edge

The Gemini `sub_915A4` identification is retained. Its caller `sub_90EA4` builds working output pointers in the `FFFF97xx` area and passes them to `sub_915A4`. The routine's writes are through those caller-supplied working pointers.

The candidate copy at PC `0x910EE` is not the persistent LTFT store:
- PC `0x90F6C` explicitly reloads R8=`FFFF3370`;
- PC `0x910EE` stores to `@(0x0A,R8)`, resolving to `FFFF337A`.

The other inspected literal references to `FFFF1C78` do not provide a store to offset `+0x0A`; the direct code reference to `word_FFFF1C82` in the pinned listing is the read at `0x7070A`. This is a bounded xref result, not a proof that no computed/indirect writer exists anywhere.

**Disposition:** `LTFT_FIELD_TYPED; NEUTRAL_INIT_AND_CONSUMER_PROVEN; ADAPTIVE_RUNTIME_COMMIT_UNJOINED`.

## 5. Remaining software discriminators and phase boundary

The A/F phase has been narrowed from an assumed “two-bank STFT/two-bank LTFT” problem to two actual software questions:

1. Identify the functional destination/use of the second `sub_55518` arbitration word at `FFFF33CE`; do not assign it to `FFFF1C6E`.
2. Follow `sub_915A4` working outputs from the `FFFF97xx` record and `FFFF337A`-adjacent state onward until a live writer to typed `FFFF1C82` is joined, or the adaptive update is shown to terminate elsewhere.

No physical unit or external hardware endpoint is needed to make these software discriminations. Keep elapsed time, AFR conversion and electrical semantics parameterized.

## 6. Scope

RECORD_ONLY. No ROM bytes, LST, A2L, calibration XML/XDF, axes, scalings, tuning values, build scripts, scanner/tooling, live ECU state, physical hardware or test results were changed or used.
