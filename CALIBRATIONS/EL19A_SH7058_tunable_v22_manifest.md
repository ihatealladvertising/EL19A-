# EL19A SH7058 Tunable V22 — ETC/pedal axis and table promotion

**Status:** CI_VALIDATED — pinned-target V22 XML audit, exporter regression tests, work-order registry and inbound-reference audit all passed.
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB.
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a

## Promotion result

- Parent: V21 XML blob `a1ca96459a5a917c4e37c00214011d9ffdba3e0f`.
- Batch-solve TSV blob: `38199a7cfa18bc5150c5fd255366b48524ae374f`; Population-B census blob: `616ee5a80b7dfd826decac275b33e394b2b58ef4`.
- **42 of 91** still-raw explicit Population-B axis slots were reconciled and promoted, across **32 distinct existing table roots**.
- Six static-grid overlaps remain separately documented; they are not counted in the 42 explicit-address slots.
- Added all **12 requested active ETC/pedal roots**: 0x10226, 0x10CE2, 0x12A6E, 0x12D38, 0x10246, 0x12A8E, 0x12BDE, 0x12B9E, 0x10D7A, 0x10D1A, 0x0FF60, 0x12B3E.
- All 362 V21 root addresses are retained. No V21 root was removed.
- V22 totals: **374 roots, 384 nested axes, 758 inline scaling nodes**.

The prompt describes the batch axis tranche as spanning “33+ tables”. The exact address join of the 42 slots yields 32 distinct pre-existing table-root addresses. This exact join count is retained rather than rounded up.

## Axis scaling decisions

- APS query vectors are displayed as normalized APS internal counts, not pedal percent.
- Curved pedal-demand query vectors are displayed as internal demand counts, not percent.
- The QH0 signed-centred vectors use the existing V21 (x-32768) raw signed-offset scaling.
- The throttle-flow potential query vectors reuse the existing same-architecture V21 percent scaling.
- The paired TVO query vectors use a provisional (0.025) degree/count mapping, labelled [P] and tied to the batch's (sim0.025) degree/count range note.
- Other query domains remain raw and include their query RAM/source in the axis label.

## Added definitions

- Pedal progressivity B branches and trustful mirrors: 0x10226, 0x10CE2, 0x12A6E, 0x12D38.
- Q15 APS multiplier and mirror: 0x10246, 0x12A8E.
- Mirror throttle-flow vectors: 0x12BDE, 0x12B9E.
- Q12 barometric factor: 0x10D7A.
- Low transient-gain branch: 0x10D1A.
- Active-path all-zero auxiliary curve, retained non-tunable: 0x0FF60.
- Mirror pedal-ratio upper envelope: 0x12B3E.

M4R-quarantined existing classifications are preserved. No M4R-only scaling or symbol is imported as target proof. New consensus labels keep their provisional status; Q15/Q12 scales are derived from target arithmetic.

## Files

- `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`
- `CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json`
- `CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.json` and `.md`
- `EVIDENCE/EL19A_V22_POPB_42_AXIS_SLOT_RECONCILIATION_V1.tsv`
- `EVIDENCE/EL19A_V22_ADDED_ACTIVE_ETC_PEDAL_TABLES_V1.tsv`

## Validation

The XML passed the local tag-balance/entity preflight. The package contains 374 unique top-level addresses, 384 axis children and 758 inline scaling elements. All 42 explicit Pop-B slots and all 12 table geometry/axis entries reconcile. Every untouched V21 root block and all original root headers and root-Z scaling tags are byte-identical. Pinned-target XML audit, exporter regression, work-order registry, inbound-reference audit and package readback passed; see the machine-readable manifest and `CONTROL/WO90267.md` final closure.
