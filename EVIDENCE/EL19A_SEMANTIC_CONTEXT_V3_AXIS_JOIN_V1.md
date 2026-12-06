# EL19A V3 axis-query resolver — actual-ROM audit

- Target SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- ROM size: 1048576 bytes
- Snapshot block copies (binary detector + pinned map): 24
- Pinned snapshot map status: available
- Pinned snapshot map source rows: 24
- Exact reader rows attached to extracted lookup calls: 118
- Target exact register rows: 120
- Target supplemental rows not represented as helper calls: 2
- Non-target XML-only source rows excluded: 2
- Target rows not attached to lookup calls: 2
- Helper crosswalk exact-key rows matched (target only): 120
- Helper crosswalk source-only rows excluded: 2
- Helper crosswalk exact-key rows unmatched: 0
- Multiplier counts (target rows only): `{"1": 83, "16": 13, "4": 9, "unresolved": 15}`
- Axis register status: available
- Helper crosswalk status: available
- Evidence boundary: target-hash-pinned static reader/query context; no physical-unit promotion.
