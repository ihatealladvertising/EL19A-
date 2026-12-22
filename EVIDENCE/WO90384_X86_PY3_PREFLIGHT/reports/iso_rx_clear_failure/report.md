# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-iso_rx_clear_failure

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-iso_rx_clear_failure
- Mode(s): iso15765, synthetic
- Classification: `rx_clear_error`
- Response classification: `no_response`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 19 across 3 source file(s)
- Layers: fake_backend, j2534_api, probe
- Clock domains (not cross-correlated): native_fake, probe

## Filter configuration

- Source: `j2534_api.jsonl` sequence 3
- Filter type: `3`
- Mask: protocol `6`, flags `0x40`, DataSize `4`, data `000007FF`
- Pattern: protocol `6`, flags `0x40`, DataSize `4`, data `000007E8`
- FlowControl: protocol `6`, flags `0x40`, DataSize `4`, data `000007E0`
- Return code: `0`

## API call sequence

### j2534_api.jsonl (clock domain: probe)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruGetLastError -> PassThruIoctl -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruIoctl -> PassThruGetLastError -> PassThruGetLastError -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruClose`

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

- `j2534_api.jsonl` seq 5: PassThruIoctl rc=7 synthetic native fake RX clear failure
- `native_fake.jsonl` seq 99: PassThruIoctl rc=7 

- Cleanup PassThruStopMsgFilter: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruDisconnect: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.434Z | 10027140000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.435Z | 10027140000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.435Z | 10027140000000 | j2534_api | PassThruStartMsgFilter | api_call | 0 | 000007FF |
| 4 | 2026-12-22T19:32:36.435Z | 10027140000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 5 | 2026-12-22T19:32:36.435Z | 10027140000000 | j2534_api | PassThruIoctl | api_call | 7 |  |
| 6 | 2026-12-22T19:32:36.435Z | 10027140000000 | j2534_api | PassThruStopMsgFilter | api_call | 0 |  |
| 7 | 2026-12-22T19:32:36.435Z | 10027140000000 | j2534_api | PassThruDisconnect | api_call | 0 |  |
| 8 | 2026-12-22T19:32:36.435Z | 10027140000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 96 | 2026-12-22T19:32:36.434Z | 10027140000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 97 | 2026-12-22T19:32:36.435Z | 10027140000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 98 | 2026-12-22T19:32:36.435Z | 10027140000000 | fake_backend | PassThruStartMsgFilter | api_call | 0 |  |
| 99 | 2026-12-22T19:32:36.435Z | 10027140000000 | fake_backend | PassThruIoctl | api_call | 7 |  |
| 100 | 2026-12-22T19:32:36.435Z | 10027140000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 101 | 2026-12-22T19:32:36.435Z | 10027140000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 102 | 2026-12-22T19:32:36.435Z | 10027140000000 | fake_backend | PassThruStopMsgFilter | api_call | 0 |  |
| 103 | 2026-12-22T19:32:36.435Z | 10027140000000 | fake_backend | PassThruDisconnect | api_call | 0 |  |
| 104 | 2026-12-22T19:32:36.435Z | 10027140000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.432Z | 10027140000000 | probe | Iso15765Probe | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.435Z | 10027140000000 | probe | Iso15765Probe | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 4657 bytes — SHA-256 `f813841aac445b7fd88a476e447bea7d9bfb88d26c54ea261e085ef90752a1c6`
- `native_fake.jsonl` — 5471 bytes — SHA-256 `eb2a34931321807420c6fdb36a694aa5301f6c1cbf1f8a2ac25f14df110bd644`
- `probe.jsonl` — 3381 bytes — SHA-256 `61bc2794985c8fa82639f63c6c0e8dde52025d4b43f79c1ade4a08aabf4bf0ef`

