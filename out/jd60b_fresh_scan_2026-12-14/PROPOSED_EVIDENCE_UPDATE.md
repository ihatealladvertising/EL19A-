# Proposed evidence update — JD60B fresh scan (not applied)

Status: **proposal only**. Nothing below was applied. No commit, merge or push was made.

## Scope

One image: `ROMIMG:c3157a90658d04e7` (`23701JD60B.bin`, 1,277,906 bytes, SHA-256 `c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14`).

## Proposed change 1 — structural profile row

File: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_structural_profiles.tsv`, line 8611.

Current row:

```
ROMIMG:c3157a90658d04e7	c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14	SUMMARY_ONLY	1277906			0	0	0	0	{}	0	0	0	0			historical_mass_scan	23701JD60B.bin
```

Proposed row (in `proposed_structural_profile_row.tsv`):

```
ROMIMG:c3157a90658d04e7	c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14	SUMMARY_ONLY	1277906			0	0	0	0	{}	0	0	0	0			jd60b_fresh_scan_2026-12-14	23701JD60B.bin
```

The only change is `scan_datasets`: `historical_mass_scan` becomes `jd60b_fresh_scan_2026-12-14`.

Reasons:

- `profile_basis` stays `SUMMARY_ONLY`. The new run found no geometry, so `FULL_GEOMETRY` would be false.
- All counts stay 0. The new run confirms 0 helpers, 0 calls, 0 tables.
- `cpu_tags` and `nissan_fid_values` stay empty. The run produced no CPU evidence and no framed FID.
- `scan_datasets` names the new run, so the row is marked as new-run evidence.

## Proposed change 2 — new evidence directory (optional)

Add the run outputs as a new directory, for example `EVIDENCE/JD60B_FRESH_SCAN_2026-12-14/`, containing:

- `REPORT.md`
- `raw/byte_probe.json`, `raw/container_probe.json`, `raw/framing_probe.json`
- `raw/cas_stdout.txt`, `raw/cas_stderr.txt`, `raw/scanner_stdout.txt`, `raw/scanner_stderr.txt`
- `raw/scanner_batch.json`
- `raw/tsv/23701JD60B_c3157a90.{calls,tables,helpers}.tsv`
- `cas_run/scan_export.json`, `cas_run/catalogue.json`, `cas_run/evidence_dossier.json`, `cas_run/run_manifest.json`, `cas_run/run_logs.json`
- the three probe scripts

Keep raw outputs in `raw/` and the interpreted text in `REPORT.md`, as the task requires.

## Paths that would change

| Path | Change |
|---|---|
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_structural_profiles.tsv` | one field in line 8611 |
| `EVIDENCE/JD60B_FRESH_SCAN_2026-12-14/` (new) | new directory, files listed above |

No other file would change. `nissan_rom_image_index.tsv` and `EVIDENCE/mass dat scan/*` would stay as they are, because the new run does not change their content.

## Not proposed

- No change to `cpu_tags`. No CPU is proven.
- No change to `nissan_fid_values`. `4BEJD500` is not a framed FID.
- No change to `profile_basis`. No geometry was found.
- No change to the ROM file, `CONTROL/`, `CALIBRATIONS/`, `FINDINGS/` or the shared tools.
