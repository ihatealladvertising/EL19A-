# EL19A ignition-chain progress — A2L-guided target matches (2026-12-25)

**Status:** incremental evidence record; no calibration XML/XDF edits in this commit.  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**Method:** theory-first A2L/XDF sequence. Predict the expected calibration relationship and shape from the donor function/symbol metadata, find the corresponding target object and caller/query/selector evidence, label only to the supported confidence, preserve raw scaling where target arithmetic does not prove physical units, then move to the next A2L clue. Downstream actuator closure is not a prerequisite for a well-supported structural identification.

## 1. Torque-down stage retard quantity pair — strong target match

| EL19A address | A2L symbol | A2L role |
|---|---|---|
| `0x0EAB8` | `mTKMRTRQH` | Torque-going-down stage retard quantity, high-octane |
| `0x0EAC8` | `mTKMRTRQR` | Torque-going-down stage retard quantity, regular |

The donor A2L defines two 16-point UBYTE curves in `KF7-320A.17[N]`. The target has matching 16-byte objects, and the target branch selects between them using `FFFF1D7D.bit7`: clear selects `0x0EAB8` (high-octane), set selects `0x0EAC8` (regular). The selection convention agrees with the already-traced high/regular ignition-trim pointer selector.

Both target payloads are all zero in stock `f501.bin`. Retain UBYTE/raw storage; do not import donor degrees conversion merely from the A2L description. The lookup results are staged at `FFFF1306` and `FFFF1307`. This supports the curve-family identity and selector relationship; it does not prove a final spark-angle join or nonzero stock effect.

**Disposition:** strong candidate labels for the pair, with explicit donor-family/target-structure caveat and raw Z scaling.

## 2. K2Y / K1 two-stage curve pair — strong structural match

| EL19A address | A2L symbol | A2L description |
|---|---|---|
| `0x0EA0C` | `mTKADVA` | K2Y table |
| `0x0EA14` | `mTKADVR` | K1 table |

The A2L places both eight-point UBYTE curves in `KF7-320A.15[4]`, the same function group as the initial-retard family. Their donor axis is shared and fixed at 0–56° in 8° increments.

Target `sub_45AB6`'s two-stage lookup path reads `0x0EA0C` first, then uses that result as the query for `0x0EA14`. The two results are staged separately at `FFFF1054+0x29B` and `FFFF1054+0x29A`. Target payloads are:
- `0x0EA0C`: eight zero bytes.
- `0x0EA14`: `05 05 08 0B 0B 0B 0B 0B`.

The two-stage dependency, dimensions and A2L function grouping support the K2Y-then-K1 mapping. The wider donor/corpus crosswalk contains alternative symbol associations for this ROM neighbourhood, so retain a confidence caveat rather than treating donor identity as independently proven. Keep target Z data raw UBYTE; donor output conversion is not target-side proof of degrees or final spark contribution.

**Disposition:** strong structural candidate labels; raw scaling; do not claim final timing closure.

## 3. Initial-retard family — five target branch windows

The V6 A2L declares five 4-point UBYTE curves in `KF7-320A.15[4]` (Initial Retard Calculation): `mTTRADV1`, `mTTRADV2`, `mTTRADV22` (special “when step from idle”), `mTTRADV3`, and `mTTRADV4`. Their donor fixed axis is 0, 1.4, 2.8, 4.2 deg; donor Z conversion is 1 deg/count. Neither physical conversion is transferred to EL19A.

Target `sub_45AB6` contains five branch-selected 4-byte UBYTE lookup windows:
- `0x0F312` @ `0x45BA4`: `07 0A 0F 0F`
- `0x0F316` @ `0x45C02`: `04 07 0A 0F`
- `0x0F31A` @ `0x45C1A`: `07 07 0A 0F`
- `0x0F31E` @ `0x45C7A`: `07 07 0A 0F`
- `0x0F322` @ `0x45C8C`: `04 07 0A 0F`

The selector forms a conditioned UBYTE difference from `U8[FFFF84B6]` and `U8[FFFF8527]` (zero when its enable/ordering conditions are not met), then indexes each window with `min(R7 >> 2, 3)`. The five lookups share the `sub_45AB6` initial-retard routine and common result store. This is a strong target/A2L **family-level** match. Do not assign the individual donor suffixes by address order: the exact branch-to-`mTTRADV1/2/22/3/4` mapping remains open.

**Storage representation:** the current curated definition now includes `0x0F312` and `0x0F31E` as separate 4-point roots; `0x0F316` remains one 8-byte root whose first and second four-byte halves are the separate windows at `0x0F316` and `0x0F31A`; `0x0F322` remains a distinct 4-point root. This preserves the packed storage without overlapping XML entries.

**Sink correction:** the instruction at `0x45C94` stores the selected byte using base `FFFF1054` plus `0x5C9`, i.e. `FFFF161D`. The earlier `FFFF15BD` sink label was incorrect. Rows AX-008 through AX-012 in `EVIDENCE/EL19A_SCALAR_ARRAY_COMPLETION/array_extent_register_v1.tsv` have been corrected to the common store at `FFFF1054+0x5C9 = FFFF161D` (PC `0x45C94`). `FFFF15BD` remains a RAM declaration in the inspected listing, not the destination of these five lookup branches. The downstream consumer of `FFFF161D` and a join to `FFFF85CB`/ATU-II timing remain unproven.

All target values remain `Raw_UBYTE`; sample-index axes are used. No degree-scale or suffix-specific labels are asserted.
## 4. Existing ignition-trim maps — A2L cross-reference reaffirmed, labels remain frozen

| EL19A address | A2L symbol | A2L role |
|---|---|---|
| `0x09B2E` | `mMADVTRMC` | Low-coolant trim |
| `0x09C2E` | `mMADVTRMH` | High-octane trim |
| `0x09DAE` | `mMADVTRMR` | Regular-fuel trim |

The three A2L maps are 16×16 UBYTE objects in `KF7-320A.9[9]`. This reaffirms the existing target family correspondence. It does not authorize a title rewrite, a donor x−64 conversion, or a change to the frozen target raw-UBYTE treatment. Preserve the current V23 titles and existing selector evidence.

## 5. Next A2L clue and unresolved families

Completed in the current sequence:
- `mPIADVAT/mADVPIAT`: provisional target-family match to reciprocal pair `0x0E2ED/0x0DE6E`; raw UBYTE and edit-coupled treatment retained.
- `mTADVC1/mTADVC2`: paired target query/axis match at `0x0E46C/0x0E47C`; see §6.
- `mTTRADV*`: five branch-selected target windows now carry a family-level `mTTRADV` label in V23; individual branch suffix mapping remains open; see §3.

**No target match for `mTVTCNK`:** the donor expects a four-point UBYTE curve on a VTC cam-angle axis. Target `0x0E4D4` is currently titled `mTAFMRCGH` in V23, but its joint crosswalk still marks that donor association `DONOR_HYPOTHESIS_ONLY`; it is a competing non-VTC lead, not target-proven AFM diagnosis. `0x0F4BE` is an ETC active-window correction, while `0x1037C` and `0x10D12` are UWORD objects and do not meet the donor storage contract. No target VTC-angle query/domain was established, so no VTC label is applied.

**Next A2L work:** resolve the branch conditions for the five `mTTRADV*` windows if the individual suffix names can be distinguished. Do not repeat the target window census or force the idle-step suffix onto a branch without a matching state condition.

## 6. Paired `mTADVC1/mTADVC2` target match

### Donor-side prediction

Both characteristics are 16-point UBYTE curves in `KF7-320A.23[N]` (function: ignition timing control for splashing-noise correction). The donor fixed axes are:
- `mTADVC1`: `COMP_0280_S` = 10 raw units per step with -40 degC offset, giving -40..110 degC in 10 degC increments.
- `mTADVC2`: `COMP_0271_S` = 400 RPM per step, giving 0..6000 RPM in 400 RPM increments.
- `COMP_0017` is a donor identity conversion described as 1 deg per count; this is **not** transferred to the EL19A Z cells.

### Target-side correspondence

- `0x0E46C` (16x1 UBYTE, all zero) is read by `sub_22E10` at `0x44C70` from `sub_44C60`, with query `U8[FFFF84B8]` (AN27 ECT). The helper uses a 16-point implicit raw grid 0..240, step 16; combined with the target AN27 conversion (0.625 degC/raw count, -40 degC offset), this is exactly the donor -40..110 degC / 10 degC axis.
- `0x0E47C` (16x1 UBYTE, all zero) is read by `sub_22E10` at `0x44C7E` in the same routine, with query `U8[FFFF859C+0x0D] = U8[FFFF85A9]` (25 RPM/count). The same implicit grid therefore yields 0..6000 RPM, step 400 RPM.
- The routine is called by periodic `sub_46744` at `0x4683E`. It subtracts the ECT lookup result from the RPM lookup result, applies a nonnegative guard, and stores the result at `FFFF1054+0x38 = FFFF108C`.
- The pair's query domains, helper geometry, adjacency, common target caller and A2L function group jointly support the mapping. The stock payloads are flat zero, so the lookup pair is numerically inert in `f501.bin`; this does not erase the calibration identity.

### Definition disposition

- `0x0E46C` is labelled `mTADVC1` family — coolant-indexed splashing-noise correction.
- `0x0E47C` is labelled `mTADVC2` family — RPM-indexed splashing-noise correction.
- Both remain `Raw_UBYTE`; the donor 1-deg conversion is not imported. Their axes are shown in target-supported degC and RPM, respectively.
- The comparison result at `FFFF108C` is an internal state byte. Its downstream consumer and any join to `FFFF85CB`/ATU-II timing remain unproven; this is not a final spark-advance claim.
- The curated V23 XML and matching XDF were updated in-place on `main`; the XDF table labels and explicit physical axis points now mirror the XML. The 2026-12-23 XDF export manifest is a pre-update record and must be refreshed by a deterministic export/validation pass before release packaging.
- The mTTRADV family label and two missing 4-point roots were also added in this update; the packed `0x0F316` 8-byte root is retained to avoid an overlapping `0x0F31A` root.

## Evidence discipline / release impact

- No XML or XDF definitions were changed by this progress update.
- No donor physical conversion was applied to target cells.
- Existing frozen trim labels and prior V23 decisions remain unchanged.
- The target structures and branch/query evidence above justify continuing the A2L sequence without waiting for complete final-spark/actuator closure.
- Source donor inventory: `CONTROL/WO65312.md`.
- Target disassembly source used for the trace: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (pinned evidence previously retrieved in this investigation).


## 7. mTTRADV suffix-discriminator follow-up

A further bounded check was made against the state predicates sampled inside `sub_45AB6`. It does not identify an individual donor suffix, but it narrows the interpretation of several branch inputs:

- At `0x45B62` and `0x45B6E`, `sub_45AB6` reads `FFFF860B` and `FFFF860F`; the local branch equation/polarity is not established by the RAM xref alone. The 2026-12-25 snapshot trace in `CONTROL/WO90274.md` establishes that `sub_20DCE` copies the prior `FFFF860B` value into `FFFF860F`, then refreshes `FFFF860B` from `FFFF860D`. Thus, in `sub_45AB6`, these are current-snapshot and previous-snapshot inputs for bit 3. A separate routine, `sub_79A78`, is proven to compare the two values as a transition test; that comparison must **not** be projected onto `sub_45AB6` without its local control-flow proof. Neither snapshot byte has a proven idle identity: WO65059 leaves the original bit-3 writer/meaning unresolved.
- The `FFFF1D82.bit6` test at `0x45B08` is not an idle marker: this bit is the vehicle-speed-threshold latch, and target scalar `0x08570=0xFF` represents the disabled/high threshold of 510 km/h in the existing target definition. Its presence in this branch is not sufficient to label a curve as an idle-step curve.
- The byte read at `0x45BA8` is `FFFF8480+6 = FFFF8486`. The reviewed xref records reads in this routine but supplies no independent physical identity for this byte; it remains a generic state/input discriminator.
- The additional `FFFF8613.bit4` read at `0x45E7C` remains a separate unresolved gate. No proven mapping from it to idle status or to one particular lookup window was found.
- The indexed state access around `0x45B82` remains register/base-dependent in the xref; it is not used here as proof of a fixed `FFFF1D99+0x85` field without a local base/CFG proof.

**Disposition:** retain the four target storage roots and the family-level `mTTRADV` labels exactly as recorded in §3. Keep all target values `Raw_UBYTE`, all sample-index axes raw, and all five individual suffix assignments unresolved. In particular, do not assign `mTTRADV22` to the current/previous bit-3 transition branch merely because the donor description mentions stepping from idle. The common selected-byte destination remains `FFFF161D`; its downstream consumer and any `FFFF85CB`/ATU-II timing join remain open.

**Sources:** `CONTROL/WO90274.md` (2026-12-25 snapshot-transition evidence); `CONTROL/WO65059.md` (bit-3 producer audit); `CONTROL/WO65062.md` (branch-bit reader PCs); `CALIBRATIONS/EL19A_SH7058_tunable_v13_manifest.md` (target `0x08570` / vehicle-speed-threshold latch mapping); `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` and `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv` (target reader/boundary cross-checks).


## 8. mTCRADV — coolant-indexed CRADV curve

### Donor-side prediction

The V6 A2L declaration for `mTCRADV` is an 8-point `REC_UBYTE_C` curve in `KF7-320A.19[7]`, described as **“CRADV table”**. Its fixed coolant axis is -40..+100 °C in 20 °C steps (`COMP_0278_S`). The donor output method is identity/1-degree metadata (`COMP_0017`), but this conversion is not transferred to EL19A.

The separate VQ40 `19BE2A.xdf` contains a structurally compatible **“Cranking spark advance vs coolant”** curve: eight coolant points at -40,-20,...,+100 °C, with companion coolant and engine-speed factor curves. This is a functional cross-reference, not direct proof that the XDF and V6 A2L symbols are byte-identical or share all branch semantics.

### Target-side match

- `0x0E590` is an 8×1 UBYTE ROM curve with stock bytes `0F 0F 0F 0F 0F 0A 00 00`.
- In `sub_44FDA`, PC `0x44FE8` loads query `U8[FFFF84B8]` (AN27 ECT); `0x44FEA` loads table pointer `0x0E590`; `0x44FEE` calls `sub_22DF8`.
- The target helper uses the implicit 8-point query grid `0,32,...,224`. The AN27 conversion already established in the target gives exactly -40..+100 °C at 20 °C intervals for these query points.
- The helper return is incorporated into a multiplied/clamped caller result and stored at `U16[FFFF1054+0x29E] = FFFF12F2` (store path `0x450DE..0x45104`). It is not stored as an unmodified degree value; therefore neither the donor identity Z conversion nor a direct physical spark-angle unit is justified.
- Existing trace `EVIDENCE/EL19A_WO90154_TRACE_V1.md` supplies the call, helper and local result-path details; `EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.md` independently records the 8-point query and composite sink.

**Disposition:** promote the family label at V23 as **`Nissan [P] mTCRADV — Cranking Spark Advance vs Coolant (0x0E590)`**, category `Main//Ignition Timing//Cranking & Start-Up`. Keep `Raw_UBYTE` cells and the existing AN27 ECT axis. The `[P]` caveat remains: the A2L symbol and query/geometry match are persuasive, while exact CRADV expansion, exclusive cranking-state gating, result units and downstream final-timing/actuator join are not proven. V23 XML and XDF titles/descriptions/category were synchronized; no data bytes, extents, axes or scalings were changed.

## 9. Advance/retard rate-limit quartet — no target family match in this pass

The V6 A2L predicts four sibling 8-point UWORD curves in `R301.23.ADV_calculation_1_1_2`:
- `mTADLM21` and `mTADLM22`: advance-side maximum-change curves 1 and 2.
- `mTRELM21` and `mTRELM22`: retard-side maximum-change curves 1 and 2.
- All four use a fixed ordinal 0..7 axis and donor-side `COMP_0081 = 1/256` value scaling. The donor conversion is not transferable.

The bounded V23/target review did not find a convincing four-curve grouping with the expected common function/call relationship. `0x10BAE` is not accepted as a candidate: although it is an 8-point UWORD direct-index vector, its selector is `U8[FFFF84AE]` and its Q15-style coefficient calculation feeds the separate `FFFF287E` status/threshold path in `sub_5C91A`, not an identified advance/retard rate limiter. Temperature-interpolated, RPM-interpolated, diagnostic retard-monitor and constant UWORD vectors likewise do not meet the predicted quartet contract. No Nissan symbol was assigned; keep the four donor symbols unresolved pending a better target reader/branch match.

## 10. mTFNCRADV — target structural family match, query and effect unresolved

The donor V6 A2L declares `mTFNCRADV` as a 16-point UWORD curve in `KF7-320A.19[7]`, with a fixed 0..3000 RPM axis in 200-RPM steps and donor `COMP_0063 = 1/256` Z scaling. The VQ40 `19BE2A.xdf` independently describes a 16-point cranking engine-speed factor and an 8-point coolant upper-limit factor, where the smaller factor is used. This is useful structural/function corroboration only; its physical conversions are not automatically transferable.

**Target structure:** `0x1064C` is a 16×1 UWORD_BE curve. In `sub_44FDA`, the target's only confirmed root call is `sub_22E7C(0x1064C, U16[FFFF84F8] << 8)` at `0x450C8). The branch also requires `U16[FFFF84F8] < ROM[0x8413] = 0x10`; outside the accepted range the root is bypassed. The alias proposal linking `FFFF84F8` to `FFFF85DA` is resolver-only and was rejected by WO90197: `FFFF84F8` has no proven writer and no target-supported RPM identity. Therefore **do not display an RPM axis** and do not claim the 0..3000 RPM donor domain on this target.

**Companion structure:** `0x1063C` is a separate 8×1 UWORD_BE lookup called through `sub_22E60` using ECT byte `U8[FFFF84B8]`. Its implicit target grid maps through the established AN27 conversion to -40..+100 °C in 20 °C steps, matching the VQ XDF's coolant-factor structure. Its eight stock cells are all `0x0100` (256), a neutral unity-like fixed-point value in the paired calculation.

**Important target/donor behavior mismatch:** the inspected target branch computes `R6 = max(result_0x1064C, result_0x1063C)`. Since the 0x1063C result is always 256 for accepted ECT indices and every 0x1064C row value is ≤256, the 0x1064C cell value never wins this `max()` on that branch. This conflicts with the donor XDF's “smaller of the two factors” description and means the target payload is numerically inert there. Do not quietly rewrite target `max()` as donor `min()`, and do not assert an active cranking RPM correction.

The paired value is multiplied with the `0x0E590` lookup and `U16[FFFF12F2]`, then clamped and written through the caller's internal output/state path (including `FFFF14BD`); no final `FFFF85CB` / ATU-II timing / coil join is established by this trace.

**Disposition:** keep the provisional symbol `Nissan [P] mTFNCRADV — Cranking Spark Rotation-Factor Curve (0x1064C)` because the donor function, 16×1 UWORD geometry, paired coolant-factor structure and location in the cranking calculation fit the expected object. Keep its axis raw and its cells `Raw_UWORD`; do not import the donor RPM axis or 1/256 display scaling as target-confirmed. Label `0x1063C` as `Nissan [P] Cranking Spark Advance — Coolant Upper-Limit Factor`, with its target-supported AN27 ECT axis and raw UWORD cells. Both V23 files are synchronized. The trace source `CONTROL/WO90197.md` and `EVIDENCE/EL19A_WO90197_TRACE_V1.md` remain the controlling target evidence; the earlier paragraph suggesting a `FFFF85DA` alias/RPM query is superseded.


## 11. Mid-range coolant-temperature retard trio — target family match

### Donor-side prediction

The V6 A2L groups three curves in `KF7-320A.13[N]`, function description **“Calculation of mid-range coolant temperature retard volume”**:

- `mTA5N`: 16-point UBYTE RPM factor; fixed 0..6000 RPM axis in 400-RPM steps; donor `COMP_0032 = 1/256`.
- `mTA5TP`: 8-point UBYTE basic-value curve; fixed axis 0,2,...,14 using `COMP_0122_S = x*2`; donor `COMP_0017) identity Z.
- `mTA5TW`: 16-point UBYTE coolant factor; fixed -40..+110 °C axis in 10 °C steps; donor `COMP_0032 = 1/256`.

This predicts a three-term family: an RPM-dependent factor, a basic value, and an ECT-dependent factor feeding one intermediate retard-volume calculation. No donor Z conversion is transferred.

### Target-side match

The target has a direct three-lookup cluster in `sub_449C2`; the calls share the caller's arithmetic and the three selected results are multiplied with a separate byte at `FFFF105C) and a coefficient in the `FFFF1D99) state block. The bounded product is published at `FFFF1C78).

| Target root | A2L member | Target reader/query | Result |
|---|---|---|---|
| `0x0E424` | `mTA5N` | `sub_22E10) at `0x44A00`; query `U8[FFFF85A9]`; helper grid 0,16,...,240 | `FFFF105D) |
| `0x0E434` | `mTA5TP` | `sub_22DF8) at `0x449F2`; query `U16[FFFF8494] >> 7); helper grid 0,32,...,224 | `FFFF105E) |
| `0x0E43C` | `mTA5TW` | `sub_22E10) at `0x44A0E); query `U8[FFFF84B8]` (AN27 ECT); helper grid 0,16,...,240 | `FFFF105F) |

For `mTA5N`, the target producer lineage establishes `U8[FFFF85A9] = min(U16[FFFF8596] >> 7,255)`, 25 RPM/count. The target 16-point helper grid therefore matches 0..6000 RPM in 400-RPM steps exactly.

For `mTA5TW`, target AN27 conversion is 0.625 °C/count with -40 °C offset. The 16-point helper grid therefore matches -40..+110 °C in 10 °C steps exactly.

For `mTA5TP`, the donor fixed-axis values are 0,2,...,14, while the target helper samples raw query grid 0,32,...,224. The caller source `FFFF8494) is not physically identified, so preserve the raw target grid; do not rename it as throttle position or apply the donor `x*2` axis without further source proof.

The same function cluster, sibling storage types and lengths, matching RPM and ECT domains, distinct result staging bytes, and common multiply/composite path jointly support a strong family mapping. The target's final output remains an internal bounded value at `FFFF1C78); this establishes the intermediate retard calculation family, not a direct degree-valued spark term or final spark/coil consumer.

### V23 disposition

Updated both `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` and the matching XDF:

- `0x0E424`: `Nissan [P] mTA5N — Mid-Range Coolant Retard Rotation Factor vs RPM`; target RPM axis retained.
- `0x0E434`: `Nissan [P] mTA5TP — Mid-Range Coolant Retard Basic Value Curve`; target raw 0..224 query axis retained.
- `0x0E43C`: `Nissan [P] mTA5TW — Mid-Range Coolant Retard Correction vs ECT`; implicit target query axis now displays as -40..+110 °C using the proven AN27 conversion.

All three Z domains remain `Raw_UBYTE`. No donor 1/256, 1-degree or TP engineering conversion was imported. Category is `Main//Ignition Timing//Correction Inputs (Provisional)`.

Current V23 blobs:
- XML: `bf94a477b4217caf747f0f3408980fb2f4d57b6d` (update commit `cd74db0e3310614c10f95a9a7aec4dfde72c4297`).
- XDF: `b38fb8d35be761833e365f82f29ceaa40e266ae6` (update commit `6ea88d69dd9329c6b45e792550501ea89caed359`).

Source records: `EVIDENCE/EL19A_WO90228_VECTOR_TRACE_V6_ROOT_REGISTER_AND_MAP_ERRATA.md` §2; `CONTROL/WO90228.md` Action C RPM provenance; `CONTROL/WO65312.md` A2L inventory (with the source A2L declarations used for exact axis/storage corrections); `EVIDENCE/EL19A_IGNITION_DEFINITION_RECONCILIATION_2026-12-25.md` for the wider ignition boundary.

## 12. Advance/retard rate and shock-retard candidates — no target family match

The `mTADLM21/22) and `mTRELM21/22) donor quartet predicts four 8-point UWORD curves in `R301.23.ADV_calculation_1_1_2`, with a shared fixed index 0..7 and donor `COMP_0081 = 1/256` Z conversion. The bounded V23/reader search did not reveal a target four-curve grouping with the expected common call/function relationship. The tempting `0x10BAE` vector is rejected: it is a selector-indexed Q15 coefficient feeding the separate `FFFF287E` threshold/status path, not an identified advance/retard rate limiter. No Nissan labels are assigned to the quartet.

The donor `mTSCKRET` source A2L actually declares an 8-point **UWORD** curve (the older summary in `CONTROL/WO65312.md` incorrectly lists UBYTE). Target lookalikes do not satisfy its function/query contract:
- `0x0F13E` is an 8-byte UBYTE zero lookup that persists as a flag in the `FFFF2F04` state machine (FND-000054 / REC-000055).
- `0x10BC8` is an 8-point UWORD curve with a separate increasing UWORD breakpoint vector at `0x10BD8` and interpolated readers in unrelated routines; the query/axis and consumer context do not match the donor fixed 8-point shock-retard curve.
- `0x10C28` is an all-zero UWORD control vector; `0x10C32) and `0x10C42` are overlapping/adjacent reader windows, not additional editable roots (REC-000048).
Likewise, `0x10C08` is an 8-point constant UWORD axis-backed object queried through `sub_22F54` using explicit axis `0x1131A` in `sub_588BA`; it does not establish an ignition-side `mTSCKONC` retard-timing adjustment curve. No Nissan symbols are assigned to `mTSCKRET` or `mTSCKONC`.

### Next A2L clue

Continue within the same coolant-compensation calculation sequence with `mTMKAVN` and `mTMKAVP` in `KF7-320A.14[1]`: an 8-point UBYTE rotation-indexed advance-rate curve (400..3200 RPM, 400-RPM steps) and an 8-point UBYTE basic/TP-indexed advance-rate curve (0,2,...,14). Treat donor Z conversions only as predictions; target query, function grouping and sibling calculation determine whether and how to label them.


## 13. mTFNCRADV target-side reconciliation (2026-12-25)

V23 now prefixes the `0x1064C` and `0x1063C` titles with `Nissan [P]` and synchronizes their descriptions/category in XML and XDF. `0x1063C` also now displays the target-proven AN27 coolant axis (-40..+100 °C, 20 °C steps). Both Z domains remain raw UWORD.

Current V23 blobs:
- XML: `934301ea82d6d9f862862621700491961e8e5a78` (commit `ca6c1f66e3b9e66a552be2d1f944e85d357f1029`).
- XDF: `75546be9d941dffd00a34b5b7b9b1fbe3b723d83` (commit `ff5911bc92be21ef4a356664f79b23842fd16339`).

The XDF category mapping for both roots was corrected to category index 30 (Main / Ignition Timing / Cranking & Start-Up), rather than the prior 31 (Dwell & APC Pulse Timing).

**Next donor clue remains `mTMKAVN/mTMKAVP`**, but the nearby `0x0EA98/0x0EAA0` pair is explicitly not accepted: both are constant (0x40 and 0x80 respectively), the first helper call has a fixed 0xFF query after the R4 delay-slot increment, and the crosswalk has competing donor associations (`mTKMFAS/mTKMFN/mTKMRTQ`). No Nissan labels are assigned to those two roots.


## 14. RFCC mTMBTCP — no target cam-angle match at 0x0EC38

### Donor-side prediction

RFCC mTMBTCP is a 16-point UBYTE curve described as the basic MBT compensation value table for intake/exhaust VTC condition. It uses a fixed cam-angle axis mTMBTCA at donor address 0x12274, with COMP_0266 = raw × 0.5 deg (0..127.5 deg range); donor Z COMP_0365_S = raw × 0.25 deg. This predicts a table whose reader query should be a live cam-angle/VTC-condition coordinate, with 16 points on an angle axis.

### Target-side candidate test: 0x0EC38 / 0x0E0A6

The crosswalk listed 0x0EC38 as one donor hypothesis among many. It is a real 16-byte UBYTE curve-shaped object and is read with the 16-byte vector at 0x0E0A6 as its axis by sub_22F28 at PC 0xA4982. However, the local reader-call evidence rejects the expected dynamic cam-angle relationship:

- Immediately before the indirect call (call setup at 0xA497E, JSR at 0xA4982), the recovered register tuple is R4=0x0EC38 (data), R5=0x0E0A6 (axis), and R6=0x00B1 (query).
- The target axis bytes are 00 05 0A 0F 14 19 1E 23 28 2D 32 37 3C 41 46 4B, i.e. raw 0,5,...,75. Under the donor 0.5 deg/count prediction this would span only 0..37.5 deg, not the donor axis's 0..127.5 deg range. Target-side axis conversion is not independently proven, so do not import the donor scale.
- The query is a fixed immediate 0xB1 (177), not a live VTC/cam-angle signal; it lies beyond the final raw target breakpoint 75.
- The target data bytes at 0x0EC38 are flat 0x16 across all 16 cells.

The shared 16-point shape and explicit axis object therefore do not meet the functional contract. The candidate crosswalk's broad donor association list was not target evidence.

**Disposition:** no mTMBTCP label is applied to 0x0EC38; no degree axis/Z conversion is imported. Retain its current raw/constant classification and continue to the next A2L/XDF clue. This is a rejected candidate mapping, not a claim that EL19A has no MBT/VTC compensation anywhere.

**Evidence sources:** RFCC EVIDENCE/RFCC_2XHK19BDF1.a2l (mTMBTCP, mTMBTCA, COMP_0266, COMP_0365_S); EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V1.tsv (R4/R5/R6 call tuple); EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv; EVIDENCE/EL19A_WO90228_129_TABLE_COHORT_V1.tsv; CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml (target raw contents and current classification).


## 8. mTMKAVN/mTMKAVP rejection and mTFCRD provisional target match

### mTMKAVN / mTMKAVP — no target promotion

The donor V6 A2L predicts two 8-point UBYTE curves in `KF7-320A.14[1]`: `mTMKAVN` (RPM/rotation input) and `mTMKAVP` (TP input). The two target candidates that initially looked closest do not satisfy the expected live dual-input calculation:

- `0x0EC08` is 8×1 UBYTE read by `sub_22EFC` at `0xA3D82`, but the query is `U16[FFFF98E8]`; no RPM identity or ignition correction role is established, and its result reaches the separate `FFFF271E` state path.
- `0x0EC30` is 8×1 UBYTE read by `sub_22EFC` at `0xA3E56`, but the query is derived from ROM word `U16[0xECB2]`, not a live TP input; no relevant target consumer is established.
- Legacy scalar-alignment leads `mMKADV` at `0x8959` and `mMKCNG3` at `0x895B` are inferred address matches only. The addresses have no verified target reader/caller in the current code evidence and are absent from the production V23 table set.

**Disposition:** no Nissan symbol label for `mTMKAVN`, `mTMKAVP`, `mMKADV` or `mMKCNG3`; retain the leads for future discriminating evidence.

### mTFCRD — provisional target match at `0x0E788`

The V6 A2L declares `mTFCRD` as a UBYTE curve in `KF7-390.3A[15]`, described as the fuel-cut retard-delay table. Its COMPU_METHOD is `COMP_0008` (donor scale 100 ms/count). The target correspondence is not based on address alignment alone:

- Target `0x0E788` is a 16×1 UBYTE curve with raw values in the 75–90 range, monotonic non-increasing; its helper grid is `0,16,…,240`, exactly the 16-knot fixed-grid geometry expected for a one-dimensional 16-point curve.
- It is read by `sub_22E10` at `0x48C98` inside `sub_48C1E`.
- `sub_48C1E` is conditionally called at `0x47BF0` only after `sub_488BA` returns a nonzero coolant/threshold verdict and the existing state byte `FFFF11F3` is zero. Its 16-bit result is written to `FFFFB644`, mirrored to `FFFF11F0`, then consumed by the internal state/enum path. The same routine reads the AN27-derived `FFFF84BA` byte, but the query register passed to the `0x0E788` helper call is not resolved in the current evidence.
- The neighbouring 16-point candidate `0x0E730` is a poor match: its call at `0x358E6` uses immediate query `0x5A`, and its 16-byte payload is constant with no consequential reader/consumer established. It is not selected as the mTFCRD candidate.

**Disposition:** V23 XML/XDF now label `0x0E788` `Nissan [P] mTFCRD — Fuel-Cut Retard Delay Curve`. Target cells remain `Raw_UBYTE`; the helper query coordinates remain raw 0..240 step 16. The donor 100 ms/count scale is **not** transferred. This is a provisional family identification supported by matching point count/storage, the target reader and the related conditional fuel-cut/torque-correction state path; the physical delay unit, query source and any final spark-timing effect remain unresolved.

Sources: `CONTROL/WO65312.md`, `CONTROL/WO65315.md`, `FINDINGS/records/FND-000018.md`, `CONTROL/WO66048.md`, `CONTROL/WO70005.md`, `INDEX/catalog_179_consumer_summary.tsv`, `EVIDENCE/READER_TRACE_BATCH/index_joins.tsv`, `EVIDENCE/MR_CORPUS_A2L_XML_BIN_RAIL_BRACKETS_V1.tsv`, and the pinned target reader evidence for `sub_48C1E`.


## 9. mTFCSOKTP / mTRCSOKTP — paired catalyst fuel-cut curves provisionally matched

### A2L prediction

The V6 A2L inventory places two separate 8-point UBYTE CURVEs in `KF7-312.6[34]`:
- `mTFCSOKTP` — catalyst-protection fuel-cut region judgement table (donor `0xD0B6`).
- `mTRCSOKTP` — catalyst-protection fuel-cut recovery region judgement table (donor `0xD7DC`).

Both use donor `COMP_0001` (0.125 ms/count). This conversion is donor metadata only. The extracted A2L uses fixed-axis CURVEs; the exact donor breakpoint values/domain were not recovered in WO65315, so target axes must be judged on their own evidence.

### Target correspondence

The target has a matching paired reader sequence in `sub_48440`:
- `0x0E7B8` is passed as R4 (curve data) to `sub_22EFC` at `0x4845C`; R5 is explicit 8-point UBYTE axis `0x0E27D`; R6 is `U8[FFFF85A9]`.
- `0x0F014` is passed as R4 (curve data) to `sub_22EFC` at `0x4846A`; R5 is explicit 8-point UBYTE axis `0x0E285`; R6 is again `U8[FFFF85A9]`.
- The helper contract from WO64956 establishes R4=data pointer, R5=8-point UBYTE breakpoint pointer, R6=the query byte. These are two data curves, not axis arrays. This corrects the older V23 representation that called the roots “2D AXIS”.
- Both target data payloads are all zero in `f501.bin`. Their outputs are therefore flat zero in the stock calibration; the pair can still be structurally present/selected without producing a nonzero result.
- The V6/A2L crosswalk associates `0x0E7B8` with the `mTFCSOKTP` candidate set and `0x0F014` with the `mTRCSOKTP` candidate set. The same routine, shared query, matching 8-point UBYTE storage and donor function grouping support the cut/recovery pair. This remains a provisional cross-platform symbol attribution, not target-proven subsystem semantics.

**V23 disposition:** both roots have been relabelled with Nissan provisional symbols in XML/XDF and moved from the static/constant bucket into Fuel Delivery / Fuel Cut & Deceleration. They remain `Raw_UBYTE`; axes `0x0E27D` and `0x0E285` remain raw; query `FFFF85A9` remains raw; no donor 0.125 ms/count conversion is applied. Their all-zero stock payload and unresolved physical query/threshold interpretation are explicitly documented.

**Next expected A2L clue:** `mTTXNEL`, the fuel-cut prohibition-speed curve in `KF7-410.12[2]`. Predict a UBYTE curve indexed by an RPM-like query, then inspect its target reader and neighboring control flow before promotion.

Sources: `CONTROL/WO65315.md`, `CONTROL/WO65306.md`, `CONTROL/WO65285.md`, `CONTROL/ARCHIVE/2026-12-13/WO64956.md`, `EVIDENCE/EL19A_WO90258_PRECALL_QUERY_COHORT_ARGUMENT_AUDIT_V1.md`, `CONTROL/WO90258.md`, `EVIDENCE/EL19A_JOINT_1TV1B_V6_RAIL_BRACKETS_V1.tsv`.


## Follow-up — mTTINJDTW provisional target match at 0x0F276

### A2L expectation

The V6 A2L declares `mTTINJDTW` as a 1D UBYTE curve in `KF7-311.1A[21]`, description “Retard maintenance coolant temperature rise quantity computed table”, with identity Z conversion (`COMP_0003`). The donor extraction does not preserve the fixed-axis breakpoint values or curve point count in its summary.

### Target match

- `0x0F276–0x0F27D` is an 8-point UBYTE curve. It is read by `sub_40790` through `sub_22EFC` at `0x40B60`; R4 is table data `0x0F276`, R5 is the explicit axis `0x0E2C1`, and R6 is the query `U8[FFFF85A8]`.
- The axis bytes are `3C 44 4C 54 5C 64 6C 74` (60,68,76,84,92,100,108,116). The source/query lineage is target-proven: `U8[FFFF85A8] = min(U16[FFFF8596] >> 6,255)`, 12.5 RPM/count. Thus the eight axis points display as 750, 850, 950, 1050, 1150, 1250, 1350 and 1450 RPM.
- Stock `f501.bin` data are all zero; the EL13A sister payload is `0E 0D 0C 0A 0A 09 08 08`, a descending curve. A zero table result is stored at `FFFF15B7` and `FFFF2056`; the later state path uses the persisted zero to clear `FFFF1D99+0x47.bit4` and zero `FFFF1626`. A paired zero lookup at `0x0F326` also contributes to the signed difference stored at `FFFF147A`.
- The target is structurally consistent with a low-speed, RPM-indexed retard-maintenance correction. However, the crosswalk lists `mTTISSL` (transient-state compensation time) and `mTTKTDN` (D→N switching delay) as competing donor hypotheses for the same target neighbourhood. The local state sinks do not uniquely distinguish these alternatives, and no final spark/coil consumer is proven.

**V23 disposition:** provisionally label `0x0F276` `Nissan [P] mTTINJDTW`. Display its explicit axis using the independently proven `RPM_x12_5` conversion; keep target Z as `Raw_UBYTE` (the donor is also identity-scaled). Keep the all-zero stock values, paired `0x0F326` object, state outputs and competing donor alternatives in the description. This is a provisional symbol attribution, not proof of an active nonzero retard effect or final spark timing contribution.

Sources: `CONTROL/WO65312.md`, `CONTROL/WO65315.md`, `FINDINGS/records/FND-000058.md`, `EVIDENCE/EL19A_UNM143_146_ZERO_AXIS_AND_SINK_TRACE_V1.md`, `EVIDENCE/EL19A_WO90228_VECTOR_TRACE_V6_ROOT_REGISTER_AND_MAP_ERRATA.md`, `CONTROL/WO90232.md`, `EVIDENCE/MR_CORPUS_A2L_XML_BIN_RAIL_BRACKETS_V1.tsv`.


## mTFPON — provisional target match at 0x0E7E0

The V6 A2L places `mTFPON` (“Fuel-rise waiting-time table”) in `KF7-311.1A[21]`. The target correspondence is structurally persuasive:
- Target `0x0E7E0` is an 8×1 UBYTE curve with bytes `14 14 14 14 14 0A 00 00` (20,20,20,20,20,10,0,0).
- Target `sub_4FF82` calls `sub_22DF8` at `0x50014` with this table and query `U8[FFFF84B8]` (AN27 ECT). The helper's implicit eight-point grid `0,32,…,224` gives -40..100°C in 20°C steps under the independently proven AN27 conversion.
- The result is stored at `FFFF120E` at `0x50020`; the routine later writes the adjacent control-state byte `FFFF1E71` at `0x5003A`.
- The later byte `FFFF1E71` has multiple readers and read/modify/write users, including `sub_48D2E`, `sub_5A48C`, `sub_5BD7C`, `sub_68C28` and other state routines. Some later paths consume individual bits as gates for separate lookups. The xref has no literal read of `FFFF120E`, so it does not demonstrate a millisecond conversion or a direct timer/spark consumer for this curve.

**Disposition:** V23 XML/XDF now labels `0x0E7E0` `Nissan [P] mTFPON`. The ECT display axis remains the target-supported -40..100°C grid; data remain `Raw_UBYTE`. Do not transfer the donor ms unit. Keep it in the unconfirmed-candidate folder because the A2L symbol/payload/helper match is strong but downstream target semantics are not closed. This is a provisional symbol attribution, not proof of actual fuel-rise timing or a final ignition contribution.

Sources: `CONTROL/WO65312.md`, `EVIDENCE/EL19A_V23_XDF_A2L_REFINEMENT_2026-12-23.md`, `EVIDENCE/EL19A_WO90158_TRACE_V1.md`, `CONTROL/WO90158.md`, `EVIDENCE/WO65118_ram_byte_bit_xref.tsv`, `CONTROL/WO65131.md`, `CONTROL/WO90209.md`.


## XDF-derived ignition calculation cross-checks — 2026-12-25

The VQ40DE SH7058 `19BE2A.xdf` provides additional function-level clues beyond the V6 A2L inventory. These are cross-platform structural references; donor addresses and units are not transferred.

### Reciprocal torque/retard relationship — useful analogy, no symbol rewrite

The XDF contains:
- `Torque model - torque vs spark retard`: 16-point UBYTE curve at donor `0xF0AB`, indexed by degrees below MBT, output described as percent of MBT torque.
- `Torque model - torque vs spark retard (Val)`: a second 16-point copy at donor `0x1244C`.
- `Idle spark feedback - retard for a torque cut`: 16-point UBYTE curve at donor `0xED5B`, indexed by requested torque cut, output described as degrees retard. The XDF explicitly describes this as the inverse relationship used with the torque model curve to convert an idle torque request into spark retard.

EL19A has a mathematically related reciprocal pair at `0x0E2ED` / `0x0DE6E`: both are 16-point UBYTE vectors and target code uses them in both R4=data/R5=axis orientations. The first lookup result is used to construct the query for the reciprocal lookup. The target values are monotonic and the pair is edit-coupled. This makes the target calculation a credible structural analogue of an inverse torque/retard relationship.

**Limit:** EL19A's actual first query is `clamp(s8(FFFF1D3B)-s8(FFFF1D4C),0,255)`; subsequent query coordinates are constructed with `0xFF00)-centred fixed-point arithmetic and state bytes. The outputs currently trace to `FFFF10CE`, `FFFF1D18`, `FFFF1DB6.bit3`, `FFFF11F2) and `FFFF26A8), not a proven final spark/coil consumer. The target path does not prove that either RAM input is torque, that the outputs are degrees, or that this is specifically idle spark feedback. Preserve the current provisional `mPIADVAT/mADVPIAT` cross-reference and raw/edit-coupled treatment; do not replace it with the VQ40 English labels or import degrees/% torque conversions.

### Idle-spark retard-limit curves — no target match yet

The VQ40 XDF defines two 8-point coolant-indexed curves: `Idle spark feedback - retard limit vs coolant` and a separate start-up limit curve. The donor XDF addresses (`0xECB1` / `0xECB9`) are not EL19A target addresses. Target searches did not establish a matching pair of 8-point ECT curves with a caller/consumer relationship to the normal spark timing path. Existing target review `CONTROL/ARCHIVE/2026-12-13/WO65302.md` also records no verified advance/retard-limit map match. **Disposition: no EL19A Nissan symbol assignment at this stage.** Revisit only if a target-side pair appears in a connected spark/idle correction caller.

### Closed-pedal timing family — donor prediction lacks target correspondence

The same XDF contains:
- closed-pedal base timing vs coolant (8-point curve);
- closed-pedal RPM adder (8-point curve);
- separate after-pedal-lift RPM adder (8-point curve, selected for about 0.8 s);
- a conditional 8×8 closed-pedal timing map versus RPM and intake-cam advance.

The XDF donor addresses `0xE243`, `0xE24B`, `0xE4F7`, `0xE4EF`, and `0x9F31` were not treated as EL19A addresses. The bounded target search found no matching target reader/caller cluster tying a coolant curve, normal RPM adder, after-lift RPM adder and conditional cam/RPM surface together. The target's existing RPM-indexed correction/state paths are not enough by themselves to label them as this family. **Disposition: no Nissan labels applied; target correspondence remains open.**

### Warm-up part-load spark-retard factor triple — structural comparison only

The VQ40 XDF's `Warm-up part-load spark retard` calculation predicts a three-factor structure: an 8-point load-sized retard curve, a 16-point RPM factor, and a 16-point coolant factor, multiplied with a phase-in ramp. EL19A's already-labelled `mTA5N/mTA5TP/mTA5TW` trio has the same broad 16/8/16 factor-product geometry and a common result calculation in `sub_449C2`. The A2L names and target-side query roles remain the controlling identification: `mTA5N` is the RPM factor, `mTA5TP` the basic-value curve, and `mTA5TW` the ECT factor. The XDF comparison is a useful strategy analogue only; it does not relabel `mTA5TP` as load, because its target query `U16[FFFF8494] >> 7` is not yet physically identified, and it does not establish a final spark output.

**Next XDF sequence:** continue to the warm-up / closed-pedal / idle correction families only when a concrete target reader cluster supplies the expected curve count, shared query domains and branch relationship. Keep the current target labels/raw scalings unchanged in the absence of that match.

Sources: `19BE2A.xdf` (VQ40DE SH7058 donor XDF; function descriptions and table structures); `CONTROL/WO90228.md`; `EVIDENCE/EL19A_WO90228_0DE6E_RECIPROCAL_QUERY_AND_STATE_FOLLOWTHROUGH_V1.md`; `FINDINGS/records/FND-000022.md`; `FINDINGS/reconciliations/REC-000025.md`; `CONTROL/ARCHIVE/2026-12-13/WO65302.md`; `EVIDENCE/EL19A_IGNITION_A2L_CHAIN_PROGRESS_2026-12-25.md` §11.


## XDF RPM/coolant retard-family cross-check — 2026-12-25

The VQ40 `19BE2A.xdf` adds one related prediction: a group of 16-point UBYTE ignition-retard curves indexed by RPM (generic, high-octane A/B and regular-fuel A/B), plus a 16-point coolant-indexed retard curve. Donor addresses are `0xE1CB`, `0xE78B`, `0xE7B3`, `0xE79B`, `0xE7C3` and `0xE1BB`; these are not EL19A addresses. The donor descriptions claim 400-RPM steps from 0..6000, and -40..110°C in 10°C steps for the coolant curve, with donor 1-degree Z semantics. No donor values or conversions are transferred.

**Target structural convergence already present:** EL19A `0x0E47C` and `0x0E46C` are both 16×1 UBYTE curves read by `sub_22E10) from the same target routine `sub_44C60):
- `0x0E47C`: query `U8[FFFF85A9]`, target grid 0,16,…,240 -> 0..6000 RPM at 25 RPM/query-count.
- `0x0E46C`: query `U8[FFFF84B8]` (AN27 ECT), same implicit grid -> -40..110°C at 10°C/query-step.
- The routine compares the RPM and coolant lookup results and stores a nonnegative internal byte at `FFFF108C). Both stock payloads are zero.
- These are already labelled `mTADVC2` and `mTADVC1` respectively based on the V6 A2L's `KF7-320A.23[N]` function and matching target query/axis evidence. The VQ40 XDF therefore supplies an independent geometry/domain analogy for an RPM/coolant retard-correction pair, but it does not change the target A2L identity or establish the XDF's separate high-octane/regular A/B curve set.

**Candidate elimination:** two other target 16-point RPM-query curves are poor matches for the XDF's ignition-retard quartet:
- `0x0F2DA) is the existing `mTTPMAX) candidate. Its result feeds the TP working-value limit/control path, not a proven spark-retard path.
- `0x0F082) is queried by `FFFF85A9), but is paired in `sub_4BCEE) with a separate `0x0F072) query derived from `FFFF8494); their results are added/clamped and stored into `FFFF28F4) for a state path whose physical meaning is unresolved. The routine's gate does not establish ignition or octane selection. Do not rename either candidate as an ignition-retard map.
- The other target candidates using `FFFF85A9) in the current reader catalogue are different width/geometry or have separate state/threshold consumers; no four-curve common caller/selector grouping equivalent to the VQ40 A/B quartet was found in this bounded check.

**Disposition:** keep `mTADVC1/mTADVC2` labels and their current raw-Z treatment. Do not add four extra RPM-retard labels, and do not transfer donor degree semantics. Record the XDF family as a useful supporting analogy only; the VQ40 quartet remains **no separate EL19A target match**.

### XDF condition-indexed final-spark clamps — no matching target vector roots

The VQ40 XDF also describes an 8-entry condition-indexed final spark advance clamp set at donor `0x8298` and a 14-entry condition-indexed final spark advance limit set at donor `0x821E). The EL19A direct-read reconciliation lists target `0x08298` and `0x0821E` as not represented as calibration roots; `0x0821E` also appears as a ROM GBR base in `sub_46E3E`, not proof of a 14-byte indexed data vector. EL19A's final calculation instead uses separate byte operands `0x0841D` (baseline 112), `0x08E5B` (advance offset), `0x08435` (retard offset) and `0x086F1` (ceiling) in `sub_470CC`. No 8-entry or 14-entry condition-indexed UBYTE vector with the donor XDF's reader/selector contract has been found. **No Nissan label is assigned** to those donor clamp arrays.

### XDF idle/low-speed retard A/B maps — no target pair match

The VQ40 XDF's idle/low-speed spark-retard A/B maps are two 8×8 UBYTE surfaces with the same RPM and coolant axes and an engine-state selector. EL19A `0x0A452` is a superficially similar 8×8 ECT/RPM surface, but its target reader path feeds generic scheduler state and no matching companion A/B map with the same axes/selector was found. EL19A `0x0A8A2) uses ECT plus a separate unresolved `FFFF851A` query and an LPF consumer; `0x0A0F2) uses different load/timer queries and a signed internal timing-correction sink. These are not an A/B idle-spark pair. Preserve current titles; no XDF idle-map symbol is transferred.

**Sources:** `19BE2A.xdf`; `CONTROL/WO70088.md`; `EVIDENCE/EL19A_WO90179_TRACE_V1.md`; `EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md`; `CONTROL/WO90179.md); `CONTROL/WO90232.md`; `EVIDENCE/EL19A_DIRECT_READ_V22_RECONCILIATION_V1.tsv`; `EVIDENCE/EL19A_IGNITION_DEFINITION_RECONCILIATION_2026-12-25.md`.


## 14. `sub_45AB6` initial-retard branch provenance refinement (2026-12-25)

The bounded provenance trace now resolves the semantics of two previously open branch inputs without assigning individual `mTTRADV*` donor suffixes:

- `FFFF8486` is not an independently produced byte: `sub_20DCE` copies `FFFF8490–FFFF8499` into `FFFF8480–FFFF8489` at PC `0x20E20`, making `FFFF8486` the +6 snapshot of `FFFF8490`. The live `FFFF8490` value is written by `sub_36166` from filtered `FFFF856A / 20), capped to one byte, and mirrored to `FFFF8591`. The latter also feeds the Mode 01 PID `0x0D` path. This supports **vehicle-speed-associated state**, not raw sensor identity or a proven km/h scale; the underlying input `FFFF854A` remains physically unidentified.
- In `sub_45AB6`, the copied byte is optionally adjusted by +2 when the previous local bit 4 is set, then compared to ROM threshold `0x8E59`. The result selects `0x0F31A` when bit 4 is set and `0x0F316` when clear. The split is **vehicle-speed-conditioned**, not a proven idle-state selection; the ROM threshold's engineering units remain unknown.
- `FFFF8613.bit4` is a snapshot of `FFFF861A.bit4` (seven-byte copy at `0x20FE2`). Startup sets the source byte to `0x26` (bit 4 clear); all identified source-byte writer sites update bits 1, 2, 3 or 5 and preserve bit 4. The optional `0x84E3` branch has no established activation path in the bounded writer set. Treat it as apparently inactive under the traced paths, not universally impossible; do not call it idle status or map it to `mTTRADV22`.
- The five-window family-level mapping remains unchanged. The individual `mTTRADV1/2/22/3/4` address-to-suffix assignments remain unresolved. The `0x0F316` / `0x0F31A` split is now understood; selection of `0x0F312`, `0x0F31E` and `0x0F322` remains the next bounded branch task.

Full instruction/provenance details, source PCs, limitations and next step: `EVIDENCE/EL19A_INITIAL_RETARD_BRANCH_PROVENANCE_2026-12-25.md`.

**Disposition:** RECORD_ONLY. No XML/XDF/ROM/LST/A2L/table/axis/scaling edits. Keep WO90274 IN_PROGRESS; no work-order lifecycle transition.


## 15. mTTRADV initial-retard curve suffix crosswalk (2026-12-25)

The five donor curves in KF7-320A.15[4] (mTTRADV1/2/22/3/4, addresses 0xDB3E/DB42/DB46/DB4A/DB4E) are now provisionally mapped by ordinal order to the five target windows in sub_45AB6:

- 0x0F312 @ 0x45BA4 → Nissan [P] mTTRADV1.
- 0x0F316–0x0F319 @ 0x45C02 → Nissan [P] mTTRADV2.
- 0x0F31A–0x0F31D @ 0x45C1A → Nissan [P] mTTRADV22.
- 0x0F31E @ 0x45C7A → Nissan [P] mTTRADV3.
- 0x0F322 @ 0x45C8C → Nissan [P] mTTRADV4.

This assignment is supported by five consecutive four-point UBYTE donor curves in one A2L function group, five ordered four-byte target windows in one target routine, matching query/index mechanics, a branch-selected role for each window, and one common output at FFFF161D. The selector is i=min(max(U8[FFFF84B6]-U8[FFFF8527],0)>>2,3).

**Packed storage:** 0x0F316 remains one eight-byte XML/XDF root to preserve the non-overlapping storage representation; its lower half is mTTRADV2, upper half mTTRADV22. No separate overlapping root was created.

**Branch matrix:** FFFF1E1E.bit2 clear + FFFF1D82.bit6 set selects 0x0F312; bit2 clear + bit6 clear selects 0x0F316 or the additional state/speed-qualified 0x0F31A half; bit2 set + bit6 set selects 0x0F31E; bit2 set + bit6 clear selects 0x0F322. The mTTRADV22 ordinal assignment is now made; the donor “when it steps from the idle” description is retained as provisional source intent, while target bit-3/idle semantics remain unproven.

Both V23 definitions were updated on main: XML commit ccd1b29bb15ae58c8be6df7b6e2d97d677c1bfaa; XDF commit a4e7af85c6786347a4da0ffd9d893648c8e1adda. The XDF header's source XML SHA-256 was refreshed to 1d212c33c107a3de47d88b4ac744d97507022840d822ec84ed1bf62d179a7a86. Raw values/scalings and sample-index axes remain unchanged; no donor degree metadata was transferred.


## 16. Corrected `sub_45AB6` sentinel polarity and runtime reachability (2026-12-26)

A follow-up to §15 corrects both an address calculation and the interpretation of the third/special curve branch:

- The byte written at `0x45B7C` and read at `0x45BDC` is **`FFFF3A20`** (`FFFF38DF + 0x0141)), not `FFFF3920`. ROM source `0x8E5A` supplies `0x14`.
- Power-on initialization sets `FFFF860D=0x00`, `FFFF860B=0x4C`, and `FFFF860F=0x4C). One snapshot pass yields current/previous bit 3 = 0/1; a second, if invoked, yields 0/0.
- The 0/0 condition writes `0x14` to `FFFF3A20`. That nonzero latch sends the later selector to ordinary `0x0F316`, so stable-clear **suppresses** `0x0F31A`; it does not enable it.
- `0x0F31A` additionally requires `FFFF1E1E.bit2=0`, `FFFF1D82.bit6=0`, and speed/hysteresis bit 4 set; the last decision is permitted when current `FFFF860B.bit3` is set or when the current bit is clear and `FFFF3A20` is zero.
- `FFFF3A20`, `FFFF207E`, and `FFFF1D82` are not initialized by the ordinary `sub_275C` fill. The only identified fixed selector writer for `FFFF207E` stores `0x23` when `FFFF1C70==0x0F`; otherwise it reads the existing value. The fixed selector writer for `FFFF3A20` stores `0x14` on stable-clear. `FFFF1D82.bit6` has a fixed-code producer in `sub_5A382`, called conditionally by callback slot 69 before its callback-slot-73 consumer; its delay-slot store and gates are documented in §17.
- A conditional command zero-fill over `FFFF1000–FFFF3B85` can clear all three cells; the command `0x34` destination-copy handler is a possible external write route, not evidence of an actual received write.
- `sub_45AB6` is invoked by callback `loc_467CE` at one-based callback slot 73 (pointer at `0x2199C`); this proves per-dispatch execution, not repeated normal-runtime dispatch. `INT_TRAPA62` calls `sub_20DCE`, but the confirmed trap route is reset/startup and the other VBR contexts do not prove a repeating cadence.

Detailed branch equations and PC evidence are in `EVIDENCE/EL19A_INITIAL_RETARD_BRANCH_PROVENANCE_2026-12-25.md §7`. Keep the provisional `mTTRADV22` ordinal label; its donor “when it steps from the idle” wording remains unverified on EL19A.


## 17. `FFFF1D82.bit6` callback producer and dispatch ordering (2026-12-26)

The selector input `FFFF1D82.bit6` has a fixed-code producer that the indexed RAM XREF missed because its store is in a return delay slot:

- `sub_5A382` reads `FFFF1D82` at `0x5A384), derives a bit-6 set/clear decision, and stores the updated byte at `0x5A3B8` in the `rts` delay slot (`mov.b r0,@(6,r4)`, with `r4=FFFF1D7C`). The current WO65803 index contains the read at `0x5A384), not the delay-slot write.
- Bit 6 is set only when `FFFF1D7C.bit6=0`, `FFFF8531 >= 0xFF` (ROM byte `0x8570)), `FFFF860B.bit3=1), and `FFFF85F5.bit7=1). Any failed test clears bit 6. The byte's other bits are preserved.
- The 122-entry callback dispatcher starts from `0x2187C`. Slot 69 is `loc_5BE56` (pointer at `0x2198C)); its primary path calls `sub_5A382` via `0x5BF2E`, while its alternate path skips it. Slot 73 is `loc_467CE` (pointer at `0x2199C)); it calls `sub_45AB6` at `0x46838`. The producer therefore runs before the consumer in the same pass when its primary branch is taken.
- Slot 3, `update_state_2F14_and_status_bits` (pointer at `0x21884)), writes `FFFF860B` at `0x248B8` but changes only bit 5; it preserves bit 3. The snapshot at `0x20FD0/0x20FDC` first copies old `FFFF860B` to `FFFF860F`, then copies `FFFF860D` into `FFFF860B`. With reset seed `860D=0), the first current bit 3 is clear, so an executed slot-69 producer clears bit 6 before slot 73 reads it.
- The slot numbers correct the earlier report's off-by-seven attribution: `loc_467CE` is callback 73 at `0x2199C), not callback 66 at `0x21980). `loc_5BE56` is callback 69 at `0x2198C`.

This improves the branch model but does not establish a periodic callback cadence or the initial value of the `FFFF3A20` latch. The special `0x0F31A` window remains conditionally reachable at first pass only if the initial latch is zero and the low-speed gate is true; on a later stable-clear pass, the `0x14` latch suppresses it. Keep the donor “when it steps from the idle” wording provisional.


## 18. Three common trim maps joined to the final timing correction path (2026-12-28)

**Disposition:** target-side software dataflow established on the pinned f501 listing; raw table payload retained; absolute physical MBT/CKP/coil phase remains OPEN. WO90274 remains IN_PROGRESS. No XML/XDF, ROM, A2L, calibration, axis or scaling edits.

- Corrected the earlier negative conclusion that the three common trim-map outputs were not joined to final spark timing. `loc_472DC` stages the selected/coolant-blended lookup result at `FFFF1324`; `sub_4410E` retains `FFFF1324 & 0x7F` in a register and computes `FFFF1D13 = max((FFFF1324 & 0x7F) - U8[FFFF85A5],0)`. A lack of later direct readers for the stored `FFFF108D` byte was not evidence that the retained value was dead.
- In the `FFFF860B.bit3=0` branch, `sub_44E74` uses `FFFF1D13` in the signed/clamped `FFFF14BC` calculation. `sub_45114` selects `FFFF14BC` or `FFFF14BD` into `FFFF1D4C` under its stage/flag conditions. `sub_20DCE` copies `0x6A` bytes from `FFFF1D12` to `FFFF1CA8`, so offset `+0x3A` transfers `FFFF1D4C` to `FFFF1CE2`.
- `sub_46BC8` consumes `FFFF1CE2` in the bounded/slew correction stage and writes `FFFF1088`; `sub_46E3E` combines that result with `FFFFB374[0]` and selected state terms to write `FFFF1992`. `sub_470CC` converts that state to `FFFF85CB`, then `sub_27720` reaches ATU-II Timer11 scheduling.
- Separate the numeric low-seven-bit path from the `FFFF1324.bit7` Knock Control status path. Also keep the paired `0x09C2E` versus `0x09DAE` differential inside `loc_42994` distinct: it generates `FFFF1C79`, a second conditional clamp input read by `sub_46BC8`.
- Corrections carried forward: `FFFF9BC0.bit2=1` enables the optional signed `FFFF9B22` term (clamped `[-10,0]`); bit clear skips it. The `FFFFB374` addition is in a branch delay slot and executes on both outcomes. The `0x0A0F2` X query is `FFFF85D1`, not `FFFF849A`; the other coordinate is `min(2×U8[FFFF84A4],255)`.
- The default final command relationship is `FFFF85CB = 112 - S8[FFFF1992]`; PID 0E decodes the corresponding coordinate as `clamp(112 - FFFF85CB,-64,+63)` degrees BTDC. This establishes software command polarity/scale, not a proven physical plug phase or coil/cylinder assignment. A single map-cell edit is not guaranteed to produce a one-degree output change because selection, blending, floors, `sub_45114`, slew, clamp and override conditions intervene.

**Detailed instruction record:** [EL19A_THREE_MAP_TO_FINAL_TIMING_PATH_2026-12-28.md](EL19A_THREE_MAP_TO_FINAL_TIMING_PATH_2026-12-28.md).