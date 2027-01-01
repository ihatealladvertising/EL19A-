# EL19A adaptive LTFT writer and dual-channel A/F feedback — V1

**Date:** 2027-01-01  
**Disposition:** Target-side software path closed; additive finding and reconciliation.  
**Target:** Stock VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated listing archive:** EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip; SHA-256 8f88f711a585afd56d0541f56c4bc6bb0a4c57a0d58016258fde5c2f1916cc42.  
**Listing member:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst; SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.  
**Source work order:** WO90393.

## 1. Executive result

The target-side trace resolves the previously open adaptive writer to the typed Bank 1 long-term fuel-trim factor at FFFF1C82. The writer was missed by literal-address scans because it uses a computed base-plus-offset destination and an indexed word store.

- The direct adaptive writer is sub_50888(0), at PCs 0x0508FE–0x050904. Its effective destination is FFFF1C82, computed as FFFF1C78 + 0x0A + 2×0.
- The writer is called every periodic pass by sub_51BF8 at scheduler PC 0x021970. The call chain also performs the learned 8×8 cell lookup, STFT-error qualification/filtering, cell/count updates, scalar-trim learning and rich/lean monitoring.
- FFFF1C82 is the active, typed Bank 1 LTFT factor. It is neutral-initialized to 0x6400 and derives from the learned cell factor at FFFF1C86 plus the secondary learned scalar at FFFFB370, with the neutral offset removed and the supported clamps/reset overrides applied.
- The adaptive path is single-bank in this call chain: sub_51BF8 invokes the adaptive helpers with channel argument r4=0 only. FFFF1C84 remains the inactive Channel-1 slot; it is not a second adaptive LTFT field.
- sub_915A4 is excluded as the adaptive LTFT writer. The earlier “writer unlocated / sub_51E48 is the only resolved writer” conclusion is superseded.
- The second sub_55518 arbitration result is now followed from FFFF33CE through snapshot FFFF33D2 into its Channel-1 calculation and monitor/averaging consumers. This does not create a persistent STFT Bank 2 field at FFFF1C6E.

Frozen identities retained:
- FFFF1C6C = Bank 1 STFT.
- FFFF1C6E = alignment only, not a typed second STFT field.
- FFFF1C82 = typed Bank 1 LTFT.
- FFFF1C84 = inactive Channel-1 slot, not a second typed LTFT field.
- sub_915A4 = not an adaptive LTFT writer.

The conclusions below are static target-code conclusions. No live ECU state, actual learning event, vehicle test or runtime trim transition was observed.

## 2. Two-channel arbitration output and snapshot transport

### 2.1 Producer: sub_55518

sub_55518 spans 0x55518–0x56054 with GBR=FFFF8A34. When GBR+0x3C.bit4 is set, its loop uses r7=0 then 1 and r11=2 at 0x55CFE, processing two channel values through the shared helpers sub_564D4, sub_5611C, sub_55F66 and sub_562D4.

At 0x55EF8–0x55EFE, the routine writes:
- Channel 0 value to U16[FFFF33CC].
- Channel 1 value to U16[FFFF33CE].

### 2.2 Scheduler snapshot: sub_20DCE

At 0x020F5E–0x020F6E, sub_20DCE double-buffers the pair:
- FFFF33CC → U16[FFFF33D0] (Channel 0 / Bank 1 arbitration snapshot).
- FFFF33CE → U16[FFFF33D2] (Channel 1 / unused Bank 2 mirror snapshot).

The load at 0x20F64 is the second word of the pair and is stored to FFFF33D2 at 0x20F6E. It is not a dynamic copy length; the separate FFFFA34C → FFFFA324 snapshot copy uses the fixed immediate length 0x28 in the delay slot at 0x20F72. This preserves the V4 correction to the older V3 misreading.

### 2.3 Resolved FFFF33D2 consumers

**Fuel pulse / feedback path — loc_56B3C, scheduler slot 0x02195C**

At 0x56F00–0x56F68, the Channel-1 path computes from U16[FFFF33D2] and U16[FFFF1C84], subtracts neutral 0x6400, clamps against the endpoint words U16[0x14EEC] and U16[0x14EF0], then applies the factor to ((TP × FFFF1C9A) >> 14) divided by 0x6400. The result is written to U16[FFFF1054+0xEE] = U16[FFFF1142], the Channel-1 trimmed fuel-pulse working value. The paired Channel-0 value is at FFFF1140 (+0xEC).

At 0x57BF8–0x57CE8, the Channel-1 trimmed result is added to its transient/asynchronous fuel term and staged at GBR+0x6C = FFFF8BD0. The resulting Channel-1 ratio is clamped to the 0x4B00–0x7D00 band (75%–125%) using the 0x917E limits, staged at GBR+0x74 and written to U16[FFFF211A], paired with Channel 0 at FFFF2118. This path loops back into sub_55518 at 0x559E4 and 0x55C72.

**Monitor / averaging path — sub_8B98C, scheduler slot 0x021954**

sub_8B944 calls sub_8B98C. At 0x8BDE8–0x8BE14, the routine accumulates U16[FFFF33D2] into U32[FFFF930C+4], then stages the accumulator at U32[FFFF2150+0x08C0] when r8 is nonzero. At 0x8BE80–0x8BEAC it divides by the sample count and writes U16[FFFF2150+0x01F6]. That average is read with the Channel-0 counterpart at FFFF2150+0x01F4 and the corresponding +0x08BC/+0x08C0 values by 0x8C434, 0x8FC16 and 0x8FDB2.

These consumers establish that FFFF33D2 is used in the Channel-1 software calculation and monitor path. They do not establish an independent persistent Bank 2 STFT/LTFT word.

## 3. Actual adaptive writer to FFFF1C82

### 3.1 Why the earlier literal-address search missed it

The writer derives the destination from a base pointer and offset rather than loading the literal FFFF1C82:

- r4 = FFFF1C78 + 0x0A = FFFF1C82.
- r0 = 2 × channel argument.
- For the only adaptive call-chain argument, channel=0, so r0=0.
- The indexed word store at 0x0508FE–0x050904 is mov.w r5,@(r0,r4), opcode 0x0455.
- Effective destination is therefore U16[FFFF1C82].

This is a direct, instruction-level writer identification, not an inference from PID labels, adjacency or the neutral initializer.

### 3.2 Periodic call chain: sub_51BF8

sub_51BF8 is the periodic scheduler task at 0x021970. Its adaptive sequence is:

1. At 0x51C3C and 0x51C42, call sub_503E8 and sub_50940(0). The latter checks the dwell counter using FFFF1054+0x41 against byte_8312 = 3.
2. At 0x51C50, sub_5062C applies the clear/disable state gates involving FFFF9BD4, FFFF34E0 and FFFF357E.
3. At 0x51C56, sub_506A0(0) performs the learned 8×8 lookup using the RPM breakpoints at 0x0ED5D–0x0ED63 and Load/Tp breakpoints at 0x0EBF9–0x0EBFF. The selected cell is held in Keep-Alive RAM FFFFA930–FFFFA9AF (within FFFFA378+0x5B8), bounded to 0x5A00–0x6E00, and staged at FFFF1C86 by the store at 0x5086A.
4. At 0x51C5C, sub_50888(0) computes and writes the current FFFF1C82 factor. Its learned-factor relationship is FFFF1C86 + FFFFB370 − 0x6400, with the stated clamp/reset behavior described below. The actual indexed store is at 0x0508FE–0x050904.
5. At 0x51C62, sub_50990 → sub_513AC processes STFT-error filtering from FFFFB64C into FFFF1054+0x4E/+0x52 and sets qualification flags in FFFF1DBA (FFFF1D99+0x21).
6. At 0x51C68, sub_509D6(0) averages the +0x4E/+0x52 filtered values into FFFF1054+0x7C when (FFFF1DBA & 0xA0) == 0xA0.
7. At 0x51C6E–0x51C7A, sub_50A22(0), sub_50BDC(0) and sub_50C66(0) update the active cell in FFFFA930–FFFFA9AF and the 64-byte cell counters in FFFFA798–FFFFA7D7 (within FFFFA378+0x420).
8. At 0x51C80, sub_50E5E(0) updates the secondary learned scalar U16[FFFFB370] (FFFFB36C+4).
9. At 0x51C86–0x51C8C, sub_5119E(0) and sub_51274(0) perform rich/lean adaptive monitor checks and set/clamp status flags in FFFF1DA1–FFFF1DA3.

The sequence is single-bank: the adaptive LTFT helper calls in sub_51BF8 pass r4=0. No call with channel=1 is made by this updater, so the Channel-1 slot at FFFF1C84 is not adaptively committed by this path.

## 4. Conditions, learning, clamps and reset behavior

### 4.1 Top-level qualification

The sub_51BF8 gate at 0x51C22–0x51C4E requires all of the following:

- !(byte[0x8CC8] & 0x02).
- (byte[0x8CD6] & 0x20) != 0.
- !(U8[FFFF9BC0+0] & 0x02).
- !(U8[FFFF9BC0+1] & 0x01).
- FFFF34C1+0x0C bit 5 set.

The sub_5062C clear/disable gate must also pass. The dwell check requires the counter comparison against byte_8312=3 described above.

### 4.2 Learned 8×8 cell qualification and adjustment

The table cell is updated through the sub_513AC → sub_509D6 → sub_50A22 path only when (FFFF1DBA & 0xA0) == 0xA0. The target gates recorded for this qualification include:

- Warm ECT: U8[FFFF84BA] (FFFF84B4+6) >= 120.
- U16[FFFF1054+0x29C] == 0.
- FFFF1E0C.bit4 == 0.
- The combined state/monitor gates involving FFFF1D7C.bit2, FFFF3628+8.bit7, FFFF1D99+7.bit5, FFFF1E6E, FFFF860D.bit3, FFFF1D12 <= 1, FFFF2150+0x545..+0x547 and FFFF2150+2 (<= 2 against the ROM thresholds at 0x8338 and 0x910A; the latter contains 150).
- The STFT error derived from FFFF1C6C × FFFF33E6 / 0x1F40 is filtered using byte_8B51 = 64 and must satisfy the stable rich/lean window bounded by the ROM threshold words at 0x9078 and 0x907A (values 65285 and 250).

When qualified, the selected cell is stepped using the ROM update parameters at 0x0F056 and 0x8BFA (the first-visit step is 26), scaled by the deviation of FFFF1054+0x7C from neutral 0x6400. Each of the 64 cell values remains bounded to 0x5A00–0x6E00.

### 4.3 Secondary learned scalar FFFFB370

sub_50E5E(0) updates FFFFB370 only when:
- (FFFF1D7C & 0x0C) == 0x0C.
- FFFF3A75+2 == 0.
- FFFF35CB+0x1E.bit5 / the sub_224EC qualification passes.
- FFFF3454+2 satisfies the threshold pair at ROM 0x9160–0x9162 (values 0x1D4C and 0x1C20).

The scalar is also clamped to 0x5A00–0x6E00 (90%–110%).

### 4.4 Final factor clamp and reset-to-neutral

- sub_50888 clamps FFFF1C82 to 0x5A00–0x6E00 when !(FFFF1D7C & 0x08) and U16[FFFF1054+0x2C0] > U16[FFFF1054+0x2C2].
- The active reset override at 0x508E2–0x508FC forces both FFFF1C86 and FFFF1C82 to 0x6400 whenever (FFFF1DDC & 3) == 2 or FFFF34E0.bit0 == 1.
- Volatile initialization sub_51E48 at 0x51E84 initializes FFFF1C82 to 0x6400.
- The Keep-Alive cold-reset route sub_288B4 at 0x288CA → sub_52148 clears the 64 learned cells FFFFA930–FFFFA9AF, their counters FFFFA798–FFFFA7D7 and FFFFB370 to neutral when the standby RAM fails validation or the out-of-range cell check in sub_238DA fails.
- sub_238DA at 0x024F24 validates the Standby/Keep-Alive region FFFFA324–FFFFB614 at startup. sub_51CFC at 0x0297C6 provides the diagnostic/learned-reset route.

### 4.5 Monitoring and retained state

The cell map, 64 cell counters and FFFFB370 scalar are in Standby/Keep-Alive RAM FFFFA324–FFFFB614. They survive ordinary volatile initialization when the retained region passes validation; a cold/reset-invalidated region is re-seeded by the reset route above.

The rich/lean monitor helpers sub_5119E and sub_51274 check FFFFB370 and FFFF1C86 against ROM thresholds at 0x08BF2 (109 and 123) and 0x088F6 (92 and 87), latching status flags in FFFF1DA1–FFFF1DA3 and FFFF1E7C+0x3C.

Mode 01 PID 0x07 directly exposes FFFF1C82. This confirms its diagnostic exposure as the Bank 1 LTFT state; it does not make PID naming the evidence for the writer.

## 5. Feedback into normal fuel calculation

### 5.1 Main Channel-0 fuel pulse path

In the main fuel-pulse path beginning at loc_56B3C (scheduler slot 0x02195C), the Channel-0 snapshot U16[FFFF33D0] and active Bank 1 LTFT U16[FFFF1C82] feed the total A/F correction-factor stage. That factor is applied to the TP/reference term ((TP × FFFF1C9A) >> 14) and produces the Channel-0 trimmed pulse working value U16[FFFF1140] (FFFF1054+0xEC), with the associated downstream value at FFFF11EA. The transient/asynchronous fuel merge at 0x57BE6–0x57CEE produces FFFF8BCE and effective feedback ratio FFFF2118, clamped to 0x4B00–0x7D00, which feeds back into sub_55518 at 0x559E4 and 0x55C72.

The original supplied note's inline code equation for the composite Channel-0 factor was empty. This report therefore records the established input, factor stage and sinks without reconstructing or inventing the omitted exact expression.

### 5.2 Channel-1 calculation

The second snapshot value FFFF33D2 enters the separate Channel-1 calculation described in §2.3. FFFF1C84 is read as its Channel-1 slot input but is not updated by the single-bank adaptive LTFT call chain. The resulting software value flows through FFFF1142, FFFF8BD0 and FFFF211A. This is a channel-specific working path, not proof of a second persistent LTFT bank.

### 5.3 Fuel-flow / consumption integrator

sub_706B6 at 0x706B6–0x70750, followed by sub_70620, computes:

(((TP × FFFF1C9A) >> 17) + FFFF1C80) × (FFFF1C6C + FFFF1C82 − 0x6400) / 0x6400

The result is staged at U32[FFFF1590] (FFFF1054+0x53C), then consumed by sub_70620 at +0x53A and +0x3AC and downstream OBD/fuel monitors including 0x9D30C and 0xA075E. This is a direct target-side feedback dependency on the Bank 1 STFT and LTFT factors.

### 5.4 Diagnostic cross-readers

Additional FFFF1C82 readers are at 0x7C6BE, 0x7C7F8, 0x7CD20, 0x7E902, 0x7F370, 0x93618 and 0x94438. FFFFB370 is additionally read at 0x741E2, 0x7CDE8 and 0x7CE52.

## 6. Reconciliation with prior A/F records

This report supersedes only the former open boundary around the adaptive LTFT writer and the second arbitration word's unresolved consumer detail. It does not rewrite or invalidate the historical reports.

- V4 (EL19A_AF_SNAPSHOT_CONSUMERS_AND_LTFT_WRITER_BOUNDARY_V4) correctly established FFFF33CE → FFFF33D2 transport and two reader families, but stated that only the neutral initialization wrote FFFF1C82 and that the adaptive writer remained unlocated. That writer conclusion is superseded.
- V5 (EL19A_LTFT_WRITER_SEARCH_AND_SUB915A4_CALLER_ADJUDICATION_V5) withdrew sub_915A4 as a proven updater. That exclusion is retained; sub_915A4 is not reinstated.
- V6 (EL19A_LTFT_COMPUTED_POINTER_WRITER_AUDIT_V6) bounded 94 direct-base sites and correctly excluded the FFFF1C78+0x0E indexed store to FFFF1C86. It did not resolve the separate sub_50888 indexed store to FFFF1C82. Its “adaptive writer unlocated” conclusion is superseded by this trace.
- Earlier literal xref and direct-base negatives remain valid within their stated populations; the missed writer is explained by its dynamic base-plus-offset effective address and channel-indexed store.

## 7. Confidence, limits and no-repeat boundary

**High confidence / instruction-verified:** effective address of the FFFF1C82 store; sub_51BF8 call sequence; channel argument zero; learned map/scalar writer chain; neutral initialization and reset overrides; principal qualification/clamp conditions; Keep-Alive retention route; PID 0x07 exposure; and the stated fuel/monitor consumers.

**Still not claimed:** live runtime cell movement, a real-time learned-factor value, the cadence in seconds of each scheduler task, physical units for the internal correction factors, physical fuel-pulse duration, AFR/lambda conversion, injector dead-time interpretation, channel-to-injector/pin mapping, or vehicle/ECU behavior.

**No-repeat:** do not repeat the literal FFFF1C82 scan, 94-site FFFF1C78 direct-base audit, or sub_915A4 caller adjudication as if they remained open. Reopen only if new target evidence contradicts the exact indexed-store/effective-address trace recorded here.

## 8. Publication boundary

No ROM bytes, LST, A2L, calibration values, V23/V24 XML/XDF, workbook, scanner/tooling, live ECU state or vehicle hardware were changed or tested. No physical AFR, lambda, fuel-mass, injector-time or electrical conversion is introduced. This is static software-path evidence and findings integration only.
