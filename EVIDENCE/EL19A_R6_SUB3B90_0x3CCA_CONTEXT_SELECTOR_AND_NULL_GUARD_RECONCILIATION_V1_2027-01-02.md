# EL19A R6 sub_3B90 / 0x3CCA context, selector and null-guard reconciliation V1

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**RAM crosswalk:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`  
**Disposition:** PARTIALLY BOUNDED / RECORD_ONLY. The `0x3CCA` call remains globally unresolved.

## Callsite mechanics

At `sub_3B90` entry (`0x3B90`), R4 is zero-extended to R14 at `0x3B9E`; R13 becomes `4*R14) at `0x3BA6`. The routine sets GBR to `FFFF8220`.

The callsite at `0x3CCA` is reached only after several state gates:

- `0x3BAC–0x3BB2`: status byte `U8[FFFF8220+4*R14]` must have bit 1 set.
- `0x3BBE–0x3BF8`: if status bits `0x18` equal `0x10`, the routine checks the per-context config byte at `FFFF822C+R14` and skips only when that byte is `0x11`, `0x12`, or `0x80`; a different status pattern takes the normal path without those three config comparisons.
- `0x3C8C–0x3C90`: the selector byte is read from `U8[FFFF8221+4*R14]`.
- `0x3C96–0x3CA0`: the selector is scaled by the 24-byte record stride, and a byte from record `0x4D84+24*selector` is copied into the context buffer.
- `0x3CA2–0x3CB8`: R6 is loaded as a dword from `0x4D98+24*selector` (record base `0x4D84`, field `+0x14/+20)).
- `0x3CBA–0x3CBC`: the loaded pointer is tested; zero branches to `loc_3CD2`, bypassing the indirect call.
- `0x3CCA`: only a nonzero loaded pointer reaches `JSR @R6`.

The callsite therefore has a local null guard. It does not call address zero.

## Two separate dynamic indices

The two indices have different provenance:

1. **Context index:** R4 at the caller boundary → `R14=extu.b(R4)` → per-context RAM record at `FFFF8220+4*R14).
2. **Descriptor selector:** byte `FFFF8221+4*R14` → record index for the `0x4D84) table and its `+20` pointer field.

The routine does not range-check either byte before using it in indexed address arithmetic. A bounded context input is not sufficient by itself; the corresponding +1 selector byte must also be bounded.

## In-table +20 field results

For the seven known records in `[0x4D84,0x4E2C)`, stride `0x18`, the `+0x14` dword is zero at all indices 0..6. Therefore, when the selector byte is in 0..6, `0x3CB8` loads zero and the null guard suppresses `0x3CCA`.

This does not prove any out-of-range read is zero. For a selector greater than 6, the pointer load uses memory beyond the seven-record table; neither its legal extent nor its target contents are established here.

## Selector writers and the ordinary parser path

The corrected RAM crosswalk identifies the two direct writers to `FFFF8018`:

- `sub_3458`, `0x35BA`: stores its zero-extended entry R4 (held in R12) to `FFFF8018`.
- `sub_360E`, `0x3624`: stores `0xFF` to `FFFF8018` during reset.

The reset routine `sub_360E` also writes `0xFF` to the selector bytes `FFFF8221` and `FFFF8225` at `0x3656) and `0x3682` respectively. The ordinary `sub_3458` parser path copies its accepted SID-map result into `FFFF8221+4*R12` at `0x358A`; the accepted map values are 0..6, while the invalid map result is the `0xFF` sentinel.

Most direct callers of `sub_3B90` pass `U8[FFFF8018]` in the JSR delay slot (examples: `0x0B0E`, `0x14B2`, `0x18C2`, `0x1F66`, `0x2024`, `0x218A`, `0x2260`, `0x243C`, `0x3F3A`). A separate call from within `sub_3458` at `0x35D6` passes R12 directly.

`sub_3458`'s R12 is the zero-extended entry R4 (`0x346C`). The pinned listing identifies two direct BSR callsites, both inside `sub_36A6`: `0x37E8` with delay slot `0x37EA: mov #1,r4`, and `0x381A` with delay slot `0x381C: mov #0,r4`. No other direct BSR/JSR reference to `sub_3458` appears in the listing's textual xrefs. Therefore, on these two identified entry paths, `sub_3458` stores only 1 or 0 to `FFFF8018`; together with reset `0xFF`, the `FFFF8018`-sourced calls to `sub_3B90` have the candidate context set `{0,1,0xFF}`. Treat this as a bound for the identified direct-entry paths, not as proof excluding any unclassified indirect entry to `sub_3458`.

For context values 0/1 that pass through the ordinary parser path, the +1 selector fields are exactly the accepted SID-map indices 0..6 (or the reset/error sentinel `0xFF` depending on path state). For selector values 0..6 the +20 fields are all zero and the call is suppressed. The `0xFF` sentinel indexes outside the seven-record table and is not adjudicated.

## Other caller forms

The listing also contains calls that do not use `FFFF8018` directly:

- `0x16DC` passes the current GBR byte from `sub_15CC` (GBR=`FFFF827D`).
- `0x413C` passes the current GBR byte from `sub_3D1E` (GBR=`FFFF8220`).
- `0x35D6` passes R12 from `sub_3458`.

Those are distinct context sources and do not inherit the ordinary `FFFF8018) value assumptions. Their full ranges, plus the relationship between their selected context entries and the +1 selector bytes, remain open.

## Disposition

- The exact target expression at `0x3CCA` is `U32[0x4D98+24*U8(FFFF8221+4*R14)]`, where `R14=extu.b(R4)`.
- For selector IDs 0..6, the +20 pointers are zero and the local null guard suppresses the call.
- The standard parser path sets selector IDs 0..6; reset sets `0xFF`. The `FFFF8018) producer is tied to `sub_3458)'s unbounded incoming R4/R12 or reset FF, and separate callers also supply other GBR/register context bytes.
- No complete caller-context domain or selector domain is proven. `0x3CCA` remains unresolved; do not promote a caller-supplied RAM pointer or a descriptor target based only on the first seven table rows.

## Reconciliation boundary

The published call graph remains Batch 14: 6,443 resolved edges; 119 unresolved observations (11 R6 +108 non-R6); 2,068 summary rows; 1,878 function-index rows; 7,851 nodes; 10,722 typed relationships.

This note is evidence-only. It does not modify the generated graph, unresolved register, summary, nodes, or typed relationships. No ROM, calibration, XML/XDF/A2L, annotated listing, ECU state, hardware, or tooling was changed.
