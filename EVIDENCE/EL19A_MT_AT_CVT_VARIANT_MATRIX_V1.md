> **SUPERSEDED FOR CANONICAL RUN-30 COUNTS:** This V1 report and its companion TSV were assembled from a later main-branch scanner-export generation whose comparison JSON does not match the source-pinned run-30 Actions artifact. Use `EVIDENCE/EL19A_MT_AT_CVT_VARIANT_RECONCILIATION_V2.md` and `.json` for freshly verified input hashes, canonical 8W83B counts, and historical count disposition. V1 is retained as an earlier exploratory matrix; do not use its 252/157 totals or per-target primary rollup as run-30 facts.

# EL19A MT / AT / CVT table inventory reconciliation — V1

**Result:** row-level reconciliation of the pinned scanner exports. Semantic variant interpretation remains provisional.

## ROM identity

| ROM | FID | MCU | Bytes | SHA-256 |
|---|---|---|---:|---|
| EL19A MT | 8CMCKRN5 | SH705822N | 1,048,576 | bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a |
| EL13A CVT | 8CMCKRN5 | SH705822N | 1,048,576 | 50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a |
| 8W83B AT | 8CMCDVN3 | SH705822N | 1,048,576 | b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606 |
| EE310 MT | 4CMC2LPDA | SH705520N | 524,288 | 680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f |

Hashes and lengths match the committed scanner export manifest; no fresh raw-binary re-hash was performed in this execution.

## Per-donor scanner crosswalk

| Donor | Exact payload | Non-trivial exact | Relocated exact | Same-address + helper kind | Same-address exact |
|---|---:|---:|---:|---:|---:|
| EL13A | 259 | 162 | 3 | 293 | 256 |
| 8W83B | 252 | 157 | 251 | 14 | 1 |
| EE310 | 191 | 98 | 191 | 0 | 0 |

These are scanner relation counts by donor table base, not a mutually exclusive partition of target tables. The TSV retains one primary target/donor class and all additional candidate relations.

## Workbench population reconciliation

Separate corrected workbench TSV: 2697 rows across a broader multi-ROM population.
- 8W83B: 281 rows; 250 exact_byte_match=yes; 210 distinct target addresses; 251 distinct donor addresses.
- EL13A: 282 rows; 257 exact_byte_match=yes; 210 distinct target addresses; 258 distinct donor addresses.
- EE310: 288 rows; 188 exact_byte_match=yes; 220 distinct target addresses; 189 distinct donor addresses.

Historical WO70019 prose reports 8W83B 250 exact / 155 same-geometry differing / 101 no-match; scanner documentation retained another historical run (253 exact, 158 non-trivial). The current committed scanner comparison JSON reports 252 exact (157 non-trivial), including 251 relocated exact. The corrected workbench relation TSV is another distinct population. These counts cannot be merged: scanner revision, table-base population, helper/geometry variants, duplicate handling and relation-vs-object counting differ. The older 258 relocated / 30 unmatched workbench headline is not treated as current canonical evidence.

## Per-target primary classification

| Donor | Same-address identical | Same-address differing | Relocated exact | Same geometry differing | No match |
|---|---:|---:|---:|---:|---:|
| EL13A | 256 | 37 | 0 primary (3 additional exact-relocation relations) | 0 | 0 |
| 8W83B | 1 | 13 | 249 | 30 | 0 |
| EE310 | 0 | 0 | 192 | 101 | 0 |

This is the matrix's exclusive primary class assignment for each of 293 EL19A geometry records per donor. Additional donor-candidate rows preserve multiple exact-payload and same-geometry matches; they are not counted again in the primary-class columns. The scanner crosswalk JSON's exact-payload totals (259 / 252 / 191) are separate donor-table relation totals, so they need not equal the sum of primary classes.

## Variant interpretation

- EL13A has the same FID and MCU as EL19A. Same-address differing payloads are the strongest MT-versus-CVT comparison population, but do not prove CVT causation.
- 8W83B is same MCU family but different FID and relocated table layout. Same-address/shared-helper and relocated exact-payload relations remain separate.
- EE310 is a 512-KiB older SH705520N image. Its relocated payload matches support conservation hypotheses, not direct symbol/axis transfer.
- No clutch, gear, dashpot, rev-hang or transmission-control meaning is assigned from differences alone. These require target-side caller/query/consumer evidence.

## Reproducibility and limitations

- Every row includes target/donor address, helper kind, call PCs, geometry, byte extent and payload SHA-256; the pinned ROM plus extent and digest is the stable payload reference.
- Multiple candidates remain explicit; no best-match is silently selected.
- Full source and export blob pins are in the JSON artifact.
- No ROM, LST, scanner source, V6/V7 XML, strict v10, M4R master tree or prior output was modified.
