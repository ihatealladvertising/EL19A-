# WO90274 — Ignition, spark and dwell signal-path checkpoint V1

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. No ignition calibration changes or operational claim.

## Established terminal target path
WO90228 V14 directly traces sub_470CC (0x470CC–0x471C0, GBR=FFFF85C4) into U8[FFFF85CB] with branch arithmetic over 0x0841D, U8[FFFF1992], 0x08E5B, 0x08435, 0x086F1 and the sub_803EC/FFFF1E64.bit0 gate. PID-0E reads that state. sub_470CC passes it to sub_27720 (0x27720–0x27880), which checks 0x08A9B and writes the target coil timer at FFFFF5C0 near 0x27856–0x27868. This is a proven terminal timing/timer route. It does not prove that the candidate tables below feed it.

## Candidate traces
- **0x0E19C / 0x0E1B7:** Read at 0x42B90 / 0x42F58, indexed by R13; FFFF1D7F.bit7 selects the branch and output is staged FFFF1C8A. Related 16×16 surfaces 0x9C2E/0x9DAE use U8[FFFF849A], U16[FFFF85B2], axes 0xE4AC/0xE4BC and affect adjacent FFFF100x state. No def-use join to FFFF85CB or FFFFF5C0 is proven. mMKLMRTH/mMKLMRTR and 1-degree units remain donor hypotheses; branch semantics are unresolved.
- **0x0E2ED:** Reads at 0x5AB5A/0x5B240/0x5B26A through sub_22F28 on axis 0x0DE6E. One query derives from signed difference U8[FFFF1D3B]-U8[FFFF1D4C], gated by FFFF1DCA.bit4. Returned value enters 0xFF00-centred multiply/difference arithmetic and signed clamp, including FFFF1054+0x7A state. No timing output join. Juke mPIADVAT Pearson 0.996019 and 1/256 are donor-only.
- **0x0E434:** Reads at 0x449F2 through sub_22DF8, using a byte derived from U16[FFFF8494] in GBR=FFFF1054; output to GBR+0x0A. Another adjacent read at 0x44A0E uses sub_22E10 and stores GBR+0x0B. 0xE424 is a separate table. This is target reader/store evidence, not a proven coolant-degree or spark role.
- **0x0E43C / 0x0E4CC:** Exact target readers are not isolated. In particular E46C/E47C calls at 0x44C70/0x44C7E do not establish E4CC. Donor rail names mTADVC1/mTA5TP remain hypotheses.
- **0x0E520:** Read at 0x6137A via sub_22EFC, axis 0x0E032, after an 0x80000-centred guard. Result enters indexed state and scalar products but not a proven ignition sink. Exact cohort copies are Qashqai, BB13D, 9SA1A.
- **0x0E5C0:** Read at 0x6F318 through sub_22EFC, axis 0x0DFB0. Its all-zero vector selects an invalid-sentinel branch; it is not positive timing calibration evidence.
- **0x0E668:** Read at 0x5FB80 via sub_22EFC, axis 0x0E03A. Returned byte is multiplied by 3 and staged in local GBR state, then a neighbouring scheduler clamps a field to at least 1. Many small donor vectors collide; no timing/dwell consumer is proven.

## Cross-ROM / hardware limits
The TSV keeps the five DAT images, Qashqai 1TRKH1HN6 and both distinct 14ME6B revisions separate, with container/member/decoded hashes, raw FID, CPU and coverage. Missing ZIP container hashes are unresolved. Exact payload copies and Pearson similarity remain calibration-only observations. M4R labels/scales are quarantined. No MR20 per-image code path parity is established. The timer's peripheral/channel, clock, output action, compare polarity and physical coil-driver/pin connection remain open.

Sources: WO90228 V14 SHA 60a105d3f9607301b4f68f6e9f2c0272e4c7db5a; pinned target LST SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; joint prep SHA 55839acaa86e5f0bcfe8a92ec5d3b30771c78afd; rail TSV SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385; MR anchor SHA ef0650a9d6e095724553d66b24d041f6713abf29.

WO90274 remains IN_PROGRESS pending candidate-to-timing joins, exact E43C/E4CC reader proof, hardware boundary and donor-image code traces.