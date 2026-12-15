# WO90315 — Bounded FFFFBBAD writer audit (V1)

**Date:** 2026-12-15  
**Target:** `upload/E1JD60D.dat`, decoded with the repository's canonical Consult `%6` decoder.  
**Scope:** Follow PC-relative word-literal loads of `0xBBAD` to determine whether the loaded address is written directly. This is a bounded static audit, not a whole-program alias or initialization proof.

## 1. Decode and scan basis

- Decoded image: 524,288 bytes.
- `%6` frames: 16,562.
- Frame checksum errors: 0.
- Executable scan windows used by this task: `[0x00000,0x0680C)` and `[0x0C22E,0x80000)`.
- PC-relative `MOV.W @(PC),Rn` instructions resolving to literal word `0xBBAD`: **106**.
- Of these, **45** are immediately followed by an indirect load through the register that received `0xBBAD`. These are direct-read candidates, not 45 independently classified semantic uses.

The loaded signed word `0xBBAD` sign-extends to `0xFFFFBBAD` on SH-2. The specific reader previously traced at `0x05EB3C` remains a confirmed read of byte `[0xFFFFBBAD]`, followed by tests of bits 6 and 5.

## 2. No direct write to byte 0 found in the bounded literal-site audit

Each of the 106 literal-load sites was followed for up to 24 sequential instructions, stopping when the loaded base register was overwritten. Candidate store opcodes were checked against the SH-2 store forms, including direct register-indirect and displacement stores.

**Result:** no confirmed store to exact address `0xFFFFBBAD` was found in this bounded pass.

Two apparent exact-address store candidates from the first rough scan were rejected:
- `0x00002460` (`0x0002`) is not an SH-2 `MOV.L Rm,@Rn` store opcode; the earlier mask had omitted the required top opcode nibble.
- `0x000024CE` (`0x05E0`) is not an SH-2 `MOV.B Rm,@Rn` store opcode for the same reason.

A further apparent candidate at `0x46E7C` is also rejected: the register loaded with `0xBBAD` at `0x46E54` is overwritten by a later PC-relative load before `0x46E7C`. That instruction therefore does not write to `0xFFFFBBAD`.

This is a bounded negative result only. It does not rule out writes through computed pointers, block initialization/copy routines, or aliases not represented by a nearby literal load.

## 3. Confirmed adjacent-field access at 0x2A590–0x2A5A8

At `0x2A590`, the code loads `0xBBAD` into R11 from literal `0x2A5DE`, then:

| PC | Opcode | Operation | Effect |
|---|---|---|---|
| `0x2A590` | `0x9B25` | `MOV.W @(PC),R11` | R11 = `0xFFFFBBAD` |
| `0x2A592` | `0x6D03` | `MOV R0,R13` | Copies R0 to R13 |
| `0x2A594` | `0x60B0` | `MOV.B @R11,R0` | Reads byte `[0xFFFFBBAD]` |
| `0x2A596` | `0xC920` | `AND #0x20,R0` | Isolates bit 5 |
| `0x2A598` | `0x2008` | `TST R0,R0` | T=1 if bit 5 is clear |
| `0x2A59A` | `0x8D03` | `BT/S 0x2A5A4` | Branches when bit 5 is clear; delay slot `0x2A59C` |
| `0x2A59E` | `0xE2B2` | `MOV #0xB2,R2` | Executed when bit 5 is set |
| `0x2A5A0` | `0x602C` | `EXTU.B R2,R0` | R0 = `0xB2` on bit-5-set path |
| `0x2A5A8` | `0x8B05` | `MOV.B R0,@(5,R11)` | Writes to `0xFFFFBBB2`, not `0xFFFFBBAD` |

On the bit-5-clear path, R0 remains zero and the later store writes zero to `0xFFFFBBB2`. On the bit-5-set path, the intervening instructions set R0 to `0xB2`, and the store writes `0xB2` to `0xFFFFBBB2`.

This is a verified base-plus-five access associated with the same `0xFFFFBBAD` base. It supports treating the address as the start of an object-like RAM region with at least one accessed field at offset `+5`. It does **not** prove that the byte at offset zero is written, nor does it identify the object's physical meaning.

## 4. What this tells us about the earlier ASCD-gated reader

The `0x05EB3C` path tests bits 6 and 5 of `[0xFFFFBBAD]` only when `0x06D6B.bit0` is set. The independent `0x2A590` path also tests bit 5 of `[0xFFFFBBAD]`, then conditionally writes a separate byte at `[0xFFFFBBB2]`.

Thus bit 5 is used by at least two code paths, one of which is gated by the ASCD-correlated configuration bit. This makes `0xFFFFBBAD` a shared state byte or the first byte of a shared RAM object more plausible than an ASCD-exclusive status flag. That remains a structural inference; no semantic name is assigned.

## 5. Stop condition and next useful discriminator

Do not expand this into a trace of all 106 literal loads.

The next useful check, if WO90315 is continued, is a targeted search for initialization or computed-pointer writes to the RAM object spanning `0xFFFFBBAD..0xFFFFBBB2` (e.g. startup zero/copy tables or a single base-pointer setup that reaches this object). Stop if the repository's existing startup/RAM-init evidence cannot anchor that range. Do not infer ASCD meaning from the address alone.

## 6. Limits

- No direct write to `0xFFFFBBAD` is confirmed by this bounded pass.
- `0xFFFFBBB2` is a confirmed adjacent destination at offset `+5`.
- The `0x05EB3C` branch still proves only that `0x06D6B.bit0` gates subsequent tests of bits 6 and 5 in the RAM byte.
- No claim is made that this object is an ASCD structure, cruise-control strategy block, or OEM-named symbol.
- No ROM, A2L, XML, calibration, scanner, or semantic-definition files were changed.
