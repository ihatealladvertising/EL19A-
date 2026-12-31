# EL19A closed-loop A/F PI, STFT and LTFT commit-boundary reconciliation

**Date:** 2026-12-31  
**Disposition:** Target-side software reconciliation; RECORD_ONLY.  
**Target ROM:** Stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Working interpretation:** Gemini's `sub_56B3C` A/F PI and `sub_915A4` LTFT-updater identities remain the controlling baseline. This report only narrows exact target state-commit edges.

## 1. Result at a glance

| State edge | Result | Exact disposition |
|---|---|---|
| PI calculation → two bank correction words | Established | `sub_56B3C` produces bounded outputs at `FFFF2118/FFFF211A`; `sub_55518` stores the bank pair to `FFFF33CC/FFFF33CE`. |
| Bank 1 STFT persistent commit | Established | `loc_55264` binds `R10=FFFF1C6C` at PC `0x55286`; normal and override stores at PCs `0x55378/0x5537E` write the Bank 1 state. |
| Bank 2 STFT persistent commit | Not established | The second word at `FFFF33CE` is produced, but the only direct `sub_55518` caller inspected consumes the first word and writes Bank 1. The snapshot copy to `FFFF33D0/FFFF33D2` is monitoring, not proof of a live `FFFF1C6E` update. |
| LTFT update routine | Retained as Gemini baseline | `sub_915A4` remains the LTFT update path in the working model. |
| LTFT persistent commit to `FFFF1C82/FFFF1C84` | Not established | The tempting PC `0x910EE` store resolves exactly to `FFFF337A`, not either LTFT bank. The routine's pointer outputs are staged through the `FFFF97xx` work area; the later bank-state commit is not yet joined. |

**Important:** This is not a claim that the A/F controller is incomplete as a control algorithm. The PI calculation, clamps, banked correction outputs, arbitration and Bank 1 STFT store are target-established. The remaining software gaps are the exact Bank 2 STFT writer and the LTFT working-state-to-persistent-bank copyout.

## 2. PI and arbitration evidence retained

The existing detailed trace remains authoritative for the control calculation:

- `sub_56B3C` computes two signed P terms from `S16[FFFF1054+0x420]` and `S16[FFFF1054+0x422]`; both normal divisions use `D422 = abs(e422)+500`, while the first path's zero guard checks `D420`. Do not normalize this asymmetry into independent denominators.
- The shaping offset is `50 × ROM[0x8C8A]` (`10`) = 500; the P gains are `ROM[0x89E2/0x89E3]` = 120.
- The integral increments use the bank-specific rate-map results and multipliers, with `ROM[0x8D5F/0x8D60]` = 36 and the documented division by 125. The two accumulators are `U32[FFFF1688]` and `U32[FFFF168C]`; their /200 contributions combine with the P terms into `FFFF1696/FFFF1698`.
- The bounded two-channel output state is `FFFF2118/FFFF211A`. The open-loop unity arbitration value is `0x6400`; bounds and alternate permissions remain as documented in the 2026-12-29 PI trace.

These are software-domain facts. The signed-error producers remain model/interpolation branches rather than a proven physical AFR conversion; do not assign lambda, AFR, percent fuel or a sensor voltage scale to the raw control words without additional target proof.

## 3. STFT Bank 1 is a real store; Bank 2's second output is not a second store

### 3.1 Proven Bank 1 path

At `0x55276`, `loc_55264` establishes GBR = `FFFF33CC`. At `0x55286`, it loads the Bank 1 STFT destination into R10 as `FFFF1C6C`. The caller invokes `sub_55518` at `0x55306`.

On return, the bounded Bank 1 value is written through R10:
- `0x55378`: `mov.w r6,@r10` — selected/calculated Bank 1 word to `FFFF1C6C`.
- `0x5537E`: `mov.w r0,@r10` — alternate override word to the same Bank 1 destination.

The two branches therefore share the same Bank 1 state destination. The separate `FFFF33CC` override is not a second-bank writer.

### 3.2 What the second bank word proves—and what it does not

Inside `sub_55518`:
- `0x55EF8` loads base `FFFF33CC`;
- `0x55EFC` stores R12 to `FFFF33CC`;
- `0x55EFE` stores R0 to `FFFF33CE`.

This establishes a two-word banked arbitration result. However, the direct-call review of the pinned listing finds the `sub_55518` call at `0x55306` as the relevant direct caller. That caller's explicit destination register is `FFFF1C6C`; it never switches the destination pointer to `FFFF1C6E`.

The scheduler snapshot at `0x20F5E` copies `FFFF33CC` and `FFFF33CE` into `FFFF33D0` and `FFFF33D2`. That is a bank-pair snapshot/monitor route. It must not be represented as a persistent STFT2 update.

The RAM listing declares `FFFF1C6E` adjacent to `FFFF1C6C`, but adjacency and bank symmetry do not prove a writer. A bounded literal/reader review has not yet found an attributable store to `FFFF1C6E` or its indexed alias. The remaining question is a dynamic/indirect/indexed write path, not whether the PI controller generates a second correction value.

**Bank 2 disposition:** `SECOND_CORRECTION_WORD_PROVEN; PERSISTENT_STFT2_WRITER_UNJOINED`.

## 4. LTFT: preserve the update-path identity; reject the false persistent-store candidate

Gemini's designation of `sub_915A4` as the LTFT update routine remains the working model. The target body is a computation helper that accepts caller-supplied pointers and writes intermediate/update results through those arguments at PCs `0x9162C`, `0x91642` and `0x9168C`. Its GBR work area is `FFFF9728`.

The direct caller `sub_90EA4` establishes GBR = `FFFF9714` at `0x90EB8`. Crucially, before the post-call copy candidate:
- `0x90F6C` executes `mov.l off_911A8,r8`, loading `R8=FFFF3370`;
- `0x910CA` calls `sub_915A4`;
- `0x910EE` executes `mov.w r0,@(0x0A,r8)`.

Therefore the effective address at `0x910EE` is `FFFF3370 + 0x0A = FFFF337A`. This is a specific target instruction contradiction to the earlier hypothesis that this store might be `FFFF1C82` or `FFFF1C84`. The earlier candidate is withdrawn; `FFFF337A` remains a raw/untyped field in this investigation.

The caller also builds its `sub_915A4` output pointers from the `FFFF9714` work structure and stack-local pointer records. The traced writes are not yet tied to persistent banked LTFT state. A separate read consumer accesses `FFFF1C82` at `0x7070A`; a read does not supply the missing writer. No corresponding persistent Bank 2 LTFT write has been proven.

**LTFT disposition:** `UPDATE_HELPER_RETAINED; FFFF1C82/FFFF1C84_PERSISTENT_COPYOUT_UNJOINED`.

## 5. Next bounded software discriminators

1. Follow the `FFFF33CE` bank-2 result through any copied, indexed or pointer-based consumer until a writer to `FFFF1C6E` is proven—or terminate at a clearly bounded non-commit/monitor endpoint.
2. Follow the `sub_915A4` output buffers and the `FFFF97xx` working record through the subsequent state-copy path; resolve Bank 1 and Bank 2 destinations independently.
3. Preserve the two PI error inputs and update outputs as internal fixed-point quantities until a target-proven physical conversion is available.

No additional broad scanner work is indicated. Do not reopen the settled P/integrator arithmetic, the Gemini PI architecture, or the Bank 1 STFT store without an exact contradictory instruction.

## 6. Scope and safety boundary

RECORD_ONLY. No ROM bytes, LST, A2L, calibration XML/XDF, axes, scalings, calibration values, build scripts, scanner/tooling, live ECU state or physical hardware were changed or tested. No physical AFR/lambda scale, voltage, injector quantity, elapsed-time or electrical endpoint is assigned by this report.
