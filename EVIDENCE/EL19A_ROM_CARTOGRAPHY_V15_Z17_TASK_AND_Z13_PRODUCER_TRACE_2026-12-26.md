# EL19A Z17 task-bundle decomposition and Z13 input-producer trace (V15)

Date: 2026-12-26  
Disposition: RECORD_ONLY. Bounded target-LST trace of the Z17 `sub_A6B30` orchestration path and the immediate producer/consumer chain for Z13's `FFFF8E22` input. No zone boundaries changed.

Target: Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Z17 — sub_A6B30 is an ordered monitor/state orchestration pass

### Entry and global gates

The known caller at `0x9D598` directly calls `sub_A6B30`. On entry, it selects GBR base `FFFF34B0`, then checks the static byte mask at `0x12844 + 0x39` (bit 7). If set, it bypasses the body and goes to the exit/status path.

The body is also state-gated:
- `FFFF362D` bit 1 controls whether the initial `sub_A5090` reset/normalization helper is called.
- A gate involving `FFFF9BC5` bit 3 and `FFFF9B4B` nonzero controls entry into one major branch.
- Further tests use GBR-relative state bytes at offsets `0x69`, `0x5F`, `0x58`, `0x59`, `0x05`, `0xB9`, `0x38`, `0x9B`, `0x22`, and `0x4C`. These are runtime mode/qualification flags in the selected FFFF34B0 state frame; their physical meanings are not established by this caller alone.

The routine is therefore not a flat list of always-run checks. It is a gated sequence whose eligibility depends on a static inhibit bit, prior monitor state, and several runtime flags.

### Ordered child-call sequence

The target code issues the following calls in order (some are conditional):

| Order | Callee | What is established in this pass |
|---:|---|---|
| 1 | `sub_A5090` | Entry normalization/reset-style routine. Reads/writes FFFF34B3-based state, FFFF3564, FFFF34FD and multiple FFFF2150 status bytes; clears/sets monitor-state bits. Called on two guarded paths. |
| 2 | `sub_9FE60` | Reads FFFF864A, FFFF99F0 and FFFF34B3 state; updates FFFF2150+0xA6D and may increment a word in FFFFA378+0xC18. |
| 3 | `sub_A04FE` | Conditional threshold/state qualification using FFFF34E8/34FC/3509, a byte at 0x8484 and U16 at FFFF84D4; on success sets FFFF2150+0x534/+0x532 flags and GBR state bits. |
| 4 | `sub_A05A4` | Called unconditionally in the main sequence; its detailed RAM write set not fully extracted in this bounded pass. |
| 5 | `sub_A0946` | Same; separate child, not merged with adjacent checks. |
| 6 | `sub_A0CBA` | Same. |
| 7 | `sub_A1090` | Same. |
| 8 | `sub_A1DBE` | Same. |
| 9 | `sub_A14F0` | Conditional on bit 0 of GBR-relative `0xB3`. |
| 10 | `sub_A1F70` | Conditional on the `0xB3` state byte and bit 2 being clear. |
| 11 | `sub_A1A88` | Main continuation. |
| 12 | `sub_A1D9E` | Main continuation. |
| 13 | `sub_A250A` | Main continuation. |
| 14 | `sub_A2594` | Main continuation. |
| 15 | `sub_A2BB0` | Main continuation. |
| 16 | `sub_A333A` | Main continuation. |
| 17 | `sub_A2E84` | Main continuation. |
| 18 | `sub_A31CC` | Main continuation. |
| 19 | `sub_A3942` | Main continuation. |
| 20 | `sub_A6650` | Local branch call between the later monitor functions. |
| 21 | `sub_A3A88` | Main continuation. |
| 22 | `sub_A3B98` | Main continuation. |
| 23 | `sub_A4664` | Threshold/state monitor; prior trace shows it can update DTC slot `0x28` and FFFFA378 state. |
| 24 | `sub_A659E` | Local branch call. |
| 25 | `sub_A58AE` | Multi-predicate evaluator; prior trace shows multiple runtime predicates and shared helpers. |

This order is a control-flow fact, not proof that every child executes in every cycle. The first three children already show distinct roles: normalization, shared status/state maintenance, and a threshold-qualified monitor. The remaining callees must retain separate identities until their own read/write sets are traced.

### Concrete RAM handoffs visible at the orchestration level

- The selected GBR frame is FFFF34B0, with several relative state flags tested and modified during orchestration.
- The shared diagnostic/status bank FFFF2150 is updated by child helpers; the orchestration routine itself also sets status bits at offsets 0x572 and 0x573 on one branch.
- The initial helper writes/normalizes FFFF34FD and FFFF3564 and affects a family of FFFF2150 status locations.
- `sub_9FE60` has a concrete path to FFFFA378+0xC18, incrementing the existing word with saturation, and to FFFF2150+0xA6D.
- `sub_A04FE` is a threshold decision using FFFF84D4 and ROM byte 0x8484; its success path sets FFFF2150 status bits and GBR flags.

The FFFF2150 offsets are diagnostic/status state, not calibrated sensor values by themselves. The FFFFA378 increment is an accumulated state/count-like quantity; its exact monitor identity remains open.

## 2. Z13 — immediate producer of FFFF8E22 resolved

The bounded LST xref review finds:
- One code reader of `FFFF8E22`: Z13 routine `sub_5FA70`, at PC `0x6259C–0x625A4`. It reads a U16 and stages that word at `FFFF2150+0x784`.
- One code writer: Z14 routine `sub_644B2`, at PC `0x6442A–0x64434`. It selects the destination `FFFF8E22`, loads a U16 from `[r3 + 0x784]`, and stores that U16 to the destination.
- In the same producer sequence, `sub_644B2` also writes FFFF8E24, FFFF8E26, FFFF8E28 and neighboring state words, showing that FFFF8E22 is one field in a wider copied/assembled state record rather than an isolated scalar.

The immediate producer relation is therefore:
```
Z14 sub_644B2:
    U16 source = U16[r3 + 0x784]
    U16[FFFF8E22] = source

Z13 sub_5FA70:
    value = U16[FFFF8E22]
    U16[FFFF2150 + 0x784] = value
    ... subsequent bounded arithmetic / lookup work ...
```

This closes the immediate software writer→reader edge. It does **not** yet identify the origin of the base pointer in r3, the physical signal represented by the source word, its unit, or the wider lifecycle/freshness of the copied record. The next useful discriminator is the caller setup for `sub_644B2` and the definition/producer of the `r3+0x784` source object. Do not assign VVT/VTC or any sensor label from this transfer alone.

## 3. Evidence grades and next hops

- **High:** Z17 caller-to-orchestrator call, static-mask gate, child-call order, immediate FFFF8E22 writer/reader PCs and U16 transfer mechanics.
- **Medium:** functional role of `sub_A5090`, `sub_9FE60` and `sub_A04FE` as normalization/status, accumulation/status, and threshold qualification respectively; these are software-role descriptions, not physical monitor labels.
- **Open:** complete read/write contracts for the remaining Z17 child callees; exact meaning of GBR-relative mode bits; FFFFA378+0xC18 monitor identity; upstream producer and physical meaning of the `r3+0x784` word copied into FFFF8E22.

Next bounded progression:
1. Split the remaining Z17 children into per-function input/output records, starting with `sub_A05A4`, `sub_A0946`, `sub_A0CBA`, and `sub_A1090`.
2. Trace the caller and setup that provide r3 to `sub_644B2`; follow only the `+0x784` source chain.
3. Keep the Z13 0x0EEDE curve path separate until its query input and this FFFF8E22 branch are proven to converge.

No ROM bytes, disassembly/listing, calibration definitions, XML/XDF, axes, scalings, tools or work-order lifecycle were changed.
