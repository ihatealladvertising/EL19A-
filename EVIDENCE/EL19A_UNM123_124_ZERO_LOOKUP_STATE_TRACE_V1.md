# EL19A UNM_123 / UNM_124 — paired zero lookups in a two-phase state machine V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** two separate 8×1 UBYTE all-zero lookup vectors; their results are persisted as zero-valued branch flags and participate in state transitions. No physical semantics.

## Target objects

The frozen UNM inventory records:
- UNM_123: `0x0F136–0x0F13D`, 8×1 UBYTE, EL19A all zero; EL13A comparison `05 05 05 05 05 05 05 05`.
- UNM_124: `0x0F13E–0x0F145`, 8×1 UBYTE, EL19A all zero; EL13A comparison `05 05 05 05 05 05 05 05`.

These are two adjacent but separate table pointers and result cells. Do not combine them into a 16×1 vector.

## Reader routine and corrected PC attribution

Both reads occur in the routine beginning at `loc_34820` (prologue at `0x34820`), not in `sub_346E0`. `sub_346E0` is a separate short helper at `0x346E0–0x346F8`, called earlier at `0x3477C`.

The frozen inventory's `sub_346E0@0x34AF2` and `sub_346E0@0x34B48` are pointer-load locations, not helper call PCs:
- UNM_123 pointer `0x0F136` loaded from `off_34C94` at `0x34AF2`; actual `sub_22DF8` call at `0x34AF8`.
- UNM_124 pointer `0x0F13E` loaded from `off_34CA4` at `0x34B48`; actual `sub_22DF8` call at `0x34B4E`.

Both calls use the same UBYTE query `U8[FFFF84C2+4] = U8[FFFF84C6]`, loaded at `0x34AF4` / `0x34B4A`. `sub_22DF8` uses the implicit eight-point grid `0,32,64,96,128,160,192,224`, interpolates below 224 and returns entry 7 for q≥224. With each vector all zero, each helper result is exactly zero for every UBYTE query.

## State input and mutually exclusive write paths

The routine loads a 32-bit state value from `FFFF2F00+4 = FFFF2F04` into R12 at `0x34AD6`. A local flag in R2 is either zero or `0x80`, produced by the earlier flag/branch logic at `0x34AD2–0x34AE8`.

### UNM_123 / table F136

The first lookup executes when the entry state `FFFF2F04=0` and the local R2 flag is nonzero:
- `0x34AE4` tests R12; nonzero state branches to the alternate state handling at `loc_34B10`.
- With R12=0, `0x34AEA` tests R2; if zero, the lookup is skipped; if nonzero, table F136 is called at `0x34AF8`.
- The zero result is stored at `FFFF1EBD+0x8E = FFFF1F4B` at `0x34B08`.
- R12 is set to 2 at `0x34AF0` and written back to `FFFF2F04` at `0x34B06`.

The first consumer is in the state-2 branch at `0x34B20`: when R12=2 and the local flag is nonzero, it reads `FFFF1F4B`. If the byte is zero, the `bt loc_34B88` at `0x34B24` sets R12=1; otherwise further threshold gates are evaluated. If the local flag is zero, the path instead sets R12=0 at `loc_34B84` without reading the stored byte.

### UNM_124 / table F13E

The second lookup executes when the entry state `FFFF2F04=1` and the local R2 flag is zero:
- The state-2 comparison at `0x34B10–0x34B14` falls through to the state-1 check at `0x34B3A–0x34B3E`.
- With R12=1, `0x34B40` tests R2; if nonzero, the lookup is skipped; if zero, table F13E is called at `0x34B4E`.
- The zero result is stored at `FFFF1EBD+0x8F = FFFF1F4C` at `0x34B5E`.
- R12 is set to 3 at `0x34B46` and written back to `FFFF2F04` at `0x34B5C`.

The first consumer is in the later state-not-1/not-2 branch at `0x34B7E): when the local flag is zero, it reads `FFFF1F4C`. If the byte is zero, the branch falls through `loc_34B84` and sets R12=0; if nonzero, it proceeds to `loc_34B8C`. If the local flag is nonzero, it sets R12=1 at `loc_34B88` without reading the stored byte.

The two lookup calls are mutually exclusive in a single invocation (state 0 + flag set versus state 1 + flag clear), but can participate in successive state transitions. With both target results zero, the observed transitions include 0→2 on the first call, then 2→1 when its stored zero is consumed under the flag gate; and 1→3 on the second call, then 3→0 when its stored zero is consumed under the alternate flag gate. Other flag and threshold branches remain active.

## Conclusion and limits

UNM_123 and UNM_124 are separate all-zero 8×1 UBYTE lookups sharing one query and helper. They are not a 16×1 curve and not two physical calibration maps on current evidence. Their zero results are persisted at `FFFF1F4B` and `FFFF1F4C` and used as branch flags in a two-phase state machine built around `FFFF2F04`. The state transitions and flag values are proven; the meaning of the state and flag is not.

The target payload bytes in this report are taken from the frozen UNM inventory; this pass did not independently extract the table bytes from the hash-pinned ROM. No V7 XML objects exist at `0x0F136` or `0x0F13E`; no XML change is made. If represented, keep two separate raw constant-zero vectors with static index 0–7 and classify as non-tunable/state data, not physical calibration.

**Confidence:** HIGH for call PCs, table pointers, shared query, helper contract, result destinations and state-branch mechanics; MEDIUM for complete upstream flag production; LOW / unresolved for physical meaning.

**No-repeat boundary:** do not repeat the zero payloads or fixed helper grid. Reopen only if new evidence identifies the state machine's external meaning or the local flag producer.
