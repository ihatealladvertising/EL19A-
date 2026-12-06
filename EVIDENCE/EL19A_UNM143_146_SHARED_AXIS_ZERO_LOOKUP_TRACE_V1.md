# UNM_143 / UNM_146 — interpolation edge-read boundary audit supplement

Date: 2026-12-05  
Parent finding: FND-000058  
Parent report: `EVIDENCE/EL19A_UNM143_146_ZERO_AXIS_AND_SINK_TRACE_V1.md`  
Source listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Why this supplement exists

The declared objects are eight bytes, but `sub_22EFC` restores the data pointer, adds the selected index, and reads both `data[index]` and `data[index+1]` before calling `sub_231C8`. The upper-end path can therefore read one byte beyond the declared eight-byte object. This audit checks that byte rather than assuming an eight-byte zero vector alone proves every helper result is zero.

The shared raw UBYTE axis is `0x0E2C1–0x0E2C8 = 3C 44 4C 54 5C 64 6C 74`; query is `U8[FFFF85A8]`, hence `q∈[0,255]`. `sub_233CC` returns the last index with the raw query retained on the upper endpoint/equality path. `sub_231C8` uses the high word of the product, without rounding.

## UNM_143 — 0x0F276

- Declared bytes `0x0F276–0x0F27D`: eight zero bytes.
- Possible adjacent endpoint byte `0x0F27E`: `0x00` (and `0x0F27F` is also `0x00`).
- Therefore every adjacent pair the helper can interpolate is zero, including the upper-edge read. Result is exactly zero for all UBYTE queries.

## UNM_146 — 0x0F326

- Declared bytes `0x0F326–0x0F32D`: eight zero bytes.
- Possible adjacent endpoint byte `0x0F32E`: `0x8C`; it is outside the declared object and is not added to its extent.
- For queries below the upper endpoint, the selected in-object data pairs are zero. At/above axis endpoint `q=0x74`, the helper can interpolate from `data[7]=0` to adjacent `data[8]=0x8C` with raw UBYTE fraction `q`. The maximum product is `0x8C×0xFF = 35700 < 65536`; its high word is zero. Thus this edge read also contributes zero for every UBYTE query.

## Disposition

This validates the zero-output statement in FND-000058 without expanding either declared object or assigning physical semantics. Keep both 8×1 UBYTE extents separate; no XML change. Reopen only if a different caller/helper contract or a changed query domain is established.
