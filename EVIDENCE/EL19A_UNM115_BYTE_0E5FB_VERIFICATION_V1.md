# UNM_115 window C — target-byte verification

**Status:** VERIFIED — complete four-byte window  
**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Source archive:** `EVIDENCE/mr18bin.zip` (3,964,411 bytes; Git blob `b027e2d36b5307d269539e0a9917d50b3a36bbcd`; SHA-256 `cc5cbbd3d5d962b94b2d00fd04f533d787c2b72559e36f63066feec649095011`)  
**Extracted member:** `VERSA f501.bin` (1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Related:** WO90043; FND-000048; REC-000049.

## Exact target bytes

The archive member was extracted and independently hash-checked against the pinned EL19A target identity before reading the address window.

| Address | Byte |
|---|---:|
| `0x0E5F0` | `00` |
| `0x0E5F1` | `00` |
| `0x0E5F2` | `00` |
| `0x0E5F3` | `00` |
| `0x0E5F4` | `FF` |
| `0x0E5F5` | `FF` |
| `0x0E5F6` | `FF` |
| `0x0E5F7` | `FF` |
| `0x0E5F8` | `00` |
| `0x0E5F9` | `00` |
| `0x0E5FA` | `00` |
| `0x0E5FB` | `00` |

The complete 12-byte sequence is:

`00 00 00 00 FF FF FF FF 00 00 00 00`

**The previously unresolved byte is `U8[0x0E5FB] = 0x00`.** Window C is therefore fully verified as `00 00 00 00`.

## Reader and scope

Reused target-side reader evidence from FND-000048 / REC-000049:

- Window C extent: `0x0E5F8–0x0E5FB`, four UBYTE entries.
- Reader: `sub_5B336`, load at `0x5B516`.
- Pointer base: `0x0E5F7`; selector range 1–4 from `U8[FFFF84CB]`.
- Branch gate: `FFFF99FE.bit0 = 1`.
- Selected byte stages through `FFFF115C`; `sub_5B772` consumes it at `0x5B8F4` and conditionally updates `FFFF14E8`.

This closes the byte-coverage gap only. The three four-byte windows remain distinct direct-index objects; no curve axis, physical meaning, unit or tunable calibration identity is inferred.

## Disposition

- Window C payload is now complete and hash-grounded.
- The old frozen 11-byte UNM_115 span remains unchanged; this evidence records the additional fourth byte read outside that span.
- No XML, calibration catalogue, ROM, LST or source tool was modified.
