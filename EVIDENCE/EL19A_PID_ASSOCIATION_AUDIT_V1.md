# WO90302 — Target PID Association Audit

**Status:** BOUNDED COMPLETE  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Scope:** V22 objects `0x0E800` and `0x0F062` only. No XML edits.

## Executive result

Both proposed associations are clarified, but they are not the same kind of relationship:

- **`0x0E800`:** its target query is derived from **Mode 01 PID `0x0D` vehicle speed**, not PID `0x43` absolute load. The earlier PID-0x43 attribution confused a separate `FFFF860B.bit3` snapshot gate with the query source.
- **`0x0F062`:** its lookup input is the high byte of `FFFFA338`, which the existing RAM/OBD cross-reference maps through a conditional snapshot copy from `FFFFA360` to **Mode 01 PID `0x32` evap-system vapor pressure**. Separately, the lookup result is used as a divisor in a computation that produces **Mode 01 PID `0x04` calculated engine load**. Therefore PID 0x04 is a downstream computational dependency, not the lookup's input PID and not a direct semantic identity for table `0x0F062`.

No physical units or table conversion are promoted for either object.

## 1. Object 0x0E800 — PID 0x0D VSS query

### Target path

The pinned target trace records the snapshot and lookup sequence:

1. At `0x46980`, a gated snapshot path copies `U8[FFFF8531]` into `U8[FFFF1215]`. The source is the snapshot mirror of `FFFF84D4+0x5D`.
2. The source cell `FFFF8531` is identified as the Mode 01 PID `0x0D` vehicle-speed image by the target PID mapping evidence (2 km/h per source count in that diagnostic representation).
3. At `0x46AA0..0x46ABC`, the lookup query is `min(4 * U8[FFFF1215], 255)`; the `0x0E800` lookup result is stored at `U8[FFFF1214]`.
4. At `0x46AF0..0x46B62`, the result is compared with `U16[FFFF85AC] - U16[FFFF1372]`, feeding `U8[FFFF1FDE]=100`, `U8[FFFF1DE2].bit0`, and `U8[FFFF1E73].bit7`.

### Erratum resolved

`U8[FFFF860B].bit3` is a snapshot-capture gate at `0x46980`; it is not the lookup query. The older resolver association of PID `0x43` to the `0x0E800` query is superseded. The bit and its gate must not be mistaken for the actual query source.

### Disposition

**CONFIRMED target query identity: PID 0x0D VSS.** The query multiplier and saturation are target arithmetic. The table's physical function, engineering units, and full downstream feature meaning remain outside this evidence; retain raw table values and do not label the table as a vehicle-speed limiter.

## 2. Object 0x0F062 — PID 0x32 input, PID 0x04 downstream dependency

### Target lookup path

At callsite `0xAAAF0` in `sub_AAAE0`:

1. The routine loads the UWORD at `FFFFA324+0x14 = FFFFA338`.
2. It takes the high byte and passes it as the query to `sub_22F28` with ROM table `0x0F062`.
3. The returned byte is stored at `FFFF2150+0x848 = FFFF2998` in the return delay slot at `0xAAAFE`.

The target trace establishes the RAM source, high-byte extraction, table/helper, and result store. The PID name for the source is established by the cross-reference chain rather than an in-instruction symbolic label.

### PID 0x32 source association

The RAM/OBD cross-reference maps `FFFFA338` through `FFFFA360` to Mode 01 PID `0x32`, evap-system vapor pressure (SAE `s16(A,B)/4`, Pa). The copy is conditional: `sub_20DCE` copies the UWORD from `FFFFA360` to `FFFFA338` only when the runtime descriptor length is at least `0x18`. The runtime condition and direct writer lineage are not established as unconditional.

Therefore the strongest safe statement is: **the lookup query is a pressure-domain candidate associated with PID 0x32 through a conditional snapshot/cross-reference path**. Do not present the PID label as a direct instruction-level constant or assert that the copy always occurs.

### PID 0x04 downstream relationship

A separate target path in `sub_75BF8` uses the result byte `U8[FFFF2998]` from the `0x0F062` lookup:

- `0x1033C` supplies a denominator lookup using `U8[FFFF85A9]<<8`.
- The routine divides the load-related numerator `U16[FFFF8494]<<8` by the `0x1033C` lookup result.
- At `0x75C54`, it reads `U8[FFFF2998]`, the result previously produced by the `0x0F062` lookup, and conditionally computes `(quotient * 128) / U8[FFFF2998]`.
- It stores the result to `U8[FFFF3478]`; the periodic block copy at `0x21248) places it at `U8[FFFF341C]`.
- The target OBD PID map identifies `FFFF341C` as the response byte for Mode 01 PID `0x04`, calculated engine load.

Thus **the 0x0F062 result participates in the PID-0x04 calculated-load computation as a divisor/rescale input**. This does not make `0x0F062` itself a PID-0x04 lookup, nor does it establish its physical scale. The separate PID-0x32 input association and PID-0x04 downstream dependency must remain distinct.

### Disposition

**CONFIRMED target dataflow:** `0x0F062` lookup result at `FFFF2998` is consumed by the PID-0x04 calculation path.  
**STRONGLY SUPPORTED cross-reference association:** lookup query source `FFFFA338` is conditionally staged from the PID-0x32 mailbox word at `FFFFA360`.  
**UNRESOLVED:** runtime copy-length condition, direct writer/refresh path for `FFFFA338`, normalization meaning of `FFFF2998`, and the table's physical conversion/units.

Do not rename `0x0F062` as a PID-0x04 table. Keep the table raw and preserve both distinct relationships in its evidence note.

## 3. Corrections to prior claims

| Object | Earlier / proposed claim | Corrected interpretation |
|---|---|---|
| 0x0E800 | PID 0x43 Absolute Load query | PID 0x0D VSS query; PID-0x43-related bit is only a separate snapshot gate |
| 0x0F062 | PID 0x04 relationship as table identity | PID 0x32 pressure-domain query input (cross-reference, conditional copy); lookup result is a divisor in PID 0x04 calculated-load output |

## Evidence sources reviewed

- `CONTROL/WO90302.md` — scope and acceptance.
- `CONTROL/WO90301.md` and `EVIDENCE/EL19A_V22_NAMED_AXIS_AUDIT_V1.md` — V22 structure and prior unresolved PID questions.
- `CONTROL/WO90228.md` — V30 target-side erratum and PID-04 join summary.
- `EVIDENCE/EL19A_WO90228_43_ROOT_RECONCILIATION_V30.md` and companion TSV — target-side VSS correction and `0x0F062`/ `0x1033C` join.
- `EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md` and companion TSV — `0x0F062` query/result and conditional PID-0x32 cross-reference boundary.
- `EVIDENCE/EL19A_WO90194_TRACE_V1.md` — instruction-level trace of `sub_75BF8`, including use of `FFFF2998`, calculation, and result store.
- `EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md` — PID-0x04 response byte `FFFF341C` and mapping.
- `INDEX/obd_mode01_pid_map.tsv` — PID-0x04 response mapping and scaling.

## Acceptance

- [x] Target path reviewed for both objects.
- [x] PID identity separated from donor names and from incidental gate bits.
- [x] 0x0E800 PID-0x43 resolver attribution corrected to PID 0x0D VSS.
- [x] 0x0F062 PID-0x32 input association distinguished from PID-0x04 downstream computation.
- [x] No physical-unit or conversion claim promoted without target arithmetic.
- [x] Unresolved source/copy and scale boundaries retained explicitly.
- [x] No XML, ROM, LST, A2L, scanner, or unrelated work-order edits.

**Result:** WO90302 bounded objective satisfied. V22 remains unchanged.
