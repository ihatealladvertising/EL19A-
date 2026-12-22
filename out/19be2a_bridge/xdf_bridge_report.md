# 19BE2A.xdf -> EL19A V23 semantic bridge

- XDF: `19BE2A.xdf` SHA-256 `dbcb2a03a949b65fb68aff3298fa8c57aa62efabf6fdef8d8625921bddf11b96` (4358 items: 848 tables, 3189 constants, 321 flags)
- Target ROM: `VERSA f501.bin` SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- V23 baseline: `C:\Users\Vivian\wo90351_mainport\out\v23_staging\xdf_bridge_baseline\EL19A_SH7058_tunable_v23.preview.xml` (378 roots / 385 axes, target-verified raw XML)
- Enriched XML: `EL19A_SH7058_tunable_v23_xdf_enriched.preview.xml` SHA-256 `411f508cca46f3a08d5659a034df71c09c53ce8fc87c15b096be389b60d30554`
- Crosswalk: `xdf_el19a_crosswalk.json` SHA-256 `5f46fd27d7cfc99a1bf41ea127c98dad91595f212a1bc61b8bc8b541ab921234`
- Signature catalog: `signature_catalog.json` (378 root signatures; bounds_errors=0, pre-existing baseline root_overlaps=1: 0x10c28..0x10c38 (RAW_0x10C28_2D_CONSTANT_ZERO_UWORD_) overlaps 0x10c32..0x10c42 (RAW_0x10C32_2D_IMPL_uint16_8x1 [CON))

## Tuning-guide semantics (donor metadata, non-promoting)

`19BE2A_tuning_guide.html` (SHA-256 `7579931d26aff7045cd34311249670339777adbfb7d1f6cb7614427a4db75dcb`) defines the donor's confidence tags (`OK` = proven role+scaling, `~` = role known/scaling unchecked, `?`/`!` = unproven), `(Val)` cross-check twin rule, `[flat]` inactive payload rule and six checksum words. The guide explicitly warns that identical stock payloads are not necessarily `(Val)` pairs; e.g. high-octane and regular-fuel spark trims are separate stages. These rules remain donor metadata: they guide the layout signature model but are never target proof.

## Critical correction to prior Gemini analysis

`19BE2A.xdf` is a TunerPro definition for the **VQ40DE (SH7058, 1 MB)**, not EL19A MR18DE. The specific XDF addresses quoted in that analysis (`0x9C2E`, `0xA552`, `0x10F8A`, `0x10AA4`, `0xB012`, `0x9B2E`, `0x9DAE`, `0xE678`, `0xF3D6`) have **zero literal hits** in `19BE2A.xdf`. Structural alignment exists via bounded block translations, not address identity.

## Verified anchors

- `0x9951` -> `0x9b2e` (delta `0x1dd`, STRUCTURAL_BLOCK_LEAD): XDF `Ignition timing trim - cold engine [~]` vs V23 `[P] Ignition Degrees Candidate Family (9B2E; bit7 unresolved)`
  - 3 adjacent XDF 16x16 U8 ignition trims (0x9951/0x9A51/0x9B51, X-64) align with 3 EL19A 16x16 U8 ignition candidate maps (0x9B2E/0x9C2E/0x9DAE)
  - EL19A payload uses offset-binary centre 64 with bit-7 knock marker (>=128), matching XDF KNOCK ZONE description
  - target reader path (sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720) corroborates ignition scheduling, not scaling proof
- `0x9a51` -> `0x9c2e` (delta `0x1dd`, STRUCTURAL_BLOCK_LEAD): XDF `Ignition timing trim - warm, high octane [~]` vs V23 `[P] Ignition Degrees Candidate Family (9C2E; bit7 unresolved)`
  - same +0x1DD block translation as 0x9951 -> 0x9B2E; both XDF maps are 0x100 apart and both EL19A maps are 0x100 apart
  - XDF states warm high-octane and regular-fuel maps are identical in stock; EL19A 0x9C2E and 0x9DAE are byte-identical
- `0x9b51` -> `0x9dae` (delta `0x25d`, STRUCTURAL_BLOCK_LEAD): XDF `Ignition timing trim - warm, regular fuel [~]` vs V23 `[P] Ignition Degrees Candidate Family (9DAE; bit7 unresolved)`
  - byte-identical EL19A duplicate of 0x9C2E matches XDF stock equivalence of warm high-octane and regular-fuel trims
  - same geometry, X-64 equation and bit-7 knock zone domain
- `0xa2d1` -> `0xa552` (delta `0x281`, CONFIRMED_SCALING_EQUIVALENCE): XDF `Fuel compensation - main [OK]` vs V23 `Target Fuel Enrichment / Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)`
  - XDF [OK] equation X/128*100 matches V23 scaling Data_Pct_x0p78125 (x/128*100) exactly
  - EL19A 16x16 U8 values 112..138 (mean 127.6) centre on 100% neutral correction (raw 128)
  - XDF description: main correction of calculated engine load by rpm and throttle load before the load filter
- `0xb191` -> `0xb012` (delta `-0x17f`, CONFLICT_UNRESOLVED): XDF `Misfire detection threshold (A) [?]` vs V23 `Knock Slice Map 1 (16x16) [SH7058-TARGET] (0B012)`
  - XDF [?] marks three adjacent 16x16 U8 surfaces (0xB191/0xB291/0xB391) as misfire detection thresholds; EL19A V23 labels 0xB012/0xB112/0xB212 as Knock Slice Maps
  - EL19A 0xB012/0xB112/0xB212 share the identical first row [14,14,14,14,14,13,13,13,15,...]; XDF 0xB191 row 8 contains the same threshold motif shifted by one byte
  - XDF confidence [?] = unproven role; both labels preserved, no promotion or renaming
- `0xb291` -> `0xb112` (delta `-0x17f`, CONFLICT_UNRESOLVED): XDF `Misfire detection threshold (B) [?]` vs V23 `Knock Slice Map 2 (16x16) [SH7058-TARGET] (0B112)`
  - same -0x17F block alignment and [?] semantic conflict as 0xB191 -> 0x0B012
- `0xb391` -> `0xb212` (delta `-0x17f`, CONFLICT_UNRESOLVED): XDF `Misfire detection threshold (D) [?]` vs V23 `Knock Slice Map 3 (16x16) [SH7058-TARGET] (0B212)`
  - same -0x17F block alignment and [?] semantic conflict as 0xB191 -> 0x0B012

## Annotation tiers

| Tier | Count | Promotion |
|---|---:|---|
| STRUCTURAL_BLOCK_LEAD | 3 | none (non-promoting annotation) |
| CONFLICT_UNRESOLVED | 3 | none (non-promoting annotation) |
| CONFIRMED_SCALING_EQUIVALENCE | 1 | scaling confirmation only |

All annotations are `is_target_proof=False` and `semantic_equivalence_asserted=False`. V23 addresses, dimensions, scalings, axes and raw cell bytes are unchanged.

