# Cross-ROM Calibration Consensus and Definition Promotion Policy

**Status:** USER-DIRECTED — ACTIVE FOR EM43A CONSENSUS ENRICHMENT  
**Effective:** 2026-12-13  
**Related work:** `CONTROL/WO90293.md`  
**Purpose:** Establish a practical, evidence-led standard for identifying and defining calibration objects across related ROMs without making exhaustive target-code tracing a universal prerequisite.

## 1. Core principle

A coherent multi-ROM calibration family can support a high-confidence usable calibration definition. The definition of an object and the complete reconstruction of its runtime implementation are different deliverables.

**Cross-ROM consensus (L4 below) is sufficient for high-confidence definition promotion.** Target-code tracing (L5) is additional corroboration and an adjudication tool, not a universal gate.

The project must not hold a useful definition hostage to exhaustive query-producer, branch, consumer or actuator-endpoint tracing for every candidate.

## 2. Two independent coverage dimensions

Always report these separately:

### Definition coverage
How well the target calibration space is represented:
- target structural identity, extent, geometry and storage;
- verified target axes and raw breakpoint values;
- donor-correlated and cross-ROM-consensus object identities;
- supported names, descriptions, units and conversions;
- unresolved alternatives, exclusions and raw fallbacks.

### Runtime-proof coverage
How much of the target's implementation is directly understood:
- helper/query call evidence;
- query source and producer evidence;
- selector and branch behavior;
- result handling and downstream consumers/endpoints.

High definition coverage with lower runtime-proof coverage is a valid outcome. Never collapse the two into a single pass/fail score.

## 3. Evidence levels

| Level | Name | Minimum evidence | Permitted conclusion |
|---|---|---|---|
| L1 | Structural | Target address, extent, storage, dimensions/geometry and byte integrity verified | Real target object; safe raw representation |
| L2 | Axis-confirmed | Target axis address/extent, count, storage and raw values verified | Target axis vector is established; physical domain may remain unknown |
| L3 | Donor-correlated | Source-paired donor payload or compatible geometry/value evidence, with source relationships retained | Donor correspondence at the stated match tier |
| L4 | Cross-ROM consensus | Multiple independent source-paired ROM/A2L identities converge across identity, geometry, axes, conversions and related structures without material contradiction | High-confidence usable calibration definition; promotion permitted |
| L5 | Target-code corroborated | Target routines, query mechanics, selector/branch behavior or consumers support the interpretation | Stronger target runtime corroboration; use selectively |

An object may be L4 for identity/geometry but only L2 for physical axis meaning, or L4 for a family label but unresolved for a particular operating-mode subtype. Confidence attaches to each claim, not to the object as one indivisible label.

## 4. What counts as L4

L4 is a multi-signal conclusion, not a single-match shortcut. Evaluate:

1. **Source independence and pairing**
   - Each donor A2L must be paired to its own ROM/calibration image where possible.
   - Two A2Ls for one image are two descriptions, not two independent ROM confirmations.
   - Preserve exact source paths, hashes, image identities and calibration-state identities.

2. **Object identity and structure**
   - Recurring symbol/family identity and compatible descriptions/functions.
   - Compatible dimensions, record layout, element width, signedness and storage.
   - Target-verified extent and address-space identity.
   - Exact payload identity where available, or coherent calibration-state differences where not.

3. **Axes**
   - Target axis count, width, extent and raw values verified.
   - Donor AXIS_PTS / AXIS_DESCR / AXIS_PTS_REF relationships retained.
   - Axis placement and vector compatibility are candidate-specific, not merely a coincidental match elsewhere in the ROM.

4. **Conversions and units**
   - COMPU_METHOD / COMPU_TAB formulas, coefficients, units and physical domains are compatible.
   - Conversion promotion requires storage and domain compatibility plus convergent source evidence; same symbol name alone is insufficient.

5. **Family relationships**
   - Related maps/curves, shared axes, function/group membership and neighborhood relationships reinforce a coherent family.
   - SH7058 target structure/address compatibility is checked where applicable.
   - Contradictory target evidence is retained and must be resolved or reflected as an explicit alternative.

Calibration states may legitimately differ in payload values while preserving object identity, geometry and axis relationships. Record differences; do not demand byte identity as the only valid consensus path.

## 5. Donor priority and source separation

Apply the task-specific repository donor-priority policy. For Nissan MR-family work, the current default is both M4R A2Ls, independently evaluated and then compared:

- M4R-712: `RD96C000_INV.A2L` with its pinned paired calibration image.
- M4R-746: `RD9A0200_INV.A2L` with its pinned paired calibration image.

Keep M4R-712 and M4R-746 as distinct source identities and calibration states. Produce per-source results plus explicit union, intersection and disagreement. Never merge declarations or values just because symbol names match.

The V6 A2L is not a general default donor; its explicit exception remains the separately scoped CF48D XML anchoring task. Juke and other donors are secondary corroboration/control sources when relevant and explicitly included. This policy does not override more specific donor restrictions recorded elsewhere in the repository.

Cross-architecture donor evidence can contribute to L4 only when the total evidence is coherent and sufficiently discriminating. Shape/Pearson similarity alone, an unpaired A2L, same-name coincidence, or numeric-address coincidence is never enough.

## 6. Definition promotion and provenance

For L4-supported claims:
- Promote useful names, descriptions, axes, units and conversions into the working definition.
- Mark consensus-derived entries visibly, e.g. `[CROSS-ROM-CONSENSUS]` / `[P]`.
- Preserve raw target bytes and target-verified structure as authoritative.
- Record source hashes, source-pair identity, match basis, per-claim confidence, alternatives and known contradictions.
- Keep donor-only evidence marked `is_target_proof=false`; do not misrepresent it as target-code proof.
- A donor-only provenance flag does not prohibit a supported L4 definition promotion.
- If only part of the semantics is supported, promote only that part. Examples: family name with raw scaling; verified raw axes with unknown physical domains; provisional description with explicit alternatives.
- Keep raw/index fallbacks for claims that do not reach L4.

Use confidence labels (HIGH / MEDIUM / LOW) independently for structure, family identity, axes, conversion and physical/runtime interpretation. Do not let a single low-confidence dimension demote all other established dimensions.

## 7. Selective target-code corroboration

Use L5 tracing where it is likely to change a decision:
- competing donor symbol hypotheses or donor disagreement;
- uncertain geometry, axis placement, signedness or scaling;
- contradiction with target storage/address behavior;
- ambiguous variant/bank/selector behavior;
- consequential ignition, fueling, torque or safety-related claims;
- a small, bounded trace can distinguish materially different interpretations.

Do not trace every L4 candidate through every consumer to an actuator endpoint. Reuse established target architecture/helper knowledge where relevant, while keeping cross-architecture donor facts separate from target proof.

## 8. Exclusions and safeguards

- Missing endpoint tracing alone is not a HOLD reason.
- HOLD only for concrete structural/integrity defects: invalid extent, unresolved storage/geometry, unbounded overlap/alias, conflicting target-byte identity, or credible evidence that the span is not a calibration object.
- Preserve unresolved candidates and exact stop reasons in the inventory.
- Do not infer physical units from table shape alone.
- Do not silently resolve donor disagreements or calibration-state variants.
- Do not overwrite immutable baselines or unrelated ROM/XML work.
- Keep definition inclusion, physical interpretation and practical tuneability as distinct claims.

## 9. Required reporting

Every consensus-enrichment pass should report:
- candidate denominator and structural/axis verification counts;
- per-donor source-pair identity and per-donor match counts;
- exact payload, coherent calibration-state, geometry, axis-linked and weaker match classes separately;
- candidate-level union/intersection/disagreement and unmatched inventory;
- L4-supported objects and the individual claims promoted;
- definition coverage and runtime-proof coverage as separate summaries;
- exclusions, unresolved alternatives and selective L5 work still warranted;
- hashes, tool/workflow revision and reproducibility details.

## 10. Operational decision rule

At each candidate decision, publish the strongest honest representation supported now:

**L5-confirmed runtime meaning → L4 cross-ROM consensus definition → L3 donor-correlated provisional family → L2 axis-confirmed raw object → L1 raw structural object → HOLD only for a concrete structural/integrity defect.**

Do not confuse “not fully traced” with “not definable.” Do not confuse “high-confidence definition” with “fully proven runtime strategy.”


## Flat-object inclusion addendum — 2026-12-13

Uniform/flat target payloads are not automatically excluded from the working definition. If the target extent, geometry, storage and axes are verified and L4 source-paired consensus establishes the object identity and compatible conversion, include the object as a visibly provisional flat/constant calibration entry. Preserve its current flat values and clearly state that flatness does not establish runtime activity or non-tunability. Keep ambiguous duplicate-symbol cases and structurally incomplete multidimensional cases out of the editor XML, but retain them in the consensus inventory with exact reasons.

This supersedes raw-only baseline exclusions for L4-supported objects in the EM43A enrichment pass. It does not require every uniform-byte scanner candidate to be included: L4 identity and structural/axis validity remain necessary.


## L3 same-architecture exact-match inclusion addendum — 2026-12-13

A source-paired same-architecture donor can support an L3 provisional XML entry when the full target payload is an exact, high-diversity match and the donor symbol/description/conversion hypothesis is unique and storage/geometry-compatible. This is not L4 cross-ROM consensus and must remain visibly [P] with donor provenance and is_target_proof=false.

- For a 2D map, require exact candidate-linked target axis vectors for both dimensions before transferring the donor's physical axis domains/scalings.
- For a 1D vector, an exact target axis link is useful but not mandatory for object inclusion. If absent, retain the data table as a provisional 1D object with a raw/index axis; do not transfer a donor physical axis domain.
- Keep duplicate symbol hypotheses unresolved rather than choosing a name by rank or convenience.
- Honor explicit user-directed semantic-transfer exclusions even when a donor payload matches exactly.
- Keep cross-engine application equivalence unasserted unless independently supported.

This supports incremental definition progress without conflating L3 donor correlation with L4 multi-source consensus or L5 target runtime proof.


### L4 provenance rule — secondary donors

An L4 claim's required source list contains only the independent source pairs that actually satisfy the L4 gate (for this pass: M4R-712 and M4R-746). A secondary donor such as Juke must not be listed as an L4 supporting source merely because it was searched at the same target candidate. Record its result separately:
- same-symbol exact payload and compatible conversion: secondary corroboration;
- exact payload under a different symbol: candidate-level coincidence/alternative evidence, not identity support;
- no strong match: non-match, not a contradiction.
Secondary-donor absence or disagreement does not veto an otherwise valid L4 result. This rule prevents source attribution from overstating the evidence.
