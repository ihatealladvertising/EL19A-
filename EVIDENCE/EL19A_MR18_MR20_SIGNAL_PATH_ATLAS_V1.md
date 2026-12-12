# EL19A / MR18 / MR20 Four-Loop Signal-Path Atlas — V1 checkpoint

**Parent WO90271 status: IN_PROGRESS.** **Scope: RECORD_ONLY.** This integrated checkpoint assembles four bounded child investigations. It is not a completed engine-management atlas and makes no ECU or engine-swap compatibility claim.

## Target and source identity
Pinned target is VERSA f501.bin, EL19A/MR18DE, FID 8CMCKRN5, SH705822N, 1MiB. Source/container/decoded ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a. Pinned annotated SH-2 listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

The register preserves independent identities for EL19A, EL13A, 8W83B, the unverified 512KiB EE310 source, all five WO90270 DAT applications (BB13D, 9AH3E, 4ME6B, 9SA1A, 3HN8A), Qashqai 1TRKH1HN6 and both 14ME6B revisions. The five DATs share dat.zip container SHA-256 b7e9804fe1663486fde61167c6803014c8fbb0116ffe78f05fc65b5115a23c9e; each source-member SHA, decoded image SHA, raw FID, FID offset, CPU and size are carried separately. Qashqai and both 14ME6B original source ZIP hashes are not present in the WO90270 artifact and remain unresolved. The two 14ME6B binaries have different decoded hashes despite sharing FID 2XHK1Q4DP. Do not conflate Qashqai 1TRKH1HN6 with historic 1TRKH1HN. EE310 is not treated as a verified disassembly cohort member.

## Integrated findings

### Loop 1 — NTC / sensor conditioning
AN27 channel 0x1B -> U16[FFFF17B4] -> shift -> U8[FFFF8588] -> 0x0F406 is directly traced. The ECT PID-05 chain and separate IAT PID-0F path use different acquisition words; the IAT return is staged at FFFF99A4. 0x0E9BC is an active AN31/IAT-conditioned lookup into branch state, but its physical conversion and final output remain open. An 8×8 consumer of FFFF84BA and an RPM bucket is traced but has no proven actuator. 0x0FEE0 is positively identified by its EL19A consumer as ETC throttle-target conditioning, not a MAF curve. The high-correlation Juke/V6 MAF lead is falsified for this target path.

### Loop 2 — Fuel / injector scheduling
0x0AC62 and 0x0ACE2 are separate 8×8 byte maps called at 0x96300 and 0x9632E with axes 0x0F22E/0x0F226. The first query actually comes from U16[FFFF84A0] (GBR base FFFF8494 +0x0C), not the base word itself; the second is U8[FFFF85A4]. Donor mMTEX1/mMTEX2 and 4°C names/units remain hypotheses. 0x0EB78 has a direct read and immediate stores; 0x0F0AA is an all-zero vector in a signed/centred arithmetic path; 0x105FC and 0x1061C are distinct gated lookup/store paths. Separately, WO90233 proves the sink-side array FFFF119C -> sub_4A784 -> FFFF126E -> sub_543CC -> FFFF1276 -> sub_28794 -> ATUII compare bank FFFFF640+2*channel. The producer of FFFF119C remains unresolved; no new candidate is yet joined to injector firing.

### Loop 3 — Ignition / spark / dwell
The established terminal route sub_470CC -> U8[FFFF85CB] -> sub_27720 -> FFFFF5C0 and PID-0E is reused from WO90228. 0x0E19C/0x0E1B7 are a branch pair selected by FFFF1D7F.bit7 and stored to FFFF1C8A; 0x0E2ED enters signed centred arithmetic; 0x0E434 has a direct lookup/store. No proven def-use join links those states to FFFF85CB or the coil timer. 0x0E520/0x0E5C0/0x0E668 have local lookup/sentinel states, not proven final spark/dwell output. Donor names, degree units and octane/cold-map labels remain hypotheses. Timer peripheral/channel/clock/polarity and physical pin/driver remain open.

### Loop 4 — ETC / torque / airflow / IVT
0x0FEE0 is a throttle target transfer/filter compared with actual TPS. 0x10206/0x10CC2 form APS progressivity/blending from normalized query FFFF9878 toward internal demand FFFF1000. 0x10954 is a 0x8000-centred torque ceiling used before inverse lookup; no Nm unit is proved. 0x10ECA/0x10EAA form lower/upper curves whose difference feeds an envelope including FFFF345E; this is not a motor compare output. 0x10AF4/0x10B14 perform query×lookup arithmetic with saturation into GBR+0x374, but their physical/control contract is unresolved. 0x104EC, 0x10A84/0x10AA4, 0x10266 and 0x1109A remain partial/unclosed. No complete throttle H-bridge/PWM/feedback interface or IVT command-versus-measured phase route is established.

## Donor and compatibility discipline
All 1TV1B, V6, DAMOS, MR20 and M4R names/scales/units/axes remain DONOR_HYPOTHESIS_ONLY without the particular image's reader, query producer, arithmetic/branch and consumer path. Exact payload identity and Pearson correlation are calibration-data relationships, not functional identity. M4R is cross-architecture, so its physical curves remain quarantined. Hardware/control, firmware implementation, calibration contents and operational vehicle compatibility are separate layers. WO90270 exact table/function matching records semantic_identity_proven=false.

## Unmet parent acceptance
1. The EL19A/EL13A × BB13D/9AH3E 2×2 semantic twin matrix is not complete. Current rows describe target traces and donor payload observations; per-image MR20 SH-2 readers/query producers/sinks still need independent analysis.
2. The 114 table-root / 99 active raw-axis census, 84/99 overlap, 45/99 all-six check and shared-query groups have not been independently re-run here. This candidate set is not complete.
3. Hardware boundaries remain open: ADC mux/reference/trigger/pin; CKP/CMP capture/decoder; injector/coil timer clock/channel/compare/action/polarity/PFC/pin; ETC motor driver/PWM/pin; IVT command and measured cam feedback.
4. Qashqai source-archive identity and the two 14ME6B source ZIP hashes remain unresolved.
5. Continue source-first and sink-first expansion beyond known table addresses.

## Child artifacts
WO90272 NTC; WO90273 Fuel; WO90274 Ignition; WO90275 ETC/Torque/Airflow/IVT. Each has a matching Markdown report and TSV register.

## Provenance
WO90270 artifact ID 16584113064, ZIP SHA-256 adc0393dd80717d7e149204bd39d9a96a2bc066d8967e7ea806bddd5f370787c; DAT container SHA-256 b7e9804fe1663486fde61167c6803014c8fbb0116ffe78f05fc65b5115a23c9e.
MR anchor atlas SHA ef0650a9d6e095724553d66b24d041f6713abf29; joint prep SHA 55839acaa86e5f0bcfe8a92ec5d3b30771c78afd; V6 rail TSV SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385.
WO90228 V14 SHA 60a105d3f9607301b4f68f6e9f2c0272e4c7db5a; WO90233 sink trace SHA effc6f006c1e4a52389a4fb3567aa313d6ea9d05; ETC batch report SHA 2d8658d80f75ae593d82a2616873e5c9cdafe28b and TSV SHA 38199a7cfa18bc5150c5fd255366b48524ae374f.

**Disposition:** parent and all four children remain IN_PROGRESS. This is a bounded checkpoint with explicit open boundaries; no XML, ROM, calibration, family-index or closed work order was modified.