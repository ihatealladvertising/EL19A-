# WO90270 — Corrected MR20 / EL19A firmware comparison

**Status:** Implementation and first corrected comparison published; WO remains **IN_PROGRESS** pending a fresh artifact from the exact current source head and completion of the six semantic trace rows.

## Decoder correction and identity

The five archive members use the modern Hitachi CONSULT-III Plus ECM-CAN container (`A1 15` header, `8B 15` part records, and `80 15 FC 88 34 82` application frames). They cannot be decoded with the legacy fixed-component `0x8015` Feistel transform. The corrected path validates header/part-record sum8, per-frame CRC-16/X.25 and sum8, the file CRC-16/XMODEM, recovers the per-file Feistel key from repeated encrypted erased-flash words, and checks the decrypted application identity.

All five DATs decode successfully and identify as **SH705828N** from embedded application metadata:

| DAT | Embedded FID | Helpers / calls / table objects |
|---|---|---:|
| BB13D | `2TRKHB4N6` | 37 / 611 / 484 |
| 9AH3E | `2TRKHB4N6` | 37 / 611 / 484 |
| 4ME6B | `2XHK1Q4DP` | 38 / 649 / 511 |
| 9SA1A | `5X11MUNN0` | 38 / 651 / 521 |
| 3HN8A | `4XH5EYFT3` | 37 / 599 / 480 |

EL19A remains `SH705822N / 8CMCKRN5`; 1TRKH1HN6 is a separate `SH705828N` structural donor. The application DATs omit the bootloader/reset-vector block; their `0xFF` prefix is an analysis placeholder, not a recovered boot block. The 3HN8A catalogue vehicle/engine mapping remains disputed and is not used as a processor or application proof.

## BB13D ↔ 9AH3E plaintext reconciliation

| Measurement | Corrected result |
|---|---:|
| Different bytes | **19,028** |
| Contiguous differing runs | **4,069** |
| First difference | `0x08200` |
| Last differing run end (exclusive) | `0x14692` |
| Identical suffix start | `0x14692` |
| Identical suffix length | **964,974 bytes** |
| Agreement over 1 MiB | **98.185349%** |
| Agreement over active application range | **98.125867%** |
| Agreement from inferred `0x20000` code-start candidate to image end | **100%** |

`0x14692` is a verified byte-difference boundary, not an executable/calibration boundary. `0x20000` is a helper-derived heuristic start. The identical suffix and common range are strong shared-code evidence, but executable extent and role still require code/data reference tracing.

The corrected scan produced 36 pairwise comparisons, 4,338 exact nontrivial table-payload-plus-geometry matches, and 5,208 ranked structural helper-profile candidate rows. These matches are not semantic function identities and must not be used to transfer calibration names, units, axes, or ECU behavior without target-side tracing.

## Six-subsystem trace contract

| Subsystem | Current EL19A evidence | Stop boundary still open in BB13D / 9AH3E |
|---|---|---|
| Crank/cam and engine state | Partial capture/period path | CKP/CMP phase, capture edge/timebase, sync-loss state and common consumers |
| MAF and temperatures | ECT/IAT paths partial | Physical MAF transfer, air-mass state and consumers; keep MAF distinct from NTC sensors |
| Fuel and injectors | Four-channel timer sink proven | Upstream fuel quantity, corrections, injector offset, K/dead-time and physical channel mapping |
| Ignition and coils | Timing-to-timer path proven | Dwell strategy and external coil routing |
| Throttle, idle and VTC | ETC target/lag path proven | Idle loop and physical cam-angle/VTC target/solenoid path |
| Diagnostics/protection | Rev-limit to injector-cut path proven | Full DTC/fail-safe graph and other actuator protection endpoints |

These are explicit trace objectives, not completed 2012 function identifications. Semantic closure still requires function-local CFG, dataflow, shared-state, peripheral configuration and final actuator/diagnostic sink evidence.

## Retained CI evidence

The successful corrected MR20 workflow run is [48901711524](https://github.com/ihatealladvertising/EL19A-/actions/runs/48901711524), artifact **16584113064**. Its ZIP SHA-256 is recorded in `artifact_manifest.json`; the manifest also records SHA-256 and byte count for every file inside the artifact. The artifact contains `rom_inventory.json`, the six-subsystem crosswalk, pairwise diff runs/summary, exact table joins, function-profile candidates, bounded CFG candidates, donor XML leads, ciphertext payloads and decoded application images. Binary ROM and ciphertext members remain in the workflow artifact and are not committed as new source ROMs.

The MR20 job passed all 12 crosswalk/decoder regression tests and validated the complete five-DAT population. A separate scanner-workbench job failed two existing calibration-recognition tests because its pinned full-geometry source SHA differs from the observed file SHA; this is outside WO90270 and is explicitly retained as a repository-wide CI blocker, not suppressed. The latest listing-symbol enrichment was added after this artifact run; a fresh artifact from the exact current head is required before WO90270 can be closed.
