# EL19A throttle-table pattern-match register — 2026-12-22

**Disposition:** RECORD_ONLY — candidate-pool synthesis; no ROM, LST, XML, catalogue, workbook, A2L, script, or calibration-value changes.  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Repository baseline inspected:** `main` at `940370114d607ca4a0122131d019b5663fb56bd6` (2026-12-22).  
**Purpose:** consolidate the throttle-related table-family identifications from existing target/cross-ROM evidence using pattern matching and elimination. This is not an exhaustive firmware proof exercise and does not create a new WO, FND, or REC record.

## 1. Method and interpretation boundary

The objective is to identify the most likely members of a bounded pool of known calibration families. The practical discriminators are:

- geometry and element type;
- raw value pattern and monotonicity;
- explicit-axis shape and point count;
- exact payload equality between target placements and mirror banks;
- exact or repeated payload matches across related SH7058 ROMs;
- donor A2L characteristic/axis relationships and function names;
- target lookup orientation, query family, and immediate role where already available.

A full physical source-to-actuator proof is not required to retain a strong family match. Conversely, a donor name, scale, or a plausible numerical range is not target proof. Conclusions below therefore distinguish **family identification** from **target physical units / actuator semantics**.

The working model is distributed: the identified EL19A set separates pedal progression, demand correction, QH0/flow conversion, TVO conversion/limiting, and final throttle-target conditioning. No single pedal-to-throttle-angle map has yet been matched confidently.

## 2. Candidate register — primary throttle-related families

| Rank / family | EL19A objects | Best match | Pattern fit | Current disposition |
|---|---|---|---|---|
| 1. Low-flow QH0 | `0x10EEA` ↔ `0x1100A`; mirrors `0x12BDE` ↔ `0x12CBE` | `mTTGADNV` / `mTTQH0ST` | 32-point UWORD_BE reciprocal pair; exact target mirror payloads; V6 and Juke SH7058 A2L declarations converge; target callers use reciprocal argument roles | **CORROBORATED family match**; donor conversions remain consensus/provisional |
| 2. High-flow QH0 | `0x10F2A` ↔ `0x1104A`; mirrors `0x12B9E` ↔ `0x12C7E` | `mTTGADNVH` / `mTTQH0STH` | Same discriminating pattern as low-flow pair; separate high-flow vectors and target lookup paths; exact target mirror payloads and donor convergence | **CORROBORATED family match**; donor conversions remain consensus/provisional |
| 3. TVO / flow reciprocal conversion | `0x0F712` ↔ `0x10F8A`; mirrors `0x128FE` ↔ `0x12D58` | `mATGTVO` / `mTTGTVO` | 32-point UWORD_BE reciprocal lookup pair; exact target mirror payloads; donor A2L links `mTTGTVO` curve to `mATGTVO` axis; target callers reverse vector roles | **STRONG FAMILY CANDIDATE**; target physical units and donor scale not settled |
| 4. TVO upper-limit schedules | `0x0F3D6` and `0x0F3DE`; axes `0x0F3C6` and `0x0F3CE` | `mTTVOULM` / `mTTVOULMS` | Separate 8-point UBYTE readers; target payloads and axis vectors are byte-identical; interpolated outputs are multiplied by 13 and clamped in the TVO calculation path | **STRONG LIMIT-SCHEDULE MATCH**; exact operating-mode distinction and angle units remain unresolved |
| 5. ETC throttle-target conditioning | `0x0FEE0` | Generic 64-point ETC throttle-target conditioning lookup | 64-entry UWORD_BE fixed-grid helper; output feeds clamp and first-order filter before target/feedback comparison | **TARGET FUNCTION CONTEXT ESTABLISHED**; not a 32-point `mTATVO` match and physical output units remain unresolved |

### 2.1 QH0 low-flow pair

- `0x10EEA`: `mTTGADNV` candidate.
- `0x1100A`: `mTTQH0ST` candidate.
- Exact target payload mirrors: `0x10EEA == 0x12BDE`; `0x1100A == 0x12CBE`.
- Both V6 SH7058 and Juke/X12C SH7058 A2Ls independently declare matching 32-point UWORD structures and the same conversion coefficients for this pair.
- Target `sub_22FAC` readers use the two vectors in reciprocal roles. This is stronger than an address-neighbour or dimensions-only resemblance.

**Decision:** retain as the low-flow QH0 / throttle-flow-potential family. Keep donor `cm²/rp` and percent display conversions labelled consensus/provisional, not as firmware-proven EL19A physical units.

### 2.2 QH0 high-flow pair

- `0x10F2A`: `mTTGADNVH` candidate.
- `0x1104A`: `mTTQH0STH` candidate.
- Exact target payload mirrors: `0x10F2A == 0x12B9E`; `0x1104A == 0x12C7E`.
- Donor declaration convergence and reciprocal target lookup behavior parallel the low-flow pair.
- The upper path has its own query transformation; it must not be represented as an identical duplicate of the low-flow operating range.

**Decision:** retain as the high-flow QH0 / throttle-flow-potential family. Keep donor conversions provisional.

### 2.3 TVO / flow reciprocal pair

- `0x0F712` and `0x10F8A` are each 32-point UWORD_BE vectors.
- Exact target mirrors: `0x0F712 == 0x128FE`; `0x10F8A == 0x12D58`.
- Donor A2L evidence associates `0x10F8A`'s payload family with `mTTGTVO` and its paired vector with `mATGTVO`.
- Target lookup callers reverse the vectors' value/axis argument roles. Other target arithmetic uses a shifted lookup result and additional divisors/clamps; donor display conversions are not simply executed by the target code.
- The donor `COMP_0130` conversion has a parser-versus-ASAM normalization disagreement recorded in WO70102. Do not treat a copied `0.0275 deg/count` conversion as settled.

**Decision:** this is the best match for the TVO-to-flow / flow-to-TVO conversion family. The family name is a strong cross-ROM candidate; target units and exact conversion multipliers remain unresolved. Preserve raw UWORD storage until the duplicate XML views are reconciled.

### 2.4 TVO upper-limit schedules

- Data: `0x0F3D6`, `0x0F3DE`.
- Axes: `0x0F3C6`, `0x0F3CE`.
- Both data curves contain `FF FF 43 43 A8 C4 E0 FF`; both axes contain `00 01 02 1C 58 68 70 80`.
- They have separate target readers/call paths. The output is multiplied by 13 and clamped before it contributes to the TVO-related calculation.
- The same stored payload does not prove the two paths correspond to named main/sub or transmission modes. The donor labels `mTTVOULM` / `mTTVOULMS` are useful candidates, not a target-side mode decode.

**Decision:** retain both as separate TVO upper-limit schedule candidates. Do not merge their definitions or transfer the donor degree/RPM conversions.

### 2.5 `0x0FEE0` — ETC throttle-target conditioning

- Correct target geometry is 64 UWORD_BE entries (128 bytes), not the historical 32-entry interpretation.
- Target query is `U16[FFFF184C] << 4`; helper saturation at `0x3F00` addresses element 63.
- Result stages at `FFFF84A6`, is clamped/staged through `FFFF1840`, and is first-order filtered into `FFFF1810`.
- `sub_36E02` compares filtered target state `FFFF1810` with state `FFFF1820`. This places the lookup in the ETC target-conditioning / target-feedback software path.
- No target output conversion or physical unit has been established.

**Elimination:** the V6 donor `mTATVO` comparison is not a valid semantic identification. That donor declaration is 32-point UWORD, while EL19A's helper access requires 64 entries. The previous exact-dimensions rationale is superseded by FND-000021 / REC-000024. The earlier MAF-transfer interpretation is also rejected as the target consumer places the value in the ETC throttle-target conditioning path; the diagnostic PID 0x10 use does not turn the table into a physical MAF sensor transfer.

**Decision:** retain as a 64-point ETC throttle-target conditioning lookup, not as `mTATVO`, not as a proven TVO-angle curve, and not as a MAF calibration.

## 3. Pedal progression — upstream demand maps, not direct TVO maps

This family belongs in the throttle-control inventory, but it must be kept distinct from the TVO conversion and limiter families.

| Role | Main / alternate placements | Exact payload relationship | Geometry / query |
|---|---|---|---|
| Pedal curve 1 | `0x10206`, alternate `0x10CC2`; mirrors `0x12A4E`, `0x12D18` | `0x10206 == 0x10CC2 == 0x12A4E == 0x12D18` | 16×1 UWORD_BE; explicit axis `0x109B4` / mirror axis `0x12C3E`; query `U16[FFFF9878]` |
| Pedal curve 2 | `0x10226`, alternate `0x10CE2`; mirrors `0x12A6E`, `0x12D38` | `0x10226 == 0x10CE2 == 0x12A6E == 0x12D38` | 16×1 UWORD_BE; same query/axis family |
| Blend weights | `0x0C3D6`, mirror `0x11944` | exact target mirror payload | 8×8 UWORD_BE Q15 weighting surface |
| Optional post-blend gain | `0x10246`, mirror `0x12A8E` | exact target mirror payload | 16×1 UWORD_BE scaling lookup |

The query family is an internal normalized APS count (nominally 0–800 in the documented path), not a percent axis. The paired curve results are blended with the Q15 weight surface and pass through additional gain/limit arithmetic to produce the internal pedal-demand value at `FFFF1000`. That demand value is subsequently consumed by downstream correction surfaces.

The donor names `mTBASPDL1/2` are the best SH7058 family labels. Their fit is supported by the target query and role plus cross-ROM pattern, but they should remain candidate/consensus naming rather than a claim that the curves directly command throttle angle.

**Selector-polarity discrepancy:** `CONTROL/WO65305.md` records `FFFF1E13.bit3 SET` selecting `0x10206/0x10226` and CLEAR selecting `0x10CC2/0x10CE2`. The later `EVIDENCE/EL19A_FFFF9878_ELEVEN_TABLE_GROUP_V1.md` records the opposite clear/set polarity. This register therefore records only that bit 3 selects the two payload-identical placement pairs; it does not repeat either polarity until the inherited source discrepancy is reconciled. The payload-family identification is unaffected.

**Decision:** retain as pedal progressivity/demand shaping. Do not rename these as `mTTVOMP` or direct target-throttle-angle maps.

## 4. Adjacent demand/correction surfaces — retain, but do not promote as TVO maps

| Objects | Best current classification | Why they are not yet identified as direct throttle-angle maps |
|---|---|---|
| `0x0D456`, `0x0D656`; mirrors `0x121C4`, `0x123C4` | Two distinct 16×16 UWORD_BE weighted correction surfaces; candidate donor family `mTAPTR1/2` | They act downstream of pedal demand and feed a correction stage. The normal-path axis/query anomaly recorded in FND-000059 makes a clean conventional 2D physical interpretation unsafe. No target output is proven to be a direct TVO-angle command. |
| `0x0C756`, `0x0C956`; mirrors `0x119C4`, `0x11BC4` | Separate 16×16 UWORD_BE correction surfaces with offset-binary-style target arithmetic | Target code uses them in a correction/inversion network. Their placement and payload patterns support a correction family, not a standalone throttle plate angle map. |
| `0x0CD56`, mirror `0x11FC4` | 16×16 UWORD_BE bidirectional QH0/torque-conversion candidate | Important to the broader demand/torque/flow chain, but the target's `0x8000)-centred conversion behavior is not itself a throttle-opening map. |
| `0x10954` | Peak torque-request ceiling candidate | It limits an upstream torque request before inverse conversion; no TVO-angle unit is established. |

These are not discarded. They are kept in an adjacent correction/torque layer so they are not incorrectly merged with the better-matched pedal, QH0, TVO-conversion or TVO-limiter families.

## 5. Candidate eliminations and false matches

### 5.1 `0x0A0E2` / `0x0A272` are not the pedal-to-throttle map

- They are separate 4×4 UBYTE objects sharing axes `0x0E002` and `0x0E006`, but they have distinct readers and different result paths.
- Target-side evidence places their results in ignition/timing processing; `0x0A0E2` also has a gain-blended ratio-multiplier consumer.
- The old "accelerator pedal to throttle target" wording is not supported by the target consumers.
- Shared axes or legacy XML/tune-plan titles do not make them ETC maps.

**Decision:** eliminate both from the throttle-map candidate pool. Preserve their separate ignition/other lookup identities and do not merge them.

### 5.2 `0x0FEE0) is not `mTATVO` and is not a physical MAF transfer

- Its corrected target size is 64 UWORD entries, invalidating the older 32-point donor dimensions match.
- The observed result path conditions an ETC target before filtering and comparison with position state.
- Its role in the reported PID 0x10 calculation is a software reuse/diagnostic path, not proof of a physical MAF sensor curve.

**Decision:** retain only as a target-side ETC throttle-target conditioning lookup with unknown physical units.

### 5.3 Do not promote the correction surfaces by broad semantic resemblance

- `0x0D456/0x0D656` are not confirmed drive-force or TVO maps.
- `0x0C756/0x0C956` are not confirmed TVO-angle maps.
- `0x0C3D6` is a Q15 blend-weight map, not a pedal curve.
- `0x0CD56` is an adjacent torque/QH0 conversion surface, not a throttle-opening map.

**Decision:** retain these in their own correction/weight/torque classes, pending a stronger pattern match.

## 6. The unresolved `mTTVOMP` question

No convincing EL19A match for the donor `mTTVOMP` "pedal-to-target throttle opening" characteristic has been identified in this candidate set.

The tempting assignments are not supported:

- `0x10206/0x10226) and alternate placements are APS progressivity/demand curves.
- `0x0A0E2/0x0A272) belong to separate ignition-related lookup paths.
- `0x0F712/0x10F8A) are the better match for the reciprocal TVO/flow conversion pair.
- `0x0F3D6/0x0F3DE) fit the upper-limit schedule family.
- `0x0FEE0) is a 64-point ETC target-conditioning lookup, not a 16-point or 32-point pedal map.

**Disposition:** `mTTVOMP` remains **NOT LOCATED in the reviewed candidate pool**. This is not proof that such a characteristic is absent from the ROM. Do not force the label onto a structurally/functionally mismatched object.

## 7. V23 XML consistency issue to carry forward

The 2026-12-22 whole-XML pass found duplicate storage-address views with conflicting semantics or scalings in the three 32-point vector families. The affected addresses include:

- `0x0F712`: raw / temperature-compensation wording versus throttle-flow percentage or TVO-family axis interpretations.
- `0x10F8A`: raw versus TVO-angle-axis display.
- `0x128FE`: raw / temperature-compensation wording versus TVO-family axis interpretation.
- `0x12D58`: raw versus throttle-flow percentage / TVO-family curve interpretation.
- `0x12B9E`, `0x12BDE`: per-revolution-side vector versus percentage-axis views.
- `0x12C7E`, `0x12CBE`: raw mirror vector versus percentage-axis views.

The low/high QH0 vector pairs and the reciprocal TVO pair must be represented as paired objects, with both target lookup orientations retained. A vector must not be assigned a different physical unit just because one caller passes it as an axis instead of data.

**Reconciliation direction:** use family identity and target reciprocal-call patterns to remove contradictory duplicate-view labels; retain raw UWORD scaling where target conversion remains unresolved. No V23 XML edit is made by this record.

## 8. Consolidated control-path picture

This is a family-level map, not a complete instruction-level flowchart:

1. **APS progression:** 16-point pedal curves `0x10206/0x10226` (alternate payload placements `0x10CC2/0x10CE2`) are blended by `0x0C3D6` and scaled through `0x10246`, producing internal pedal demand at `FFFF1000`.
2. **Demand correction:** weighted correction surfaces `0x0D456/0x0D656` and further correction surfaces such as `0x0C756/0x0C956` sit downstream; their detailed physical units and direct actuator meaning remain unresolved.
3. **Torque / QH0 / flow conversion:** `0x0CD56` and the low/high QH0 reciprocal pairs connect torque/QH0 and throttle-flow-potential calculations.
4. **TVO conversion:** `0x0F712/0x10F8A) form the best-matched reciprocal TVO/flow family.
5. **TVO upper limits:** `0x0F3D6/0x0F3DE` provide separate target-side upper-limit schedule paths.
6. **Throttle-target conditioning:** `0x0FEE0` feeds the ETC target-conditioning and filtering path before comparison against position state.

No physical actuator-driver endpoint is claimed by this synthesis. Existing bounded ETC evidence reaches internal target/feedback software state; it does not prove a timer/PWM/H-bridge output or physical feedback-pin assignment.

## 9. Recommended disposition for the candidate pool

| Address family | Pool action |
|---|---|
| `0x10EEA/0x1100A`, `0x10F2A/0x1104A` and mirrors | **Retain** as corroborated low/high QH0 throttle-flow-potential family |
| `0x0F712/0x10F8A` and mirrors | **Retain** as strong TVO/flow reciprocal conversion family; raw physical scaling |
| `0x0F3D6/0x0F3DE` and axes | **Retain** as TVO upper-limit schedules; no donor angle/RPM scales |
| `0x0FEE0` | **Retain** as 64-point ETC throttle-target conditioning lookup; reject `mTATVO` / physical MAF identity |
| Pedal progressivity curves, blend and gain | **Retain** as upstream pedal-demand shaping; not direct TVO maps |
| `0x0D456/0x0D656`, `0x0C756/0x0C956` | **Retain separately** as correction surfaces; do not promote to TVO map labels |
| `0x0A0E2/0x0A272` | **Eliminate from throttle pool**; retain separate ignition-related identities |
| `mTTVOMP` | **Not located** in reviewed pool; do not assign by guess |

## 10. Source anchors and no-repeat list

This synthesis reuses existing repository evidence; no new broad scan or instruction-level disassembly was performed for this memo.

- [Whole-V23 vector relationship pass, 2026-12-22](EL19A_WHOLE_XML_VECTOR_RELATIONSHIP_PASS_2026-12-22.md)
- [ETC / pedal / QH0 batch solve](EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md)
- [Throttle-flow potential promotion V8](EL19A_V8_THROTTLE_FLOW_POTENTIAL_PROMOTION_V1.md)
- [FFFF9878 ten-table query cohort](EL19A_FFFF9878_ELEVEN_TABLE_GROUP_V1.md)
- [ETC actuator boundary trace](EL19A_ETC_ACTUATOR_BOUNDARY_TRACE_V1.md)
- [Weighted XML-directed targeted trace](EL19A_WEIGHTED_XML_TARGETED_TRACE_V1.md)
- [FND-000002 — F3D6/F3DE schedules](../FINDINGS/records/FND-000002.md)
- [FND-000009 — A0E2/A272 separation](../FINDINGS/records/FND-000009.md)
- [FND-000014 — 0F712/10F8A generic transfer pair](../FINDINGS/records/FND-000014.md)
- [REC-000016 — forward-query operand correction](../FINDINGS/reconciliations/REC-000016.md)
- [FND-000021 — 0FEE0 64-entry correction](../FINDINGS/records/FND-000021.md)
- [REC-000024 — 0FEE0 geometry and donor-match correction](../FINDINGS/reconciliations/REC-000024.md)
- [REC-000038 — A0E2/A272 consumer separation](../FINDINGS/reconciliations/REC-000038.md)
- [FND-000059 — D456/D656 normal-bank X-axis clamp](../FINDINGS/records/FND-000059.md)
- [WO65305 — pedal family target path](../CONTROL/WO65305.md)
- [WO65140 — rejected 0FEE0/mTATVO semantic match](../CONTROL/WO65140.md)

**No-repeat boundary:** do not repeat the already recorded 32-point vector extraction, QH0 target reader discovery, F3D6/F3DE lookup and ×13/clamp calculation, pedal-curve reader discovery, FFFF9878 producer/copy lineage, or 0FEE0 64-entry helper geometry without a new contradictory source or a specific discriminator.

**Next highest-value candidate-pool discriminator:** review the remaining unmatched 1D/2D throttle-family candidates against the `mTTVOMP` shape/function signature, while keeping the known pedal, flow, TVO-limit, and ETC-conditioning families fixed. A candidate should be retained when its dimensions, raw payload pattern, axes, cross-ROM identity, and available target role converge; do not demand a complete hardware-output proof for a family-level identification.

**Final boundary:** pattern match and elimination only. No performance adjustment, percentage increase, scaling change, XML promotion, or calibration write is authorized or implied.
