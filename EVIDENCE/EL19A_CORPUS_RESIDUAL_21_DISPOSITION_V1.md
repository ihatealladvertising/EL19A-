# EL19A corpus residual 21 disposition — target-reader reconciliation V1

**Date:** 2026-12-12  
**Work order:** WO90280 — IN_PROGRESS at the time this evidence was prepared; closed after readback  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N  
**Target decoded ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**V22 baseline:** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`, SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`  
**Stage-16 LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Input V2 crosswalk:** `EVIDENCE/EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv`, Git blob `3d34f4e7824066d277b1fda89709eaad53bf3eea`.

## Executive result

The live V2 scanner reconciliation has 292 corpus rows: 178 exact table-root joins, 90 exact raw-axis joins, 3 cross-role address-only cases, and 21 `NO_SCANNER_COUNTERPART` rows. The 21 residuals consist of **19 table roots and 2 raw axes**.

The live scan has 34 helper profiles, including `0x23170` as a `2D_AXIS` UWORD 16x1 helper. Its presence in the helper catalogue is confirmed; the missed `0x23170` reads below are call-event/path misses, not helper-discovery absence. The target-side audit establishes that these 21 are not 21 unknown tables. They divide into:

- Existing, already-owned subsystem traces that should remain in their current WOs.
- Repeated helper invocations and branch alternatives that the current call extraction fails to preserve as separate pointer states.
- Explicit-axis arguments and helper families outside the current helper/axis output path.
- Direct-indexed byte/word reads and a literal-pointer parameter block that are not helper-table calls.
- A packed data region whose eight-byte V22 span contains two distinct four-byte direct-indexed sub-vectors.

The V2 `NO_SCANNER_COUNTERPART` statuses are preserved. This audit does not promote any donor semantics, scaling, units, or calibration status and does not edit V22.

## Scanner limitation demonstrated

The current baseline export labels its argument method `bounded_linear_register_window_56_bytes_plus_call_delay_slot`; it explicitly does not claim full control-flow/data-flow proof. At the helper-call layer, a PC-relative literal reference is followed to the first matching indirect call and the search then stops; the profile's `target_follow_limit` is 20 instructions. This omits later calls that reuse the same helper register and calls outside that follow distance. Separately, `track_register_window` linearizes branch alternatives, so it cannot preserve distinct R4 values reaching a common callsite. The repository's opt-in `extract_calls_enhanced` is a wider 128-byte linear scan with basic termination boundaries and register-copy tracking, not path-sensitive CFG analysis. It does not by itself solve either limitation or add direct-index-only reads to the helper table population.

Target LST evidence demonstrates each of these gaps:
- A common call instruction may be reached with distinct branch-selected R4 table pointers.
- Multiple calls to the same helper occur in one routine, often after an earlier sibling call.
- A pointer update in a SH-2 delay slot changes the effective table base.
- A table/axis may be passed as an argument to a helper family that the baseline catalogue does not export as a table/axis relation.
- Direct-indexed reads can be calibration-relevant without calling a recognized interpolation helper.

The next scanner change must enumerate all reachable call events for a loaded helper pointer (not just the first), remove the 20-instruction single-use assumption through bounded per-function reachability, retain a distinct observation for every branch-specific argument state, and keep direct-index reads in a separate evidence class. The `0x23170` profile is already recognized; the tests must guard against falsely reporting a missing helper family. The new path must remain opt-in until regression and determinism checks pass; it must not silently rewrite the baseline extractor or infer semantic meaning.

## Residual row disposition

| Address | V2 role / size | Target-side disposition | Scanner gap / current owner |
|---|---:|---|---|
| `0x09DAE` | root / 256 B | Ignition-family candidate; detailed ignition interpretation remains under WO90274, including the unresolved bit-7 condition. | Existing subsystem-owned lead. Keep WO90274 as sole semantic owner; do not duplicate ignition tracing here. |
| `0x0AF72` | root / 64 B | Target call `sub_22C00` at `0xAE928`; R4 points to AF72, R5 to `0x0F49E`, R6 to `0x0F50A`. The earlier sibling call at `0xAE910` reads `0x0ADF2` with R5=`0x0F4AE`. | Second helper call in same function; baseline misses the later call event. Target semantics remain owned by WO65293 / WO90232. |
| `0x0F50A` | raw axis / 8 B | X-axis argument to AF72 at `0xAE928`; its query lineage is the existing `U16[FFFF8494] >> 8` path. | Axis attachment lost with the second helper call. WO90232 owns query-domain interpretation. |
| `0x0E848` | root / 8 B | Branch path loads R4=`0x0E848` at `0x44244`, then reaches shared `sub_22DF8` call at `0x44268`; query input is `U8[FFFF85A8]`. | Branch-specific R4 state is collapsed at the common call. FND-000045 / WO90043 and WO90228 / WO90232 own semantics. |
| `0x0E858` | root / 8 B | Alternate branch loads R4=`0x0E858` at `0x4421E` and reaches the same call at `0x44268`; same raw query family. | Same branch-merge miss as 0E848. Preserve these as separate target objects despite nearby/equal-shaped vectors. |
| `0x0EDA0` | root / 16 B | Coolant-temperature soft plausibility threshold curve; WO90232 has the shared `FFFF84B8` query-source and fixed-grid evidence. | Existing sensor/query trace; retain under WO90232. No coolant or IAT map semantics are added by this audit. |
| `0x10226` | root / 32 B | Branch alternative loaded at `0x6F77C`; read by `sub_22F80` at common callsite `0x6F784`, with axis `0x109B4`. | Same callsite can also receive R4=`0x10CE2` from the alternate path. Path-sensitive argument alternatives required; WO90267 / WO90275 own pedal interpretation. |
| `0x10BAE` | root / 16 B | Direct UWORD index at `0x5C93E`: R4=`0x10BAE`, index is `U8[FFFF84AE]` multiplied by two, then word-loaded. Physical role remains unresolved. | Not a helper call. The extent `0x10BAE..0x10BBD` overlaps the `0x10BB8..0x10BC7` raw-axis span by six bytes: `00 00 00 92 01 24`. Keep the overlap explicit; do not merge or invalidate either object without proving the relevant read bounds. WO90258 owns query-origin work. |
| `0x10CE2` | root / 32 B | Alternate branch loads R4=`0x10CE2` at `0x6F702`; reaches the same `sub_22F80` call at `0x6F784` as 10226, axis `0x109B4`. | Same branch-sensitive callsite as 10226. Equal payload does not collapse the separate placement. WO90267 / WO90275. |
| `0x10D1A` | root / 8 B | `sub_22E44` call at `0x6AA5A`; delay slot `0x6AA5C` executes `add #8,r4`, producing the low-branch table pointer 10D1A from 10D12. Selector comparison uses `U16[FFFF84FE]` against 0x00C8. | Delay-slot add is supported, but R4 is already lost because the earlier sibling-call branch is linearized into this path. Preserve branch-local state before applying the delay-slot add. Closed semantic/reader evidence: WO65129. |
| `0x1005E` | raw axis / 32 B | Axis pointer loaded into R5 at `0x6FC94` for table `0x10D7A` and `sub_22F80` at `0x6FC98`; query byte is `U8[FFFF9860+0x8F]`. Helper pointer R14 is loaded at `0x6FC48`, roughly 40 instructions before this call. | The `0x6FC98` call lies beyond the 20-instruction helper-target follow limit, so its table/axis arguments never enter the baseline observation set. Existing table/query trace in WO70009 / WO65197 and ETC/torque owner WO90275. |
| `0x12A6E` | root / 32 B | Branch-selected R4 alternative loaded at `0x6F92E`; reaches common `sub_23170` call at `0x6F936`, axis `0x12C3E`. | Shared callsite also receives R4=`0x12D38` on the alternate branch. `sub_23170` is already recognized in the 34-helper profile set; the later call is missed after earlier call(s) consume the single helper-literal search. WO90267 / WO90275. |
| `0x12B3E` | root / 32 B | Explicit R4 pointer at `0x701B4`; read by `sub_23170` at `0x701BA`, with R5=`0x12B7E`. Paired `0x12B5E` path is read first at `0x701AC`. | `sub_23170` is recognized in the live helper profile set; the literal-load follower stops at its first call (12B5E) and misses the subsequent 12B3E call. WO90267 / WO90275. |
| `0x12D38` | root / 32 B | Alternate branch loads R4=`0x12D38` at `0x6F918`; joins the same `sub_23170` call at `0x6F936` as 12A6E, axis `0x12C3E`. | Same branch-sensitive shared call and first-call-only helper-literal search; `sub_23170` is already profiled. |
| `0x0C956` | root / 512 B | Second `sub_22D30` call at `0x6BB40`; R4=`0x0C956`, axes `0xFCBC` and `0xFCDC`. Earlier sibling call at `0x6BB24` reads `0x0C756`. | Repeated helper call in one routine. Capture all call events, not only first target per helper/routine. Existing helper-family evidence: WO65060. |
| `0x119C4` | root / 512 B | Second `sub_230B0` call at `0x69CC4`; R4=`0x119C4`, axes `0x1298E` and `0x129AE`; sibling `0x11BC4` is called earlier at `0x69CA8`. | Repeated mirror-helper call in one routine. WO65060 / WO65293. |
| `0x0D656` | root / 512 B | Second `sub_22D30` call at `0x66E3C`; R4=`0x0D656`, axes `0xF6F2` and `0x1133A`; sibling `0x0D456` is called at `0x66E26`. | Repeated helper call in one routine. WO65060 / WO65293. |
| `0x123C4` | root / 512 B | Second `sub_230B0` call at `0x67DE8`; R4=`0x123C4`, axes `0x128DE` and `0x12E18`; sibling `0x121C4` is called at `0x67DCA`. | Repeated mirror-helper call in one routine. WO65060 / WO65293. |
| `0x09392` | root / 14 B | Branch-selected literal-pointer reads in `sub_BF3xx`: `U8[FFFF84C9]` selects one of five UWORD entries at 9392/9394/9396/9398/939A. Two further words at 939C/939E are used as positive/negative adjustment steps. Current five branch values are all 0x64AB. The write at `0x90450` is a GBR-relative RAM store/mirror, not a ROM read. | Direct literal-pointer parameter block, outside interpolation-helper discovery. Do not describe as a generic seven-sample curve; semantic subsystem identity remains unresolved. |
| `0x0F316` | root / 8 B | Packed subrange within `dword_F310`. Distinct four-byte arrays begin at F316 and F31A; target branches load each base at `0x45BFC` / `0x45C14` and read a byte in the branch delay slot at `0x45C02` / `0x45C1A`. Index R7 is clamped to 0..3 after unsigned conversion and two shifts on the low branch; its upstream source is not established in this local slice. Sibling arrays are F312, F31E and F322. | Direct indexed byte arrays within a packed static-data block, not a helper table. Keep the eight-byte parent span and four-byte subranges distinct in evidence; no XML split authorized here. |
| `0x093DA` | root / 8 B | Four-UWORD coefficient block consumed by `sub_543CC` in the fuel path; independently documented under WO90233. | Direct coefficient/parameter consumption, not a helper-discovered interpolation table. Keep WO90233 as owner; no semantic changes. |

## Shared-query resolution status

This pass found useful direct-consumer anchors but does not close the shared query graph:
- `FFFF8494` remains a rolling snapshot with caller-specific transformations; WO90261 / WO90232 retain ownership.
- `FFFF85A8` is the RPM x12.5/LSB bucket source; the 0E848/0E858 vectors remain raw/provisional despite the numeric RPM coordinate.
- `FFFF84AE` is confirmed as the UBYTE direct index for 10BAE, but its allowed range/producer bounds and the six-byte overlap with 10BB8 remain open under WO90258.
- `FFFF84B8` remains the fixed AN27-derived query for EDA0/F10E; do not conflate the curve's role with fuel or intake-air tables.
- `FFFFA324` on 1005E is not the actual query used by the 10D7A reader; the direct callsite uses `U8[FFFF9860+0x8F]`. Preserve the V2 query hint as an inherited crosswalk annotation only until its source provenance is reconciled; do not assert FFFFA324 drives the 1005E reader.
- The selector for 09392 is `U8[FFFF84C9]`; the upstream producer/physical interpretation remains unresolved.
- The packed F316/F31A arrays use an R7 index that is range-limited locally, but the upstream source remains unresolved.

## Outcome and next action

All 21 rows now have a target-reader or existing-owner disposition. The 21 are not a new batch of 21 independent semantic investigations. The scanner's priority defect is now concrete: implement an **opt-in, path-sensitive call-event enumerator** and distinct direct-read discovery, while retaining the baseline 56-byte scanner and recording each branch-specific argument state as a separate observation.

Recommended follow-on work order: WO90281 — scanner CFG/path alternatives, repeated helper calls, delay-slot effective arguments, and explicit-axis/direct-index regression coverage. WO90258 and WO90232 continue to own source/query closure; WO90271–WO90278 remain untouched.

## No-edit / scope verification

- No target ROM bytes, LST bytes, A2L, V22, other calibration XML, Findings, workbook, or tune values were changed by WO90280.
- The V2 join is retained as the immutable scanner reconciliation; no row is silently reclassified as an exact match.
- All physical units and calibration meanings remain at their pre-existing confidence tier.
- Focused integration acceptance for the manifest-backed V2 pipeline passed in GitHub Actions run `49000104956`. The broader workflow still has the previously recorded unrelated calibration-recognition full-geometry SHA mismatch; this report does not claim the entire workflow is green.


## Additive erratum — AF72 second-call argument correction (2026-12-12)

A re-read of the exact AE8CE target instruction stream corrected the axis register attribution in the original residual audit. At `0xAE904`, the first call (`0xAE910`, table `0x0ADF2`) uses R5=`0x0F4AE`. After that helper returns, the second call re-establishes R6 from GBR and adds `0x6C`, then reloads R5 directly from GBR at `0xAE926`; therefore the `0x0AF72` call at `0xAE928` uses R5=`0x0F49E` and R6=`0x0F50A`. The CFG scan independently reproduced these values after GBR tracking was added. The earlier axis attribution is superseded; no XML or query semantics are promoted.
