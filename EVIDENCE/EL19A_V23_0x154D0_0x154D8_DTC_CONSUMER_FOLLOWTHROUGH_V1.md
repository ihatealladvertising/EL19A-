# EL19A V23 target consumer follow-through — 0x154D0 / 0x154D8

**Date:** 2026-12-23  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f9d64fd6a`  
**Annotated listing archive blob:** `d07ae7727a23b6781cfcae7babcbd448f8429d20`

## Finding

The two 8-point UBYTE vectors previously retained as generic curves with weak M4R knock-family shape hits are now traced through the target diagnostic decisions:

- `0x154D0` is a threshold lookup in the **P2138 D/E sensor-correlation** diagnostic path.
- `0x154D8` is a threshold lookup in the **P2135 A/B sensor-correlation** diagnostic path.

Both are raw diagnostic thresholds, not knock-count or knock-integration surfaces. The target DTC writer index links the downstream fault calls to P2138 (slot 170) and P2135 (slot 176). The generic SAE code descriptions identify the monitored sensor-pair family; they do not prove the exact mapping of every EL19A RAM channel to a named physical sensor channel.

## Shared helper contract

Both roots use `sub_22DF8`, the 8-point UBYTE interpolator. The helper's implicit query grid is `[0,32,64,96,128,160,192,224]`, with upper query bound `0xE0`. There is no explicit ROM axis pointer.

Both callers double a UBYTE input and saturate the result to `0xFF` before calling the helper. The returned UBYTE is then used as a limit in sensor-difference comparisons.

**Definition boundary:** retain the table bytes as `Raw_UBYTE`; retain the helper grid as raw query coordinates; do not assign volts, percent, or a donor conversion formula. The physical meaning of the query and threshold scale has not been independently proven.

## 0x154D0 — P2138 D/E correlation threshold

### Structure and query

- ROM extent: `0x154D0–0x154D7`, UBYTE 8×1.
- Raw values: `[34,47,60,120,160,160,160,160]`.
- Bytes: `22 2F 3C 78 A0 A0 A0 A0`.
- Table pointer literal: `0x985CC` → `0x154D0`.
- Helper pointer literal: `0x985D0` → `sub_22DF8`.
- Call: `jsr @r2` at `0x98586`, in `sub_98442).

At `0x98570`, the caller reads UBYTE `FFFF987A`. It doubles the value and saturates at 255 before the helper call:

```
0x98570  mov.b   U8[FFFF987A], r0
0x98572  mov     #0xFFFFFFFF, r5
0x98574  extu.b  r5, r5                 ; r5 = 255
0x98576  extu.b  r0, r6
0x98578  shll    r6                    ; query = 2 × input
0x9857A  extu.w  r6, r6
0x9857C  cmp/gt  r5, r6
0x9857E  bt      loc_98582
0x98580  mov     r6, r5                 ; otherwise use doubled input
0x98582  R4 = 0x154D0
0x98584  R2 = sub_22DF8
0x98586  jsr     @r2
```

Thus the caller-side query is `min(2*U8[FFFF987A],255)`. The snapshot evidence links `FFFF987A` to source `FFFF9930`, but does not identify this byte as a particular physical D/E channel.

### Threshold comparisons and DTC gates

- `0x9858E`: `extu.b R0,R6`; the helper's returned UBYTE is the threshold value.
- `0x98592`: `cmp/gt R6,R4`; compare against the first precomputed UWORD sensor-difference candidate.
- `0x9859C`: `cmp/gt R6,R7`; compare against the second precomputed UWORD sensor-difference candidate in the stack local.
- The pre-call arithmetic uses UWORD source values including `FFFF9872`, `FFFF9874`, `FFFF987C`, and `FFFF9880`. The listing proves two separate difference candidates reach the threshold comparisons; the precise D/E physical channel assignment is not established.

Additional monitor gates include `FFFF99F0.bit6`, UBYTE `FFFF84D4+0x56` (snapshot `FFFF852A`) compared against `0x64`, `FFFF3628+6.bit7`, and `byte_12844+0x3A` bit checks. The monitor maintains state byte `FFFF35CE`, including bit 4.

- **Fault path:** `0x9860C` calls `sub_71F74` with argument `0xAA`; the DTC writer index maps it to slot 170 / P2138.
- **Separate pass-clear path:** `0x98562` calls `sub_80334(0xAA)` on an earlier alternate branch, before the table lookup. It bypasses this lookup and is not a post-lookup output write.

### Interpretation

The target-side role is a P2138 D/E sensor-correlation threshold curve. The standard code description is “Throttle/Pedal Position Sensor/Switch D/E Voltage Correlation.” The call path supports that DTC-level function, but `FFFF987A` is only linked by snapshot alias to `FFFF9930`; exact physical channel ownership and threshold engineering units remain unresolved.

## 0x154D8 — P2135 A/B correlation threshold

### Structure and query

- ROM extent: `0x154D8–0x154DF`, UBYTE 8×1.
- Raw values: `[22,28,35,60,80,80,80,80]`.
- Bytes: `16 1C 23 3C 50 50 50 50`.
- Table pointer literal: `0x989AC` → `0x154D8`.
- Helper pointer literal: `0x989B0` → `sub_22DF8`.
- Call: `jsr @r2` at `0x98948`, in `sub_9881E`.

At `0x98932`, the caller reads UBYTE `FFFF98FC`, doubles it and saturates at 255 before calling the helper:

```
0x98932  mov.b   U8[FFFF98FC], r0
0x98934  mov     #0xFFFFFFFF, r5
0x98936  extu.b  r5, r5                 ; r5 = 255
0x98938  extu.b  r0, r6
0x9893A  shll    r6                    ; query = 2 × input
0x9893C  extu.w  r6, r6
0x9893E  cmp/gt  r5, r6
0x98940  bt      loc_98944
0x98942  mov     r6, r5                 ; otherwise use doubled input
0x98944  R4 = 0x154D8
0x98946  R2 = sub_22DF8
0x98948  jsr     @r2
```

Thus the caller-side query is `min(2*U8[FFFF98FC],255)`. Snapshot evidence links `FFFF98FC` to `FFFF99B2`, but does not prove the physical A/B channel identity. Separately, `FFFF98FE` is established as a snapshot mirror of `FFFF99B4`, Absolute Throttle Position / OBD PID 0x11; that single source does not settle the identities of all A/B inputs.

### Threshold comparisons and DTC gates

- `0x9894C`: `extu.b R0,R6`; the helper's UBYTE result becomes the threshold.
- `0x98954`: `cmp/gt R6,R4`; compare against the first precomputed UWORD sensor-difference candidate.
- `0x9895E`: `cmp/gt R6,R7`; compare against the second UWORD sensor-difference candidate in the stack local.
- The preceding difference calculation reads UWORD values from `FFFF98F8`, `FFFF98FA`, `FFFF98FE`, and `FFFF9902`. The exact physical channel assignment for each is not fully established.

Additional gates include `FFFF99F0.bit6`, `FFFF84D4+0x56` / snapshot `FFFF852A >= 0x64`, `FFFF3628+6.bit7`, `byte_12844+0x3B.bit3`, and `FFFF34C1` / `FFFF1F9A` monitor-state and cooldown checks. The routine maintains state byte `FFFF3605` (`FFFF35CB+0x3A`), including bit 1.

- **Fault path:** `0x989DC` calls `sub_71F74` with argument `0xB0`; the DTC writer index maps it to slot 176 / P2135.
- **Separate pass-clear path:** `0x98A0C` calls `sub_80334(0xB0)` on an alternate path. It is not the threshold-exceed branch.

### Interpretation

The target-side role is a P2135 A/B sensor-correlation threshold curve. The standard code description is “Throttle/Pedal Position Sensor/Switch A/B Voltage Correlation.” The call path supports that DTC-level function, but the complete A/B RAM-channel mapping and threshold engineering units remain unresolved.

## Why the knock interpretation is rejected

The prior M4R `ip_itc_knk[0]` candidates were based on 8-point value-shape correlation. They are not a semantic match:

- Their own declared A2L axis is RPM (approximately 992–6016 RPM), with donor values from 0 to 14.
- These EL19A curves are called by `sub_98442` / `sub_9881E`, their outputs are compared to sensor-difference candidates, and the relevant fault paths write P2138 / P2135.
- No target evidence links either lookup to knock detection, knock count accumulation, knock integration time, or ignition retard.

Retain the M4R candidate rows as historical search evidence, but reject them as functional assignments. Do not apply donor units or scaling.

## Definition disposition

| Address | Target-supported role | Retained representation |
|---|---|---|
| `0x154D0` | P2138 D/E sensor-correlation threshold | Raw UBYTE; fixed raw helper grid; channel identity and units unresolved |
| `0x154D8` | P2135 A/B sensor-correlation threshold | Raw UBYTE; fixed raw helper grid; channel identity and units unresolved |

The historical WO90218 / WO90219 RECORD_ONLY reports remain unchanged. This follow-through extends their reader traces through the target DTC decision and writer paths. No calibration bytes, table payloads, storage widths, endianness or physical scaling formulas were changed.
