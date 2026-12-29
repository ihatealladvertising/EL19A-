# EL19A — UpRev-selected tuning-surface follow-through (2026-12-29)

**Disposition:** RECORD_ONLY functional-label update. The three items below belong to the user-selected UpRev surface sequence and are treated as key tuning surfaces. The goal is to identify their calibration purpose and leverage, not to re-adjudicate whether they are tunable.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Summary

| EL19A address | UpRev donor slot | EL19A stock payload | Proposed label | Confidence boundary |
|---|---|---|---|---|
| `0x09700` | `uprev_scalar_u16_mid` | UWORD `0x2000` (8192) | `[P] Torque-Reserve Correction Engagement Threshold` | High for comparison/selection operation; medium for torque-reserve family context; units and final actuator unassigned |
| `0x09796` | `uprev_scalar_u16_c` | UWORD `0x00AC` (172) | `[P] Fuel-Loop / ADC0 Timer-Offset Correction Parameter` | High for the observed floor and scaling operations; medium for fuel-loop/timer-offset roles; physical units and external ADC source unassigned |
| `0x0F050` | `uprev_scalar_blk_4b` | Four UBYTEs `80 80 80 80` (128 each) | `[P] Per-Channel Fuel-Loop Correction Weight Vector` | High for geometry, channel indexing, selector and Q7 arithmetic; medium for higher-level fuel-loop-derived bound role; physical output/units unassigned |

The UpRev labels establish the source slot identity and matching payload structure only. They do not transfer EM43A function names, units, axes, or scaling into EL19A.

## 1. `0x09700` — torque-reserve correction engagement threshold

**Crosswalk:** EM43A `uprev_scalar_u16_mid` at `0x09692` maps to EL19A `0x09700`. The two-byte exact payload has eight referenced candidates; the selected placement was resolved by surrounding context and has two target `mov.l` reference sites. Treat the placement as structurally supported but less unique than the `0x09796` match.

**Stock value:** big-endian UWORD `0x2000` = 8192.

In `sub_6D4BC`, the code obtains a coefficient from the five-UWORD vector at `0x10BA4`, indexed by `U8[FFFF84B6]` and capped at index 4. It multiplies that coefficient by `U16[FFFF8510]`, shifts the product right by five, then divides by 25. The resulting corrected candidate is compared with `ROM[0x09700]`:

- If the corrected candidate is greater than 8192, the routine selects that corrected value.
- Otherwise, it retains the original `U16[FFFF8510]` value.

This is an **engagement/selection threshold**, not an upper saturation ceiling. The same routine subsequently applies a distinct lower floor of 1280 from `0x09760` to the selected value. Keep those two controls separate.

**Proposed label:** `[P] Torque-Reserve Correction Engagement Threshold`.

The arithmetic role is high confidence. The enclosing Z14 ETC/APS/QH0/pedal/torque context supports a medium-confidence torque-reserve classification, but the exact physical quantity represented by `FFFF8510`, its units, and the final actuator endpoint remain unassigned. Do not label this as a maximum limit or invent an engineering-unit scaling.

**Primary evidence:** [WO65064 — UWORD reader census and gate classification](../CONTROL/WO65064.md); [EL19A master ROM structure and overlay map](EL19A_MASTER_ROM_STRUCTURE_AND_OVERLAY_MAP_2026-12-28.md); [UpRev slot crosswalk](ARCHIVE/2026-12-13/EL19A_EL13A_EM43A_UPREV_SLOT_CROSSWALK_V1.md).

## 2. `0x09796` — shared correction floor / ADC0 timer-offset parameter

**Crosswalk:** EM43A `uprev_scalar_u16_c` at `0x09724` maps uniquely by exact two-byte payload to EL19A `0x09796`; the target has five `mov.l` reference sites.

**Stock value:** big-endian UWORD `0x00AC` = 172.

The target has at least two separately observed uses of this same calibration word:

1. **Per-channel fuel-processing correction path — floor.** In `sub_4765C`, the calculated values are clamped to signed 16-bit bounds and compared with 172. The routine applies `r = max(r, 172)` to two stored intermediate words at `FFFF1054+0x4EC+2*n`, with `n=0,1`. This routine is part of the four-channel fuel/injector processing pass, but these two intermediate values do not have an established physical unit or direct pulsewidth identity.

2. **ADC0-derived timer-offset path — scale coefficient.** In `sub_4D33C`, the routine reads `U16[FFFF1D04]`, combines it with the ROM word at `0x09796` (including a factor of 100 and fixed-point scaling), applies neighbouring bounds, and publishes four UWORD values at `FFFF1990+0x220..0x226`. The `FFFF1D04` source is traced from SH7058 ADDR0 / `FFFFF800` through the snapshot/copy chain. `sub_28794` consumes that ADC0-derived value in a separate ATUII compare/offset branch, so this calibration parameter participates in timer-scheduling influence.

**Proposed label:** `[P] Fuel-Loop / ADC0 Timer-Offset Correction Parameter`.

This is deliberately a shared, functional label rather than an injector dead-time claim. The target-side floor and scaling operations are high confidence; their broader fuel-loop and timer-offset roles are supported by the call paths. ADC0's external sensor/net identity, battery-voltage identity, milliseconds, a specific injector dead-time law, and the physical meaning of the two-element intermediate array are **not proven**. Do not label `0x09796` as injector minimum pulsewidth or assign a physical time unit.

**Primary evidence:** [WO65064](../CONTROL/WO65064.md); [WO90228 V11 — ADC0-derived timer-offset producer](EL19A_WO90228_INJECTOR_OFFSET_PRODUCER_V11.md); [WO90233 fuel/MAF/injector dependency V2](EL19A_WO90233_FUEL_MAF_INJECTOR_DEPENDENCY_V2.md); [UpRev slot crosswalk](ARCHIVE/2026-12-13/EL19A_EL13A_EM43A_UPREV_SLOT_CROSSWALK_V1.md).

## 3. `0x0F050` — per-channel fuel-loop correction weight vector

**Crosswalk:** EM43A `uprev_scalar_blk_4b` at `0x0ECF0` maps contextually to EL19A `0x0F050`. The four-byte payload `80 80 80 80` occurs at 18 exact-payload candidate addresses; surrounding context selected `0x0F050`, which has one target `mov.l` reference. This is a contextual structural match, not a transfer of donor semantics.

The target caller invokes `sub_47988` for zero-based software channel indices `i=0..3`. On the selector-set adjusted path selected by `FFFF1C70`, the routine reads `UBYTE[0x0F050+i]`. The selector-clear path bypasses this vector and uses the shared `U16[FFFF1D6E]` directly.

For the adjusted path:

```
delta_i = U16[FFFF1598] + S16[FFFF1106 + 2*i] - S16[FFFF11CC + 2*i]

if delta_i > 0:
    scaled_i = min(0xFFFF, floor(delta_i * UBYTE[0x0F050+i] / 128))
elif delta_i == 0:
    scaled_i = 0
else:
    scaled_i = 0xFFFF
```

A byte value of 128 is unity weighting for the positive-delta step. This does not make the complete path an identity: the result still passes through the separate ROM-parameterized `sub_543CC` floor/raise transform before it becomes the channel's `FFFF1D24+2*i` candidate. The four candidate words are later reduced to a minimum together with the separate `FFFF1D60` bound.

One of the inputs, `FFFF11CC+2*i`, is written by `sub_4B498` in the per-channel fuel-processing path. This establishes fuel-processing lineage for the correction calculation, but not a direct injector pulsewidth, fuel-mass, timer-count, spark, throttle, or VTC endpoint.

**Proposed label:** `[P] Per-Channel Fuel-Loop Correction Weight Vector`.

Confidence is high for four-byte geometry, four-channel indexing, the `FFFF1C70` selector, Q7 unity scaling, and the arithmetic. Confidence is medium for the higher-level fuel-loop-derived bound/qualification description. The physical meaning and units of the bound and downstream qualification outputs remain open. The earlier Timer-1A hypothesis is withdrawn and must not be revived; no connection to injector Timer-1A, Timer-8 compare values, injector pulse duration or ignition dwell is established.

**Primary evidence:** [0x0F050 additive target trace](EL19A_0E994_INJECTOR_TIMER1A_SCHEDULING_CANDIDATE_V1.md); [UpRev slot crosswalk](ARCHIVE/2026-12-13/EL19A_EL13A_EM43A_UPREV_SLOT_CROSSWALK_V1.md).

## Project disposition

- Keep all three as selected, high-value tuning surfaces for the ongoing item-by-item investigation.
- Retain the proposed labels as provisional functional descriptions; maintain the confidence and unit caveats above.
- Do not import EM43A labels/scalings or infer units from donor slot names.
- No ROM bytes, calibration values, XML, XDF, axes/scalings, or tooling were modified. This update is evidence and project-state documentation only.
- Next selected UpRev slot in the current sequence: EL19A `0x0EDF0`, donor `engine_op_curve_16x1_u8`. Continue one item at a time.


## Additive producer resolution — shared reference for 0x0F050 (2026-12-29)

The producer of `U16[FFFF1598]` is now traced in [the channel-0 reference producer note](EL19A_0F050_CHANNEL0_REFERENCE_PRODUCER_TRACE_2026-12-29.md). `sub_478D4` is called once with channel index zero, so its store at `0x47980` populates `FFFF1598`. The caller then loops `sub_47988` over channels 0–3, and every adjusted-path call reads that same fixed reference before loading its channel-specific terms. Thus the vector's four weights operate against a common channel-0-derived baseline.

This also proves an interaction with `0x09796`: its 172 floor applies to `FFFF1540`, the scale word read by `sub_478D4` when creating `FFFF1598`. The floor can therefore influence the shared baseline used by all four `0x0F050` channel candidates when the unfloored value is below 172. Physical units and the final actuator endpoint remain unresolved.


## Additive upstream-input and branch-polarity resolution — 0x0F050 (2026-12-29)

Published [the shared-reference input and FFFF1C9A producer trace](EL19A_0F050_REFERENCE_INPUT_AND_1C9A_SOURCE_TRACE_2026-12-29.md). `sub_4E144` is the positive writer of `FFFF1C9A`; it computes a bounded value from `FFFF1C9E`, `FFFF1C9C), and `FFFF1054+0x4F4), with `FFFF99F0`, `FFFF99F2`, `FFFF1D81), `FFFF1C76), `FFFF1C70), ROM `0x83DC), and ROM `0x8D3A) gates/corrections. The value may be the `0xFFFF` sentinel when `FFFF1C70==0x0F); otherwise it is the computed UWORD. It selects the `sub_478D4` preliminary reference branch only when it is strictly greater than `0x4000).

The new trace also corrects two reversed `TST #2` / `BT` descriptions: `ROM[0x8A87].bit1 CLEAR` selects the `-0x6400) channel-0 equation, and `ROM[0x87B3].bit1 CLEAR` selects `FFFFA378+0xF40` as the `FFFF1C9C` source. The earlier 0x0F050 producer note and WO90233 V2 evidence were corrected at source. `FFFF1C6C`, `FFFF1C82`, `FFFF1C8E), and `FFFF2236) are confirmed operands but their producer/physical domains remain open. Provisional `0x0F050) label and all ROM/XML/XDF/calibration data remain unchanged. RECORD_ONLY.


## Selected UpRev map review — 0x0D8D6 (2026-12-29)

**User-confirmed label:**

`[KEY UPREV MAP] mTENGMAP — Engine Torque Map (16×16 UWORD) (0x0D8D6)`

**Target-side structure and behavior:** In stock `VERSA f501.bin`, `0x0D8D6` is a 16×16 UWORD big-endian implicit-grid surface (512 bytes), with no ROM axis pointers. The target helper `sub_22AFC`, called from `sub_5C220`, interpolates the surface using internally constructed query coordinates. The stored result is centred by subtracting `0x8000` and written to `FFFF154A`; observed raw cell values span 32182–34434 (centred range −586…+1666).

The result enters the stateful correction chain: `sub_5C2A4` combines it with state/other calibration into `FFFF154C`; `sub_6CBC2` caps that intermediate at `0x32` and combines it with `FFFF1256`; `sub_6CC22` updates `FFFFA71C` within `0x8000…0x9999`; and `sub_6CC8C` uses `FFFFA71C` as a Q15-like gain (approximately 1.0–1.2) on an internal difference, producing `FFFF1648`.

**Functional conclusion:** Strong target-side evidence supports an engine-operating/torque-correction surface feeding a stateful gain path. The literal engineering meaning of the table output (including whether it is a direct torque value in Nm), the physical units/domains of the implicit query coordinates, and the complete downstream actuator interpretation remain unresolved. Do not assign torque units or donor axes/scaling to the target without further proof.

**Nissan-family symbol cross-reference:** `mTENGMAP` is present in the V4Y713 Juke/M4R SH7058-family A2L material and is reported as a fixed 16-point RPM curve in the donor reconciliation. This is useful Nissan-family naming corroboration, not a direct EL19A symbol/address pairing; its donor axis and dimensionality must not be copied onto this target 16×16 surface. A separate V6 donor symbol `mTENGMAPH` is a related family clue only. The historical target/A2L crosswalk also records `mTENGMAP` as the A2L consensus lead for `0x0D8D6`, while `mAJRMPMAP` is a weaker V6 lead with incompatible 8×8 geometry.

**Disposition:** The user has selected and confirmed the exact label above. Treat it as the working XML title for this target surface. The review is RECORD_ONLY: no ROM bytes, calibration values, XML, XDF, axes/scalings, or tooling were modified. The nested `0x0DAB6` bytes are part of the final 32 bytes of the `0x0D8D6` object, not a separate calibration object.

**Supporting repository evidence:** [V4Y713 Juke/M4R A2L donor reconciliation](V4Y713_JUKE_M4R_FIVE_A2L_DONOR_RECONCILIATION_V1.md); [historical target/A2L crosswalk](ARCHIVE/2026-12-13/WO65324_2026-11-27_audit_tsv.tsv); [V6 A2L table crosswalk](WO70027_TABLE_MAP.tsv).

**Sequence checkpoint:** `0x0D8D6` is now reviewed in the selected UpRev map sequence. The next item is `0x0A552` — `fuel_comp_map_16x16_u8` — previously identified by the user as Main Fuel Trim. Continue with target-first validation and the established UpRev documentation → A2L → Nissan XDF/XML → Nissan patent comparison order.


## Selected UpRev map review — 0x0A552 (2026-12-29)

**Assessment:** STRONG / target function substantially established. The user's view that this entry looks solid is supported. This is the selected UpRev `fuel_comp_map_16x16_u8` surface and is a high-confidence Fuel Compensation Main family match. The exact working title proposed for a future XML title update is:

`[KEY UPREV MAP] mMKTR_RSA? — Fuel Compensation Main / TP Correction (16×16 UBYTE) (0x0A552)`

The trailing question mark is intentional: `mMKTR_RSA` is a Nissan SH7058-family donor symbol, not a direct EL19A symbol/address pairing. Keep the target function label strong while keeping the donor symbol qualifier provisional.

### Target geometry, scaling and queries

- Target object: `0x0A552`, 16×16 UBYTE, 256-byte payload, big-endian byte cells.
- X vector: `0x0E339`; queried with raw state byte `U8[FFFF857A]`. The vector and query remain raw. `FFFF857A` is generated by target code through a bounded, branch-selected lookup using `0x10A84` / `0x10AA4`; its physical domain is not proven to be QH0, BFS/load, throttle, airflow or volumetric-flow ratio.
- Y vector: `0x0E291`; the reader's breakpoint comparison uses a ×4 query-coordinate transform. The Y query is `U16[FFFF85DA]`; target OBD Mode 01 PID 0x0C encoding independently establishes `FFFF85DA = 12.5 RPM/LSB`, so the vector's displayed `raw × 50 RPM` treatment is supported. Keep the helper's ×4 as reader arithmetic, not a separate physical unit.
- Cell storage remains UBYTE. Current target cells span 112–138. Existing V23 presentation `raw × 0.78125%` is exactly equivalent to the XDF donor equation `raw / 128 × 100`: 112 = 87.5%, 128 = 100%, 138 = 107.8125%. Raw 128 is the target-neutral multiplier.

### Target-side function — primary caller

The decisive target evidence is the first caller in `sub_28C36`:

1. `0x10FEA` is queried from the AN27-derived temperature input; its interpolated UWORD is staged at `FFFF1848` (W).
2. The 16×16 `0x0A552` result is fetched in the same caller using `FFFF857A` and `FFFF85DA` (M, an unsigned byte).
3. Target fixed-point arithmetic computes `N = floor(W × M / 512)`, stores N to `FFFF84AC`, and stores `min(4 × N, 0xFFFF)` to `FFFF8496`.
4. At M = 128, the corrected TP-like word returns W apart from the documented low-bit truncation. The 0x0A552 surface is therefore a **target-confirmed multiplicative correction of the initial TP-like base**, not the base schedule itself.

The periodic `sub_20DCE` update rolls `FFFF8496` into `FFFF8494` (saving the prior word to `FFFF8498`). The normal four-channel calculation can select that TP-like working word (or alternate `FFFF1024`) and combines it with separate runtime operands `FFFF1C9A` and `FFFF1471`; later per-channel shaping enters the ATUII DCNT8A..D timer-scheduling path. Do not equate the map output or `FFFF8496` with final electrical injector on-time. The exact physical MAF-to-TP relationship and global airflow-to-load K remain unproven.

### Separate second caller — do not conflate the branches

The second lookup at `0x37CC6` is not a second proof of the normal injector calculation. Its result proceeds to a separate `0x0A272` lookup and internal state/correction handling (including staging at `FFFF8567`); the associated C2/status path uses `FFFF18DC`, `FFFF84AC`, and the `FFFF85FB.bit7` / `FFFF1E40.bit5` state updates. These are distinct from the direct `0x29188` → `FFFF1848` / `FFFF8496` TP correction path. Retain both caller records, but do not collapse them into one output equation.

**Historical correction:** older WO65147 text called `FFFF18DC` a one-writer cell. Later WO65305 records the separate second-caller store at `0x37CDA`; the old one-writer count is superseded. Also, WO90261 / the TP working-word consumer check establishes that the full-UWORD `FFFF8496` comparisons in the second-caller region compare a stored history/baseline and are not themselves proof that the second `0x0A552` result participates in the `FFFF8496` calculation.

### Donor and documentation comparison

- **UpRev Nissan Tuning Guide Rev2, Rev 8 (Feb 2022), p.10:** Fuel Compensation Main is the primary map; guide axes are Volumetric Flow Ratio × RPM. It describes 100 as the measured plenum air used by the cylinder for that fill, with values above/below 100 adding/removing injector PW. This supports the selected family and neutral-at-100 convention; it does not make EL19A's raw `FFFF857A` query a proven volumetric-flow ratio.
- **Nissan SH7058 definition-library cross-reference:** `mMKTR_RSA` is listed as a 16×16 UBYTE Fuel Compensation Map, output `raw × 0.78125%`, with a QH0-like X axis and RPM ×50 Y. This supports the candidate symbol and geometry only. It is not direct target proof and its X-axis conversion is not transferred.
- **VQ40 / 19BE2A XDF:** `0xA2D1` is explicitly “Fuel compensation - main”, 16×16 UBYTE, with `X/128*100` output scaling and RPM ×50 Y. The pinned XDF bridge maps `0xA2D1 → 0x0A552` at offset +0x281 and confirms exact display-scaling equivalence. Its X axis is donor “throttle load %” and its functional note describes correcting calculated load before a load filter; that donor X/function detail is not imported into EL19A. The paired XDF donor binary is unavailable in the repo, so no raw payload-to-payload match is claimed.
- **CF48D XML:** it independently contains a 16×16 “Fuel Compensation Map” family member (donor address `0x9471`) with separate X/Y vectors. This is a family-name/geometry cross-reference only; no CF48D binary payload is present for target value equivalence.
- **M4R master symbol tree:** the current M4R inventory does not provide a direct `mMKTR_RSA` / same-name 16×16 main compensation symbol match. Its nearby richness, wall-wetting and K-offset maps are different objects and are not substituted as the EL19A name.
- **Nissan patent US4313412A:** the historical Nissan fuel-control architecture describes a basic theoretical pulse width from airflow per engine revolution (Q/N × K) and additional correction factors, including a high-load correction factor dependent on engine speed and theoretical pulse width. This is useful architecture context for separating a correction surface from global K; it does not identify the EL19A address or prove an identical algorithm.

### Naming and confidence boundary

**Working functional label:** `Fuel Compensation Main / TP Correction Map` — high confidence for the target's primary caller and direct TP-like multiplicative effect.

**Donor symbol:** `mMKTR_RSA?` — useful Nissan-family symbol lead, not a target-proven exact symbol identity.

**Keep unchanged:** UBYTE storage; `Data_Pct_x0p78125`; Y RPM ×50 presentation; X raw vector/query; raw 128 neutral.

**Do not assert:** X = QH0, BFS, air mass, load, throttle angle or UpRev Volumetric Flow Ratio; map = global MAF K; map = target AFR/lambda table; `FFFF8496` = final injector on-time. The map's direct target effect is a correction of the TP-like initial base, while the conventional physical MAF transfer and global airflow-to-load K remain not located.

**Disposition:** review complete; RECORD_ONLY addition. No ROM bytes, calibration values, XML, XDF, axes/scalings or tool behavior were modified. The next selected UpRev item in the active sequence is `0x097F4` (`_scalar_u16_a`).


## 15-item UpRev review register and checkpoint — 2026-12-29

The ordered 15-item selected UpRev review is now tracked in [WO90389](../CONTROL/WO90389.md). This register distinguishes completed target work from carry-forward evidence, pending reconciliation and the item explicitly skipped by the user.

| # | UpRev slot | EL19A address | Current disposition |
|---:|---|---:|---|
| 1 | _scalar_blk_16b | 0x095D6 | Reviewed — hard rev-limiter entry/recovery parameter block; normal-mode values map to 6,550/6,250 RPM at 12.5 RPM/LSB, with alternate-mode sentinel branch. |
| 2 | _scalar_blk_14b | 0x09746 | Reviewed — seven-UWORD QH0 / operating-torque correction parameter block; I-like/P-like arithmetic and qualification/reseed roles, units unresolved. |
| 3 | engine_op_curve_64x1_u16 | 0x0FEE0 | Reviewed — ADC4-conditioned operating-model curve; software route toward FFFF183C / sub_37424 established; physical MAF identity and voltage/g/s scaling not proven. |
| 4 | op_corr_map_8x8_u8 | 0x0AB22 | Reviewed — RPM × load hysteretic rich-operation/fuel-correction contour; not a continuous AFR/lambda target. |
| 5 | throttle_map_16x16_u16_a | 0x0CD56 | Reviewed — QH0/throttle-torque surface; physical axes/units unresolved. |
| 6 | throttle_map_16x16_u16_b | 0x11FC4 | Reviewed — byte-identical companion payload with separate axes and caller path; physical query units unresolved. |
| 7 | engine_op_map_16x16_u16 | 0x0D8D6 | Reviewed — user-confirmed working label mTENGMAP — Engine Torque Map; no literal Nm scale assigned. |
| 8 | fuel_comp_map_16x16_u8 | 0x0A552 | Reviewed — Fuel Compensation Main / TP correction; raw 128 neutral; X coordinate remains raw; Y RPM ×50 supported. |
| 9 | _scalar_u16_a | 0x097F4 | **Next active item.** Validate the target denominator/normalization path; existing lead uses stock 30914 in the FFFF8496 → FFFF84A4 calculated-load equation. |
| 10 | _scalar_u16_b | 0x094EE | Existing target evidence — Q15-like coefficient 27891/32768 in the ADC4-conditioned operating-model branch; conventional MAF K/fuel-flow identity not proven. |
| 11 | _scalar_u16_mid | 0x09700 | Existing target evidence — 8192 correction engagement/branch-selection threshold; not a speed limiter. |
| 12 | _scalar_u16_c | 0x09796 | Existing target evidence — shared 172 floor / ADC0 timer-offset scale parameter; not proven injector dead time or milliseconds. |
| 13 | _scalar_blk_4b | 0x0F050 | **Skipped at user direction.** Existing four-channel Q7 correction-weight trace remains available; do not reopen in this sequence. |
| 14 | engine_op_curve_16x1_u8 | 0x0EDF0 | Pending selected-sequence reconciliation; prior target evidence points to an ECT-indexed idle-speed target curve. |
| 15 | engine_op_map_8x8_u16 | 0x0D856 | Pending selected-sequence reconciliation; structure/axes were previously validated, all stock cells are 0x8000, and the actual non-neutral physical effect remains unproven. |

**Checkpoint:** items 1–8 reviewed; 10–12 have existing target evidence to carry forward; 13 skipped; 14–15 pending reconciliation. The next active investigation is 0x097F4. The evidence is additive and record-only: no ROM bytes, calibration values, XML/XDF definitions, axes/scalings, or tooling were changed. The new work order does not alter the worker FIFOs in CONTROL/active_work_orders.md.
