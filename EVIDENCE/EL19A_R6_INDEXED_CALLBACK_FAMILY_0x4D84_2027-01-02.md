# EL19A R6 indexed callback family — table `0x4D84`

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Bounded observation

The indexed family at `0x4D84` uses 24-byte records. Indices `0..6` are valid table records; index `7` is the `0xFFFFFFFF` sentinel/boundary.

- `sub_3458` at `0x35C4` loads a pointer from `base + 8 + 24*index`. All indices `0..6` are null; this path is guarded and no target is promoted.
- `sub_3458` at `0x35F8` loads a pointer from `base + 12 + 24*index`. The seven valid indices resolve to `0x3EC6`, `0x22E8`, `0x22AC`, `0x1586`, `0x1D64`, `0x1620`, and `0x40FE`. These are observed pointer targets, not proven call destinations.
- `sub_36A6` at `0x3718` loads from `0x4D94 + 24*index`. Only index `0` (`0x3F44`) and index `3` (`0x154E`) are non-null. Indices `1`, `2`, `4`, and `5` are null; index `6` is outside the valid table domain.
- `sub_384C` at `0x384C` loads from `0x4D98 + 24*index`. All indices `0..6` are null; the null is inside the valid domain.
- `sub_3B90` at `0x3CCA` derives an index from a table byte. The `0x00` path is null; the `0x50` path is outside the resolved domain and remains unresolved. No target is promoted.

## Boundary

This pass records indexed table geometry and null/possible-target observations only. It does not close any R6 indirect call, establish dynamic reachability, promote a pointer target to a resolved call, or change the unresolved register. No derived graph, summary, or atlas files were changed. RECORD_ONLY.
