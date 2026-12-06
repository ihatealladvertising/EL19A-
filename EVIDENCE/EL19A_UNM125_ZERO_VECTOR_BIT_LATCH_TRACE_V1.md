# EL19A UNM_125 — zero 8-point lookup persists a false flag for bit-7 latch V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** target-read 8×1 UBYTE all-zero lookup; result persists as a zero flag and controls a gated bit-7 clear/set path. Physical meaning unresolved.

## Target object and reader

UNM_125 covers `0x0F146–0x0F14D`, 8×1 UBYTE:
- EL19A: `00 00 00 00 00 00 00 00`
- EL13A comparison: `06 06 06 06 06 06 06 06`.

The pinned listing's data block `dword_F12C` shows zero-filled bytes at `0x0F146–0x0F14D`. In `sub_3D9FC`, pointer `0x0F146` is loaded from `off_3DA64` at `0x3DA0E`; `sub_22DF8` is called at `0x3DA14`.

## Query and helper

GBR is set to `FFFF1D83`. The query is read directly as UBYTE from `FFFF84B4+4 = FFFF84B8` at `0x3DA10`; no pre-call conversion is applied. `sub_22DF8` uses the implicit eight-point grid `0,32,64,96,128,160,192,224`, interpolates below 224 and returns entry 7 for q≥224. Eight zero data bytes force an exact zero result for every UBYTE query.

The returned UBYTE is stored at `FFFF1EBD+0x90 = FFFF1F4D` at `0x3DA20`.

## First consumer and state bit

The routine tests bit 3 of `U8[FFFF861A+4] = U8[FFFF861E]` at `0x3DA06–0x3DA0A`:
- If bit 3 is set, it executes the table lookup, stores `FFFF1F4D=0`, and sets bit 7 of `FFFF1D83+7 = FFFF1D8A` at `0x3DA26`.
- If bit 3 is clear, it takes `loc_3DA28`, reads the previously stored `FFFF1F4D` at `0x3DA2E`, and tests it. If the byte is zero, the `and.b #0x7F` at `0x3DA36` clears `FFFF1D8A.bit7`; if nonzero, the branch to `loc_3DA38` leaves bit 7 unchanged.

Thus, after the table path has stored its target zero, a subsequent bit3-clear invocation reads that zero and clears bit7. The bit3-set path sets bit7. The table output is a persisted false flag in this branch-controlled state update, not an ordinary tunable curve.

Both branches then call `sub_3C590` and `sub_3D4DA`; their downstream effects are outside this bounded trace.

## Conclusion and disposition

UNM_125 is a target-read 8×1 UBYTE constant-zero lookup. It uses raw UBYTE query `FFFF84B8` and the fixed 0–224/step32 helper grid. The zero result is stored at `FFFF1F4D` and used on the alternate path to clear `FFFF1D8A.bit7`. The meaning of the option bit, stored flag and state bit remains unresolved.

No V7 XML object exists at `0x0F146`; no XML edit is made. If represented, preserve the 8×1 extent as a non-tunable constant vector with static index 0–7, not a physical calibration.

**Confidence:** HIGH for payload, pointer, query, helper, result store and bit update; LOW / unresolved for physical meaning and downstream consumers in `sub_3C590` / `sub_3D4DA`.

**No-repeat boundary:** do not repeat the zero payload or helper grid. Reopen only if the state bit or subsequent helper calls acquire proven external meaning.
