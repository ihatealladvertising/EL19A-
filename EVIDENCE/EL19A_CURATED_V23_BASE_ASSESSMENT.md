# EL19A curated V23 base — adoption & evidence-coverage assessment (2026-12-22)


> **Historical snapshot notice — 2026-12-27:** The 2026-12-22 adoption/assessment below records an earlier V23 base (426 roots / 445 axes; SHA-256 `496ec307...`). It is not the current file pin or current census. The canonical checked-in working pair is `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` (472 roots / 462 nested axes; SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`) and `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf` (SHA-256 `77e9729db09d977450d87169a27d6d6449897e870c12e9a96d4804b952256f6a`); current pointers and release status are maintained in `CALIBRATIONS/README.md`, `PROJECT_STATE.md` and `CONTROL/WO90381.md`. This older assessment remains historical evidence and its measured results are not silently recomputed.


**Decision:** `EL19A_8CMCKRN5_curated_v23.xml` (supplied by user) is adopted as the pinned EL19A V23 base for all subsequent XDF-bridge, NCFC, finder and workbench work. It is copied verbatim to `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`; V22 and prior staging artifacts are untouched. Work orders WO90351 / WO90358 remain `IN_PROGRESS`.

## 1. Base pin and structural validation

| Property | Value |
|---|---|
| Path | `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` |
| Bytes | `499,080` (LF-canonical, `0` CRLF) |
| SHA-256 | `496ec3070bf4e8e0423c35f3d6687142a8198cc27cf66ee20e69c4132c448d7b` |
| `xmlid` / `ecuid` / `internalidstring` | `EL19A_8CMCKRN5_CURATED_V23` / `EL19A` / `8CMCKRN5` |
| Top-level roots / child axes | `426` / `445` (871 `<table>`, 871 inline `<scaling>`) |
| Unique storage addresses | `563` (426 roots + 445 axes with shared/dup addresses) |
| RomRaider validator (`require_inline_scaling=True`, target ROM) | `valid=True`, **0 errors**, **0 warnings**, `overlap_warning_count=0` |
| Target-byte bounds (`0x8000..0x100000`, `uint8/int8/uint16/int16`) | `bounds_errors=0`, `root_overlaps=0` |

Compared with the earlier V23 staging preview (`378` roots / `385` axes, `392,181` B, `8f59ed3a...`), the curated base adds **48 top-level roots and 60 child axes** and drops the pre-existing `0x10C28`/`0x10C32` overlap by excluding `0x10C32`.

## 2. Does this + our new evidence completely solve the EL19A XML definition?

**Structurally: yes, to the limit of all target-derived evidence available today. Semantically: no.**

### What is now solved / cross-verified

| Dimension | Result |
|---|---|
| V22 root address coverage | `373/374` — the sole omission is `0x10C32` (deliberately excluded overlapping duplicate of `0x10C28`, which is present) |
| V22 explicit/shared axis coverage | `152/152` — **all** explicit/shared V22 axis addresses present |
| Target ROM byte integrity | `426/426` root extents in bounds, `0` overlaps, all payloads read from `VERSA f501.bin` (`bfe037e8...`) |
| Full-crosswalk NCFC corroboration (`82e18d59a884e079`, 455,481 crosswalk rows) | `307/426` curated roots are `EXACT_PAYLOAD_AND_GEOMETRY`, `14` near-pattern, `4` CFG/lead, `48` target-local-only, `53` outside the V22-derived match set; `508/563` addresses have NCFC entries; EM43A 742 rows quarantined |
| 19BE2A.xdf evidence-gated anchors | **7/7 present** (`0x9B2E`, `0x9C2E`, `0x9DAE`, `0xA552`, `0xB012`, `0xB112`, `0xB212`); `0xA552` uses `Data_Pct_x0p78125` = XDF `X/128*100`; 3 misfire-vs-knock `[?]` conflicts preserved unresolved |
| Simple catalog-driven finder (426-root curated catalog) | EL19A `283` exact + `23` axis-near + `346` XDF-domain axis leads; `271/426` curated root addresses self-recovered at exact V23 address; EL13A `253/18/358`, EE310 `137/0/135`, 3DD9A `79/0/280` |
| Full 4,358-item XDF crosswalk | 7 evidence-gated anchors + 4,351 explicitly `UNMAPPED`, all `is_target_proof=False`, `semantic_equivalence_asserted=False` |

The earlier WO90351 `16/374` roots and `134/152` axes gap was specific to the *exploratory `auto_define_rom` XML path*. On this curated base, address-level placement is effectively closed (`373` of `374` V22 roots with one intentional overlap removal, `152/152` axes, plus 53 additional curated roots and expanded axis set).

### What is still NOT solved (and must not be claimed)

1. **Functional identity / tuning readiness.** Of 426 top-level roots, only `104` sit in `Main//` categories; `322` remain in `Other//` (116 constant/binary-step blobs with tunability unproven, 87 unknown-use 2D curves, 37 legacy-preserved v17/best-guess candidates, 31 M4R cross-arch donor hypotheses, 15 unknown-use 1D scalars, plus smaller buckets).
2. **Physical scalings / units.** Only `33/426` roots carry non-raw scalings. There are **9 root-level V22↔curated scaling differences (plus 4 axis/child diffs, see coverage report)**: 6 conservative reversions to `Raw_*` (`0x095DC`, `0x095E4`, `0x09B2E`, `0x09C2E`, `0x09DAE`, `0x128FE`, `0xF712`) and 7 new/updated provisional scalings (`0x0C0D6`, `0xFEC0`, `0x12B9E`, `0x12BDE`, `0x12C7E`, `0x12CBE`). The XDF `X-64` ignition-degree scaling remains unproven on EL19A even with the 3-maps structural anchor.
3. **Expected-family completeness.** The NCFC full-crosswalk report records **34 missing strict SH7058 template families** (e.g. `MSATH*`, `mMTFDD*`, misfire diagnosis maps, fuel-cut timing, max injector pulsewidth, P-gain computed map). The XDF bridge supplies donor leads for three of them (`Cold`/`High Octane`/`Regular Ignition Trim` ↔ `0x9B2E`/`0x9C2E`/`0x9DAE`) but **no target proof**; the rest remain genuinely unresolved or under different target-derived names.
4. **Cross-architecture evidence boundaries.** M4R/EMS3110 A2L and DDT4All signals remain source-local semantic vocabulary (`is_target_proof=False`, `transfer_applied=False`); 3HN8A HR12DE excluded from MR20 populations; EM43A excluded from the Nissan expected set.
5. **Donor XDF semantics.** `19BE2A.xdf` is VQ40DE/19BE2A (SH7058). Zero literal z-address parity with prior Gemini claims; alignment uses bounded block translations (`+0x1DD`, `+0x25D`, `+0x281`, `-0x17F`), so no XDF role or scaling may be promoted to EL19A without target-byte/axis/cohort corroboration.

## 3. Curated-base derived artifacts (generated 2026-12-22)

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `out/19be2a_bridge/curated_base/EL19A_8CMCKRN5_curated_v23_xdf_enriched.xml` | 502,902 | `ea1f9f93fddde3af2228f105138e8be416925726a3e7530e4e29a1029e51f41e` |
| `out/19be2a_bridge/curated_base/xdf_el19a_crosswalk.json` | 1,535,055 | `069bb9da3217df0b10593954614e8685ac5d384ce2030172748abda6d56b87d5` |
| `out/19be2a_bridge/curated_base/signature_catalog.json` | 204,507 | `2a7567bdeec5eca32861ed186d935034cbee34182108adf52a352696303758be` |
| `out/19be2a_bridge/curated_base/xdf_bridge_report.md` | 5,303 | `edb0c5343f3445270b37f2c6243b9fb6e0e30c0ff6daece1b0dcc4a1fab05667` |

Enrichment adds only 7 non-promoting `<description>` prefixes; `structural parity=True` on all 564 `(address, type)` elements (426 roots + 445 child axes, with shared addresses), and RomRaider validator `valid=True`, 0 errors, 0 warnings.

## 4. Highest-value next moves (maximize existing evidence)

1. **Feed the curated 426-root catalog into the main tool / workbench**: extend `auto_define_rom` and `nissan_sh705x_workbench` to use curated V23 roots+axes as an expected-set overlay, emitting per-root expected-vs-found/missing/conflict accounting instead of sidecar-only NCFC reports.
2. **Triage the 34 missing SH7058 families** against the curated 426 roots by geometry, axis vector, NCFC near-pattern hits and the `346` catalog-independent XDF-domain axis leads — likely resolving several `Other//` entries without inventing names or units.
3. **Attack the 9 root-level V22↔curated scaling diffs (+ 4 axis/child diffs)** with target-side consumer/cohort checks; resolve the 3 ignition maps' bit-7 / `x-64` question before any tuning-ready release.
4. **Keep all XDF, M4R/DDT4All and NCFC donor hypotheses explicitly non-promoting** (`is_target_proof=False`) until target-byte, axis and cohort corroboration exist.

Tests: `python -m unittest tests.test_xdf_el19a_bridge -v` → **8/8 OK** (added curated-base pin, validator, V22 coverage, parity, catalog/finder checks).
