# WO90274 — Ignition, spark and dwell signal-path checkpoint V1 (shared-RAM correction)

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. No ignition calibration changes or operational claim.

## Established terminal target path
WO90228 V14 directly traces sub_470CC (0x470CC–0x471C0, GBR=FFFF85C4) into U8[FFFF85CB] with branch arithmetic over 0x0841D, U8[FFFF1992], 0x08E5B, 0x08435, 0x086F1 and the sub_803EC/FFFF1E64.bit0 gate. PID-0E reads that state. sub_470CC passes it to sub_27720 (0x27720–0x27880), which checks 0x08A9B and writes the target coil timer at FFFFF5C0 near 0x27856–0x27868. This is a proven terminal timing/timer route. It does not prove that the candidate tables below feed it.

## Candidate traces
- **0x0E19C / 0x0E1B7:** Read at 0x42B90 / 0x42F58, indexed by R13; FFFF1D7F.bit7 selects the branch and output is staged FFFF1C8A. Related 16×16 surfaces 0x9C2E/0x9DAE use U8[FFFF849A], U16[FFFF85B2], axes 0xE4AC/0xE4BC and affect adjacent FFFF100x state. No def-use join to FFFF85CB or FFFFF5C0 is proven. mMKLMRTH/mMKLMRTR and 1-degree units remain donor hypotheses; branch semantics are unresolved.
- **0x0E2ED:** Reads at 0x5AB5A/0x5B240/0x5B26A through sub_22F28 on axis 0x0DE6E. One query derives from signed difference U8[FFFF1D3B]-U8[FFFF1D4C], gated by FFFF1DCA.bit4. Returned value enters 0xFF00-centred multiply/difference arithmetic and signed clamp, including FFFF1054+0x7A state. No timing output join. Juke mPIADVAT Pearson 0.996019 and 1/256 are donor-only.
- **0x0E434:** Reads at 0x449F2 through sub_22DF8, using a byte derived from U16[FFFF8494] in GBR=FFFF1054; output to GBR+0x0A. Another adjacent read at 0x44A0E uses sub_22E10 and stores GBR+0x0B. 0xE424 is a separate table. This is target reader/store evidence, not a proven coolant-degree or spark role.
- **0x0E43C / 0x0E4CC:** Exact target readers are not isolated. In particular E46C/E47C calls at 0x44C70/0x44C7E do not establish E4CC. Donor rail names mTADVC1/mTA5TP remain hypotheses.
- **0x0E520:** Read at 0x6137A via sub_22EFC, axis 0x0E032, after an 0x80000-centred guard. Result enters indexed state and scalar products but not a proven ignition sink. Exact copies are present in Qashqai, BB13D and 9SA1A only.
- **0x0E5C0:** Read at 0x6F318 through sub_22EFC, axis 0x0DFB0. Its all-zero vector selects an invalid-sentinel branch; it is not positive timing calibration evidence.
- **0x0E668:** Read at 0x5FB80 via sub_22EFC, axis 0x0E03A. Returned byte is multiplied by 3 and staged in local GBR state, then a neighbouring scheduler clamps a field to at least 1. Many small donor vectors collide; no timing/dwell consumer is proven.

## Shared RPM query provenance
U16[FFFF85B2] is the periodic snapshot mirror of U16[FFFF85DA]: sub_20DCE copies 0x28 bytes from FFFF85C4 to FFFF859C, with source +0x16 (FFFF85DA) mapped to destination +0x16 (FFFF85B2). The source U16[FFFF85DA] is written from U16[FFFF8596]>>3 in the loc_3470C delay slot at 0x3477A. Target Mode 01 PID 0x0C serializes U16[FFFF85DA] at 12.5 RPM/LSB on the unsaturated response path. This establishes RPM provenance for the source word. For the 0x9C2E/0x9DAE pair, FFFF85B2 is passed as the UWORD query to the helper's second-axis search; any additional physical/table conversion remains caller-specific. This does not close the map result path to FFFF85CB or the coil timer.

U8[FFFF85A4] is a separate, narrower periodic query: its known path yields floor(RPM/400), saturated at 255. It is not interchangeable with the UWORD RPM snapshot FFFF85B2/FFFF85DA.

## Cross-ROM and hardware limits
The TSV keeps the five DAT images, Qashqai 1TRKH1HN6 and both distinct 14ME6B revisions separate, with container/member/decoded hashes, raw FID, CPU and coverage. Missing ZIP container hashes are unresolved. Exact payload copies and Pearson similarity remain calibration-only observations. M4R labels/scales are quarantined. No MR20 per-image code path parity is established. The timer's peripheral/channel, clock, output action, compare polarity and physical coil-driver/pin connection remain open.

Sources: WO90228 V14 SHA 60a105d3f9607301b4f68f6f9f2c0272e4c7db5a; pinned target LST SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO90232 axis/query report SHA e5c23d359b57ce4aaa12108e787f064b3c5e6826; WO90245 writer precedence SHA baa89ddbeff270488e1e03583b610c247c6abac1; joint rail SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385.

WO90274 remains IN_PROGRESS pending candidate-to-timing joins, exact E43C/E4CC reader proof, hardware boundary and donor-image code traces.
## MR20 reader-path candidate checkpoint — 2026-12-14

Two existing target candidates now have image-specific CFG rows in the linked context register:

**`0x0E520` (8x1 UBYTE):** exact payload copies are recorded in Qashqai `0x0F443` (call `0x6FB52`, axis `0x0EEC4`), BB13D `0x0F64F` (call `0x6E0EE`, axis `0x0F0D0`) and 9SA1A `0x1066F` (call `0x76552`, axis `0x10162`). All three use the same visible stack-derived `0x80000 - ((U16[stack[8]] + 0x79C0) * 16)`-family guard/query form and flow to separate scheduler helper calls (`0x21B74`, `0x21BB8`, `0x21B50`). This is a strong structural donor comparison, not proof of a spark/dwell role; the target's own query uses U16[FFFF8E24] and local state.

**`0x0E2ED` (16x1 UBYTE):** the exact-payload cohort already recorded in V1 has donor table addresses Qashqai `0x0F191`, BB13D/9AH3E `0x0F39D`, and 9SA1A `0x103BE`. The linked context shows their callsite families, one-byte axes (`0x0ED3A`, `0x0EF52`, `0x0FFB4`), signed/unsigned RAM-difference queries, branch gates and downstream helper consumers (`0x2309C`, `0x2314C`, `0x23100`). These are not the same raw query RAMs as EL19A's `FFFF1D3B - FFFF1D4C` path; donor units and functional role remain unresolved.

Seven donor-only rows were added to the ignition TSV. The exact-payload links are retained as calibration correspondence only. None of these rows establishes a def-use join to EL19A's proven `FFFF85CB` timing byte or `FFFFF5C0` coil timer, nor does it identify a physical ignition sensor, temperature domain or timing correction.