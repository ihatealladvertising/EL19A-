# EL19A 0x110DA — Target-Side Role Trace V1

**Status:** Runtime role established as a conditional threshold lookup; input-state producers and downstream consumers remain open.  
**Disposition:** RECORD_ONLY. No target units, conversions, symbol titles or XML semantics promoted.

## Pinned vectors

Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

- Axis `0x0FC40`: 8 UWORD big-endian knots `[50,55,60,65,70,75,80,90]`; bytes `00320037003c00410046004b0050005a`; SHA-256 `b02a86a5872b9e82654b2bd80317494a9001c90939046d8354bc77cc73da9ea5`.
- Curve `0x110DA`: 8 UWORD big-endian values `[2212,2589,2949,3293,3561,3783,4014,4506]`; bytes `08a40a1d0b850cdd0de90ec70fae119a`; SHA-256 `8b3d321053eefdba63c843cf80a97a172c0555bc805283b437ee762db6405898`.

Both exact windows were independently re-read from the pinned ROM and match the vector catalogue.

## Query lineage

WO90034 proves callback #22 `loc_353EC` writes `U8[FFFF84BE]` at PC `0x03544E`. The current-input branch sources `FFFF84C1`, the AN27/channel 0x1B NTC curve `0xF406` path; a hold branch restores the preceding callback-cycle value from `FFFF84C5`; and when `FFFF9BC0.bit0` is clear, the callback selects alternate input `FFFF9B20+0`. The alternate bank's upstream physical source remains unresolved.

WO65056 documents raw-minus-50°C scaling for the current AN27/F406 source path. **Only while that path is selected**, raw query knots 50..90 conditionally correspond to 0..40°C. The alternate source and hold-state do not prove that `FFFF84BE` is unconditionally a temperature value.

## Interpolation mechanics

`sub_22F54` passes the UWORD query to the axis search helper `sub_2340C`, starting from byte offset `0x0E` (the final knot of the eight-point axis). The helper searches backward through the big-endian UWORD axis. For an in-range interval it computes a Q16 fraction with `sub_23700`:

`fraction = floor((query - lower_axis) * 65536 / (upper_axis - lower_axis))`

`sub_23700` is a 32-step unsigned DIV1 quotient helper; it truncates. `sub_22F54` then loads the adjacent UWORD curve values and tail-calls `sub_231C8`. Since this target curve is ascending, the result is:

`lower_value + floor((upper_value - lower_value) * fraction / 65536)`

There is no rounding. Exact-knot hits and queries outside the axis endpoints return a zero fraction and hold the corresponding endpoint value.

| Query | UWORD result | Result × 64 |
|---:|---:|---:|
| 50 | 2212 | 141568 |
| 52 | 2362 | 151168 |
| 55 | 2589 | 165696 |
| 60 | 2949 | 188736 |
| 65 | 3293 | 210752 |
| 70 | 3561 | 227904 |
| 75 | 3783 | 242112 |
| 80 | 4014 | 256896 |
| 85 | 4260 | 272640 |
| 90 or above | 4506 | 288384 |

## Target-proven caller and comparison

`sub_90EA4` prepares the call to `sub_91510` at `0x09111C`. The query byte `FFFF84BE` is loaded at `0x091110` from record base `R10=FFFF84BB), offset +3, then passed in R4.

The independent comparator input is **U32[FFFF976C]**:
- `sub_90EA4` constructs pointer `FFFF976C` at `0x09106A–0x091070` and passes it to `sub_915A4` as its stack argument +0xC.
- `sub_915A4` runs with GBR=`FFFF9728`. It loads `U32[FFFF9728]` at `0x0917D0` and writes it through the supplied pointer at `0x0917DA), so `FFFF976C` receives a copy of `U32[FFFF9728]`.
- The caller loads `U32[FFFF976C]` at `0x0910CE`, moves it to R13 at `0x0910D4`, and passes it through R6 at `0x091116). `sub_91510` copies R6 into R8 at `0x091524`.

Thus, when its guard conditions permit the lookup, `sub_91510` calls `sub_22F54` at `0x09154A` with curve `0x110DA`, axis `0x0FC40), and the zero-extended `FFFF84BE` query. It zero-extends the UWORD result and shifts left six bits at `0x09154E–0x091554`. At `0x091556` it performs `cmp/hs r2,r8`: **U32[FFFF976C] >= lookup(FFFF84BE) × 64**.

The curve is therefore a query-dependent threshold used in a conditional comparison. The lookup output is not the longword returned by the helper; the longword field emitted by `sub_91510` is the separate comparator value R8.

### Exact guards

The call-site stack bytes and register guards are now traced to their sources:

| Gate | Source and staging | Required state for the 0x110DA comparison |
|---|---|---|
| Stack arg +0 / mode | `U8[FFFF1CD1]` loaded at `0x09108C`, staged at caller SP+3 at `0x091096`, read by callee at `0x091522` | **equals 1** |
| Stack arg +4 / enable | low byte `U8[FFFF85DB]` of `UWORD[FFFF85DA]`, word loaded at `0x0910A0`, staged at SP+6 at `0x0910A8`, read at `0x09152C` | **equals 0** |
| R5 | `U32[FFFF97D0]`, loaded at `0x0911A` | nonzero |
| R7 | `U32[FFFF97C8]`, loaded at `0x0910F2` and moved to R7 at `0x0910F6` | nonzero |
| Local state | `U8[FFFF971C].bit7` tested at `0x091526–0x09152A` | clear |

The raw byte `U8[FFFF1992]` is an earlier input to `sub_915A4`; it is **not** the R7 gate at `sub_91510`, because R7 is overwritten by `U32[FFFF97C8]` before the `sub_91510` call.

The branch logic matters: a nonzero stack arg +4 branches to a path that clears local flag bytes +6/+7 and skips the table. If R5 or R7 is zero, the routine skips the comparison. If stack arg +0 is not 1, it skips the lookup but still sets local status +8 and copies the comparator operand. If bit7 in `FFFF971C` is set, it takes the state-setting path and also skips the lookup. Only the combined required states in the table above reach the `0x110DA` lookup.

When the comparison executes:
- If `U32[FFFF976C] >= threshold`, local byte `FFFF9716` (+6) is set to 1.
- Otherwise local byte `FFFF9717` (+7) is set to 1.
- Local byte `FFFF9718` (+8) is set to 1.
- Local longword `FFFF9710` (+0) receives R8, the comparator operand.

For paths that skip the comparison, +6/+7/+8/+0 are not all refreshed in the same way: the arg+4-nonzero branch clears +6/+7; the arg+0-not-1 branch sets +8 and +0; other early guard branches preserve prior values. The routine then copies the local fields through the output pointers regardless. `sub_91A4A` initializes the local +0/+6/+7/+8 fields to zero during its reset path.

## Output pointers and first caller consumers

The caller supplies these pointers to `sub_91510`:

| Pointer argument | Destination | Callee field |
|---|---|---|
| +8 | `FFFF97C2` (GBR+0xAE) | local byte +6, `FFFF9716` |
| +0xC | `FFFF97C3` (GBR+0xAF) | local byte +7, `FFFF9717` |
| +0x10 | `FFFF9768` (GBR+0x54) | local longword +0, `FFFF9710` |
| +0x14 | `FFFF97C4` (GBR+0xB0) | local byte +8, `FFFF9718` |

All four are consumed immediately after the call:
- `0x091120–0x091122`: read `FFFF97C2`, copy to `FFFF97A4`.
- `0x091124–0x091126`: read `FFFF97C3`, copy to `FFFF97AD`.
- `0x091128–0x09112A`: read `FFFF9768`, copy to `FFFF33A8` (`R8=FFFF3370`, offset +0x38).
- `0x09112C–0x091130`: read `FFFF97C4`, copy to `FFFF97AE`.

These are the proven first consumers. The subsequent independent consumers of the copied flags/state fields remain open.

## Separate 0x10A74 lookup branch

The later `0x10A74/0x0FB32` lookup is not a simple complement to the R7 gate at `sub_91510`. After that call, `sub_90EA4` recomputes R7 from other state:
- It tests `U32[FFFF97D0]` at `0x09114E–0x091152`; if zero, it also tests the query byte R6 at `0x091154–0x091158`.
- It tests `U8[FFFF974C]` at `0x09115A–0x09115E`.
- Depending on those branches it either loads `U32[FFFF9724]` into R7 at `0x0911B8), or computes `U32[FFFF9720] + UWORD[FFFF9738]` at `0x091160–0x091178` (using `0xFFFFFFFF` on wrap).
- At `0x0911BC`, zero R7 selects the separate `0x10A74/0x0FB32` lookup using the same query; nonzero skips it. That result is multiplied by 255 and stored at `GBR+0x40`.

Do not transfer semantics between `0x110DA/0x0FC40` and `0x10A74/0x0FB32` merely because they share the query.

## Remaining boundaries

1. `U32[FFFF9728]` is the source of comparator value `U32[FFFF976C]`. The reset routine `sub_91A4A` initializes `FFFF9728` to zero at `0x091A8E`; no other direct store to this exact address was found in the pinned listing. Dynamic/aliased updates remain unproven.
2. The upstream producers of state gate fields `U32[FFFF97C8]` and `U32[FFFF97D0]` are not yet identified.
3. The later consumers of `FFFF97A4`, `FFFF97AD`, `FFFF97AE`, and `FFFF33A8` remain outside the current bounded trace.
4. Alternate input `FFFF9B20+0` still lacks an upstream producer/physical interpretation.
5. The table output's engineering unit/domain remains unknown. The only temperature mapping established is conditional on the active AN27/F406 query source. No M4R donor semantics or RomRaider XML changes.


## 2026-12-04 — comparator state read/copy/self-echo reconciliation

The complete tail of `sub_915A4` clarifies that the comparator value is not generated by the same function:
- At `0x0917B8` (function body tail), GBR still equals `FFFF9728`.
- `0x0917D0`: `mov.l @(0,gbr),r0` reads `U32[FFFF9728]`.
- `0x0917D2`: the loaded value is copied to R6.
- `0x0917D6`: load the caller-supplied pointer from stack arg +0xC; this pointer is `FFFF976C`.
- `0x0917DA`: `mov.l r6,@r2` writes the loaded word to `U32[FFFF976C]`.
- `0x0917EA`: `mov.l r0,@(0,gbr)` writes the unchanged loaded value back to `U32[FFFF9728]`.

Therefore, the sub_915A4 tail is a read → caller-output copy → same-value writeback. Its store at 0x0917EA is **not** an independent producer/update of FFFF9728.

The one proven reset write is `sub_91A4A` at `0x091A8E`, which writes zero to `FFFF9728`. The only literal GBR-base setup for `FFFF9728` found is `sub_915A4` at `0x0915B6–0x0915B8`, and the only callsite found is `0x0910CA`. No other direct store to that exact RAM word is found in the pinned LST. A computed/aliased write from outside this direct-base/reference coverage is not excluded, so runtime constancy at zero is **not** claimed.

This narrows the unresolved source to a producer outside the known sub_915A4/sub_91A4A path (or a dynamic/aliased write not represented by an exact address). The table comparison contract remains: `U32[FFFF976C] >= threshold`, where FFFF976C is a copy of the FFFF9728 state word.


## 2026-12-04 — mode/enable source-field producer pass

### Mode byte FFFF1CD1

The mode byte read by `sub_91510` at its caller-stack argument +0 is copied from a preceding state structure, not written by a dedicated literal store at the observed load site.

In `sub_20DCE` (called from `INT_TRAPA62`), after the 122-entry callback loop:
- `0x021224` loads copy length `0x6A` into R0.
- `0x02122A` loads destination `FFFF1CA8` into R1.
- `0x021232` loads source `FFFF1D12` into R2.
- `0x021234` calls R11, which was initialized to `sub_2245C` at `0x020E18`; no intervening R11 replacement occurs.
- The helper's established contract is source R2 to destination R1, count R0.

Therefore the whole structure range `FFFF1D12..FFFF1D7B` is copied to `FFFF1CA8..FFFF1D11`. At matching offset +0x29:
**`U8[FFFF1CD1] = U8[FFFF1D3B]`** after that dispatcher pass.

Static exact-field reference coverage for `FFFF1D3B` finds loads at `0x044E94`, `0x05B21E`, and `0x059F50`; no direct byte store to that exact field is present. The byte is used as an arithmetic/state input in:
- `sub_44E74` (GBR=`FFFF1D12`), with adjacent fields `FFFF1D13` and `FFFF1D1A), contributing to a bounded computed byte written to `FFFF1E6E+5);
- `sub_5B1F4` (GBR=`FFFF1D12`), as the minuend against `FFFF1D4C`, then clamped and used in a table/interpolation path.

This shows the source byte is active state used in downstream calculations, but does **not** establish its upstream producer or physical domain. The mode gate inherits this byte through the post-callback structure copy; no semantic name is assigned.

### Enable word FFFF85DA

The gate is the low byte `U8[FFFF85DB]` of `UWORD[FFFF85DA]`. Confirmed readers:
- `0x034AB6` and `0x034B2E` access `GBR+0xA6` with GBR=`FFFF8534`, then compare the word to `0x18`.
- `0x035120`, `0x035156`, and `0x035186` access `GBR+0x16` with GBR=`FFFF85C4`; these feed separate threshold/flag calculations in `sub_35100).

A direct-store audit of every `mov.w r0,@(h'16,gbr)` and `mov.w r0,@(h'A6,gbr)` site in the pinned LST found **no store while GBR is FFFF85C4 or FFFF8534**. The enumerated stores run with other bases (including FFFF8000, FFFF1798, FFFF8E54, FFFF2D2C, FFFFB4A8, FFFF9350, FFFF3B88, FFFFA058, FFFFB2C4, FFFF2F00 and FFFF8B64). Thus none is a direct producer of FFFF85DA. No exact-address literal write was found either. Computed/aliased writes or initialization/copy paths remain outside this direct-store result.

### Gate fields U32[FFFF97C8] and U32[FFFF97D0]

The comparison/selector gates are read at `0x0910F2` and `0x09111A` with GBR=`FFFF9714` (+0xB4/+0xBC). A search of all direct `mov.l rN,@(h'B4,gbr)` and `mov.l rN,@(h'BC,gbr)` stores shows no store with GBR=`FFFF9714`. Same-offset stores elsewhere belong to unrelated bases (FFFF897C, FFFF8B64, FFFF8D5C, FFFF8E54, FFFF9728, FFFF2150). The values remain external state inputs to `sub_90EA4`; no fixed/default value or runtime meaning is inferred.

## Current bounded conclusion

The stack gate sources are better traced:
- mode arg +0 = copied byte `FFFF1D3B -> FFFF1CD1`, must equal 1;
- enable arg +4 = low byte `FFFF85DB`, must equal zero;
- selector = `U32[FFFF97C8]`, must be nonzero;
- comparator-state availability guard = `U32[FFFF97D0]`, must be nonzero;
- local bit7 at `FFFF971C` must be clear.

The update/copy source for FFFF1D3B, the configuration/update source of FFFF85DA, and producers of FFFF97C8/FFFF97D0 remain the explicit terminal state-input boundaries. The 0x110DA curve's target runtime role remains a conditional threshold comparison; its physical output unit remains unassigned.


## 2026-12-04 — FFFF97D0 gate producer resolved

The caller's nonzero availability gate `U32[FFFF97D0]` is **not** an uninitialized external field. `sub_90EA4` builds an output pointer to `FFFF97D0` at PCs `0x090FA6–0x090FB0), passes it as the third output pointer to `sub_91802) at `0x090FDC), and that routine stores its computed R2 result through the pointer at `0x091A18).

The status is explicitly boolean in the handler:
- R2 is initialized to zero at `0x0919CC`.
- The only instruction that sets R2 to one is `0x091A0C`.
- The result is stored via the third output pointer at `0x091A18); the callee obtains this pointer from caller stack +0x28 at `0x091A14).

Inputs to the composite predicate include:
- R4 = query byte `U8[FFFF84BE]);
- R5 = current companion byte `U8[FFFF84C1]);
- R6 = auxiliary byte `U8[FFFF852A]);
- R7 = `UWORD[FFFF1CD8]), loaded in the call delay slot at `0x090FDE);
- stack bytes prepared from `U8[FFFF974D]`, `U8[FFFF9798]`, `U8[FFFF9797]`, `U8[FFFF9796]`, `U8[FFFF9799]` and `U8[FFFF979A]);
- internal state/threshold checks against `U8[FFFF86BD..FFFF86C0]` or `U8[FFFF897E..FFFF897F]), plus status bytes/words including `FFFF974F), `FFFF9751` and `FFFF8424`.

One branch chooses the calibration-threshold path when the second stack byte (caller arg+4 from `FFFF9798`) is nonzero; otherwise it takes the `0x897E/0x897F` threshold path. The routine also checks current temperature/query and multiple state bytes before the final one is emitted. This is safely described as a composite availability/eligibility flag; its wider application-specific meaning is not established by the current evidence.

### Separate selector FFFF97C8

A whole-listing scan of direct `mov.l rN,@(h'A0,gbr)` stores found these code sites: `0x035A4E`, `0x0566FE`, `0x06191E`, `0x091248) and `0x0BCEEA`. Resolving the active GBR base at each shows none writes `FFFF97C8`:
- `sub_3A4E0` uses GBR=`FFFF870C` → effective destination `FFFF87AC`;
- `sub_55518` uses GBR=`FFFF8A34` → `FFFF8AD4`;
- the `sub_56B3C` handler uses GBR=`FFFF8B64` → `FFFF8C04`;
- `sub_5FA70` uses GBR=`FFFF8E54` → `FFFF8EF4`;
- `sub_90EA4` uses GBR=`FFFF9714` → `FFFF97B4`;
- `sub_BCDEE` uses GBR=`FFFF2D0C` → `FFFF2DAC`.

Thus none is a direct same-address writer for `FFFF97C8`; the read by `sub_90EA4` at `0x0910F2` remains the only direct exact-address code use identified so far. Computed pointer and block-copy writes remain possible, so the selector producer is still open.

**Updated conclusion:** the R5/nonzero gate is generated by a real target-side predicate and now has a proven writer/dataflow. The R7 selector `FFFF97C8` and comparator state source `FFFF9728` remain the more important unresolved state inputs. No target unit, XML or table interpretation is promoted.


## 2026-12-04 — indirect writer for the FFFF97D0 caller gate

The R5 gate in `sub_90EA4` is produced by `sub_91802`, not left as an external state input:
- The caller computes the third output pointer as `GBR+0xBC = FFFF97D0` at `0x090FA6–0x090FB0), places it in outgoing stack slot +0x28 and calls `sub_91802` at `0x090FDC).
- `sub_91802` loads that pointer from its incoming stack slot +0x50 at `0x091A14) and writes R2 to it at `0x091A18).
- R2 defaults to zero at `0x0919CC` and is set to one at `0x091A0C) only after the routine's composite range/state predicate succeeds. Therefore the later nonzero test at `0x09111A` is a real predicate result, not an unexplained RAM gate.

The predicate inputs include:
- R4 = query `U8[FFFF84BE]);
- R5 = current companion/NTC byte `U8[FFFF84C1]);
- R6 = auxiliary byte `U8[FFFF852A]);
- R7 = `UWORD[FFFF1CD8]), loaded by the call delay slot at `0x090FDE);
- caller stack bytes at offsets +0/+4/+8/+C/+10/+14 from `FFFF974D`, `FFFF9798`, `FFFF9797`, `FFFF9796`, `FFFF9799`, `FFFF979A);
- state bytes/thresholds `FFFF974F`, `FFFF9751`, `FFFF8424`, `FFFF86BD..FFFF86C0`, and `FFFF897E..FFFF897F).

The second stack byte (`FFFF9798`, caller arg+4) selects the threshold source: nonzero uses the `FFFF86BD..C0` thresholds; zero uses `FFFF897E..897F`. Other flags and intermediate checks also participate. The defensible name for the result is a **composite 0/1 availability/eligibility predicate for the 0x110DA caller**. Its broader ECU function is not proven.

### Final FFFF97C8 exact-store audit

A scan of the six direct longword stores using offset `0xA0` from GBR resolves all of them to unrelated absolute destinations:
- `0x035A4E`, `sub_3A4E0`, GBR=`FFFF870C` → `FFFF87AC`;
- `0x055A4E`, `sub_55518`, GBR=`FFFF8A34` → `FFFF8AD4`;
- `0x0566FE`, `sub_5667C`, GBR=`FFFF8A88` → `FFFF8B28`;
- `0x06191E`, `sub_5FA70`, GBR=`FFFF8E54` → `FFFF8EF4`;
- `0x091248`, `sub_90EA4`, GBR=`FFFF9714` → `FFFF97B4`;
- `0x0BCEEA`, `sub_BCDEE`, GBR=`FFFF2D0C` → `FFFF2DAC`.

None writes `FFFF97C8`. The direct read at `0x0910F2` remains the only exact-address code reference found for that selector in the pinned listing. Computed-pointer and block-copy writes remain possible, so its producer stays open.


## 2026-12-04 — threshold comparison mapped into the ECU status bitfield

The outputs of `sub_91510` have a proven first semantic consumer inside `sub_90EA4`:

- `sub_91510` at `0x091556` performs `cmp/hs r2,r8`, where R8 is `U32[FFFF976C]` and R2 is `UWORD(lookup(FFFF84BE))*64`.
- If R8 is greater than or equal to the threshold, the branch falls through to `0x09155E` and sets local flag +6 to 1. The caller copies that flag to `FFFF97A4`.
- If R8 is below the threshold, the branch at `0x091558` reaches `0x091560` and sets local flag +7 to 1. The caller copies that flag to `FFFF97AD`.

In the common tail of `sub_90EA4`:
- `0x091452` reads `U8[FFFF97A4]`. At `0x09145A/0x09145C`, it clears or sets bit `0x04` of the existing status byte; `0x09145E` writes the result through R11=`FFFF9A16`.
- `0x09148E` reads `U8[FFFF97AD]`. At `0x091496/0x091498`, it clears or sets bit `0x02`; `0x09149A` writes the updated status byte to `FFFF9A16`.

Thus the proven state mapping is:
- **`FFFF9A16.bit2` (mask `0x04`) = comparison true / comparator value at or above the scaled 0x110DA threshold**, when that comparison branch executes.
- **`FFFF9A16.bit1` (mask `0x02`) = comparison false / comparator value below the threshold**, when the branch executes.

The routine also routes local status +8 / caller output `FFFF97AE` into bit `0x10` of `FFFF360D` at `0x09149E–0x0914B4`. The comparator echo longword is separately copied from `FFFF9768` to `FFFF33A8` at `0x091128–0x09112A`.

### Status-record handling beyond the first consumer

- The two-byte state `FFFF9A16..FFFF9A17` is copied to `FFFF9A14..FFFF9A15` at `0x0210D8–0x0210E2`. This is a byte-for-byte status snapshot; no physical label is established.
- `sub_91AD0` reads and modifies `FFFF9A16` through `FFFF9A14+2` and `FFFF9A14` directly. It applies `AND #0xF9` to each byte, clearing bits `0x02` and `0x04`, then `AND #0x3F`, clearing bits `0x40` and `0x80`. This is direct evidence that the threshold outcome bits are reset/cleared in both the live and copied status bytes; it does not provide an application-specific name for them.
- The later `sub_70C4C` call sequence invokes `sub_90EA4`, then reads the whole `FFFF9A16` byte at `0x070C5A` and adjusts bit `0x01` while preserving the other bits.
- Other exact consumers of the copied byte `FFFF9A14` test bit `0x01` at `0x075E60` and bit `0x08` at `0x08B184`. These do not independently reinterpret threshold bits `0x02/0x04`.

This establishes a real ECU status-bit output from the lookup. It does **not** prove what vehicle-level feature or physical quantity those two bits name. The downstream semantic boundary is the status bitfield and its clearing/snapshot lifecycle; no label is imported from M4R or guessed from the query source.
