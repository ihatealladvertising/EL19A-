# EL19A Master Function Atlas — Nissan chain / calculation / function / patent correlation V1

**Target:** Nissan VERSA f501.bin / FID `8CMCKRN5` / SH7058-SH705822N  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (27,045,080 bytes)  
**Status:** V1 correlation tranche published; WO90394 remains IN_PROGRESS.  
**Disposition:** RECORD_ONLY; no ROM, calibration, A2L, XML/XDF, tooling or hardware changes.

## 1. What this atlas combines

This is one integrated overlay, not three independent symbol and call-chain lookup reports. Each correlation is joined from:

1. **Target chain fingerprint:** pinned EL19A function entries/candidate extents, call/helper sequence, query and branch shape, exact PC anchors, ROM access, RAM staging and downstream handoff.
2. **Nissan A2L symbol/function/signal relationships:** symbol kind/description, AXIS_PTS/CHARACTERISTIC/MEASUREMENT links, COMPU_METHOD or conversion data where relevant, and the native FUNCTION_LIST membership where actually declared.
3. **Calculation correspondence:** target SH-2 arithmetic, operand width/signedness, shifts, multiply/divide, clamp, interpolation, normalization and target result transformation compared with the donor formula and patent equation.
4. **Nissan patent chain pattern:** the specific claimed/disclosed sequence, equations, state/selector/qualification order and signal handoffs—not a generic patent title resemblance.
5. **Target ROM/runtime atlas overlay:** exact ROM object, target function ID(s), runtime RAM nodes, physical R region and functional Z zone, and the first established consumer or open endpoint.

Each dimension is separately assessed. No aggregate score lets a symbol match conceal a calculation mismatch. A2L FUNCTION_LIST means the donor A2L declares membership; it does not prove donor executable call order or an EL19A equivalent.

## 2. Published package and coverage

| Artifact / population | Count | Interpretation |
|---|---:|---|
| Target function/GBR entry candidates | 1,877 | Existing WO65116 map joined to the current R/Z atlas |
| WO65120 call summary | 1,862 | Separate denominator; exact-label join leaves 24 candidate entries without a summary row |
| Resolved static call edges | 6,118 | Existing WO65120 direct/resolved edge inventory |
| Unresolved indirect/unhandled call observations | 233 | Retained as unresolved edges; no callee invented |
| ISR/vector-to-handler edges | 342 | Existing WO65120 bounded vector map |
| Dispatch-table target edges | 17 | Existing dispatch table target records |
| Base typed relationship graph | 10,374 | Calls, unresolved calls, R/Z memberships, ISR and dispatch relations |
| Function/ROM/RAM node index | 7,879 | Stable node identifiers for graph joins |
| ROM effective-address access relations | 1,053 | Separate source-PC observations |
| RAM access relations | 22,577 | Exact-key merged WO65117/WO65118 observations, split into six TSV parts |
| Nissan symbol correlations | 15 | Target-object-to-donor-symbol/relationship rows including rejected candidates |
| Chain-pattern comparisons | 3 | VTC, APS/TPS degraded mode, QH0/TVO/ETC |
| Integrated ROM-object correlation rows | 15 | Primary multi-layer ledger |
| Dangling references / duplicate graph-edge IDs | 0 / 0 | Pre-publication node-reference and edge-ID validation |

**Function-boundary caveat:** WO65116 entry/end pairs are *index-derived candidate extents*, not a complete instruction-level adjudication of every function boundary. R/Z memberships for those rows use candidate-interval overlap. The 24 no-summary rows remain visible; do not reinterpret them as definitely missing routines. The call map is static and bounded: its 233 unresolved indirect/unhandled sites are not silently treated as no-calls.

The base graph and data-access relations are separate files for size and domain clarity. Consumers should use the stable node IDs in `EL19A_MASTER_FUNCTION_NODE_INDEX_V1` and join the relationship TSV plus the ROM/RAM access relation TSVs. Do not assume the 10,374-edge base graph already includes the 23,630 access-edge supplement.

## 3. Integrated exemplar A — VTC feed-forward command path

**Target path:** `sub_AE8CE → sub_AEE10 → sub_AF014 → sub_AF17A(slot 0) → FFFF1D74 → snapshot FFFF1D0A → sub_AF484 / ATUII_BFR7B_W`.

Key target nodes:
- `FN_0AEE10` in Z18 reads `0x0A452` at PC `0xAEE4C`. The 8×8 UBYTE result is applied to a centered request delta and divided by 100 before the P-term is staged at `FFFF16FC`.
- `FN_0AF014` in Z18 reads `0x0F48E` at PC `0xAF142`. Its eight coolant knots use target AN27 ECT, fixed from −40°C to 100°C in 20°C steps.
- `FN_0AF17A` receives slot index zero from the direct callback call at `0xAE6C4`; the result flows through `FFFF1D74`, the end-of-sweep snapshot to `FFFF1D0A`, and the BFR7B write path at `0xAF592` in `FN_0AF484`.

**A2L convergence:**
- V6 RFCC `mMKPVTC/mMKPVTCL` are native UBYTE 8×8 P-gain maps in `KF7-393.1C[8]`, the C-VTC controller function.
- V6 RFCC `mTVTBASE/mTVTBASEL` are native eight-point coolant-indexed neutral-position duty curves in the same C-VTC function group.
- The M4R-712/746 pair provides related-engine controller/signal context, including a P-gain family, but those two variants are correlated cross-architecture observations, not independent target proof. VQ40 XDF base-duty material is a secondary role corroborator only.

**Calculation convergence:**
- Target P-gain application explicitly divides by 100; V6 donor A2L provides a percentage/count gain interpretation.
- Target Channel-7B compare scale is 0.3900% per command count; V6 `COMP_0021` is 0.390625% per count. Target battery normalization uses 150 counts at 0.08 V/count, or 12.00 V nominal.
- These matches are strong at the function/calculation-class level. Target raw table values differ from V6 values; no donor values or donor scaling is copied.

**Patent comparison:**
- US6637391B2, description lines 405–410, discloses a VTC feedback-to-feedforward handoff during soft-landing.
- US6729280B2, description lines 123–125 and 218–222, describes cam/crank phase feedback and reference-position learning.
- Target evidence establishes a feed-forward command/PWM path. A target PHASE terminal-65 receive path, measured-phase feedback into the controller, learned-reference stage and physical board-to-solenoid connection are not established in this chain.

**Result:** strong multi-source VTC feed-forward function correlation, with exact symbol identity, phase feedback and physical output endpoint left open.

## 4. Integrated exemplar B — APS/TPS degraded-mode correlation

**Target path:** paired target mismatch-state producers `FN_0670A4` / `FN_067110` → validation and qualification → `FN_049558` threshold contribution at `0x0F0B2`; a related TPS deviation comparison is read by `FN_0816FE` at `0x09828`.

Target facts retained:
- `sub_670A4` reads `FFFF34E1` and creates a P2138-associated status bit; `sub_67110` reads `FFFF34E7` and creates a P2135-associated status bit.
- The qualification/consumer path tests paired status and additional gate fields before the `0x0F0B2` lookup contribution.
- The `0x0F0B2` target table contributes on the below-threshold side in this path. Do not label it a conventional high-side vehicle-speed rev limiter.
- `FN_0816FE` reads target UWORD_BE scalar `0x09828` (raw `0x2000`) as a TPS-related deviation threshold.

**A2L convergence:**
- V6 RFCC places `mTSENNRPM` and `mTPSLMT` in native `KF7-450.50[10]`, described as “Software limp home”, alongside `mETCLHM`, `mfAPSSLH` and `mfTPSSLH`.
- Juke RFCC supplies same-name/payload corroboration for `mTSENNRPM`, but Juke's A2L has no native FUNCTION/FUNCTION_LIST records. It is not credited with function membership.

**Patent comparison:**
- US6209518B1, description lines 266–290, describes a staged remaining-sensor fail-safe and a second default-position hold qualified by deceleration detection.
- US6276331B1, claims 1–2, lines 452–457, describes limiting the rate of increase and optionally the absolute value of a remaining APS signal.
- These patent stages give discriminating predictions for target gates. The complete staged deceleration/default-position sequence and physical identity of the target channel bits are still unresolved.

**Result:** strong degraded-mode/software-limp-home context correlation; exact target purpose of `0x0F0B2` remains provisional. Preserve comparator polarity and the target's below-threshold contribution.

## 5. Integrated exemplar C — QH0/TVO conversion and ETC weighted-lag chain

**Target table families:**
- Low-flow QH0: `0x10EEA ↔ 0x1100A` (axis/curve family).
- High-flow QH0: `0x10F2A ↔ 0x1104A`.
- TVO conversion: `0x0F712 ↔ 0x10F8A`.
- Separate upper-limit schedules: `0x0F3D6` and `0x0F3DE`.
- Internal target conditioning lookup: `0x0FEE0`.

**Function and calculation path:**
- `FN_06B160` / `FN_06B484` host the QH0 table-family readers and reciprocal flow/curve calls.
- TVO table access at PC `0x67070` is an interior block of `FN_066CDC` (`sub_66CDC`), not a separate function entry. Its result is staged to `FFFF33EC` and consumed in the subsequent conversion path including `FN_065B3A`.
- The `0x0FEE0` lookup is read at PC `0x369EA` in `loc_369D0`; that code label is not given an invented function entry. Result conditioning proceeds through `FN_036A08`, `FN_036A26`, and `FN_036E02`, with `FFFF1840` the new command operand, `FFFF1810` the prior filtered state and `FFFF1820` a separately identified comparison operand.
- Target `sub_36A26` computes `(new × 26 + old × 230) >> 8`, with `K=26/256`, `1−K=230/256`, a state-bit pass-through choice and an endpoint ±1 nudge.

**A2L convergence:**
- V6 RFCC has native multi-membership groups for `mTTQH0ST` / `mTTQH0STH` and `mTTGTVO`; the latter has 20 native FUNCTION_LIST memberships, including ETC/QH0 function families and a linked `mATGTVO` axis.
- Juke supplies source-local `mTTGADNV/H` axis and upper-limit names; no Juke function membership is inferred.
- These declaration relationships support a strong QH0/TVO family correlation. Their native membership is many-to-many; it is not a single donor function or runtime call sequence.

**Patent comparison:**
- US6276333B1, third embodiment, FIGS. 12–13, steps S31/S41/S42 and Equation 3, description lines 382–396, discloses a first-order weighted average:
  `tQH0PTD = K × tQH0AP + (1−K) × tQH0PTD[-1]`.
- The target `sub_36A26` equation has the same weighted-average structure. This is a direct calculation-pattern match. The patent's rising-demand/QH0/APS gate and opposite-direction direct-store behavior differ from the target's local status-bit gate and ±1 endpoint nudge. Physical `tQH0` variable identity and units are not inferred.
- `0x0FEE0` → V6 `mTATVO` is explicitly rejected as a false friend: target 64-entry UWORD geometry/query and downstream conditioning do not match the donor definition.

**Result:** direct weighted-lag calculation-pattern match to the patent and strong QH0/TVO multi-source family correlation, with target physical units, `FFFF1820` producer and ETC actuator endpoint unresolved.

## 6. Candidate crosswalk outcomes

The symbol crosswalk preserves positive, partial, target-only and rejected rows. Specifically:
- Strong VTC calculation/function analogues: `0x0A452 ↔ mMKPVTC/mMKPVTCL`; `0x0F48E ↔ mTVTBASE/mTVTBASEL`.
- Strong degraded-mode context: `0x0F0B2 ↔ mTSENNRPM`; related `0x09828 ↔ mTPSLMT`.
- Corroborated QH0/TVO families: `0x10EEA/0x1100A`, `0x10F2A/0x1104A`, and `0x0F712/0x10F8A`.
- Two distinct TVO upper-limit schedule candidates `0x0F3D6` and `0x0F3DE` remain separate; identical or similar payload is not used to merge them.
- `0x0AF72` donor angle-map suggestions are rejected as exact matches; `0x0ADF2` is retained as the stock-neutral paired lookup without a donor symbol; `0x0FEE0 → mTATVO` is rejected.

## 7. Confidence and source boundary

- Function index starts/ends are WO65116 index-derived candidate extents; they are not final listing boundary adjudications.
- Donor A2L function memberships describe the donor declaration graph. They are not donor executable call graphs.
- V6 is paired SH7058RFCC evidence, not the target's exact firmware/application. Juke is a related SH7058RFCC symbol/geometry reference, but has no native FUNCTION/FUNCTION_LIST. M4R-712/746 are close engine-family references from a different architecture and are correlated variants.
- Patent pattern comparison provides algorithmic/strategy recognition. Patent text does not assign target ROM addresses or prove the exact firmware implementation.
- Target ROM/RAM addresses, donor addresses, ROM file offsets, peripheral addresses and listing PCs remain distinct domains.
- Static data-access rows are observations, not proof of runtime branch feasibility or physical sensor/actuator identity.

## 8. Next high-value discriminators

1. VTC: locate or close the PHASE input/measurement route and reference/learning path; preserve the proven feed-forward path and avoid relabeling it closed-loop.
2. ETC: trace `FFFF1820` producer and the true timer/port/motor endpoint from the existing actuator boundary.
3. APS/TPS: resolve channel identity for `FFFF34E1` / `FFFF34E7` and producers/lifecycle for the qualification flags before upgrading `mTSENNRPM` from context correlation.
4. Fuel/ignition: run the same multi-source chain/calc/A2L/patent overlay on the already-established target fuel and ignition pathways, reusing their completed target traces.
5. Function boundaries: adjudicate candidate entry aliases/interior labels and unresolved call paths against the pinned LST, without broad rescanning.

## 9. Source records

- Target VTC: `EVIDENCE/EL19A_WO90375_FULL_CHAIN_SYMBOL_AND_CALC_XREF_V1_2027-01-01.md`; `CONTROL/WO90375.md`.
- APS/TPS: `EVIDENCE/EL19A_0F0B2_APS_TPS_LIMP_HOME_CROSSWALK_AND_PATENT_CONTEXT_2026-12-27.md`; `EVIDENCE/EL19A_0F0B2_NISSAN_MTSENNRPM_SYMBOL_CORRELATION_V1.md`; `FINDINGS/records/FND-000085.md`; `CONTROL/WO90228.md`.
- ETC/QH0/TVO: `EVIDENCE/EL19A_THROTTLE_TABLE_PATTERN_MATCH_REGISTER_2026-12-22.md`; `EVIDENCE/EL19A_V23_XDF_A2L_REFINEMENT_2026-12-23.md`; `CONTROL/WO65132.md`; `CONTROL/WO65313.md`; `CONTROL/WO65493.md`; `EVIDENCE/EL19A_ETC_ACTUATOR_BOUNDARY_TRACE_V1.md`.
- Nissan A2L function membership package: `EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_2_memberships.tsv` (5,143 membership edges, source-scoped V6 records; no Juke FUNCTION_LIST).
- Patent source links: US6276333B1, US6209518B1, US6276331B1, US6637391B2, US6729280B2 as cited above.
