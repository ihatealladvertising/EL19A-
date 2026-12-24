# EL19A V23 — full M4R, V6 A2L and XDF cross-reference

This is a relaxed candidate-elimination pass over the pinned EL19A ROM. Nissan symbols are moved to the start of titles where a useful donor symbol or symbol family is present, but donor identity, target function, and target scaling are kept as separate evidence questions.

## Pinned sources

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1,048,576 bytes; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Target definition: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, 431 root objects.
- M4R-746 A2L: `RD9A0200_INV.A2L`; SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`.
- M4R-712 A2L: `RD96C000_INV.A2L`; SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`.
- Relational export: `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_relational_a2l_v1.jsonl.gz`. It carries 12,405 characteristic declarations and 574 AXIS_PTS declarations; the current numeric payload sweep uses 1,469 characteristics and 557 AXIS_PTS with usable decoded vectors.
- M4R master index: `CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv`, 7,121 Nissan symbol records.
- V6/CF48D donor index: `v19_a2l_compu_candidates.tsv`; kept separately from M4R evidence because it is a different donor calibration.
- Cross-family lead set: `EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.tsv`.
- XDF: `19BE2A.xdf`, a VQ40/SH7058 donor, not the EL19A target; Git blob `ec96ed721a49d6d100cf9f5fbc0f9c8273914119`.

## Binary extraction and candidate search

All 431 V23 roots have their complete raw cell vector decoded from the target binary using the XML storage address, element width, and big-endian byte order. The corresponding declared target axes and address-backed raw breakpoints are also carried in the ledger. The stored cell values are not converted by RomRaider scaling during extraction.

The earlier M4R relational rank file contributes 11,207 target/donor rows over 280 target addresses. The ledger retains its top three donor candidates and adds a second, broader search against all 1,469 M4R characteristic vectors. This broad pass requires the same table kind (MAP/CURVE), same element width, and same point count before comparing values. It stores the top five distinct donor symbols, donor values/conversions/functions, and that characteristic's own A2L axes.

| Broad full-inventory measure | Result |
|---|---:|
| V23 2D/3D roots examined | 379 |
| Flat 2D/3D roots in the current ROM | 109 |
| Non-flat 2D/3D roots | 270 |
| Non-flat roots with at least one candidate under the relaxed cell/axis screen | 149 |
| Roots with at least one semantically compatible target/donor axis candidate | 22 |
| Target roots with a same-width/length M4R AXIS_PTS value candidate | 60 |

The 149 are candidate-bearing tables, not 149 identified maps. A value-shape hit is deliberately easy to obtain: curves with smooth ramps, shelves, or monotonic breakpoints can correlate well even when the underlying physical quantities are unrelated. The 22-axis subset requires a same-length donor axis with a shared broad domain token (for example, RPM or temperature); this is deliberately relaxed and is still only a lead. It does not establish axis index order, physical conversion equivalence, or a matching downstream consumer.

The older 280-address relational screen remains useful as a higher-context crosswalk:

| Measure | Result |
|---|---:|
| M4R rank rows | 11,207 |
| Geometry only | 7,608 |
| Geometry + payload available | 3,555 |
| Pearson >= 0.990 | 43 |
| Normalized 16-bin exact | 1 |
| Best candidate tier: T4 value-shape only | 31 addresses |
| Best candidate tier: T2 donor conflict | 2 addresses |
| Best candidate tier: T5 weak/unresolved | 247 addresses |

These figures describe candidate ranking, not confirmed equivalence. In the full ledger, every candidate keeps its source variant, datatype/width, unit, conversion, cell vector, function membership and own axis data. The M4R-712 and M4R-746 files are related M4R lineage and are not treated as independent target-side proofs.

## XDF and cross-family evidence

The XDF bridge still provides seven explicitly curated target anchors: three ignition-trim structural leads, the 0x0A552 main fuel-compensation scaling equivalence, and three unresolved misfire-threshold-versus-knock-slice comparisons. The XDF contains 848 XDFTABLEs, but this repo does not contain its paired donor calibration binary for a full payload-to-payload comparison. The two exact target-address overlaps found by direct address search (0x0FEC0 and 0x0E9AC) are geometry/role mismatches, so no extra XDF value transfer was made.

The new ledger attaches 122 V6/CF48D address-index rows, M4R master-index address alternatives for 50 target roots, and 289 Stage 3 cross-family lead records. These are kept as separate donor/evidence sources; a V6 structural-single symbol is not relabelled as an M4R symbol.

## Title-prefix changes and confidence

Fifty-five root titles were revised in this PR branch relative to the original main baseline. The count includes initial symbol-prefix normalization, later candidate additions, and four explicit downgrades to unresolved M4R hypotheses. The edits put donor symbol text at the literal beginning of the title and retain the [P], [SH7058-CONSENSUS], M4R hypothesis, or competing-candidate qualifiers. A symbol at the front is a searchable candidate label; it does not by itself promote a table to confirmed status.

| Current title/evidence status | Roots |
|---|---:|
| M4R symbol hypotheses retained as title prefixes | 20 |
| M4R shape-only hypotheses with explicit unresolved marker | 4 |
| V6/SH7058 donor symbol candidates moved to title front | 30 |
| Target-consumer-supported V6 symbol candidate (0x10FEA) | 1 |
| Pre-existing project symbol prefixes from other evidence | 63 |
| M4R ranked candidates, no title symbol assigned | 35 |
| No current symbol candidate | 278 |
| **Total V23 roots** | **431** |

Four old M4R prefixes were specifically downgraded to unresolved hypotheses because the master symbol index did not support the target-address mapping: 0x0F072, 0x0F38E, 0x1031C and 0x105FC. The LPG suffix in the 0x0F072 hypothesis is not present as an exact symbol in the master index. The other three remain shape-only alternatives, not exact address assignments.

### Important example: 0x10FEA

The target-side reconciliation in `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` and `CONTROL/WO90273.md` supports 0x10FEA as an AN27-indexed initial TP-like value curve. The two callers derive the query from AN27 temperature RAM fields and stage the interpolated word at FFFF1848. The result then combines with the 0x0A552 multiplier; the corrected TP-like value is written to FFFF84AC / FFFF8496. This is why the title now begins `mTTPINT` with a [P] marker.

The mTTPINT name and 1/2048 ms conversion are V6/CF48D A2L donor evidence; the EL19A target trace supports the initial TP-like function, but it does not independently prove a physical injector on-time or target timebase calibration. M4R shape alternatives such as `Ctp_tco_ini_i_sta` and `Ctp_tco_pinj_fim_alco` remain donor comparisons, not substitutes for the target consumer path.

### Two deliberately unresolved examples

- **0x110DA / `Ctp_sta_off_ofs`:** the M4R donor vector is a strong shape match, but its own axis is coolant temperature. The EL19A target uses a separate target axis vector and the reader query is U8[FFFF84BE], whose source/domain remain unresolved. Do not transfer the donor RPM/Celsius semantics.
- **0x1501C / `Ctd_inj_efy_dz`:** both M4R variants produce a strong value-shape hit, but the donor's own axis is cylinder count 0..7 while the target currently has a static UWORD grid. That remains a value-pattern hypothesis, not a semantic match.





## Knock-family lead: 0x14EE2 / M4R `ip_itc_knk[0]`

The target table at `0x14EE2` is a confirmed 8×1 UBYTE vector `[20,10,5,3,3,2,2,1]`. Its reader `sub_22EFC` at `0x55546` queries from U16 `FFFF85B2` (an alias of `FFFF85DA`, the RPM mirror) after a right shift; the target axis `0x14EDA` is `[0,24,48,72,96,120,144,240]` at 25 RPM/count. The result is stored to `FFFF8ACA`, with `sub_55518` recorded as the first downstream consumer, but that consumer's physical role remains untraced (WO90217 / WO65239).

Both M4R A2L variants contain `ip_itc_knk[0]` under `C_6_KNCK` / `KNCK_Detection`, described as an integration-time-constant curve for a knock sensor. Its own axis is also RPM, with physical breakpoints approximately 992–6016 RPM. This makes it a useful knock-family candidate under relaxed elimination standards. However, the M4R vectors rise (M4R-712: `[0,4,4,6,8,8,12,14]`; M4R-746: `[0,4,4,6,8,14,14,14]`) while EL19A falls; their Pearson correlations with the target vector are approximately −0.816 and −0.802. The breakpoints are not identical either.

The title therefore uses `ip_itc_knk[0]?` as a **low-confidence candidate prefix**, not as a verified definition. No donor unit, scaling or physical knock algorithm is transferred. This is not yet one of the knock-count surfaces: it is an RPM-indexed one-dimensional curve with an unresolved downstream role.

## Target-side elimination: 0x0AB62 / 0x0AB72

The broader value/axis search surfaced M4R `Cmp_blow_ctr_dec` against both of these byte-identical 4×4 UBYTE tables (Pearson (r\approx0.912)). That is a false positive, not a Nissan symbol assignment.

The later V23 ETC batch solve and RPM-axis correction pass provide the target-side discriminator:

- Both are called by `sub_6E3CC` through `sub_22B7C` and are part of the ETC diagnostic threshold/gating path.
- Their axes are X `0x0F552=[0,23,40,45]`, the Q(TVO)/16 lookup grid, and Y `0x0F54E=[0,44,70,80]`, the provisional RPM breakpoints.
- Q(TVO) is generated from `U16[FFFF14C8]` through `0x10F8A`, with the result written to `U16[FFFF33EC]`; the table query is clamped from `U16[FFFF33EC] >> 2`.
- Map A, `0x0AB62`, has query-1 `UBYTE[FFFF33E6+8]` and stages its result at `FFFF2B4B`. Map B, `0x0AB72`, has query-1 `UBYTE[FFFF859C+8]` and stages its result at `FFFF2BF7`.

This rejects the M4R blow-by label because its own axes are RPM × MAP (hPa) and its function is blow-by counter decrement; EL19A is RPM × Q(TVO) within the ETC diagnostic path. The donor's RPM-axis similarity explains the candidate score but does not establish functional equivalence.

**Current naming boundary:** retain the existing ETC diagnostic threshold titles, but do not assign `Cmp_blow_ctr_dec` or another M4R symbol. The software role is now supported; the physical threshold units and final downstream physical effect remain unresolved, as recorded in FND-000040 / REC-000042. The two target maps remain separate objects because their query-1 sources and result RAM cells differ, despite identical payloads.





## Additional rejected/unresolved leads: 0x0FC90 and 0x0F4C2

### 0x0FC90 — M4R `Ctp_owe_toil` remains an alternative, not a prefix

The target is an 8×1 UWORD BE curve read by `sub_22F54` in `sub_969C2`. Its query is `U8[FFFF84BA] << 8`, with the ROM axis at `0x111EA`; the result is stored at `FFFF27DC`. WO90188 reports no downstream consumers in the pinned LST and explicitly disposes the work as RECORD_ONLY. The axis caption displays `x/256−50 °C`, but AN27's physical sensor/channel identity is not established by the table itself.

The full M4R pool finds `Ctp_owe_toil` in both donor variants. Its own axis is a temperature-like `Ctb_owe_toil` vector (axis Pearson about 0.972 for M4R-712 and 0.914 for M4R-746), but its curve values correlate negatively with EL19A (about −0.604 / −0.728). The M4R symbol index already points `Ctp_owe_toil` to other EL19A candidate roots, and its donor description/function is a PWM-to-oil-temperature conversion. Therefore the symbol is retained as a cross-reference alternative but **not** placed in the V23 title for 0x0FC90.

### 0x0F4C2 — knock-family donor names retained as alternatives only

The target curve is 8×1 UBYTE, queried by `U8[FFFF85A4]` through `sub_22EFC`; its axis `0x0F49E` is RPM at 50 RPM/count (1200–5200 RPM). The result is stored at `FFFF16F6`, but WO90184 found no downstream consumers and is RECORD_ONLY.

M4R offers two knock-family alternatives with the same broad RPM domain: `ip_itc_knk[0]` (Integration Time Constant; KNCK_Detection) and `id_maf_min_ad_1_knk` (air-mass threshold for knock adaptation; KNCK_Activation_cond). The first gives only moderate value-pattern similarity (Pearson about 0.62–0.69 across variants); the second donor vector is flat at 255. This is a useful knock-related search lead but does not justify selecting either symbol or calling the target a confirmed knock integration/MAF threshold surface.

## V6 paired-family symbol leads

Two existing EL19A pairs now carry deliberately provisional V6 donor-family prefixes. These are useful names for search and elimination; they are not a transfer of V6 calibration semantics or scaling.

### 0x0A342 / 0x0A382 — `mMITANDA?` / `mMITANDD?`

WO65135 and WO65141 identify a V6 paired 8×8 UBYTE MAP family: `mMITANDA` at V6 0x9E2E and `mMITANDD` at V6 0x9E6E, in KF7-304.2[21]. Both declare output conversion COMP_0009 = 0.78125%/count and axes `mITANDNE` (50 RPM/count) and `mITANDQH` (1/256 per count).

The EL19A objects are also paired 8×8 UBYTE maps. Their constituent axes are target `0x0DFF2` (RPM, x50; raw 8..128) and `0x0DFFA` (raw query U8[FFFF857A]; raw 0..224). This produces a plausible paired-family geometry and axis-scale relationship. It does **not** prove that the target raw query is the donor's normalized air quantity or that the XML X/Y orientation should be copied from the donor.

EL19A selects the two roots through target-side state: the bit-7 branch of `FFFF85FB` chooses 0x0A342 versus 0x0A382; the separate query-1 field is `U8[FFFF860D] & 0x08` (0 or 8). Existing first-consumer work records result staging at FFFF1852/FFFF185A and FFFF189C/FFFF18C4, but no throttle-actuator endpoint or donor A/D branch correspondence has been established.

For that reason both titles list `mMITANDA?` and `mMITANDD?` as alternatives. The names are not assigned one-to-one to the two EL19A banks.

### 0x0B756 / 0x0B7D6 — `mMABFSFT?` / `mMABFSFT2?`

WO65141 identifies the V6 pair `mMABFSFT` at V6 0xB172 and `mMABFSFT2` at V6 0xB1F2, both 8×8 UWORD MAPs in KF7-313C.1[36] “Interface”. The donor A2L declares `COMP_0483_S = (raw−32768)×0.002`, an RPM axis at 12.5 RPM/count, and a second axis at 1/2048 ms/count.

EL19A 0x0B756/0x0B7D6 are paired 8×8 UWORD BE roots read by `sub_22CF8`, with shared target axes at 0x0FCFC and 0x0FD3C. The RPM breakpoints 96..320 map to 1200..4000 RPM at 12.5 RPM/count. The second target axis raw values 6144..26624 would span 3..13 ms under the donor conversion, a plausible scale analogue but not an EL19A-confirmed physical timebase. The 0x0B756 payload is centered near 0x8000; 0x0B7D6 is exactly 0x8000 in all 64 cells and may be a neutral/disabled companion.

This is a good paired UWORD family lead under relaxed standards, but the V6 donor payload/axis bytes are not available for byte-value validation and the EL19A query/output semantics remain incomplete. The `mMABFSFT?` / `mMABFSFT2?` member assignment is therefore provisional; in particular, the constant 0x0B7D6 surface is not evidence that its active software role matches the donor’s second map.

## Full-pool elimination pass: 35 M4R-ranked roots without new symbol prefixes (2026-12-23)

This pass reviewed all 35 rows whose status was `M4R_RANKED_CANDIDATE_ONLY_NO_TITLE_ASSIGNMENT`. It compared each target payload and its declared target axis against the **same characteristic's own M4R AXIS_PTS_REF**, the broader M4R AXIS_PTS candidate pool, master-index address leads, and the available target-side/Stage 3 evidence. It did not use Pearson correlation alone as an assignment rule.

**Outcome:** no new M4R symbol prefix was justified in these 35 roots. This is an intentional elimination result, not a failed naming pass. Existing target-side identifications and the already-provisional V6 `mTFNCRADV?` lead are retained. The detailed decisions, candidate names, confidence and reasons are embedded under `target_side_adjudications_json.candidate_elimination_pass` in the TSV.

| EL19A root | Strongest M4R/donor lead(s) reviewed | Adjudication |
|---|---|---|
| `0x1007E` | `Ctp_is_out_sta_dly`, `Ctp_tco_sta_is_trs_dly` | Reject: high value-shape similarity, but donor coolant-temperature axis does not match target breakpoints. |
| `0x100DE` | `Ctp_toil_is_n_ofs` | Reject: oil-temperature donor axis conflicts with the target RPM query. |
| `0x10146` | `Ctd_inj_efy_dz` | Reject: all cells are `0xFFFF`; weak geometry-only lead. |
| `0x10186` | `Cmp_n_prs_alco_ad_fac_down/up`, alcohol thresholds | Reject: all-zero payload; no target consumer or axis support. |
| `0x10266` | `Ctb_tco`, `Ctb_ac_forb_is_n`, `Ctb_toil`, `Ctb_eal` | Reject: linear ramp correlates at 0.99885 with several unrelated donor axes; domain is not identifiable. |
| `0x102E6` | `Ctd_inj_efy_dz` | Reject: all cells are `0xFFFF`. |
| `0x1033C` | `Ctp_tco_dec_sta_fim` | Keep target PID 0x04 engine-load identification; M4R start fuel-mass decrement is a different role. |
| `0x1037C` | `id_maf_dif_tra_knk` | Reject: four constant UWORD cells; donor datatype/function does not fit. |
| `0x103AC` | `Ctd_inj_efy_dz` | Reject: eight constant cells; no active pattern or consumer match. |
| `0x1040C` | `Ctb_is_n_d_dif`, `Ctp_owe_toil`, AJS curves | Reject: the high AXIS_PTS correlation has an incompatible signed RPM-difference raw domain; other hits are shape-only. |
| `0x1061C` | `Ctp_toil_is_n_ofs` | Reject: target monotonic vector/axis does not establish an oil-temperature-indexed idle offset. |
| `0x1063C` | `Ctd_inj_efy_dz` | Unresolved constant 256 surface; Stage 3 lead is not a semantic identification. |
| `0x1064C` | Existing `mTFNCRADV?` | Keep existing provisional V6/CF48D start-up ignition lead; no M4R corroboration added. |
| `0x10974` | `Ctp_tco_out_inj_sta_n_thd`, `Ctp_acel_pdl_lih_n_sp` | Keep SH7058 consensus Airflow / Load Compensation label; donor axes/functions conflict. |
| `0x10984` | `Ctp_owe_dil`, `Ctb_owe_oil_dil`, `Ctb_n_alt` | Reject prefix: target query is RPM; oil-dilution and alternator axis hits are competing shape correlations, not function matches. |
| `0x10A34` | `Cmp_n_prs_alco_ad_fac_down` | Reject: all 16 cells are neutral `0x8000`; no target role. |
| `0x10A54` | `Ctd_inj_efy_dz`, `Ctp_alt_pow_fil_fac` | Reject: injector dead-zone donor requires cylinder-count axis; target uses a different raw axis. |
| `0x10A64` | Same as `0x10A54` | Same payload/axis conflict; no symbol prefix. |
| `0x10A84` | `Ctp_ac_forb_is_n`, AGB idle/torque entries | Keep target P0101 / Load Query Conditioning label; donor RPM and gearbox roles are not target-supported. |
| `0x10AE4` | `Ctd_inj_efy_dz` | Reject: all cells are `0xFFFF`. |
| `0x10B64` | `Cmp_n_prs_alco_ad_fac_down` | Reject: all-zero payload; no active target support. |
| `0x10BC8` | `Ctp_owe_toil`, `Ctb_cur_spd`, `Ctb_owe_toil` | Keep effective-zero/raw-only status; centered target values and unresolved query defeat the oil-temperature shape hit. |
| `0x10C08` | `Ctd_inj_efy_dz` | Reject: all-zero axis vector. |
| `0x10D02` | `Ctd_inj_efy_dz` | Reject: all-zero axis vector. |
| `0x10D42` | `Ctb_tco`, `Ctb_ac_forb_is_n`, `Ctb_toil`, `Ctb_eal` | Reject: duplicates the ambiguous linear ramp at 0x10266. |
| `0x10E6A` | `Ctp_owe_toil`, `Ctb_cur_spd`, `Ctb_owe_toil` | Keep SH7058 consensus Speed-Dependent Operating Correction label; donor oil-temperature purpose/axis is not matched. |
| `0x10E8A` | `Ctd_inj_efy_dz` | Reject: all-zero axis vector. |
| `0x10F6A` | `Ctp_raw_p_d_fac`, `Ctp_cut_decl_dly`, `Ctp_max_ftc_dyn_is_sp` | Reject: candidate donor axes are static-error RPM difference or gear index; target axis vector is neither. |
| `0x10FFA` | `Ctp_tco_sta_is_trs_dly`, `Ctp_is_out_sta_dly` | Reject: one sentinel followed by a flat plateau; donor coolant-temperature curves are shape-only. |
| `0x11944` | `Cmp_is_p_err_gear_fac`, canister maps | Keep unresolved neutral 8x8 surface; 63 of 64 cells are `0x8000`, no matching M4R payload/axis. |
| `0x12A2E` | `Ctp_toil_is_n_ofs` | Reject: duplicate of 0x100DE with the same RPM-vs-oil-temperature mismatch. |
| `0x14FDC` | `Ctp_ajs_gear_rat`, `Ctb_ajs_aux_tql` | Reject: power-of-two axis values do not match donor gear-ratio values or Nm breakpoints. |
| `0x14FFC` | Same as `0x14FDC` | Same power-of-two vector and donor mismatch. |
| `0x154D0` | `ip_itc_knk[0]`, `id_maf_min_ad_1_knk`, `id_n_grd_max_knk` | Keep knock-family alternatives only: target axis domain and values do not match donor RPM/raw domain; target consumer unresolved. |
| `0x154D8` | `ip_itc_knk[0]`, `id_maf_min_ad_1_knk` | Keep knock-family alternatives only: paired half-scale curve is interesting but no axis/consumer match; no knock-count claim. |

### Consequences

- No V23 table title, payload, axis, storage definition or scaling was changed by this elimination pass.
- The M4R candidate pool remains available in the TSV for later cross-checks; rejected names are not deleted from evidence.
- `0x154D0` / `0x154D8` remain worth a separate target-side consumer trace because their UBYTE vectors share the same raw static axis and are approximately half-scale companions. Their M4R knock-family hits are **not** sufficient to label them as knock integration or knock-count surfaces.
- The high-rank constant/sentinel candidates remain recorded rather than silently discarded. Any future semantic upgrade should come from target query/call-path evidence or a target-family calibration match.

## Target consumer follow-through: 0x154D0 / P2138 and 0x154D8 / P2135

This target-side call-path follow-through supersedes the earlier “knock-family search alternatives only” disposition for these two roots. The M4R `ip_itc_knk[0]` value-shape hits are false positives. The EL19A tables are **throttle/pedal sensor-correlation diagnostic thresholds**, not knock-control surfaces.

### 0x154D0 — P2138 D/E correlation threshold

- Target payload: UBYTE `[34,47,60,120,160,160,160,160]`.
- Reader: `sub_22DF8` at `0x98586`; table pointer literal at `0x985CC` = `0x154D0`.
- Caller query: `U8[FFFF987A]` is doubled and saturated to 255 before the helper call (`0x98570–0x98580`). `sub_22DF8` uses its implicit fixed raw query grid `[0,32,64,96,128,160,192,224]`, with upper bound `0xE0`; no explicit ROM axis is expected.
- Result: returned UBYTE in `R0`, extended into `R6` at `0x9858E`. It is compared at `0x98592` and `0x9859C` against two separately derived UWORD sensor-difference candidates in `R4` and stack-local `R7`. Exact physical channel ownership for those difference inputs is not fully established.
- Additional gates include `FFFF99F0.bit6`, UBYTE `FFFF84D4+0x56` (snapshot `FFFF852A`) compared against `0x64`, `FFFF3628+6.bit7`, and a bit test on `byte_12844+0x3A`; the routine tracks state in `FFFF35CE.bit4`.
- Threshold-exceed fault path: `0x9860C` calls `sub_71F74` with argument `0xAA`, DTC slot 170 / P2138. A separate early pass-clear path is `0x98562` via `sub_80334(0xAA)`; that branch bypasses the lookup.

The standard P2138 description is Throttle/Pedal Position Sensor/Switch D/E Voltage Correlation. The target call path supports this DTC-level role. However, `FFFF987A` is only linked by snapshot alias to `FFFF9930`; that does not prove the exact physical D/E RAM-channel assignment. Threshold engineering units remain unresolved.

### 0x154D8 — P2135 A/B correlation threshold

- Target payload: UBYTE `[22,28,35,60,80,80,80,80]`.
- Reader: `sub_22DF8` at `0x98948`; table pointer literal at `0x989AC` = `0x154D8`.
- Caller query: `U8[FFFF98FC]` is doubled and saturated to 255 before the helper call (`0x98932–0x98942`); the same fixed raw query grid `[0,32,64,96,128,160,192,224]` applies.
- Result: returned UBYTE in `R0`, extended into `R6` at `0x9894C`. It is compared at `0x98954` and `0x9895E` against two separately derived UWORD sensor-difference candidates in `R4` and stack-local `R7`. Exact physical channel ownership remains unresolved.
- `FFFF98FE` is independently established as a snapshot mirror of `FFFF99B4`, Absolute Throttle Position / OBD PID 0x11. The query byte `FFFF98FC` is only linked to `FFFF99B2` by the snapshot alias; it is not enough to map all A/B channels.
- Additional gates include `FFFF99F0.bit6`, `FFFF84D4+0x56` / snapshot `FFFF852A >= 0x64`, `FFFF3628+6.bit7`, `byte_12844+0x3B.bit3`, and monitor state/cooldown checks. Status byte `FFFF3605` (`FFFF35CB+0x3A`) carries the relevant bit 1.
- Threshold-exceed fault path: `0x989DC` calls `sub_71F74` with argument `0xB0`, DTC slot 176 / P2135. Separate pass-clear path `0x98A0C` calls `sub_80334(0xB0)` on an alternate branch.

The standard P2135 description is Throttle/Pedal Position Sensor/Switch A/B Voltage Correlation. The target call path supports this DTC-level role, but the full A/B RAM-channel assignment and threshold engineering units remain unresolved.

### XML and evidence consequences

- Both XML roots now use target-supported P-code functional titles and a Diagnostics / Throttle-Pedal Sensor Correlation category.
- Both remain `Raw_UBYTE`, with the fixed helper query grid retained as raw coordinates. Caller-side `×2` and saturation behaviour is documented, but the table output is not assigned volts or another physical unit.
- No M4R knock symbol, knock-count identity, knock-integration identity or donor scaling is transferred. The prior `ip_itc_knk[0]` hits are retained only as rejected candidate history in the crosswalk.
- Historical WO90218 / WO90219 RECORD_ONLY reports remain unchanged; this is the later target-side follow-through that extends them through the DTC decision sites.

Focused register-level record: `EVIDENCE/EL19A_V23_0x154D0_0x154D8_DTC_CONSUMER_FOLLOWTHROUGH_V1.md`.

## Interpretation rules

1. Compare an M4R characteristic only with its own declared `AXIS_PTS_REF`; do not borrow a similar axis from another characteristic.
2. Keep target big-endian data separate from M4R donor byte order, conversion formulas and physical values.
3. M4R index links, V6/CF48D A2L links, XDF anchors and Stage 3 target-side leads are separate evidence layers; they are not merged into a fictitious single confidence score.
4. Pearson correlation and normalized 16-bin similarity are ranking tools. Exact/near patterns are not enough when target query inputs or donor axes conflict.
5. Flat target payloads do not provide useful cell-pattern discrimination. They remain in the ledger, with alternatives and other evidence, but are not forced into symbols.
6. No table values, axes, scaling definitions, or target calibration data were changed by this title/evidence update.

## Files

- `EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.tsv`: 431 rows with complete EL19A raw cell vectors/target axes, prior relational top-three candidates, full-pool M4R characteristic candidates, M4R AXIS_PTS candidates, V6/CF48D candidate mappings, M4R index address candidates, Stage 3 evidence, and symbol-prefix provenance.
- `EL19A_8CMCKRN5_curated_v23.xml`: title-prefix changes only. Candidate markers and unresolved states remain visible.
