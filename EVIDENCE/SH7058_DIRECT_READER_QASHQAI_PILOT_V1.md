# Qashqai SH7058 direct-reader pilot — V1

**Disposition:** BOUNDED PILOT PASSED; not a full reader census or semantic classification.
**Work order:** `CONTROL/WO90282.md`
**Workflow:** [Run 49013526204](https://github.com/ihatealladvertising/EL19A-/actions/runs/49013526204)
**Artifact:** `mr20-firmware-comparison-b05f85c3adbd3cc08b528869eae8b02df488f1bf`, ID `16633553377`
**Artifact ZIP SHA-256:** `27a0fd1577091d250a477d42b1bd771401783740c372bcd510d6e1e01c221074`
**Artifact retention:** through 2027-03-12T19:01:17Z (GitHub Actions artifact policy).

## Image identity and boundaries

- Input container: `EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip`
- Container size: 643,447 bytes; SHA-256 `26199e277156bbc7a4834d32c3125db6f0748a974e71e760c7c8d78341b6bace`.
- Selected archive member: `Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.bin`.
- Decoded image: 2,097,152 bytes; SHA-256 `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2`.
- Embedded identity: FID `1TRKH1HN6`; CPU `SH705828N`; active_end reported by the current fingerprint as `0x100000`.
- Direct-reader candidate window: `[0x08200, 0x19260)`. This run consumes the user's prior binary-inspection boundary (last referenced byte `0x1925F`); it does not independently re-derive that calibration-object endpoint.
- Independently, the existing fingerprint/checksum verifier reports valid `cal16` coverage `[0x08200, 0x20000)`. Checksum coverage is recorded separately and is not promoted to the calibration-object endpoint.
- Helper-profile layout inference still reports `calibration_low=0x04000`, `calibration_high=0x20000`, `code_start=0x20000`; this remains heuristic and is not used to replace the narrower direct-reader candidate window.

## Direct-reader result

| Measure | Result |
|---|---:|
| Literal-pointer seed references | 7,757 |
| Routine candidates | 1,776 |
| Routines scanned | 1,776 |
| Routines omitted by routine budget | 0 |
| CFG blocks | 47,026 |
| Memory-access events | 76,688 |
| Resolved direct-ROM observations | 8,221 |
| Grouped base/width candidates | 1,740 |
| Unresolved base/provenance events | 25,326 |
| Unknown index events | 353 |
| Known high-memory (RAM/MMIO) read events kept out of ROM candidates | 17,609 |
| ROM-derived pointer reads outside the candidate window | 12 |
| Unsupported CFG transitions | 245 |
| Unknown CFG transitions | 4,578 |
| CFG boundary records | 29,344 |

Resolved observation classes: 4,523 register-indirect/pointer reads, 2,970 displaced reads, 722 indexed reads, and 6 additional direct-ROM candidates. Grouped candidate classes: 1,221 pointer, 371 displaced, 142 indexed, and 6 other direct-ROM candidates.

The acceptance check passed: the image FID/CPU matched, resolved direct-ROM observations and grouped candidates were nonzero, at least one indexed read carried a code-derived ROM base pointer, all 1,776 seeded routine candidates were scanned within the configured per-routine bounds, and the coverage report separately accounted for non-ROM memory accesses. This is bounded coverage; the large unresolved/unknown-transition totals remain visible.

## Unified catalogues

- `Qashqai_1TRKH1HN6_unified_address_catalogue.json`: 483 helper candidates, 1,740 direct-reader candidates, 33,547 direct-reader observations (including unresolved events), 2,212 unified address-index rows and one explicit overlap relation.
- `Qashqai_1TRKH1HN6_direct_reader_discovery.json`: canonical direct-reader observations and coverage.
- `Qashqai_1TRKH1HN6_direct_reader_observations.tsv` and `Qashqai_1TRKH1HN6_direct_reader_candidates.tsv`: review exports.
- `EL19A_unified_address_catalogue.json`: 293 unchanged helper candidates plus 12 audited direct-reader objects and 11 reader paths. No new EL19A direct-reader census was run.

## Evidence and semantic limits

The WO70090 object and access TSVs were accepted by the provider using exact Git blob SHA-1 pins:
- `direct_index_object_register_v1.tsv`: `1b14867232f4479c3318b7f923ed117eed1513de`
- `direct_index_access_paths_v1.tsv`: `b1ccf6e2cb6b2f2fe0ac746bae00678474777cd8`

The EL19A audit was bound to decoded-ROM SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` and Stage-16 LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`. It retains the six-byte `0x10BAE`/`0x10BB8` overlap, the seven-word `0x09392` selector block, and the two four-byte `0x0F316` subvectors. These remain prior listing/trace evidence, not newly decoded raw bytes.

Helper-based and direct-reader classes remain separate; same-start and overlap relations do not merge objects. Direct observations retain unresolved extents and `is_target_proof=false`; no table dimensions, physical labels, units, conversions, or donor semantics were inferred from access shape. GBR-relative accesses whose GBR base could not be independently resolved remain unresolved.

## Validation boundary

- Focused scanner regression step passed in workflow `49013526254` (including helper CFG, memory events, direct-reader, pinned evidence provider and unified-catalogue tests).
- The full scanner workflow remains red at the separate calibration-recognition/evolution test step; the later MR20 five-DAT/EL19A/Qashqai comparison and artifact upload steps succeeded. This does not invalidate the focused direct-reader step or the standalone successful MR20 run `49013526204`.
- No ROM, LST, A2L, calibration XML/V22, Findings, workbook or tuning values were changed.
