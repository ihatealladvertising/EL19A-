# EL19A R6 Indirect-Call Reconciliation — Batch 13 (2027-01-02)

**Target:** Nissan VERSA `f501.bin` / FID `8CMCKRN5` / SH7058-SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation

## Scope and result

This bounded pass resolves four R6-indirect call observations by stack-slot provenance. It establishes static target addresses only; runtime invocation, branch feasibility, and helper semantics are not established. Existing function extents remain index-derived candidates.

## Three calls in the ATU31 dispatcher

Caller: `sub_209A6`, candidate interval `[0x209A6, 0x20DB0)`.

- `0x20C4A` loads `off_20E78 = 0x2245C` into R2.
- `0x20C52` stores that value to the caller frame at `[SP+0x30]`.
- `0x20C7E`, `0x20CA4`, and `0x20CB0` reload R6 from that slot at `0x20C7C`, `0x20C96`, and `0x20CA8`, respectively, immediately before each call.

The branch at `0x20C38` selects the block containing the producer; the alternate branch bypasses these three callsites. No same-frame store to `[SP+0x30]` appears between the producer and these reloads. All three targets are `sub_2245C` (`0x2245C`).

## Call in the service-record routine

Caller: `sub_B2300`, candidate interval `[0x0B2300, 0x0B2634)`.

Both control-flow arms that converge before the later call seed the same stack slot:

- Arm A loads `off_B256C = 0x21AC0` at `0xB242A`; the direct call at `0xB2430` saves R6 to `[SP]` in its delay slot at `0xB2432`.
- Arm B loads the same value at `0xB2464` and stores R2 to `[SP]` at `0xB2466`.

The common path reloads R6 from `[SP]` at `0xB25D4` and calls it at `0xB25D6`. Both reaching arms supply `sub_21AC0` (`0x21AC0`).

## Graph reconciliation

- Added four stack-proven R6 call edges: three to `sub_2245C`, one to `sub_21AC0`.
- Removed the four corresponding unresolved observations, unresolved callsite relationships, and unknown-target placeholder nodes.
- Updated call graph, unresolved register, call summary, master function index, node index, typed relationships, workstream control, atlas, and README.
- Counts after this batch: **6,436 resolved call-target edges**; **121 unresolved ledger records** (**13 R6 + 108 non-R6**); **2,068 summary rows**; **1,878 function-index rows**; **7,846 nodes**; **10,717 typed relationships**. The unresolved ledger retains its existing BSR and annotation classifications; not every remaining row is an indirect-call observation.

## Limits

`sub_209A6`, `sub_B2300`, `sub_2245C`, and `sub_21AC0` retain their existing index-derived function-boundary status. No function entry or extent is promoted. No ROM, calibration, XML/XDF/A2L, annotated listing, ECU/hardware state, or tool configuration was changed.
