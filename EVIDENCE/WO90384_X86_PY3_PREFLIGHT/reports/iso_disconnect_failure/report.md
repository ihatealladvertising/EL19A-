# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-iso_disconnect_failure

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-iso_disconnect_failure
- Mode(s): iso15765, synthetic
- Classification: `cleanup_error`
- Response classification: `no_response`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 28 across 3 source file(s)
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

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruIoctl -> PassThruWriteMsgs -> PassThruGetLastError -> PassThruReadMsgs -> PassThruStopMsgFilter -> PassThruGetLastError -> PassThruDisconnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruIoctl -> PassThruWriteMsgs -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruGetLastError -> PassThruClose`

## Raw CAN frames

No raw CAN frames recorded in this run.

## Diagnostic transaction

- Request data: `000007E00100`
- Request CAN ID: `0x000007E0` (provisional, addresses_verified=False)
- Response CAN ID: `0x000007E8`
- Write calls: 1; return code `0`; requested 1, returned 1
- Response classification: `no_response`; echo seen: `False`
- Returned messages: 0

## Integration checks

| Check | Passed |
|---|---|
| `addresses_marked_provisional` | True |
| `classification_matches_expected` | True |
| `cleanup_error_recorded` | True |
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
| `probe_jsonl_exists` | True |
| `process_is_32bit_python3` | True |
| `protocol_is_iso15765_6` | True |
| `request_data_000007E00100` | True |
| `synthetic_true` | True |
| `write_count_matches_scenario` | True |
| `write_count_within_limit` | True |

- Overall scenario passed: `True`

## Errors and cleanup

- `j2534_api.jsonl` seq 7: PassThruReadMsgs rc=9 synthetic native fake timeout
- `j2534_api.jsonl` seq 10: PassThruDisconnect rc=7 synthetic native fake disconnect failure
- `native_fake.jsonl` seq 150: PassThruReadMsgs rc=9 
- `native_fake.jsonl` seq 154: PassThruDisconnect rc=7 
- `probe.jsonl` seq 3: Iso15765Probe rc=9 

- Cleanup PassThruStopMsgFilter: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruDisconnect: attempted=True, rc=7, ok=False, error=synthetic native fake disconnect failure
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.489Z | 10027203000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.489Z | 10027203000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.489Z | 10027203000000 | j2534_api | PassThruStartMsgFilter | api_call | 0 | 000007FF |
| 4 | 2026-12-22T19:32:36.495Z | 10027203000000 | j2534_api | PassThruIoctl | api_call | 0 |  |
| 5 | 2026-12-22T19:32:36.495Z | 10027203000000 | j2534_api | PassThruWriteMsgs | api_call | 0 | 000007E00100 |
| 6 | 2026-12-22T19:32:36.496Z | 10027203000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 7 | 2026-12-22T19:32:36.496Z | 10027203000000 | j2534_api | PassThruReadMsgs | api_call | 9 |  |
| 8 | 2026-12-22T19:32:36.496Z | 10027203000000 | j2534_api | PassThruStopMsgFilter | api_call | 0 |  |
| 9 | 2026-12-22T19:32:36.496Z | 10027203000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 10 | 2026-12-22T19:32:36.496Z | 10027203000000 | j2534_api | PassThruDisconnect | api_call | 7 |  |
| 11 | 2026-12-22T19:32:36.496Z | 10027203000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 145 | 2026-12-22T19:32:36.489Z | 10027203000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 146 | 2026-12-22T19:32:36.489Z | 10027203000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 147 | 2026-12-22T19:32:36.489Z | 10027203000000 | fake_backend | PassThruStartMsgFilter | api_call | 0 |  |
| 148 | 2026-12-22T19:32:36.495Z | 10027203000000 | fake_backend | PassThruIoctl | api_call | 0 |  |
| 149 | 2026-12-22T19:32:36.495Z | 10027203000000 | fake_backend | PassThruWriteMsgs | api_call | 0 |  |
| 150 | 2026-12-22T19:32:36.496Z | 10027203000000 | fake_backend | PassThruReadMsgs | api_call | 9 |  |
| 151 | 2026-12-22T19:32:36.496Z | 10027203000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 152 | 2026-12-22T19:32:36.496Z | 10027203000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 153 | 2026-12-22T19:32:36.496Z | 10027203000000 | fake_backend | PassThruStopMsgFilter | api_call | 0 |  |
| 154 | 2026-12-22T19:32:36.496Z | 10027203000000 | fake_backend | PassThruDisconnect | api_call | 7 |  |
| 155 | 2026-12-22T19:32:36.496Z | 10027203000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 156 | 2026-12-22T19:32:36.496Z | 10027203000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.489Z | 10027203000000 | probe | Iso15765Probe | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.496Z | 10027203000000 | probe | Iso15765Probe | diagnostic_transmission | 0 | 000007E00100 |
| 3 | 2026-12-22T19:32:36.496Z | 10027203000000 | probe | Iso15765Probe | receive_timeout | 9 |  |
| 4 | 2026-12-22T19:32:36.496Z | 10027203000000 | probe | Iso15765Probe | ecu_response_interpretation | 0 |  |
| 5 | 2026-12-22T19:32:36.496Z | 10027203000000 | probe | Iso15765Probe | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 6302 bytes — SHA-256 `db82cf60678504bbe96ebcd2d8a589bf2cd592281904fc17f48851636d1ec9b7`
- `native_fake.jsonl` — 7389 bytes — SHA-256 `5f21bc533be498f5886206a7104cb1efeff22ddacd850598f9575f7643f8c3f9`
- `probe.jsonl` — 5376 bytes — SHA-256 `9c17c865c37f8dcf87e10894c4f45f58ebd63d33308f40336a90c46425b48af7`

