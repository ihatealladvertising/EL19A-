# Nissan exemplar-driven definition proposals

## Goal

Reuse completed definitions as cross-ROM exemplars so a new scan can recognize recurring calibration roles instead of beginning from a blank definition each time. The pipeline combines saved workbench scan catalogues with exact-FID XML table rows, then links a target table to a source definition by its surrounding ordered helper-call structure—not by matching addresses, names, or payload values.

This is an additive proposal layer. It does not change the ROM family-component algorithm, source catalogues, crosswalk, workbooks, or release XML.

## Current repository inputs

`tools/build_nissan_exemplar_index.py` consumes:

- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/scans/*.catalogue.json` for helper calls, candidate geometry, axes, and caller context;
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv.gz` for definitions linked to a source image by exact decoded-ROM FID;
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json` for candidate-component context.

The builder joins a definition to a scan only on the linked decoded-ROM SHA-256 and exact table address. Its exported corpus size is computed from these inputs; this repository does not contain the separate 782-family / 1,410-exemplar / 101-axis-template / 2,222-co-occurrence library, and this index does not claim to reproduce those figures.

## Matching and transfer rules

1. A function fingerprint is the ordered sequence of helper kind, element type, and axis types. Addresses, function names, table names, and table values are excluded. Function starts are grouping aids only: `cfg_function_start` is preferred; otherwise `caller_start_candidate` is retained as a heuristic boundary.
2. A target function is compared only with saved exemplars from the same declared processor family. If the target SHA is in the family index, same-component exemplars are preferred for proposals; other components never contribute to a multi-ROM consensus for that target. A table role maps by its call slot in an exact matching function fingerprint.
3. A definition lead requires exact source-ROM identity and address binding in the crosswalk, plus matching definition/call element type and dimensions. Target geometry conflicts, source ambiguity, or geometry exceptions prevent a transfer proposal.
4. Names are attached as consensus only when at least two distinct source ROMs agree. A lone unique name is retained as a single-exemplar lead. Conflicting names remain conflicts.
5. Source axis declarations are exposed as hints only. Target axis addresses, counts, and geometry remain sourced from the target scan; donor axis addresses, values, names, and scaling are not copied.
6. Every match is marked `transfer_applied: false`, `target_proof: false`, and `semantic_equivalence_asserted: false`. Preview XML remains raw by default. `--allow-provisional-donor-names` opts into a provisional name only; it never opts into donor scaling.

## Workflow

Build the index outside the canonical evidence tree, then pass its printed SHA-256 pin into the context-aware scan:

```powershell
python tools/build_nissan_exemplar_index.py --out out\nissan_exemplar_index.json.gz
```

Use the `index_path` and `index_sha256` values printed by that command:

```powershell
python tools/context_aware_scantool.py --rom path\to\target.bin --profile SH7058 --out-dir out\target-scan --exemplar-index out\nissan_exemplar_index.json.gz --expected-exemplar-index-sha256 PASTE_INDEX_SHA256_HERE
```

The scanner writes `exemplar_matches.json` and summarizes the results in `evidence_dossier.json`. Feed that match artifact to the preview exporter:

```powershell
python tools/romraider_xml_export.py --catalogue out\target-scan\catalogue.json --exemplar-matches out\target-scan\exemplar_matches.json --out-dir out\target-preview --stem target
```

This produces raw placeholder names by default. To preview only agreed or unique exemplar names as provisional labels, add `--allow-provisional-donor-names`. The emitted table keeps `Raw_*` scaling, and the provenance artifact identifies exemplar-derived names.

## Review signals

Inspect `exemplar_matches.json` before using any proposed label:

- `geometry_status: exact_slot_geometry` means target/helper geometry agrees with the linked source table definition; it does not prove semantic equivalence.
- `no_exact_definition_geometry` means the function role matched but the slot geometry did not support a definition transfer.
- `target_geometry_conflict` and `ambiguous_source_roms` are abstentions, not invitations to choose a nearest result.
- `name_consensus` requires agreement from at least two distinct source ROMs. `name_lead` is a weaker, single-name lead.
- `axis_hints` preserve donor source references and are never applied to target axes.

This is sufficient to let repeated function/table structure do useful matching work without requiring an end-to-end actuator trace for every table. It remains a structural proposal mechanism; physical behavior, units, scaling, and semantic role need their own target-side evidence before promotion.
