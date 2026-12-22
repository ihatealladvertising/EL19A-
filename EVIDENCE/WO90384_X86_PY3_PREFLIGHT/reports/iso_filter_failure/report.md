# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-iso_filter_failure

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-iso_filter_failure
- Mode(s): iso15765, synthetic
- Classification: `filter_error`
- Response classification: `no_response`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 15 across 3 source file(s)
- Layers: fake_backend, j2534_api, probe
- Clock domains (not cross-correlated): native_fake, probe

## Filter configuration

- Source: `j2534_api.jsonl` sequence 4
- Filter type: `3`
- Mask: protocol `6`, flags `0x40`, DataSize `4`, data `000007FF`
- Pattern: protocol `6`, flags `0x40`, DataSize `4`, data `000007E8`
- FlowControl: protocol `6`, flags `0x40`, DataSize `4`, data `000007E0`
- Return code: `7`

## API call sequence

### j2534_api.jsonl (clock domain: probe)

`PassThruOpen -> PassThruConnect -> PassThruGetLastError -> PassThruStartMsgFilter -> PassThruDisconnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruGetLastError -> PassThruGetLastError -> PassThruDisconnect -> PassThruClose`

## Raw CAN frames

No raw CAN frames recorded in this run.

## Diagnostic transaction

- Request data: `000007E00100`
- Request CAN ID: `0x000007E0` (provisional, addresses_verified=False)
- Response CAN ID: `0x000007E8`
- Write calls: 0; return code `None`; requested 0, returned None
- Response classification: `no_response`; echo seen: `False`
- Returned messages: 0

## Integration checks

| Check | Passed |
|---|---|
| `addresses_marked_provisional` | True |
| `classification_matches_expected` | True |
| `cleanup_results_present` | True |
| `filter_flow_000007E0` | True |
| `filter_is_flow_control_3` | True |
| `filter_mask_000007FF` | True |
| `filter_pattern_000007E8` | True |
| `installed_hardware_dll_loaded_false` | True |
| `j2534_api_jsonl_exists` | True |
| `live_hardware_enabled_false` | True |
| `native_fake_dll_loaded` | True |
| `native_fake_jsonl_exists` | True |
| `native_fake_write_count_matches` | True |
| `no_cleanup_errors` | True |
| `probe_jsonl_exists` | True |
| `process_is_32bit_python3` | True |
| `protocol_is_iso15765_6` | True |
| `request_data_000007E00100` | True |
| `synthetic_true` | True |
| `write_count_matches_scenario` | True |
| `write_count_within_limit` | True |

- Overall scenario passed: `True`

## Errors and cleanup

- `j2534_api.jsonl` seq 4: PassThruStartMsgFilter rc=7 synthetic native fake filter failure
- `native_fake.jsonl` seq 91: PassThruStartMsgFilter rc=7 

- Cleanup PassThruStopMsgFilter: attempted=False, rc=None, ok=True, error=filter was not active
- Cleanup PassThruDisconnect: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.414Z | 10027125000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.414Z | 10027125000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.427Z | 10027140000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 4 | 2026-12-22T19:32:36.427Z | 10027140000000 | j2534_api | PassThruStartMsgFilter | api_call | 7 | 000007FF |
| 5 | 2026-12-22T19:32:36.428Z | 10027140000000 | j2534_api | PassThruDisconnect | api_call | 0 |  |
| 6 | 2026-12-22T19:32:36.428Z | 10027140000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 89 | 2026-12-22T19:32:36.414Z | 10027125000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 90 | 2026-12-22T19:32:36.414Z | 10027125000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 91 | 2026-12-22T19:32:36.414Z | 10027125000000 | fake_backend | PassThruStartMsgFilter | api_call | 7 |  |
| 92 | 2026-12-22T19:32:36.427Z | 10027140000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 93 | 2026-12-22T19:32:36.427Z | 10027140000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 94 | 2026-12-22T19:32:36.428Z | 10027140000000 | fake_backend | PassThruDisconnect | api_call | 0 |  |
| 95 | 2026-12-22T19:32:36.428Z | 10027140000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.414Z | 10027125000000 | probe | Iso15765Probe | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.430Z | 10027140000000 | probe | Iso15765Probe | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 3687 bytes — SHA-256 `62c309385f5f0f0d538f2a383cee7c95553a61b70228a733a71ba2273e010a9c`
- `native_fake.jsonl` — 4297 bytes — SHA-256 `7e68f5c5c3de0ee6262b0a4dfecc335e6a858f184106a0077db1abd8b3e298a4`
- `probe.jsonl` — 3343 bytes — SHA-256 `83f5f80af8370bb013a18129678341c3ac0eeb1ef4c7ff92d7981e15aea69755`

