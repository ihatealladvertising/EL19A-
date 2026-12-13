# EM43A Cross-ROM Consensus Definition Increment V1

**Target:** EM43A tuned ROMData, SH705822N, FID 6CMCAZNP2  
**Target SHA-256:** a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca  
**Policy:** CONTROL/CROSS_ROM_CALIBRATION_CONSENSUS_POLICY.md  
**Work order:** CONTROL/WO90293.md  
**Workflow:** https://github.com/ihatealladvertising/EL19A-/actions/runs/49068036231  
**Artifact ID:** 16656946956  
**Artifact ZIP SHA-256:** 3fd45e3e14b64f3d4fa2b8690846ae3565ee3c7afc5bf926e5f6d05f1ec1a76a  
**Workflow source commit:** 98f7fccde9029fd1df1c0f7c1791e8bd626e0193

## Result

The final full workflow passed, including the dedicated consensus unit tests. The enriched review XML contains **219 data objects**: 199 raw structural objects plus 20 L4 cross-ROM consensus additions. XML parsing, unique data storage addresses and target-ROM data extents were validated. This is a review artifact, not yet a RomRaider GUI-load or vehicle-test result.

## Evidence coverage

| Measure | Result |
|---|---:|
| Target structural candidates | 289 |
| Target axis vectors verified | 147 |
| M4R-712 strong-correlated candidates | 100 |
| M4R-746 strong-correlated candidates | 107 |
| M4R union | 111 |
| M4R intersection | 96 |
| L4 dual-M4R consensus candidates | 54 |
| Donor-correlated, below L4 | 57 |
| Juke compatible characteristic pairs | 40,072 |
| Juke strong payload/axis matches | 0 |
| Unique L4 objects added to XML | 20 |
| L4 objects retained outside XML | 34 |

M4R-712 and M4R-746 were parsed and evaluated independently against their own pinned paired calibration images. The two source-paired identities are sufficient for L4 when target payload, shared symbol/description, geometry/storage and conversion signatures converge. Juke is a secondary same-architecture check; its absence of strong matches is not a contradiction or a mandatory third vote.

## L4 objects added

| Target address | A2L symbol | Geometry | Promoted conversion |
|---|---|---:|---|
| 0x0AD3A | ip_td_fac | 8×8 | raw / 128 |
| 0x0E15C | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0E16C | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0E17C | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0E18C | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0E258 | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0E334 | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0E364 | id_cycnr_fac_tra_knk | 4×1 | identity |
| 0x0E788 | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0E798 | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0EA3C | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0EAF8 | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0EB3E | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0EC14 | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0EC24 | Ctp_eal_l_ti_i_cor_lean | 16×1 | raw / 128 |
| 0x0EC84 | id_maf_min_ad_1_knk | 8×1 | raw / 0.183585 (mg/stk) |
| 0x0ECA4 | id_maf_min_ad_1_knk | 8×1 | raw / 0.183585 (mg/stk) |
| 0x0EF36 | id_maf_hb_min_knk_ad | 16×1 | raw / 0.183585 (mg/stk) |
| 0x0F08E | id_knks_thd_add | 16×1 | (raw − 128) / 50 (V) |
| 0x0F0EE | id_maf_hb_min_knk_ad | 16×1 | raw / 0.183585 (mg/stk) |

The 8×8 ip_td_fac object has two target-verified raw axes at 0x00F14E and 0x00F16A. The 19 one-dimensional vectors retain their verified target geometry; where a physical target axis was not established, no donor physical axis scaling was copied.

## Flat payload qualification

All 54 L4 candidate payloads are uniform in the target image (one distinct byte value). Twenty uniquely identified objects were included as [P] flat initial calibration entries because two independent source-paired M4R A2L/calibration pairs converge on the exact target payload, shared symbol/description, geometry/storage and conversion. Flatness does not prove that the ECU uses the object at runtime or that it is practically tuneable.

Thirty-three additional L4 placements have multiple shared symbol hypotheses and remain outside the editor XML. One further placement overlaps an existing XML data object. All 34 are retained in the consensus TSV and manifest with reasons.

## Juke secondary result

- A2L: EVIDENCE/RFCC_2XHK19BDF1.a2l, SHA-256 0ad173da11676ef6504bfde507f4c172c45ca3adda1d466a6b13dd61ee5a5d9d.
- Calibration: EVIDENCE/side project/9APCTDEM06.s19, container SHA-256 a3bac2abaffd71fee628419903e9422116047d87663f41148c928668a6613352.
- Decoded image SHA-256: 4bcde3a7cab646917509beea312aa15eedfb23a59e1e5c43526eae9b0fa3fba0.
- 40,072 compatible geometry/storage pairs; zero strong payload or axis matches to this EM43A candidate set.

## Runtime proof boundary

Donor-derived facts remain is_target_proof=false. No target query producer, branch selector, downstream consumer or actuator endpoint is asserted by this pass. Runtime-proof coverage is reported separately from definition coverage. The workflow checkout does not contain the raw EM43A LST, so selective L5 work remains for consequential ambiguities and later source availability.

## Artifact output hashes

- Enriched XML: SHA-256 59b8b7327de394e1616b59083920490ae59cf1172c86631171b088d40f730873.
- Consensus TSV: SHA-256 14d2f28a324f5fda3fcb741ec663eb23370269c3eb2ff29f74cba8ec2f43c940.
- Human report: SHA-256 044270b103c51843671b8fed0e6fa7b8e7588e635d44554cbc2201cdfd7a8292.
- Juke match TSV: SHA-256 9dcbff17e1b38eff61056787c283fd9fd5b0a90b0f31d5d2b93b2cb4d9e3d623.

**Disposition:** review the 20 flat L4 additions, keep the 34 unresolved placements visible, and continue donor-family expansion only where source-paired independent evidence exists. Do not require exhaustive endpoint traces for every definition object.
