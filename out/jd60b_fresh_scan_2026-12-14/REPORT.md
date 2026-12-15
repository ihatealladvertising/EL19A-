# JD60B fresh structural scan — 2026-12-14

Read-only run. Input was not modified. No tracked repository file was changed.

## 1. Input identity (independently verified)

| Field | Value |
|---|---|
| Path | `E:\Nissan Consult\ReproProgramming\23701JD60B.bin` |
| Size | 1,277,906 bytes (`0x137FD2`) |
| SHA-256 | `c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14` |
| MD5 | `c9998f6d39ca1e40ec9e76209d0986b4` |

Size, SHA-256 and MD5 match the task lock. The run continued.

The task named `/mnt/data/23701JD60B.bin`. That path does not exist on this Windows host. The user supplied the local path above. The hashes prove the bytes are the expected image.

## 2. Tool identity

| Field | Value |
|---|---|
| Repository HEAD | `e429f5fb7bea4f97871b1e051158f742992eb8fe` |
| `tools/context_aware_scantool.py` | version `0.1.0`, SHA-256 `3c6d0f4c6afacd86ed39eba2418355bde51f0d1da08108310a3d06f24233767e` |
| `tools/sh7058_cross_rom_scanner.py` | SHA-256 `1b4545178aa66739dc82e59d32aeb0fdb923b3b0c644e36027a91e40da530087` |
| `lib/romtool/profiles/nissan_sh705x.py` | SHA-256 `a9d10a4b0fca1a7ffd1322b5b7d7fecb0af0e44121d0486b36941140ef1c1952` |
| `lib/romtool/processors/sh705x.py` | SHA-256 `25e9222745262a9991ee7fdf1f62157f443df6a127a274820b4a3dd0b7f18f81` |
| Python | 3.12.10 (`C:\Users\Vivian\AppData\Local\Programs\Python\Python312\python.exe`) |
| Extra dependencies | none beyond the standard library and the repository modules |

All 19 tool sources passed the façade's `tool_source_integrity` stage.

## 3. Exact commands

Run from `EL19A-`:

```
python tools/context_aware_scantool.py \
  --rom "E:/Nissan Consult/ReproProgramming/23701JD60B.bin" \
  --out-dir out/jd60b_fresh_scan_2026-12-14/cas_run \
  --profile UNKNOWN
```

```
python tools/sh7058_cross_rom_scanner.py \
  --el19a "E:/Nissan Consult/ReproProgramming/23701JD60B.bin" \
  --xml CALIBRATIONS/EL19A_release1_conservative.xml \
  --json-out out/jd60b_fresh_scan_2026-12-14/raw/scanner_batch.json \
  --tsv-dir out/jd60b_fresh_scan_2026-12-14/raw/tsv
```

Both commands exited with status 0. stderr was empty for both.

`--profile UNKNOWN` is deliberate. The tool does not infer SH7058 from the file name or from its own design.

## 4. Scanner results (direct observations)

### 4.1 Façade run (`cas_run/`)

| Stage | Status | Result |
|---|---|---|
| `target_decode` | completed | 1,277,906 bytes decoded, no container unwrap |
| `target_metadata` | completed | `fid=null`, `loader=null`, `ramf_ptrs=0`, `bootblock_ff=false`, `ivt_unique=52` |
| `scan` | completed | `helper_count=0`, `call_count=0`, `resolved_call_count=0`, `unresolved_call_count=0` |
| `catalogue` | completed | `candidate_count=0`, `observation_count=0`, `axis_count=0`, `implicit_grid_count=0` |
| `tool_source_integrity` | completed | 19 sources available |
| `reference_index`, `masterrom`, `cross_rom`, providers | not requested | no inputs supplied |

Layout reported by `infer_layout_heuristic` with zero helpers: `code_start=0x20000`, calibration window `0x04000–0x20000`. These are the fallback defaults of an empty helper set, not evidence about this file.

### 4.2 Direct scanner run (`raw/`)

```
=== 23701JD60B.bin (SHA256 c3157a90658d) ===
Auto-discovered helpers: 0 (2D_IMPL=0, 2D_AXIS=0, 3D_IMPL=0, 3D_AXIS=0)
Call sites to lookup helpers: 0 total, 0 with resolved ROM table pointer (0 unique table addrs)
Overlap with Release 1 XML (254 tables): 0 in XML, 0 caller-backed tables NOT in Release 1 XML
Scanner vs XML geometry/type disagreements on matched tables: 0
```

The three JD60B TSVs contain a header row only.

### 4.3 Negative control (same run, same scanner)

The same command scanned seven sibling ROMs. They show the scanner works on this host:

| ROM | Helpers | Call sites | Resolved |
|---|---|---|---|
| `23710-EL13A-08-C11-MR18DE-CVT.bin` | 34 | 377 | 369 |
| `23710-8W83B-08-C11-MR18DE-AT.bin` | 34 | 376 | 367 |
| `23710-EE310-07-C11-MR18DE-MT.bin` | 37 | 325 | 310 |
| `unknown_EM62B_SH7055.bin.zip` | 34 | 338 | 334 |
| `CF48D.bin` | 34 | 375 | 362 |
| `Nissan Tiida_C12W_3DD9A_705828N.bin` | 37 | 753 | 732 |
| `Nissan_Qashqai_2006_2.0i_140_hp_...zip` | 37 | 603 | 597 |

So the zero result for JD60B is a property of the input, not a broken tool.

## 5. Why the scanner found nothing (byte-level evidence)

These are direct observations from `raw/byte_probe.json`, `raw/container_probe.json` and `raw/framing_probe.json`. The scripts only read and slice the file.

1. **No SH-2 vector table.** First longwords are `0xA115004A`, `0x44363042`, `0x11344245`, `0x4A443530`. Reset PC `0xA115004A` is not a plausible SH-2 address. Zero of the 254 remaining vectors point into RAM. Zero are erased.
2. **No erased flash region.** 16,046 bytes are `0xFF` in 11,891 runs. The longest `0xFF` run is 36 bytes. No run is 4 KiB or larger. A raw flash dump of this size would normally show large erased areas.
3. **No power-of-two image size.** 1,277,906 bytes is `0x137FD2`. It is not a multiple of 1024 or 4096.
4. **No nissutils FID framing.** The strings `DATABASE`, `SH70xx` and `LOADERxx` occur zero times. `parse_nissan_metadata` therefore returns `fid=null`. This is why the façade reports no FID.
5. **Fixed record framing.** The 5-byte marker `b8 15 f1 34 82` occurs 21,289 times. The first is at offset 37 (`0x25`). 21,276 gaps between markers are exactly 60 bytes. The last marker is at 1,277,798, with 108 bytes after it. The byte after each marker is an ASCII letter (`H`, `K`, `S`, `X`, `I`, `J`, `Q`, `R`, `Y`, `Z`, about 1,365 times each).
6. **Entropy.** Over 312 blocks of 4 KiB, entropy is 2.138 to 7.108 bits per byte, mean 6.029. 240,799 bytes are `0x00`. All 256 byte values occur.

### 5.1 Identifier strings (observed bytes only)

| String | Offsets |
|---|---|
| `JD60B` | `0x3`, `0x137056`, `0x1378F5` |
| `4BEJD500` | `0x9`, `0x13703B` |

Header bytes `0x00–0x1F`: `a1 15 00 4a 44 36 30 42 11 34 42 45 4a 44 35 30 30 00 c1 e4 50 10 40 00 00 00 00 32 36 30 31 33`.

`4BEJD500` is not in the `TAG\0\0DATABASE\0+SH70xx` framing that the repository uses for a Nissan FID. It stays an observed token. It is not promoted to a confirmed FID, CPU tag or application identity.

## 6. Comparison with the historical record

| Record | Location | Content |
|---|---|---|
| Structural profile | `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_structural_profiles.tsv` line 8611 | `SUMMARY_ONLY`, 1,277,906 bytes, empty `cpu_tags`, empty `nissan_fid_values`, all counts 0, `scan_datasets=historical_mass_scan` |
| Image index | `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv` line 8611 | `SUMMARY_ONLY`, 1,277,906 bytes, `historical_mass_scan`, `23701JD60B.bin` |
| Mass scan result | `EVIDENCE/mass dat scan/scan_results.tsv` line 1504 | `SCANNED`, `cpu_tags=[]`, `fid_tags=["4BEJD500"]`, `helpers=0`, `call_sites=0`, `unique_tables=0` |
| Mass scan details | `EVIDENCE/mass dat scan/scan_details.jsonl.gz` | 431 lines, all `DAT:` records, 0 `raw:` records — no detail record for JD60B |

Reconciliation:

- The historical `SCANNED` label came from `EVIDENCE/mass dat scan/run_workbench_batch.py`, which imports the same `discover_helpers` and `extract_calls` (line 15). `SCANNED` there means "the loader accepted the bytes and the helper scan ran". It does not mean a detailed structural scan completed.
- The historical `helpers=0` agrees with the new run.
- The historical `fid_tags=["4BEJD500"]` came from `tools/nissan_sh705x_workbench.py` `rom_fingerprint` (lines 205–213), which collects loose ASCII tokens. It is not a framed FID. The new run's `parse_nissan_metadata` returns `fid=null` because the framing is absent. Both results agree that no framed FID exists.
- The historical `cpu_tags=[]` agrees with the new run: no `SH70xx` string occurs in the file.
- The historical record has no detail record. The new run adds the first retained detail: `cas_run/` and `raw/`.

## 7. Interpretation limits

- The scanner is a Nissan/Hitachi SH705x lookup-helper and table scanner. It searches offsets `0x04000–0x80000` for four exact instruction idioms. A zero result means "none of those four idioms occur in that window". It does not prove the file has no code.
- The scanner does not identify a CPU. No CPU is claimed here.
- The record framing is an observation of repeated bytes. The record field layout, the meaning of the ASCII type letters and the payload encoding are `UNRESOLVED`.
- No decompression or decoding was attempted. The `1f 8b` and `78 9c` byte pairs found at offsets 262190, 760383, 733727 and 902669 are not shown to be stream starts.
- The file is not shown to be a full image, a partial programming stream or a calibration subset. That question stays open.

## 8. Conclusion

**Partially characterized; still unresolved as a ROM image.**

- The exact hash-verified bytes were processed by the canonical scanner. The scanner ran to completion with exit status 0 and found 0 helpers, 0 calls and 0 tables.
- The bytes are not a raw SH-2 image with a vector table and erased flash. They are a record-framed container with a 60-byte stride and a 5-byte marker.
- JD60B is **not** structurally characterized as an ECU ROM. It is **not** rejected as a file: the loader accepted it. It is **not** identified as SH7058 or any other CPU.

## 9. Artifacts

| Path | Content |
|---|---|
| `out/jd60b_fresh_scan_2026-12-14/cas_run/scan_export.json` | façade scan export |
| `out/jd60b_fresh_scan_2026-12-14/cas_run/catalogue.json` | per-address catalogue (empty) |
| `out/jd60b_fresh_scan_2026-12-14/cas_run/evidence_dossier.json` | run dossier |
| `out/jd60b_fresh_scan_2026-12-14/cas_run/run_manifest.json` | source-pinned manifest |
| `out/jd60b_fresh_scan_2026-12-14/cas_run/run_logs.json` | stage logs |
| `out/jd60b_fresh_scan_2026-12-14/raw/cas_stdout.txt`, `cas_stderr.txt` | façade console output |
| `out/jd60b_fresh_scan_2026-12-14/raw/scanner_stdout.txt`, `scanner_stderr.txt` | direct scanner console output |
| `out/jd60b_fresh_scan_2026-12-14/raw/scanner_batch.json` | combined batch JSON (8 ROMs) |
| `out/jd60b_fresh_scan_2026-12-14/raw/tsv/23701JD60B_c3157a90.{calls,tables,helpers}.tsv` | JD60B TSVs (header only) |
| `out/jd60b_fresh_scan_2026-12-14/raw/byte_probe.json` | header, runs, tokens, vectors |
| `out/jd60b_fresh_scan_2026-12-14/raw/container_probe.json` | hexdumps, magic search, entropy |
| `out/jd60b_fresh_scan_2026-12-14/raw/framing_probe.json` | marker count and gap histogram |
| `out/jd60b_fresh_scan_2026-12-14/probe_jd60b.py`, `probe_container.py`, `probe_framing.py` | probe scripts |
| `out/jd60b_fresh_scan_2026-12-14/proposed_structural_profile_row.tsv` | proposed profile row |
| `out/jd60b_fresh_scan_2026-12-14/PROPOSED_EVIDENCE_UPDATE.md` | proposed repository update |
