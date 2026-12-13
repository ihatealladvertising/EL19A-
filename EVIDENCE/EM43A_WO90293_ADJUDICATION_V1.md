# WO90293 — Adjudication of Provisional Additions and Held Cross-ROM Placements

**Review date:** 2026-12-13  
**Target:** EM43A tuned ROMData, SHA-256 `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca`  
**Reviewed artifact:** workflow artifact `16657507433`, ZIP SHA-256 `ccf8cb4cf3ad20def2040b774b064ce34d56884907356005aef7c97820982908`  
**Reviewed commit:** `ebc778b6895f2d695409796187eb34c42f3df323`  
**Disposition:** review adjudication recorded; WO remains IN_PROGRESS; PR #74 remains draft.

## 1. Executive disposition

| Population | Count | Adjudication |
|---|---:|---|
| Existing provisional XML additions | 42 | Retain all 42 at their current evidence tiers: 20 L4 M4R + 22 L3 Juke |
| M4R dual-source placements outside XML | 34 | 33 remain identity-ambiguous; one is an extent overlap and must not become a second editable object |
| Juke high-diversity exact-payload candidates outside XML | 19 | 13 qualify for common-claim/partial promotion; six explicit semantic-transfer exclusions remain held |

No donor-derived claim becomes target-code proof. Preserve `is_target_proof=false` and source attribution. The enriched XML remains a review definition, not a vehicle-ready tune or a claim of runtime activity.

## 2. Review of the 42 existing provisional additions

### 2.1 Twenty M4R L4 entries — ACCEPT, with flat-payload qualification

The two independently paired M4R sources agree on exact target payload, symbol/description, compatible dimensions/storage and conversion signature for these 20 unique placements. Retain their current [P]/[CROSS-ROM-CONSENSUS] entries and donor provenance.

- `0x0AD3A` — `ip_td_fac`, 8×8, /128; target axes remain raw.
- `0x0E15C`, `0x0E16C`, `0x0E17C`, `0x0E18C`, `0x0E258`, `0x0E334`, `0x0E788`, `0x0E798`, `0x0EA3C`, `0x0EAF8`, `0x0EB3E`, `0x0EC14`, `0x0EC24` — `Ctp_eal_l_ti_i_cor_lean`, 16-element vectors, /128.
- `0x0E364` — `id_cycnr_fac_tra_knk`, 4-element vector, identity.
- `0x0EC84`, `0x0ECA4` — `id_maf_min_ad_1_knk`, 8-element vectors, mg/stk conversion.
- `0x0EF36`, `0x0F0EE` — `id_maf_hb_min_knk_ad`, 16-element vectors, mg/stk conversion.
- `0x0F08E` — `id_knks_thd_add`, 16-element vector, V conversion.

All 54 L4 target payloads were reported as uniform (one distinct byte value). Flatness does not establish inactivity or non-tunability. The 20 entries are valid definition promotions under the agreed L4 rule, but should be visually flagged as flat initial-calibration entries and not presented as useful adjustable surfaces without further evidence.

### 2.2 Twenty-two Juke L3 entries — ACCEPT AS PROVISIONAL

Retain the 22 current Juke entries as same-architecture, source-paired exact-payload correlations. Juke is MR16DDT and remains a secondary SH7058 donor; no engine-family equivalence is asserted.

**Six 2D maps with both target axes exactly matched:**
- `0x0ABAA`, `0x0ABEA` — `mMTEX1`; target axes `0x00EEBE` and `0x00EEC6`.
- `0x0AC2A`, `0x0AC6A` — `mMTEX2`; same exact target axes.
- `0x0C49E`, `0x117C4` — `mMTFDD`; target axes `0x00F8E8/0x00F908` and `0x012584/0x0125A4`, respectively.

**Nine 1D vectors with exact candidate-linked target axes:**
- `0x0F03E` `mTTVBHOS`
- `0x0FEB2` `mTBASV`
- `0x10550` `mTMAXPTQ`
- `0x10AE6` `mTGADNV_S`
- `0x10B26` `mTGADNH_S`
- `0x10C16` `mTTQH0ST`
- `0x10C56` `mTTQH0STH`
- `0x12874` `mTTQH0STH`
- `0x128B4` `mTTQH0ST`

**Seven 1D vectors with exact data payload but no exact candidate-linked target axis:**
- `0x0E134` `mTA5N`
- `0x0E4B8` `mTFLTSP`
- `0x0E71C` `mTKCVSP`
- `0x0ED52` `mTSENNRPM`
- `0x0ED76` `mTSQASL`
- `0x0EDA6` `mTSTNGTM`
- `0x0F0C6` `mTTXNEL`

For these seven, retain the data conversion only as provisional donor correlation; axes must remain raw/index. Do not import an axis domain from a non-candidate-linked declaration.

**Cross-check:** the target trace records 3D-axis helper calls for the six maps and 2D-axis helper calls for the nine axis-linked vectors. The seven unlinked vectors show implementation-helper calls without an established physical axis. This corroborates the structural distinction; it does not prove downstream physical meaning.

## 3. Adjudication of the 34 M4R placements

### 3.1 Thirty-three symbol-ambiguous placements — HOLD IDENTITY, RETAIN ALL HYPOTHESES

These 33 candidates meet the dual-M4R exact-payload gate, but multiple different M4R symbols describe the same target bytes. The target payloads are flat, and no candidate-linked M4R axis evidence distinguishes the competing declarations. Do not select one name or one conversion simply because it appears first in a donor list.

**A. Twenty-three candidates: `Ctp_gear_n_mv_ftc` vs `Ctp_ovn_tq_cor_ena`**

`0x0DEE2`, `0x0E2D0`, `0x0E2F8`, `0x0E35C`, `0x0E368`, `0x0E4A0`, `0x0E500`, `0x0E508`, `0x0E6DC`, `0x0E72C`, `0x0E7A8`, `0x0E9EC`, `0x0ECB4`, `0x0ED4A`, `0x0ED5A`, `0x0ED62`, `0x0ED8E`, `0x0EDCE`, `0x0EDD6`, `0x0EDDE`, `0x0EF02`, `0x0EF16`, `0x0EFC6`.

The alternatives differ materially: engine-speed filtering time constant (seconds, /100) versus per-gear soft speed-limit enablement (no equivalent conversion). Keep raw identity scaling and both symbol hypotheses. A helper kind or vector length alone cannot establish whether a byte vector is a time constant or an enable selector.

**B. One ignition-related candidate:**
- `0x0A01A` — `ip_nr_mpl` vs `ip_nr_mpl_s` (stratified-mode variant).

Both declarations agree on 8×8 UBYTE geometry and identity conversion, but the operating-mode suffix is unresolved. Retain a neutral family-level description only if the XML can explicitly preserve the unresolved stratified-mode alternative; do not choose a subtype.

**C. Seven high-consequence four-way candidates:**

`0x0FB9C`, `0x10490`, `0x10670`, `0x10804`, `0x1082E`, `0x108FE`, `0x10A86`.

Alternatives are `Ctd_ovt_tq_t_max` (N·m·s), `ip_knks_err_rel[0]` (V), `ip_td_mpl` (ms), and `ip_td_mpl_s` (stratified multiple-spark dwell, ms). These conversions are not interchangeable. Retain raw identity scaling and every alternative. Do not promote a dwell-time, knock-threshold or over-torque interpretation without a discriminating target consumer/branch trace.

**D. Two transmission/drag-delay candidates:**
- `0x0FDB2`, `0x10780` — alternatives `Ctp_agb_csm_drag_red_dly_cor`, `Ctp_egb_dri_drag_red_dly_temp`, and `Ctp_egb_dri_neut_dly_temp`.

All three alternatives share the same /100 seconds conversion. A common provisional time conversion is defensible; the exact transition subtype is not. If promoted in a subsequent XML revision, use a neutral label such as “gearbox transition/drag-reduction delay — transition subtype unresolved”, preserve all three source symbols, and retain [P]/donor-only provenance. Do not select Drive→drag-reduction versus Drive→neutral.

### 3.2 One extent overlap — REJECT AS A SEPARATE OBJECT

- `0x0E418` — `id_maf_hb_min_knk_ad` alternative.

Its 16-byte UBYTE span overlaps the existing raw object `0x0E3FE`–`0x0E41E` (16×UWORD). This is a real storage-extent conflict, not a symbol-only ambiguity. Do not create a second editable table at `0x0E418`. Preserve the donor hypothesis and overlap explanation in the inventory; the existing target object remains the sole XML storage object until the width/layout conflict is resolved.

## 4. Adjudication of the 19 held Juke candidates

### 4.1 Thirteen duplicate-symbol cases — PARTIAL CLAIMS ARE PROMOTABLE

These are not six unrelated semantic exclusions. The alternatives share data conversions and, in 11 of the 13 candidate placements, exact candidate-linked target-axis raw vectors. The symbol suffix or operating-mode variant remains ambiguous, but common claims can be retained without choosing a false unique symbol.

| Target address(es) | Competing Juke symbols | Common claim safe to promote | Remaining ambiguity |
|---|---|---|---|
| `0x0D19E`, `0x11DC4` | `mTAPTR1` / `mTAPTR1_S` | APOST/APOTR1 conversion map; data ×0.11 deg; both target axes exact | Primary vs secondary calculation suffix |
| `0x0FE32`, `0x108BE`, `0x12644`, `0x1290E` | `mTBASP1_S`, `mTBASPDL1`, `mTSNWP1_S`, `mTSNWPDL1` | Pedal characteristic table 1; data ×0.125%; candidate-linked target axis exact | Base vs snow mode; primary vs secondary suffix |
| `0x10108`, `0x12704` | `mTEBRTH_S` / `mTENBRTH` | Engine-brake-region accelerator-ratio threshold; ×0.125%; target axis exact | Primary vs secondary suffix |
| `0x10AA6` | `mTFDMAX_S` / `mTTFDMAX` | Maximum driving-force table; 1 N per raw count; target axis exact | Primary vs secondary suffix |
| `0x10AC6`, `0x12754` | `mTFDMIN_S` / `mTTFDMIN` | Minimum driving-force table; 1 N per raw count; target axis exact | Primary vs secondary suffix |
| `0x10CA6`, `0x1298E` | `mTTRQRTO` / `mTTRQRT_S` | Torque-converter torque-ratio table; ×0.000976563; data conversion only | Primary vs secondary suffix; no exact target axis |

**Recommended implementation:** promote the common description/conversion only, use a neutral [P] family name, and list every competing symbol in the object description and evidence manifest. Do not promote a particular suffix. For `0x10CA6` and `0x1298E`, leave the axis raw/index because no exact candidate-linked axis declaration was found.

### 4.2 Six user-directed semantic-transfer exclusions — KEEP HELD

| Target address | Juke symbol | Disposition |
|---|---|---|
| `0x0E68C` | `mTINWFT` | Keep raw; no Juke physical semantics transferred |
| `0x0E694` | `mTISCPAMB` | Keep raw; no Juke physical semantics transferred |
| `0x0E6BC` | `mTISCTA` | Keep raw; no Juke physical semantics transferred |
| `0x0ED02` | `mTRPAMB` | Keep raw; no Juke physical semantics transferred |
| `0x0EF46` | `mTTMHOS` | Keep raw; no Juke physical semantics transferred |
| `0x0F0A6` | `mTTWN` | Keep raw; no Juke physical semantics transferred |

These remain explicit exclusions even where exact payload and donor conversion evidence exist. Do not silently reinstate them through a generic “common claim” promotion.

## 5. Selective target-code trace review

The artifact's `EM43A_TARGET_CODE_TRACE.tsv` was reviewed for the consequential conflicts, rather than treating helper-call evidence as a complete runtime trace.

| Candidate(s) | Target call evidence | What it establishes | What it does not establish |
|---|---|---|---|
| `0x0A01A` | `3D_AXIS`, helper `0x266B4`, call PC `0x71C1A`; R5=`0x0DC75`, R6=`0x0DC69` | A two-axis map lookup structure | `ip_nr_mpl` vs stratified `ip_nr_mpl_s` |
| `0x0FB9C`, `0x10490`, `0x10670`, `0x10804`, `0x1082E`, `0x108FE`, `0x10A86` | `2D_IMPL` / `2D_AXIS` calls; PCs retained in target trace TSV | Candidate-specific helper use and some raw axis/query register candidates | Knock voltage vs dwell time vs over-torque units or the downstream consumer |
| `0x0FDB2`, `0x10780` | `2D_IMPL` at `0x0FDB2`; `2D_AXIS` at `0x10780` | Distinct helper/call contexts | Which of the three gearbox transition delays is selected |
| 23 `Ctp_gear_n_mv_ftc` / `Ctp_ovn_tq_cor_ena` placements | Mixed `2D_IMPL` / `2D_AXIS` helper observations | Target pointer/call evidence exists | Whether a candidate's bytes are a time constant or enable selector |

The trace export explicitly uses a bounded 56-byte linear register window and a nearest-prologue heuristic. It does not provide complete CFG/dataflow, proven function boundaries, query producers, selector branches or downstream consumers. Raw EM43A LST files were not present in the workflow checkout. Consequently, the targeted review did **not** produce an L5 semantic discriminator for the M4R conflicts. No L5 promotion is claimed.

This is a deliberate stop, not a failure of the L4 definition standard. The next useful trace must recover the relevant caller CFG and the use of the returned value, especially for the seven knock/dwell/over-torque candidates. Repeating bounded helper-call scans will not resolve these unit conflicts.

## 6. Next implementation actions

1. Extend the Juke promotion gate to support common-claim/partial promotions for the 13 duplicate-symbol cases, preserving variant alternatives and the six exclusions.
2. Add the common /100 s conversion to `0x0FDB2` and `0x10780` only if the next XML revision can retain the unresolved transition alternatives visibly.
3. Keep the 23 time-constant/enable-selector candidates and seven knock/dwell/over-torque candidates raw until a real target CFG/consumer discriminator exists.
4. Keep `0x0A01A` at family-level/raw identity scaling until the ignition-mode subtype is distinguished.
5. Keep `0x0E418` out as a separate object because it overlaps `0x0E3FE`.
6. Regenerate the XML and evidence manifest only after the partial-claim logic has dedicated tests; rerun the pinned workflow and verify XML extents/unique storage addresses.

**Lifecycle:** WO90293 remains **IN_PROGRESS** pending implementation of the partial-claim decisions and final validation. PR #74 remains **DRAFT**. No merge, production calibration update, EL19A definition change, or vehicle-tuning claim is authorized by this review.


## Implementation and regenerated XML validation — 2026-12-13

Implemented in `tools/em43a_cross_rom_consensus_enrichment.py` with regression coverage in `tests/test_em43a_cross_rom_consensus_enrichment.py`.

- **13 Juke common-claim promotions** implemented. The selector now accepts only six explicitly enumerated competing-symbol families when all exact-payload declarations agree on target dimensions, storage and data conversion. Exact target-axis links are promoted only when every competing declaration resolves to the same target axis address and conversion. The donor alternatives remain visible in the XML description and promotion manifest; no unique suffix, base/snow mode or primary/secondary variant is chosen.
- **Six Juke semantic-transfer exclusions** remain held and are enforced by an exact-set runtime invariant.
- **Two M4R common-delay conversions** added at `0x0FDB2` and `0x10780`. Both independent source-paired M4R records support the same `/100 seconds` conversion across the three retained hypotheses. The XML uses a neutral “Gearbox transition delay — transition subtype unresolved” label. The `0x10780` axis is retained as raw target data; no axis semantics are imported.
- Added invariants requiring the exact 13-address Juke partial-promotion set and exact two-address M4R common-delay set. Unknown Juke multi-symbol families and incompatible conversions remain held. Regression tests cover both successful common-claim promotions and unresolved/conflicting alternatives.

### Pinned workflow result

- Workflow: [EM43A M4R-First Evidence Pass](https://github.com/ihatealladvertising/EL19A-/actions/runs/49072677215) — **SUCCESS**.
- Tested head commit: `d9e0c739f6f114f20e8427751bac25adde353ffa`.
- All 22 consensus unit tests passed; alias resolver/scanner regressions passed; pinned alias-aware scan passed; independent M4R-712/M4R-746 pass passed; Juke/M4R enrichment passed; artifact upload passed.
- Workflow artifact ID: `16658946034`; ZIP SHA-256: `c3b301572ef0490fb10b059ce1c6969a15c70a7c903c0dacb2197aab2287efea`.
- Regenerated XML: `EM43A_CROSS_ROM_CONSENSUS_V1.xml`; SHA-256: `1bd6e4167c2f5954943c18aeef840c829738a70fdb9fc13b901d5645962b3150`.
- Final XML contains 221 data objects: 199 raw structural objects, 35 Juke L3 objects (13 common-claim additions), and 22 M4R L4/common-conversion objects (two new delay entries). Unique top-level data addresses, XML parse and target ROM extents passed workflow validation.
- Coverage manifest: 35 Juke L3 promotions, six held/excluded Juke candidates, 22 M4R flat L4/common-conversion objects, 32 M4R ambiguous/unsafe placements still omitted, and 221 XML data objects. The 32 omitted M4R placements comprise 31 unresolved symbol/semantic cases and the one storage overlap.

**Lifecycle intentionally unchanged:** WO90293 remains **IN_PROGRESS** for review/acceptance. PR #74 remains **DRAFT** and unmerged. No EL19A definition or production calibration was changed.
