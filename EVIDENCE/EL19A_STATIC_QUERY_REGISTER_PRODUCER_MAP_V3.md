# EL19A Static Query-Register Producer Map — V3 Addendum (`FFFF85D1` / `FFFF85A9`)

**Disposition:** RECORD_ONLY; additive static SH-2 provenance closure for the `FFFF85D1 -> FFFF85A9` branch. No live logging, ROM, LST, A2L, XML, calibration, scanner, or tooling changes.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Parent evidence:** `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V1.md`, `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V2.md`, `EL19A_WO90258_V21_SWEEP_QUERY_REGISTER_RESOLUTION_V1.md`.

## 1. Finding

The upstream writer chain for `U8[FFFF85D1]` is now statically resolved through the callback dispatcher, `sub_3470C`, and `sub_346E0`:

```text
U32[FFFF14E0] --current/previous delta--> U32[FFFF85E4]
  --(FFFF99E9.bit3 clear: unsigned divide by 0x02DC6C00; else zero)--> U16[FFFF8596]
  --sub_3470C: >>3--> U16[FFFF85CE]
  --sub_346E0: >>4, saturated to 0xFF--> U8[FFFF85D1]
  --sub_20DCE 40-byte copy FFFF85C4 -> FFFF859C--> U8[FFFF85A9]
```

Thus, after the 40-byte snapshot refresh:

`U8[FFFF85A9] = min(U16[FFFF8596] >> 7, 0xFF)`.

This resolves the previously open upstream writer for `FFFF85D1`. It does **not** assign a physical unit or sensor identity to the value. No global exclusion of alternate writers is claimed.

## 2. Callback-dispatch reachability

`sub_209A6` is the callback dispatcher annotated in the pinned listing as called by `INT_ATU31_IMI3A`.

- At `0x20BC8`, it tests `FFFF8641.bit3` (`tst #8,r0`). The following `bt loc_20C38` is taken when the bit is clear; when the bit is set, execution continues into the six-entry callback group.
- At `0x20BDA`, it loads the callback-table base `0x21858`; `R14=6` sets the loop count.
- At `0x20BDE..0x20BEA`, the dispatcher indexes the table in four-byte steps and calls each entry.
- Table entry `0x2185C` (index 1) contains `loc_3470C`.

This proves a bounded interrupt-callback route to `sub_3470C`, conditional on the dispatch state. It does not establish an absolute execution cadence or runtime occurrence.

## 3. `sub_3470C`: producer of `FFFF85CE`

At entry, `sub_3470C` saves registers and establishes `GBR=FFFF8594` (`0x34716..0x34718`).

1. `0x3471A` reads `U16[FFFF8596]`.
2. `0x3471E` zero-extends the word to `R2`.
3. `0x34722` and `0x34724` shift right by two and then one bit (`>>3`).
4. `0x34726` zero-extends the result into `R13`; `0x3472A` copies it to `R0`.
5. `0x3472C` writes `R0` as a UWORD to `GBR + (dword_85CC + 2 - 0x8594)`. Since `dword_85CC + 2 = 0x85CE`, with `GBR=FFFF8594` the effective address is `FFFF85CE`.

Therefore:

`U16[FFFF85CE] = U16[FFFF8596] >> 3`.

The function later calls `sub_34680` and `sub_346E0`; those helpers consume the freshly established `FFFF85CE` field.

## 4. `sub_346E0`: writer of `FFFF85D1`

`sub_346E0` is called from `sub_3470C` at `0x3477C` (delay-slot `nop` at `0x3477E`). The helper body is:

- `0x346E0`: loads base `FFFF85C4` into `R5`.
- `0x346E6`: reads `U16[FFFF85C4+0x0A] = U16[FFFF85CE]`.
- `0x346E8..0x346EC`: zero-extends and shifts the word right four bits.
- `0x346EE`: compares the shifted value with `0xFF` using unsigned `cmp/hi`.
- `0x346F0`: `bf loc_346F4`; when the shifted value is not greater than `0xFF`, that path keeps it. When it is greater, the fall-through `0x346F2` sets `R6=0xFF`.
- `0x346F4`: copies `R6` to `R0`.
- `0x346F6`: `rts`; the delay-slot instruction `0x346F8` executes before return and stores the byte to `@(0x0D,R5)`.

The store EA is `FFFF85C4+0x0D = FFFF85D1`, width UBYTE. Therefore:

`U8[FFFF85D1] = min(U16[FFFF85CE] >> 4, 0xFF)`.

Combining with §3 gives:

`U8[FFFF85D1] = min(U16[FFFF8596] >> 7, 0xFF)`.

The `sub_346E0` callsite found in the pinned listing is `0x3477C` inside `sub_3470C`. This is a bounded callsite result, not a claim that every possible indirect writer to the RAM byte has been excluded.

## 5. Snapshot mapping to `FFFF85A9`; separate `FFFF85AE` path retained

In `sub_20DCE`, the 40-byte copy is invoked at `0x20F08` through `sub_21FFC`:

- Source base: `R2=FFFF85C4` (set at `0x20F06`).
- Destination base: `R1=FFFF859C` (set at `0x20EFA`).
- Length: `R0=0x28` (delay slot `0x20F0A`).

For this byte-preserving copy:

- Source offset `+0x0D`: `FFFF85D1 -> FFFF85A9`.
- Source offset `+0x12`: `FFFF85D6 -> FFFF85AE` (word field, two-byte copy).

The `FFFF85AE` lineage remains distinct: `sub_344A4` reads `U16[FFFF8596]`, shifts it right six bits (`0x344AC..0x344B0`), and writes U16[`FFFF85D6`] in the RTS delay slot at `0x344B4`; the 40-byte copy then mirrors it to U16[`FFFF85AE`].

Thus `FFFF85A9` and `FFFF85AE` derive from the same upstream U16[`FFFF8596`] state but use different source fields, widths and transforms:

| Destination | Source-bank field | Width | Transform from `U16[FFFF8596]` |
|---|---|---:|---|
| `FFFF85A9` | `FFFF85D1` | UBYTE | `min(value >> 7, 0xFF)` |
| `FFFF85AE` | `FFFF85D6` | UWORD | `value >> 6` |

Do not describe `FFFF85A9` as a mirror of the timer-derived `FFFF85D6` field.

## 6. Upstream `FFFF8596` / A2L boundary

`sub_34476` is called from the surrounding routine at `0x34466`.

- `0x3447C` tests `FFFF99E9.bit3`.
- `0x3447E` is `bf loc_3449A`; SH-2 `bf` is taken when T=0, i.e. when the tested bit is set.
- If `FFFF99E9.bit3` is set, `0x3449A` sets `R2=0`, and the RTS delay-slot store at `0x344A2` writes `U16[FFFF8596]=0`.
- If the bit is clear, `0x34488` calls `sub_21BE4` with `U32[FFFF85E4]` loaded in the delay slot and `R1=0x02DC6C00`; `sub_21BE4` is the SH-2 unsigned divide helper. The caller caps the returned value to `0xFFFF` and stores it to U16[`FFFF8596`] at `0x344A2`.

The upstream timer-capture value `U32[FFFF85E4]` is produced in `sub_257AC` from the current and previous longword reads at `FFFF14E0` / `FFFF8650`, with the documented validity gates and delta transform in V1. Preserve the A2L/code access discrepancy: A2L measurement `vKMRCNT4` describes `FFFF14E0` as UWORD (“A low rotation stage counter”), while the target routine reads a longword at that effective address. Neither the A2L description nor the resulting integer arithmetic establishes the physical unit.

The other A2L context boundaries also remain unchanged:

- `vTE2INV_1`: `FFFF1860`, A2L ULONG, description “tmp”; the traced target consumer reads it as UWORD.
- `fVTFBONE` / `vVTFBONEf`: names the base `FFFF1054` as an F/B control permission flag; target accesses use heterogeneous offsets and widths, so the region is not a uniform byte array.

## 7. Disposition and limits

- **Resolved:** `FFFF85D1` writer in `sub_346E0`, exact write PC `0x346F8` (RTS delay slot), called at `0x3477C` by `sub_3470C`.
- **Resolved:** `FFFF85CE` source writer at `0x3472C`, value `U16[FFFF8596] >> 3`.
- **Resolved:** callback-table entry `0x2185C` reaches `loc_3470C` from `sub_209A6` under its bit-gated dispatch.
- **Resolved:** 40-byte snapshot alias `FFFF85D1 -> FFFF85A9` at `sub_20DCE`/`sub_21FFC` call `0x20F08`.
- **Retained distinction:** `FFFF85D6 -> FFFF85AE` uses a separate UWORD right-shift-six transform.
- **Unresolved:** physical units and sensor/control identity of the timer-derived values; runtime cadence/branch occurrence; exclusion of every possible alternate writer to `FFFF85D1`.
- No live log is required for this static producer chain. No ROM/LST/A2L/XML, calibration baseline, scanner, tool, or Finding was changed.