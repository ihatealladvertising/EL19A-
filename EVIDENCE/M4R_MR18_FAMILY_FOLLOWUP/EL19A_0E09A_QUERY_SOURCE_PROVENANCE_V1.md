# EL19A 0x0E09A / 0x0EBE8 Query-Source Provenance — v1

**Disposition:** TARGET QUERY SOURCE PATH ESTABLISHED THROUGH A PERIODIC BLOCK SNAPSHOT; UPSTREAM DERIVED BYTE HAS A PID $43 ABSOLUTE-LOAD ASSOCIATION, BUT ITS ENGINEERING UNITS REMAIN UNRESOLVED.  
**Target:** VERSA f501.bin, SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.  
**Related records:** WO90029, WO90030, WO65220, WO65248, WO70085, WO64894, WO65036.

## 1. Exact target vector and M4R donor coincidence

The target ROM axis is AX-0E09A-1-8 at 0x0E09A, eight UWORD BE values:

[0, 32, 64, 96, 128, 160, 192, 224].

It indexes the eight-point UWORD BE curve 0x0EBE8.

The WO90029 pairwise comparison found exact numeric-vector equality with these donor AXIS_PTS declarations:

- M4R-746: ldp_tco_ip_nr_mpl at 0xA0022F0C.
- M4R-712: ldp_tco_ip_nr_mpl at 0xA0027258.

Both donor A2Ls associate the axis with input quantity tco and unit °C, in the ignition successive-spark table family. The raw vector is an exactly regular arithmetic grid with step 32. Although equality is exact, the sequence is not a discriminative nonlinear breakpoint signature by itself.

The crosswalk correctly retained these rows as exact structural matches and did not promote donor semantics. The target-side provenance below makes transfer of the donor TCO/Celsius label unsupported.

## 2. Target caller and query register — correction of the earlier attribution

Function sub_4DAB0 sets GBR to FFFF8498 at 0x4DABE–0x4DAC0.

- 0x4DAD4 reads byte @(2,GBR): U8[FFFF849A] into R0.
- 0x4DAD6 zero-extends R0 into R6.
- The first lookup at 0x4DB0C uses table 0x0EBD8 / axis 0x0E092.
- R6 remains unchanged through this first lookup and the intervening setup.
- 0x4DB12 loads table 0x0EBE8; 0x4DB18 loads axis 0x0E09A.
- 0x4DB1A calls sub_22EFC with R6 still containing U8[FFFF849A].

The helper contract is explicit: sub_22EFC performs extu.b R6,R5 at 0x22F02 and uses that byte as the search query in the 8-point axis helper. Therefore:

**Target lookup query for 0x0EBE8 / 0x0E09A = UBYTE[FFFF849A].**

The earlier statement attributing this query to FFFF85A9 was incorrect. At 0x4DB16, FFFF85A9 is read into R0, not R6. That separate R0 value is used later in arithmetic; it does not replace the query register.

## 3. Exact update path for FFFF849A

### 3.1 Periodic state-update context

sub_20DCE is called by INT_TRAPA62 at 0x250A6–0x250AA, within the handler's repeated service loop. The handler polls a status bit at FFFF8634+0x0D before the call. This is a runtime snapshot/update path, not a direct ROM calibration axis initialization.

Within sub_20DCE, the second sub_2245C call at 0x20E36 is prepared as follows:

- 0x20E1E: R14 = FFFF8494.
- 0x20E26: R2 = R14 = FFFF8494.
- 0x20E28: R1 = R14 = FFFF8494.
- 0x20E2A: add 6 to R1 → FFFF849A (destination).
- 0x20E2E: add 0x10 to R2 → FFFF84A4 (source).
- 0x20E36: call sub_2245C.
- Delay slot 0x20E38: R0 = 0x0A (copy length 10 bytes).

The helper's entry contract is R2=source, R1=destination, R0=length. At 0x22466 it computes end pointer R4=R2+R0; its byte-copy loop reads through R2 and writes at R1, with four-byte blocks and a short final block. Thus the byte at source offset zero, U8[FFFF84A4], is copied to destination offset zero, U8[FFFF849A]. The overall snapshot copies ten bytes FFFF84A4–FFFF84AD to FFFF849A–FFFF84A3.

This reconciles the apparent contradiction in WO70085 and earlier direct-store scans: the scans correctly found no direct literal, displacement, register-indexed or GBR-relative store instruction to FFFF849A, but the block-copy helper writes it indirectly. The direct-store negative does not exclude a call-mediated memory copy.

### 3.2 Source-byte producer — FFFF84A4 (corrected by WO90033)

The previous v1 attribution of the PC 0x3798E writer to sub_3723C was an index/function-span error. The pinned listing and WO65128 establish that PC 0x3798E is inside the distinct ISR entry loc_37424, reached from vector-table entry 0x21750. The loc_37424 prologue begins at 0x37424 and its epilogue returns at 0x379A4. The separate sub_3723C routine ends at 0x373D4.

The source-byte calculation at the end of loc_37424 is:

| PC | Exact operation | Proven state |
|---|---|---|
| 0x3796C | Load literal pointer 0x97F4 into R6 | R6 = ROM address 0x97F4 |
| 0x3796E–0x37978 | Shift/move R5 through R1 | R1 = R5 × 128 |
| 0x37974 | mov.w @R6,R2 | R2 = ROM UWORD[0x97F4] = 0x78C2 (image bytes 78 C2; WO65163) |
| 0x3797A | JSR sub_21BE4 | Calls the unsigned-division helper |
| 0x3797C | JSR delay slot: extu.w R2,R0 | Executes before helper entry; R0 = 0x78C2 |
| helper entry | sub_21BE4 | R0 = 0x78C2 divisor; R1 = 128 × R5; helper result returns in R0 |
| 0x3797E–0x3798A | Unsigned-byte ceiling check/clamp | Helper result is limited to 0xFF and staged in R6 |
| 0x3798C–0x3798E | Load FFFF84A4; store byte | U8[FFFF84A4] = capped helper result |

The delay-slot distinction matters: 0x3797C is not a post-return normalization. On SH-2, the instruction in a JSR delay slot runs before the callee begins. R2 was loaded with the ROM divisor at 0x37974, so the delay slot places that value into R0 before sub_21BE4 executes. The value reaching the helper is formed by an unsigned-division routine from the two verified operands above.

R5's upstream producer and physical meaning are not established by this trace. The CAN Mode 01 PID $43 serializer reads the same byte and emits a doubled two-byte representation under its gate, but this consumer-side diagnostic association does not establish the source byte's engineering units or identify the physical purpose of curve 0x0EBE8.

Therefore the verified source chain is:

R5 (upstream source/domain unresolved), scaled by 128 into R1
+ ROM UWORD[0x97F4] = 0x78C2 loaded into R2 and copied to R0 by the JSR delay slot
→ sub_21BE4 unsigned-division result in R0
→ cap to 0xFF
→ U8[FFFF84A4] written by loc_37424 at 0x3798E
→ 10-byte snapshot copy in sub_20DCE
→ U8[FFFF849A]
→ R6 query for curve 0x0EBE8 / axis 0x0E09A.

No physical conversion or donor semantic follows from this arithmetic.

## 4. Independent diagnostic use of the exact source byte

WO65248 establishes that the same U8[FFFF84A4] is read by the CAN Mode 01 PID $43 handler in the sub_B89FE region:

- PID $43 selection at 0xB9AC4.
- If FFFF860D.bit5 is set, read U8[FFFF84A4] at 0xB9AEE.
- 0xB9AF0–0xB9AF2 compute 2 × U8[FFFF84A4].
- 0xB9AFA–0xB9B12 emit the high and low bytes of that doubled value.
- If the gate is clear, the handler emits zero.

The existing OBD PID map labels PID $43 as Absolute Load and associates the two-byte response formula (256*A+B)*100/255. Thus FFFF84A4 is demonstrably an input to the PID $43 Absolute Load response encoding, and its doubled-byte representation is shared with this target query via the block snapshot.

This is stronger target-side context than the M4R TCO label. It supports describing FFFF849A as a snapshot of a quotient-derived, PID-$43-Absolute-Load-associated byte. It does **not** prove that the byte's engineering value is a percentage, nor does it establish the intended physical meaning of the 0x0EBE8 calibration or its output.

WO65248 also notes a second consumer at 0x0A0F2 that derives min(2 × U8[FFFF84A4], 255), independently confirming the byte's use as a normalized query/input value. That curve's physical semantics are outside this bounded task.

## 5. First consequential consumer of the 0x0EBE8 result

The second sub_22EFC call returns its result in R0.

- 0x4DB1C zero-extends R0 into R6.
- 0x4DB1E copies R0 into R2.
- 0x4DB32 multiplies the second-lookup result in R2 into an arithmetic product that also includes the first lookup result and the separate FFFF85A9-derived operand.
- Subsequent gated calculations include another lookup (table 0xA652 / axis 0xE2A1).
- 0x4DC1E stores the combined word result to FFFF1C78+0x14 = FFFF1C8C.

This proves the 0x0EBE8 result participates in a downstream calculation and reaches an internal staged word. It does not identify FFFF1C8C as a final actuator, engine-load, fuel, ignition, or other physical output.

## 6. Semantic disposition of the exact M4R match

The donor and target raw breakpoint values are exactly equal. However:

- The donor axis is declared tco / °C.
- The target query is a UBYTE snapshot copied from FFFF84A4, a quotient-derived byte used by PID $43 Absolute Load serialization and a separate normalized map query.
- The exact axis vector is a regular sequence with a constant step of 32.
- The target curve's output is combined with other map and state inputs and reaches internal word FFFF1C8C; its physical effect remains unresolved.

Consequently, the exact raw match is a structural coincidence / review lead, not a target coolant-temperature mapping. Do not transfer tco, Celsius, donor function names or any M4R conversion to EL19A 0x0E09A or curve 0x0EBE8.

## 7. Corrections and no-repeat boundary

This report supersedes the older bounded-negative statements that treated FFFF849A as having no producer:

- WO70085's direct-store scan still accurately reports no direct store instruction to FFFF849A, but its overall producer boundary missed the block copy at sub_20DCE@0x20E36.
- WO64894 and WO65036 left the FFFF849A writer unresolved before the block-copy evidence was surfaced.
- WO65220 establishes the exact 84A4→849A copy and runtime update context.
- WO65248 establishes the 84A4 source-byte writer and PID $43 association.
- WO90029/WO90030 correction addenda identify the correct query register R6 = U8[FFFF849A] and distinguish FFFF85A9 in R0.

No repeated exhaustive direct-store scan, RAM census, shared xref regeneration, or parser work was performed.

**Remaining unresolved:** engineering-unit semantics and update cadence of the quotient-derived FFFF84A4 byte; physical purpose of the 0x0EBE8 curve; physical role of FFFF1C8C and its downstream consumers.

**No ROM, LST, target axis vector, query register, calibration address register, calibration XML, donor A2L/calibration input, shared index, or tooling was modified.**


## WO90033 erratum — writer boundary and JSR delay slot

The 0x3798E writer is inside ISR entry loc_37424 (vector 0x21750), not sub_3723C. The JSR at 0x3797A enters sub_21BE4 with R0=0x78C2 and R1=128×R5 because 0x3797C is the JSR delay slot. The helper's result is returned in R0, capped to 0xFF, and written to FFFF84A4. R5's upstream producer and physical meaning remain unresolved. See EL19A_0E09A_WRITER_ERRATUM_V1.md for the detailed instruction table. The M4R TCO/Celsius match remains structural-only.

## 2026-12-30 query-register correction — JSR delay-slot chronology (supersedes the 0x0EBE8 query attribution above)

The earlier trace treated the 0x4DB1C instruction as if it executed after the second lookup returned. That ordering is incorrect. The JSR to sub_22EFC is at 0x4DB1A, so 0x4DB1C is its delay-slot instruction and executes BEFORE the callee begins.

Correct caller sequence:

1. 0x4DAD4–0x4DAD6 reads U8[FFFF849A] into R6. This is the query for the first lookup, table 0x0EBD8 / axis 0x0E092, called at 0x4DB0C.
2. 0x4DB16 reads U8[FFFF85A9] into R0.
3. 0x4DB18 prepares axis 0x0E09A.
4. 0x4DB1A calls sub_22EFC for table 0x0EBE8 / axis 0x0E09A.
5. 0x4DB1C, the JSR delay slot, zero-extends R0 into R6 BEFORE the helper executes. At helper entry, R6 therefore contains U8[FFFF85A9].
6. The helper consumes R6 as its UBYTE query at 0x22F02.
7. 0x4DB1E executes after return and copies the lookup result in R0 to R2 for the downstream product.

Correct disposition: 0x0EBD8 queries U8[FFFF849A]; 0x0EBE8 queries U8[FFFF85A9]. The earlier statement that R6 remains FFFF849A through the second call, and the associated assignment of FFFF85A9 as a separate post-query operand, is superseded.

The FFFF849A producer chain remains valid for that first lookup and other consumers: the ten-byte snapshot copies FFFF84A4..FFFF84AD to FFFF849A..FFFF84A3. It must not be reused as the 0x0EBE8 query source.

U8[FFFF85A9] itself is target-derived as min(U16[FFFF8596] >> 7, 255). U16[FFFF8596] is formed from a gated reciprocal path using 48,000,000 / U32[FFFF85E4]; FFFF85E4 is based on an input-capture difference. The timer channel/tick rate and physical event-to-RPM conversion remain unresolved. Donor mLKUBN at 25 rpm/count is therefore a plausible numeric analogue, not yet an unconditional target RPM conversion. The exact vector match to M4R ldp_tco_ip_nr_mpl remains a structural coincidence; do not assign Celsius/TCO.

See CONTROL/WO90232.md (Action C / WO65181 query producer), EVIDENCE/EL19A_V23_KF7_312_3A27_PROVISIONAL_LABEL_APPLICATION_2026-12-25.md, FINDINGS/records/FND-000088.md, and REFERENCE_POOL/target_metrology_register_v2.tsv.

No ROM, calibration XML/XDF, query vector or calibration values were changed by this correction.

## 2026-12-30 RPM-domain closure — supersedes earlier 'capture state / RPM unproven' wording

The query-source chronology above remains correct: 0x0EBD8 at 0x4DB0C uses U8[FFFF849A]; 0x0EBE8 at 0x4DB1A uses U8[FFFF85A9], transferred R0→R6 in the JSR delay slot at 0x4DB1C before sub_22EFC executes.

The physical RPM domain is now closed by independent target evidence in EVIDENCE/EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md (WO90232 Action C), not by the reciprocal constant alone. OBD PID 0x0C at 0xB905E..0xB906C evaluates U16[FFFF85DA] at 0.25 RPM per response bit; the same source path establishes U16[FFFF85DA] = U16[FFFF8596] >> 6 = 12.5 RPM/LSB. Consequently U16[FFFF8596] is 0.1953125 RPM/LSB and:

    U8[FFFF85A9] = min(U16[FFFF8596] >> 7, 255) = 25 RPM/count (capped at 6375 RPM)

Therefore the 0x0E09A raw axis [0,32,64,96,128,160,192,224] is target-proven at [0,800,1600,2400,3200,4000,4800,5600] RPM. The donor mLKUBN/COMP_0000 x25 RPM declaration independently corroborates this target scale. WO65181's earlier caution remains correct that the 48,000,000 reciprocal by itself does not prove a timer tick/RPM unit; the separate PID-0C calibration supplies the missing physical scale.

**Current disposition:** promote the query axis to Axis_RPM_x25; keep 0x0EBE8 Z cells Raw_UBYTE. The donor 1/64 Z conversion remains a fixed-point hypothesis and is not promoted. The reconciled V24 preview XML now carries the target-proven RPM axis; its existing workflow regenerates the paired XDF and manifest. This correction does not change any ROM or calibration cell values.