# EM43A Cross-ROM Consensus Definition Increment V1

**Target:** EM43A tuned ROMData, SH705822N, FID 6CMCAZNP2  
**Target SHA-256:** a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca  
**Policy:** CONTROL/CROSS_ROM_CALIBRATION_CONSENSUS_POLICY.md  
**Work order:** CONTROL/WO90293.md  
**Workflow:** https://github.com/ihatealladvertising/EL19A-/actions/runs/49070278799  
**Tested source commit:** e0d4d8291956c6136de73efce36b386846a17b6e  
**Artifact ID:** 16657632409  
**Artifact ZIP SHA-256:** 8d06a820177435b49758843a1bf7a9ca266a058a330dd4afbe669aa029cc7cc0

## Result

The final branch workflow passed, including compilation, 16 consensus unit tests, alias/scanner regressions, the pinned EM43A scan, both independent M4R passes and the Juke SH7058 source-paired enrichment. The EL19A V8-V22 validation and work-order registry also passed in run 49070278802; the V22 audit reported 374 tables, 384 axes, zero errors/swaps/unresolved/duplicate-axis warnings, valid=True.

The enriched review XML contains **219 data objects**: 199 raw structural objects, 22 L3 Juke donor-correlated provisional entries (renamed existing objects), and 20 newly added L4 M4R consensus entries. XML parsing, unique data storage addresses and target-ROM data extents passed. This is not yet a RomRaider GUI-load or vehicle-test result.

## Evidence coverage

| Measure | Result |
|---|---:|
| Target structural candidates | 289 |
| Target axis vectors verified | 147 |
| M4R-712 strong-correlated candidates | 100 |
| M4R-746 strong-correlated candidates | 107 |
| M4R union | 111 |
| M4R intersection | 96 |
| L4 dual-M4R consensus placements | 54 |
| L4 objects added to XML | 20 |
| L4 placements held outside XML | 34 |
| Juke compatible characteristic pairs | 40,072 |
| Juke high-diversity exact payload pairs | 62 |
| Juke exact-payload target candidates | 41 |
| Juke candidates with exact linked-axis matches | 28 |
| Juke 2D candidate bases with both axes exact | 8 |
| Juke L3 provisional XML entries | 22 |
| Juke exact-payload candidates held/excluded | 19 |

Consensus inventory status counts: 54 L4 dual-M4R placements, 13 L3 multi-source-correlated placements, and 72 donor-correlated placements below those gates.

## Donor identities and pairing

M4R-712 and M4R-746 were independently parsed and compared against their own pinned paired calibration images. They remain distinct source identities; no same-name merging is performed.

- M4R-712 A2L SHA-256: 46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c; paired decoded calibration SHA-256: c4c8a275f49157de6878ad32dc32ea29d4e6a3f4facb6abc85074026226839f2.
- M4R-746 A2L SHA-256: bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d; paired decoded calibration SHA-256: 2283cc8efc3d290fdf85eca0f1b2c05ec7d5cd41cb5c4fe8bfc305f59a24fa22.

Secondary Juke SH7058 pair:
- A2L: EVIDENCE/RFCC_2XHK19BDF1.a2l, SHA-256 0ad173da11676ef6504bfde507f4c172c45ca3adda1d466a6b13dd61ee5a5d9d.
- Calibration: EVIDENCE/side project/9APCTDEM06.s19, container SHA-256 a3bac2abaffd71fee628419903e9422116047d87663f41148c928668a6613352.
- Decoded image SHA-256: 4bcde3a7cab646917509beea312aa15eedfb23a59e1e5c43526eae9b0fa3fba0.

Juke is an MR16DDT SH7058 reference. Its exact payload/axis matches support L3 provisional entries, not an assertion of engine-family equivalence to EM43A.

## L4 — M4R dual-source consensus

L4 requires exact target payload in both independent source-paired M4R images, shared symbol and description, compatible dimensions/storage, and matching conversion signatures. The two M4R source pairs are sufficient for L4; Juke is not a mandatory third vote.

All 54 L4 target payloads are uniform (one distinct byte value). Twenty uniquely identified, non-conflicting objects were included as [P] flat initial calibration entries. Flatness does not establish runtime activity or non-tunability.

The 20 added objects:
- 0x0AD3A — ip_td_fac, 8×8, raw target axes at 0x00F14E and 0x00F16A, conversion /128.
- 0x0E15C, 0x0E16C, 0x0E17C, 0x0E18C, 0x0E258, 0x0E334, 0x0E788, 0x0E798, 0x0EA3C, 0x0EAF8, 0x0EB3E, 0x0EC14, 0x0EC24 — Ctp_eal_l_ti_i_cor_lean, 16×1, conversion /128.
- 0x0E364 — id_cycnr_fac_tra_knk, 4×1, identity conversion.
- 0x0EC84, 0x0ECA4 — id_maf_min_ad_1_knk, 8×1, conversion to mg/stk.
- 0x0EF36, 0x0F0EE — id_maf_hb_min_knk_ad, 16×1, conversion to mg/stk.
- 0x0F08E — id_knks_thd_add, 16×1, conversion to V.

Thirty-three further L4 placements have multiple shared symbol hypotheses and remain outside the editor XML. One further L4 placement overlaps an existing XML data object. All 34 remain in the consensus inventory with exact reasons. One-dimensional entries without a supported physical target axis retain raw/index presentation.

## L3 — Juke exact-payload provisional entries

The Juke raw-data decoder initially missed matches because Juke A2L ROM addresses are zero-based while the shared M4R decoder expects an EMS3110 0xA0000000 base. The code now rebases only a decoder copy and preserves original source address identity. It also restores missing REC_AXIS_UWORD / REC_AXIS_* datatype hints from the explicit AXIS_PTS layout name before building the axis index.

The corrected pass reproduces the earlier Juke evidence: 62 high-diversity exact-payload rows, 41 target candidates, 28 exact candidate-linked axis matches, and eight 2D candidate bases with both axes exact.

Twenty-two unique Juke L3 entries were promoted:
- Six 2D maps with both target axes exactly matched: 0x0ABAA and 0x0ABEA (mMTEX1, pre-activation catalyst-temperature map); 0x0AC2A and 0x0AC6A (mMTEX2, post-activation catalyst-temperature map); 0x0C49E and 0x117C4 (mMTFDD, D-range target driving-force map).
- Nine 1D vectors with exact candidate-linked target axes: 0x0F03E (mTTVBHOS), 0x0FEB2 (mTBASV), 0x10550 (mTMAXPTQ), 0x10AE6 (mTGADNV_S), 0x10B26 (mTGADNH_S), 0x10C16 (mTTQH0ST), 0x10C56 (mTTQH0STH), 0x12874 (mTTQH0STH), and 0x128B4 (mTTQH0ST).
- Seven 1D vectors with exact target payload but no exact candidate-linked target axis: 0x0E134 (mTA5N), 0x0E4B8 (mTFLTSP), 0x0E71C (mTKCVSP), 0x0ED52 (mTSENNRPM), 0x0ED76 (mTSQASL), 0x0EDA6 (mTSTNGTM), and 0x0F0C6 (mTTXNEL). Their data conversions are provisional; their axes remain raw/index and no donor physical axis domain is transferred.

For 2D Juke entries, both candidate-linked target axis vectors had to match exactly before physical axis scalings were transferred. For 1D entries, exact axis linkage is useful but not required for object inclusion; when absent, the axis remains raw/index.

Nineteen exact-payload Juke candidates remain outside XML: 13 duplicate-symbol hypotheses and six user-directed semantic-transfer exclusions: mTRPAMB, mTINWFT, mTISCTA, mTTMHOS, mTTWN, and mTISCPAMB. Their payload evidence remains in the inventory.

## Runtime-proof boundary

All donor-derived facts remain is_target_proof=false. No target query producer, branch selector, downstream consumer or actuator endpoint is asserted. Definition coverage and runtime-proof coverage remain separate. No raw EM43A LST was available in the workflow checkout; L5 traces remain selective and are not a universal inclusion gate.

## Final artifact output hashes

- Enriched XML: SHA-256 e21b1b620371c217d6a4845cf25df011d4285079d001de2d662d02fd301342b0.
- Consensus TSV: SHA-256 d9048f811030863d06060290d5ed8d9910555b483dd012e53ab9ad67792cfab6.
- Human report: SHA-256 f517d3a1333697cf9445770a8e911fd31305c09020d26496f87893043020935a.
- Juke match TSV: SHA-256 d9a6ffd3773bc6d5f73ab73b9d8493cd9403dc3dd302663e6aee3ed8dea4a547.
- Juke L3 promotion TSV: SHA-256 65073c92dcbb94ca3b8dfa88906762a234b97d40fe5dae1d240d7aef7b6ff3a1.

**Disposition:** review the 42 provisional entries (22 L3 + 20 L4), keep the 34 ambiguous/overlap M4R placements and 19 held Juke exact matches visible, and expand donors only where source-paired independent evidence exists. Do not require exhaustive endpoint traces for every definition object.


## Provenance audit correction — 2026-12-13

The L4 source attribution was tightened after review: only M4R-712 and M4R-746 appear in an L4 claim's establishing sources array. Juke is recorded separately and only counts as same-symbol corroboration when the symbol identity also matches. An exact Juke payload under a different symbol is retained as a candidate-level alternative, not support for the L4 claim. This does not change the L4 gate or make Juke a third vote.

Verified by EM43A workflow run 49070547589 (SUCCESS), tested commit ebc778b6895f2d695409796187eb34c42f3df323. Artifact ID 16657507433; ZIP SHA-256 ccf8cb4cf3ad20def2040b774b064ce34d56884907356005aef7c97820982908. Consensus TSV SHA-256 b584304bd2320b178f36148662c23e1ab2f123bcf636637f426fcb69f138454b. Consensus XML SHA-256 e21b1b620371c217d6a4845cf25df011d4285079d001de2d662d02fd301342b0.
