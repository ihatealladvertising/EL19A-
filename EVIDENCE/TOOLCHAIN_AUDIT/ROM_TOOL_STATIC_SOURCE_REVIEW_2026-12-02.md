# ROM-tool source architecture review — 2026-12-02

**Source basis:** 44 non-test Python files under `tools/`, read directly from repository `main`. Each source identity and path is preserved in `REPO_CODE_AND_TEST_SURFACE_2026-12-02.tsv`; the current workflow compile/invocation evidence is in `ROM_TOOL_CURRENT_ACTIONS_COVERAGE_2026-12-02.tsv`.

## Static shape

| Shape | Count |
|---|---:|
| CLI entrypoints using argparse flags | 36 |
| Non-argparse script wrappers with `__main__` | 3 |
| Reusable support/library modules without `__main__` | 5 |
| Total non-test Python tools | 44 |

## Tool families

**ROM loading, discovery and cross-ROM scanning**
- `sh705x_rom_loader.py`, `sh7058_cross_rom_scanner.py`, `sh705x_discovery_v2.py`, `cross_rom_axis_reader.py`, `rom_access_indexer.py`.

**Nissan/SH705x workbench and family index**
- `nissan_sh705x_workbench.py`, `nissan_sh705x_dossier.py`, `nissan_rom_family_index.py`, `run_nissan_rom_family_index.py`, `masterrom_application_context.py`.

**ROMRaider, XML and A2L**
- `romraider_ref_index.py`, `romraider_xml_export.py`, `romraider_scalar_alignment.py`, `a2l_address_order_audit.py`, `a2l_function_anchors.py`, `a2l_structural_matcher.py`, `target_compu_method_verifier.py`.

**EL19A calibration evidence, reconciliation and Stage 3**
- `analyze_el19a_el13a_diff.py`, `el19a_calibration_coverage_build.py`, `el19a_register_absent_reconcile.py`, `el19a_release2_triage.py`, `el19a_semantic_evidence_join.py`, `el19a_stage3_crossmatch.py`, `el19a_trace_cohort_build.py`.

**Reader trace and static-flow**
- `build_static_indices.py`, `export_reader_trace_batch.py`, `export_reader_trace_static_flow.py`, `reader_trace_graph.py`, `reader_trace_helper_profiles.py`, `reader_trace_indexer_adapter.py`, `reader_trace_listing_source.py`, `reader_trace_pipeline.py`, `reader_trace_static_flow_adapter.py`, `sh705x_semantic_context.py`.

**Other focused engineering tools**
- `build_mr18_table_cohort.py`, `extract_diagnostic_rosetta.py`, `osiris_rom_inspector.py`, `run_golden_corpus_validation.py`, `sh705x_investigation_generator.py`, `uprev_live_sci_port.py`, `validate_address_registry.py`, `wo_legacy_metadata_backfill.py`, `wo_registry.py`.

## Dependencies and runtime

- The first-pass top-level import scan found only Python standard-library modules and internal project imports (`tools` / `lib`) across the 44 source files. No third-party package imports were identified.
- The five current GitHub Actions workflows use Ubuntu and Python 3.11; none installs third-party Python packages. Root-level `requirements.txt`, `pyproject.toml` and `setup.py` were not found in the audited tree.
- This does not establish that all optional/dynamic paths are dependency-free. A later AST/dependency pass should inspect dynamic imports, subprocess invocations and platform branches.
- The local IDA/SH3B plugin, any Windows-only adapters and the actual E: corpus are outside this static import audit. WO70125 covers their availability.

## Workflow execution versus source presence

Only 28/44 tools are explicitly byte-compiled in the five latest successful current-workflow logs sampled. Nine are explicitly invoked as `python3 tools/...py` in those runs. Some modules are imported or called indirectly, so the row-level current Actions matrix deliberately records only explicit compile/invocation evidence. Absence from that sampled log set is not proof of no earlier/local execution.

## Caveats

This is source-text static triage, not a full Python AST, call-graph or file-I/O trace. It identifies entrypoint shape and tool family; it does not yet list every CLI default, required file, side effect or output contract. That is a separate small module.