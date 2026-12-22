# WO90384 — x86 Python 3 Integration and Passive CAN Preflight Report

**Status:** SYNTHETIC INTEGRATION COMPLETE — EXPERIMENT A PREFLIGHT READY FOR REVIEW  
**Date:** 2026-12-22  
**Project root:** `C:\Users\Vivian\AppData\Local\Temp\WO90384_x86_Python3_Preflight`  
**Base WO90382:** unchanged; manifest SHA-256 `faf4609350cfcf85c99e8aea3b19d074d9be316aa0cbd81177e38d7495486c6b`  
**Base WO90383:** unchanged; manifest SHA-256 `5ea5a5242600ff98e9f966d980c2647e962b38f8c22f23317730ad12b279113b`  
**Nature of evidence:** synthetic runtime validation against the reviewed native fake x86 DLL and in-process Python fake only.

No installed hardware DLL was loaded. No J2534 function in a real hardware DLL
was called. The physical OpenPort was not opened. No vehicle CAN bus or ECU was
accessed. No request was transmitted to any ECU. No driver, USB, registry or
firmware change occurred. Experiment A and Experiment B were not executed.

## 1. Deliverable 1 — working x86 Python 3 application

### Interpreter architecture confirmation

No 32-bit Python 3 interpreter was installed on the machine. The official
CPython 3.12.10 embeddable **win32** package was downloaded from python.org
and extracted into an isolated folder inside this project:

- Runtime path: `runtime/python312_x86/python.exe`
- Version: `3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 11:58:42) [MSC v.1943 32 bit (Intel)]`
- Pointer width: **32 bits** (`struct.calcsize("P") * 8 == 32`)
- Python major version: **3**
- Archive SHA-256: `084b9eb24cb848605c895d05b738fbc2572efc8b4c18c415a824065864a2b853`
- `python.exe` SHA-256: `afadcb9072665e6d780df6d8ea146e129ac785ea6429ad1dfdae2f330d69c72e`
- Isolation: embedded `python312._pth` launcher configuration, no system
  Python installation changed, no PATH or registry change. Pure-Python pytest
  9.2.0 and its pure-Python dependencies were copied from the installed
  64-bit Python 3.12.10 site-packages into the isolated runtime only so the
  existing automated tests could run in the 32-bit process.
- Full provenance: `evidence/PYTHON_RUNTIME_PROVENANCE.json`.

### Integration result

The actual WO90382 application (`raw_can/receiver.py` and `app/diagnostic.py`)
ran under the genuine 32-bit Python 3.12 process through the WO90383 bridge
(`app/j2534_bridge_x86.py`) and loaded only the reviewed native fake DLL
`native_fake/build/j2534_fake_x86.dll`:

- Fake DLL SHA-256: `2cb67a091a570227dea21d6153054ccad0ca4244c9fd5d1b19ed48c50e3cabda`
- PE architecture: x86 (`0x014C`), `PASSTHRU_MSG` size 4152 bytes, offsets
  verified, stdcall calls resolved and executed.
- No change was required to the WO90382 application modules. Compatibility
  additions in this project are the new preflight module, the x86 Python 3
  runner and tests, plus small analyzer report fixes to use `result.json`
  checks and skip native fake records that lack analyzer-compatible
  `FilterType` arguments.
- `HARDWARE_DLL_LOADING_ENABLED` remains `False`; no installed hardware DLL
  path or hash was loaded.

### Test results

| Test layer | Interpreter | Result | Evidence |
|---|---|---|---|
| Native fake DLL harness scenarios | 32-bit Python 3.12.10 | **18/18 passed** | `evidence/X86_PY3_TEST_RESULTS.md/.json`, `evidence/x86_py3_runs/` |
| Experiment A synthetic preflight scenarios | 32-bit Python 3.12.10 | **2/2 passed** | `evidence/X86_PY3_TEST_RESULTS.md/.json`, `evidence/x86_py3_runs/experiment_a_*` |
| Existing + new pytest suite (raw, ISO, errors, cleanup, analyzer, bridge) | 32-bit Python 3.12.10 | **51 passed, 1 skipped** | `evidence/WO90384_PYTEST_RESULTS_X86.txt` |
| Same pytest suite (cross-check) | 64-bit Python 3.12.10 | **49 passed, 3 skipped** | `evidence/WO90384_PYTEST_RESULTS_X64.txt` |

The one skipped test in the 32-bit run is the 64-bit process refusal test in
`tests/test_bridge.py` (expected to skip in a 32-bit process). The three
skipped tests in the 64-bit run are the native x86 fake DLL tests (expected
to skip without a 32-bit process). All skips are expected.

Native x86 Python 3 scenarios covered:

- Raw CAN: success, empty, timeout, receive error, connect failure, filter
  failure, disconnect failure.
- ISO15765: success, open failure, connect failure, filter failure,
  RX-clear failure, write failure, write-zero-count mismatch, read failure,
  timeout, disconnect failure, close failure.
- Experiment A: synthetic raw success and synthetic raw empty.

### Acceptance results

| Requirement | Result |
|---|---|
| Genuine 32-bit Python 3 process confirmed | **Pass** — 32-bit, Python 3.12.10 x86 |
| Native fake DLL loads successfully | **Pass** — reviewed fake DLL only |
| Raw CAN uses protocol 5 and PASS_FILTER | **Pass** — all raw scenarios |
| Raw CAN records zero transmit calls | **Pass** — API count and native fake count zero in every raw and Experiment A scenario |
| ISO15765 uses protocol 6 and FLOW_CONTROL_FILTER | **Pass** — all ISO scenarios |
| ISO15765 performs at most one write and never retries | **Pass** — at most one write; write failure and zero-count mismatch stop with no read or retry |
| Full evidence reports generated | **Pass** — 20 analyzer reports in `reports/x86_py3/` with report.md, report.json, hashes.json |

## 2. Deliverable 2 — Experiment A ready-to-review configuration

Prepared configuration: `evidence/EXPERIMENT_A_CONFIG.json`  
Prepared by: `preflight/experiment_a.py`  
Validation: `evidence/MODE_SEPARATION_VERIFICATION.json` (all checks passed)

| Parameter | Configuration |
|---|---|
| Protocol | CAN (`5`) |
| Baud | `500000` |
| Filter | `PASS_FILTER` (`1`) |
| Mask | `00 00 00 00` |
| Pattern | `00 00 00 00` |
| Transmission | Prohibited |
| Diagnostic addressing | None; `0x7E0`/`0x7E8` not used |
| Diagnostic payloads | None |
| Capture duration | Configurable; default `5000` ms (poll count derived from duration) |
| Hardware gate | Disabled |

Implementation properties:

- `ReceiveOnlyBackend` exposes only receive/cleanup calls. It has no
  `write_msgs`, `start_periodic_msg`, `stop_periodic_msg` or
  `set_programming_voltage` method.
- `RawCanReceiver` still preserves complete frames: CAN identifier, payload,
  full raw bytes, `DataSize`, `RxStatus`, `TxFlags`, `Timestamp` and raw API
  fields. Malformed short messages are preserved separately.
- Cleanup always attempts stop filter, disconnect and close in order and
  records each result.
- Results are written as machine-readable JSON (`result.json`) and JSONL
  (`probe.jsonl`, `j2534_api.jsonl`, `native_fake.jsonl`) plus human-readable
  analyzer Markdown reports.
- An empty capture is reported as `no_frames_observed` and explicitly
  **INCONCLUSIVE** unless independent evidence establishes that the vehicle
  network was producing observable traffic. The result includes
  `independent_vehicle_traffic_evidence: null` unless such evidence is supplied
  outside the harness.
- Operator checklist: `evidence/EXPERIMENT_A_OPERATOR_CHECKLIST.md` covers
  ignition state, vehicle connection, battery condition, expected bus activity,
  capture interpretation, cleanup and stop conditions.

## 3. Deliverable 3 — Experiment B remains preserved and gated

Verified in `evidence/MODE_SEPARATION_VERIFICATION.json`:

- Protocol `6` (ISO15765), filter `3` (`FLOW_CONTROL_FILTER`).
- Filter mask/pattern/flow bytes `00 00 07 FF`, `00 00 07 E8`, `00 00 07 E0`.
- Provisional request CAN ID `0x7E0`; provisional response CAN ID `0x7E8`;
  `addresses_verified=false`.
- Exactly one proposed request `01 00` (`000007E00100`).
- No automatic retry. A write failure or zero returned count stops without a
  read or retry.
- Experiment B was not executed and remains separately gated pending review
  and authorization.

## 4. Deliverable 4 — updated evidence reports

- `evidence/X86_PY3_TEST_RESULTS.md` and `.json` — interpreter architecture,
  ABI, acceptance checks and all 20 scenario results.
- `evidence/x86_py3_runs/<scenario>/` — WO90382-format evidence: `probe.jsonl`,
  `j2534_api.jsonl`, `native_fake.jsonl`, `result.json`.
- `reports/x86_py3/<scenario>/` — analyzer `report.md`, `report.json`,
  `hashes.json` for all 20 scenarios.
- `reports/x86_py3/reports_summary.json` — report index.
- `evidence/MODE_SEPARATION_VERIFICATION.json` — Experiment A and B checks.
- `evidence/EXPERIMENT_A_CONFIG.json` — Experiment A configuration.
- `evidence/EXPERIMENT_A_OPERATOR_CHECKLIST.md` — operator checklist.
- `evidence/PYTHON_RUNTIME_PROVENANCE.json` — isolated runtime provenance.
- `evidence/WO90384_PYTEST_RESULTS_X86.txt` and `_X64.txt` — pytest outputs.

## 5. Deliverable 5 — new SHA-256 manifest

`MANIFEST_WO90384.sha256` and `MANIFEST_WO90384.json` cover the WO90384 project
files except the isolated runtime directory (whose archive and binary hashes
are in `evidence/PYTHON_RUNTIME_PROVENANCE.json`). Base WO90382 and WO90383
manifests are preserved unchanged.

## 6. Deliverable 6 — remaining blockers

1. **Live hardware path remains intentionally disabled.**
   `HARDWARE_DLL_LOADING_ENABLED = False` in `app/j2534_bridge_x86.py`.
   Enabling a hardware DLL load requires a separately authorized, reviewed
   change. WO90384 does not authorize it.
2. **Experiment A has not been run on hardware.** It is prepared and
   synthetically validated only. A physical adapter, vehicle connection and
   separately authorized live session are still required.
3. **32-bit Python 3 is an isolated downloaded runtime, not a system install.**
   It is official CPython 3.12.10 win32 embeddable, extracted under
   `runtime/python312_x86`. The host has no installed 32-bit Python 3. This is
   usable for preflight but should be reviewed for the live host.
4. **No 32-bit `pip` or venv in the embeddable runtime.** Existing pytest ran
   because pure-Python pytest and dependencies were copied into the isolated
   runtime. No additional third-party packages were installed.
5. **Residual WO90371 identity limit.** The x86 WO90371 DLL is confirmed from
   registry provider path, WO90371 result evidence and identical build copy
   (`36b5e378...`), but Drew did not record the loaded file SHA-256.
6. **Provisional CAN addressing.** `0x7E0`/`0x7E8` remain unverified for the
   EL19A / SH7058 and are marked `addresses_verified=false` for Experiment B.
7. **Independent vehicle traffic evidence is absent.** Required before an empty
   Experiment A capture can be interpreted as anything other than inconclusive.
8. **Native `LOG_ENABLE` runtime behavior is unverified.** It was not activated
   and is not required by either mode.
9. **Experiment B is not authorized or executed.** It remains separately gated
   pending review and authorization after Experiment A evidence is reviewed.
10. **No physical test was performed.** No adapter, USB device, registry write,
    driver change, firmware change, vehicle connection or ECU transmission
    occurred.

## 7. Preservation checks

- WO90382 base directory remains unchanged; its manifest verifies.
- WO90383 base directory remains unchanged; its manifest verifies.
- No changes were made to `C:\EL19A-`, `C:\Users\Vivian\wo90351_worktree`, or
  any existing repository.
- Only the reviewed synthetic fake DLLs under `native_fake/build/` were loaded.
- The hardware DLL loading gate remains disabled.
