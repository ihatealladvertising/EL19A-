# EL19A / MR18 / MR20 Four-Loop Signal-Path Atlas — V1 (shared-RAM correction)

**Parent WO90271 status: IN_PROGRESS.** **Scope: RECORD_ONLY.** This is an integrated checkpoint across four bounded child investigations, with new bidirectional shared-RAM def-use corrections. It is not a completed engine-management atlas and makes no ECU/engine compatibility claim.

## Target and source identity
Pinned target: VERSA f501.bin / EL19A / MR18DE / FID 8CMCKRN5 / SH705822N / 1MiB. Source/container/decoded SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a. Pinned annotated SH-2 listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

The combined register retains independent identities for EL19A, EL13A, 8W83B, the unverified 512KiB EE310 source, the five WO90270 DAT applications BB13D/9AH3E/4ME6B/9SA1A/3HN8A, Qashqai 1TRKH1HN6 and both distinct 14ME6B revisions. The five DATs share dat.zip container SHA-256 b7e9804fe1663486fde61167c6803014c8fbb0116ffe78f05fc65b5115a23c9e; each member SHA, decoded hash, raw FID, FID offset, CPU and size are carried separately. Qashqai and both 14ME6B source ZIP hashes are unresolved because they were absent from the WO90270 artifact. Do not conflate Qashqai 1TRKH1HN6 with historical 1TRKH1HN. EE310 remains source-only/unverified and is not a code-semantic vote.

## Integrated loop findings

### Loop 1 — NTC / sensor conditioning
AN27 channel 0x1B -> U16[FFFF17B4] -> U8[FFFF8588] -> 0x0F406 -> FFFF84C1 is target-proven. The filtered/slew/failsafe-managed direct curve result is rescaled by sub_35570 into FFFF84BF. A seven-byte snapshot maps FFFF84BF -> FFFF84B8 and FFFF84C1 -> FFFF84BA. FFFF84B8 is the normalized AN27 coordinate (°C = byte*0.625−40); FFFF84BA is the direct curve representation (°C = byte−50). They are related but not interchangeable.

The 0x0E9BC readers at 0x37F2E/0x37F74/0x28BBC consume FFFF84BF (rescaled AN27), not an AN31/IAT value as the original V1 report incorrectly said. AN31 channel 0x1F is a separate path to FFFF84BC. The 0x0A452 lookup uses Y=FFFF85A4 (RPM/400 floor bucket) and X=FFFF84BA (direct AN27 curve byte), with result FFFF130B -> generic scheduler state FFFF16FC/16DC/16F0/1700. No idle/spark/coil actuator identity is established. 0x0FEE0 remains positively identified as ETC throttle-target conditioning, not MAF.

### Loop 2 — Fuel / injector scheduling
0x0AC62 and 0x0ACE2 are separate 8×8 UBYTE tables called at 0x96300/0x9632E. The helper axes named 0x0F226/0x0F22E are runtime RAM breakpoint vectors, not fixed ROM axes; target crosswalk sources the Y vector from FFFF83FA and the X vector from FFFFA074. Y/R5 query is U8[FFFF85A4] (known-path RPM/400 bucket); X/R6 is a caller-stack byte derived from U16[FFFF8494]. The earlier V1 reference to U16[FFFF84A0] was incorrect: the effective operand at 0x962D8 is FFFF8494. Results stage at FFFF2150+0x920; sibling 0x0ACA2/0x0AD22 calls stage at +0x921. These are internal result slots, not proven fuel, AFR or injector-pulse quantities.

Juke mMTEX1/mMTEX2 and 4°C units remain donor hypotheses. The table naming discrepancy remains functionally unresolved. 0x0EB78 immediate reader/stores, 0x0F0AA zero-vector arithmetic and 0x105FC/0x1061C conditional lookup stores are recorded. The existing injector sink is separate: FFFF119C -> sub_4A784 -> FFFF126E -> sub_543CC -> FFFF1276 -> sub_28794 -> ATUII FFFFF640+2*channel. Its producer is unresolved; none of the new candidate tables has been causally joined to the injector output.

### Loop 3 — Ignition / spark / dwell
The established terminal path remains sub_470CC -> U8[FFFF85CB] -> sub_27720 -> FFFFF5C0, reused from WO90228. Candidate tables 0x0E19C/0x0E1B7, 0x0E2ED and 0x0E434 reach intermediate states/local arithmetic; no proven def-use join reaches FFFF85CB or the coil timer.

U16[FFFF85B2], used by the paired 0x9C2E/0x9DAE lookup, is the periodic sub_20DCE snapshot of U16[FFFF85DA]. The source word has target PID-0C scaling of 12.5 RPM/LSB on the unsaturated response path. This proves RPM provenance for the source, but not a universal consumer multiplier or timing-map semantics. U8[FFFF85A4] is a separate byte query (floor RPM/400), not interchangeable with UWORD FFFF85B2/FFFF85DA. Coil timer peripheral/channel/clock/polarity and physical pin/driver remain open.

### Loop 4 — ETC / torque / airflow / IVT
0x0FEE0 is a throttle target transfer/filter compared with actual TPS. 0x10206/0x10CC2 are APS progression/blending paths toward FFFF1000. 0x10954 participates in a 0x8000-centred torque ceiling; no Nm scale is proven. 0x10ECA/0x10EAA produce the envelope field FFFF345E through sub_7004E/sub_6FF48.

The 0x104EC reader in sub_703A8 is bounded: the routine separately reads FFFF345E at 0x703C8 for a 0x0BB56/sub_22D30 lookup, and reads U16[FFFF84D4+0x16] = FFFF84EA at 0x703EA as the query for 0x104EC/sub_22F54 at 0x703EE. The 0x104EC result is staged at FFFF2150+0x398. FFFF345E and FFFF84EA are separate inputs; the earlier implication that 0x104EC directly wrote FFFF3454+0x1E is withdrawn.

WO90232 V21 establishes a 0x60-byte periodic copy from FFFF8534 to FFFF84D4, so source U16[FFFF854A] mirrors to query U16[FFFF84EA] at offset +0x16. Three target service-handler writers of FFFF854A are resolved: sub_B133A (dispatch key 0x5080; source pair FFFF2FE3/2FE4; sentinel FFFF -> zero, otherwise sub_21AC0(input,10)); sub_B13BC (key 0x5000; source pair FFFF3029/302A; sub_21AC0(input,10)); and sub_B1CA4 (key 0x6A80; source pair FFFF30BF/30C0; sentinel FFFF -> zero, otherwise sub_21AC0(input,10)). All stores are UWORD to FFFF8534+0x16 = FFFF854A under their own status gates.

A separate control-state consumer also reads FFFF854A: sub_35E28 calls sub_360C8 when FFFF8399.bit3 permits the path. sub_360C8 applies a threshold at 0x14 and a 15:1 history filter with a one-count step adjustment, storing the filtered UWORD at FFFF856A. Its return is scaled with sub_21BE4(10*filtered,25) and stored through sub_3615A at FFFF8492. sub_36166 separately converts FFFF856A by 20 with a 0xFF cap into FFFF8490/FFFF8591. sub_35F38 and sub_3661A consume FFFF8591 in local status/monitor state and accumulators at FFFFA34C+0x04, +0x18 and +0x20. This proves an active software control-state path from the service-fed FFFF854A value, but it does not identify the physical meaning of the source byte pairs or reach a final injector, spark, throttle-motor, IVT, or other actuator endpoint. It also does not establish freshness/cadence of the FFFF854A->FFFF84EA periodic mirror at the 0x104EC lookup. No oil/coolant/torque physical label is promoted. 0x10AF4/0x10B14 query×lookup arithmetic to GBR+0x374 is proven, but control contract open. 0x10A84/0x10AA4, 0x10266 and 0x1109A remain partial/unclosed. No throttle H-bridge/PWM endpoint or commanded/measured IVT phase route is established.

## Cross-loop shared-RAM def-use
- **FFFF85A4:** known path U16[FFFF85DA] -> U16[FFFF85CE] -> U8[FFFF85CC] -> periodic sub_20DCE mirror -> U8[FFFF85A4]. Mode 01 PID-0C gives U16[FFFF85DA] = 12.5 RPM/LSB on unsaturated response; target formula for 85A4 is min(85DA>>5,255) = floor(RPM/400), saturated at 255. The complete producer set for 85CC and global freshness/precedence remain unclosed.
- **FFFF85B2:** periodic sub_20DCE mirror of U16[FFFF85DA], source +0x16 to destination +0x16. RPM provenance at the source is proven; each downstream reader's multiplier remains caller-specific.
- **FFFF84B8 / FFFF84BA / FFFF84BF:** AN27 0x0F406 result FFFF84C1 is filtered and rescaled by sub_35570 to FFFF84BF. The seven-byte mirror maps BF->B8 and C1->BA. B8 is normalized temperature; BA is direct curve value.
- **FFFF2150 staging:** AC62/ACE2 stage at +0x920; ACA2/AD22 at +0x921. Internal calculation staging only.
- **FFFF345E / FFFF84EA / FFFF854A:** 10ECA/10EAA envelope feeds FFFF345E, later used by the separate 0x0BB56 path in sub_703A8. FFFF84EA is the independent query to 0x104EC and is mirrored from FFFF854A by the 0x60-byte FFFF8534->FFFF84D4 copy. Three dispatcher-selected target routines write FFFF854A from FFFF2F00 byte pairs, and a separate sub_360C8 path filters FFFF854A into FFFF856A then derives FFFF8492/FFFF8490/FFFF8591 and local FFFFA34C accumulators. Software provenance/consumer paths are proven; physical source-field identity and periodic-copy freshness remain open, with no actuator endpoint established.

## Donor and compatibility discipline
All 1TV1B, V6, DAMOS, MR20 and M4R names/scales/units/axes remain DONOR_HYPOTHESIS_ONLY without the particular image's reader, query producer, transforms, branch and consumer path. Exact payload identity and Pearson correlation are calibration-data relationships, not functional identity. M4R remains cross-architecture and hypothesis-only. Hardware/control, firmware, calibration and operational vehicle compatibility are separate layers; WO90270's table/function matching remains semantic_identity_proven=false.

## Unmet parent acceptance
1. EL19A/EL13A × BB13D/9AH3E 2×2 semantic twin matrix is not complete.
2. The 114 table-root / 99 active-axis census, 84/99 overlap, 45/99 all-six check and proposed shared-query groups have not been independently reproduced in this checkpoint.
3. Per-image MR20 SH-2 reader/query/sink traces remain outstanding; exact payload matches do not prove code semantics.
4. Hardware boundaries remain open: ADC mux/reference/trigger/pin; CKP/CMP capture/decoder; injector/coil timer channel/clock/polarity/PFC/pin; ETC motor driver/PWM/pin; IVT command and measured cam feedback.
5. Qashqai source archive identity and both 14ME6B source ZIP hashes remain unresolved.
6. Continue source-first and sink-first expansion beyond known calibration candidates.

## Child artifacts
WO90272 NTC; WO90273 Fuel; WO90274 Ignition; WO90275 ETC/Torque/Airflow/IVT. Each has a matching Markdown report and TSV register; the parent TSV is rebuilt from the corrected child ledgers.

## Provenance
Pinned EL19A LST SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; target ROM SHA bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
WO65056 closed AN27 provenance; WO90232 axis/query report SHA e5c23d359b57ce4aaa12108e787f064b3c5e6826; WO90245 writer precedence SHA baa89ddbeff270488e1e03583b610c247c6abac1.
WO90228 V14 SHA 60a105d3f9607301b4f68f6f9f2c0272e4c7db5a; WO90233 injector sink SHA effc6f006c1e4a52389a4fb3567aa313d6ea9d05; ETC batch report SHA 2d8658d80f75ae593d82a2616873e5c9cdafe28b and TSV SHA 38199a7cfa18bc5150c5fd255366b48524ae374f.
WO90270 artifact ID 16584113064; ZIP SHA adc0393dd80717d7e149204bd39d9a96a2bc066d8967e7ea806bddd5f370787c; dat.zip SHA b7e9804fe1663486fde61167c6803014c8fbb0116ffe78f05fc65b5115a23c9e.

**Disposition:** parent and children remain IN_PROGRESS. This is a bounded shared-RAM correction checkpoint, not full acceptance or an engine compatibility claim.