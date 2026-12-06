# WO90158 — Trace 0x0E7E0 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90158.

## Result

- Root 0x0E7E0: bytes at 0x0000E7E0 (within dword_E7C0, offset 0x20): `14 14 14 14 14 0A 00 00`.
- Caller: sub_4FF82 at 0x0004FFB8 reads FFFF84B8 (b) as r5; r4=0xE7E0 set at 0x0005000? (mov.l off_...; h'E7E0) jsr sub_22DF8 at 0x00050014. Result r2.
- Sink per catalog: FFFF120E:b at 0x50020.
- Post-write: FFFF1E71:b at 0x5003A.
- Aliases: FFFF1E67, FFFF84BF, FFFF9934, FFFF2CAC, FFFF1E66.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
