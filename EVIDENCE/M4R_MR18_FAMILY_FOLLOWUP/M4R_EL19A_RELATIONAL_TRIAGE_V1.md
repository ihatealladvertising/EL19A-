# EL19A / M4R relational triage — v1

**Date:** 2026-12-04  
**Disposition:** Research-only. M4R rows remain cross-architecture MR20DE-family donor evidence. No EL19A calibration XML, target semantic, axis, unit or conversion field was changed.

## Source scope and reproducibility

- Target ROM: `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, FID `8CMCKRN5`.
- M4R relational export: `m4r_relational_a2l_v1.jsonl.gz`, SHA-256 `4f3c0c6825b606039f38a665d22ad3208d7c1cd7379e3c29065c0b59c8c5f85e`.
- Existing M4R→EL19A value/geometry join: `m4r_el19a_target_join_v1.tsv.gz`, SHA-256 `df955d9669190c4fc292968d237cd5ac55f3052cc1c5705e5570f775476b9073`.
- Axis crosswalk: `el19a_m4r_axis_crosswalk_v1.tsv.gz`, SHA-256 `1a1b65873bef28862ec66c600e986e1e9bc839fa099cecdc47f8f7377f32e421`.
- EL19A scalar inventory: `scalar_candidate_reconciliation_v1.tsv`, Git blob SHA-1 `e3b71b94e52240df579ad8b3c455744a6c8ff1d4`.
- RAM byte/bit cross-reference: `WO65118_ram_byte_bit_xref.tsv`, Git blob SHA-1 `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`.

## 1. Curve/table relational triage

The existing relational join contains **11,207 donor comparison rows across 280 EL19A target addresses**. A source-scoped comparison was added between each donor characteristic's own `AXIS_PTS_REF` and the specific target axis address, using the axis crosswalk. This is separate from the characteristic value-shape comparison.

- **44 strong value-shape rows across 14 target addresses:** 1 `NORMALIZED_16_BIN_EXACT`, 43 `PEARSON_GE_0_990`.
- For those 44 rows, the donor characteristic's own axis relation classified as 25 `NO_USEFUL_AXIS_MATCH`, 13 `NO_AXIS_LINK_OR_NO_CROSSWALK_ROW`, and 6 `WEAK_AXIS_SIMILARITY`. None produced an exact compatible raw-axis match or a high axis-shape-only match for that same characteristic's declared axis.
- 32 of the 44 donor declarations are concordant between M4R-746 and M4R-712 under a comparison of kind, point count, width, units, conversion coefficients, axis declarations and function memberships; 12 are single-source declarations. The two M4R versions are related observations, not independent confirmations.

These results demote value-shape-only matches as semantic transfer candidates. Strong curve value resemblance does not imply that the target is indexed over the same domain.

### 0x110DA remains the first case

EL19A `0x110DA` is an 8-point UWORD big-endian curve with target axis `0x0FC40`, whose raw values are `[50, 55, 60, 65, 70, 75, 80, 90]`.

Its strong M4R value candidate is `Ctp_sta_off_ofs` (normalized 16-bin exact from M4R-746 and high Pearson from M4R-712). That donor curve declares axis `Ctb_sta_tco` / input `Vxx_tco` (coolant temperature) and value unit RPM. The target axis crosswalk does **not** support that coolant-axis relationship: the strongest independent shape leads for target axis `0x0FC40` are M4R speed-difference axes (`Ctb_is_n_d_dif`, `Ctb_is_n_dif`, `Ctb_is_n_i_dif`, `Ctb_is_n_p_dif`), scored as high shape-only rather than axis equality.

The target reader takes UBYTE `FFFF84BE`, zero-extends it into UWORD `R6`, and searches/interpolates `0x110DA`. Its upstream writer and physical domain remain unresolved. **Do not transfer M4R coolant-temperature, Celsius or RPM semantics.**

Other strong value-shape leads should be approached with the same rule: test the *declared donor axis for that characteristic* against the target axis and query provenance, not merely the best unrelated axis in the donor corpus.

## 2. Separate one-element scalar probe

The 291 canonical target-register candidate records are all multi-element arrays/tables, so they cannot serve as the denominator for scalar-to-scalar matching. A distinct EL19A scalar inventory exists in `scalar_candidate_reconciliation_v1.tsv`.

This probe used **48 typed, in-bounds one-element EL19A candidates** carrying `CALIBRATION_CANDIDATE` (including two records whose classification also retains `UNRESOLVED`). Widths were limited to UBYTE/uint8 and UWORD/uint16. They were compared against **10,349** M4R `CHARACTERISTIC VALUE` declarations with a single decoded raw value and UBYTE/UWORD storage (4,775 UBYTE and 5,574 UWORD donor values).

**39 of 48 target candidates share a same-width numeric value with at least one donor scalar** (29/29 UBYTE; 10/19 UWORD). This is only a numeric-value coincidence: M4R calibration storage is little-endian while EL19A is big-endian, so this is not byte-for-byte payload equality. It also ignores semantic units, function role and calibration strategy. The hit counts are collision-heavy: 17 candidates have 1–19 donor rows, 10 have 20–99, 12 have 100 or more, and 9 have no numeric match. Zero and one are particularly uninformative.

### Scalar coincidences worth a bounded target-side review

| EL19A scalar | Target width/value | Donor numeric coincidences | M4R declaration(s) | Target-side reader context | Disposition |
|---|---:|---:|---|---|---|
| `0x14ED4` / SC-2680 | UWORD / 25,600 | 3 rows, 2 names | `Cxx_max_n_tco_toil_dft` in both versions (donor formula `x*4` only); plus M4R-712 `Cxx_max_n_gear_dft` (donor formula `x*4` only) | At `0x056438`, selected when a byte argument is `0xFF`; forms the first word of a two-UWORD fallback/output pair returned by `sub_562D4` | Low-count raw numeric coincidence; target output domain and units remain unresolved |
| `0x14EF4` / SC-2684 | UWORD / 25,000 | 3 rows, 2 names | `Cxx_l_v_lamb_thd` in both versions (donor unit mV, `x*1` only); plus M4R-746 `Cxx_h_thd_tra_acel_ok` | At `0x057BEA`, used as the first upper clamp bound in a paired two-channel calculation; paired lower bound at `0x14EF8` | Low-count raw numeric coincidence; target calculation domain and units remain unresolved |
| `0x0DFF0` / SC-2427 | UBYTE / 101 | 1 row, 1 name | M4R-746 `Cxx_alco_ad_n_prs_fil` (x0.002−1; function `CbSpvCms_Fasalco`) | Reads at `0x02AB72` and `0x0B416C`; prior scalar inventory records stack/RAM passage | Single donor numeric coincidence, only one M4R version; weak lead |

The exact conversion formulas above describe the donor declaration only. They are not EL19A conversion candidates unless target-side consumers independently establish the same relationship. The many remaining scalar coincidences are multi-name raw-value collisions or common constants and are not promoted.

## 3. FFFF84BE writer boundary — new RAM-structure context

The query byte is field `+3` of the seven-byte structure rooted at `FFFF84BB`. The existing global byte/bit xref contains eight direct read rows for `FFFF84BE` and no direct write row:

`0x290AC`, `0x295B6`, `0x38FBA`, `0x7C1C4`, `0x90FC8`, `0x910C6`, `0x911C6`, `0x91350`.

This is not a complete negative writer proof. WO65118 explicitly omits computed pointers and block-copy loops from its resolved rows, and straight-line provenance can miss prior-block bases. The already traced reader PC `0x091110` is itself not represented in that global index.

WO65056 does establish sensor-processing provenance for *other* members of the same structure:
- `FFFF84BB+0` / `FFFF84BC` are written from the AN31 channel 0x1F path.
- `FFFF84BB+6` / `FFFF84C1` is produced by the AN27 channel 0x1B path through NTC curve `0xF406`, filtering and slew logic.
- `FFFF84BB+4` / `FFFF84BF` is a clamped/rescaled byte derived from the +6 NTC result.
- Bulk copies move `FFFF84BB..FFFF84C1` to `FFFF84B4..FFFF84BA` and `FFFF84C2..FFFF84C8`.

WO65056 does **not** identify the producer of offset +3 (`FFFF84BE`). This places the query byte in a sensor-related record, but it does not prove that the field itself is coolant temperature or voltage.

WO65263 also records a reader at `0x38FB4` (`sub_38F62`) that compares `U8[FFFFA370]` with `U8[FFFF84BB+3]` before a subtract/clamp path. The nearby `FFFFA370` writer at `0x38D14` (`sub_38CEC`) copies `U8[FFFF99A5]` under gates; a second distant writer is at `0xA55FC` (`sub_A5090`). This is a comparison use, not a semantic label for +3.

**Current conclusion:** the immediate query source for `0x110DA` is proven as `U8[FFFF84BE]`; its upstream writer, sensor origin, scaling and physical domain remain open. Do not infer coolant temperature merely from neighbouring NTC fields, and do not revive the older voltage hypothesis without tracing the +3 writer.

## 4. Next bounded work

1. Continue the bounded `FFFF84BB+3` writer search by resolving the copied descriptor pointer at `FFFFB6F0`; the known mirror copies are outward from the source record, and no direct +3 write is confirmed. See `EL19A_FFFF84BE_WRITER_TRACE_V1.md`.
2. Continue the scalar chains downstream of the proven target roles: trace the caller/consumer of the `sub_562D4` fallback output pair and the first independent readers of `FFFF8B70/FFFF8B72` produced by the `sub_56AAA` clamp path. See `EL19A_SCALAR_CONSUMER_TRACE_V1.md`.
3. Expand relational candidate ranking with per-characteristic own-axis, conversion and FUNCTION evidence. Keep same-width numerical coincidence, exact bytes, same symbol, matching conversion and matching function as separate evidence fields.

**Protected boundary:** no EL19A XML, ROM, parser, donor A2L, target register or semantic record was modified by this triage.


## 2026-12-04 focused target-side trace addendum

The follow-up instruction traces are published separately:
- `EL19A_FFFF84BE_WRITER_TRACE_V1.md` / corresponding JSON and TSV: direct sibling-field writes at offsets +1, +2 and +6 are identified; `sub_2245C` copies the source record outward; no +3 writer is confirmed. ROM descriptor pointer `FFFF84BB` at `0x16DA4` is copied into RAM slot `FFFFB6F0`, whose consumer remains unresolved. The `0x110DA / 0x0FC40` query path is confirmed.
- `EL19A_SCALAR_CONSUMER_TRACE_V1.md` / corresponding JSON and TSV: `0x14ED4` is the first word of a conditional two-word fallback/output pair in `sub_562D4`; `0x14EF4` is the first upper clamp bound in a paired two-channel calculation, paired with `0x14EF8`. Both target physical domains remain unknown.

**Arithmetic erratum:** the earlier draft expression `25,600 × 4 = 6,400 rpm` was incorrect. No target-side multiplication by the donor formula is implied. The donor formula is retained only as a source-scoped A2L declaration; it is not applied to the EL19A raw value.
