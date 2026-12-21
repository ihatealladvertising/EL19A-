# WO90360 — Target-Local Ignition Map / Axis Binding Proof V1

**Status:** Evidence reconciliation from already-pinned EL19A target evidence. No new scan, code change, test run, ROM edit, or XML edit was performed for this note.
**Repository revision reviewed:** `main` at `59d7f275e5cc213f2308bc5861d26a50859d6709` (2026-12-21).
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Result

The existing EL19A ignition trace provides a real target-local table-to-axis association for the three-map family at ROM addresses `0x09B2E`, `0x09C2E`, and `0x09DAE`. The X/Y roles are established by caller register setup, the reader's axis-search helper selection, and the cell-address arithmetic—not by monotonic shape or donor resemblance.

This meets the substantive WO90360 requirement to demonstrate at least one real EL19A vector/table relationship with X/Y roles supported by evidence beyond shape. It is a **consumer-derived target proof**. It does **not** mean that the generic pattern-first association classifier accepted any of the 59 positive benchmark vectors.

## 2. Instruction-level association

### Caller and map pointer

`sub_472DC` selects the map pointer from the three pinned target placements. At the representative call at PC `0x4734C`, the caller prepares:

| Register / argument | Target value | Evidence |
|---|---|---|
| R4 | selected map pointer: `0x09B2E`, `0x09C2E`, or `0x09DAE` | `WO90357_IGNITION_TRACE.md` §1; `FND-000031.md` complete callsite enumeration |
| R5 | Y axis base `0x0E4BC` | GBR is `0x0E4AC`; caller adds `0x10` |
| R6 | X axis base `0x0E4AC` | caller copies GBR unchanged |
| R7 | zero-extended UWORD query `FFFF85B2` | load from `FFFF859C+0x16`, then `extu.w` |
| stack q2 | UBYTE `FFFF849A` or immediate `0xFF`, depending on call path | `FND-000031.md` callsite enumeration |

The same absolute axis pair is used across the enumerated callers. The map placements are each 16×16 UBYTE (256 bytes).

### Reader ABI establishes X/Y, row/column, and table indexing

`sub_22CB8` consumes R4 as map pointer, R5 as first/Y axis pointer, and R6 as second/X axis pointer.

- R5 / Y / `0x0E4BC` is searched by `sub_2344C`, which compares the query against **four times** the stored breakpoint and returns the row index.
- R6 / X / `0x0E4AC` is searched by `sub_233CC`, which compares against the stored breakpoint directly and returns the column index.
- `loc_23254` computes `cell = map + row*0x10 + column`. Thus the first axis is Y/row and the second is X/column.
- The lookup/interpolation path and its corner-carried bit-7 behavior are described instruction-by-instruction in `CONTROL/WO70085.md` and finding `FND-000031` / `FND-000032`.

This is direct register/dataflow and consumer evidence. It is not a geometry-only association.

## 3. Axis presentation and V23 reconciliation

The target reader's query operands remain raw at the call boundary. The stored axis vectors have separately established diagnostic display conversions:

- **X, `0x0E4AC`:** UBYTE vector `8, 16, …, 128`. The target PID 0x43 serializer's software representation is `x*200/255 %`; the copied snapshot is consumed unchanged by the ignition reader. This supports the axis display convention, while the upstream physical meaning of the source byte is not fully traced.
- **Y, `0x0E4BC`:** UBYTE vector `8, 12, 16, 24, 32, 40, 52, 56, 64, 72, 80, 96, 104, 112, 120, 128`. The query is a copied timer/capture-derived UWORD; the PID 0x0C software representation and the reader's ×4 breakpoint comparison yield a stored-axis display of `x*50 RPM`, within the PID's valid/saturation behavior.

The staging XML already has these two axes in the correct orientation and with the target-supported display scaling. This was checked directly in `out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml`. The V23 preview also correctly presents the map cells as identity `Raw_UBYTE`, preserving 16×16 geometry and the reader's non-interpolated P00 bit-7 carry. The unsupported x−64 degree conversion remains flagged as unproven.

This reconciles the older WO70085 statement that the query operands' physical domains were unresolved with the later PID-derived axis display evidence in WO90062 / REC-000041 and REC-000045. It does not assert that the raw runtime query cells themselves are engineering-unit values.

## 4. Keep automatic matcher results distinct

The separate pattern-first benchmark and WO90360 run still report:

- 16,647 pattern vectors, 512 target-local literal-descriptor table candidates, and 45,289 structural association edges.
- Pattern-first decisions: 0 accepted, 275 provisional, 41,076 ambiguous, 2,169 rejected, and 1,769 abstained. These are decision-row counts and categories may not be interpreted as unique-vector counts.
- The 59/59 positive-vector result is discovery/structural-edge recall, not 59 confirmed table bindings.
- The three hybrid-CFG decisions previously labelled accepted were shown by `WO90360_HYBRID_CFG_ACCEPTED_BINDING_AUDIT_V1.md` to lack target address/extent proof and to conflict with reader/curve records. They must not be promoted. The no-linkage classifier correction remains in place.

The ignition proof in this note is an independent, instruction-anchored target-side binding, not an automatic classifier acceptance and not a reason to loosen classifier thresholds. Pattern-first precision remains unmeasured without an independently adjudicated negative set; held-out SH705x portability remains unverified.

## 5. Staging state and remaining WO90360 closeout

The reviewed V23 staging run reports preview XML SHA-256 `1594a6c9a43180f8c96acdce9eee7a41e6ef1b98ed9079bd6e3a910476145e8a`, 378 tables, 385 axes, zero XML errors, and a byte-identical V22 baseline. The three ignition map placements already use the exact X/Y axes above. No V23 XML change or new generation was required by this reconciliation.

WO90360 should remain open until its remaining execution-package and regression requirements are met: the full current-main scan bundle must be archived with complete input/output hashes and a non-null starting commit, and the focused regression/test evidence must be recorded. The target-side binding criterion itself now has a concrete consumer-proven example. Do not rerun a broad whole-ROM pattern-first sweep merely to recreate the already-preserved historical 59-positive benchmark.

## 6. Source evidence

- `WO90357_IGNITION_TRACE.md` — caller setup at 0x4734C and map-to-ignition scheduling path.
- `CONTROL/WO70085.md` — complete `sub_22CB8` reader, both axis-search helpers, row/column indexing and lookup arithmetic.
- `FINDINGS/records/FND-000031.md` — target map geometry, absolute X/Y addresses, caller enumeration and register provenance.
- `FINDINGS/records/FND-000032.md` — reader arithmetic and corner-carried bit-7 behavior.
- `CONTROL/WO90062.md`, `FINDINGS/records/FND-000041.md` and `FINDINGS/reconciliations/REC-000045.md` — PID-derived axis display conversions and raw map-value presentation boundary.
- `EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md` — ignition result path and explicit rejection of unproven x−64 map-data semantics.
- `EVIDENCE/EL19A_AXIS_DOMAIN_RECONCILIATION_V1.tsv` — per-axis query lineage and supported diagnostic display basis.
- `EVIDENCE/WO90360_BINDING_TRACE.md`, `EVIDENCE/WO90360_BINDING_STAGE_COUNTS.json`, and `EVIDENCE/WO90360_HYBRID_CFG_ACCEPTED_BINDING_AUDIT_V1.md` — automatic pattern-first results and false-positive audit.
- `out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml`, `promotion_delta.tsv`, and `build_manifest.json` — current staged map presentation, axis bindings and build identity.

**Boundary:** no ROM, V22 XML, production calibration, ECU, or scanner source was modified by this evidence reconciliation.
