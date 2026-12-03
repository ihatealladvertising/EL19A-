# Static inventory of 44 core ROM tools — 2026-12-02

Source snapshot: `e75b333af3c8829469df39f5f88964f57cfba70c`.

| Tool family | Tools |
|---|---:|
| RomRaider, XML and A2L | 7 |
| EL19A calibration evidence and lineage | 8 |
| Other focused engineering tools | 10 |
| Reader trace and static-flow | 10 |
| ROM loading, discovery and cross-ROM scanning | 5 |
| Nissan SH705x workbench and family index | 4 |

## Workflow evidence

- 28/44 tools have explicit compile evidence in the five sampled latest successful current-workflow logs.
- 9/44 tools have explicit direct-invocation evidence.
- The remaining entries are not proven unused; they may be called indirectly or run in historical/local workflows not sampled here.

## Audit boundary

This inventory joins source paths and Git blob identities to the current Actions compile/invocation matrix. It does not claim that each tool's complete argparse interface, default paths, file I/O, dynamic imports or subprocess calls have been extracted. That work is isolated in WO70126 for ten core scanner/workbench/RomRaider modules. Remaining tool groups should be audited in later bounded work orders.

Raw file SHA-256 is not included because the source-path census recorded Git blob SHA-1 only. Do not label Git blob identity as the file SHA-256.