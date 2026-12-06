# WO90128 — Discover actual injector/fuel-quantity endpoint

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90128.

## Result

No single injector/fuel-quantity endpoint was identified in this pass. Fuel-related lookups occur via sub_22F54/sub_23128/sub_23144 with table bases 0x0FC40/0x110DA, 0x0FB32/0x10A74, 0x12A0E, 0x12D98, etc. The actual injector actuator write address remains unresolved.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Injector actuator write address and its driving routine.
