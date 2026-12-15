# WO70125 — Local Execution Environment Inventory

**Generated:** 2026-12-02
**Work order:** WO70125 (Worker 1)
**Scope:** read-only local environment and availability inventory. No installs, ROM scans, profiling or calibration interpretation.

## 1. Git state

- HEAD commit: `77faef0981bee23d980e7fa25f1db2ddfb65f7a3`
- Audit plan pinned starting commit: `e75b333af3c8829469df39f5f88964f57cfba70c`
- HEAD matches pinned commit: **no** (HEAD is ahead of the pinned commit).
- Branch: `main`
- Worktree clean: **no** — 36 uncommitted entries (pre-existing modified/untracked files from prior work). Treat as a non-clean checkout.

## 2. Operating system

- Caption: Microsoft Windows 10 Pro
- Version: 10.0.19045 (build 19045)
- Architecture: 64-bit (x86_64)
- Shell in use: Git Bash (bash) on Windows.

## 3. Core tools

| Tool | Status | Version / path |
|---|---|---|
| git | available | 2.56.0.windows.2 |
| python | available | 3.12.10 — `C:\Users\Vivian\AppData\Local\Programs\Python\Python312\python.exe` |
| python3 | not available | Microsoft Store execution alias stub; not usable |
| pip | available | 25.0.1 — `...\Python312\Scripts\pip` |
| PowerShell | available | Windows PowerShell 5.1 (via powershell.exe) |
| 7-Zip (7z/7za) | not available | not on PATH |
| unzip | available | `/usr/bin/unzip` (Git Bash) |

## 4. IDA and SH3B processor module

- IDA 7.3: installed at `C:\Program Files\IDA 7.3`. Executables: `ida.exe`, `ida64.exe`, `idat.exe`, `idat64.exe`. **SH3 processor module present**: `C:\Program Files\IDA 7.3\procs\sh3.dll` (+ `sh364.dll`). Headless launch probe (`idat.exe`) printed "Thank you for using IDA. Have a nice day!" and exited within 10 s — installation launches.
- IDA Freeware 7.7: installed at `C:\Program Files\IDA Freeware 7.7`. **No SH3/SH705x processor module** (no `sh3*` files found).
- Hex-Rays IDA Pro: **not installed** as a separate application; only proccache lists exist under `%APPDATA%\Hex-Rays\IDA Pro`.

Conclusion: SH3B/SH705x disassembly is available via IDA 7.3 only; IDA Freeware 7.7 cannot load SH3.

## 5. Python package availability (no installs performed)

Available optional packages: numpy, pandas, capstone, PIL, openpyxl.

Missing optional packages: scipy, lxml, pyelftools, pydantic, rich, tqdm, yaml (PyYAML), requests, bs4 (beautifulsoup4), xlsxwriter, zstandard, lz4.

Stdlib-only tools (json, csv, hashlib, ast, argparse, etc.) run without any optional dependency. Tools needing scipy/lxml/requests/etc. are not runnable locally as-is; CI (ubuntu-latest / Python 3.11) may provide them.

## 6. Local paths and file counts

| Path | Status | Detail |
|---|---|---|
| `E:\Nissan Consult` | present | 202 top-level entries |
| `E:\Nissan Consult\_staging_profiles` | present | 78 files (77 `.json` + 1 `.log`) |
| `E:\Nissan Consult\ReproProgramming` | present | 16,583 files |
| `EL19A-/tools` | present | 77 files |
| `EL19A-/lib/romtool` | present | 12 files |
| `EL19A-/tests` | present | 18 files |
| `.github/workflows` | present | 5 workflows |

Repository file-extension counts (top): md 2045, tsv 255, json 167, zip 149, py 141, gz 46, pyc 45, PNG 44, bin 38, txt 37, dat 31, xml 27, pdf 23, csv 21, s19 13, jsonl 13, rar 11, tsx 9, a2l 9, png 8, ols 8, jpg 8, hex 8, yml 5, xlsx 5.

## 7. ROM/support-asset presence (repository)

Repository contains ROM/support-format files: 38 `.bin`, 31 `.dat`, 13 `.s19`, 8 `.hex`, 9 `.a2l`, 8 `.ols`, 5 `.xlsx`, plus archives (149 `.zip`, 11 `.rar`, 46 `.gz`). Full corpus hashing was not performed per WO scope.

## 8. GitHub Actions workflows

Five workflows present: `nissan-rom-family-index.yml`, `reader-trace-static-flow-production.yml`, `sh7058-cross-rom-exports.yml`, `sh7058-scanner-tests.yml`, `wo-ownership.yml`. Per audit plan, CI runs on ubuntu-latest with Python 3.11.

## 9. Classification summary

- **Local-only:** IDA 7.3 + sh3.dll (Windows-only, manual); `E:\` paths (Nissan Consult corpus, staging profiles, ReproProgramming) are local-drive only and unavailable to ChatGPT/GitHub runners.
- **Portable (stdlib-only):** tools relying only on Python stdlib run anywhere Python 3.11+ exists (ChatGPT, CI, local).
- **CI-executed:** the 5 GitHub Actions workflows (ubuntu-latest, Python 3.11); optional deps (scipy, lxml, etc.) may be installed there.
- **Unknown:** whether IDA-dependent steps can be reproduced without IDA; whether local E: corpus has been fully reconciled to repository assets (pending WO70125-class local inventory, now complete).

## Artifacts

- `EVIDENCE/TOOLCHAIN_AUDIT/LOCAL_EXECUTION_ENVIRONMENT_2026-12-02.json`
- `EVIDENCE/TOOLCHAIN_AUDIT/LOCAL_TOOL_AVAILABILITY_2026-12-02.tsv`
- `EVIDENCE/TOOLCHAIN_AUDIT/LOCAL_ENVIRONMENT_REPORT_2026-12-02.md`