# EL19A Whole-XML Vector Relationship Pass — 2026-12-22

**Disposition:** RECORD_ONLY  
**Inspection baseline:** `main` at `5b98433ab7233e30ed3a539bb727e7809fcb7925`  
**Target ROM:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N big-endian, 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**XML inspected:** `out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml`  
**XML inspection scope:** all table nodes in the fetched V23 XML. No repository files were modified during the inspection itself. This note records the results; it does not alter the XML.

## 1. Executive finding

The V23 XML contains three related reciprocal 32-point UWORD vector families. The relationships are discoverable from ROM payload identity, target-side lookup traces, and donor A2L crosswalks; they are not dependent on the A2L already naming every target object.

The two QH0 families have strong cross-ROM conservation and target-side corroboration. A third TVO conversion family is also strongly supported structurally and by donor A2L semantics, but its target-side physical scaling is not established.

The current XML contains duplicate-address views with contradictory semantic/scaling assignments. Those inconsistencies should be reconciled before treating the XML as a coherent tuneable definition set.

## 2. Reciprocal vector families

All vectors below are 32-point UWORD vectors in the target ROM. The mirror relationships listed are exact payload equality in `VERSA f501.bin`.

| Family | Primary pair | Exact mirror pair | Working semantic interpretation |
|---|---|---|---|
| Low-flow QH0 | `0x10EEA` ↔ `0x1100A` | `0x12BDE` ↔ `0x12CBE` | `mTTGADNV` / `mTTQH0ST` family |
| High-flow QH0 | `0x10F2A` ↔ `0x1104A` | `0x12B9E` ↔ `0x12C7E` | `mTTGADNVH` / `mTTQH0STH` family |
| TVO conversion | `0x0F712` ↔ `0x10F8A` | `0x128FE` ↔ `0x12D58` | `mATGTVO` / `mTTGTVO` candidate family |

Exact mirror equalities:

- `0x10EEA == 0x12BDE`
- `0x1100A == 0x12CBE`
- `0x10F2A == 0x12B9E`
- `0x1104A == 0x12C7E`
- `0x0F712 == 0x128FE`
- `0x10F8A == 0x12D58`

### Cross-ROM coverage observed

The scanner export used for this pass contained the target plus these seven other ROM records:

- EL13A
- 8W83B
- EE310
- CF48D
- 3DD9A
- Qashqai
- EM62B

The two QH0 paired-vector signatures had exact paired matches across all seven other ROMs represented in that export.

The existing MR corpus anchor-atlas evidence also reports wider MR20 cohort matches. Exclude 3HN8A from MR20 interpretation: it is HR12DE, not MR20. The atlas cohort count must therefore not be repeated as an eligible-MR20 count without that exclusion.

For the TVO pair, the existing cross-modal atlas reports exact matches across the MR20 cohort, but this pass did not independently re-extract every MR20 binary from scratch. Treat that wider coverage as atlas-reported corroboration, not a new independent raw-binary census.

## 3. A2L relationships

The donor A2L material associates the QH0 vectors with these symbols:

- Low-flow: `mTTGADNV` and `mTTQH0ST`.
- High-flow: `mTTGADNVH` and `mTTQH0STH`.

These associations are supported by the donor A2L's characteristic/axis references and function memberships. The relationships include QH0 calculation, target throttle-opening calculation, torque-control and air-rate-learning contexts.

The donor A2L also maps the `0x10F8A` / `0x12D58` curve payload to `mTTGTVO`, described as an opening-area-to-target-throttle-opening conversion curve, with `mATGTVO` as its axis reference. This supports an opening-area interpretation for the paired vector, but does not uniquely prove the target-side physical scaling of `0x0F712` / `0x128FE`.

Donor conversion declarations observed:

| Donor symbol | Donor declaration | Target disposition |
|---|---|---|
| `mTTQH0ST`, `mTTQH0STH` | Percent conversion candidates | Candidate only; do not promote without target-side scale validation |
| `mTTGADNV`, `mTTGADNVH` | `cm²/rp` conversion candidates | Candidate only; do not promote without target-side scale validation |
| `mTTGTVO` | `0.0275 deg/count` candidate | Do not transfer as target scaling |
| `mATGTVO` | `0.0008 cm²/count` candidate | Plausible semantic axis; target scale unresolved |

**Conversion caveat:** WO70102 records a parser-versus-ASAM RAT_FUNC disagreement for donor `COMP_0130`: parser form `x*0.0275` versus ASAM normal form `x*(400/11)`. The target trace does not execute the donor display multiplication. Do not use this donor conversion as a target-proven multiplier.

## 4. Target-side lookup and arithmetic evidence

The target traces establish reciprocal interpolation use; the vectors must not be permanently classified as “axis” or “data” based on one call site.

Observed target behavior includes:

- `sub_22FAC` calls in the QH0 paths, including callers around `0x68AA8`, `0x68ACA`, `0x68F46`, and `0x68F54`.
- `sub_2319C` use in the `sub_68BB2` path for the mirror QH0 vectors and result staging.
- The upper QH0 path shifts its query right by four.
- Range selection is endpoint-based: comparisons use the final elements of the relevant vectors. It is not a separately identified high/low flag.
- TVO lookup paths include `sub_22FAC` callers around `0x648D8` and `sub_2319C` callers around `0x6810A` and `0x68D58`.
- In the TVO path, `sub_6707E` shifts the `0x10F8A` lookup result right by two before writing `FFFF33EC`.
- `sub_689BA` computes an ADNVPTD intermediate using a shifted Q(TVO) result, a `U8[0x8F67] * 4` divisor, and a lower clamp of `max(FFFF85AC, 0x20)`.

These are target-side operations. They establish useful structural and computational relationships, but do not by themselves establish every vector's physical unit or conversion multiplier.

## 5. Whole-V23 XML audit

The V23 XML contained:

- 763 `<table>` nodes.
- 513 unique storage addresses.
- 49 storage addresses represented by more than one node.
- 10 addresses with conflicting scaling assignments.
- Eight raw-versus-physical conflicts among those addresses.

Eight important raw-versus-physical conflicts affect the three families:

| Address | Conflicting V23 interpretations |
|---|---|
| `0x0F712` | Raw table / temperature-compensation table versus throttle-flow percentage axis |
| `0x10F8A` | Raw table versus `0.025 deg/count` TVO axis |
| `0x128FE` | Raw table versus `0.025 deg/count` TVO axis |
| `0x12D58` | Raw table versus throttle-flow percentage axis |
| `0x12B9E` | Per-revolution vector versus percentage axis |
| `0x12BDE` | Per-revolution vector versus percentage axis |
| `0x12C7E` | Raw mirror table / alternate axis labelled percentage despite paired-vector relationship |
| `0x12CBE` | Raw mirror table / alternate axis labelled percentage despite paired-vector relationship |

The other two scaling-conflict addresses found in the whole XML audit are `0x0FEC0` and `0x109B4`; they are outside the three families in this note and should be reviewed separately.

### Reconciliation implications

1. `0x0F712` and `0x128FE` are byte-identical, so their conflicting percentage-versus-TVO-angle labels cannot both describe the same stored vector.
2. `0x10F8A` and `0x12D58` are byte-identical, but V23 assigns raw, TVO-angle and throttle-flow-percentage interpretations across duplicate views. The donor A2L association favors the `mTTGTVO` curve semantics, not a percentage-curve assignment.
3. `0x12B9E` and `0x12BDE` are the per-revolution-side vectors in their respective high-/low-flow pairs. Their alternate percentage labels are inconsistent with those pair roles.
4. `0x12C7E` and `0x12CBE` must be interpreted in the context of their paired reciprocal lookup paths; a percentage label on an alternate axis node is not justified merely by its use as a query axis.

The XML should preserve raw UWORD representation wherever target physical conversion remains unresolved. Duplicate views must not silently carry incompatible units.

## 6. Ranked semantic hypotheses

### Rank 1 — Low-flow QH0 reciprocal pair

**Classification:** CORROBORATED.

Evidence:
- Exact mirror-vector identity in the target.
- Exact paired matches across all seven other ROMs in the scanner export.
- Donor A2L characteristic/axis references and relevant function memberships.
- Target-side reciprocal interpolation and endpoint-dependent range selection.

Contradictions / limits:
- Donor conversions are not automatically target conversions.
- Physical scale should remain unpromoted until the target arithmetic and runtime producer path establish it independently.

### Rank 2 — High-flow QH0 reciprocal pair

**Classification:** CORROBORATED.

Evidence:
- Exact mirror-vector identity in the target.
- Exact paired matches across all seven other ROMs in the scanner export.
- Donor A2L characteristic/axis references and relevant function memberships.
- Target-side reciprocal interpolation; upper query path includes a right shift by four.

Contradictions / limits:
- Same donor-scaling transfer caveat as low-flow.
- Endpoint-based selection and query transformation must be represented per path, not collapsed into a universal conversion.

### Rank 3 — TVO opening-area-to-target-opening conversion pair

**Classification:** STRONG CANDIDATE / structurally corroborated.

Evidence:
- Exact mirror-vector identity in the target.
- Donor A2L maps the curve payload to `mTTGTVO` and references `mATGTVO`.
- Target-side lookup and downstream shift/clamp/divisor behavior are identified.
- Wider atlas evidence reports exact MR20-cohort matches.

Contradictions / limits:
- The target axis physical conversion is not independently established.
- Donor `COMP_0130` has a parser-versus-ASAM formula disagreement.
- The target path's shift-right-by-two operation is not equivalent to applying the donor A2L's display multiplier.
- Do not promote `0x0F712` / `0x128FE` to TVO angle or opening-area units without resolving the target-side producer and conversion.

## 7. Existing work to reuse

Do not create duplicate tracing tasks for work already recorded in:

- `CONTROL/ARCHIVE/2026-12-13/WO64867.md` — QH0 / `mTTGTVO` vector discrimination.
- `CONTROL/ARCHIVE/2026-12-13/WO64907.md` — QH0 vector and consumer reconciliation.
- `CONTROL/WO70102.md` — donor conversion versus target arithmetic.
- `EVIDENCE/MR_CORPUS_A2L_XML_BIN_ANCHOR_ATLAS_V1.md` — corpus A2L/XML/BIN anchor atlas.
- `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md` — ETC batch-solve evidence.

A separate `CONTROL/WO90376.md` already exists for an unrelated current-main pattern-first reproduction. This note intentionally does not overwrite or repurpose that work order.

## 8. Scope limitations and next action

This was a whole-V23-XML duplicate/scaling audit plus a focused vector-family join against the available scanner exports, donor A2L material, and target-side traces. It was **not** a completed global near-exact/affine search over every byte window of every M4R/MR20 binary, nor a fresh extraction of every donor ROM. The QH0 exact paired matches are established for the seven non-target scanner-export ROMs listed above; broader atlas claims remain attributed to that existing evidence.

No XML changes were made. Recommended next action is a reviewable V23 patch that:
- removes contradictory duplicate semantic/scaling assignments;
- preserves raw UWORD data where target physical scaling is unresolved;
- keeps low-flow and high-flow QH0 relationships distinct;
- records the TVO curve/axis hypothesis without transferring donor multipliers;
- leaves the two unrelated conflicts (`0x0FEC0`, `0x109B4`) for their own evidence review.

**Final disposition:** RECORD_ONLY. This note records a reproducible interpretation baseline; it does not promote any new physical scaling or change the V23 XML.
