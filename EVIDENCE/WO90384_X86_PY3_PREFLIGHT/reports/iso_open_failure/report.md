# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-iso_open_failure

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-iso_open_failure
- Mode(s): iso15765, synthetic
- Classification: `j2534_open_error`
- Response classification: `no_response`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 7 across 3 source file(s)
- Layers: fake_backend, j2534_api, probe
- Clock domains (not cross-correlated): native_fake, probe

## Filter configuration

No filter installation call was recorded.

## API call sequence

### j2534_api.jsonl (clock domain: probe)

`PassThruGetLastError -> PassThruOpen`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruGetLastError -> PassThruGetLastError`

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
| `filter_is_flow_control_3` | True |
| `filter_not_installed_before_failure` | True |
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

- `j2534_api.jsonl` seq 2: PassThruOpen rc=7 synthetic native fake open failure
- `native_fake.jsonl` seq 81: PassThruOpen rc=7 

- Cleanup PassThruStopMsgFilter: attempted=False, rc=None, ok=True, error=filter was not active
- Cleanup PassThruDisconnect: attempted=False, rc=None, ok=True, error=channel was not connected
- Cleanup PassThruClose: attempted=False, rc=None, ok=True, error=device was not open

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.407Z | 10027125000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.407Z | 10027125000000 | j2534_api | PassThruOpen | api_call | 7 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 81 | 2026-12-22T19:32:36.407Z | 10027125000000 | fake_backend | PassThruOpen | api_call | 7 |  |
| 82 | 2026-12-22T19:32:36.407Z | 10027125000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 83 | 2026-12-22T19:32:36.407Z | 10027125000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.407Z | 10027125000000 | probe | Iso15765Probe | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.413Z | 10027125000000 | probe | Iso15765Probe | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 967 bytes — SHA-256 `f9ec6f30dee84b0626626991000d72a037ed13f18037cc7c27b0b623cd8b7c21`
- `native_fake.jsonl` — 1662 bytes — SHA-256 `133622a544749350d5f54bf756d454b165be2b825cb87d6cff413a02b35138ae`
- `probe.jsonl` — 2927 bytes — SHA-256 `8ec500d88ae8292cc3695ddb38daec3ad69c23d9ad8e7b9160cf14df58e6c39c`

