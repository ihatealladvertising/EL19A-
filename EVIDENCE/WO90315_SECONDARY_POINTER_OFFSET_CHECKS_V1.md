# WO90315 — Secondary pointer-offset checks (V1)

**Date:** 2026-12-15  
**Scope:** Two short, local checks for the remaining data-location leads. No full caller/callee trace was started.

## 1. 0x09AAC / 0x09AB4 and the candidate GBR base 0x9A93

The only PC-relative longword load of literal `0x00009A93` in the scanned executable window is at `0x13B76` (`MOV.L @(PC),R0`), followed by `LDC R0,GBR` at `0x13B78`.

The candidate data locations are:
- `0x09AAC = 0x9A93 + 0x19`
- `0x09AB4 = 0x9A93 + 0x21`

The function-local code after the GBR setup was checked for the exact GBR-relative byte-load forms at offsets `+0x19` and `+0x21` (`0xC419` and `0xC421`). Neither occurs in this routine. The routine does contain a different GBR-relative access at `0x13B80` (`0xC49C`, read at `GBR+0x9C`), so the GBR setup is real, but it does not demonstrate consumption of either ASCD-associated byte.

**Result:** the `0x9A93` arithmetic coincidence remains an unconfirmed pointer-base hypothesis. Do not connect `0x09AAC` or `0x09AB4` to that routine.

## 2. 0x0BDCC = 0x0BDA4 + 0x28

Revalidated 160 PC-relative `MOV.L @(PC),Rn` loads of literal `0x0000BDA4` in the scanned executable windows.

A bounded local check followed each load for 12 sequential instructions and looked for:
- direct `MOV.L @(10,Rn),Rm` (the exact +0x28 longword displacement form);
- an immediate `ADD #+0x28` or `ADD #-0x28` to the loaded base followed by an indirect byte/word/longword read.

No such access candidate was found.

**Result:** no simple local `+0x28` access to `0x0BDCC` is established. This does not exclude a later computed pointer, indexed access, or a copied structure; it is not a reason to trace all 160 references.

## 3. Stop decision

The current evidence does not justify a long trace of either pointer candidate:
- `0x09AAC` / `0x09AB4`: no exact offset use in the one routine that sets GBR to the candidate base.
- `0x0BDCC`: no simple local +0x28 access after the 160 `0xBDA4` literal loads.

Retain all three locations as unresolved ASCD-correlated data bytes. The next useful advance requires a new anchor (a concrete pointer/copy operation, target-specific symbol, or runtime memory capture), not an exhaustive linear trace of unrelated code.

No ROM, A2L, XML, calibration, scanner, or semantic-definition files were changed.
