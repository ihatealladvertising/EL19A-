# WO70126 — Core ROM Tool CLI and I/O Contract Audit

**Generated:** 2026-12-02
**Work order:** WO70126 (Worker 1)
**Method:** Python AST only (no imports or execution of audited tools).

## Summary

- Tools audited: 10
- Total argparse arguments: 223
- TSV rows: 224 (one per argument; callable-only tool gets one tool-level row)

## Per-tool contracts

### sh705x_rom_loader.py

- Source: `tools/sh705x_rom_loader.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `04b272ae3fd0a315b4d6e646cbf16f6f342eb4ac`
- File SHA-256: `5de50ac54d07f31c8dde0a4d05ed6cd484772b062b65aff63094144b8957d884`
- File bytes: 19572
- `__main__` guard: False
- CLI kind: callable-only (no __main__ guard)
- Argparse arguments: 0
- Imports: osiris_rom_inspector.decrypt_osiris_rom, osiris_rom_inspector.is_osiris_rom, pathlib.Path, re, struct, tools.osiris_rom_inspector.decrypt_osiris_rom, tools.osiris_rom_inspector.is_osiris_rom, typing.List, typing.Optional, typing.Tuple, zipfile
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: False
- Path anchor: unknown
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

### sh7058_cross_rom_scanner.py

- Source: `tools/sh7058_cross_rom_scanner.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `4242d4792b0b721d54cc3bc795d54865de5f8669`
- File SHA-256: `b2f72d039be94ab79755e227fd3da6aa22d810940f7c0cb43d44da1e02eb3f15`
- File bytes: 29739
- `__main__` guard: True
- CLI kind: argparse
- Argparse arguments: 6
- Imports: argparse, collections.Counter, collections.defaultdict, csv, hashlib, json, lib.romtool.processors.sh705x.HelperSpec, lib.romtool.processors.sh705x.extract_helper_calls, lib.romtool.processors.sh705x.resolve_pc_relative_pool, lib.romtool.processors.sh705x.s12, lib.romtool.processors.sh705x.s16, lib.romtool.processors.sh705x.s8, lib.romtool.processors.sh705x.u16, lib.romtool.processors.sh705x.u32, lib.romtool.profiles.nissan_sh705x.build_call_context, lib.romtool.profiles.nissan_sh705x.classify_search_sub, lib.romtool.profiles.nissan_sh705x.discover_helpers, lib.romtool.profiles.nissan_sh705x.infer_layout, lib.romtool.profiles.nissan_sh705x.make_helper_call_policy, pathlib.Path, sys, typing.Dict, typing.List, typing.Optional, xml.etree.ElementTree, zipfile
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: True
- Path anchor: script directory (__file__-relative) or derived
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `--el19a` → dest `None`, type `None`, action `None`, required `None`, default `'VERSA f501.bin'`, choices `None`, nargs `None` — None
  - `--xml` → dest `None`, type `None`, action `None`, required `None`, default `'CALIBRATIONS/EL19A_release1_conservative.xml'`, choices `None`, nargs `None` — None
  - `--cf48d-xml` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/CF48D.xml'`, choices `None`, nargs `None` — None
  - `--siblings` → dest `None`, type `None`, action `None`, required `None`, default `['EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin', 'EVIDENCE/23710-8W83B-08-C11-MR18DE-AT.bin', 'EVIDENCE/23710-EE310-07-C11-MR18DE-MT.bin', 'EVIDENCE/unknown_EM62B_SH7055.bin.zip', 'EVIDENCE/CF48D.bin', 'EVIDENCE/Nissan Tiida_C12W_3DD9A_705828N.bin', 'EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip']`, choices `None`, nargs `'*'` — None
  - `--json-out` → dest `None`, type `Path`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Write a combined JSON export with all helpers, calls, unresolved calls, table groups and ROM hashes'
  - `--tsv-dir` → dest `None`, type `Path`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Write per-ROM calls/tables/helpers TSV companions into this directory'

### sh705x_discovery_v2.py

- Source: `tools/sh705x_discovery_v2.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `99d066591b1dd320065f778af6b509a3941f79c6`
- File SHA-256: `4da752a7c002169e75607e74105ec14b1a7308f2e92c777d318bc568b6d669eb`
- File bytes: 42007
- `__main__` guard: True
- CLI kind: argparse
- Argparse arguments: 7
- Imports: argparse, collections.defaultdict, hashlib, json, os, pathlib.Path, sh7058_cross_rom_scanner.HelperSpec, sh7058_cross_rom_scanner._address_hex, sh7058_cross_rom_scanner._export_span, sh7058_cross_rom_scanner.build_scan_export, sh7058_cross_rom_scanner.discover_helpers, sh7058_cross_rom_scanner.extract_calls, sh7058_cross_rom_scanner.infer_layout, sh7058_cross_rom_scanner.resolve_pc_pool, sh7058_cross_rom_scanner.s8, sh7058_cross_rom_scanner.u16, sh7058_cross_rom_scanner.u32, sh705x_rom_loader.load_any_rom, struct, sys, tempfile, typing.Any, typing.Dict, typing.List, typing.Optional, typing.Set, typing.Tuple
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: True
- Path anchor: script directory (__file__-relative) or derived
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Path to target ROM (.bin/.zip/.s19/.hex/.dat)'
  - `--out` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Output catalogue JSON path (written atomically)'
  - `--manifest` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional output run-manifest JSON path'
  - `--profile` → dest `None`, type `None`, action `None`, required `None`, default `'SH7058'`, choices `None`, nargs `None` — 'Processor profile label (default: SH7058)'
  - `--address-space` → dest `None`, type `None`, action `None`, required `None`, default `'rom_ea'`, choices `VALID_ADDRESS_SPACES`, nargs `None` — None
  - `--enhanced-window` → dest `None`, type `int`, action `None`, required `None`, default `0`, choices `None`, nargs `None` — 'If >0, run opt-in extract_calls_enhanced(window_bytes=N) comparison'
  - `--include-scalars` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Include separate discover_cal_scalars() provider output'

### nissan_sh705x_workbench.py

- Source: `tools/nissan_sh705x_workbench.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `b400199eeb3e9cc1a5a52a84a2a2efc0bb32f952`
- File SHA-256: `fcc09c1ab5dc729614dc89901bc6654b59345e9d90cc65a272a6d768d2828ee9`
- File bytes: 107534
- `__main__` guard: True
- CLI kind: argparse with subcommands
- Argparse arguments: 127
- Imports: argparse, bisect, collections.Counter, collections.defaultdict, csv, gzip, hashlib, json, nissan_rom_family_index.main, nissan_sh705x_dossier.build_from_args, nissan_sh705x_dossier.emit, osiris_rom_inspector.inspect_osiris_file, pathlib.Path, re, romraider_ref_index.build_reference_index, romraider_ref_index.match_target_against_index, romraider_ref_index.parse_a2l_relational, romraider_ref_index.parse_ems3110_pair_spec, romraider_scalar_alignment.audit_scalar_alignment, romraider_scalar_alignment.build_multi_donor_report, romraider_scalar_alignment.write_audit_outputs, romraider_scalar_alignment.write_multi_donor_outputs, romraider_xml_export.audit_romraider_xml, romraider_xml_export.resolve_candidate_evidence, romraider_xml_export.write_preview_bundle, sh7058_cross_rom_scanner.build_scan_export, sh7058_cross_rom_scanner.discover_helpers, sh7058_cross_rom_scanner.extract_calls, sh7058_cross_rom_scanner.load_xml_tables, sh705x_discovery_v2.atomic_write_json, sh705x_discovery_v2.build_run_manifest, sh705x_discovery_v2.compare_call_extractions, sh705x_discovery_v2.discover_cal_scalars, sh705x_discovery_v2.extract_calls_enhanced, sh705x_discovery_v2.extract_implicit_grids, sh705x_discovery_v2.to_per_address_catalogue, sh705x_rom_loader._check_nonflat_container, sh705x_rom_loader._load_dat_percent6, sh705x_rom_loader._rol16, sh705x_rom_loader.decrypt_consult_dat_word, sh705x_rom_loader.extract_winols_sh705x_rom, sh705x_rom_loader.load_any_rom, sh705x_rom_loader.load_dat_bytes, sh705x_rom_loader.load_hex_bytes, sh705x_rom_loader.load_s19_bytes, sh705x_rom_loader.parse_nissan_metadata, struct, sys, typing.Dict, typing.List, typing.Optional, typing.Tuple, uprev_live_sci_port.UPREV_VALID_TRANSPORTS, uprev_live_sci_port.extract_uprev_patch_bundle, uprev_live_sci_port.port_live_sci_to_rom, uprev_live_sci_port.probe_mr18_port_target, zipfile
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: True
- Path anchor: script directory (__file__-relative) or derived
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--tsv` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional output TSV path'
  - `--json` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional output JSON path'
  - `--catalogue` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional Milestone 2 lossless per-address catalogue JSON path'
  - `--manifest` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional Milestone 2 run-manifest JSON path'
  - `--enhanced-window` → dest `None`, type `int`, action `None`, required `None`, default `0`, choices `None`, nargs `None` — 'Opt-in enhanced call extraction window (bytes)'
  - `--include-scalars` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Include separate scalar calibration candidate discovery'
  - `--address-map` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional JSON address-alias map (RAM mirror -> ROM backing)'
  - `rom_a` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `rom_b` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--xml` → dest `None`, type `None`, action `None`, required `None`, default `'CALIBRATIONS/EL19A_release1_conservative.xml'`, choices `None`, nargs `None` — None
  - `--raw-limit` → dest `None`, type `int`, action `None`, required `None`, default `40`, choices `None`, nargs `None` — 'Max non-table raw diff clusters to display (0 = all)'
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional structured diff JSON output path'
  - `--address-map-a` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional JSON address-alias map for ROM A'
  - `--address-map-b` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional JSON address-alias map for ROM B'
  - `action` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `['build', 'query']`, nargs `None` — None
  - `--out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Output reference index JSON path (build)'
  - `--index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Input reference index JSON path (query)'
  - `--a2l` → dest `None`, type `None`, action `None`, required `None`, default `[]`, choices `None`, nargs `'*'` — None
  - `--tsv` → dest `None`, type `None`, action `None`, required `None`, default `[]`, choices `None`, nargs `'*'` — None
  - `--xml` → dest `None`, type `None`, action `None`, required `None`, default `[]`, choices `None`, nargs `'*'` — None
  - `--rom` → dest `None`, type `None`, action `None`, required `None`, default `[]`, choices `None`, nargs `'*'` — None
  - `--ems3110-pair` → dest `None`, type `None`, action `None`, required `None`, default `[]`, choices `None`, nargs `'*'` — 'Optional A2L:CAL pair(s) (colon-separated) for isolated cross-architecture shape bucket'
  - `--addr` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Target hex address to query'
  - `--ecuid` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Target ECU ID to query'
  - `action` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `['build', 'query']`, nargs `None` — None
  - `--rom-id-crosswalk` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--vehicle-catalog` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--ecu-fid-catalog` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--scan-inventory` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--catalogue-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--dat-scan-index` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_DAT_DETAILED_SCAN_INDEX_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--base-table-objects` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_BASE_TABLE_SET_2026-11-27/NISSAN_BASE_TABLE_OBJECTS_2026-11-27.tsv.gz'`, choices `None`, nargs `None` — None
  - `--reference-index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--out-dir` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_FAMILY_INDEX'`, choices `None`, nargs `None` — None
  - `--index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--rom-code` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--fid` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--sha256` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Target ROM path (.bin/.zip/.s19/.hex/.dat)'
  - `--catalogue` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Precomputed Milestone 2 per-address catalogue JSON'
  - `--ref-index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional Milestone 3 reference index JSON'
  - `--out-dir` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Output directory (never CALIBRATIONS/)'
  - `--stem` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Output filename stem'
  - `--enhanced-window` → dest `None`, type `int`, action `None`, required `None`, default `0`, choices `None`, nargs `None` — None
  - `--include-scalars` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--allow-provisional-donor-names` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--skip-trivial` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--no-strict` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--index-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional hash-validated prebuilt EL19A INDEX directory'
  - `--expected-el19a-sha256` → dest `None`, type `None`, action `None`, required `None`, default `EL19A_PINNED_SHA256`, choices `None`, nargs `None` — None
  - `--xml` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'RomRaider definition XML to audit'
  - `--rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional target ROM (.bin/.zip/.s19/.hex/.dat) for payload checks'
  - `--reader-source` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional reader-observation JSON pinned by target ROM SHA-256'
  - `--known-bad` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional known-bad address JSON pinned by target ROM SHA-256'
  - `--swapxy` → dest `None`, type `None`, action `None`, required `None`, default `'auto'`, choices `['auto', 'keep', 'swap']`, nargs `None` — 'Reported axis-orientation override; never rewrites the source XML'
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional deterministic audit JSON output path'
  - `--rom` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Target ROM path (.bin/.zip/.s19/.hex/.dat)'
  - `--alignment` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Scalar-alignment TSV with EL19A address/value columns'
  - `--xml-fragment` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional XML fragment; labels/scaling are retained as hypotheses'
  - `--catalogue` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional scan catalogue JSON for exact-address/width cross-checks'
  - `--out-prefix` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Output prefix for JSON and TSV audit files'
  - `osiris_file` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Path to .OsirisROM file'
  - `--donor` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional flat donor .bin/.s19/.hex file to diff against ROMData'
  - `--decrypt-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional path to write verified plaintext flat SH705x .bin'
  - `--json` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Print full JSON report to stdout'
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional atomic JSON output path'
  - `tuned_rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Tuned .OsirisROM / .zip!member / .bin'
  - `--stock` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional stock donor ROM for diffing hook & RAM relocations'
  - `--out-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional output directory for binary artifacts and manifest'
  - `--json` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional atomic JSON output path'
  - `target_rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Target .bin/.zip/.dat/.s19/.hex MR18 ROM'
  - `--out-rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Output path for patched SH7058 ROM .bin'
  - `--ram-base` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Override free RAM buffer base hex (e.g. 0xFFFF6800)'
  - `--transport` → dest `None`, type `None`, action `None`, required `None`, default `'sci1'`, choices `list(UPREV_VALID_TRANSPORTS)`, nargs `None` — 'Live tuning I/O transport: sci1 (KWP 0xA1), can (OBD2 ISO-TP 0xA2), or both'
  - `--sid` → dest `None`, type `None`, action `None`, required `None`, default `'0xA1'`, choices `None`, nargs `None` — 'KWP2000 SCI1 SID byte (default 0xA1)'
  - `--can-sid` → dest `None`, type `None`, action `None`, required `None`, default `'0xA2'`, choices `None`, nargs `None` — 'OBD2 CAN ISO-TP SID byte (default 0xA2)'
  - `--table` → dest `None`, type `None`, action `'append'`, required `None`, default `[]`, choices `None`, nargs `None` — 'Explicit 0xADDR[:LEN] table(s) to shadow'
  - `--donor-tuned` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional tuned UpRev donor ROM for slot extraction'
  - `--donor-stock` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional stock donor ROM paired with --donor-tuned'
  - `--probe-only` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Only run compatibility & mapping probe'
  - `--json` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional atomic JSON output path'
  - `address` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'ADDRESS: file:/off:/rom:/ea:/ram: prefixed, or bare hex'
  - `--domain` → dest `None`, type `None`, action `None`, required `None`, default `'auto'`, choices `['auto', 'file_offset', 'rom_ea', 'ram_ea']`, nargs `None` — None
  - `--rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional target ROM image'
  - `--expected-rom-sha256` → dest `None`, type `None`, action `None`, required `None`, default `EL19A_PINNED_SHA256`, choices `None`, nargs `None` — None
  - `--register` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Canonical address register JSON'
  - `--crosswalk` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Address source crosswalk TSV'
  - `--reader-trace-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Pinned reader-trace directory'
  - `--xml` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `'*'` — 'Target XML definitions'
  - `--ref-index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional donor reference index'
  - `--index-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional hash-validated EL19A INDEX directory'
  - `--repo-root` → dest `None`, type `None`, action `None`, required `None`, default `'.'`, choices `None`, nargs `None` — 'Repository root for default paths'
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional deterministic JSON output path'
  - `--jsonl` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'One JSON line per section/row'
  - `--tsv` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Derived TSV review view'
  - `--pretty` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Indented JSON on stdout'
  - `--audit-tsv` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/EL19A_scalar_alignment_audit_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--alignment-tsv` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/EL19A_scalar_alignment_v2.tsv'`, choices `None`, nargs `None` — None
  - `--acceptance-tsv` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/WO70060_scalar_alignment_acceptance.tsv'`, choices `None`, nargs `None` — None
  - `--family-manifest` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index_manifest.json'`, choices `None`, nargs `None` — None
  - `--family-index` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json'`, choices `None`, nargs `None` — None
  - `--xml-fragment` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/EL19A_scalars_A2L_aligned_v2_fragment.xml'`, choices `None`, nargs `None` — None
  - `--out-prefix` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Write the JSON and derived TSV next to this prefix'
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional canonical JSON path'
  - `--index-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional hash-validated prebuilt EL19A INDEX directory'
  - `--expected-el19a-sha256` → dest `None`, type `None`, action `None`, required `None`, default `EL19A_PINNED_SHA256`, choices `None`, nargs `None` — None
  - `--xml` → dest `None`, type `None`, action `None`, required `None`, default `'CALIBRATIONS/EL19A_release1_conservative.xml'`, choices `None`, nargs `None` — None
  - `--catalog` → dest `None`, type `None`, action `None`, required `None`, default `'CALIBRATIONS/discovered_tables_catalog.csv'`, choices `None`, nargs `None` — None
  - `--matrix` → dest `None`, type `None`, action `None`, required `None`, default `'CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R1.csv'`, choices `None`, nargs `None` — None
  - `--el13a` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin'`, choices `None`, nargs `None` — None
  - `--w83b` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/23710-8W83B-08-C11-MR18DE-AT.bin'`, choices `None`, nargs `None` — None
  - `--ee310` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/23710-EE310-07-C11-MR18DE-MT.bin'`, choices `None`, nargs `None` — None
  - `--v6-hex` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/side project/64810223F121200000.hex'`, choices `None`, nargs `None` — None
  - `--v6-a2l` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/side project/64811000p2_m.a2l'`, choices `None`, nargs `None` — None
  - `--juke-s19` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/9APCTDEM06.s19'`, choices `None`, nargs `None` — None
  - `--juke-a2l` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/RFCC_2XHK19BDF1.a2l'`, choices `None`, nargs `None` — None
  - `--el19a` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/VERSA f501.bin'`, choices `None`, nargs `None` — None
  - `--tsv` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional enriched TSV export path'
  - `--matrix-r1` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional additional scope matrix CSV for dual-matrix reconciliation'
  - `--extra-xml` → dest `None`, type `None`, action `None`, required `None`, default `[]`, choices `None`, nargs `'*'` — 'Optional extra XML definitions to reconcile'
  - `--candidate-csv` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional candidate_register.csv path'
  - `--reconcile-json` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional atomic multi-source reconciliation JSON path'
  - `target` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Hex address of table (0x0FEE0), function (0x6B168), or RAM (0xFFFF85DA)'
  - `--rom` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/VERSA f501.bin'`, choices `None`, nargs `None` — None

### nissan_sh705x_dossier.py

- Source: `tools/nissan_sh705x_dossier.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `99ba0eb11466ae8c0da5bd5e21710072bc5173f1`
- File SHA-256: `897a86fc2eb981dc60cd1555fec963c5e743faa4b903e178a0e05bb0bd7398f6`
- File bytes: 56328
- `__main__` guard: True
- CLI kind: argparse
- Argparse arguments: 15
- Imports: argparse, gzip, hashlib, json, os, pathlib, platform, re, sys, typing.Any, typing.Dict, typing.Iterable, typing.List, typing.Optional, typing.Tuple, xml.etree.ElementTree
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: True
- Path anchor: script directory (__file__-relative) or derived
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `address` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'ADDRESS: file:/off:/rom:/ea:/ram: prefixed, or bare hex'
  - `--domain` → dest `None`, type `None`, action `None`, required `None`, default `'auto'`, choices `['auto', 'file_offset', 'rom_ea', 'ram_ea']`, nargs `None` — None
  - `--rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Target ROM image (default EVIDENCE/VERSA f501.bin)'
  - `--expected-rom-sha256` → dest `None`, type `None`, action `None`, required `None`, default `EL19A_PINNED_SHA256`, choices `None`, nargs `None` — None
  - `--register` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Canonical address register JSON'
  - `--crosswalk` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Address source crosswalk TSV'
  - `--reader-trace-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Pinned reader-trace directory'
  - `--xml` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `'*'` — 'Target XML definitions'
  - `--ref-index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional donor reference index'
  - `--index-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional hash-validated EL19A INDEX directory'
  - `--root` → dest `None`, type `None`, action `None`, required `None`, default `'.'`, choices `None`, nargs `None` — 'Repository root for default paths'
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Write output to this path instead of stdout'
  - `--jsonl` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'One JSON line per section/row'
  - `--tsv` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Derived TSV review view (header carries spec_id)'
  - `--pretty` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Indented JSON on stdout'

### nissan_rom_family_index.py

- Source: `tools/nissan_rom_family_index.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `f09ea91e8c3eef87e14c8f6c07212c147cdb2d0c`
- File SHA-256: `c763cbefdc4c2749091f972e9bea89416f3fc713663bc43845c4372704ed54a8`
- File bytes: 112337
- `__main__` guard: True
- CLI kind: argparse with subcommands
- Argparse arguments: 19
- Imports: __future__.annotations, argparse, collections, csv, gzip, hashlib, io, itertools, json, lib.romtool.profiles.nissan_sh705x.discover_helpers, math, os, pathlib.Path, re, sh705x_rom_loader.load_any_rom, sh705x_rom_loader.parse_nissan_metadata, sh705x_semantic_context.extract_binary_function_contexts, statistics, sys, typing.Any, typing.Dict, typing.Iterable, typing.List, typing.Optional, typing.Sequence, typing.Tuple
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: True
- Path anchor: script directory (__file__-relative) or derived
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `--rom-id-crosswalk` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — None
  - `--vehicle-catalog` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--ecu-fid-catalog` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--scan-inventory` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--catalogue-dir` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--dat-scan-index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--base-table-objects` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--mass-scan-results` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/mass dat scan/scan_results.tsv'`, choices `None`, nargs `None` — None
  - `--mass-file-inventory` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/mass dat scan/file_inventory.tsv'`, choices `None`, nargs `None` — None
  - `--reference-index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--target-register` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--target-decoded-sha256` → dest `None`, type `None`, action `None`, required `None`, default `''`, choices `None`, nargs `None` — None
  - `--out-dir` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — None
  - `--index` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — None
  - `--rom-code` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--fid` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--sha256` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--image-spec` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'JSON file: {"images": [{"path", "role", "cohort_label", "expected_sha256"}]}'
  - `--out-dir` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — None

### run_nissan_rom_family_index.py

- Source: `tools/run_nissan_rom_family_index.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `78838c74469d264badfd8a84fb452c348ca5f36c`
- File SHA-256: `167d4b0bf38aef07a42790ad5c811d48fdfa05248d5908a603d5aeaa2d5f90b8`
- File bytes: 27644
- `__main__` guard: True
- CLI kind: argparse
- Argparse arguments: 17
- Imports: __future__.annotations, argparse, csv, hashlib, json, nissan_rom_family_index, nissan_sh705x_workbench, pathlib.Path, platform, romraider_ref_index.main, sh705x_rom_loader.container_spec_exists, sh705x_rom_loader.load_ems3110_cal_bytes, sh705x_rom_loader.read_container_bytes, subprocess, sys
- Subprocess calls: subprocess.check_output(['git', *args])
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: True
- Path anchor: script directory (__file__-relative) or derived
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `--scan-dir` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/rr roms'`, choices `None`, nargs `None` — None
  - `--out-dir` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_FAMILY_INDEX'`, choices `None`, nargs `None` — None
  - `--rom-id-crosswalk` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--vehicle-catalog` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--ecu-fid-catalog` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--dat-scan-index` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_DAT_DETAILED_SCAN_INDEX_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--base-table-objects` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_BASE_TABLE_SET_2026-11-27/NISSAN_BASE_TABLE_OBJECTS_2026-11-27.tsv.gz'`, choices `None`, nargs `None` — None
  - `--mass-scan-results` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/mass dat scan/scan_results.tsv'`, choices `None`, nargs `None` — None
  - `--mass-file-inventory` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/mass dat scan/file_inventory.tsv'`, choices `None`, nargs `None` — None
  - `--reference-index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — None
  - `--target-register` → dest `None`, type `None`, action `None`, required `None`, default `DEFAULT_TARGET_REGISTER`, choices `None`, nargs `None` — None
  - `--target-decoded-sha256` → dest `None`, type `None`, action `None`, required `None`, default `PINNED_EL19A_DECODED_SHA256`, choices `None`, nargs `None` — None
  - `--extra-xml` → dest `None`, type `None`, action `None`, required `None`, default `DEFAULT_EXTRA_XML`, choices `None`, nargs `'*'` — None
  - `--extra-rom` → dest `None`, type `None`, action `None`, required `None`, default `DEFAULT_EXTRA_ROMS`, choices `None`, nargs `'*'` — None
  - `--a2l` → dest `None`, type `None`, action `None`, required `None`, default `DEFAULT_A2L`, choices `None`, nargs `'*'` — None
  - `--wo70017-tsv` → dest `None`, type `None`, action `None`, required `None`, default `'CONTROL/WO70017_DONOR_METADATA.tsv'`, choices `None`, nargs `None` — None
  - `--ems3110-pair` → dest `None`, type `None`, action `None`, required `None`, default `DEFAULT_EMS3110_PAIRS`, choices `None`, nargs `'*'` — None

### romraider_ref_index.py

- Source: `tools/romraider_ref_index.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `98c0c96dab35be4b2edbf886527c9a36cfc89760`
- File SHA-256: `a4f111a5f81c4d66fd4d7ae82fa61d204c890f4eafd003210c09a5bbc9bddf45`
- File bytes: 88022
- `__main__` guard: True
- CLI kind: argparse with subcommands
- Argparse arguments: 10
- Imports: argparse, collections, collections.defaultdict, csv, fractions.Fraction, hashlib, io, json, pathlib.Path, re, sh7058_cross_rom_scanner._address_hex, sh7058_cross_rom_scanner.discover_helpers, sh7058_cross_rom_scanner.extract_calls, sh7058_cross_rom_scanner.infer_layout, sh705x_discovery_v2.DATA_MODEL_VERSION, sh705x_discovery_v2.atomic_write_json, sh705x_rom_loader.container_spec_exists, sh705x_rom_loader.load_any_rom, sh705x_rom_loader.load_ems3110_cal_bytes, sh705x_rom_loader.parse_nissan_metadata, sh705x_rom_loader.read_container_bytes, struct, sys, typing.Any, typing.Dict, typing.Iterable, typing.List, typing.Optional, typing.Tuple, xml.etree.ElementTree, zipfile
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: True
- Path anchor: script directory (__file__-relative) or derived
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `--out` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Output index JSON path'
  - `--compact` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Write the size-bounded publishable projection (full data remains available to the caller)'
  - `--a2l` → dest `None`, type `None`, action `'append'`, required `None`, default `[]`, choices `None`, nargs `None` — 'A2L donor file path (repeatable)'
  - `--xml` → dest `None`, type `None`, action `'append'`, required `None`, default `[]`, choices `None`, nargs `None` — 'RomRaider XML file, directory, or .zip (repeatable)'
  - `--rom` → dest `None`, type `None`, action `'append'`, required `None`, default `[]`, choices `None`, nargs `None` — 'Donor ROM file (.bin/.s19/.hex/.dat/.ols/.zip, repeatable)'
  - `--wo70017-tsv` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional CONTROL/WO70017_DONOR_METADATA.tsv path'
  - `--ems3110-pair` → dest `None`, type `None`, action `'append'`, required `None`, default `[]`, choices `None`, nargs `None` — 'Optional A2L:CAL pair (colon-separated) for cross-architecture normalized shape bucket'
  - `--index` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Built reference index JSON path'
  - `--addr` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Hex address to query (e.g. 0x09000)'
  - `--ecuid` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'ECUID string to query'

### romraider_xml_export.py

- Source: `tools/romraider_xml_export.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `980d2b8d208869d1fc62f180e8976480081d286d`
- File SHA-256: `b1ec6e44f9ca4d831dcf5f5f9e6c82c8fb45d45631fe4ca7afbb129e400c7dc6`
- File bytes: 72390
- `__main__` guard: True
- CLI kind: argparse
- Argparse arguments: 14
- Imports: argparse, collections.defaultdict, hashlib, json, nissan_sh705x_workbench.load_any_rom, nissan_sh705x_workbench.parse_nissan_metadata, pathlib.Path, romraider_ref_index.match_target_against_index, sh7058_cross_rom_scanner._address_hex, sh7058_cross_rom_scanner.build_scan_export, sh7058_cross_rom_scanner.discover_helpers, sh7058_cross_rom_scanner.extract_calls, sh705x_discovery_v2.DATA_MODEL_VERSION, sh705x_discovery_v2.atomic_write_json, sh705x_discovery_v2.atomic_write_text, sh705x_discovery_v2.extract_implicit_grids, sh705x_discovery_v2.to_per_address_catalogue, struct, sys, typing.Any, typing.Dict, typing.List, typing.Optional, typing.Tuple, xml.etree.ElementTree
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: True
- Path anchor: script directory (__file__-relative) or derived
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `--xml` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'RomRaider definition XML to audit (never modified)'
  - `--rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional target ROM (.bin/.zip/.s19/.hex/.dat) for payload checks'
  - `--reader-source` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional JSON reader-observation source pinned by target ROM SHA-256'
  - `--known-bad` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional JSON known-bad address configuration pinned by target ROM SHA-256'
  - `--swapxy` → dest `None`, type `None`, action `None`, required `None`, default `'auto'`, choices `['auto', 'keep', 'swap']`, nargs `None` — 'Reported axis orientation override; never rewrites the source XML'
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Write deterministic audit JSON here instead of stdout'
  - `--catalogue` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Milestone 2 per-address catalogue JSON path'
  - `--rom` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional target ROM (.bin/.zip/.s19/.hex/.dat) to scan directly or enrich <romid>'
  - `--ref-index` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Optional Milestone 3 reference index JSON path'
  - `--out-dir` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Output directory (never CALIBRATIONS/)'
  - `--stem` → dest `None`, type `None`, action `None`, required `True`, default `None`, choices `None`, nargs `None` — 'Filename stem for preview bundle'
  - `--allow-provisional-donor-names` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Include [PROVISIONAL] donor table names (still keeps Raw scaling)'
  - `--skip-trivial` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Move <=2-distinct-byte constant blobs to unresolved report'
  - `--no-strict` → dest `None`, type `None`, action `'store_true'`, required `None`, default `None`, choices `None`, nargs `None` — 'Write preview bundle even if validation reports errors'

### romraider_scalar_alignment.py

- Source: `tools/romraider_scalar_alignment.py`
- Git commit: `5c3ff3b0cc544d1920b2a8442d12a424d1cade46`
- Git blob SHA: `180662699472808b355113a1e2d550af8faa6d9e`
- File SHA-256: `8b61dc27ac454f95c63afa989a1f8320d30b600f1d44a65bb1bcccfa8672a195`
- File bytes: 39579
- `__main__` guard: True
- CLI kind: argparse
- Argparse arguments: 8
- Imports: __future__.annotations, argparse, collections.Counter, collections.defaultdict, csv, hashlib, json, pathlib.Path, sys, typing.Dict, typing.List, typing.Optional, xml.etree.ElementTree
- Subprocess calls: (none)
- Env vars: (none)
- Platform-specific deps: (none)
- Uses `__file__`: False
- Path anchor: unknown
- Direct open() calls: 0
- Uncertainty: Paths constructed dynamically or I/O delegated to imported functions are marked <dynamic>; full dataflow not traced. open() list is syntactic and may include non-file opens.

  **Arguments:**

  - `--audit-tsv` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/EL19A_scalar_alignment_audit_2026-11-27.tsv'`, choices `None`, nargs `None` — None
  - `--alignment-tsv` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/EL19A_scalar_alignment_v2.tsv'`, choices `None`, nargs `None` — None
  - `--acceptance-tsv` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/WO70060_scalar_alignment_acceptance.tsv'`, choices `None`, nargs `None` — None
  - `--family-manifest` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index_manifest.json'`, choices `None`, nargs `None` — None
  - `--family-index` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json'`, choices `None`, nargs `None` — None
  - `--xml-fragment` → dest `None`, type `None`, action `None`, required `None`, default `'EVIDENCE/EL19A_scalars_A2L_aligned_v2_fragment.xml'`, choices `None`, nargs `None` — None
  - `--out-prefix` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Write JSON and TSV next to this prefix'
  - `--json-out` → dest `None`, type `None`, action `None`, required `None`, default `None`, choices `None`, nargs `None` — 'Write canonical JSON to this path'

## Cross-tool observations

- `nissan_sh705x_workbench.py` has the largest CLI surface (127 argparse arguments) including subcommands.
- `sh705x_rom_loader.py` is callable-only (no `__main__` guard): no CLI; used as a library module.
- `nissan_rom_family_index.py` and `romraider_ref_index.py` use subcommands.
- No subprocess calls or environment-variable dependencies were detected in any of the 10 tools via AST (imports are stdlib or internal).
- All path anchoring is `__file__`-relative or derived; no hardcoded repo-root absolute paths detected at the AST level.
- Filesystem I/O is mostly delegated to imported project modules; direct `open()` calls are limited and listed per tool.

## Artifacts

- `EVIDENCE/TOOLCHAIN_AUDIT/CORE_TOOL_CLI_CONTRACTS_2026-12-02.tsv`
- `EVIDENCE/TOOLCHAIN_AUDIT/CORE_TOOL_CLI_CONTRACTS_2026-12-02.json`
- `EVIDENCE/TOOLCHAIN_AUDIT/CORE_TOOL_CLI_CONTRACTS_2026-12-02.md`
