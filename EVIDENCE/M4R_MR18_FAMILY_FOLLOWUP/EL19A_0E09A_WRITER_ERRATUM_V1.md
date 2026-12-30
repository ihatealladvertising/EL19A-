# EL19A 0x0E09A / 0x0EBE8 Producer Attribution Erratum — WO90033

**Disposition:** CORRECTED TARGET SOFTWARE PROVENANCE; PHYSICAL UNITS REMAIN UNRESOLVED.  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Corrections

Two earlier descriptions in the 0x0E09A/0x0EBE8 trace are corrected:

1. **Writer function context:** the instruction at 0x3798E is inside ISR entry loc_37424, reached by vector-table entry 0x21750. The loc_37424 prologue begins at 0x37424; its return is at 0x379A4. The separate sub_3723C routine ends at 0x373D4. The WO65118 xref's enclosing-function label sub_3723C at 0x3798E is incorrect; the raw store instruction and effective destination FFFF84A4 are correct.
2. **JSR delay slot:** 0x3797C is the delay-slot instruction of the JSR at 0x3797A. It executes before entry to sub_21BE4. It is not a post-call conversion.

## 2. Exact byte producer in loc_37424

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

## 3. Complete target query path

1. sub_20DCE is called from INT_TRAPA62. At 0x20E36, sub_2245C copies ten bytes from FFFF84A4 to FFFF849A (R2 source, R1 destination, R0=10 in the JSR delay slot). The first copied byte is U8[FFFF84A4] → U8[FFFF849A].
2. sub_4DAB0 sets GBR=FFFF8498 and reads U8[FFFF849A] at 0x4DAD4; 0x4DAD6 zero-extends it into R6.
3. R6 remains the query input for sub_22EFC at 0x4DB1A with table 0x0EBE8 and axis 0x0E09A.
4. The separate read of U8[FFFF85A9] at 0x4DB16 goes into R0; it is not the lookup query.

The exact target axis values [0,32,64,96,128,160,192,224] remain numerically identical to the M4R ldp_tco_ip_nr_mpl donor axes. However, the target axis is searched using a snapshot of the capped quotient-derived source byte described above. The match remains a **structural grid coincidence**, not a coolant-temperature mapping. Do not transfer the M4R tco name, Celsius unit or conversion.

The source byte also appears in the CAN Mode 01 PID $43 response encoding (doubled and serialized as two bytes). That is a shared diagnostic/software consumer relationship, not proof that the raw byte is a calibrated percentage or that the 0x0EBE8 curve represents absolute load.

## 4. Superseded statements

- Any statement that PC 0x3798E belongs to sub_3723C is superseded by the loc_37424 ISR boundary.
- Any statement that 0x3797C executes after sub_21BE4 is superseded; it is the JSR delay slot and supplies R0 before the callee begins.
- WO65884's observation that R2 contains ROM UWORD 0x78C2 at the call remains correct; its claim that R0 is unchanged at helper entry is superseded.
- The query source remains R6=U8[FFFF849A]. The M4R TCO/Celsius correspondence remains structural-only.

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