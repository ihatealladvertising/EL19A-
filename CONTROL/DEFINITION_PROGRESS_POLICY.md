# EL19A Definition Progress Policy

**Status:** USER-DIRECTED — PERMANENT OPERATING RULE  
**Effective:** 2026-11-29  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Authority:** This policy operationalizes the current programme direction in `CONTROL/active_work_orders.md`. It governs ChatGPT/coordinator decisions and all definition-building/review work. It supersedes any stricter assistant-imposed proof threshold that would delay a structurally supportable definition increment.

## 1. Primary rule: advance the definition before pursuing complete understanding

The EL19A definition is a deliverable in its own right. **Unknown physical meaning, units, query conversion, selector logic or distant consumer behavior must not prevent inclusion of a structurally established target calibration object in a raw or provisional form.**

Do not require complete reconstruction of the ECU strategy, MBT calculation, every caller, the final actuator endpoint, physical units for every axis, or repeatable vehicle testing before making a useful definition increment. Those investigations improve tuneability; they are not universal entry gates.

The decision must be: *what is the most informative, honest representation we can publish with the evidence already available?* It must not default to: *what remains unknown, therefore what must we postpone?*

## 2. Keep three independent statuses

Do not collapse these dimensions into one pass/fail judgement:

1. **Structural status** — target address, storage type/width, endian where applicable, exact extent, element count and geometry.
2. **Semantic status** — what the object appears to represent, its role, axis/query meaning, units, conversion and selection context.
3. **Tuning status** — how confidently a user can identify the operating region/cells and interpret the effect of a change.

An object may be structurally confirmed while its physical meaning is provisional and its practical tuning context remains incomplete. Record all three honestly.

## 3. Definition inclusion decisions

| Decision | Minimum basis | Required presentation |
|---|---|---|
| **INCLUDE_RAW** | Target-backed address, storage, extent and geometry are established. | Include the actual target bytes. Use raw scaling and a generic factual name where meaning is unknown. Use a verified ROM axis as raw values; otherwise use an explicitly labelled sample/index axis only when row/column orientation is established. |
| **INCLUDE_PROVISIONAL** | Structural basis is established and one or more meaningful target or cross-ROM signals support a useful candidate classification. | Include it with a visibly provisional/candidate name or annotation. Preserve the evidence, confidence and alternatives in the manifest. Never silently turn a hypothesis into a confirmed physical label. |
| **HOLD** | A concrete structural or integrity defect prevents safe representation: unresolved address/extent/geometry, conflicting target-byte identity, unbounded overlap/alias, or a credible risk that the bytes are not a calibration object. | State the exact defect and the smallest discriminator needed to clear it. Missing physical units or incomplete algorithm tracing alone are not HOLD reasons. |

A raw/index presentation is a legitimate incremental definition result, not a failed investigation. Do not invent RPM, load, temperature, airflow, throttle angle, degrees, percentages or other physical units. Equally, do not withhold the object merely because those labels are not yet available.

## 4. Relaxed use of convergent cross-ROM evidence

Cross-ROM evidence is allowed to support **priority and provisional family classification** without being treated as proof of exact EL19A semantics. Relevant independent signals include:

- full-payload identity or strong full-payload numerical correspondence, with the decoding/bit-mask method and sensitivity recorded;
- common reader/helper implementation or calling convention;
- matching table geometry and axis storage/lookup mechanics;
- compatible axis values or breakpoint structure;
- matching caller/selector structure, A2L/XML links or consumer patterns.

Converging signals may justify a high-confidence *family correspondence* and a provisional candidate category. A single shape match may justify investigation priority. Neither, by itself, proves donor subtype names, operating-mode selection, physical units, scaling or the target's control strategy.

For the current ignition family, the combined CF48D payload correspondence, EL19A/CF48D helper similarities and axis structure are sufficient to treat EL19A `0x9B2E`, `0x9C2E` and `0x9DAE` as a **high-priority candidate ignition-map family** and to progress their definition presentation now. The correspondence does not independently prove which target address is cold, high-octane or high-detonation. Preserve the exact donor labels as hypotheses only. Preserve the fact that `0x9C2E` and `0x9DAE` are separate ROM objects even though their 256-byte payloads are identical.

Use simple confidence terms (HIGH / MEDIUM / LOW) separately for structure, family correspondence and physical semantics. Confidence must describe the supported claim, not the whole object.

## 5. Axis and scaling treatment

- Use exact target ROM axis vectors and raw values when their address, width, count, extent and map relationship are established, even if engineering units are unknown.
- Where physical query meaning is unresolved, label the axis as raw/query-domain data and explain that it is not confirmed RPM/load/etc.
- Where a physical axis is absent or dynamic, a sample-index axis is acceptable only when table orientation and index mechanics are established. Label it as a sample index, not a vehicle operating axis.
- Use raw scaling for map values until a target-supported conversion is available. Do not import donor scales as target fact.
- If bit flags, sentinel values or alternate readers affect the interpretation, keep those variants explicit; do not normalize them away in the published object.

## 6. Practical tuneability is a higher, selective gate

A table is **practically tuneable with meaningful physical interpretation** when its operating region or cell-selection context and its relation to an observable response are defensible from target-side query/consumer evidence or repeatable empirical correlation. It is not necessary to reconstruct the full ECU strategy or MBT computation.

Apply this higher bar selectively to the highest-value objects and claims. Do not require it for every raw/provisional object in the definition. Keep "present in RomRaider", "candidate function identified" and "practically tuneable" as distinct claims.

## 7. Work-order and release behavior

- A bounded investigation may end with an unresolved physical domain. Record the exact boundary, but do not let that result block a structurally valid raw/provisional definition increment.
- Axis-completion and generic-workbench work are enrichment/automation tracks, not prerequisites for each definition release.
- Prefer an actual, reviewable XML and manifest delta over another planning-only cycle. Each release increment must state what became newly included, renamed, better-scaled, better-axed or newly qualified. Do not describe a byte-identical copy as a substantive definition upgrade.
- Before starting another broad investigation, check whether the current evidence already justifies a raw/provisional inclusion or a candidate label. When it does, build that increment first and continue semantic work in parallel.
- Work orders and Findings should preserve evidence and corrections, but administration, complete indexing or a global semantic census must not become a new gate to useful definition progress.

## 8. The governing question

At every decision point, choose the highest-confidence representation that can be published **now**:

**confirmed physical meaning → provisional family/category → raw target calibration object → candidate-only inventory → HOLD only for a concrete structural/integrity defect.**

Never promote uncertainty into fact. Never demote uncertainty into an excuse for inaction.
