# EL19A R6 Indirect-Call Reconciliation — Batch 14 (2027-01-02)

Target: Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
Pinned listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Findings

`sub_3458` selects a RAM source pointer, then tests the selected byte with `AND #0xC0`. A set high bit produces sentinel `0xFF` and bypasses the lookup; otherwise the byte indexes the 64-byte map at `0x4E2C`. All map outputs are `0xFF` or `0..6`; only `0..6` is written to `FFFF821D` at `0x34AE`. The active record index is therefore bounded to `0..6`.

At `0x35BC`, the code reads record field `+8` from the 24-byte table rooted at `0x4D84`. That longword is zero for all seven valid records. The null test at `0x35BE` and branch at `0x35C0` bypass the JSR at `0x35C4`. This is statically suppressed, not a call to zero.

At `0x35E0`, R11 advances to the `+12` pointer field at `0x4D90`. The bounded index is scaled by the 24-byte stride; the pointer is read at `0x35F4` and called at `0x35F8`. Seven alternatives:

| Index | ROM pointer | Listing label |
|---:|---:|---|
| 0 | `0x00003EC6` | `loc_3EC6` |
| 1 | `0x000022E8` | `loc_22E8` |
| 2 | `0x000022AC` | `loc_22AC` |
| 3 | `0x00001586` | `loc_1586` |
| 4 | `0x00001D64` | `loc_1D64` |
| 5 | `0x00001620` | `loc_1620` |
| 6 | `0x000040FE` | `loc_40FE` |

All seven are code-start labels in the pinned listing, but remain labels; this pass does not promote function extents or semantic identities.

## Reconciliation

Added seven table-derived possible-target edges at `0x35F8`, removed the two unresolved R6 records, classified `0x35C4` as statically suppressed, and updated the WO65120 graph, unresolved register, summary, indexes, relationships, workstream control, atlas and README.

Batch 14 totals: **6,443 resolved edges**; **119 unresolved ledger records** (**11 R6 + 108 non-R6**); **2,068 summary rows**; **1,878 function-index rows**; **7,851 nodes**; **10,722 typed relationships**.

No ROM, calibration, XML/XDF/A2L, annotated listing, ECU/hardware state or tool configuration was changed. Static target identity only; no runtime execution is claimed.