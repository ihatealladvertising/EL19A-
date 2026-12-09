
# WO90233 Fuel / MAF / Injector Dependency Checkpoint V6

Date: 2026-12-08
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
XML baseline: V17; unchanged

## 1. Purpose and disposition

V6 follows the five confirmed reads of U16 FFFF1D3E, the source copied into FFFF1CD4 and consumed by the calculated PID 0x10 path. It also audits the two reads of FFFF1822 and the corresponding known GBR-relative write space.

The result is more precise software-role evidence, not a physical MAF identification. FFFF1D3E is used as an internal offset/reference in three separate routine contexts. Its direct producer is still not resolved. FFFF1822 is a reference/threshold word read twice by sub_37074; no direct writer at the exact FFFF180C+0x16 address is identified in the pinned listing.

No XML, ROM, LST, A2L, tooling, Findings or calibration disposition was changed. V17 remains the current XML baseline.

## 2. FFFF1D3E read/consumer inventory

The pinned RAM xref has five UWORD read rows for FFFF1D3E and no direct write row:

| Read PC | Function | Effective address derivation | Immediate effect |
|---|---|---|---|
| 0x38B40 | sub_388B4 | R7 = FFFF1D12; R0 = 0x2C | Read U16 FFFF1D3E, add to U16 FFFF84A6 |
| 0x38B62 | sub_388B4 | R7 = FFFF1D12; R0 = 0x2C | Same fixed offset in weighted branch |
| 0x38B8E | sub_388B4 | R7 = FFFF1D12; R0 = 0x2C | Re-read for the rate/overshoot comparison |
| 0x64476 | sub_5FA70 | R1 = FFFF1D12; R0 = 0x2C | Read word and store it to U16 FFFF8E18 at 0x6447A |
| 0xA87E0 | sub_A8736 | R5 = FFFF1D12; R0 = 0x2C | Read word and add to U16 FFFF849C |

### 2.1 sub_388B4 — internal filtered level

GBR is FFFF9916; a separate pointer R7 is FFFF1D12. The routine reads U16 FFFF84A6 (from U16 FFFF84A4+2), adds the fixed word FFFF1D3E, and passes the resulting candidate into its state update. ROM byte 0x8811 selects the direct/rate-limited branch or weighted blend. The stored state is U16 FFFF9916+0x7C = FFFF9992.

The bounded follow-up in WO65328 establishes FFFF9992 as self-contained staging: this routine reads its prior state and writes its update; no external regulator/actuator consumer was established. Therefore this path confirms an internal level/offset use of FFFF1D3E, not a MAF sensor transfer or fuel-delivery endpoint.

### 2.2 sub_5FA70 — previous-state comparison

This function has GBR=FFFF8E54. R1 is separately loaded with FFFF1D12, and R0 is set to 0x2C before the read at 0x64476. The result is copied into U16 FFFF8E18 at 0x6447A.

The same routine reads the previous U16 FFFF8E18 at 0x61B72. It subtracts that prior state from U16 FFFF849A+4 = FFFF849E, then uses the difference in the bounded comparison/flag path involving ROM UWORD 0x9112 and status byte FFFF9209. This is a previous-state comparison/staging path. It does not connect FFFF1D3E to the PID 0x10 serializer or to a physical sensor.

### 2.3 sub_A8736 — mode-selected state calculation

At 0xA87D8, the routine reads U16 FFFF849A+2 = FFFF849C. It then reads FFFF1D3E at 0xA87E0, adds the two UWORD values, and calls sub_220C0 with a bounded mode index derived from ROM byte 0x8407. The helper result is saturated to UWORD; its high byte is staged at FFFF1054+0x392 = FFFF13E6 (0xA8802). The routine adds that byte to U16 FFFF1054+0x44C = FFFF14A0, clamps, and stores the word at 0xA8816.

The pinned xref has no direct reader of FFFF14A0. This is another internal state calculation, with no proven terminal fuel or MAF endpoint. It does not assign physical units to FFFF1D3E.

## 3. Bounded writer/source status for FFFF1D3E

### Confirmed facts

- Exact direct references in the pinned listing show the five read contexts above and the RAM declaration; no direct store instruction to word FFFF1D3E is identified in the pinned RAM xref.
- The verified GBR=FFFF1D12 functions and their indexed/fixed-offset stores do not contain a store to +0x2C. Their recorded writes target other members, including FFFF1D48, FFFF1D4C, FFFF1D8A, FFFF1D18, FFFF1DB6, FFFF1DE5, and related status fields.
- The known sub_20DCE byte-copy at 0x21234 runs source FFFF1D12 -> destination FFFF1CA8 for 0x6A bytes. It copies FFFF1D3E to FFFF1CD4; it does not populate FFFF1D3E.
- The generic receive parser's bounded destination window from WO65103 starts at FFFF8500, above FFFF1D3E, and so does not account for this low RAM field.

### Stop boundary

This closes the direct reader inventory and the known fixed-GBR / known-copy source checks, but it is not a whole-program proof against every computed pointer, unenumerated memory-copy destination, or external initialization path. Therefore the producer of FFFF1D3E remains UNRESOLVED, not absent.

## 4. FFFF1822 — exact read contract and writer check

GBR=FFFF180C is established in sub_37074. The word is read at exactly two PCs:

- 0x370FC: symbolic UWORD read word_FFFF1822.
- 0x3712A: UWORD read from GBR+0x16, the same effective address FFFF180C+0x16 = FFFF1822.

Both reads occur in sub_37074's computed-level/reference comparison and conditional one-count adjustment before the result is clamped and written to its internal output staging. The value is not passed directly to the OBD serializer as a physical calibration quantity.

The pinned listing and xref do not show a store to FFFF1822. The known functions that establish GBR=FFFF180C are sub_36A26, sub_36E02, sub_37074 and the sub_3723C region beginning at 0x3743A; their observed FFFF180C-relative writes are to other cells. No mov.w store to GBR+0x16 under GBR=FFFF180C is found in those ranges.

This is a bounded direct/GBR result only. Computed-pointer, copy-based or runtime-supplied initialization remains possible. Keep FFFF1822 as an unresolved internal reference word; do not assign an RPM, load, airflow or fuel unit.

## 5. PID 0x10 / MAF interpretation remains unchanged

The copied FFFF1CD4 input is still FFFF1D3E's snapshot image. Its use by sub_3709C, together with FFFF1840 and FFFF1822, contributes to the value written to FFFF84A8. CAN and K-line PID 0x10 then apply ROM multiplier 0x8438=0x5C and serialize the Mode 01 MAF response.

V6 does not connect FFFF1D3E to a physical MAF voltage/frequency input, nor does it establish that FFFF84A8 is a measured sensor transfer. The exact software output is a calculated diagnostic MAF value; the upstream physical source remains unresolved.

## 6. Integrated open boundary

| Item | V6 status |
|---|---|
| FFFF1310 | Producer confirmed in V5 via sub_4B5B0 -> sub_4B94E |
| FFFF1247 | Producer and lookup/gate path confirmed in V4 |
| FFFF12F8 / FFFF1DD2.bit7 | Magnitude and signed add/subtract state confirmed in V4 |
| FFFF124C | Producer unresolved |
| FFFF119C+2*ch | Producer unresolved; V12 sub_5425C attribution superseded |
| FFFF1D3E | Five reads characterized; producer unresolved |
| FFFF1CD4 | Confirmed 0x6A-byte snapshot alias of FFFF1D3E |
| FFFF1822 | Two reference reads characterized; producer unresolved |
| FFFF184C / FFFF848E | Producer mechanism reused from WO65310; physical domain unresolved |
| FFFF1276 -> sub_28794 | Injector timer compare path confirmed; unit/timebase unresolved |
| Physical MAF input / air-mass consumer | NOT ESTABLISHED |
| Injector K / dead-time / base fuel / AFR / lambda | NOT ESTABLISHED |

## 7. Next exact work

1. Continue searching for writers/copy sources to FFFF1D3E and FFFF1822, but keep the direct symbol and fixed-GBR boundaries above as no-repeat evidence.
2. Resolve FFFF124C and the channel-indexed FFFF119C words using actual stores or copy destinations, not matching displacements with unverified GBR.
3. Seek a physical MAF input and a consequential air/fuel-mass consumer; do not infer either from the PID 0x10 response calculation.
4. Keep the injector timer's timebase and physical duration units unresolved until a target clock/prescaler/hardware conversion is established.

WO90233 remains IN_PROGRESS. V17 remains the XML baseline. This is a bounded additive record only, not a whole-program no-producer or no-MAF-sensor finding.
