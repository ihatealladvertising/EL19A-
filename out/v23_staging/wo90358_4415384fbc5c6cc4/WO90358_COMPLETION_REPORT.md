# WO90358 V23 Completion Report — EL91A Calibration Deferred

- **Target ROM:** `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **Pinned V22 baseline (byte-identical, untouched):** `EL19A_SH7058_tunable_v22.xml` (SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`)
- **Normalizer deterministic run ID:** `4415384fbc5c6cc4`
- **Staging XML:** `EL19A_SH7058_tunable_v23.preview.xml` (SHA-256 `1594a6c9a43180f8c96acdce9eee7a41e6ef1b98ed9079bd6e3a910476145e8a`)
- **Validation:** `passed=True`; `xml_valid=True`; `errors=0`

## Status
- Repository-side WO90366 wiring and V23 staging generation are complete.
- EL91A expected-positive package / unified NCFC index are not present; EL91A calibration and fingerprint promotion are explicitly deferred (no EM43A substitution).

## WO90366 findings wired
- New target-local 16x1 UWORD BE placement `0x10AA4` (32 bytes, raw values verified from target ROM; reuses 0x10A84 static grid).
- New raw target scalars `0x87C6` (one-pole filter coefficient 26/256), `0x8811` (weighted-update selector/depth = 4), `0x88CE` (per-channel injector judgement threshold = 0x08 << 7).
- Provisional operand ledger only: `0x8307`, `0x830B`, `0x8578`, `0x8E64` (not emitted as tunable XML scalars).
- Trace correction: `sub_5425C` writes `FFFF15C8+2*ch` (and `FFFF1D66+2*ch`), not `FFFF119C+2*ch`; producer of `FFFF119C+2*ch` remains unresolved.
- Ignition `x-64` spark-degree scaling flagged unproven on `0x09B2E`/`0x09C2E`/`0x09DAE`; V23 preview presents raw UBYTE and preserves axes, 16x16 geometry and bit-7 P00 corner semantics.
- `0x0FEE0` kept as raw 64x1 UWORD with internal-level/target-shaping annotation (not a proven MAF transfer); `0x10A84` annotated as sibling of `0x10AA4`.

## Outputs
- `EL19A_SH7058_tunable_v23.preview.xml`
- `promotion_delta.tsv`
- `promotion_ledger.tsv`
- `rejection_quarantine_ledger.tsv`
- `fingerprint_match_report.tsv`
- `consumer_object_crosswalk.tsv`
- `EL91A_tool_calibration_report.json`
- `build_manifest.json`
- `validation_report.json`
- `wo90366_reconciliation.json`
- `change_summary.md`

## Boundaries
- V22 and CALIBRATIONS/ were not modified. All outputs are staging-only.
- Physical units, tunability intent, `FFFF119C` producer and fingerprint/NCFC matches remain unresolved where documented.
