# EL19A FFFF1914 / FFFF1FBA / FFFF34A8 — source and lifecycle reconciliation V1

**Date:** 2026-12-29
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N / 1 MiB / big-endian
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
**Pinned annotated LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
**Disposition:** RECORD_ONLY — three source/lifecycle questions advanced; no engineering units assigned.

## 1. Summary

| RAM object | Newly established interpretation | Remaining gap |
|---|---|---|
| `U16[FFFF1914]` | Event-managed UWORD payload consumed by the P1715 callback's threshold calculation; event-specific handlers can set it to `0xFFFF` as a sentinel. | Upstream population/creation of the event-buffer bytes and the semantic meaning of the payload word. |
| `U8[FFFF1FBA]` | Transient state/age byte: callback sets it to `0x64`; a periodic maintenance sweep decrements nonzero bytes in the containing bank until zero. | Exact re-arm frequency of the sweep counter and full state semantics. |
| `S32[FFFF34A8]` | Signed 32-bit persistent state updated by a saturating Q16 weighted blend of a target in `FFFF2150+0xAC8` and its previous value. | The target-state producer is skipped by a ROM gate on pinned f501; source/initialization of `FFFF2150+0xAC8` remains unresolved. |

These conclusions supersede any earlier shorthand that treated `FFFF1914` as a direct sensor reading, `FFFF1FBA` as a one-way latch, or `FFFF34A8` as a raw converted sensor channel.

## 2. FFFF1914 — event-record payload, not a proven sensor value

`FFFF1914` is addressed as `U16[FFFF1860+0xB4]` in the relevant event handlers and callback. The single routine `callback_process_records_dispatch_30` (`0xB01F4`, internal dispatch through `0xB0200..0xB054C`) performs two sequential event-dispatch phases. These are two phases within one dispatcher, not separate dispatch routines.

### 2.1 First phase: payload extraction

The first phase selects event-specific handlers from the event code in the record. Two handlers populate `FFFF1914` as one member of a three-UWORD payload group:

| Event | Handler | Source buffer / word offsets | Writes |
|---|---|---|---|
| `0x4A80` | `sub_B0F3E` (`0xB041E`) | `U8[FFFF2F00+0x19D .. +0x1A2]` | `+0/+1 → FFFF1914`; `+2/+3 → FFFF8562`; `+4/+5 → FFFF8570`. |
| `0x2EC0` | `sub_B199A` (`0xB03A8`) | `U8[FFFF2EE4+0x1C3 .. +0x1C8]` | `+0/+1 → FFFF8570`; `+2/+3 → FFFF8562`; `+4/+5 → FFFF1914`. |

`sub_B0F3E` requires `ROM[0x8CD3].bit7=1` and `ROM[0x87C8].bit7=0`; both gates pass on pinned f501 (`0x8CD3=0x80`, `0x87C8=0x00`). `sub_B199A` requires `ROM[0x8CD3].bit7=1`, which also passes. The event bytes are read directly from RAM buffers and assembled big-endian into UWORDs.

The event-buffer source records themselves have not yet been traced back to their population mechanism. Thus the evidence establishes the immediate producer as an event-record payload extraction, but does not establish whether the payload originated in a diagnostic packet, an internal event producer, or another subsystem. Do not assign `FFFF1914` sensor or engineering units on this evidence.

Other first-phase routing is distinct: event `0x4A60` selects `sub_B0E6C`, not either of the two `FFFF1914` payload writers.

### 2.2 Second phase: conditional sentinel/reset handlers

After the first phase, the same dispatcher performs a second switch over the event code. The exact mapping relevant to these fields is:

| Event | Second-phase handler | Behavior affecting `FFFF1914` / source words | Pinned-target status |
|---|---|---|---|
| `0x4A80` | `sub_B38B2` (`0xB0528`) | Writes `0xFFFF` to `U16[FFFF1914]`; writes zero to `FFFF8562` and `FFFF8570`. | ROM gates pass (`8CD3.bit7=1`, `87C8.bit7=0`); additionally requires `U8[FFFF3616+6].bit2=0`. |
| `0x4A60` | `sub_B3864` (`0xB0532`) | Contains zero writes to `FFFF8562` and `FFFF8570`, but no `FFFF1914` sentinel write. | Blocked on f501 because it requires `ROM[0x87C8].bit7=1`, while the target byte is `0x00`. |
| `0x2E80` | `sub_B3A0E` (`0xB0514`) | Writes `0xFFFF` to `FFFF1914` and zero to `FFFF8562` / `FFFF8570`. | Requires `U8[FFFF3616+6].bit2=0`. |
| `0x2EC0` | `sub_B3A74` (`0xB050A`) | Writes zero to `FFFF8562` / `FFFF8570` and writes `0xFFFF` to `FFFF1914` in the RTS delay slot. | Requires `U8[FFFF3616+6].bit2=0`. |

The `0x4A80` helper `sub_B38B2` uses opcode bytes `E2 00` (`mov #0,r2`) for the source-word clears. The symbol alias `IVECT1` in the annotation is not the encoded immediate value. This is why the previously reported `0x8000` seed was incorrect.

### 2.3 Consequence for the P1715 calculation

The P1715 callback uses `U16[FFFF1914]` as an arithmetic-helper input: it passes constant `0x19` and the UWORD to `sub_21AC0`, then rate-limits the resulting value into `FFFF1584/FFFF1586`. The callback's later lower-threshold formula therefore depends on an event-managed input/state value, not a proven sensor conversion.

**Confidence:** high for the event-buffer loads/stores, event mappings, ROM gate polarity and `0xFFFF` sentinel writes; low/unassigned for the semantic identity and upstream origin of the payload bytes.

## 3. FFFF1FBA — transient callback state with periodic decay

`FFFF1FBA` is byte offset `+0x20` in the bank based at `FFFF1F9A`.

### 3.1 Callback setter

In callback slot 12 / `sub_862D4`, code at `0x86384..0x863AC` compares:

- `U8[FFFF1DD5].bit4`, and
- `U8[FFFF1E44+4].bit6`.

If the two Boolean predicates disagree, it stores `0x64` (100 decimal) to `U8[FFFF1F9A+0x20] = U8[FFFF1FBA]` at `0x863AC`. The callback immediately reads and tests `FFFF1FBA` at `0x863B2/0x863B4` to select the appropriate lower-threshold branch.

### 3.2 Maintenance sweep

`INT_ATU31_IMI3A` begins at `0x2040C`. It loads the maintenance-bank pointer `r11=FFFFB61C`. At `0x20584..0x2058C`, it increments `U32[FFFFB61C]`, compares the incremented value with 10, and enters the sweep at `loc_20592` only when the value equals 10.

The sweep uses:

- base `r5 = FFFF1F9A`;
- length `r4 = 0x010A`;
- end `FFFF1F9A + 0x010A = FFFF20A4`;
- one-byte iteration from the base up to, but not including, the end.

For each byte, it tests for zero; if nonzero, it subtracts one, zero-extends, and stores the result (`0x205A0..0x205B6`). Because `FFFF1FBA` lies at offset `+0x20`, it is part of this sweep. A value set to `0x64` therefore ages down by one per sweep until it reaches zero.

The observed counter comparison is an equality test against 10. The complete re-arm/reset lifecycle of `U32[FFFFB61C]` is not closed here, so the sweep's wall-clock period or a guaranteed recurring 'every ten ISR calls' schedule is not claimed. The decay mechanism itself is proven.

**Disposition:** `FFFF1FBA` is a transient state/age byte, not a one-way latch. Its set condition and decrement-to-zero maintenance path are established; full higher-level meaning and precise timing remain open.

## 4. FFFF34A8 — signed Q16 state filter and target-domain boundary

`sub_BF094` establishes `GBR=FFFF3628` and calls `sub_BF13C` at `0xBF09C`. `sub_BF13C` contains both a target-state candidate producer and the persistent-state filter.

### 4.1 Candidate target-state producer is disabled on pinned f501

At `0xBF14C..0xBF152`, the routine reads `ROM[0x8399]` and tests bit 3. The pinned target byte is `0x3B`, whose bit 3 is set. The `bt loc_BF170` therefore bypasses the candidate calculation below it.

When that bit is clear (alternate configuration path), the code:

1. reads `U16[FFFF84D4+0x16] = U16[FFFF84EA]`;
2. clamps it to `0x4800` (18432);
3. multiplies the clamped UWORD by ROM longword `0x1C71C`;
4. stores the 32-bit product to `U32[FFFF2150+0xAC8]` at `0xBF16E`.

At the clamp maximum, `0x4800 × 0x1C71C = 0x7FFFE000`. This creates a large signed-domain fixed-point candidate, but no engineering unit is established for `FFFF84EA` or the result.

On pinned f501, this candidate producer is skipped. The current source/initialization path for `U32[FFFF2150+0xAC8]` is therefore still unresolved for this ROM. It is not valid to infer that the alternate-configuration formula supplies the live target on f501.

### 4.2 Persistent-state smoothing law

The code then reads `UWORD[0x9208] = 0xD405` (54277 decimal). Let:

- `T = S32[FFFF2150+0xAC8]` (candidate target state);
- `P = S32[FFFF34A8]` (previous persistent state);
- `q = 0xD405`.

The calls to `sub_23004` calculate signed products divided by 65536, and `sub_2304C` adds them with signed 32-bit saturation. The state update at `0xBF1C8` is therefore:

`FFFF34A8_new = sat32((T × (65536 − q) >> 16) + (P × q >> 16))`

with truncating fixed-point product steps as implemented by the helper. Numerically:

- previous-state retention: `q / 65536 = 82.8201%`;
- candidate-target contribution: `(65536 − q) / 65536 = 17.1799%`.

If `q=0`, the code takes the direct-copy branch and uses `T` without blending. There is also a one-count anti-stall correction when the blended result has reached the target but remains greater than the previous state. The helper performs sign handling for the signed DWord inputs; the sum saturates to `0x7FFFFFFF` / `0x80000000` on overflow.

This closes the direct writer and the smoothing arithmetic. It does **not** close the target-state producer on f501 because the `0x8399.bit3` gate suppresses that formula. The word is best described as a persistent signed internal control state with a ROM-weighted target filter, not as a raw sensor conversion.

### 4.3 Independent consumer and relationship to the QH0 family

`sub_C27A6` reads signed `D32[FFFF34A8]` at `0xC27C2`. Under its state gates, it compares that value against `U32[0x9980]`; if the signed comparison passes, it sets bit 7 in `U8[FFFF3502]`. This establishes an internal qualification/status consumer, not an actuator endpoint or physical unit.

`sub_36012` also reads `D32[FFFF34A8]`, clamps negative values to zero, shifts/scales the result, and derives `FFFF856C`, which is subsequently filtered into `FFFF857C`. The related `FFFF850C` path is paired with `FFFF84FE` in the previously documented `0x0C756/0x0C956` QH0/operating-torque query selection. This is a cross-path relationship only; it does not provide an engineering-unit conversion for `FFFF34A8`.

### 4.4 Writer false positives ruled out

Several apparent `+0x54` stores were checked against their actual base register and do not target `FFFF34A8`: `sub_513AC` uses GBR `FFFF897C`; `sub_5919A` uses GBR `FFFF8D5C`; and `sub_BF814` uses GBR `FFFF2150`. The confirmed direct store at `0xBF1C8` uses `r11=FFFF3454`, `r0=0x54`, so its destination is exactly `FFFF34A8`. This is a bounded false-positive reconciliation, not a global proof that no copy/indexed/alternate writer exists.

## 5. Corrections to prior event attribution

The first and second event switches are sequential phases of the same `callback_process_records_dispatch_30` routine. Correct mapping:

| Phase | Event | Handler |
|---|---|---|
| Payload extraction | `0x4A60` | `sub_B0E6C` — not an `FFFF1914` writer. |
| Payload extraction | `0x4A80` | `sub_B0F3E` — writes `FFFF1914`, `FFFF8562`, `FFFF8570` from `FFFF2F00+0x19D`. |
| Payload extraction | `0x2EC0` | `sub_B199A` — writes `FFFF1914`, `FFFF8562`, `FFFF8570` from `FFFF2EE4+0x1C3`. |
| Sentinel/clear phase | `0x4A60` | `sub_B3864` — blocked by `ROM[0x87C8].bit7=0` on f501. |
| Sentinel/clear phase | `0x4A80` | `sub_B38B2` — target-compatible subject to `FFFF361C.bit2=0`; writes `FFFF1914=0xFFFF`, and clears source words to zero. |
| Sentinel/clear phase | `0x2E80` | `sub_B3A0E` — conditional `FFFF` sentinel and source-word clears. |
| Sentinel/clear phase | `0x2EC0` | `sub_B3A74` — conditional `FFFF` sentinel and source-word clears. |

This corrects the previous WO90232 note and Checkpoint 10 shorthand, which reversed the `0x4A60` / `0x4A80` second-phase handler mapping and associated the target-compatible `sub_B38B2` route with the wrong event ID.

## 6. Confidence and remaining boundary

- **High confidence:** `FFFF1914` payload extraction addresses/byte pairs; first- and second-phase event routing; sentinel values; the `FFFF1FBA` setter and byte-decrement sweep; direct `FFFF34A8` writer at `0xBF1C8`; Q16 helper arithmetic; `0x9208=0xD405`; and `ROM[0x8399]=0x3B` gate polarity.
- **Medium confidence:** describing `FFFF34A8` as a persistent internal control/qualification state associated with the QH0/operating-torque query family. Its exact high-level semantic identity is still unproven.
- **Unresolved:** semantic meaning and upstream creation of event-buffer bytes used for `FFFF1914`; reset/re-arm timing of the `FFFFB61C` maintenance counter; the active f501 source/initialization of `FFFF2150+0xAC8`; any physical units or final actuator for `FFFF34A8` / `FFFF857C`.

Do not label these values as RPM, vehicle speed, load, pressure, temperature, airflow, torque, injector quantity, throttle angle, ignition or a timer timebase without a separate target-proven conversion or endpoint.

No ROM bytes, XML/XDF definitions, table axes/scalings, or calibration payloads were changed.

## 7. Bounded upstream-source audit — event payloads and FFFF2150+0xAC8 (2026-12-29)

### 7.1 Event payload bytes feeding FFFF1914

Exact consumers are confirmed:

- `sub_B0F3E` / first-phase event `0x4A80` loads three BE UWORDs from `FFFF2F00+0x19D..+0x1A2`; the first comes from `+0x19D/+0x19E` and is stored to `FFFF1914`.
- `sub_B199A` / first-phase event `0x2EC0` sets GBR=`FFFF2EE4`, loads UWORDs at `+0x1C3/+0x1C4`, `+0x1C5/+0x1C6`, `+0x1C7/+0x1C8`; the third is stored to `FFFF1914` at `0xB19F8`. The preceding two feed `FFFF8570` and `FFFF8562`.

Candidate neighbouring routines were checked but do not populate these exact fields:

- `sub_B0FD8` (event `0x4AA0`) uses `FFFF2EE4+0x12D` and several status/metadata fields; it does not write `+0x1C7/+0x1C8`.
- `sub_B1726` reads `FFFF2F00+0x19D` and nearby bytes to derive other values, storing them to `FFFF2EE4+0x410/+0x412` and `FFFF2F00+0x353`; it is a consumer/derived-state path, not a writer to `FFFF2F00+0x19D`.
- `sub_B1708` reads `FFFF2F00+0x139`, not `+0x19D`.
- `sub_20C..` record-bank maintenance copies/updates named fields at `FFFF2EE4+0x354` and `+0x358` in its visible branches; these are not the `+0x1C7` payload.
- `sub_35A32` uses GBR=`FFFF2EE4` but writes the word at `+0x0C` (`FFFF2EF0`), not `+0x1C7`.
- A same-displacement store at `0x47C08` writes offset `0x19D` relative to base `FFFF1054`, not `FFFF2F00`; it must not be mistaken for the event payload writer.

The bounded listing review has therefore **not** identified a producer for `FFFF2F00+0x19D/+0x1A2` or `FFFF2EE4+0x1C7/+0x1C8`. These bytes may be populated through another callback, generic record/copy path, or external/runtime input, but none is established by the evidence inspected here. No physical semantics are assigned.

### 7.2 FFFF2150+0xAC8 — target read is active; candidate writer is gated off

The literal-offset scan finds only the known `+0xAC8` references:

- `sub_69B24` reads `U32[FFFF2150+0xAC8]` in its branch that is skipped on pinned f501 because `ROM[0x8CD3]=0x80` has bit 7 set.
- `sub_BF13C` contains an alternate candidate producer at `0xBF16E`: it multiplies the clamped `U16[FFFF84EA]` value by ROM DWord `0x1C71C` and stores the product to `U32[FFFF2150+0xAC8]`. This branch is skipped on pinned f501 because `ROM[0x8399]=0x3B` has bit 3 set.
- **Correction/qualification:** `sub_BF13C` still reads `U32[FFFF2150+0xAC8]` after the candidate-producer gate and uses that value as `T` in the active signed Q16 filter that writes `S32[FFFF34A8]`. Thus the RAM value is a live filter input even though the visible candidate-generation store is disabled on f501.

No other literal `0xAC8` access was identified in the bounded disassembly search. This is not a global proof against dynamically indexed stores, bulk copies, DMA, or alias pointers. The active f501 producer/initializer for the AC8 value remains unresolved.

## 8. Updated confidence and remaining boundary

- **High confidence:** exact FFFF1914 consumer source offsets and UWORD assembly; identified neighbouring routines do not write those exact payload bytes; exact `sub_BF13C` AC8 candidate write and its f501 ROM gate; active AC8 read into the FFFF34A8 filter.
- **Unresolved:** upstream population of the event payload bytes; active f501 source/initialization for `FFFF2150+0xAC8`; physical units and final actuator for the derived state.

No engineering-unit label is promoted. No ROM, XML/XDF definitions, table axes/scalings or calibration payloads were changed.

## 9. Final bounded check of the event-bank base-pointer routines (2026-12-29)

`sub_6DC30` establishes GBR=`FFFF2EE4`, but its reviewed code reads `FFFF2EE4+0xB9` (`FFFF2F9D`), `+0xBA` (`FFFF2F9E`), `+0x02` (`FFFF2EE6`), and `+0x10` (`FFFF2EF4`) as inputs. It derives status/threshold words into `FFFF9916+0xAA/+0xA6/+0xA8` and updates flags in other RAM banks. It does not store to `FFFF2EE4+0x1C7`.

The `sub_20C54` maintenance routine sets `R8=FFFF2EE4` and calls 62 function pointers from `off_21760` (`R14=0x3E`, loop through `loc_20C58`). Its visible post-callback update logic conditionally adjusts U32 fields at `FFFF2EE4+0x354` and `+0x358`. Since the callback entries receive/retain the bank pointer, an indirect callback store to other offsets cannot be excluded without auditing each callback's effective pointer use. No specific callback or instruction writing `FFFF2EE4+0x1C7/+0x1C8` has been identified in this bounded pass.

**Final bounded disposition:** exact event payload consumers remain proven; direct payload-byte writers remain unresolved; the callback-table route is an open indirect-alias candidate, not a confirmed producer.

## 10. Bounded `off_21760` inherited-R8 consumer audit (2026-12-29)

The maintenance dispatcher at `0x20C54` sets `R8=FFFF2EE4` and calls the 62 entries in `off_21760`. A reachable branch/return pass over all 62 callback bodies found direct `R8` instructions in only five entries:

| 0-based table index | Callback address | First replacement of inherited R8 | Observed subsequent use |
|---:|---:|---|---|
| 13 | `0x34820` | `0x34844`: `extu.w r0,r8` | Local numeric value / comparisons. |
| 14 | `0x34D3C` | `0x34D72`: loads a byte from `@(r0,r14)` into R8 | Local byte test. |
| 15 | `0xC1A24` | `0xC1A3E`: loads pointer `FFFF3616` into R8 | Reads fields of that separate state block. |
| 19 | `0x6C550` | `0x6C892`: loads helper address `0x21AC0` into R8 | Calls the arithmetic helper through R8. |
| 40 | `0x382A4` | `0x382C0`: loads ROM pointer `0x965E` into R8 | Reads words from that ROM region. |

Each of these five entries first saves the incoming R8 on its stack frame. None reads or copies the inherited `FFFF2EE4` pointer before replacing it. The other 57 callback bodies have no reachable direct R8 operand in the reviewed control-flow paths.

### 10.1 The longest-preserving callback: `0x6C550`

The three initially opaque indirect calls reached while inherited R8 is still live were resolved from local pointer provenance:

- `0x6C6C4` and `0x6C702` call `sub_21AC0`; their local function pointer is loaded from `off_6C7DC` (`0x21AC0`) and stored in the frame at `0x6C684`.
- `0x6C9B4` calls `sub_22F80`. Its local frame slot `+0x60` is populated in the delay slot at `0x6C780`, with `R14=0x22F80`, then reloaded at `0x6C9B2`.

The callback-specific direct-call walk reached `sub_22F80`, `sub_21BE4`, `sub_21AC0`, `sub_2340C` and `sub_23700`; none reads inherited R8. `sub_22F80` tail-calls `sub_231C8`; that helper saves its incoming R8 and assigns R8 from R1 before its first R8 read. These call paths therefore do not expose `FFFF2EE4` to a read through inherited R8.

### 10.2 Bounded disposition

Across the 62 callback bodies and the recognized direct-call helper graph (361 unique helper routines), no read of the inherited `R8=FFFF2EE4` value was identified. The callback-specific `0x6C550` indirect-call provenance is now resolved; there is no remaining opaque indirect target on that callback's traced inherited-R8 path.

This rules out the proposed direct inherited-R8 pointer-consumer route in the inspected callback/direct-helper paths. It is **not** a global writer census: 55 opaque or computed indirect calls remain in other helper-graph branches and were not all resolved; copies into other aliases, indexed/bulk-copy paths and unrelated external writers are not excluded. No exact producer of `FFFF2F00+0x19D/+0x19E` or `FFFF2EE4+0x1C7/+0x1C8` is established. Keep the event-payload upstream source **OPEN** and do not assign physical units.

No ROM bytes, XML/XDF definitions, axes/scalings or calibration payloads changed.


## 11. Bounded fixed-offset and transfer-source follow-through (2026-12-29)

The two first-phase event payload locations are:

- `FFFF2F00+0x19D/+0x19E = FFFF309D/FFFF309E`;
- `FFFF2EE4+0x1C7/+0x1C8 = FFFF30AB/FFFF30AC`.

The annotated listing identifies these as reserved RAM bytes, but contains no direct absolute-address code reference to those effective addresses. The relevant code therefore addresses them through a base-plus-offset form or a dynamically supplied pointer.

### 11.1 Fixed-offset references to the payload fields

The `0x19D` displacement references resolve as follows:

- `sub_B0F3E` uses base `FFFF2F00` and reads the BE word at `+0x19D/+0x19E` for event `0x4A80`. This is the already-confirmed consumer.
- `sub_B1726` also uses base `FFFF2F00` and reads the same bytes plus adjacent bytes. It derives values stored at `FFFF2EE4+0x410/+0x412` and `FFFF2F00+0x353`; its accesses to `+0x19D` are reads, not stores back to the source field.
- The additional `0x19D`-based reads at `0xB17B6`, `0xB1800` and `0xB18D8` remain inside the same `sub_B1726` body and also read from the `R12=FFFF2F00` source buffer.
- A same-displacement access at `0x47C06` uses a different base, `FFFF1054`, and is not a writer to `FFFF309D`.

The `0x1C7/+0x1C8` source for event `0x2EC0` is reached through the `word_B1A20=0x1C3` base displacement in `sub_B199A`: the handler adds byte offsets 0 through 5 to `FFFF2EE4+0x1C3`, reading the third UWORD at effective `+0x1C7/+0x1C8`. The `0x1C3` constant is used in this handler's read path; no store to those two source bytes is present there. Other literal `0x1C7/0x1C8` status-field accesses inspected in the listing use different GBR bases (including `FFFFA074`, `FFFF8E54`, `FFFF1054`, and `FFFF9350)), not `FFFF2EE4`.

### 11.2 Known generic block-copy callsites

The complete visible callsite set for `sub_21FFC` has destination/source ranges distinct from the event payload fields:

| Callsite | Source | Destination | Length |
|---|---|---|---:|
| `0x20AAA` | `FFFF2CEC` | `FFFF2D0C` | `0x20` |
| `0x20B98` | `FFFF180C` | `FFFF181C` | `0x10` |
| `0x20F08` | `FFFF85C4` | `FFFF859C` | `0x28` |
| `0x20F70` | `FFFFA34C` | `FFFFA324` | `0x28` |

The separate `copy_longwords_by_size` call at `0x20EF0` copies `0x60` bytes from `FFFF8534` to `FFFF84D4`. The one visible `sub_22008` call at `0x20F5A` uses destination `FFFF2118`, source `FFFF2134`, and length `0x1C`. None of these known transfers overlaps `FFFF309D..FFFF309E` or `FFFF30AB..FFFF30AC`.

### 11.3 Remaining dynamic-destination candidate

Two adjacent table-driven buffer-pack routines in the `0xB6Axx/0xB6Bxx` region copy bytes from pointers in the ROM descriptor table `dword_16678` into a caller-supplied destination held in `R13`. One variant also records metadata in `FFFF2F00+0x369`; another uses the same descriptor table to fill its supplied output buffer.

The inspected listing does not establish a callsite that supplies either `FFFF2F00+0x19D` or `FFFF2EE4+0x1C7` as that destination. These are retained as **unjoined dynamic-destination possibilities**, not confirmed payload writers. Other fixed-base `FFFF2F00` routines inspected in this region write status/metadata offsets such as `+0x312`, `+0x369`, `+0x371/+0x372`, `+0x36A/+0x36B`, and `+0x429`; none of those stores targets the two payload locations.

### 11.4 Bounded disposition

This follow-through establishes that:

- the fixed-offset `0x19D` accesses on the `FFFF2F00` base are reads in the known parser/consumer paths;
- the `FFFF2EE4+0x1C7/+0x1C8` access is a read reached through the `+0x1C3` base displacement;
- the known `sub_21FFC`, `copy_longwords_by_size`, and `sub_22008` transfer callsites do not populate either payload location;
- the table-driven `R13` destination routines remain possible only because their caller-supplied destination was not joined to the target field.

No exact producer for either payload word is established. The upstream event-buffer population remains **OPEN**. This is a bounded direct-reference and named-copy review, not a global exclusion of dynamically indexed stores, alias pointers, other copy helpers, DMA, or external writers. Do not assign physical units or a sensor/vehicle-domain label to `FFFF1914`.

No ROM bytes, XML/XDF definitions, axes/scalings or calibration payloads changed.
