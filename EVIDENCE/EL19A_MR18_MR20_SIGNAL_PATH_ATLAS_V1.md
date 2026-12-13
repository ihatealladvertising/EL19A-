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

WO90232 V21 establishes a 0x60-byte periodic copy from FFFF8534 to FFFF84D4, so source U16[FFFF854A] mirrors to query U16[FFFF84EA] at offset +0x16. The pinned target record dispatcher walks 30 four-byte service records at FFFF9A66 and selects handlers by the UWORD in record bytes +2/+3: 0x5080 -> sub_B133A, 0x5000 -> sub_B13BC, and 0x6A80 -> sub_B1CA4. The writers assemble source pairs FFFF2FE3/2FE4, FFFF3029/302A and FFFF30BB/30BC respectively (the last source is FFFF30BB/30BC because word_B1D9A = 0x01BB, correcting the earlier FFFF30BF/30C0 address). All store UWORDs at FFFF8534+0x16 = FFFF854A after separate FFFF8399/FFFF839E/ROM[0x8AF5] gates; valid inputs are divided by ten through sub_21AC0, with 0xFFFF sentinel-to-zero handling in sub_B133A and sub_B1CA4 but not an explicit sentinel branch in sub_B13BC.

A separate control/reporting consumer also reads FFFF854A: sub_35E28 runs when FFFF8399.bit3 permits the path, calls sub_360C8, filters U16[FFFF854A] into U16[FFFF856A] (threshold 0x14 and 15:1 history filter), and sub_36166 converts the filtered word by 20 into U8[FFFF8591]. The downstream destinations are distinct: sub_35F38 accumulates its separate derived difference/rate into FFFFA350 (+0x04) and FFFFA364 (+0x18); sub_3661A accumulates FFFF8591 into FFFFA34C (+0x00), which Mode 01 PID 0x31 reports as Distance traveled since codes cleared; sub_361D0 is a separate sub_35F38 callee that can accumulate FFFF8591 into FFFFA36C (+0x20), which Mode 01 PID 0x21 reports as Distance traveled with MIL on. Both PID formatters apply a 0x09F4 divisor and 0x9F3F60C saturation. These target-code relationships establish that the service-fed quantity contributes to both OBD distance counters, but they do not prove that FFFF854A/FFFF8591 themselves represent VSS, true road distance or km/count; input meaning and update cadence remain open. The FFFF854A->FFFF84EA periodic mirror freshness at the 0x104EC lookup also remains open. No oil/coolant/torque physical label or final injector/spark/throttle/IVT actuator endpoint is promoted. 0x10AF4/0x10B14 query×lookup arithmetic to GBR+0x374 is proven, but control contract open. 0x10A84/0x10AA4, 0x10266 and 0x1109A remain partial/unclosed. No throttle H-bridge/PWM endpoint or commanded/measured IVT phase route is established.

## Cross-loop shared-RAM def-use
- **FFFF85A4:** known path U16[FFFF85DA] -> U16[FFFF85CE] -> U8[FFFF85CC] -> periodic sub_20DCE mirror -> U8[FFFF85A4]. Mode 01 PID-0C gives U16[FFFF85DA] = 12.5 RPM/LSB on unsaturated response; target formula for 85A4 is min(85DA>>5,255) = floor(RPM/400), saturated at 255. The complete producer set for 85CC and global freshness/precedence remain unclosed.
- **FFFF85B2:** periodic sub_20DCE mirror of U16[FFFF85DA], source +0x16 to destination +0x16. RPM provenance at the source is proven; each downstream reader's multiplier remains caller-specific.
- **FFFF84B8 / FFFF84BA / FFFF84BF:** AN27 0x0F406 result FFFF84C1 is filtered and rescaled by sub_35570 to FFFF84BF. The seven-byte mirror maps BF->B8 and C1->BA. B8 is normalized temperature; BA is direct curve value.
- **FFFF2150 staging:** AC62/ACE2 stage at +0x920; ACA2/AD22 at +0x921. Internal calculation staging only.
- **FFFF345E / FFFF84EA / FFFF854A:** 10ECA/10EAA envelope feeds FFFF345E, later used by the separate 0x0BB56 path in sub_703A8. FFFF84EA is the independent query to 0x104EC and is mirrored from FFFF854A by the 0x60-byte FFFF8534->FFFF84D4 copy. Three selector-dispatched handlers write FFFF854A from byte pairs FFFF2FE3/2FE4, FFFF3029/302A and FFFF30BB/30BC. The filtered value later contributes to the separate PID31 FFFFA34C and PID21 FFFFA36C OBD distance counters through sub_3661A and sub_361D0. Physical source-field identity, units and update cadence remain open.

## Donor and compatibility discipline
All 1TV1B, V6, DAMOS, MR20 and M4R names/scales/units/axes remain DONOR_HYPOTHESIS_ONLY without the particular image's reader, query producer, transforms, branch and consumer path. Exact payload identity and Pearson correlation are calibration-data relationships, not functional identity. M4R remains cross-architecture and hypothesis-only. Hardware/control, firmware, calibration and operational vehicle compatibility are separate layers; WO90270's table/function matching remains semantic_identity_proven=false.

## Unmet parent acceptance
1. EL19A/EL13A × BB13D/9AH3E 2×2 semantic twin matrix is not complete.
2. The 114-record raw-axis/differing-root census, 84/99 at-least-one-MR20 and 45/99 all-six exact-payload checks are now reproduced in the 2026-12-13 payload-only checkpoint. The per-image producer/reader/query/consumer evidence and proposed shared-query groups remain unresolved.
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

## Service-record and distance indexed-address resolution — 2026-12-12

The pinned target listing is now available and verified at SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`. Instruction-level pointer recovery resolves the 30-entry service-record walk at `FFFF9A66 + 4*i`; byte 0 is the valid marker and bytes +2/+3 form the selector. The selector routes `0x5080`, `0x5000`, and `0x6A80` call `sub_B133A`, `sub_B13BC`, and `sub_B1CA4`, which independently read source pairs `FFFF2FE3/2FE4`, `FFFF3029/302A`, and `FFFF30BB/30BC` before writing the filtered/service value to `FFFF854A`.

The five indexed stores in `sub_B0850` resolve to `FFFF331F`, `FFFF320D`, `FFFF3127`, `FFFF317D`, and `FFFF331E`; none intersects those six service source bytes. This is a bounded negative for those five stores only and does not constitute a complete upstream writer census.

In `sub_35F38`, both reads (`0x35F6C`, `0x35F8A`) and the later writeback (`0x35FC8`) use `R13=FFFF2F00` and `R0=0x448`, yielding `FFFF3348`. The byte at `FFFF3348` is therefore a local previous-sample/state value compared against current `U8[FFFF8591]` and then refreshed from it. Its initialization, other writers, physical source identity, units and update cadence remain unresolved.

Keep the two OBD distance accumulator writers separate: `sub_3661A` writes `FFFFA34C` (PID 0x31); `sub_361D0` writes `FFFFA36C` (+0x20, PID 0x21). No physical VSS/odometer label is promoted.

Full derivation: `EVIDENCE/EL19A_WO90271_SERVICE_RECORD_DISTANCE_INDEXED_TRACE_V1.md`. RECORD_ONLY; no calibration/ROM changes.


## Service-source writer residual and FFFF3348 state audit — 2026-12-12

The corrected resolved-address indexes show no actual resolved EA overlap with service-pair bytes `FFFF2FE3/2FE4`, `FFFF3029/302A`, or `FFFF30BB/30BC`. The apparent `sub_64D3A` pair-B overlap at `FFFF3028` in the older EADICT is invalidated by the opcode-checked WO65803 correction: both accesses resolve to `FFFF2F94`.

Literal offset lookalikes were checked against their actual bases: `+0xE3` uses GBR `FFFF3614` or `FFFF34C1`; `+0x129/+0x12A` examples use `FFFFB4A8`; and `sub_B1CA4` reads the `+0x1BB/+0x1BC` service pair. These do not supply upstream writes to the target pairs.

The writer census is still open: the separate unresolved snapshots preserve 252 EADICT indexed-store candidates and 397 WO65118 indexed store sites labelled with base `FFFF2F00`; these populations are not additive. The B-family sites examined in the report resolve to other offsets. Do not claim global writer exclusion.

For `FFFF3348`, the explicit `FFFF2F00+0x448` accesses remain the two reads and one write in `sub_35F38`; the other `0x448` references use `FFFF1054`. Its initialization and unmodeled dynamic/copy writers remain unresolved. Full bounded audit: `EVIDENCE/EL19A_WO90271_SERVICE_SOURCE_WRITER_AUDIT_V1.md`. RECORD_ONLY; no physical VSS/odometer label or cadence is asserted.

## 2×2 Twin Matrix — payload-only reconciliation (2026-12-13)

**Disposition:** RECORD_ONLY; parent and child WOs remain IN_PROGRESS. This additive checkpoint verifies the existing four-image byte comparisons, the 292-row payload-pattern table and the V22 114/99 raw-axis census. It is not a semantic Twin Matrix closure.

### Four primary images and byte-level pair results

The four matrix identities are kept separate by application and decoded SHA:

| Role | Application / image | Decoded SHA-256 | Raw FID | CPU |
|---|---|---|---|---|
| MR18 MT | EL19A / VERSA f501.bin | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | `8CMCKRN5` @ `0x13A98` | SH705822N |
| MR18 CVT | EL13A / 23710-EL13A-08-C11-MR18DE-CVT.bin | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` | not recorded in current identity register | SH705822N |
| MR20 MT | BB13D / dat.zip member 23710BB13D.dat | `bdddc14bc93bd411279b8dc3372a16acd7d2645786b56c6245d9bedc8a1f1c16` | `2TRKHB4N6` @ `0x15534` | SH705828N |
| MR20 CVT | 9AH3E / dat.zip member 237109AH3E.dat | `c10df3d208a163d063b963937adf296f10647cd3754042abe91aa59800296aa7` | `2TRKHB4N6` @ `0x15534` | SH705828N |

BB13D and 9AH3E retain separate member SHA-256 values despite sharing a container and raw FID. The parent work-order checkpoint records their distinct member and container hashes.

- EL19A vs EL13A: 3,708 differing bytes / 952 runs in `0x08200–0x12E37`; identical suffix from `0x12E38`.
- BB13D vs 9AH3E: 19,028 differing bytes / 4,069 runs in `0x08200–0x14691`; identical suffix from `0x14692`.

The 292-row cross-ROM comparison records five payload classes: 65 `4WAY_CONSERVED`, 63 `ASYMMETRIC_CVT_OR_MT_OVERLAP`, 42 `MR20_CONSERVED_MR20_SPECIFIC`, 101 `MR20_PAIR_ONLY_DIFF`, and 21 `MT_CVT_DRIVEABILITY_EL13A_9AH3E`. These are table labels for byte/payload comparison patterns only; they do not prove functional or drivetrain-specific behavior.

### V22 raw-axis census and the 15 EL13A-differing records

The checked-in matrix TSV has 99 active raw-axis rows (all at least 8 bytes) and 15 additional EL19A-vs-EL13A differing records. Recounting the 99 axis rows yields 84 with an exact payload hit in at least one of six MR20 images, 45 with hits in all six, and 15 with no hit. The six-image offsets remain serialized in the source TSV.

| EL19A address | Extent | Parent-root/axis reference in source TSV | MR20 hit count | 8W83B same |
|---|---:|---|---:|---|
| `0x0AFF2` | 16 B | `0x0E5C8 (4 B)` | 6 | no |
| `0x0B012` | 256 B | `0x0E0E2 (16 B)` | 0 | no |
| `0x0B112` | 256 B | `0x0E0E2 (16 B)` | 0 | no |
| `0x0B212` | 256 B | `0x0E0E2 (16 B)` | 0 | no |
| `0x0B756` | 128 B | `0x0FD3C (16 B)` | 0 | no |
| `0x0C0D6` | 512 B | `0x0FB02 (32 B); 0x0FBF0 (32 B)` | 0 | no |
| `0x0D456` | 512 B | `0x1133A (32 B)` | 0 | no |
| `0x0F0C2` | 8 B | `0x0E3B3 (8 B)` | 6 | no |
| `0x0F276` | 8 B | `0x0E2C1 (8 B)` | 6 | no |
| `0x0F326` | 8 B | `0x0E2C1 (8 B)` | 6 | yes |
| `0x10286` | 32 B | `0x1072C (32 B)` | 0 | no |
| `0x10BC8` | 16 B | `0x10BD8 (16 B)` | 0 | no |
| `0x121C4` | 512 B | `0x12E18 (32 B)` | 0 | no |
| `0x0D656` | 512 B | `0x1133A (32 B)` | 0 | no |
| `0x123C4` | 512 B | `0x12E18 (32 B)` | 0 | no |

The source field is `parent_roots_or_axes`; the report preserves it without assigning a new relationship meaning. Only `0x0F326` has `8W83B_same=True` among these 15 records.

### Semantic boundary

Payload equivalence, difference ranges and pattern classes are not sufficient to identify functional contracts. Exact query-RAM producers, reader callsites/arguments, transforms, branch gates and consumers are still required per image. The specific CFG/query-sink/direct-reader exports named for this task were not found on the current main tree or in the available Library; they remain missing inputs rather than assumed facts. Donor associations remain `is_target_proof=false` unless separately proven against the particular image's own SH-2 path.

No raw ROM disassembly was performed and no calibration, ROM, LST, A2L, XML/V22, Findings, scanner/tool or child-WO artifact was modified.
