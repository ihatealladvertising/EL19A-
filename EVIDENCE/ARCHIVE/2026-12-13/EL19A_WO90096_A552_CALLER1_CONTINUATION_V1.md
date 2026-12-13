# WO90096 — A552 caller-1 continuation reuse audit V1

**Disposition:** BOUNDED TASK ALREADY SATISFIED BY EXISTING TARGET-SIDE RECORDS; no duplicate disassembly pass required.  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Scope:** Caller 1 of `0x0A552`, beginning at call `0x29188`; no caller-2 repetition.

## 1. Decision

WO90096's proposed gap — follow caller-1's `0x0A552` return beyond `FFFF1860+0x7C` / `loc_29258` — was already closed by the combined target-side traces in:

- `CONTROL/WO65128.md`, §§3–5 (caller 1, A552 multiplier, `FFFF84AC` publication and C2 consumer);
- `CONTROL/WO65147.md`, §§3.1, 3.3 and 4 (complete `FFFF18DC` producer/reader access set and downstream threshold/flag outcome);
- `CONTROL/WO64905.md` (A552 structure, axes, callers and semantic caution);
- `CONTROL/WO90065.md` and `EVIDENCE/EL19A_FUELING_AXES/EL19A_fueling_transient_axes_evidence_v1.md` (query and caller contexts).

The exact requested continuation is not missing. The task is therefore closed by evidence reuse, not by claiming a new scan or new technical discovery.

## 2. Reconstructed caller-1 chain

| PC | Verified operation | Dataflow consequence |
|---|---|---|
| `0x29188` | `jsr @r2`, with `r4=0x0A552`, `r5=0x0E291`, `r6=0x0E339`, query `U8[FFFF857A]` | `sub_22C78` returns the 16×16 UBYTE lookup result in `r0` |
| `0x29258` | `mov r0,r2` | Preserve A552 return |
| `0x2925A` | `mov.l off_29480,r5 ; 0x92E4` | Load independent ROM operand used by the sibling/parallel computation |
| `0x2925C` | `mov r0,r6` | Preserve A552 return in r6 |
| `0x2925E` | `mov #0x7C,r0` | Set byte displacement |
| `0x29260` | `mov.b r2,@(r0,r1)`, `r1=FFFF1860` | `U8[FFFF18DC] = A552 result low byte` |

WO65147 establishes `FFFF18DC` as having one confirmed producer at `0x29260` and one confirmed reader at `0x375AA` in the pinned listing. Its access table resolves the address from `r1=FFFF1860`, displacement `0x7C`; the value is the post-helper return, not an unprocessed ROM sample.

## 3. Downstream continuation and first consequential use

WO65128 and WO65147 jointly establish this continuation:

1. At `0x375AA`, the C2 routine reads `U8[FFFF18DC]`.
2. It multiplies that byte by the prior scaled result in `r6`; the product is shifted right by 7 and clamped to `0xFFFF`.
3. The result is stored as `UWORD[FFFF84AC]` at `0x375CC` (base `FFFF8494`, offset `0x18`).
4. At `0x37930`, `UWORD[FFFF84AC]` is read. The routine compares `4 × UWORD[FFFF84AC]` against `UWORD[FFFF180E]` at `0x37936`.
5. The comparison controls status/selection updates, including `FFFF85FB.bit7` at `0x37938–0x3794A` and `FFFF1E40.bit5` at `0x37962–0x3796A`.

The C2 path is a conditional software-state/threshold path. It is not a direct injector pulse-width, fuel-quantity, AFR-target, cam-angle or VVT actuator output. WO65147 explicitly retains the physical identity of the multiplier/threshold state as unresolved.

## 4. Confidence and limitations

- **Structure / caller / RAM provenance:** HIGH within the cited instruction-level records.
- **Arithmetic path to threshold/flag state:** HIGH; the multiply, `>>7`, clamp, `FFFF84AC` store, compare and status-bit updates are instruction-anchored.
- **Physical function:** UNASSIGNED. The path does not establish fuel compensation, VVT or a physical actuator. Do not infer these from donor labels or the shared AN27/NTC context.
- **Ordering caveat:** WO65147 §5 retains a bounded uncertainty around whether the `0x37692` clear dominates the `0x3792C` read of `FFFF180E` on every path. This does not reopen the A552 producer/consumer chain; it limits the interpretation of the final comparison threshold.
- **Runtime execution:** static disassembly establishes possible control/data flow, not observed runtime branch frequency or operating conditions.

## 5. No-repeat boundary

Do not repeat:
- A552 geometry, axes or helper contract (WO64905 / WO90065);
- caller-1 result store to `FFFF18DC` (WO65147 §3.1);
- `FFFF18DC` read and scaling path to `FFFF84AC` (WO65128 §4 and WO65147 §3.1);
- the `FFFF84AC` threshold comparison and flag writes (WO65128 §4 and WO65147 §3.2).

The distinct caller-2 path at `0x37CC4` is not covered by this audit and must not be conflated with caller 1. Existing WO90065/WO64905 material remains the reference for that separate branch.

## 6. Result

**WO90096 acceptance is met by reuse of existing evidence.** Caller 1's A552 result is consumed as an input to the C2 correction/threshold state chain, ending in software status/selection flags. No injector/fuel-quantity/AFR/VVT endpoint is demonstrated. Retain `0x0A552` as a structurally established, semantically generic 16×16 UBYTE object.

**Change boundary:** this is a new audit file. No existing report, work-order lifecycle record, queue, index, finding, XML, ROM, LST, A2L, catalogue or tool was modified by the investigation.
