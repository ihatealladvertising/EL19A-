# WO90146 - 0x083A4 unresolved dynamic surface trace (bounded)

**WO:** WO90146 (owner `aistudio-sh705x-worker2-wo90146-20261206`)
**Target:** VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Listing:** `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`)
**Manifest row:** `EVIDENCE/EL19A_84_SURFACE_ASSIGNMENT_MANIFEST_V1.tsv` (WO90146 / 0X083A4).

## Target bytes / geometry (revalidated)
- ROM 0x083A4 (29 bytes / 0x1D as manifest): `01 14 00 1E 00 00 7B 4D FF FF 80 28 78 50 FF FF 60 16 06 0A 14 18 28 4B 50 6E 32 98 28`.
- Byte at 0x083A4 = `0x01` (u8). No table-lookup helper call keyed to this root found (consistent with resolver `calls:[]`); treated as scalar/control byte candidate per resolver.

## Actual code read (verified)
- `0x0007BAD2` (`loc_7BAC4`, file 0x7BAC4): `mov.l off_7BBA0,r5` then `mov.b @r5,r2` then `extu.b r2,r2` — reads U8 at ROM 0x000083A4.
- Pointer literal: `off_7BBA0` at `0x0007BBA0` = `.data.l byte_83A4` (`00 00 83 A4`). Literal location is not the read PC.
- Call path into loc_7BAC4: `loc_70C3C` (`0x00070C3C`, PR save) bsr `sub_70C80` then `jmp @r2` to `loc_7BAC4` (`0x00070C44`, delay-slot `lds.l @r15+,pr`). `off_70C48` holds `0x0007BAC4`. `loc_70C3C` is referenced by data pointer at `0x00021874` (`.data.l loc_70C3C` in off_21870-adjacent table).

## Use / branch / sinks (bounded)
- In `loc_7BAC4`: if `U8[FFFF33B8+0x0E]` (via r6=0x12844, byte +6) bit7 set, returns early (bt loc_7BB8A). 
- Computes threshold = `200` (`r4=0xC8 extu.b`) * `U8[0x083A4]` (macl). Compares `U16[FFFF33C2]` (r1=0xFFFF33B8, `mov.w @(h'A,r1)`) >= threshold.
- On >= threshold: clears `U16[FFFF33C2]` to 0 and sets bit5 (`0x20`) in `U8[FFFF3612]` (`FFFF3610+2`).
- Also checks `U16[FFFF33C4]` vs `0x3E8` (word_7BB90) clearing and setting `U8[FFFF3611]` bit5; checks `U16[FFFF33C6]` vs `200 * U8[0x8707]` (off_7BBA8) clearing and setting `U8[FFFF3611]` bit3. Additional gate uses FFFF3628/F834C1/FFFF2D2C/FFFF38DF flags to increment counters; else clears U16[FFFF33C2/33C4/33C6].
- First RAM stores/sinks observed: `FFFF33C2`, `FFFF33C4`, `FFFF33C6` (word clears/increments), `FFFF3611`, `FFFF3612` (flag bits). These match resolver scalar reads/writes.

## Resolver cross-check
- Resolver scalar row (proof=false): pcs `0x7BAD2`, reads `FFFF33C2,FFFF33C4,FFFF3612`, writes `FFFF33C2,FFFF33C4,FFFF3611,FFFF3612` — consistent with observed code. Resolver did not list FFFF33C6/FFFF3611 reads in that row but code also touches FFFF33C6 and reads FFFF3611 via RMW; bounded note only.

## Classification / unresolved boundary
- **Bounded classification:** raw U8 scalar/control constant (value 0x01) used as multiplier for a counter-threshold test in loc_7BAC4; not a table-lookup root, not an axis.
- **Unresolved:** physical meaning/name/unit of 0x083A4 and of counters FFFF33C2/33C4/33C6 and flags FFFF3611/3612 remain unproven. No producer/consumer semantic naming beyond observed stores. No donor semantics. No XML/ROM/LST edits.
