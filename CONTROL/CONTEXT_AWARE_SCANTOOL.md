# Context-aware SH705x scanner — command and output contract

## Purpose

`tools/context_aware_scantool.py` is a thin single-run façade over the existing SH705x ROM loader, scanner, per-address catalogue, relational reference index, MasterROM resolver, cross-ROM axis profiler and typed optional-evidence providers.

It is a read-only structural scanner and evidence correlator. It is **not** an automatic physical-semantics or unit/conversion promoter. Existing component CLIs and the one-address `tools/nissan_sh705x_dossier.py` remain independently usable and unchanged.

## Minimal run

From the repository root:

```bash
python tools/context_aware_scantool.py \
  --rom "VERSA f501.bin" \
  --out-dir "EVIDENCE/context_scan/el19a" \
  --profile SH7058 \
  --address-space file_offset
```

The ROM loader accepts its existing BIN, ZIP, S19, Intel HEX, DAT, OLS and supported Osiris paths. A ZIP is decoded using the loader's existing member-selection rules. The manifest records the original container hash and the decoded image hash separately.

The default processor label is `UNKNOWN`; it is not inferred from the filename or FID. Supply `--profile SH7055` or `--profile SH7058` only when that profile is known from independent evidence.

## Optional evidence inputs

### A2L/XML/reference sources

Build a temporary relational index only from explicitly named sources:

```bash
python tools/context_aware_scantool.py \
  --rom target.bin --out-dir out/target \
  --profile SH7058 \
  --a2l donor.a2l \
  --xml-source donor.xml \
  --donor-rom donor.bin
```

Or load a prebuilt reference index (an expected SHA-256 is mandatory):

```bash
python tools/context_aware_scantool.py \
  --rom target.bin --out-dir out/target \
  --reference-index reference_index.json.gz \
  --expected-reference-sha256 <64-hex-sha256>
```

Do not combine `--reference-index` with `--a2l`, `--xml-source` or `--donor-rom` in the same run. Reference hits retain their donor/cross-architecture classes, source paths and `is_target_proof=false`; a matching name, address or payload does not independently prove target semantics.

### MasterROM context

```bash
python tools/context_aware_scantool.py \
  --rom target.bin --out-dir out/target \
  --masterrom-context EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_masterrom_application_context.json.gz \
  --expected-masterrom-sha256 63fd3ab1610df0db89637484e44f60a67f3fa6d6616ff0ebd3aaa0aff26d7a93
```

The expected SHA-256 pin is mandatory whenever `--masterrom-context` is supplied. The repository's current published snapshot is pinned above; for later revisions, use the output SHA-256 in its manifest. The resolver joins by exact decoded-ROM SHA-256. It does not fall back to FID, filename, vehicle name or fuzzy identity. Ambiguous, conflicting and unmatched states are preserved.

### Reader and variant evidence

Use `--reader-source` and `--variant-source` for existing JSON/TSV artifacts. Repeat each flag for multiple sources. Optional `--expected-reader-hash NAME=SHA256` and `--expected-variant-hash NAME=SHA256` pins validate the named source file. The provider's returned availability and evidence class remain explicit; absent providers are marked `not_requested`, and stale/missing/hash-mismatched providers remain `unavailable`.

#### Nissan corpus auto-definition leads

The Nissan/Renault sweep emits `EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv` plus `NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json`. Supply **both** files as explicit variant sources and pin both file hashes:

```bash
python tools/context_aware_scantool.py \
  --rom "VERSA f501.bin" --out-dir out/el19a-corpus --profile SH7058 \
  --variant-source EVIDENCE/EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv \
  --variant-source EVIDENCE/NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json \
  --expected-variant-hash EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv=<64-hex-sha256> \
  --expected-variant-hash NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json=<64-hex-sha256>
```

For this corpus schema, both pins and a manifest whose `target.decoded_rom_sha256` equals the scanned ROM are mandatory. The manifest must also carry the exact lead-TSV output hash. The dossier joins `V22_ROOT` rows only to scanner table candidates and `V22_RAW_AXIS` rows only to scanner axes. An exact join requires the same `file_offset`, byte extent and payload SHA-256. Cross-type address coincidences are retained as `ADDRESS_ONLY`; extent/hash disagreements and missing scanner counterparts remain explicit. Every external name, symbol and payload lead remains donor evidence (`is_target_proof=false`, `semantic_equivalence_asserted=false`); no units or XML labels are promoted by this provider.

### EL19A access and diagnostic index context

The static access/index and diagnostic providers are EL19A-specific opt-ins. They require:
- a raw `VERSA f501.bin`-format target path (not ZIP/S19/another container);
- `--index-listing` with the annotated EL19A listing;
- `--expected-index-rom-md5` with the raw target ROM MD5;
- `--expected-index-listing-sha256` with the listing SHA-256;
- `--access-index-dir` and/or `--diagnostic-index-dir` with the respective prebuilt TSV family.

Example for the two provider families:

```bash
python tools/context_aware_scantool.py \
  --rom "VERSA f501.bin" --out-dir out/el19a \
  --profile SH7058 \
  --index-listing "EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst" \
  --expected-index-rom-md5 46991697c502052752a2cabcb84c9e27 \
  --expected-index-listing-sha256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549 \
  --access-index-dir INDEX \
  --diagnostic-index-dir INDEX
```

These providers only expose source-pinned row-count/column/first-row summaries and are heuristic evidence. They are attached at run level, not automatically asserted against every candidate. Missing TSVs, wrong raw ROM MD5 or wrong listing hash yield `unavailable`; the façade never applies EL19A indexes to another target.

### Cross-ROM comparison

Cross-ROM profiling is never automatic. Name each comparison ROM explicitly:

```bash
python tools/context_aware_scantool.py \
  --rom target.bin --out-dir out/target \
  --compare-rom sibling-a.bin \
  --compare-rom sibling-b.bin
```

The reader/axis profiler runs only for the target and named comparison images. CFG is disabled by default; `--crossrom-cfg` enables the bounded CFG pass. Uniform-byte payload inclusion is separately opt-in with `--include-uniform-crossrom`. Comparison rows retain both decoded image hashes and state `semantic_equivalence_asserted=false`.

## Output package

A successful or failed run writes as much of this package as is safe:

| Artifact | Meaning |
|---|---|
| `scan_export.json` | Canonical per-helper/per-call/per-table scanner export, including unresolved calls and geometry variants |
| `catalogue.json` | Lossless per-address catalogue with distinct address-space labels, observations, axes, conflicts and implicit-grid evidence |
| `reference_index.json.gz` | Optional built relational reference index, deterministically gzip-compressed; manifest pins compressed and canonical uncompressed hashes |
| `reference_matches.json` | Optional candidate-level reference hits, conflicts and donor evidence |
| `cross_rom_profiles.json` | Optional raw table/axis/reader profiles for explicit comparison ROMs |
| `cross_rom_comparison.json` | Optional exact-payload/address/axis/reader comparisons; never semantic proof |
| `run_logs.json` | Captured stdout/stderr per wrapped stage |
| `evidence_dossier.json` | Whole-run, per-candidate explanation of structural facts, calls, axes, reference evidence, MasterROM identity, cross-ROM matches, provider state, conflicts and unresolved observations |
| `run_manifest.json` | Tool/source hashes, container/decoded image identity, command, cwd, stage outcomes, warnings/errors, exit status and all other artifact hashes |

The manifest omits its own hash to avoid recursive hashing. It records the hash and size of the dossier and every other output. Output JSON is deterministically sorted; timestamps are intentionally omitted. The same inputs and command/cwd produce stable dossier/manifest identities.

## Evidence boundaries

- Scanner candidates, calls, geometry, byte spans and axes are target-ROM structural observations.
- Numeric scanner addresses are decoded-image offsets. The façade currently supports only `file_offset`; it rejects `rom_ea` and RAM labels because no explicit target memory-map translation is part of this execution path.
- A2L/XML/donor matches are hypotheses and retain their source provenance.
- MasterROM resolution is catalogue/application evidence attached only by exact decoded image identity.
- Cross-ROM rows are comparative evidence. They do not assert semantic equivalence.
- Optional sources are never represented as empty successful evidence when they were not supplied or failed validation.
- No aggregate confidence score is generated. Contradictions, variants, unresolved calls and unavailable sources remain visible.

## Failure behaviour

Target decode and structural scan are required. The façade inventories and hashes every declared required tool source before invoking the scanner. If a required file is missing, it writes a failure manifest with a failed `tool_source_integrity` stage and exits nonzero without starting the scan. Dependency imports are guarded at module load: a missing transitive import is captured, and `main()` writes a failure manifest with a failed `dependency_import` stage instead of terminating with an uncaught ImportError before the CLI can report the problem.

A required-stage, required-tool-source or dependency-import failure produces a nonzero exit code and a failure manifest plus `run_logs.json`. Optional evidence failures are retained as `unavailable` with reasons and warnings; they do not erase a valid target scan.

Dossier summary conflict counts keep target geometry/axis conflicts separate from reference-index conflicts: geometry_or_axis_conflict_count counts only geometry_conflict, axis1_conflict and axis2_conflict records; reference_conflict_count counts reference_index_conflicts. The full conflicts array retains both classes and their details.

This command does not rewrite the input ROM, A2L files, XML definitions, Findings or source catalogues. It does not scan an implicit sibling list or the whole ROM corpus.


## Front-door reader evidence fidelity and reconciliation

The optional `--reader-source` and `--variant-source` providers preserve every TSV data row in `payload[filename].rows`; `row_count`, `columns`, and `first_row` remain compatibility summaries, not substitutes for the row set.

Reader-trace JSON documents with `target_object` and `call_ref` are retained as per-call records. The run dossier reports the complete reader-record denominator, records matched to candidates, records left unmatched, and unmatched reasons. Attachment requires an exact decoded-ROM SHA-256 match and the same explicit address space plus address. In particular, a `rom_ea` is never joined to a numerically equal `file_offset`. A same-space address link does not assert equal extents, payloads, geometry, physical meanings, axes, units, or scaling.

The live direct-reader engine is available only through the explicit `--direct-reader-scan` option, which additionally requires `--direct-reader-code-start`, `--direct-reader-data-low`, and `--direct-reader-data-high`. These are decoded-image coordinates supplied for that run; the selected data window is not a universal SH7058 calibration layout. Live direct-reader results are emitted as `direct_reader_candidates` and `direct_reader_observations` in the catalogue, and as a separate `direct_reader_inventory` in the dossier. They do not enter `candidate_evidence` or `axes`. The pinned EL19A target SHA is deliberately blocked from this live scan while WO90258 owns its sink-first target-reader discovery.

The optional `--include-pinned-direct-reader-audit` flag imports the existing WO70090 EL19A Stage-16 listing-derived object register and access paths using their fixed Git blob SHA-1 pins and target ROM identity. The objects, paths, 0x10BAE and 0x0F316 regression records, and their unresolved boundaries remain a separate dossier collection with `is_target_proof=false`; they are not used to populate live scan candidates or axes.

These separate paths respect WO90282 and do not replace the active WO90258 target-reader/sink investigation. Donor index equality and cross-ROM axis matches that carry only a hexadecimal address remain separate unresolved work.


### Pinned TSV handling on CRLF worktrees

The existing WO70090 direct-reader audit importer supports `core.autocrlf=true` worktrees without weakening its pins. It accepts CRLF line endings only if CRLF-to-LF normalization reproduces the exact expected Git blob SHA-1. The dossier records the worktree hash, verified Git blob hash, and normalization flag. Mixed/lone-CR endings or any content change still fail the pin.


### Object-local ROM-EA to decoded-file-offset crosswalk

Reader traces normally identify a ROM object by disassembler effective address (`rom_ea`), while the scanner catalogues candidates in decoded-file offsets (`file_offset`). The scanner may attach a trace across those domains only when all of the following agree for the same target image:

- exact decoded-ROM SHA-256;
- exact caller PC in the scanner candidate's observed call-PC set;
- exact helper EA in the scanner candidate's observed helper-address set;
- exact object byte extent;
- exact object payload SHA-256 in one scanner candidate span; and
- exactly one candidate span survives all anchors.

The result is recorded as `MATCHED_CALLSITE_ANCHORED_CONTENT_CROSSWALK`, with both source and mapped addresses, offset delta, anchor basis and `scope=single reader object span only`. This is not a universal or global ROM address map. Duplicate byte payloads elsewhere in the ROM do not create a false join unless their call PC and helper EA anchors also match. Missing anchors or multiple surviving candidates remain unattached/ambiguous. No physical semantics, units, geometry, or axis conversion are inferred.
