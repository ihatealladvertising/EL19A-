# EL19A VVT Candidate Value-Pattern Triage — 2026-12-22

**Status:** BOUNDED CANDIDATE REVIEW — one unresolved target VTC-context lookup retained; no target VVT calibration definition confirmed.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB. SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Scope:** Existing target-side candidates and reader evidence only; exact values inspected from the pinned target ROM. No broad source-forward scan, no tool development, no XML/ROM/calibration edits.

## 1. Executive result

The tool's VVT-labelled candidate set contains several false positives caused by donor-symbol brackets, broad category names, or flat stock payloads. **No examined target object currently satisfies all three requirements for a VVT calibration identity:**

1. a non-flat, meaningful target payload;
2. a target-side query/axis tied to cam phase, cam setpoint, cam feedback, VVT actuator duty or a related validity/adaptation state; and
3. a consequential target consumer that makes the VVT role intelligible.

The only target object retained on a VTC/VVT shortlist is **`0x0EEDE`**, an 8-point UBYTE lookup with an actual target reader. Its shape is plausible for a saturating correction/limit curve, but the input domain and first meaningful consumer are unresolved. It remains raw and unlabelled.

The other explicit `Variable Valve Timing//Main` candidates in the current master-tree coverage—`0x0F952`, `0x103AC`, `0x1063C`, `0x1074C` and `0x1075C`—are all **flat in the pinned stock ROM**. They do not presently show a live varying VVT schedule. A flat payload does not prove that the ECU never has a VVT feature; it does mean the current ROM values do not support treating these objects as active calibration curves.

## 2. The only unresolved target VTC-context reader: 0x0EEDE

Exact target payload:

`06 10 1B 26 30 3C 50 50`

- Geometry/storage: 8×1 UBYTE.
- Distinct values: 7; monotonic rise from 6 to 80 followed by a two-point plateau.
- Axis/query candidate: 8-point vector at `0x0E04A`, stored values `0, 4, 8, 12, 16, 20, 28, 40`.
- Reader: `sub_5FA70` passes `0x0EEDE` to `sub_22EFC` at `0x626A2`.
- Result handling: staged at `FFFF2150+0x798` and `FFFF9026`, then compared against `FFFF91AE`.
- Boundary: the runtime producer/domain of the query and the first meaningful consumer of the staged result are not established.

The ascending-then-plateau pattern is consistent with many generic functions: a limit, normalized correction, threshold ramp, or saturating characteristic. It is **not a distinct VVT signature**. The donor evidence conflicts: the crosswalk has V6 `mTPDNSLIM`, Juke `mTVTCKTN`, and separate RAM-name candidates; the target's 8-byte payload does not equal the cited Juke `mTVTCKTN` payload. No shared A2L identity is established.

**Disposition:** retain `0x0EEDE` as the existing raw VTC-context lead only. Do not call it cam angle, desired phaser angle, duty, VVT limit, RPM or degrees. This remains the focused target trace in open `WO90375` §B.

## 3. Explicit VVT-category roots that are flat in the stock target

| Address | Geometry/type | Exact pinned target values | Tool/donor label | Disposition |
|---|---|---|---|---|
| `0x0F952` | 8×1 UWORD BE | `32,32,32,32,32,32,32,32` | `mHADFD`; broad `mTVTBASE` bracket; M4R lead points to injection function | Flat; no VVT-specific query contract |
| `0x103AC` | 8×1 UWORD BE | `58` repeated 8 times | `mTVTBASE`; M4R lead `Ctd_inj_efy_dz` | Flat; donor/function conflict |
| `0x1063C` | 8×1 UWORD BE | `256` repeated 8 times | `mTVTBASE` | Flat; no target cam-angle query |
| `0x1074C` | 8×1 UWORD BE | `32768` repeated 8 times | V6 exact-payload candidates `mTHAOSC`, `mTHROSC`, `mTRNDFP`; M4R lead points to injection function | Flat; not a VVT identity |
| `0x1075C` | 8×1 UWORD BE | `32768` repeated 8 times | Same donor candidate group as `0x1074C` | Flat; duplicate-value coefficient-like placement |

The related `0x1037C` candidate is a 4×1 UWORD vector of `20,20,20,20`. The Stage-3 `mTVTCNK` bracket does not match the donor's UBYTE VTC-knock-retard declaration in storage width/geometry. This is not a target-proven VTC-knock map.

These addresses were called calibration candidates by the reader/address inventory, but their existence or reader use is not proof of physical tunability. Their constant payloads and absence of a demonstrated cam-angle domain prevent VVT promotion.

## 4. VVT-looking donor matches that the target cell patterns do not support

### 0x0F536 — “mTVTBASE”

Target bytes at `0x0F536`:

`FF 37 2C 20 0C 0C 0C 0C`

Target-side `WO90185` trace:

- Caller `sub_973EC`, call PC `0x97436`, helper `sub_22DF8`.
- A guarded path chooses base `0x0F52E` or `0x0F536`, using the comparison between a RAM byte and ROM byte `0x8F08`.
- Query is formed from `U8[FFFF2150+0xA90] << 1`, clamped to UWORD `0x00FF`.
- Result is stored at `FFFF2150+0xAA5 = FFFF2BF5`; no other static reader of that cell was identified in the bounded report.

Crucially, the two candidate 8-byte bases `0x0F52E` and `0x0F536` carry identical bytes. The pointer-selection branch therefore does not select two different numerical curves in this stock ROM. The 16-byte overlapping windows in `WO90185` must not be mistaken for two independent tunable surfaces.

The donor candidate group includes `mTVTBASE`, `mTVTBASEL`, `mTVTCTRM`; another donor description in the corpus expands `mTVTBASE` as a “Neutral position DUTY ratio computed table”, and the M4R weak lead points to an unrelated knock/MAF activation characteristic. The label is ambiguous and not proof of variable valve timing.

**Disposition:** retain as a raw/internal state-dependent lookup; no VVT promotion.

### 0x0F48E / 0x0F4C2

- `0x0F48E`: `72,80,87,96,103,107,113,131`. Smooth rise, but the M4R candidate `Ctp_sta_off_ofs` was quarantined; broad donor brackets include unrelated neutral-duty, intake-temperature and idle-gain labels. No target cam-phase binding is established.
- `0x0F4C2`: `80,80,80,80,80,80,108,92`. A target `sub_22EFC` call exists at `0x46538`, with axis `0x0F49E` and query `UBYTE[FFFF859C+8]`; result is staged to `FFFF16F6`. The function of that query/result remains unresolved. The V8 record is 8 points, while the earlier WO90184 extract reports a 16-byte window; preserve that extent discrepancy. Donor candidate brackets are mixed rather than VVT-specific.

Neither shape supplies a distinctive cam-angle or setpoint signature.

## 5. A weak VVT A2L hit on airflow/flow tables is not a target VVT match

The M4R candidate `Ctp_diag_in_vvtc_angl_sp_cyc` (function `AsAerVvt_Routmng`, score 13, T5 weak/unresolved) was attached by the crosswalk to several 32-point UWORD target vectors. Those same target vectors have stronger structural/family correspondence to the airflow/throttle-flow cohort:

- `0x10EEA ↔ 0x1100A`, mirrored at `0x12BDE ↔ 0x12CBE`: low-flow QH0 / `mTTGADNV` and `mTTQH0ST` family.
- `0x10F2A ↔ 0x1104A`, mirrored at `0x12B9E ↔ 0x12C7E`: high-flow QH0 / `mTTGADNVH` and `mTTQH0STH` family.
- `0x0F712 ↔ 0x10F8A`, mirrored at `0x128FE ↔ 0x12D58`: reciprocal TVO/airflow conversion family.

Their vector lengths, reciprocal/mirror topology, values and stronger donor-family correspondence support airflow/flow conversion rather than intake cam-angle setpoint semantics. The single weak VVT-labelled A2L bracket must not override the stronger family evidence.

The complete candidate-by-candidate disposition is machine-readable in `EVIDENCE/EL19A_VVT_CANDIDATE_VALUE_PATTERN_TRIAGE_2026-12-22.tsv`.

## 6. M4R VVT optimal-advance maps: useful functional reference, not EL19A address proof

The M4R-712 and M4R-746 A2Ls directly declare three VVT-conditioned optimal-advance maps, each 20×16 UBYTE:

- `Cmp_eal_n_vvtc_off_otl_iga`: optimal advance at the VVT minimum reference angle.
- `Cmp_eal_n_vvtc_on_otl_iga`: optimal advance at the VVT maximum reference angle.
- `Cmp_eal_n_vvtc_otl_iga`: optimal advance for warm-engine valve timing.

Their axes are engine speed `Ctb_n` (400–6400 RPM) and engine-air-load `Ctb_eal`; M4R-712 and M4R-746 have different air-load domains. Their A2L conversion expresses the map values in crank-angle degrees. The M4R-712 maps have 77, 82 and 75 distinct values respectively; M4R-746 has 76, 79 and 76 distinct values. These are genuinely varying source-side VVT-conditioned ignition surfaces.

This establishes what a same-engine-family VVT-dependent ignition calibration can look like. It does **not** establish that any EL19A 16×16 map is one of these surfaces. The EL19A 0x09B2E/0x09C2E/0x09DAE family shares a speed/load-style axis domain, but the target reader's relevant blend input is not shown to be cam angle, and the target's three placements contain only two unique payloads (0x09C2E and 0x09DAE are identical). No one-to-one map assignment to M4R's off/on/warm trio is justified.

## 7. Important target discriminator: the ignition blend input is NTC-derived

The target ignition blend uses `U8[FFFF84BA]` between ROM bounds `0x8F0A=110` and `0x8F09=120`. Earlier summaries treated the physical identity of this byte as unknown. That boundary has since been materially narrowed by the closed target trace `WO90248`:

`ADC channel 0x1B (AN27) → raw sample → shift/curve 0x0F406 → filter/hold/failsafe → U8[FFFF84C1] → seven-byte snapshot copy → U8[FFFF84BA]`.

The separate `FFFF84B8` sibling is the normalized/rescaled value written at `FFFF84BF`; it is not the same byte or stage as `FFFF84BA`. The physical sensor wiring remains unresolved (ECT versus IAT), and no direct cam-angle derivation has been demonstrated for this blend input.

Therefore the target's 9B2E-vs-paired-9C2E/9DAE blend is **NTC-conditioned**, not evidence of interpolation by measured VVT angle. Under the project's raw-minus-50 NTC convention, bounds 110 and 120 would correspond to approximately 60°C and 70°C, but do not assign ECT/IAT identity or convert the ignition tables on that basis.

This is the strongest reason not to transfer the M4R VVT-off/on/warm names to the EL19A ignition trio. It remains possible that cam timing affects some other target path; this particular map blend does not establish it.

## 8. Open work and safe next discriminator

`CONTROL/WO90375.md` remains **OPEN** and already owns the next bounded VVT questions:

- identify the input/meaning of the `0x0EEDE` query at `0x0E04A` and the first meaningful consumer of its result;
- trace the TCNT7A/`FFFF1D0A` output path to the strongest supported hardware boundary;
- keep the independent ICR0A-derived capture/delta paths separate;
- test only demonstrated cam/VVT-derived values for a direct connection to the ignition family.

Do not duplicate the completed ignition reader, query, selector or result traces. Do not change the XML based on this candidate review. No work order is closed by this note.

## 9. Source evidence

- `EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.md/.tsv` — current 0x0EEDE VTC-context disposition and explicit mismatches.
- `CONTROL/WO90185.md` / `EVIDENCE/EL19A_WO90185_TRACE_V1.md` — 0x0F536 caller, conditional base selection and result boundary.
- `CONTROL/WO90184.md` — 0x0F4C2 reader/extent discrepancy.
- `CALIBRATIONS/EL19A_M4R_master_tree_coverage.tsv` — current Stage-3 candidate labels and evidence scores.
- `EVIDENCE/EMS3110_M4R_IGNITION_VVT_SCOPED_SUBGRAPH_V1.json` and `EVIDENCE/EMS3110_M4R_OPTIMAL_ADVANCE_RAW_EXTRACT_V1.tsv` — source-specific M4R VVT signal/map declarations and exact raw/physical map data.
- `CONTROL/WO70084.md`, `CONTROL/WO70085.md`, `CONTROL/WO70086.md` — target ignition selector, lookup and result consumers.
- `EVIDENCE/EL19A_WO90248_FFFF84BA_SOURCE_DISCRIMINATION_V1.md` / `CONTROL/WO65056.md` — exact AN27/NTC lineage of `FFFF84BA` and separation from normalized `FFFF84B8`.
- `EVIDENCE/EL19A_IGNITION_MAP_CELL_COMPARISON_2026-12-22.tsv` — direct target cell comparison with verified target payload hashes.

**Disposition:** no VVT name or unit is promoted. Keep `0x0EEDE` as the single unresolved target VTC-context candidate; retain the flat VVT-labelled roots as constant/raw inventory objects; treat the ignition trio as a temperature-conditioned ignition-family path whose physical map-cell units remain unresolved.
