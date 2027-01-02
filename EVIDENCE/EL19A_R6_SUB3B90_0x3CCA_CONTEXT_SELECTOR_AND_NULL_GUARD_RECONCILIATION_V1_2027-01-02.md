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

The pinned listing contains 22 call instructions targeting `sub_3B90`. Twenty-one source R4 from `U8[FFFF8018]`: some load the byte through R6/R7, while the calls at `0x16DC` and `0x413C` read `@(0,GBR)` after their respective code regions set GBR to `FFFF8018` at `0x1626` and `0x4104`. The remaining call at `0x35D6` is inside `sub_3458` and passes R12 directly. The corrected RAM crosswalk identifies only two direct byte writers to `FFFF8018`: `sub_3458` at `0x35BA` and the reset path `sub_360E` at `0x3624`.

`sub_3458`'s R12 is the zero-extended entry R4 (`0x346C`). The pinned listing identifies two direct BSR callsites, both inside `sub_36A6`: `0x37E8` with delay slot `0x37EA: mov #1,r4`, and `0x381A` with delay slot `0x381C: mov #0,r4`. No other direct BSR/JSR reference to `sub_3458` appears in the listing's textual xrefs. Therefore, for the enumerated direct callers, `FFFF8018` and the `0x35D6` R12 argument are in `{0,1}` after the corresponding parser call, or `0xFF` after reset. This is a bound for the identified direct-entry paths, not proof excluding any unclassified indirect entry to `sub_3458`.

For context values 0/1, the ordinary parser path writes an accepted SID-map index 0..6 to the corresponding selector byte `FFFF8221` or `FFFF8225`; reset writes `0xFF`. In-table selector values 0..6 load zero from the +20 field and are suppressed by the local null guard. For selector `0xFF`, the exact hash-verified target ROM gives `U32[0x6580]=0xFFFFFFFF`; the value is nonzero, so the local null guard does **not** suppress `0x3CCA`. The JSR target value is `0xFFFFFFFF`, outside the seven-record table and not a valid in-table callback pointer. A first-level context of `0xFF` computes the status/selector bytes as `FFFF861C/FFFF861D` (base `FFFF8220` plus `4*0xFF`); these are real RAM locations with multiple readers. The corrected crosswalk identifies selector-byte writes in `sub_756E0` at `0x7574C`, `0x75762`, and `0x75774`. That routine reads the existing byte at `0x7573C` and sets or clears only bit 1, preserving every other bit. No constant initialization of the full selector byte is established, so its complete index domain remains unknown.

The earlier alternate-source interpretation of the calls at `0x16DC` and `0x413C` was incorrect: both inherit `GBR=FFFF8018`, not `FFFF827D` or `FFFF8220`.

## Disposition

- The exact target expression at `0x3CCA` is `U32[0x4D98+24*U8(FFFF8221+4*R14)]`, where `R14=extu.b(R4)`.
- For selector IDs 0..6, the +20 pointers are zero and the local null guard suppresses the call.
- The standard parser path sets selector IDs 0..6; reset sets `0xFF`. For the enumerated direct callers, the first-level context set is `{0,1,0xFF}`; selector `0xFF` and context `0xFF` still leave out-of-table / alternate-RAM reads unresolved.
- No complete caller-context domain or selector domain is proven. `0x3CCA` remains unresolved; do not promote a caller-supplied RAM pointer or a descriptor target based only on the first seven table rows.

## Reconciliation boundary

The published call graph remains Batch 14: 6,443 resolved edges; 119 unresolved observations (11 R6 +108 non-R6); 2,068 summary rows; 1,878 function-index rows; 7,851 nodes; 10,722 typed relationships.

This note is evidence-only. It does not modify the generated graph, unresolved register, summary, nodes, or typed relationships. No ROM, calibration, XML/XDF/A2L, annotated listing, ECU state, hardware, or tooling was changed.
