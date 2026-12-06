# WO90188 — Trace 0x0FC90 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90188.

## Result

- Root 0x0FC90: bytes at 0x0000FC90 (16 bytes): `84 60 84 60 86 40 87 80 85 A0 80 00 80 00 80 00`.
- Caller sub_969C2 (0x000969C2); single callsite 0x000969EE: r4=h'FC90 (0x000969DE), r6=extu.b of byte at FFFF84B4+6 = FFFF84BA (0x000969E0), then shll8 (0x000969E8) making the lookup index = query byte × 256; r5=h'111EA (0x000969E2), jsr sub_22F54 (0x000969E6/0x000969EE).
- Result r0 stored word at FFFF2150+0x68C = FFFF27DC (0x000969F8; r11=h'FFFF2150).
- Alias chain: FFFF84BA <- FFFF84C1 <- FFFF9B20 (resolver, unverified).
- No references to FFFF27DC in LST besides the RAM declaration (no consumers traced).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of the 8-entry uint16 table.
- Downstream consumers of FFFF27DC.
- Full sub_22F54 behavior and the meaning of the ×256 index scaling.
" instructions">
WO90188 trace evidence