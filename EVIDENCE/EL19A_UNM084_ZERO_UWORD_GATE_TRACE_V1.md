# EL19A UNM_084 Zero-UWORD Gate and State Trace (V1)

## Scope and pinned inputs

Read-only trace of UNM_084 at ROM `0x096B0–0x096B1` in EL19A `VERSA f501.bin`. No existing repository files, ROMs, listings, inventories, XMLs, tools, or Findings records were modified.

- Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
- Comparator: `23710-EL13A-08-C11-MR18DE-CVT.bin` from `EVIDENCE/mr18bin.zip`

## Object and reader correction

UNM_084 is a UWORD_BE object, not two independent bytes:

- EL19A: `00 00` = `0x0000`
- EL13A comparator: `FF FF` = `0xFFFF`

The actual ROM data read is `mov.w @r6,r4` at PC `0x68DBC`, with R6 loaded as `0x000096B0` at `0x68DB8`. The conditional branch at `0x68DBA` executes the read in its delay slot when the byte at effective RAM address `FFFF1FFC` is nonzero.

The inventory's second listed PC, `0x68FCC`, is not a reader: it is the data declaration for the pointer literal `off_68FCC = 0x000096B0`. Only one actual read of this UWORD was found in the reviewed routine.

## Gate and result path

In `sub_68C28`:

1. The routine sets GBR to `FFFF1054` and reads U8[`FFFF1F9A+0x62`] = U8[`FFFF1FFC`] at `0x68DB2`.
2. If that byte is nonzero, it loads the pointer `0x096B0` at `0x68DB8`, branches to `loc_68E5C` at `0x68DBA`, and reads UWORD_BE `0x0000` in the delay slot at `0x68DBC`. This bypasses the alternate calculation beginning at `loc_68DBE`.
3. At `0x68E60`, R4 is stored as UWORD to effective RAM address `FFFF1404` (GBR `FFFF1054` + `0x3B0`).
4. The routine then reads U16[`FFFF161A`] at `0x68E66`, and U8[`FFFF1DD9`] at `0x68E70`. If the existing bit4 is set, U16[`FFFF92B6`] is added to the comparison value at `0x68E7C–0x68E80`.
5. The unsigned comparison at `0x68E86` compares R5 against R4. With the EL19A zero word in R4, R5 is always greater than or equal to R4; the delay-slot `or #0x10,r0` therefore sets bit4. The updated byte is stored to `FFFF1DD9` at `0x68E92`.

Thus, on the `FFFF1FFC != 0` branch, EL19A's zero threshold writes zero to `FFFF1404` and the subsequent unsigned comparison sets `FFFF1DD9.bit4`. This is a branch-specific machine-state result, not a physical semantic assignment.

When `FFFF1FFC == 0`, the routine takes the alternate path. That path tests `FFFF99F7.bit2`, may compare U16[`0x096AE`] against `0xFFFF`, and otherwise computes R4 through lookup/scaling helpers. UNM_084 is not read on that path.

## Verification and unresolved boundaries

- Target ROM bytes at `0x096B0–0x096B1`: `00 00`; EL13A bytes: `FF FF`.
- Listing bytes for `[0x68DB0,0x68E94)`: 228/228 matched the target ROM.
- Pointer literal bytes for `[0x68FCC,0x68FD0)`: 4/4 matched the target ROM.
- No claim of global reader/writer uniqueness or runtime cadence.
- Producer/freshness of `FFFF1FFC`, the operating conditions selecting the zero-word path, and broader consumers of `FFFF1404` / `FFFF1DD9` remain outside this bounded trace.
- No physical meaning, units, or calibration semantics are inferred.

No XML or calibration interpretation changes are proposed. No formal FND/REC records are created. Existing repository files remain unchanged.
