# EL19A V23 M4R A2L + XDF cell cross-reference

Generated from the pinned EL19A target ROM, V23 XML, both M4R relational A2L exports, and the existing 19BE2A XDF-to-EL19A bridge.

## Scope and source identity

- Target ROM: `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, decoded size 1,048,576 bytes.
- V23 XML: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, 431 root tables decoded from the binary.
- M4R-746 A2L: `RD9A0200_INV.A2L`, SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`.
- M4R-712 A2L: `RD96C000_INV.A2L`, SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`.
- M4R relational export: 12,405 characteristics and 574 AXIS_PTS across both A2Ls; raw payload and each characteristic's own axis references are retained in the ledger.
- XDF: `19BE2A.xdf` donor bridge, Git blob SHA `ec96ed721a49d6d100cf9f5fbc0f9c8273914119`; the existing bridge contributes 7 target-address anchors.

## What was decoded

Every V23 root object has its entire raw cell vector decoded from the 1 MiB target binary using the XML's storage address, element width, and big-endian byte order. The ledger also stores each table's declared axes and their raw target-ROM breakpoint values. No XML scaling was applied to the stored raw vectors; formula/conversion evidence remains separate.

The M4R relational ranking includes 11,207 target/donor candidate rows over 280 target addresses. Each table row carries the top three ranked M4R candidates, donor raw values, donor physical values, source variant, conversion, function references, and the candidate's own A2L axis points. The donor byte order is retained rather than compared as literal byte strings to the target.

## Candidate elimination counts

| Measure | Result |
|---|---:|
| V23 root tables decoded | 431 |
| Root objects with M4R ranking rows | 280 |
| M4R target/donor rank rows | 11,207 |
| Rank rows: geometry only | 7,608 |
| Rank rows: geometry + payload available | 3,555 |
| Rank rows: Pearson ≥ 0.990 | 43 |
| Rank rows: normalized 16-bin exact | 1 |
| Best candidate per target: T4 value-shape only | 31 |
| Best candidate per target: T2 donor conflict | 2 |
| Best candidate per target: weak/unresolved | 247 |

The existing relational triage identifies 44 strong value-shape rows across 14 addresses, but none had an exact compatible raw-axis match or a high axis-shape-only match to the same characteristic's own declared axis. Several apparent matches are therefore process-of-elimination leads rather than symbol identities. In particular, monotonic 8-cell vectors can correlate above 0.99 with unrelated M4R curves; datatype width, physical axis, and target query context must be considered before promoting them.

## XDF coverage

The seven target anchors are carried in the ledger. One is the exact 0x0A552 main fuel-compensation scaling equivalence; three are ignition trim structural leads; and three retain the unresolved misfire-threshold versus knock-slice naming conflict. The XDF contains many more donor definitions, but without its paired donor ROM image only these existing target crosswalk anchors are currently usable for target-side comparisons. No new XDF value transfer was inferred here.

## Title-prefix normalization

The V23 XML already contained 31 M4R-hypothesis title tags. For 23 of those, the title text maps unambiguously to an exact symbol spelling in the M4R A2L index. The XML edit prefixes those exact symbols (for example, `Ctp_...`) ahead of the unchanged existing title and hypothesis marker. The ledger carries the full M4R-712 and M4R-746 characteristic record, raw values, conversions, description, function references, and own axis values for each prefixed symbol. At this pass, the 431 titles divide into 23 prefixed exact M4R symbols, 63 pre-existing symbol-style prefixes from other evidence sources, and 345 objects still without a defensible symbol prefix; the latter are kept unmapped rather than assigned arbitrary A2L names. Across the 280 ranked target addresses, the best candidate tier is T5 weak/unresolved for 247 addresses, T4 value-shape-only for 31, and T2 donor-conflict for 2. Two additional T3 rows appear among alternatives but are not the top-ranked result for a target. This is a title-format normalization only: it does not promote confidence, change a table description, transfer donor units/scalings, or modify axes/cell values. Existing Nissan-style symbols from other evidence sources and unresolved candidates were left intact.

## Interpretation rules

1. An A2L characteristic's own `AXIS_PTS_REF` is compared to the target table's declared axis; no unrelated donor axis is borrowed.
2. M4R-712 and M4R-746 corroboration is recorded as two variants of related M4R calibration lineage, not as independent target proof.
3. Raw target cells are big-endian; M4R source cells use the source byte order declared by the relational export (little-endian for these donor binaries). Numeric values, data widths, conversions, and axes are compared separately.
4. Pearson correlation and normalized 16-bin similarity are candidate-ranking signals. They are not sufficient alone to assign a Nissan symbol.
5. All unresolved/weak rows remain in the ledger; no missing symbol is invented.

## Files

- `EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.tsv`: one row per V23 root object, with full target cell arrays, target axes, XDF anchor (where available), top three M4R candidates including donor cell/axis values, and source A2L payloads for every symbol prefix already attached to a title.
- `EL19A_8CMCKRN5_curated_v23.xml`: only the exact M4R Nissan symbol prefixes described above were added to the beginning of those existing hypothesis titles.
