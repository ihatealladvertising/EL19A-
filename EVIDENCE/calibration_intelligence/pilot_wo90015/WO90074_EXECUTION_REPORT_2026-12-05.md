# WO90074 — WO90015 Calibration-Intelligence Pilot Execution Report

**Date:** 2026-12-05
**WO:** WO90074
**Worker:** `aistudio-sh705x-worker2-wo90074`
**Status:** COMPLETE — deterministic bundle and graph published and read back
**Execution commit:** `ab478b287dc6e06d3473dd11565031b015d00cb1`
**Working directory:** `C:\Users\Vivian\AppData\Local\Temp\opencode\EL19A-publish-377-recon`
**Python:** 3.12.10

## Input pin verification

Adapter source and graph core were read from the execution commit; each of the four
WO90015 inputs matched its declared Git blob SHA-1 pin exactly.

| Input | Expected blob | Observed blob | Size (bytes) | SHA-256 | Records |
|---|---|---|---|---:|---:|---:|
| `EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_EVIDENCE_JOIN_2026-12-04.tsv` | `82260f6be1ab3200f87fb40327099fcf8440b371` | match | 2,656,930 | `cd2d48656a3d5e88fc27094b10c23ef3eb5f401320ce4cbbe64f57f4ca280319` | 1,471 |
| `EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_ENDPOINT_EVIDENCE_2026-12-04.tsv` | `6193cb7d7839192486cf71fcb7cbe0750dd6621c` | match | 1,827,859 | `43f2cf3448d8fe57736e8731ea84358422f0ea708512305b1232159104d52143` | 1,091 |
| `EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_XML_DECLARATION_LINKS_2026-12-04.tsv` | `87a25efa149c8a9ccf75ea51d26b3cb44438b136` | match | 10,147,511 | `1ea4f0a0a1d04dd87cbc994907bf99c7d1d16100e4ee07671231b19ea6983f8a` | 9,517 |
| `EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_EVIDENCE_SUMMARY_2026-12-04.json` | `ee101a7e10f02c19a44fc788947fb1c7cf403fc1` | match | 17,555 | `d5ddabf035169e0c35a33aa5727192e05e629222fdba0fea3fe71df347a03d91` | 1 |

Adapter source `lib/romtool/calibration_intelligence.py` blob `b416a81a14e40a6aaf1722056c3454780d5dafac` (unchanged); graph core `lib/romtool/evidence_graph.py` blob `dc4c8b45d03466a66ae82761f54d88075fbd9cee` (unchanged). No source was modified.

## Execution

The WO's CI-artifact path was not used: `gh` is not installed in this workspace and the workflow artifact could not be fetched, so the WO's permitted fallback (the exact CLI command) was executed.

```
python -m lib.romtool.calibration_intelligence --root . --out-dir EVIDENCE/calibration_intelligence/pilot_wo90015
```

- Run 1 (published output directory): exit code **0**, `status = success`.
- Run 2 (separate temporary directory `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90074\out2`): exit code **0**, `status = success`.
- Warnings: none.

### Determinism

| Identifier | Run 1 | Run 2 | Match |
|---|---|---|---|
| Pilot `deterministic_id` | `de149049b4368293729ad121b64d0bbfee55f5697821667a82d3fd014bd60462` | same | yes |
| Graph `deterministic_id` | `54c62bfebfba76ad54835481d4ea1dd194164eb3e25b52419cd5404ccabdcc58` | same | yes |

All six output files were byte-identical between the two runs (every SHA-256 matched).

## Denominator and non-claim reconciliation

| Check | Required | Observed | Match |
|---|---:|---:|---|
| Pair rows | 1,471 | 1,471 | yes |
| Distinct observation endpoints | 1,091 | 1,091 | yes |
| XML declaration links | 9,517 | 9,517 | yes |
| ROM images | 7 | 7 | yes |
| Axis-storage descriptors | 577 | 577 | yes |
| Raw axis payload bytes available | 0 | 0 | yes |
| Decoded axis value observations | 0 | 0 | yes |
| Axis placement / pointer observations | 0 | 0 | yes |
| Calibration concepts | 0 | 0 | yes |
| Calibration lineage edges | 0 | 0 | yes |
| Calibration change events | 0 | 0 | yes |
| Promoted semantic rows | 0 | 0 | yes |

All 1,471 recognition candidates are `status = unresolved`, `comparison_orientation = symmetric`, `role_a = role_b = peer`, `is_target_proof = false`, `semantic_equivalence_asserted = false`, with no overall rank. `target_proof_candidates = 0` and `semantic_equivalence_asserted_candidates = 0`.

Graph totals: 33,771 nodes, 182,075 edges, 27,519 source records across 9 sources (9 available, 0 unavailable); 77,668 resolved references, **0 unmatched references**, 0 silently dropped; duplicate source rows preserved.

## Published outputs

Under `EVIDENCE/calibration_intelligence/pilot_wo90015/`, byte-identical to the run-1 output.

| File | Bytes | SHA-256 | Git blob SHA-1 |
|---|---:|---|---|
| `calibration_intelligence_bundle.json` | 10,067,888 | `6752043210e945117d1e6267a700804f22474ce3992c0e1dacaf28b348e610b2` | `e8506b3175ea7cc66d78c509b4355304756873e2` |
| `pilot_manifest.json` | 4,650 | `1ff0893352bf8f2683ef347342e146b29e3c6d1e05a7f56980ec7a0a665b65bd` | `616bcf8d9e4eff26e77bda43dd8a8be365874b29` |
| `graph/manifest.json` | 1,058 | `6be4a09275b2ecaeaf3d39d77bbf89f8746c8bb3f7076a40b44e5c6723a93b64` | `887ae23e96ae1bedbe2eaf1743a77cf9518efc15` |
| `graph/nodes.jsonl` | 55,357,101 | `baec1cfd0f5c7b193ce938c9bbf6bd595edf445bbac2447ec0d9791cd0caca70` | `c6a6c3414113b646c5f6cc29f34e3357390d2222` |
| `graph/edges.jsonl` | 63,935,461 | `071fb5009785d419165140447cfaf6f8d93a71822ed8b617fd87f6a1bf819894` | `50ff5bed90a162be004884abe6fda9cff136793e` |
| `graph/unmatched_references.jsonl` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` |

## Exclusions observed

No adapter or source-code change, no ROM scan, no new matcher, no ranking, no semantic promotion, no XML/Findings/definition edit, and no cohort expansion. The seven input ROMs were consumed only through the already-published WO90015 evidence artifacts.

## Remote readback

After publication all six outputs were fetched back from `origin/main`; their Git blob SHA-1 values matched the table above, and this report and the WO were read back as published.
