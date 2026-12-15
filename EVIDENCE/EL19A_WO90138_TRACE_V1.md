# WO90138 — Validate M4R lead 0x1501C against EL19A target

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90138.

## Result

M4R lead 0x1501C IS present in the EL19A target. Single callsite at PC 0x65B54: `mov.l off_65C1C, r4 ; h'1501C` then `jsr @r2` (sub_22E60 lookup). Table base r4 = 0x1501C.

Query index source: U16 at FFFF33E6+6, extended and shifted left 7 (shll2 x3 + shll), clamped to 0xFFFF when above 0xFFFF (0x65B4E-0x65B52). At 0x65B5A result (r0) stored to FFFF2150+0x54E (U16[FFFF269E]).

sub_22E60 behavior: if index >= 0xE000, returns U16 at table base + 0xE (0x1502A); otherwise interpolates via loc_234E8.

## Reachability

The callsite sits in sub_65B3A, invoked only from sub_659FC (0x65A12), which is invoked only from loc_659EE (0x659F0). loc_659EE appears solely as an entry in an unreferenced 41-word function-pointer table at 0x219C0; no code reference to that table was identified in the pinned listing. Therefore static reachability of this callsite is unproven and must be treated as bounded. No donor/M4R semantics transferred.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Static reachability of loc_659EE / sub_65B3A (unreferenced table at 0x219C0).
- Physical meaning of the 0x1501C table.
- Downstream consumer of U16[FFFF269E].
