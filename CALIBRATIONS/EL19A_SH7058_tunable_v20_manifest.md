# EL19A SH7058 Tunable V20 — Axis and Q0.16 Integration

**Status:** CI-validated on main; V20 target XML audit, 27/27 exporter tests and work-order registry validation passed.

- Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Source V19 XML blob: `298ae400e65e28c5b93fc052a8fae1bfcb9b3835`
- Source V19 reader-source blob: `0a043ea1c5f2a1646b8c95aff1e7c46f709fa51b`
- V20 XML blob: `f6b1921aabe2aa1dd1e5459e9d226f7782ecf748`
- V20 reader-source blob: `daf5945cc2e39a4d7f4b56615b4858adeaf05dac`

| Measure | V19 | V20 |
|---|---:|---:|
| Calibration roots | 356 | 362 |
| Child axes | 365 | 372 |
| Inline scaling elements | 721 | 734 |
| Raw-scaled roots | 329 | 333 |
| Non-raw-scaled roots | 27 | 29 |
| Raw-scaled axes | 275 | 271 |
| Non-raw axes | 90 | 101 |

V20 adds six roots and seven axes; updates 13 existing roots; applies five existing-axis display conversions plus six physical axes on new roots; changes exactly two Z scalings (0x10286 and 0x108B4) to dimensionless Q0.16 fractions.

V19 XML and reader source remain immutable. The full per-object rationale and residual boundaries are in the V20 integration evidence report.

V20 validation run: `48433917174` (`c54feeeb6a1dccdf4c1772d44bf4066afbe98c93`). `xml-audit`: valid=True, errors=0, swapped=0, unresolved=0, duplicate axis names=0; 140 axis orientations consistent and 222 unverified (including static-grid / no-storage domains). RomRaider exporter regression: 27/27 pass. Work-order registry: pass.
