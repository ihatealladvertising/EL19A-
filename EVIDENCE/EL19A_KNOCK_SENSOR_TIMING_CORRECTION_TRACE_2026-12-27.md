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
