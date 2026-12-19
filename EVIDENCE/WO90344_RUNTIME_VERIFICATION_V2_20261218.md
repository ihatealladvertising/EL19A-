# WO90344 — Additional provenance and supported-Node verification (2026-12-18)

## Part A — Run provenance addendum

The local worker reports that `WO90344_PROVENANCE_ADDENDUM_V1.md` was written and contains:

- all 11 per-run manifest SHA-256 values extracted from the fresh evaluator JSON;
- validation of the previously supplied report hashes;
- source-pin comparison for `tools/context_aware_scantool.py`;
- artifact locations and unresolved provenance.

The full addendum is retained locally at the worker-reported path/location; its complete contents and all 11 individual hashes were not included in the summary supplied to this repository update, so they are not duplicated here.

**Unresolved source attribution:** the scan-time `context_aware_scantool.py` pin beginning `db6bef11...` matches no known commit among the revisions checked. Therefore, do not claim an exact commit for the heavy hybrid/full-evaluator executions from that pin alone. Keep the source attribution unresolved until the full 40-character source hash is compared against the actual worktree file, or another exact source identity is established.

## Part B — Supported Node runtime

The worker installed Node.js **26.15.1** through winget and tested in a disposable worktree at:

`68882b34340f3c78843c9c44712c07a7b035140e`

Results:

| Check | Result |
|---|---|
| `npm ci` | **FAILED** — package-lock is out of sync / platform-specific optional dependencies missing |
| `npm install` | **SUCCESS** — 129 packages installed |
| `npm run lint` (`tsc --noEmit`) | **SUCCESS** |
| `npm run build` (`vite build`) | **SUCCESS**, 10.97 s |
| Build output | `dist` produced |

Build logs retained locally at:

`C:\Users\Vivian\AppData\Local\Temp\kilo\WO90344_PART_B_BUILD_RESULTS.md`

The disposable worktree was removed. No package or lockfile change is reported as committed.

**Interpretation:** the application builds and type-checks under a Node version satisfying the Vite engine requirement, but reproducible clean installation is **not yet verified** because `npm ci` fails. A successful `npm install` must not be presented as equivalent to a clean lockfile installation. The failure needs independent diagnosis before claiming dependency-install reproducibility.

## Combined workspace conclusion

The controlled workload remains classified **NOT_REPRODUCED**: the workspace stayed connected during the hybrid-bounded and full 11-run benchmark, with no resource-exhaustion/crash/hang event observed. The root cause of the original disconnect is still unknown, and no mitigation has been demonstrated.

Part B establishes successful lint/build under Node 26.15.1, subject to the failed `npm ci` qualification. Part A improves artifact-level provenance but does not resolve the anomalous `db6bef11...` source pin.

WO90344 remains **OPEN**. Its independent pattern-first table-binding, precision/negative-set and held-out portability acceptance gaps are unaffected by workspace stability checks.
