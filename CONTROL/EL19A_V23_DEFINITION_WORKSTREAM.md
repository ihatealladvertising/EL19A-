# EL19A V23 Definition Builder Workstream

Bounded work orders derived from Gemini's December 14 scantool-to-definition-builder plan.

## Operating rules
- V22 is immutable. V23 outputs remain staging-only until separately reviewed.
- Follow governing definition policy and the repository evidence hierarchy.
- Keep the active WO90278 selector/DMA investigation independent and untouched.
- Direct-read observations are not table definitions.
- Donor correlations are not EL19A target proof.
- Do not infer physical semantics or units without target-side evidence.
- No owner-field or worker-lane machinery is required.
- Execute one dependency-eligible OPEN order at a time; after closeout, continue to the next eligible order.
- If a prerequisite finds no valid candidates, record that result; do not manufacture additions.

## Work orders
| ID | Scope |
|---|---|
| [WO90295](WO90295.md) | Pin V22 baseline and establish V23 change boundary |
| [WO90296](WO90296.md) | Correct direct-ROM candidate field reconciliation |
| [WO90297](WO90297.md) | Triage one bounded slice of direct-ROM candidates |
| [WO90298](WO90298.md) | Reconcile CFG helper-backed addresses against V22 |
| [WO90299](WO90299.md) | Quarantine CFG candidates that are constant or non-tunable |
| [WO90300](WO90300.md) | Audit V22 CFG query and sink resolution fields |
| [WO90301](WO90301.md) | Audit named V22 axis and context leads |
| [WO90302](WO90302.md) | Verify target PID associations for 0x0E800 and 0x0F062 |
| [WO90303](WO90303.md) | Trace the shared U16 FFFF9878 eleven-table group |
| [WO90304](WO90304.md) | Audit exact-payload cross-ROM matches as corroboration |
| [WO90305](WO90305.md) | Quarantine M4R master-tree objects absent from V22 |
| [WO90306](WO90306.md) | Specify evidence-gated V23 builder contract |
| [WO90307](WO90307.md) | Implement minimal V23 candidate normalizer and ledger writer |
| [WO90308](WO90308.md) | Add focused V23 builder safety and determinism tests |
| [WO90309](WO90309.md) | Generate V23 staging preview from audited evidence |
| [WO90310](WO90310.md) | Independently audit V23 preview and release invariants |
| [WO90311](WO90311.md) | Correct V22 baseline pin and re-run affected reconciliations (P0 gate) |

## Corrective gate — WO90311 (closed)

WO90311 is CLOSED. The actual V22 release is pinned and its corrected reconciliations are published; WO90306–WO90310 are also CLOSED. The earlier gate restriction is historical and no longer blocks the completed builder chain. Preserve its original V1 evidence as historical, not authoritative V22 comparison data.

## Dependency outline
- Baseline: WO90295.
- Direct-read reconciliation and one bounded triage slice: WO90296 → WO90297.
- CFG address reconciliation and quarantine: WO90298 → WO90299.
- Query/sink audit and named axis/group investigations: WO90300 → WO90301 / WO90303; PID follow-up WO90302.
- Existing donor evidence audits: WO90304 and WO90305.
- Builder: WO90306 → WO90307 → WO90308.
- Staging preview: WO90309; independent audit: WO90310.

**Status:** The V23 builder chain (WO90306–WO90311) is CLOSED. Its audited preview preserves 374 roots and 384 child axes, makes nine description/HOLD updates, and adds zero tables; it is not a complete table-definition result. WO90317 is CLOSED after a completed canonical-snapshot benchmark; its identical-vector control failed (2/15 overconfident promotions), and M4R cross-architecture behavior was not measured. WO90318 is CLOSED: the structural-family confidence failure is isolated from the definition bridge, while the pinned EL19A preview produced 10 provisional labels but no target-verified scalings; `mETCSL`/`mTRQREQ` remain with WO90275. WO90319 is IN_PROGRESS for regression/reproducibility reconciliation. WO90321 is the standing project directive. EL19A axis, fuel, and ETC/torque work remains tracked in WO90232, WO90273, and WO90275 (IN_PROGRESS). Individual work-order metadata is authoritative; this index is not a replacement registry.
