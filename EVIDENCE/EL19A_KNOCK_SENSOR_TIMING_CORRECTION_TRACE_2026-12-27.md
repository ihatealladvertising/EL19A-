# EL19A knock-sensor / timing-correction source trace — 2026-12-27

**Target:** Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, 1 MiB, big-endian  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Disposition:** Additive static target-evidence checkpoint and correction to prior copy-length wording. No ROM, XML/XDF, A2L, calibration payload, axes/scalings, or listing changed.

## 1. Scope and result

This checkpoint continues the 2026-12-27 knock-count route correction. It follows the timing-path operand FFFF B374 backward to its source byte, distinguishes that producer from the AN26 circuit-diagnostic path, and records the exact selectors in sub_43CA0.

The target now establishes this immediate dataflow:

1. sub_43CA0 writes FFFF B4A8[0] at PC 0x43D1E or 0x43D38.
2. sub_20DCE copies 0x5C bytes from FFFF B4A8 to FFFF B374 after its 122-callback loop.
3. sub_46E42 reads FFFF B374 and adds it to the 0x0A0F2-derived timing-state term. The addition is in the delay slot at 0x46E82 and executes on both FFFF9BC0.bit2 outcomes.
4. sub_46E42 writes FFFF1992; sub_470CC and sub_27720 continue to the ATU-II Timer11 scheduling path.

This makes FFFF B374 a callback-refreshed, signed correction input. It does **not** identify that correction as combustion-knock retard, degrees, or an AN26 sample.

## 2. Copy-length correction: FFFF B4A8 to FFFF B374

The exact call sequence in sub_20DCE is:

- 0x2124E: R0 = 0x5C.
- 0x21250: R2 = FFFF B4A8 (source).
- 0x21252: R1 = FFFF B374 (destination).
- 0x21254: calls copy_longwords_by_size at 0x21F3C.

The helper uses R0 as a byte length. For 0x5C it takes the generic copy loop (the 0x40-byte unrolled-table branch is not selected) and transfers 0x5C bytes in longword batches. The destination span is therefore FFFF B374 through FFFF B3CF inclusive.

**Erratum:** Earlier wording in FND-000087 and REC-000092 stated 0x134 bytes and a destination end of FFFF B4A7. That is incorrect and is superseded here. The instruction-level operands prove a 0x5C-byte copy. The corresponding lines in both records have been corrected in this commit.

The separate 0x60-byte copy at 0x20EF0 is FFFF8534 to FFFF84D4. Do not conflate that snapshot transfer with the 0x5C-byte FFFF B4A8 to FFFF B374 copy.

## 3. First-byte writer: sub_43CA0

The routine loc_467CE calls sub_43CA0 at 0x467D4–0x467D8, then proceeds to sub_43D3E, sub_43D5C, sub_43DA6 and further work. The sub_43CA0 output store is direct:

- 0x43D1A loads destination FFFF B4A8; the delay-slot store at 0x43D1E writes R6 to [FFFFB4A8].
- The alternate path at 0x43D36 loads the same destination; 0x43D38 writes R2 to [FFFFB4A8].

Its state selection is:

| Gate | Selected input / behavior |
|---|---|
| FFFF3628[7].bit6 set | Writes zero to FFFF B4A8[0]. |
| FFFF3628[7].bit6 clear, FFFF3628[0].bit2 set | Uses signed U8[FFFF9BD8] (the first byte of the FFFF9BD8 bank). The code compares it against ROM byte 0x821D = 0xFB (−5), then applies the zero-side check using ROM byte 0x821C = 0x00. The result is clamped to [−5, 0]: values below −5 become −5, values above zero become zero, and values inside the interval pass through. |
| FFFF3628[7].bit6 clear, FFFF3628[0].bit2 clear, bit3 set | Uses U8[FFFF84D4+0x32] = U8[FFFF8506], with the piecewise conversion described below. |
| FFFF3628[7].bit6 clear, FFFF3628[0].bit2 clear, bit3 clear | Uses U8[FFFF2150+0x91]. It passes the signed candidate only in the interval −5 through 0; otherwise it writes zero. |

The branch polarities above are from the SH-2 TST/BT/BF semantics and the actual branch instructions at 0x43CA8–0x43CD4. In particular, bit6 set is the zero path, not the active-input path.

### 3.1 FFFF8506 conversion (bit3 set)

For the bit6-clear / bit2-clear / bit3-set branch, x = U8[FFFF8506]:

- x < 0x20: initial value zero, then the ROM comparison bounds produce −5.
- 0x20 ≤ x < 0xC0: calculate 4 − 2 × floor(x/8), then cap values greater than −5 to −5.
- x ≥ 0xC0: use −8.

Thus the resulting byte is a negative, coarse-bin correction (−5 through approximately −42 for the middle range, with the separate −8 upper-range branch). This is not an engineering-unit conversion; no physical amplitude, crank-angle, or degree unit is established.

### 3.2 FFFF2150+0x91 path (bit3 clear)

When FFFF3628[7].bit6 and FFFF3628[0].bit2 are clear and bit3 is also clear, sub_43CA0 reads U8[FFFF2150+0x91]. The candidate is interpreted as signed and accepted only when it lies from −5 through 0 inclusive; otherwise the writer substitutes zero. Its physical meaning and producer remain unresolved.

### 3.3 ROM bounds

ROM dword at 0x821C begins with bytes 00 FB:
- U8[0x821C] = 0x00.
- U8[0x821D] = 0xFB, signed −5.

sub_43CA0 reads these two bytes as comparison limits. The FFFF9BD8 branch is clamped to [−5, 0]. The separate FFFF8506 piecewise branch can produce values more negative than −5, so do not describe the entire producer as having one shared [−5, 0] clamp.

## 4. FFFF8506 is a snapshot alias, not a located raw sensor write

sub_20DCE performs a distinct 0x60-byte snapshot copy from FFFF8534 to FFFF84D4. Therefore:

- FFFF8506 = U8[FFFF84D4+0x32].
- Corresponding source byte = U8[FFFF8534+0x32] = U8[FFFF8566].

This establishes the alias and the snapshot transport. It does not identify the physical input or producer of FFFF8566. The explicit fixed-offset store candidates reviewed for offset +0x32 resolve to other active bases; no confirmed writer to FFFF8566 has been found. Indirect stores and callback/bulk-copy writers remain open.

FFFF8506 also has other consumers, including the bounded FFFF1C9C input branch in sub_4E0E4 and a threshold-processing path around 0x3CF4C. Those consumers establish a shared state byte with threshold/amplitude-like arithmetic, not a dedicated knock sensor sample.

## 5. Separation from AN26 / P0327-P0328

The previously traced circuit-diagnostic route remains:

SH7058 AN26 / ADDR26 at FFFFF844  
→ sub_43C66  
→ source byte FFFF99D6  
→ sub_20DCE snapshot to FFFF99D0  
→ sub_9580C comparisons against ROM thresholds for P0327/P0328.

That proves AN26 is used by the knock-sensor electrical circuit diagnostics. The reviewed dataflow does not connect FFFF99D0 or FFFF99D6 to FFFF8506, FFFF9BD8[0], FFFF B4A8[0], or the FFFF1992 timing correction. This is a bounded negative for the traced path; it does not prove the ECU lacks a separate combustion-knock detector or a second use of the sensor acquisition.

## 6. Other correction operand FFFF9B22

FFFF9B22 remains a separate optional signed operand read by sub_46E42. The FFFF9B20–FFFF9B3F bank is cleared by sub_2B18E; a dynamic update family from a 0x30 command path uses the message/checksum/serial-transmit queue. The run-time store index has not been proven to equal +2, so that path is not confirmed as a live writer to FFFF9B22. It remains semantically unresolved and is not joined to the sub_43CA0 source path.

## 7. Current evidence matrix

| Path | Established role | Boundary |
|---|---|---|
| AN26 → FFFF99D6 → FFFF99D0 | Knock-sensor electrical circuit diagnostic input for P0327/P0328 | No demonstrated normal knock-event or timing-correction edge |
| FFFF8506 / FFFF9BD8[0] / FFFF2150+0x91 → sub_43CA0 → FFFF B4A8[0] | State-selected signed correction byte | Physical signal identities and accepted-event meaning unresolved |
| FFFF B4A8[0] → FFFF B374 | 0x5C-byte snapshot copy after callback processing | Source bank meaning beyond the first byte remains broad/shared |
| FFFF B374 → sub_46E42 → FFFF1992 | Conditional timing-state correction contribution; added on both bit2 branch outcomes | Not proven crank degrees, MBT trim, or combustion-knock retard |
| FFFF9B22 → sub_46E42 | Separate optional signed correction | Dynamic writer/index and semantic identity unresolved |
| B-family maps / FFFF2D44/46/48 histories | Rotational irregularity / misfire qualification working classification | Not the demonstrated normal combustion-knock path |

## 8. Disposition and next bounded work

**Established:** the immediate producer and exact state gates for FFFF B4A8[0], the 0x5C-byte refresh into FFFF B374, and its use in the FFFF1992 timing-state calculation.

**Not established:** the physical identity of FFFF8566, the semantic identity of FFFF9BD8[0] or FFFF2150+0x91, an accepted combustion-knock event predicate, a normal knock counter, or a continuous knock-sensor → event qualification → retard chain.

## 2026-12-27 continuation — 0x14EE2 / FFFF8ACA branch and callback writer check

The bounded follow-up is recorded in [`EL19A_14EE2_FFFF8ACA_TO_FFFF8566_JOIN_TEST_2026-12-27.md`](EL19A_14EE2_FFFF8ACA_TO_FFFF8566_JOIN_TEST_2026-12-27.md). It confirms `0x14EE2 → sub_22EFC → FFFF8ACA`, but finds no dataflow from the stored byte into the adjacent `sub_55F66` call. The latter has its own `0x0E9AC` query/threshold path and does not write `FFFF8566`.

The `FFFF8534 → FFFF84D4` 0x60-byte snapshot occurs before the 122-entry callback dispatch at `0x2187C`. The checked callback candidates `0x69DA4` and `0x83ADA` do not write offset `+0x32`; nearby `sub_697F4` updates `FFFF8562`/`FFFF8564` only. The `0x3964C` candidate was rejected because its GBR base differs from the adjacent routine.

**Ordinary runtime writer remains OPEN.** The `0x64456` `GBR+0x32` store is now resolved: `sub_5FA70` sets GBR to `FFFF8E54`, so the effective destination is `FFFF8E86`, not `FFFF8566`. The complete six-entry `GBR+0x32` store census contains no write to `FFFF8566`. A separate conditional service/loader parser can write within a RAM window that includes `FFFF8566`; its precise state, permission, CRC, length and address gates are recorded in `EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md`. No actual descriptor/transaction targeting `FFFF8566` has been observed, and this does not establish a normal engine-runtime producer. The `FFFF9BD8[0]` / `FFFF2150+0x91` producers and knock-event predicate remain separate open questions. The AN26 P0327/P0328 circuit-diagnostic route and rotational-roughness B-family remain separate.


No XML/XDF definition, calibration data, ROM byte, axis/scaling, A2L, or LST was modified. WO90274 remains IN_PROGRESS; the knock-count investigation remains open.

## 2026-12-27 continuation — service/loader ingress and direct GBR-store census closure

The separate service/loader route is documented in [the conditional service/loader write-path trace](EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md). Registered command `0x74` selects `loc_1D64`; `sub_33FE` must report state `0x40`, the parser requires `FFFF83AD.bit3` and a valid marker/CRC (`0xF0B8`), and the descriptor's nonzero length (maximum `0x30`) and destination/end must remain within `FFFF8500–FFFFBD00`. Since `FFFF8566` lies inside that window, a valid descriptor can write it. Startup sets the permission byte to `0xFF`; the state is transient and `sub_36A6`/`sub_3E90` have a countdown-driven clear path. No actual descriptor or write event to `FFFF8566` has been observed.

The inherited-GBR false lead at PC `0x64456` is eliminated: `sub_5FA70` uses GBR `FFFF8E54`, making the effective destination `FFFF8E86`. The same routine's read at PC `0x6145C` also resolves to `FFFF8E86`. The complete set of six direct `GBR+0x32` stores is now resolved and none targets `FFFF8566` (`0x00A5E`, `0x51730`, `0x5852C`, `0x5F508`, `0x64456`, `0x972EC`).

**Disposition:** a conditional service/loader write capability is proven; an actual write, a normal engine-runtime producer, and any knock-specific meaning for `FFFF8566` remain unproven. This does not alter the separate `0x14EE2 → FFFF8ACA` no-join result or the timing-path consumer findings.


## 2026-12-27 continuation — alternate serial/UWORD population of FFFF B4A8

**Disposition:** RECORD_ONLY / additional target-side writer found. WO90274 remains **IN_PROGRESS**. No calibration or definition changes.

The earlier sections establish the direct byte stores by `sub_43CA0` at PCs `0x43D1E` / `0x43D38`, followed by the `0x5C`-byte `FFFFB4A8 → FFFFB374` copy and the signed-byte consumer in `sub_46E42`. A second producer path now has to be included in the model:

- `sub_23B50` (entry `0x23B50`) sets GBR to `FFFFB5E6` and obtains 22 byte responses through `sub_5D984`, using request identifiers `0x1FA4` through `0x1FB9`. `sub_5D984` performs two reads of a request and compares the returned bytes, retrying on disagreement; this is a transport/read-consistency check, not an identified physical-signal validation.
- The routine stages those responses, then constructs five UWORD values at `FFFFB4A0`, `FFFFB4A2`, `FFFFB4A4`, `FFFFB4A6` and `FFFFB4A8`. Each word duplicates one staged byte into both octets. The fifth word uses staged index 8, corresponding to request `0x1FAC`; for returned byte `V`, the stored word is `0xVVVV`.
- This is a **second writer to FFFF B4A8**, and it writes the full word. It overlaps the `sub_43CA0` one-byte stores to `FFFFB4A8[0]`. Neither writer is withdrawn: both are present in the target listing and have different caller paths. Their execution order, recurrence and last-writer priority before the `FFFFB4A8 → FFFFB374` copy are not yet established.
- Consequently, the byte later consumed from `FFFFB374[0]` may reflect the serial/UWORD path or the direct `sub_43CA0` path, depending on the actual ordering. It is not yet justified to attribute the timing correction exclusively to request `0x1FAC`, nor exclusively to the three-way `sub_43CA0` selector documented above.
- `sub_23B50` is reached through `sub_2391A`; reviewed callers include `sub_238A4` and a handler around `0xBF044`. The available trace does not yet establish whether either route executes inside the 122-entry callback dispatch associated with `0x2187C`, or where it falls relative to the copy at `0x21254`.
- A companion routine, `sub_2A382`, builds a 22-byte serial payload from ten UWORD entries beginning at `FFFFB4A0` plus two bytes at `FFFFB5AA`, then sends it using request `0x1FA4` through `sub_5D0D6`. This supports treating the B4A0 block as a serial-exchange structure, but does not by itself assign physical meanings to the entries.
- The final response byte in this 22-byte read sequence is request `0x1FB9`. `sub_23B50` uses its low bit to update `FFFFB60E.bit4` inversely: response bit 0 set clears bit 4; response bit 0 clear sets bit 4. The relationship is proven; the status bit's semantic name and downstream role remain open.

### Cross-reference clue and limits

The donor A2L contains similarly addressed entries `FFFF1FA4` (`vBCAMIN`, cam-input timer value), `FFFF1FA8/FFFF1FA9` (`vBREFCAM1/2`, phase-input counts), and `FFFF1FAC` (`vBREFIN`, REF-input timer value). The `0x1FAC` match makes a REF-input timing interpretation a useful hypothesis for the fifth serial response, but this is donor-only address/name correspondence. It does not prove that the EL19A request namespace has the same symbol mapping, units, byte order or physical meaning.

At the consumer, `sub_46E42` reads the first byte of `FFFFB374` as signed and clamps that optional operand to `[-10, 0]` before adding it to the timing-state calculation. This bounded consumer behavior remains proven regardless of which writer supplied the copied byte. The separate `FFFF9BC0.bit2` gate controls the additional `FFFF9B22` term; it does not gate the `FFFFB374` delay-slot addition.

**Updated boundary:** two distinct writer paths can populate the same source byte before it is copied to the timing calculation. The transport request, serial block layout and bounded signed consumer are established; the winning writer for any particular calculation, request `0x1FAC` target-side signal identity, and the meaning of `FFFFB60E.bit4` are unresolved. Do not promote a knock, REF-sensor, cam-sensor, RPM, angle or physical-unit label from this evidence.

**Next bounded discriminator:** resolve caller scheduling for `sub_23B50` versus `sub_43CA0` and the `0x21254` copy—specifically whether the serial response routine participates in the 122-entry callback pass and which writer executes last before the copy. Then trace the validated source/consumer of `FFFFB60E.bit4`. Stop short of a broad scan.

**Source identity:** target `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; annotated Stage-16 listing SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`. The relevant annotated-listing ranges were checked for `sub_23B50` (including the response loop and UWORD construction), `sub_5D984`, `sub_5D0D6`, `sub_2A382`, and the existing `sub_20DCE` / `sub_46E42` consumers.


## 2026-12-27 continuation — B4A8 writer order and FFFF9B22 producer resolution

This continuation supersedes the still-open wording in §6 and the corresponding FFFF9B22 row in the earlier evidence matrix. The full instruction-level record is in [EL19A_B4A8_B374_AND_9B22_CORRECTION_INPUT_RESOLUTION_2026-12-27.md](EL19A_B4A8_B374_AND_9B22_CORRECTION_INPUT_RESOLUTION_2026-12-27.md).

- The serial `sub_23B50` writer builds a duplicated-byte UWORD at FFFFB4A8 from request `0x1FAC`. It runs through `sub_2391A` and is not an entry in the recurring 122-callback list.
- In the explicit `INT_TRAPA62` route, serial population precedes `sub_20DCE`. The callback table then invokes `sub_43CA0` through `loc_467CE`; `sub_43CA0` writes FFFFB4A8[0] at `0x43D1E` or zero at `0x43D38`. Only after callback processing does `sub_20DCE` copy 0x5C bytes from FFFFB4A8 to FFFFB374. Therefore the normal recurring snapshot's first byte comes from the per-cycle correction writer. A separate communication-handler interleave remains dynamically untested.
- FFFFB374 is a copied staging block. Its byte zero is read as a signed timing-state correction increment by `sub_46E42`, added into the path that writes FFFF1992 and proceeds to Timer11 scheduling. This does not establish degrees, milliseconds, or direct knock-sensor data.
- FFFF9B22 is read as a signed byte; positives are replaced by zero and values below -10 are clamped to -10. The mode-1 message parser takes selector 3 from FFFF2F00+0x32E, reads lookup UWORD 0x0004 at 0x144EC, derives pointer FFFF9BC0, and stores its low byte 0xC0 at FFFF9B22. Signed -64 is therefore clamped to -10. Initialization and other selector-controlled paths also write 0xFF or zero. The slot is best labeled an optional internal timing-correction code, not a direct physical sensor reading.
- The effective consumer range is [-10, 0], but the physical engineering unit and the external message's user-facing semantic name remain unknown. No knock-specific meaning is established.

**Disposition:** RECORD_ONLY. No calibration, ROM or definition files changed; WO90274 remains IN_PROGRESS.


## 2026-12-27 correction — actual 122-callback last-writer order

The previous continuation correctly identified both FFFFB4A8 writers but left their callback participation unresolved. The pinned listing resolves it:

- The 122-entry array begins at `off_2187C = 0x2187C`, with four-byte pointer entries.
- Pointer at `0x2199C` is `loc_467CE`, zero-based index 72 / callback 73. It calls `sub_43CA0`, which writes the correction byte at FFFFB4A8[0].
- Pointer at `0x219B4` is `loc_2B31E`, zero-based index 78 / callback 79. It conditionally calls `sub_BE352`. In that routine, `FFFF2150+0x21.bit6` clear allows a call to `sub_2391A`; when its internal staged status permits, `sub_2391A` calls `sub_23B50`, which writes the duplicated-byte UWORD associated with request `0x1FAC` to FFFFB4A8.
- Thus callback 79 runs after callback 73 and may overwrite the correction before the copy at `0x21254`. If callback 79 is gated off or its serial-result path does not reach `sub_23B50`, the correction from callback 73 remains. The pre-loop serial population via `INT_TRAPA62 → sub_24C70 → sub_238A4 → sub_2391A` is earlier and is overwritten by callback 73 unless callback 79 refreshes it.
- The gates are: `FFFF34C1+0x7A.bit3` must be clear to enter `sub_BE352`; then `FFFF2150+0x21.bit6` must be clear to call `sub_2391A`; then the internal status byte must take the `sub_23AF0 → sub_23B50` route. The upstream producers/refresh cadence for these gates remain OPEN.

This corrects the earlier statement that `sub_43CA0` necessarily wins the normal recurring snapshot. The best label for FFFFB374[0] remains a signed timing-state addend, but its immediate source is conditional: the callback-73 selected correction or the later callback-79 serial response byte. Neither physical identity nor engineering unit is established.

**Disposition:** RECORD_ONLY. No calibration definitions or ROM bytes changed. WO90274 remains IN_PROGRESS.


## 2026-12-27 follow-up — callback-79 serial-refresh gates

The callback-order correction above is now complemented by exact gate polarity:

- `loc_2B340` at `0x2B342–0x2B348` reads `FFFF353B` (`FFFF34C1+0x7A`) and tests bit 3. Set means skip `sub_BE352`; clear means enter it.
- `sub_2B268` clears `FFFF353B.bit3` at `0x2B2E2–0x2B2EA`, after `sub_BE2B8`. It is called from the control/message path at `0x2B6CC` and from the `sub_B84BA` path at `0xB84C6`. The set-side producer census remains open.
- Inside `sub_BE352`, `0xBF03A–0xBF044` tests `FFFF2171.bit6`: set skips `sub_2391A`; clear calls it. `0xBF048–0xBF052` then clears that bit. The upstream set-side producer and live cadence remain open.
- `sub_2391A` must still pass its staged result checks and reach `sub_23AF0 → sub_23B50) before the duplicated-byte serial UWORD is actually stored at `FFFFB4A8).

Thus, after callback 73's `sub_43CA0` write, callback 79 becomes the final writer only when `FFFF353B.bit3=0`, `FFFF2171.bit6=0` at the internal test, and the `sub_2391A` result reaches `sub_23B50`. Otherwise callback 73's value remains for the `0x21254` snapshot. This static callback sequence explains the known precedence; do not describe this path as requiring an asynchronous communication-handler interleave.

**Next discriminator:** locate all set-side writers for the two bits, then correlate their live states with the serial result path. RECORD_ONLY.
