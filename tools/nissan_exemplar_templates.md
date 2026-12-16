# Nissan exemplar-driven definition proposals

## Goal

Reuse completed definitions as cross-ROM exemplars so a new scan can recognize recurring calibration roles instead of beginning from a blank definition each time. The pipeline combines saved workbench scan catalogues with exact-FID XML table rows, then links a target table to a source definition by its surrounding ordered helper-call structure—not by matching addresses, names, or payload values.

This is an additive proposal layer. It does not change the ROM family-component algorithm, source catalogues, crosswalk, workbooks, or release XML.

## Automatic exemplar selection in `auto_define_rom`

The unified Nissan KB also ranks donor ROMs for each target using lightweight identity metadata: engine family, exact engine code, aspiration, cylinder count, processor profile, and model-year proximity. The result is returned as `exemplar_selection`, including the primary donor, scores, reasons, and the full ranked source list. Ranking changes donor evidence priority; it does not discard lower-ranked sources.

The M4R A2L/S19 pairs are now ingested through the EMS3110 loader as calibration evidence. M4R is explicitly preferred for EL19A, reflecting the chosen golden exemplar, while a VQ/V6 target naturally ranks matching VQ/V6 donors higher. M4R's EMS3110 address space and axes are not treated as SH705x addresses or global SH705x axis consensus. Existing hard compatibility rules, including NA/FI semantic exclusions, remain in force; a high similarity score is not permission to transfer an incompatible definition.

Selection is a transparent heuristic, not a learned model or semantic proof. Missing metadata is neutral, and all available compatible donors can still contribute evidence. The separate optional function-index matcher continues to require matching processor structure and its existing component/geometry safeguards.

## Current repository inputs

`tools/build_nissan_exemplar_index.py` consumes:

- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/scans/*.catalogue.json` for helper calls, candidate geometry, axes, and caller context;
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv.gz` for definitions linked to a source image by exact decoded-ROM FID;
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json` for candidate-component context.

The builder joins a definition to a scan only on the linked decoded-ROM SHA-256 and exact table address. Its exported corpus size is computed from these inputs; it is a distinct function-role index and does not reproduce the template-library counts.

The separate metadata-level template library is now pinned under `EVIDENCE/NISSAN_TEMPLATE_LIBRARY_V0_1/`, with its source archive at `upload/nissan_template_library_v0_1.zip`. It contains 782 name families, 1,231 name/geometry variants, 1,410 strict payload occurrences, 101 exact static-axis vectors with 2,720 source occurrences, and 2,222 same-ROM co-occurrence pairs. `lib/romtool/nissan_template_library.py` validates every manifest-pinned input/output hash before the KB uses it.

This library is distinct from the ordered function-role index described above. Exact target payload + geometry matches, restricted to the same processor family, can provide a provisional table name in full mode. An exact target axis-vector + role match can provide a provisional axis name only when the target axis is linked to a target table that independently matches the same donor table-name family by exact payload hash and geometry, and the donor axis occurrence belongs to that same family. Axis-vector matches with only unrelated donor table families, without an exact target table match, or with conflicting table/axis names abstain. These leads never enter `target_verified_semantics` or SH7058 consensus. Table scaling and axis values, addresses, units and conversions are not copied from the library: the strict payload records do not contain a complete round-trip table scaling definition, and exact axis matches use values read from the target ROM. The separate `.template_library_matches.json` report retains ROM/XML/address provenance, scaling variants, and axis-vector/co-occurrence context. Co-occurrence counts are contextual priors, not independent votes.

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

The Nissan auto-definer loads the pinned template library when rebuilding its KB. To generate a separate, provenance-rich exact-match report and expose eligible name-only leads in full mode:

```powershell
python tools/auto_define_rom.py "VERSA f501.bin" --out-dir out\el19a_template_library --stem EL19A_library --mode full --rebuild-kb
```

Review `<stem>.template_library_matches.json` before relying on any donor label. Exact axis-vector matches remain donor context unless the same exact table-family gate is satisfied; any emitted axis label is explicitly provisional and name-only. The report does not authorize donor axis scaling, units, breakpoints, or addresses.

## Review signals

Inspect `exemplar_matches.json` before using any proposed label:

- `geometry_status: exact_slot_geometry` means target/helper geometry agrees with the linked source table definition; it does not prove semantic equivalence.
- `no_exact_definition_geometry` means the function role matched but the slot geometry did not support a definition transfer.
- `target_geometry_conflict` and `ambiguous_source_roms` are abstentions, not invitations to choose a nearest result.
- `name_consensus` requires agreement from at least two distinct source ROMs. `name_lead` is a weaker, single-name lead.
- `axis_hints` preserve donor source references and are never applied to target axes.

This is sufficient to let repeated function/table structure do useful matching work without requiring an end-to-end actuator trace for every table. It remains a structural proposal mechanism; physical behavior, units, scaling, and semantic role need their own target-side evidence before promotion.

## Target-trace feedback loop

The auto-definer can feed target-confirmed roles back into the exemplar KB without editing a protected calibration XML. `EVIDENCE/EL19A_TARGET_FEEDBACK_V1.json` is pinned to both the decoded EL19A ROM SHA-256 and the V22 source XML SHA-256. A KB rebuild validates those pins, each table's geometry, and the referenced axis extents before promoting the six traced EL19A rows. Target-specific query vectors are forced to raw scaling and are applied only to the pinned ROM; the calibrated table definitions can still contribute as EL19A exemplar evidence on later targets.

The first iteration regenerates a preview with:

```powershell
python tools/auto_define_rom.py "VERSA f501.bin" --out-dir out\el19a_feedback_loop_02 --stem EL19A_feedback_round2 --mode full --flow-mode cfg --rebuild-kb
```

For each loop, compare the emitted XML and provenance against the trace, add only evidence-backed role/axis corrections, rebuild, and run a separate similar-ROM holdout. A holdout exemplar match remains provisional—not target-verified—and names/categories must omit source-specific addresses and RAM variables. Track target-supported table roles, correct axes, raw-versus-scaled decisions, false promotions, and unresolved candidates; table count or a higher label count alone is not coverage. The initial six-row feedback is trace evidence for lookup/curve use, not proof of physical endpoint or engineering units.
