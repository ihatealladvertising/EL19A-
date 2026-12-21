# EL19A / F501 Axis Benchmark Reconstruction V1

**Status:** Reconstructed from existing, source-pinned WO90344 V2 evidence; the positive reference set is now frozen as a separate file.  
**Target:** EL19A · `VERSA f501.bin` · FID `8CMCKRN5` · SH7058  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Date:** 2026-12-21

## What was reconstructed

A 59-record positive reference set has been extracted from `EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_vectors_v1.jsonl` into:

- `EVIDENCE/EL19A_F501_AXIS_POSITIVE_REFERENCE_V1.jsonl`
- Git blob SHA-1: `d6aa1ee8a0c94fc021a6d8dc677e8c637f37bb51`

The selection was restricted to records where:

- `vector_role == ROM_AXIS`;
- `validation == DIRECT_TARGET_ROM_BYTES_VERIFIED`;
- the recorded target ROM SHA-256 equals the pinned F501 hash;
- raw bytes are present; and
- declared count, storage width, byte length and raw-byte extent agree.

All **59 of 59** records passed these checks and have unique start addresses. This is a positive reference set, not a negative set. The labels originate from the existing EL19A source-axis register; the V2 benchmark joined them after discovery and did not use expected-positive addresses or XML/A2L declarations as discovery seeds.

## Existing F501 benchmark results

These are the recorded WO90344 V2 scan results, not a new scan run in this reconstruction.

| Scan mode | Exact vectors | Recall | Helper consumer-bound | Pattern structural edges |
|---|---:|---:|---:|---:|
| Helper-first, bounded | 55/59 | 93.22% | 55/59 | — |
| Helper-first, CFG | 59/59 | 100% | 59/59 | — |
| Pattern-first | 59/59 | 100% | 0/59 | 59/59 |
| Hybrid, bounded | 59/59 | 100% | 55/59 | 59/59 |
| Hybrid, CFG | 59/59 | 100% | 59/59 | 59/59 |

The 59-vector denominator comprises 44 UWORD and 15 UBYTE vectors; 29 have 8 points, 18 have 16, and 12 have 32. Fifty-seven are strictly increasing and two are non-strictly increasing.

### Candidate load and binding outcomes

The pattern-first run emitted **16,647 vectors** (10,022 unique raw payloads), generated **45,289 association edges**, and emitted **512 table candidates**. It scanned 746,408 bytes of the 1 MiB image; 302,168 bytes were classified as excluded. Unknown and unsupported coverage were both zero.

Although all 59 positive vectors received structural association edges, the pattern-first final per-vector decision counts were: 0 accepted, 10 provisional, 59 ambiguous, 21 rejected and 18 abstained across 221 decision rows. These dispositions can overlap because a vector can have multiple table/role decisions.

Hybrid CFG had 3 positive vectors with at least one accepted decision, 15 provisional, 59 ambiguous, 21 rejected and 21 abstained across 482 rows. The three accepted decision-vector hits are not proof of physical units, final table semantics or tunability.

## Interpretation and boundaries

**Established:** the F501 pattern-first provider recovered all 59 pinned positive axis vectors exactly in the recorded V2 run. Helper-first CFG also recovered all 59; bounded helper-first recovered 55.

**Not established:**
- Precision, false-positive rate or specificity. No independently adjudicated negative set exists.
- That the 59 structural edges are 59 correct final table/axis bindings.
- Physical units, axis domains, map function, or tunability.
- Held-out SH705x portability. No independent held-out SH705x image with paired axis truth was available.

The pattern-vector and association counts are review-load/output counts, not false-positive counts. The original V2 benchmark explicitly records that the positive labels were joined after discovery, the expected-positive addresses were not used as seeds, and neither the ROM nor calibration XML was modified.

## Reproduction provenance

The full V2 report and 11 run bundles remain the execution evidence:

- `WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.md`
- `EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.json`
- `EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2_RUNS/RUN_BUNDLE_INDEX.json`

The V2 run source revision is `68882b34340f3c78843c9c44712c07a7b035140e`; every run manifest matched the report's pinned tool hashes.

## Scope distinction

This is an **EL19A/F501** benchmark. It does not relabel F501 as EL91A and does not close the separate EL91A calibration requirement in WO90358. That requirement remains distinct.

The JSON companion `EVIDENCE/EL19A_F501_AXIS_BENCHMARK_RECONSTRUCTION_V1.json` contains the machine-readable pins, positive-set selection rule, per-run metrics and limitations.
