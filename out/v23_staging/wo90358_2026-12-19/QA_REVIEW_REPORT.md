# WO90358 V23 Staging QA Review (independent)

- Repo: `C:\Users\Vivian\AppData\Local\Temp\opencode\EL19A-repo`
- Base: `main` @ `d87b1eb2ed837e4a59162ff00ffcd16213aabceb` (WO90366 closure)
- Reviewed staging run: `out/v23_staging/wo90358_2026-12-19/`
- Scope: independent QA of existing WO90358 staging result only. No WO90366/WO90355-57 re-trace, no discovery expansion, no new scanner.

## Verdict
**STAGING_QA_PASS_WITH_DOCUMENTED_LIMITATIONS**

### Corrective follow-up (this review branch)
- Normalized `WO90366_IGNITION_RAW_FIX` addresses to consistent uppercase (`0X09B2E/0X09C2E/0X09DAE`) in `tools/v23_staging_preview.py`.
- Fixed generator so ignition quarantine actually rewrites root scaling + scaling child to `Raw_UBYTE` (`expression=x`, `to_byte=x`, raw unresolved-unit label); regenerated preview confirms all three maps are raw (no `x-64` degree scaling).
- Updated `tools/v23_preview_audit.py` to allow/record only those 3 intended structural scaling diffs; any other structural diff still fails.
- Added regression test `test_ignition_raw_quarantine_and_10aa4_geometry` (checks all 3 ignition roots + 0x10AA4 geometry and unavailable-quarantine marker).

## 1) Working tree / diff review
- Intended changed tracked files across the review commits: `CONTROL/WO90358.md`, `tools/reconcile_wo90358_v23.py`, `tools/v23_preview_audit.py`, `tools/v23_staging_preview.py`, and `tests/test_v23_staging_preview.py`.
- Staging artifacts added under `out/v23_staging/wo90358_2026-12-19/` (review branch deliverable).
- Unrelated untracked path left untouched and not committed: `EVIDENCE/EXTERNAL_NISSANECU_MIRAHEZE_WIKI/`.
- `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` unchanged and byte-identical to staging copy (`SHA256=82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`, size 373537).

## 2) 0x10AA4 inspection (direct)
- Object present in preview XML: `RAW_0x10AA4_2D_IMPL_uint16_16x1 [RAW]`, `type=2D`, `storageaddress=0x10AA4`, `storagetype=uint16`, `endian=big`, `sizey=16`, scaling `Raw_UWORD` (raw expression `x`).
- Static axis: 16-point raw UWORD grid `0..61440` step `4096` (`0x0000..0xF000`, step `0x1000`), physical unit unresolved.
- Target ROM bytes (`VERSA f501.bin`, pinned SHA256 in manifest) at `0x10AA4` (32 bytes / 16 UWORD BE): `04FF 3FFF 6CFF 8DFF A1FF AEFF B6FF BCFF C1FF C5FF C7FF C9FF CAFF CBFF CCFF CCFF`.
- Extent is 32 bytes: `0x10AA4..0x10AC4` exclusive; no overlap with `0x10AC4` (which starts at `0x10AC4` and is a separate existing 16x1 UWORD constant surface). Independent span check confirms no new overlap.
- No donor symbol and no physical-unit claim in name/description/scaling; description states target-backed raw placement only and unresolved physical domain/output unit.

## 3) XML warning classification (all 170)
Compared workbench `xml-audit` for V22 baseline vs V23 preview (same ROM/reader source):
- V22: 374 tables / 384 axes / errors=0 / warnings=170 / unavailable=0 / valid=True
- V23: 375 tables / 385 axes / errors=0 / warnings=170 / unavailable=0 / valid=True
- **No new warnings introduced; no warning category changes.**

Counts by category (V22 == V23):
| code | count | class | assessment | representative examples |
|---|---:|---|---|---|
| `flat_table_payload` | 148 | pre-existing | harmless/expected presentation-or-data warning (all decoded elements share one value); not missing axis/geometry/bounds/overlap defect | `0x09F7E RAW_0x09F7E_3D_AXIS_uint8_4x4 [CONST]`; `0x0A092 RAW_0x0A092_3D_AXIS_uint8_8x8 [CONST]`; `0x0A3C2 RAW_0x0A3C2_3D_AXIS_uint8_4x4 [CONST]` |
| `pointer_like_payload` | 21 | pre-existing | harmless/expected caution for raw/constant-looking UWORD tables whose values fall in ROM-pointer-like range; no proven geometry/bounds/overlap defect | `0x0BB56 RAW_0x0BB56_3D_AXIS_uint16_16x16 [CONST]` (fraction 1.0); `0x0C2D6 RAW_0x0C2D6_3D_AXIS_uint16_8x8 [CONST]` (1.0); `0x0C756 RAW_0x0C756_3D_AXIS_uint16_16x8 [CONST]` (1.0) |
| `overlapping_table_extents` | 1 | pre-existing | real overlap warning but **pre-existing in V22** (not introduced by V23); documented, not fixed in this QA | `RAW_0x10C28_2D_CONSTANT_ZERO_UWORD_8x1 [SH7058-TARGET; ALL-ZERO; NON-TUNABLE]` span `[68648,68664)` overlaps `RAW_0x10C32_2D_IMPL_uint16_8x1 [CONST]` span `[68658,68674)` |

No missing-axis/geometry/scaling/bounds defects were evidenced by these warnings. No actual defect required code/data fix beyond documentation.

## 4) Rejection/quarantine ledger placeholder
- Intended normalizer baseline `out/v23_staging/el19a_repro_v1/rejection_quarantine_ledger.tsv` is **not available** in this workspace (no other ledger found).
- Staging now contains explicit placeholder TSV header only (`rejection_quarantine_ledger.tsv`) plus `rejection_quarantine_ledger.UNAVAILABLE.txt` marker.
- `tools/v23_preview_audit.py` was fixed to report `quarantine_ledger_status=UNAVAILABLE_NORMALIZER_BASELINE_MISSING` (not "PRESENT"). Build/audit must not claim quarantine deliverable is complete.

## 5) Bounds / pairwise overlap verification
- Workbench xml-audit: all roots have `in_rom_bounds=true`; `error_count=0`; no new overlap warning.
- Independent XML+ROM span check (all roots + addressed axes): **0 out-of-bounds roots/axes**; **0 new pairwise overlaps vs V22**.
- Totals: 375 roots + 203 addressed axes checked for bounds. Pairwise overlap relations total 106, identical to V22 baseline (not introduced by V23): 103 same-address shared-axis/axis-root reuse cases (pre-existing), 1 pre-existing same-address different-extent case (`0x0CD56` axis 16x1 u16 vs root 16x16 u16), 2 pre-existing partial overlaps (`0x10BAE` root / `0x10BB8` axis host relation; `0x10C28` / `0x10C32`).
- Limitation: workbench axis records do not expose `end_exclusive`/`in_rom_bounds` fields; explicit XML+ROM span check was used (and is recorded).

## 6) Tests / regression
Commands run (exact):
- `python -m py_compile tools/reconcile_wo90358_v23.py tools/v23_staging_preview.py tools/v23_preview_audit.py` ? PASS
- `python -m pytest -q tests/test_v23_staging_preview.py tests/test_v23_candidate_normalizer.py` ? **13 passed, 1 skipped** (includes `test_ignition_raw_quarantine_and_10aa4_geometry`, covering the three raw ignition scalings, 0x10AA4 geometry, and unavailable-ledger marker).
- `python tools/reconcile_wo90358_v23.py --out out/v23_staging/wo90358_2026-12-19/wo90358_v23_reconciliation.json` ? PASS (`total_records=759`, `added_missing_candidates=["0x10AA4"]`, `scalar_operand_ledger_count=7`, `wo90366_input_rows=8`)
- `python tools/v23_staging_preview.py --out-dir out/v23_staging/wo90358_2026-12-19 --normalizer-dir out/v23_staging/el19a_repro_v1` ? PASS (`preview_roots=375`, `preview_axes=385`, `added_root_tables=1`, V22 baseline hash-verified unchanged)
- `python tools/nissan_sh705x_workbench.py xml-audit --xml out/v23_staging/wo90358_2026-12-19/EL19A_SH7058_tunable_v23.preview.xml --rom "VERSA f501.bin" --reader-source CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json --json-out out/v23_staging/wo90358_2026-12-19/preview_xml_audit_workbench.json` ? PASS (`valid=True`, errors=0, warnings=170)
- `python tools/v23_preview_audit.py --preview-dir out/v23_staging/wo90358_2026-12-19 --report-json out/v23_staging/wo90358_2026-12-19/preview_audit_report.json` ? PASS (`READY_FOR_HUMAN_RELEASE_REVIEW`, failures=0)
- `python tools/run_golden_corpus_validation.py --out-dir out/golden_validation_wo90358_2026-12-19` ? **BLOCKED/NOT RUN** (`FileNotFoundError: Missing golden ROM: EVIDENCE\VERSA f501.bin`; runner expects corpus ROMs under `EVIDENCE/`)

Not run: no dedicated pytest for `reconcile_wo90358_v23.py` / `v23_preview_audit.py` (smoke/compile/audit commands used instead). Golden corpus regression not completed due missing corpus layout in this worktree.

## 7) Manifest/source pinning
`build_manifest.json` pins V22 XML, target ROM, reader source, normalizer-manifest path (missing), WO90366 manifest/TSV/report, WO90355-57 trace bundle files present, tool scripts, and output SHA256/sizes. `wo90358_v23_reconciliation.json` also pins input hashes including V22 XML, WO90366 TSV, and trace/manifest files. EL91A benchmark remains BLOCKED in report; WO90351 remains OPEN (not claimed).

## 8) WO90358 checkpoint
`CONTROL/WO90358.md` updated to reflect trace bundles committed/present and this staging run exists; WO90358 remains **not closed** (EL91A blocked, WO90351 open, full golden regression not completed here, quarantine ledger baseline unavailable).

## Remaining limitations / blockers
- EL91A precision/recall calibration BLOCKED (ROM/expected-positive manifest unavailable).
- WO90351 corpus/fingerprint/expected-set accounting still OPEN/not executed.
- Full golden-corpus regression suite not completed in this worktree (missing `EVIDENCE/VERSA f501.bin` / corpus layout expected by runner).
- Normalizer rejection/quarantine baseline ledger unavailable in workspace; only explicit placeholder emitted.
- Pre-existing V22 overlap warning `0x10C28/0x10C32` remains (not introduced by V23; not modified).
- Staging-only; no production/release XML promotion. V22 unchanged.
