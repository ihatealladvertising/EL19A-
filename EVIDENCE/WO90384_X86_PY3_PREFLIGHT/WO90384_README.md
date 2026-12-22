# WO90384 — x86 Python 3 Integration and Passive CAN Preflight

Isolated project copy based on WO90382 and WO90383. **Synthetic/preflight only.**
No installed hardware DLL, physical adapter, vehicle CAN bus or ECU was accessed.
The hardware-loading gate remains disabled.

## Key deliverables

- `runtime/python312_x86/python.exe` — isolated official CPython 3.12.10 x86
  embeddable runtime (32-bit Python 3).
- `native_fake/py3_x86_runner.py` — runs the actual WO90382 raw CAN and
  ISO15765 harness through the WO90383 bridge with the native fake x86 DLL.
- `evidence/X86_PY3_TEST_RESULTS.md/.json` — interpreter confirmation,
  ABI checks, acceptance checks and 20/20 scenario results.
- `evidence/x86_py3_runs/<scenario>/` — WO90382-format JSONL evidence.
- `reports/x86_py3/<scenario>/` — analyzer reports (`report.md`,
  `report.json`, `hashes.json`) for all 20 runs.
- `preflight/experiment_a.py` — passive, receive-only Experiment A config and
  `ReceiveOnlyBackend` with no transmit capability.
- `evidence/EXPERIMENT_A_CONFIG.json` — ready-to-review Experiment A config.
- `evidence/EXPERIMENT_A_OPERATOR_CHECKLIST.md` — operator checklist.
- `preflight/verify_modes.py` — Experiment A validation and preserved
  Experiment B gating checks.
- `evidence/MODE_SEPARATION_VERIFICATION.json` — mode separation results.
- `evidence/PYTHON_RUNTIME_PROVENANCE.json` — runtime provenance and SHA-256.
- `evidence/WO90384_RUN_REPORT.md` — full report and remaining blockers.
- `MANIFEST_WO90384.sha256/.json` — new manifest for WO90384 outputs.

## Key commands

Run from the project root.

```bash
# x86 Python 3 native fake DLL integration runner (20 scenarios)
./runtime/python312_x86/python.exe native_fake/py3_x86_runner.py

# Mode separation and Experiment A validation
./runtime/python312_x86/python.exe preflight/verify_modes.py

# Full pytest suite in 32-bit Python 3 (native x86 tests active)
./runtime/python312_x86/python.exe -m pytest -q

# Generate analyzer reports for all x86 Python 3 runs
./runtime/python312_x86/python.exe scripts/generate_x86_py3_reports.py

# Build WO90384 manifest
./runtime/python312_x86/python.exe scripts/make_manifest_wo90384.py
```

## Safety

- `HARDWARE_DLL_LOADING_ENABLED = False`; no flag, config or environment variable
  can enable live hardware loading.
- Only `native_fake/build/j2534_fake_x86.dll` (reviewed synthetic fake) is loaded.
- Experiment A uses protocol 5, 500000 baud, `PASS_FILTER`, mask/pattern
  `00 00 00 00`, and no transmit capability. No provisional `0x7E0`/`0x7E8`
  addressing is used.
- Experiment B configuration is preserved and separately gated; it was not run.
- WO90382 and WO90383 directories and manifests remain unchanged.
- See `evidence/WO90384_RUN_REPORT.md` for remaining blockers.
