# EL19A SH7058 Tunable V20 — Axis and Q0.16 Integration

**Status:** Structurally validated and remotely read back; exporter regression / full xml-audit remain pending.

- Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Source V19 XML blob: `298ae400e65e28c5b93fc052a8fae1bfcb9b3835`
- Source V19 reader-source blob: `0a043ea1c5f2a1646b8c95aff1e7c46f709fa51b`
- V20 XML blob: `f6b1921aabe2aa1dd1e5459e9d226f7782ecf748`
- V20 reader-source blob: `e21968e173b858157d170f1c6bf4f8f272649fa8`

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