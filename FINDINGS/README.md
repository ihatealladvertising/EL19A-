# Calibration Findings System

**Purpose:** durable, address-indexed technical knowledge for the EL19A calibration project. This layer is authoritative for findings and reconciliations; individual work orders remain the record of work performed, not the sole home of conclusions.

## Authority model

1. `EVIDENCE/` and indexed source artifacts preserve source material.
2. `FINDINGS/INDEX.md` is the entry point and address/finding lookup.
3. Individual finding records preserve observations and supported conclusions.
4. Reconciliation records preserve superseded interpretations and why they changed.
5. The existing calibration inventory remains the current proposed calibration view and must point back to finding IDs.
6. `CONTROL/active_work_orders.md` remains the sole operational lifecycle authority. It carries status and concise links only.

Do not silently overwrite a finding. Corrections are additive: create a reconciliation record and update the current index/inventory pointers while retaining the old record.

## Stable IDs

- Findings: `FND-000001`, monotonically allocated.
- Reconciliations: `REC-000001`, monotonically allocated.
- Evidence records: `EVD-000001`, monotonically allocated.
- Calibration objects retain their existing ROM address/object identity; do not invent a parallel CAL ID if a stable existing ID exists.

## Finding record minimum fields

- Stable finding ID; title; status (CURRENT, SUPERSEDED, DISPUTED, OPEN).
- Exact address(es), storage width/type, geometry where applicable.
- Exact observation, including ROM address/PC, bytes, calculations and reader mechanics as applicable.
- Conclusion and semantic layer (input identity, function identity, output identity, physical identity).
- Confidence and evidence grade, kept distinct.
- Source class and exact source references: ROM/LST, screenshot, A2L, donor, diagnostic, literature.
- Source WO IDs and precise report anchors.
- Related finding/reconciliation IDs; affected calibration inventory rows and XML objects.
- Explicit unknowns, contradictions, stop boundary and no-repeat notes.

## Reconciliation record minimum fields

- Stable reconciliation ID and affected address/object.
- Old interpretation and its source finding/report.
- Corrected/current interpretation and supporting finding(s).
- Reason for change, exact discriminating evidence and confidence.
- Status and affected inventory/XML references.
- Preserve the old interpretation as history; never erase it.

## Evidence index minimum fields

- Stable evidence ID; source class; artifact path/URL; immutable hash/version when available.
- Relevant address/table/screenshot region/page/ROM offset.
- What the artifact establishes and what it does not establish.
- Source WO(s) and linked finding IDs.

Evidence records are optional indexing aids, not a required wrapper around every source file. Link directly to a hash-pinned ROM/LST/A2L/report/evidence artifact from the WO or FND record when that is sufficient. Allocate an EVD ID only when a source needs a reusable cross-record index entry; do not create EVD records for routine files or every investigation output.

## Inventory integration

For every calibration candidate, retain the current proposed name, address, storage, geometry, axes/domains, scaling/units, confidence tier, evidence grade and source finding IDs. Keep observed facts separate from hypotheses. A missing finding link means the claim is not yet promoted by this system.

## Promotion workflow and WO closeout integration

The WO report is the durable record of work performed. Every completed WO records one concise disposition; formal FND/REC records are created only when they add material calibration knowledge.

- **PROMOTE:** Create or update a stable FND record when evidence materially changes a calibration object's identity, address, storage, geometry, axes/query domain, scaling, units, confidence, evidence status or XML disposition. Update the address lookup and supported inventory pointers. Preserve superseded interpretations in additive REC records.
- **RECONCILE:** Create an additive REC record when the result corrects or materially qualifies an existing interpretation. Link the earlier and corrected sources; never erase or silently rewrite history.
- **RECORD_ONLY:** Keep routine traces, bounded negatives and other useful results in the WO report when they do not materially change a calibration claim or reusable evidence method. Do not create formal records merely to satisfy a closeout template.

A material negative is still a finding when it removes support for a proposed calibration name, invalidates a reader/axis/consumer claim, changes candidate confidence or evidence status, rules an object out of an XML definition, or establishes a reusable method that prevents false attribution. Lack of a physical endpoint does not prevent recording a qualified structural or functional finding.

Routine RAM-cell endpoint traces are not automatically FND records. Do not flood this system with internal state observations unless they materially alter a calibration interpretation or establish a reusable evidence method.

### Standing authorization and safe publication

Workers may create FND/REC records, update this index and add finding-ID pointers to an existing inventory only where its current schema supports safe additive changes, when a material result requires it. This does not authorize edits to calibration values, XML, workbooks, ROM/LST, A2Ls, catalogue data, scripts, protected evidence or another worker's report/lifecycle.

Before allocating an ID, read the current index and confirm the next unused monotonically increasing ID and target path. Never replace an existing FND/REC file to make a correction; create a new REC and update current pointers. Update the index against its current blob SHA, preserve concurrent additions and read back every new record and index change from remote `main`.

If publication is LOCKED or a safe write fails, preserve the complete report and any required finding draft locally, mark the package publication-pending, and continue independent technical work. A publication delay does not turn a technically complete investigation into a technical blocker. Remote WO closure still requires publication and readback of all required artifacts.

## Required build gate

Before creating or revising any RomRaider/XML definition:

1. Read the current calibration inventory, the selected XML baseline, this index and every current finding/reconciliation record that affects an included or excluded object.
2. **Reconcile** each affected record: identify what is supported, superseded, disputed or still unknown. Reconciliation does not mean that every semantic question must be solved before release.
3. Verify the representation-critical fields for every included object: ROM address and extent, storage type/width, byte order, dimensionality, dimensions, orientation, and the source and ordering of any displayed axes.
4. Verify every displayed engineering conversion against target-side evidence. When physical units or conversion are not established, retain raw values and a generic name. If a physical axis is not established, use a clearly labelled sample-index presentation only where the target structure and RomRaider representation support it without implying a real operating domain; otherwise exclude the object.
5. An unresolved physical function/name is not, by itself, a build blocker for an otherwise structurally correct raw/provisional object. An unresolved address, extent, type, geometry, misleading axis, unsupported conversion, or material contradiction in the representation is a build blocker.
6. Link each XML object to supporting finding IDs in a companion build manifest or comments where supported. Record the Findings index revision used.
7. Record all three dispositions—established, raw/provisional, excluded—plus the reason for every exclusion and the unresolved semantic boundaries.

The build manifest and XML must not imply that raw/provisional objects are tune-ready or that sample-index axes are physical calibration breakpoints. A build is not reconciled merely because the latest WO summaries were read, but it also does not require complete firmware-semantic reconstruction.

## Migration policy

Promote material findings as each WO closes. Do not wait for a periodic review or a bulk migration WO to capture new results. Historical WO-only findings that predate this gate should be migrated through bounded reconciliation WOs, prioritizing corrections that affect calibration identity, axes, scaling, units, confidence, XML disposition or reusable evidence methods. Do not mass-copy every RAM-cell consumer WO into this index.
