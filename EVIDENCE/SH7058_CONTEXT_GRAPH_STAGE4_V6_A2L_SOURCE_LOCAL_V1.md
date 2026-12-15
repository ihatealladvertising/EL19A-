# Stage 4 V6 A2L source-local subgraph — CI checkpoint

**Date:** 2026-12-12  
**Parent work order:** `CONTROL/WO90284.md` — remains **IN_PROGRESS**  
**Workflow:** [SH7058 Stage 4 V6 A2L Source-Local Adapter](https://github.com/ihatealladvertising/EL19A-/actions/runs/49029726834) — **SUCCESS**  
**Artifact:** [sh7058-stage4-v6-a2l-source-local](https://github.com/ihatealladvertising/EL19A-/actions/runs/49029726834/artifacts/16639873848)  
**Artifact ZIP SHA-256:** `84cd64d1509b6e6b211b05dc3fce2163ff722b9e2dfaefb0281e3db8f97f2133`

## Scope and disposition

This is a **source-local V6 donor A2L graph** built with the repository's canonical relational parser and an adapter for whitespace-variant `RECORD_LAYOUT` block terminators. It is not the missing Stage 4 three-image graph package, and it has not been imported into that graph. The output manifest records:

- `graph_scope = SOURCE_LOCAL_DONOR_A2L_ONLY`
- `stage4_graph_imported = false`
- every A2L-derived node and edge as `evidence_class = donor`, `is_target_proof = false`
- V6 A2L pairing to the V6 companion HEX only
- three Stage 4 image associations, all explicitly `UNPAIRED`

No Stage 4 target object, address, engineering unit, symbol name, physical meaning, axis meaning or scaling is inferred from the V6 donor declarations.

## Pinned source identity

| Source | Path | Size | SHA-256 | Git blob SHA-1 |
|---|---|---:|---|---|
| V6 A2L | `EVIDENCE/64811000p2_m.a2l` | 5,513,192 | `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88` | `017f82c337667ead4780eb24316eae5420d88d54` |
| V6 HEX | `EVIDENCE/64810223F121200000.hex` | 2,520,958 | `8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a` | `db81a94ee93efe2331c0ac5be02d5f8f89ee4b0d` |

The V6 A2L/HEX source pairing is user-confirmed and the prior WO65212 addendum reports all 4,614 A2L calibration extents validated against that companion HEX. This checkpoint pins both source files again. It does **not** claim a new re-run of the 4,614 extent audit.

The canonical parser source is `tools/romraider_ref_index.py`, Git blob SHA-1 `310d6a711b7059ff42d97dd21450c3aff6856ef6`. The adapter's whitespace-tolerant layout extractor preserves the two source declarations whose close tags use `/end  RECORD_LAYOUT`; the shared parser was not modified.

## Source-local graph result

Main-branch CI run `49029726834` completed successfully:

| Check | Result |
|---|---:|
| Python compile | PASS |
| Focused adapter tests | **7/7 PASS** |
| Pinned V6 A2L and HEX identities | PASS |
| Source-local parse / graph construction | PASS |
| Artifact upload | PASS |

| Graph measure | Result |
|---|---:|
| Nodes | **23,435** |
| Edges | **55,062** |
| A2L symbols | **21,635** |
| CHARACTERISTIC | 4,456 |
| MEASUREMENT | 17,021 |
| AXIS_PTS | 158 |
| AXIS_DESCR | 564 |
| COMPU_METHOD | 849 |
| COMPU_TAB / COMPU_VTAB / COMPU_VTAB_RANGE | 0 parsed |
| RECORD_LAYOUT declarations | **8** |
| FUNCTION | 366 |
| GROUP | 0 |
| Unresolved reference nodes | 0 |
| Duplicate-address index keys | 1,880 |

The eight preserved RECORD_LAYOUT names are `REC_UBYTE_C`, `REC_UWORD_C`, `REC_SWORD_C`, `REC_SBYTE_C`, `REC_ULONG_C`, `REC_SLONG_C`, `REC_AXIS_UBYTE` and `REC_AXIS_UWORD`.

## Stage 4 target boundary

The source-local manifest includes these three explicit relationships from the V6 A2L source node:

| Stage 4 image | FID | Processor | Decoded image SHA-256 | V6 A2L status |
|---|---|---|---|---|
| EL19A | `8CMCKRN5` | SH705822N | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | **UNPAIRED** |
| Qashqai | `1TRKH1HN6` | SH705828N | `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2` | **UNPAIRED** |
| 14ME6B | `2XHK1Q4DP` | SH705828N | `059508601a8c259535446df0e3cc6a0e76676576099ff72e898bab91d5e26354` | **UNPAIRED** |

The V6 A2L-to-companion-HEX edge is separate from all three target associations. Donor source pairing must not be confused with target pairing.

## Repository files

- `tools/sh7058_context_graph_a2l_adapter.py`
- `tests/test_sh7058_context_graph_a2l_adapter.py`
- `.github/workflows/sh7058-stage4-v6-a2l-source-local.yml`

The adapter, tests and workflow are committed and read back from `main`. The run's artifact was downloaded and verified locally: four files (`README.md`, node JSONL, edge JSONL, manifest JSON); archive digest matches the Actions log.

## Remaining Stage 4 integration work

The original Stage 4 graph builder, graph validator, graph tests, callsite/query matrices and complete graph outputs were supplied only in the corrected review bundle. That bundle was not available in the current conversation files, Library results or repository tree during this execution. Accordingly:

1. The source-local V6 A2L graph is **not yet merged into** the 102,560-node / 95,744-edge Stage 4 graph.
2. The original 13/13 Stage 4 graph test result remains the supplied local checkpoint; this run does not replace it with a main-branch end-to-end graph validation.
3. No additional Qashqai or 14ME6B query/consumer links were added.
4. MCT-02 remains an unresolved downstream-consumer boundary.
5. WO90284 remains **IN_PROGRESS** pending the original graph package/source/matrix integration and an end-to-end main-branch workflow.

No ROM, LST, calibration XML, Findings, workbook or tuning values were changed. No other active work order was edited.
