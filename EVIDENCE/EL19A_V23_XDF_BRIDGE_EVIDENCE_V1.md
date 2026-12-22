# EL19A V23 + 19BE2A.xdf semantic bridge & generic table finder — evidence V1 (2026-12-22)

All work is read-only over `19BE2A.xdf`, `19BE2A_tuning_guide.html`, `VERSA f501.bin`,
`CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` and the pinned V23 staging baseline.
No V22/production XML or ROM was modified. No push/PR/merge to `main`.

## Pinned inputs

| Artifact | Bytes | SHA-256 (repository-canonical LF) |
|---|---:|---|
| `19BE2A.xdf` (VQ40DE SH7058, TunerPro v3.82) | 3,287,882 | `dbcb2a03a949b65fb68aff3298fa8c57aa62efabf6fdef8d8625921bddf11b96` |
| `19BE2A_tuning_guide.html` | 83,132 | `7579931d26aff7045cd34311249670339777adbfb7d1f6cb7614427a4db75dcb` |
| `VERSA f501.bin` (EL19A target ROM) | 1,048,576 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` | 373,537 | `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` |
| V23 baseline (`out/v23_staging/xdf_bridge_baseline/EL19A_SH7058_tunable_v23.preview.xml`) | 392,181 | `8f59ed3aa4007127bcd00e9e3aef80cb56faaee96bc7ffd43d9b63897735013c` |

## Critical correction

`19BE2A.xdf` describes **Nissan VQ40DE / ECU 19BE2A (SH7058, 1 MiB)** — a donor definition,
not an EL19A MR18DE definition. Literal addresses quoted in the prior Gemini analysis
(`0x9C2E`, `0x0A552`, `0x10F8A`, `0x10AA4`, `0xB012`, `0x9B2E`, `0x9DAE`, `0xE678`, `0xF3D6`)
have **zero occurrences as z addresses in `19BE2A.xdf`**. All semantic transfer is therefore
evidence-gated structural alignment, never address identity, and every annotation carries
`is_target_proof=False`, `semantic_equivalence_asserted=False`.

## Verified evidence-gated anchors (7)

| # | XDF address | EL19A address | Delta | Geometry | Tier | XDF → V23 |
|---|---|---|---|---|---|---|
| 1 | `0x9951` | `0x09B2E` | `+0x1DD` | 16×16 U8 | STRUCTURAL_BLOCK_LEAD | Ignition timing trim - cold engine `[~]` → `[P] Ignition Degrees Candidate Family (9B2E; bit7 unresolved)` |
| 2 | `0x9A51` | `0x09C2E` | `+0x1DD` | 16×16 U8 | STRUCTURAL_BLOCK_LEAD | Ignition timing trim - warm, high octane `[~]` → `(9C2E; bit7 unresolved)` |
| 3 | `0x9B51` | `0x09DAE` | `+0x25D` | 16×16 U8 | STRUCTURAL_BLOCK_LEAD | Ignition timing trim - warm, regular fuel `[~]` → `(9DAE; bit7 unresolved)` |
| 4 | `0xA2D1` | `0x0A552` | `+0x281` | 16×16 U8 | CONFIRMED_SCALING_EQUIVALENCE | Fuel compensation - main `[OK]` (`X/128*100`) → `Target Fuel Enrichment / Compensation` (`Data_Pct_x0p78125` = `x/128*100`) |
| 5 | `0xB191` | `0x0B012` | `-0x17F` | 16×16 U8 | CONFLICT_UNRESOLVED | Misfire detection threshold (A) `[?]` → `Knock Slice Map 1` |
| 6 | `0xB291` | `0x0B112` | `-0x17F` | 16×16 U8 | CONFLICT_UNRESOLVED | Misfire detection threshold (B) `[?]` → `Knock Slice Map 2` |
| 7 | `0xB391` | `0x0B212` | `-0x17F` | 16×16 U8 | CONFLICT_UNRESOLVED | Misfire detection threshold (D) `[?]` → `Knock Slice Map 3` |

Corroborating target facts: `0x9C2E` and `0x9DAE` are byte-identical EL19A payloads
(matching the XDF guide's separate-stage statement that high-octane and regular-fuel trims
hold the same stock data but are **not** `(Val)` pairs); the three ignition maps centre on
offset-binary 64 with bit-7 knock markers (46..198); `0xA552` values are 112..138, mean 127.6,
centred on raw 128 = 100% neutral correction; `0xB012`/`0xB112`/`0xB212` share an identical
first row that matches the `0xB191` threshold motif shifted one byte. The `[?]` misfire-vs-knock
conflict is preserved verbatim and not promoted.

Tuning-guide donor rules recorded (non-promoting): `[OK]` proven role+scaling, `[~]` role known /
scaling unchecked, `[?]`/`[!]` unproven; `(Val)` cross-check twin rule; `[flat]` inactive payload;
six checksum words recomputed by the flasher.

## Generated EL19A V23 XML definition (annotation-only enrichment)

`out/19be2a_bridge/EL19A_SH7058_tunable_v23_xdf_enriched.preview.xml`
(397,358 B LF-canonical, SHA-256 `411f508cca46f3a08d5659a034df71c09c53ce8fc87c15b096be389b60d30554`)

- Structural parity with V23 baseline: **identical** 378 roots / 385 axes, identical names,
  addresses, dimensions, storage types and inline scalings (only 7 `<description>` prefixes added).
- RomRaider-compatible validator (`tools/romraider_xml_export.py::validate_romraider_xml`,
  `require_inline_scaling=True`, target ROM bounds): `valid=True`, **0 errors**, 1 warning
  (pre-existing baseline overlap `0x10C28..0x10C38` vs `0x10C32..0x10C42`, not altered).
- Full 4,358-item XDF crosswalk: `out/19be2a_bridge/xdf_el19a_crosswalk.json`
  (1,534,998 B, SHA-256 `5f46fd27d7cfc99a1bf41ea127c98dad91595f212a1bc61b8bc8b541ab921234`);
  7 mapped anchors, 4,351 `UNMAPPED` with explicit non-promotion.
- Signature catalog: `out/19be2a_bridge/signature_catalog.json`
  (185,155 B, SHA-256 `97def3e1c992a33e5e75290d4c1dfd05c573622a87bda28af0d24e44d1829255`),
  378 root payloads + axis vectors, `bounds_errors=0`, `root_overlaps=1` (pre-existing).

All generated text artifacts are written LF-canonical (`tools/build_xdf_el19a_xml.py::write_lf`
and `tools/simple_rom_table_finder.py`) so Windows CRLF checkouts and Linux CI hash identically.

## Super-simple generic ROM table finder

`tools/simple_rom_table_finder.py` — one CLI, two deterministic passes over **any** ROM:

1. `EXACT_PAYLOAD`: discriminating (>=4 B, >=2 distinct, <=32 occurrences) signature byte search.
2. `AXIS_ANCHORED_NEAR`: exact catalog axis vector (<=16 occurrences, >=8 cells, >=4 distinct),
   bounded ±4 B body search with same geometry/width and `pattern_score >= 0.75`.
3. Catalog-independent `axis_leads`: strictly increasing, constant-step (<=1 step variance)
   sequences matching XDF-derived axis domains (`X*0.78125`, `X*50`, `X-50`, `X*12.5`, `X*25`,
   `X*102.4`), contained windows collapsed, ambiguous domains preserved.

Every hit's bytes are read from the input ROM and hash-verified; all results carry
`is_target_proof=False`, `semantic_equivalence_asserted=False`.

| Target ROM | SHA-256 (prefix) | Exact | Axis-near | Axis leads | Output SHA-256 (LF) |
|---|---|---:|---:|---:|---|
| `VERSA f501.bin` (EL19A) | `bfe037e8` | 240 | 19 | 346 | `ad8ebe336ad80fa1cceeb7d355ad62970e02ed857774a89c9e05869ccf52875d` |
| `23710-EL13A-08-C11-MR18DE-CVT.bin` | `50acb08f` | 192 | 14 | 358 | `dd2fe0c5bae1189f3874e5bd6fa8ce577ca40ccb8ebd79426fd623b68875a2e3` |
| `23710-EE310-07-C11-MR18DE-MT.bin` | `680be19d` | 107 | 0 | 135 | `37454db8013ffc60b0cc72f7df879003a5d6df0de5c08bfc62c58cfaea322d6e` |
| `Nissan Tiida_C12W_3DD9A_705828N.bin` | `28119daa` | 48 | 0 | 280 | `8baa4986356746699222f0199df08222019248cb905a6c012053353b27443d1d` |

EL19A self-recovery: **227/378** catalog root addresses recovered at their exact V23 address
(remaining 151 are small/flat/common-payload signatures deliberately excluded as
non-discriminating, not false negatives).

## Verification / regression

- `python -m unittest tests.test_xdf_el19a_bridge -v`: **5/5 OK** (XDF pin & 4,358-item
  geometry; literal-address refutation; baseline structural parity; RomRaider validator;
  catalog/finder target-byte integrity; cross-ROM non-copying).
- `python -m unittest tests.test_ncfc_corpus tests.test_nissan_calibration_fingerprint_index tests.test_xdf_el19a_bridge -v`: **15/15 OK**.
- Full suite on this Windows CRLF checkout (`python -m unittest discover -s tests -p "test_*.py"`):
  **731 tests → 712 pass, 5 skipped, 11 failures, 3 errors**, all 14 attributable to the
  Windows CRLF smudge or an absent local staging artifact, with zero regressions from this work:
  - `tests/fixtures/romtool/synthetic_inputs.json`: 70,803 raw − 2,102 CRLF = 68,701
    LF-canonical bytes (exact pin).
  - `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E.reader_trace.json`: raw SHA-256
    `64479cbf...` → LF-canonical `f6e49080123babebb89d4d97cb9c41a708d33a1752becbad45b78219a05127bb`
    (exact expected pin).
  - `test_curated_romraider_xml`: `out/v23_staging/wo90358_v2/EL19A_SH7058_tunable_v23.preview.xml`
    not present in this fresh checkout.
  - New CI workflow `.github/workflows/xdf-el19a-v23-bridge.yml` runs on an Ubuntu LF
    checkout and enforces all four input pins, V23 baseline hash, enriched XML hash,
    finder counts and 22 focused tests.

## WO90351 full-crosswalk NCFC build (unblocked on full checkout)

`python tools/build_ncfc_corpus.py --with-kb` consumed the full pinned
`nissan_xml_table_payload_crosswalk.tsv.gz` (26,700,402 B, 455,481 rows / 57 images,
SHA-256 `f1f64c58b5fb41672c507b2cb1b054d807be56586754831e5c6a67615a0cef9a`):

- `out/ncfc/ncfc_unified_index_v1.json.gz`: 1,973,751 B, raw SHA-256
  `a32a14a4c7bfead10831871c7c1358d0b7803b6dff825c2639e36cc24935b94b`,
  deterministic ID `82e18d59a884e079`, 742 EM43A rows quarantined, denominators not collapsed.
- `out/ncfc/ncfc_source_audit.json`: 11,214 B, raw SHA-256
  `96fd6df9986131ac8dca664d2de6488950f48d8430765ad7c1e68533d8ce025a`.
- EL19A expected-vs-found: 758 V22 targets → 342 `EXACT_PAYLOAD_AND_GEOMETRY`,
  177 `SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN` (near-pattern), 6 `AXIS_VECTOR_EXACT`,
  4 `GEOMETRY_AND_LINKED_CFG_OR_LEAD`, 3 `SCALAR_OR_LOW_CONFIDENCE_GEOMETRY`,
  226 `TARGET_LOCAL_ONLY`; 720 contradictions retained; expected SH7058 families
  14 exact + 207 near, **34 missing** (down from 54 on the 7,926-row subset);
  `em43a_excluded_from_expected_set=True`.

## Honest scope limits

- This is a **complete V23 baseline XML with a complete 4,358-item XDF crosswalk**, not a
  claim of OEM-proven EL19A functional identities. Only 7 target addresses have
  evidence-gated XDF anchors; the XDF itself cannot prove EL19A semantics or scaling.
- The simple finder locates catalog-anchored tables and XDF-domain axis leads in any ROM;
  it does not claim exhaustively naming every function in an arbitrary ECU architecture.
- WO90351 remains OPEN pending full LF CI readback and resolution of the
  `16/374` direct-indexed V22 roots and `134/152` unattached explicit/shared V22 axes.
