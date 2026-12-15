# EL19A V7 Dynamic-Surface Assignment Manifest V1

**Parent:** WO90043. **Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. All assignments are OPEN, standalone, globally claimable; no queue, lease, lock or dependencies.

## Count correction

The earlier V7 manifest and WO90043 text say 84 unresolved roots. Parsing current V7 XML after removing comments and counting only top-level roots in `Unresolved Dynamic Surfaces (SH7058 Raw)` yields **86**: **83 table/vector roots** and **3 SH7058-consensus scalar/control candidates** (`0x083A4`, `0x083B8`, `0x08620`). The 84 count is stale. All 86 are included; XML was not edited.

- Resolver lookup_calls matched by table address: 79; no exact lookup call: 7 (not negative-reader proof).
- Exact helper + caller-function grouping yields **74** WOs: 10 shared-reader groups and 64 independent roots.

## Resolver provenance

- JSON `EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json`, blob `a828255183360eb167021983ccc2084f0ccf19d1`.
- Audit `EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.md`, blob `403afbc2f4d90d286d73d54d80bc2601cd3f9bb2`.
- WO90144 Actions run `47608935108`: successful actual-ROM run.
- 377 lookup calls; 120 target register rows (118 attached to 59 helper calls + two supplemental rows); 120 target crosswalk matches; zero unmatched target keys; 24 snapshot block-copy records. Resolver rows remain `is_target_proof=false`.

## Assignment index

| Work order | Root(s) | Roots | Resolver calls | Existing target evidence |
|---|---|---:|---:|---:|
| [WO90146](../CONTROL/WO90146.md) | 0X083A4 | 1 | 0 | 1/1 |
| [WO90147](../CONTROL/WO90147.md) | 0X083B8 | 1 | 0 | 1/1 |
| [WO90148](../CONTROL/WO90148.md) | 0X08620 | 1 | 0 | 1/1 |
| [WO90149](../CONTROL/WO90149.md) | 0X0AB22 | 1 | 1 | 0/1 |
| [WO90150](../CONTROL/WO90150.md) | 0X0DE6E, 0X0E2ED | 2 | 6 | 0/2 |
| [WO90151](../CONTROL/WO90151.md) | 0X0E434 | 1 | 1 | 0/1 |
| [WO90152](../CONTROL/WO90152.md) | 0X0E4CC | 1 | 1 | 1/1 |
| [WO90153](../CONTROL/WO90153.md) | 0X0E520, 0X0EEDE | 2 | 2 | 2/2 |
| [WO90154](../CONTROL/WO90154.md) | 0X0E590 | 1 | 1 | 0/1 |
| [WO90155](../CONTROL/WO90155.md) | 0X0E700 | 1 | 1 | 1/1 |
| [WO90156](../CONTROL/WO90156.md) | 0X0E748 | 1 | 1 | 1/1 |
| [WO90157](../CONTROL/WO90157.md) | 0X0E7D8 | 1 | 1 | 1/1 |
| [WO90158](../CONTROL/WO90158.md) | 0X0E7E0 | 1 | 1 | 1/1 |
| [WO90159](../CONTROL/WO90159.md) | 0X0E828 | 1 | 1 | 1/1 |
| [WO90160](../CONTROL/WO90160.md) | 0X0E848 | 1 | 0 | 1/1 |
| [WO90161](../CONTROL/WO90161.md) | 0X0E858 | 1 | 0 | 1/1 |
| [WO90162](../CONTROL/WO90162.md) | 0X0E984 | 1 | 1 | 1/1 |
| [WO90163](../CONTROL/WO90163.md) | 0X0E9C4 | 1 | 1 | 1/1 |
| [WO90164](../CONTROL/WO90164.md) | 0X0E9DC | 1 | 1 | 1/1 |
| [WO90165](../CONTROL/WO90165.md) | 0X0E9EC | 1 | 1 | 1/1 |
| [WO90166](../CONTROL/WO90166.md) | 0X0E9FC | 1 | 1 | 1/1 |
| [WO90167](../CONTROL/WO90167.md) | 0X0EA4C | 1 | 1 | 1/1 |
| [WO90168](../CONTROL/WO90168.md) | 0X0EA54 | 1 | 1 | 1/1 |
| [WO90169](../CONTROL/WO90169.md) | 0X0EA90 | 1 | 1 | 1/1 |
| [WO90170](../CONTROL/WO90170.md) | 0X0EB30 | 1 | 1 | 1/1 |
| [WO90171](../CONTROL/WO90171.md) | 0X0EB78 | 1 | 1 | 0/1 |
| [WO90172](../CONTROL/WO90172.md) | 0X0EBC0 | 1 | 1 | 1/1 |
| [WO90173](../CONTROL/WO90173.md) | 0X0EBC8 | 1 | 1 | 1/1 |
| [WO90174](../CONTROL/WO90174.md) | 0X0EBD8 | 1 | 1 | 1/1 |
| [WO90175](../CONTROL/WO90175.md) | 0X0EDF0 | 1 | 1 | 1/1 |
| [WO90176](../CONTROL/WO90176.md) | 0X0EE96 | 1 | 1 | 1/1 |
| [WO90177](../CONTROL/WO90177.md) | 0X0EF9C | 1 | 1 | 1/1 |
| [WO90178](../CONTROL/WO90178.md) | 0X0EFFC | 1 | 3 | 1/1 |
| [WO90179](../CONTROL/WO90179.md) | 0X0F082 | 1 | 1 | 1/1 |
| [WO90180](../CONTROL/WO90180.md) | 0X0F0DE | 1 | 1 | 1/1 |
| [WO90181](../CONTROL/WO90181.md) | 0X0F0E6 | 1 | 1 | 1/1 |
| [WO90182](../CONTROL/WO90182.md) | 0X0F256 | 1 | 1 | 1/1 |
| [WO90183](../CONTROL/WO90183.md) | 0X0F2A6, 0X0F39E | 2 | 2 | 2/2 |
| [WO90184](../CONTROL/WO90184.md) | 0X0F4C2 | 1 | 1 | 1/1 |
| [WO90185](../CONTROL/WO90185.md) | 0X0F536 | 1 | 1 | 0/1 |
| [WO90186](../CONTROL/WO90186.md) | 0X0F6D2 | 1 | 1 | 1/1 |
| [WO90187](../CONTROL/WO90187.md) | 0X0F8BE, 0X14FDC, 0X14FFC | 3 | 3 | 3/3 |
| [WO90188](../CONTROL/WO90188.md) | 0X0FC90 | 1 | 1 | 1/1 |
| [WO90189](../CONTROL/WO90189.md) | 0X0FEE0 | 1 | 1 | 1/1 |
| [WO90190](../CONTROL/WO90190.md) | 0X1007E, 0X1008E | 2 | 4 | 2/2 |
| [WO90191](../CONTROL/WO90191.md) | 0X100DE | 1 | 1 | 1/1 |
| [WO90192](../CONTROL/WO90192.md) | 0X10266, 0X10D42 | 2 | 2 | 1/2 |
| [WO90193](../CONTROL/WO90193.md) | 0X102FC | 1 | 2 | 0/1 |
| [WO90194](../CONTROL/WO90194.md) | 0X1033C | 1 | 1 | 1/1 |
| [WO90195](../CONTROL/WO90195.md) | 0X1040C | 1 | 1 | 1/1 |
| [WO90196](../CONTROL/WO90196.md) | 0X1061C | 1 | 1 | 1/1 |
| [WO90197](../CONTROL/WO90197.md) | 0X1064C | 1 | 1 | 0/1 |
| [WO90198](../CONTROL/WO90198.md) | 0X108B4 | 1 | 1 | 1/1 |
| [WO90199](../CONTROL/WO90199.md) | 0X10954 | 1 | 1 | 1/1 |
| [WO90200](../CONTROL/WO90200.md) | 0X10984 | 1 | 1 | 1/1 |
| [WO90201](../CONTROL/WO90201.md) | 0X10A54, 0X10A64 | 2 | 2 | 2/2 |
| [WO90202](../CONTROL/WO90202.md) | 0X10A84 | 1 | 2 | 1/1 |
| [WO90203](../CONTROL/WO90203.md) | 0X10BAE | 1 | 0 | 1/1 |
| [WO90204](../CONTROL/WO90204.md) | 0X10BC8 | 1 | 2 | 1/1 |
| [WO90205](../CONTROL/WO90205.md) | 0X10BD8 | 1 | 0 | 1/1 |
| [WO90206](../CONTROL/WO90206.md) | 0X10BE8 | 1 | 2 | 1/1 |
| [WO90207](../CONTROL/WO90207.md) | 0X10D6A | 1 | 1 | 1/1 |
| [WO90208](../CONTROL/WO90208.md) | 0X10ECA | 1 | 1 | 1/1 |
| [WO90209](../CONTROL/WO90209.md) | 0X10EEA, 0X10F2A | 2 | 4 | 2/2 |
| [WO90210](../CONTROL/WO90210.md) | 0X10F6A | 1 | 1 | 1/1 |
| [WO90211](../CONTROL/WO90211.md) | 0X10FFA | 1 | 1 | 0/1 |
| [WO90212](../CONTROL/WO90212.md) | 0X1100A, 0X1104A | 2 | 4 | 2/2 |
| [WO90213](../CONTROL/WO90213.md) | 0X128FE, 0X12C7E, 0X12CBE | 3 | 8 | 3/3 |
| [WO90214](../CONTROL/WO90214.md) | 0X12A2E | 1 | 1 | 1/1 |
| [WO90215](../CONTROL/WO90215.md) | 0X12B5E | 1 | 1 | 1/1 |
| [WO90216](../CONTROL/WO90216.md) | 0X12D58 | 1 | 3 | 1/1 |
| [WO90217](../CONTROL/WO90217.md) | 0X14EE2 | 1 | 1 | 1/1 |
| [WO90218](../CONTROL/WO90218.md) | 0X154D0 | 1 | 1 | 1/1 |
| [WO90219](../CONTROL/WO90219.md) | 0X154D8 | 1 | 1 | 1/1 |

## Row-level data

The companion TSV embeds each root's XML name/shape, every resolver call PC/caller/helper/pre-call RAM operands and transforms/post-call writes/query join/snapshot aliases/proof flag, scalar resolver context, existing catalog target evidence, and special prior evidence citations. No root is dropped for lack of a resolver row.

## Guardrails

Verify effective target reads, caller arguments, branch alternatives, query producers, result stores and first consumers. Preserve raw/provisional status; no donor semantics/scaling or XML changes. Bounded negatives require explicit coverage.
