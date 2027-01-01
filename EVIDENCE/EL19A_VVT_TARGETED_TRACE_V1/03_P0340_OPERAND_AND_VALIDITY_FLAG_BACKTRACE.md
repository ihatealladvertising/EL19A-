# EL19A VVT targeted trace — unresolved P0340 operand and paired validity flags

**Status:** evidence-only; no calibration/XML/ROM changes. WO90375 remains open.  
**Target:** VERSA f501, FID 8CMCKRN5, SH7058.  
**Disassembly basis:** pinned annotated LST `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`).

## Result in brief

This follow-on trace does **not** identify a distinct cam PHASE capture path. The P0340-specific operand `FFFF98CE` remains unassigned: the identified uses read it, and the target-side search did not locate a direct writer. The two peer-counter validity flags are produced/consumed as state inside the existing ATU02 ICI0A service and its table-driven status classifier. They do not establish a second hardware edge capture.

This is a bounded disassembly result, not proof that the firmware has no other cam input path. Computed pointers, block copies, unlabelled peripheral accesses, or board-level signal routing remain outside what these xrefs alone can exclude.

## 1. P0340 operand `FFFF98CE`

The P0340 monitor accesses the byte as `FFFF9860 + 0x6E`:

- `0x851CC–0x851D8` (`sub_85190`, P0340 slot 57): reads the byte at `0x851D2` and compares it with the ROM threshold at `0x89F0`.
- `0x8538C–0x853A8` (`sub_8531E`, P0340 slot 58): reads the same byte at `0x85392` and compares it with the ROM threshold at `0x8C28`; the branch then also checks the P0340 counter field `FFFF2150+0x259` against ROM `0x842E`.
- `0x4F67A–0x4F6C4`: another consumer reads the byte and uses it in a downstream adjustment/limit calculation; it does not write the source field.
- `0x85B7C–0x85B96`: reads the byte and, when it exceeds `0x50`, marks a separate `FFFFA378+0x36A` field invalid.

A targeted scan of the `FFFF9860` base references found these four `+0x6E` accesses as reads. The apparent `@(0x6E,GBR)` stores found elsewhere use different GBR bases (`FFFF8B64`, `FFFF8D5C`, `FFFF8E54`, and `FFFF34B3`); they are not writes to `FFFF98CE`. No direct target writer to `FFFF98CE` was identified in this pass. Do not label this field as a cam position, phase angle, or PHASE sensor sample.

## 2. P0340 validity gate — `FFFF1E55.bit7`

The ATU02 ICI0A service builds seven status/classifier results through `sub_25B5C`:

- Calls at `0x26A88`, `0x26AA4`, `0x26AAE`, `0x26AB8`, `0x26AC2`, `0x26ACC`, and `0x26AD6` pass indices 0–6.
- The results are written to `FFFFA378+0x224..0x22A`.
- `sub_25B5C` selects the corresponding input/status flag at `FFFF1054+0x1AB..0x1B1`, reads the associated existing `FFFFA378+0x224..0x22A` byte, normalizes values greater than or equal to 5 to `0xFF`, and applies additional state/threshold checks before returning a result. It includes lookups through ROM `0x13C40/0x13C4A` and a threshold read at `0x8414`; it is a classifier over existing software state, not an input-capture register reader.
- The final index-6 result is the value tested at `0x26B02–0x26B0E`. SH-2 `TST`/branch polarity shows that `FFFF1E55.bit7` is set when result bit 3 is **set**.
- The P0340 `FFFF2150+0x259` counter is then processed at `0x26B76–0x26BA8`: when the gate is set, the counter increments; when clear, the field is written as `0xFF`. The ISR clears `FFFF1E55.bit7` at `0x26BAC–0x26BAE` immediately after that decision.

Thus `FFFF1E55.bit7` is a transient validity gate driven by the index-6 classifier result. It is not evidence of a separate cam edge.

## 3. P0335 peer validity gate — `FFFF8627.bit7`

The P0335 peer counter is `FFFF2150+0x25B`. In the same ATU02 ICI0A service:

- At `0x25E08–0x25E20`, the routine reads `FFFF866C+1` (byte `FFFF866D`). If its bit 7 is clear and `FFFF1132` is not `0x0F`, it sets `FFFF8626+1.bit7` (`FFFF8627.bit7`).
- After the `FFFF1054+0x21A` saturating count reaches 4, `0x25E46–0x25E82` consumes `FFFF8627.bit7`: clear allows `FFFF2150+0x25B` to increment; set makes the counter field `0xFF`.
- `FFFF1132` is itself written by the same service at `0x25EA6` and `0x25EEE`, and is read by another internal timing/normalization path at `0x27050`. It is software state, not a direct capture-register read.
- `FFFF866D` is also managed as an ISR status byte: its bit 7 is sampled at `0x25E08`, conditionally cleared at `0x25EB0–0x25EB4`, and conditionally set at `0x25FD0–0x25FD6` after comparisons against internal thresholds/state.

In the explicit `FFFF8626` xrefs, the direct bit-7 set is at `0x25E1E`. The other identified writes to byte `FFFF8627` clear bit 6 (`0x29022–0x29028` and `0x85A28–0x85A2C`), not bit 7. No explicit in-run bit-7 clear for `FFFF8627` was identified in these xrefs; a broader RAM initialization or indirect bulk-clear path is not excluded. Keep the flag's lifecycle partly unresolved.

## 4. What this means for finding the PHASE input

The P0340/P0335 diagnostic state split is real, but the traced producers are internal state and classifier logic within the already examined ATU02 ICI0A path. The evidence does not reveal a second ATU input-capture channel, a separate sampled phase period, or a distinct MCU pin assignment.

The prior ICR0A trace remains the current strong crank/POS functional candidate (not a proven physical terminal). This follow-on neither upgrades nor disproves a separate PHASE input elsewhere. The remaining decisive hardware question is the ECU board/MCU-to-harness net for the factory PHASE signal terminal; the calibration-side `0x0A342`/`0x0A382` surfaces must remain “paired correction response” labels until their target application is independently tied to cam timing.

## 5. Conclusions and limits

1. `FFFF98CE`: raw/unassigned; direct reads identified, direct writer not found in this bounded pass.
2. `FFFF1E55.bit7`: transient P0340 validity gate from the seventh `sub_25B5C` classifier result (bit 3 set = valid).
3. `FFFF8627.bit7`: P0335 invalidation gate set from internal `FFFF866D`/`FFFF1132` state; explicit clear/lifecycle remains unresolved.
4. No separate cam PHASE capture has been established by this P0340/P0335 upstream trace.

No ROM, XML, XDF, or calibration data was changed. `CONTROL/WO90375.md` was not edited and WO90375 remains open.
