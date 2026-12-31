# EL19A LTFT writer search: setup reset and sub_915A4 caller adjudication — V5

**Date:** 2026-12-31  
**Disposition:** Target-side caller and writer-boundary reconciliation; RECORD_ONLY.  
**Target:** Stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive result

This pass strengthens the conclusion that the current target evidence does not identify an adaptive LTFT writer:

- The only resolved write to typed `FFFF1C82` remains the neutral `0x6400` store at `sub_51E48@0x51E84`.
- Its real callsite at `0x290BA` belongs to the long setup/reset handler `loc_28C5A`, reached through the indirect trampoline `sub_24F42`. It is not a call from the separate short helper `sub_28C36`; the generic call-summary attribution that groups the site under `sub_28C36` crosses the distinct `loc_28C5A` entry.
- `sub_915A4` has one direct caller, `sub_90EA4`; `sub_90EA4` is called from the status/qualification branch at `loc_70C4C@0x70C56` with GBR=`FFFF9A16`. After return, that caller updates bit 0 of the GBR-relative status byte using bit 0 of `FFFF3616+5`. The `sub_915A4` output pointers are staged through `FFFF97xx` working/qualification state, not `FFFF1C82`.
- The previously tempting post-call store at `0x910EE` still resolves to `FFFF337A`, not the typed LTFT word.
- Thus `sub_915A4` is not accepted as an established persistent LTFT updater. The adaptive writer to `FFFF1C82` remains unlocated; no claim is made that the target never adapts LTFT.

## 2. Exact neutral-store caller ownership

### 2.1 Setup/reset trampoline

- `sub_24F42` at `0x24F42` loads the code pointer `0x28C5A`; `0x24F44` jumps to `loc_28C5A`.
- The setup handler's call sequence at `0x290B8–0x290C8` calls:
  1. `sub_51E48@0x290BA`,
  2. `sub_4FBC2@0x290C0`,
  3. `sub_748B8@0x290C6`.
- `sub_51E48` sets R7=`FFFF1C6C` at `0x51E5A`, forms `0x6400` in R2, and stores R0 to `[R7+0x16]` at `0x51E84` → `FFFF1C82`. It also seeds `FFFF1C6C` at `0x51E88`.
- The LST has a distinct short `sub_28C36` at `0x28C36–0x28C50`; `loc_28C5A` is the separate long setup handler. Do not attribute the `0x290BA` call to the short helper.

### 2.2 Lifecycle qualification

The existing `EL19A_FFFF9728_COMPARATOR_STATE_V1.md` records the setup/reset ordering on the `INT_TRAPA62` path: the broad fill and explicit comparator reset occur before the `sub_24F42 → loc_28C5A` setup call, and the callback sweep begins afterward. This supports classifying the `FFFF1C82=0x6400` store as a setup/reset neutral seed. It does not prove that this is the only lifecycle in which the handler can run.

## 3. sub_915A4 caller and output boundary

### 3.1 Direct call chain

- The call summary gives `sub_915A4` one direct caller: `sub_90EA4`.
- `sub_90EA4` has one direct caller in the call summary: `sub_70B62`.
- The relevant caller block is `loc_70C4C`: it saves GBR, loads `FFFF9A16` into R0 at `0x70C50`, establishes that as GBR at `0x70C52`, then calls `sub_90EA4` at `0x70C56`.
- After return, `0x70C5A` reads the byte at GBR+0 (effective `FFFF9A16`). It tests bit 0 of byte `FFFF3616+5` at `0x70C60–0x70C62`, then clears or sets bit 0 in the returned GBR-relative status byte at `0x70C68–0x70C6C`.

This is a status/qualification consumer context. It does not look like a persistent learned-fuel-trim copyout.

### 3.2 sub_90EA4 → sub_915A4 outputs

- `sub_90EA4` prepares several output pointers in the `FFFF97xx` working area and calls `sub_915A4` at `0x910CA`.
- The inspected `sub_915A4` body performs the `0x10984/0x0FBC8` lookup and threshold/comparator processing through the `FFFF97xx` area.
- The comparator source `U32[FFFF9728]` is copied to the caller output pointer at `0x917DA` (destination `FFFF976C`) and echoed back unchanged to `FFFF9728` at `0x917EA`.
- The caller's store at `0x910EE` uses R8=`FFFF3370` (loaded at `0x90F6C`), so its effective destination is `FFFF337A`.
- No target-side pointer argument or store in this path resolves to `FFFF1C82`.

### 3.3 Disposition

Retain `sub_915A4` as a threshold/comparator helper in this status/qualification branch. Withdraw its designation as the established adaptive LTFT updater. This is a target-specific correction to the working model, not a claim that no other adaptive path exists.

## 4. Remaining FFFF1C82 writer evidence

- Corrected RAM xref: one resolved writer, `sub_51E48@0x51E84` (setup/reset neutral seed).
- Corrected RAM xref: downstream readers include `sub_706B6@0x7070A` and the callback lookup at `sub_56AAA@0x56EDC`.
- Unresolved xref: no unresolved store targets `FFFF1C82`; the nearby indexed access at `0x52AAE` is a read.
- The generic `sub_21FFC` copy callsites in the pinned LST were checked. The identified copies target `FFFF2D0C`, `FFFF181C`, `FFFF859C`, and `FFFFA324`; none targets `FFFF1C82`. The other identified block-copy at `0x20EF0` targets `FFFF84D4`.
- `FFFF1C84` remains a raw/untyped word read by `sub_56AAA@0x56F04` and other readers; no writer or second LTFT identity is established.

The adaptive writer remains **unlocated**. Remaining plausible cases are a dynamic-pointer store not represented in the current xref, a separate callback/service routine, or an external/persistent-state restoration mechanism. None is promoted without a concrete target write.

## 5. Current A/F boundary

| Item | Result |
|---|---|
| PI controller and first STFT persistent commit | Established through existing traces. |
| Second arbitration output transport and resolved consumers | Established through V4; no persistent second STFT commit shown. |
| `FFFF1C82` LTFT field | Typed, neutral-seeded, and consumed downstream. |
| Adaptive LTFT writer | Not located. |
| `sub_915A4` as LTFT updater | Withdrawn as an established target fact; direct caller context is status/qualification. |
| `FFFF1C84` | Read but untyped; not promoted to a second LTFT field. |

## 6. Scope

RECORD_ONLY. No ROM bytes, LST, A2L, calibration XML/XDF, axes/scalings, calibration values, scanner/tooling, live ECU state or hardware tests were changed or used. No physical AFR, lambda, fuel-mass, injector-time, electrical or pin-level conversion is inferred.

Next bounded search: enumerate only unresolved computed-pointer stores and callback writers capable of targeting `FFFF1C78+0x0A`; do not reopen PI arithmetic, the second-word snapshot, or unrelated broad scans.
