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

## 3. Initial-retard family — five-way shape match, individual mapping open

The A2L lists five four-point UBYTE curves in `KF7-320A.15[4]`:

- `mTTRADV1`
- `mTTRADV2`
- `mTTRADV22` (the description specifically mentions stepping away from idle)
- `mTTRADV3`
- `mTTRADV4`

Target `sub_45AB6` contains five branch-selected four-byte lookup windows at `0x0F312`, `0x0F316`, `0x0F31A`, `0x0F31E`, and `0x0F322`, converging on `FFFF15BD`.

The five-to-five shape and common function grouping are a strong family-level match. The individual branch-to-symbol correspondence has not yet been established. Do not arbitrarily assign the five suffixes to addresses or import donor Z scaling.

**Disposition:** promote the five-object family association as a candidate; leave per-object suffix assignments provisional pending branch condition mapping.

## 4. Existing ignition-trim maps — A2L cross-reference reaffirmed, labels remain frozen

| EL19A address | A2L symbol | A2L role |
|---|---|---|
| `0x09B2E` | `mMADVTRMC` | Low-coolant trim |
| `0x09C2E` | `mMADVTRMH` | High-octane trim |
| `0x09DAE` | `mMADVTRMR` | Regular-fuel trim |

The three A2L maps are 16×16 UBYTE objects in `KF7-320A.9[9]`. This reaffirms the existing target family correspondence. It does not authorize a title rewrite, a donor x−64 conversion, or a change to the frozen target raw-UBYTE treatment. Preserve the current V23 titles and existing selector evidence.

## 5. Next A2L clue and unresolved families

Continue in the donor ignition-chain order with `mPIADVAT` (DUETTE torque-control coefficient curve, `KF7-385.2[18]`). Its donor UBYTE/1⁄256 representation is metadata only; find a target curve with matching caller, query, and output role before assigning it.

Still unresolved:
- `mTADVC1/2`: coolant- and RPM-indexed jar/splashing-noise compensation pair; no unique target assignment established.
- `mTVTCNK`: four-point VTC knock-retard curve; no target assignment established.
- Five `mTTRADV*` curves: family shape match found, individual branch/suffix mapping pending.

## Evidence discipline / release impact

- No XML or XDF definitions were changed by this progress update.
- No donor physical conversion was applied to target cells.
- Existing frozen trim labels and prior V23 decisions remain unchanged.
- The target structures and branch/query evidence above justify continuing the A2L sequence without waiting for complete final-spark/actuator closure.
- Source donor inventory: `CONTROL/WO65312.md`.
- Target disassembly source used for the trace: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (pinned evidence previously retrieved in this investigation).
