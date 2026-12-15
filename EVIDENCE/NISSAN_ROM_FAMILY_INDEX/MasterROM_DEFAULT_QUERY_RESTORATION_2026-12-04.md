# MasterROM default-path query restoration — 2026-12-04

**Work order:** WO90048 — Restore default-path MasterROM application-context queries
**Executor:** `aistudio-sh705x-worker2`
**Disposition:** RECORD_ONLY — application/catalogue provenance only; no firmware, ROM-code, MasterROM-membership or calibration-equivalence claims.
**Scope:** publish a reproducible current default MasterROM application-context snapshot at a stable repository path and prove the existing query CLI works without a caller-supplied input path.

## Outcome

WO90011 generated a correct MasterROM application-context snapshot but retained the ~138 MB context JSON only inside a 30-day GitHub Actions artifact. WO90048 rebuilds the same provider from current `main` inputs, publishes a deterministic gzip snapshot at the stable default path, teaches the existing loader/query interface to read gzip transparently, and verifies default-path queries from a normal checkout.

No second builder, index, graph system or query interface was introduced. The existing `tools/masterrom_application_context.py` and `lib/romtool/application_context.py` remain the only build/query path.

## Pinned inputs

All inputs were read from current `main` at commit `5c160fa5515cc4d638f33d9b73938e9807e7ac31`. SHA-256 values below are the values the build recorded in the published manifest.

| Input | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json` | 55,550,428 | `5b69f0130c4a4c76cbebf264024b94c4609aeb8f214109759f66970a9fde5f1e` | `65666d02f3a7b54e71cf1f939119aa87eb9f9945` |
| `EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv` | 424,306 | `6cd8bb07ccec966d843fca42f8c730792369dd7a65e5ae95f606ead93ce36ffd` | `519153776a7eb23233ccc88c1bcc823b88bc4310` |
| `EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv` | 7,894 | `eaa5ff414069f511580e5b2caa28a5c07c59a04e72ecd6b00e81c8d5f3f4c09d` | `9eb3ae2096df39fd482681f67cb10d5505ced86d` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_external_catalogue_claims.tsv` | 716,125 | `801deeec5e88859f180cb31390faf9fd16025810b27b76f8011a026c80c46f47` | `3f99b561a2a91c2715d8e59b819c4158df683672` |

Provider/CLI and model inputs:

| Input | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| `tools/masterrom_application_context.py` | 345 | `bab6bb639803746da02c92acf4c676e98195d1df4b695f0f5bf66d6982076063` | `1a2be2376261cb996b21c4e79a470bd24724aaa8` |
| `lib/romtool/application_context.py` | 52,260 | `263e31ad8c60f9f25627e4647ccb70a9274bbb3e4d3de2ccb22858862f36a42d` | `5e5e6338c8bf95e8702b94d55db9734d1215af11` |
| `lib/romtool/evidence/masterrom_provider.py` | 4,558 | `9c3e7ff3994beae5e869ef0140cf6540e4ccd4401d2ccde27ac1dd17ce969c72` | `c94a8f1e122d4b93bdc9c1f6eaaef9ac585f6b72` |
| `CONTROL/MASTERROM_APPLICATION_CONTEXT_MODEL.md` | 22,301 | `277cc940fcfbb04bacbfd0acb70730479a0dde38d638dbae84cc8ba35e99f811` | `4dcfb3773a933dc14dead746adcc8c95d4b10028` |

The external catalogue TSV SHA-256 and Git blob match the WO90011 record exactly (`801deeec…`, blob `3f99b561…`), confirming the catalogue ledger is unchanged.

## Repository-size assessment and storage choice

The canonical uncompressed context is 137,856,862 bytes (~138 MB). That is far beyond ordinary repository blob practice and matches the WO90011 observation that the context and graph were kept in workflow artifacts. The graph is larger still (205 MB across nodes/edges), so neither the context nor the graph can be committed directly.

WO90048 therefore publishes a **deterministic gzip** of the existing canonical JSON and records both the compressed and canonical uncompressed hashes. Compression is lossless: the loader decompresses the gzip and returns the identical JSON document.

Determinism is enforced by `gzip.compress(payload, compresslevel=9, mtime=0)` over a sorted, indented JSON payload, so repeated builds are byte-identical. Two independent builds produced identical gzip and manifest bytes.

## Publication command

```text
python tools/masterrom_application_context.py build \
  --out-dir EVIDENCE/NISSAN_ROM_FAMILY_INDEX \
  --skip-graph
```

`--skip-graph` suppresses only the 205 MB graph JSONL; the graph is regenerated deterministically from the published context and is not required for default-path queries. The graph invariants were still verified in a separate full build (see below).

## Published outputs

| Output | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_masterrom_application_context.json.gz` | 6,018,455 | `63fd3ab1610df0db89637484e44f60a67f3fa6d6616ff0ebd3aaa0aff26d7a93` | `84128f1e76fc4ae2eca8313c4ec1e3938a0c6e83` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_masterrom_application_context_manifest.json` | 3,696 | `352f0b6b7e7a0eea7941cdf9b29bffdd7cc8af7ed997f1d38afb9141de390a00` | `935e08ac88d944a3921431d42616fb476a115027` |

Canonical uncompressed context:

| Property | Value |
| --- | --- |
| Bytes | 137,856,862 |
| SHA-256 | `26e0d7b1fa3c634b1f37172778f9c806b316560c741e91e4d5d2234965afa150` |
| Context `context_sha256` | `d751d162fa67a555c61edbea7d7fabde5365247f3e7b73e78d902c0733d0bb5d` |
| Storage | gzip, level 9, `mtime=0` |
| Uncompressed name | `nissan_masterrom_application_context.json` |

The manifest records the storage format, both hashes/sizes, all four input pins and the full provider summary. It also explicitly records `application_graph.status = "not_published"` with the reason that the graph JSONL exceeds ordinary repository blob limits and is regenerated deterministically from the published context.

## Loader/query changes

`lib/romtool/application_context.py` was extended only as required for compressed/default-path support:

- `DEFAULT_CONTEXT_NAME`/`DEFAULT_CONTEXT_PATH` point at `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_masterrom_application_context.json.gz`.
- New `load_context()` reads plain JSON or gzip (detected by the `1f 8b` magic), and falls back to the sibling `.json`/`.json.gz` form if the requested name is missing, so old callers keep working during migration.
- `write_context()` writes deterministic gzip plus a manifest containing compressed and uncompressed sizes/hashes, and supports `include_graph=False` for repository publication.
- `build` gained `--skip-graph`; `query` and `attach` default to the published gzip path.
- Input-source paths are normalized with `Path.as_posix()` so manifests are identical on Windows and POSIX checkouts.

No query semantics, identity rules, matching rules or output shapes changed.

## Default-path query evidence

All commands below were run from the repository root **without** `--context-json`, i.e. through the published default path. Representative values were selected from the published snapshot's own exact `identifier_application_links`.

Representatives:

| Query | Value |
| --- | --- |
| MasterROM_ID | `CD003` |
| Full part number | `237101A14A` (`23710-1A14A`) |
| ROM code | `CD002` |
| Image ID | `ROMIMG:0061b850cf2ab838` |

| Command | Exit | Result |
| --- | ---: | --- |
| `query --master-rom-id CD003` | 0 | 1 application |
| `query --part-number 237101A14A` | 0 | 1 part-number record |
| `query --part-number 23710-1A14A` | 0 | 1 part-number record (dash form normalized) |
| `query --rom-code CD002` | 0 | 1 application + 3 identifier/application links |
| `query --image-id ROMIMG:0061b850cf2ab838` | 0 | 1 image record |
| `query --image-id ROMIMG:__wo90048_missing__` | 0 | 0 image records (negative state visible) |
| `query --part-number 23710ZZZZZ` | 0 | 0 part-number records (negative state visible) |

Negative/unmatched lookups return empty arrays with exit code 0, so unresolved state remains visible and is never guessed.

## Graph invariant reconciliation against WO90011

A separate full build (`build --out-dir <temp>` without `--skip-graph`) regenerated the application graph from the same published context. The graph is **byte-identical** to the WO90011 record:

| Graph property | WO90011 | This build |
| --- | --- | --- |
| Nodes | 127,729 | 127,729 |
| Edges | 337,766 | 337,766 |
| Source records | 100,850 | 100,850 |
| Resolved references | 181,679 | 181,679 |
| Unmatched references | 0 | 0 |
| Unavailable sources | 0 | 0 |
| `nodes.jsonl` bytes / SHA-256 | 86,836,333 / `903e665b…b752d3` | 86,836,333 / `903e665b5eff090f875e11fdb62db0e07abbb66ce925d9a373483bf357b752d3` |
| `edges.jsonl` bytes / SHA-256 | 118,590,879 / `5ef57257…f5839c` | 118,590,879 / `5ef57257381aa37aca1151d505ed66c506b3a5e2b8623651104fd8037af5839c` |

Because the graph is byte-identical, MasterROM membership, UpRev code links, FID/ECUID links, decoded-image identities and technical family relationship rows are unchanged from the WO90011 baseline.

The canonical uncompressed context is also byte-identical to the WO90011 record: both are 137,856,862 bytes with SHA-256 `26e0d7b1fa3c634b1f37172778f9c806b316560c741e91e4d5d2234965afa150`. The new published gzip therefore stores exactly the same context JSON that WO90011 verified, only at a stable repository path and in a size the repository can accept. (The gzip manifest is a new, smaller 3,696-byte file because it records compressed storage; it is not the WO90011 4,501-byte uncompressed manifest.)

Catalogue invariants also match WO90011 exactly: 695 included post-2000 claims, 694 distinct catalogue part numbers, 533 exact matched part numbers across 533 image IDs, 534 image/part-number links, 49 vehicle applications, 26 directed supersession links and `masterrom_membership_changed = false`.

Current provider summary (from the published manifest):

- 2,161 applications / 2,161 master-group rows / 2,161 vehicle catalogue rows
- 11,294 images; 814 with one application, 10 with multiple, 10,470 without an exact application
- 3,691 ROM-code rows; 8,791 distinct part numbers
- 66 exact image/ROM-code application links; 580 FID/ECUID application links
- 62,801 family relationship rows (62,295 with an unresolved application endpoint, 169 expanding ambiguous candidates)
- 420 MasterROM relationship pairs
- 780 part numbers with an exact ROM code and a unique application; 624 master-code matches; 156 variant-code matches; 0 ambiguous applications; 0 code rows without a master link

These counts are produced by the unchanged provider from the current pinned inputs; any difference from the WO90011 snapshot would be attributable to input revisions, but none is observed in the graph bytes or catalogue invariants.

## Tests

Focused suites, all run from the repository root:

```text
python -m unittest tests.test_masterrom_default_query tests.test_masterrom_application_context tests.test_masterrom_provider tests.test_external_nissan_catalogue -v
```

Result: **35 tests, OK** (0 failures, 0 errors, 0 skips). The new `tests/test_masterrom_default_query.py` covers:

- gzip and plain JSON loading;
- sibling-form fallback in both directions;
- deterministic gzip output with compressed and uncompressed hash verification;
- gzip and legacy plain context queries through the existing CLI;
- a no-argument-default-path query smoke test;
- a published-manifest/published-snapshot consistency test that re-verifies both hashes and `context_sha256`.

Existing provider, application-context and external-catalogue regressions continue to pass unchanged.

## Remote readback

Readback was performed against `origin/main` at publish commit `52d3b0c3f59cbf5828c86c345f2791ef9dec149d`. For each path, the remote `git ls-tree` blob SHA-1 was compared with the local `git hash-object` value, and the remote blob content was re-hashed with SHA-256.

| Path | Blob SHA-1 | Remote bytes | Remote SHA-256 | Status |
| --- | --- | ---: | --- | --- |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_masterrom_application_context.json.gz` | `84128f1e76fc4ae2eca8313c4ec1e3938a0c6e83` | 6,018,455 | `63fd3ab1610df0db89637484e44f60a67f3fa6d6616ff0ebd3aaa0aff26d7a93` | MATCH |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_masterrom_application_context_manifest.json` | `935e08ac88d944a3921431d42616fb476a115027` | 3,696 | `352f0b6b7e7a0eea7941cdf9b29bffdd7cc8af7ed997f1d38afb9141de390a00` | MATCH |
| `lib/romtool/application_context.py` | `5e5e6338c8bf95e8702b94d55db9734d1215af11` | 52,260 | `263e31ad8c60f9f25627e4647ccb70a9274bbb3e4d3de2ccb22858862f36a42d` | MATCH |
| `tests/test_masterrom_default_query.py` | `ad8adf7bdc49bc68030bbfc9eb1749c1a1606d79` | 6,884 | `a81d891d2567ba00592e4dc583b1eea748206b0d69c85b787778d841aa0d984b` | MATCH |
| `CONTROL/WO90048.md` | `114189caa8aaf7eb3111964690f1ba32e36a2094` | 9,120 | `534c8744fc07bc445a6d096405c7cc2597799030f5ea649057343d8a500ed16b` | MATCH |
| this report | `9e84eb348c521206816bb94ea16f2e9be6f9361b` | 11,748 | `df42b0443278d252b5c0fdd46a1bb9e64c3ce2e267c3c4d7346d4b43db935e97` | MATCH |

Result: `ALL_READBACK_OK` (all six paths matched).

## Constraints respected

- No source family, ROM-code, vehicle or external-claim catalogue was modified.
- No MasterROM membership, firmware identity or calibration relationship was changed.
- The graph was regenerated for verification only and is not committed; no duplicate graph/query system was added.
- Only the authorized provider/CLI, focused tests, published snapshot/manifest, this report and `CONTROL/WO90048.md` were touched.
