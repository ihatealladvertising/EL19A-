# SH7058 Context-Aware Calibration Finder — Roadmap V1

**Purpose:** Deliver an auditable SH7058 calibration/read-object finder that combines helper-based lookups and other direct ROM reads, normalizes each image's memory layout, and attaches query/consumer context without conflating target evidence with donor hypotheses.

**Execution order:** Complete each stage in sequence. Preserve the existing bounded helper scanner as the default until any opt-in replacement has passed its target acceptance. This roadmap controls new scanner integration only; it does not supersede active target-trace WOs or authorize calibration-definition changes.

## Stage 1 — Path-sensitive helper-call events and coverage

<badge> CLOSED — BOUNDED COMPLETE </badge>

- Work order: `CONTROL/WO90281.md`.
- Result: opt-in SH-2 CFG helper-call enumeration; repeated calls, branch-specific R4/R5/R6 alternatives, delay-slot effects and long-distance helper pointers.
- Added reason-coded per-routine path coverage for returns, unsupported exits and instruction/state budget exhaustion.
- Pinned EL19A acceptance passed in workflow run `49009608465`; artifact `16631787039`.
- Baseline bounded extraction remains the default and unchanged.
- The separate full workflow failure at the calibration-recognition source hash remains open and is not treated as a WO90281 failure.

## Stage 2 — Direct-reader discovery and unified address catalogue

**Status:** CLOSED — BOUNDED COMPLETE (`CONTROL/WO90282.md`).

- Build a separate path-aware direct-ROM-reader discovery class using the canonical SH-2 memory-access/CFG backend.
- Cover indexed, displaced, register-indirect and GBR-relative reads. Preserve effective-address expressions, access width, signedness/extension, register origins, path alternatives, delay slots and explicit unresolved boundaries.
- Do not force direct readers into interpolation-helper table/axis records. Keep both classes distinct and merge their object references, spans, overlap relations and evidence into one address catalogue.
- Use the closed EL19A direct-index registers (WO70090, WO90203 and WO90280) as hash-pinned regression and catalogue evidence. Their listing-derived extents remain labelled as such; they are not silently converted into raw-byte verification.
- Apply the live direct-reader scan to Qashqai `1TRKH1HN6` / `BB23C` (SH705828N) as the first new-image pilot.
- **Accepted result:** [Qashqai direct-reader pilot report](../EVIDENCE/SH7058_DIRECT_READER_QASHQAI_PILOT_V1.md) and [machine-readable summary](../EVIDENCE/SH7058_DIRECT_READER_QASHQAI_PILOT_V1.json). Workflow `49013526204` succeeded; artifact `16633553377` (SHA-256 `27a0fd1577091d250a477d42b1bd771401783740c372bcd510d6e1e01c221074`). All 1,776 seeded routines scanned; 1,740 grouped direct-reader candidates and 8,221 resolved observations, including 722 indexed reads. Unresolved/unsupported counts remain explicit.
- Do not perform a new EL19A sink/reader census while WO90258 owns the target-side Population-A discovery scope. Reuse closed EL19A audits only, and leave WO90258 and its denominator/evidence untouched.
- No physical table labels, engineering units or dimensions are inferred from access shape alone.

## Stage 3 — Per-ROM boundary detection and normalized address maps

**Status:** CLOSED — BOUNDED COMPLETE (`CONTROL/WO90283.md`).

- Replace the generic broad calibration window as the source of truth with per-image boundary evidence.
- Reconcile container size, decoded flash image size, padding/fill runs, FID/calibration ID/header, checksum coverage, helper/code references and actual ROM read targets.
- Emit explicit address-space mappings between container offsets, decoded-ROM offsets and SH705x ROM EAs where independently supported.
- Represent multiple active regions, mirrored banks, erased tails, unknown gaps and conflicting boundary signals without forcing one contiguous calibration span.
- Keep layout claims per-ROM; family patterns are priors, not address-boundary proof.
- **Accepted result:** [Three-image per-ROM layout audit](../EVIDENCE/SH7058_PER_ROM_LAYOUT_AUDIT_V1.md) and [machine-readable summary](../EVIDENCE/SH7058_PER_ROM_LAYOUT_AUDIT_V1.json). Workflow `49015286288` SUCCESS; artifact `16634381563` (SHA-256 `63afb94324e1f1db0e591d7669fbe76ac509be1e28adbe6c5d333daf3bdce5d3`). All decoded ROM pins matched; 6/7/7 long 0xFF fill runs and 7/7/8 complement regions were reported for EL19A/Qashqai/14ME6B. No single calibration boundary was selected.
- Qashqai's user-supplied `[0x08200,0x19260)` reference envelope, the observed FF run beginning at `0x19260`, and valid cal16 checksum coverage through `0x20000` remain separate signals.
- Container-to-member mapping for ZIP images remains unresolved; selected-member-to-decoded identity is proven by exact member hash and size; ROM-EA-to-decoded mappings remain local reference points only.

## Stage 4 — Query, branch and consumer-context correlation

**Status:** OPEN — `CONTROL/WO90284.md` (Stage 3 accepted).

- Join each discovered object to caller/callsite, branch alternatives, query producer, relevant selector/gate and downstream result consumer where target-side evidence exists.
- Reuse the existing reader-trace graph, RAM/access indexes, closed WO reports and active query/consumer WOs. Do not duplicate WO90232, WO90258, WO90262 or other active traces.
- Correlate A2L symbols, `COMPU_METHOD`, donor XML and cross-ROM object matches only after the target access and dataflow records exist. Preserve source hashes, contradictions and donor-only status.
- Keep helper-based and direct-reader observations separate while linking them to a shared object identity only when address-space, extent, payload and target reader evidence justify it.
- Emit explicit unknown/unresolved links rather than fill physical semantics from names or shape.

## Programme-wide invariants

1. Target reader/access evidence is the discovery basis. XML, A2L, donor symbols, address similarity and binary-diff patterns are corroboration, never discovery filters or target proof by themselves.
2. Keep raw object structure, query identity, consumer role, physical quantity and scaling as separate claims with independent evidence.
3. Preserve branch alternatives, overlapping/aliased spans and many-to-one/one-to-many relationships.
4. Report denominators and coverage by discovery class and path status. Unsupported paths and truncated scans remain visible.
5. Do not edit ROM, LST, A2L, V22 or other calibration XML, Findings or workbook as part of scanner work.
6. Do not alter active target-reader/consumer work orders. New tooling work may consume their published read-only evidence without duplicating their traces.
7. Each stage publishes deterministic evidence, exact source/target pins, focused tests, live target acceptance and a remote readback before closure.
