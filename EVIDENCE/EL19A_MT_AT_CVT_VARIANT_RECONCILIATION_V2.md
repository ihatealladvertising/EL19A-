# WO90145 — historical 8W83B reconciliation and fresh ROM verification (V2)

**Disposition: BOUNDED COMPLETE.** The four raw ROM inputs have now been freshly re-hashed from their current GitHub byte streams. The historical 8W83B count discrepancy is resolved to the extent supported by preserved evidence; unsupported legacy counts are explicitly retired rather than guessed.

## 1. Fresh raw-input verification

Each repository file was fetched in base64 form and decoded to its complete byte stream. Full-byte SHA-256 and length were independently checked; the FID ASCII strings were also located in the raw bytes at the offsets shown. All four hashes and lengths match the scanner run-30 input manifest.

| ROM | FID (verified offset) | MCU | Bytes | Fresh SHA-256 |
|---|---|---|---:|---|
| EL19A MT | 8CMCKRN5 (`0x13A98`) | SH705822N | 1,048,576 | bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a |
| EL13A CVT | 8CMCKRN5 (`0x13A98`) | SH705822N | 1,048,576 | 50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a |
| 8W83B AT | 8CMCDVN3 (`0x13A60`) | SH705822N | 1,048,576 | b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606 |
| EE310 MT | 4CMC2LPDA (`0x03A50`) | SH705520N | 524,288 | 680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f |

## 2. Source-pinned raw scanner run

Downloaded GitHub Actions run [#30 / 46814085758](https://github.com/ihatealladvertising/EL19A-/actions/runs/46814085758), artifact [sh7058-cross-rom-machine-exports](https://github.com/ihatealladvertising/EL19A-/actions/runs/46814085758/artifacts/15573005881).

- Artifact ZIP SHA-256: `393427570d48484681a1cf1a69301fdb7757919235af6b1fe3a1b838a5be035f` — independently matched.
- Pinned scanner commit: `7155a4ca9baf9389b0d153625a64fcb75f1c9daa`.
- Scanner source SHA-256 in artifact manifest: `9cafbc13a4390c8c41b6c0faecfdb0f3bf45c56f81fd0bcfc34bbf6dbbc62bc7`.
- 32 files / 52,876,600 expanded bytes; all 25 manifest outputs independently verified for size and SHA-256.
- The run includes the raw calls/helpers/tables TSVs for all four ROMs, the complete scan JSON and the cross-ROM relation JSON. Exact per-table file hashes and sizes are in the V2 JSON.

| ROM | Calls | Resolved | Helpers | Unique table bases |
|---|---:|---:|---:|---:|
| EL19A | 377 | 362 | 34 | 291 |
| EL13A | 377 | 362 | 34 | 291 |
| 8W83B | 376 | 360 | 34 | 290 |
| EE310 | 325 | 308 | 37 | 248 |

The scanner was not re-executed during this chat; the existing run-30 artifact was independently downloaded and integrity-checked. The four raw binary hashes, however, were freshly recomputed now.

## 3. Canonical 8W83B run-30 reconciliation

The pinned run-30 comparison JSON reports:

| Measure | Count | Correct interpretation |
|---|---:|---|
| Exact payload donor table bases | 250 | Unique 8W83B donor table bases with an exact SHA-256 + byte-length hit |
| Non-trivial exact payload bases | 155 | Subset of the 250 exact bases (>2 distinct byte values), not a differing-payload class |
| Relocated exact payload bases | 249 | Exact donor bases at a different address |
| Same-address exact payload bases | 1 | Exact payload at the same address |
| Same-address + shared-helper-kind bases | 14 | 1 identical + 13 differing payload |
| EL19A target bases with any exact payload hit | 260 | Target-side unique addresses; not the same denominator as donor-base counts |
| EL19A target bases without exact payload hit | 31 | 291 target bases minus 260 with an exact hit |

There are 1,050 exact target/donor relation pairs because one donor payload can map to multiple target addresses. Thus 250 donor bases, 260 target bases and 1,050 relation pairs are all valid but different cardinalities. They must not be substituted for one another.

The per-target primary-class rollup for the 291 EL19A table records is: 1 same-address identical, 13 same-address differing, 247 relocated exact as primary class, 30 same-geometry differing as primary class, 0 no-relation rows. Twelve of the 13 same-address-differing target rows also have an exact payload match at another donor address; the primary class preserves the same-address difference rather than hiding it behind relocation.

## 4. Why the historical 250 / 155 / 101 line was wrong

The original `CONTROL/WO70019_PAYLOAD_RECONCILIATION.tsv` has 281 8W83B rows:
- 95 were labelled `exact_match`;
- 155 were labelled `same_geometry_differing_payload`;
- 31 were `no_match`.

All 155 rows in the purported differing-payload class have equal target and donor payload SHA-256 values. The additive corrected derivative `CONTROL/WO70019_PAYLOAD_RECONCILIATION_CORRECTED_2026-11-30.tsv` therefore correctly reclassifies them as exact. Its 8W83B rows are 250 exact + 31 no-match, with 210 distinct target addresses and 251 distinct donor addresses. The one same-address exact row is at `0x10AF4`; the other 249 exact rows are relocated.

Therefore:
- **155 is not a same-geometry-differing count** in the corrected workbench data; it is the non-trivial exact-payload subset and also the count of equal-hash rows that the original TSV mislabelled.
- **101 no-match is not supported** by the preserved 8W83B row-level data. Both the corrected workbench relation export and the run-30 scanner target-base comparison show 31 unmatched target objects, though their row populations differ.

## 5. Other legacy summaries

- The older scanner documentation's 253 exact / 158 non-trivial is superseded by the source-pinned run-30 result of 250 / 155. No older per-row export survives to map the three-count difference.
- The workbench prose's 1 same-address identical / 4 same-address differing / 258 relocated exact / 30 unmatched is a different 293-object workbench comparison generation. Its row-level diff export is absent. Run-30 records 14 same-address+helper-kind bases (1 identical, 13 differing), 249 relocated exact donor bases and 31 target bases without an exact payload match. These should remain separately attributed.
- The current main-branch comparison JSON reports 252 / 157 but differs from the downloaded run-30 artifact version and is not the file pinned by that artifact's manifest. It is excluded from the canonical run-30 totals. The earlier V1 matrix used that later/unpinned source generation and is marked superseded for run-30 count claims.

## 6. Disposition and boundaries

The raw inputs are freshly verified; the historical run-30 raw per-call/per-table outputs are source-pinned and all artifact members pass integrity checks; the 8W83B count discrepancy is reconciled as far as the surviving row-level evidence allows. Legacy counts with missing row exports are explicitly marked unreproducible rather than fabricated.

No ROM, scanner source, LST, calibration XML, M4R master, or existing scanner evidence file was modified. No transmission-control semantics are inferred from payload relationships.

**WO90145 acceptance: BOUNDED COMPLETE.**