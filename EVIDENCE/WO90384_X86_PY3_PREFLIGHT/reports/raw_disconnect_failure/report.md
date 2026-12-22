# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-raw_disconnect_failure

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-raw_disconnect_failure
- Mode(s): raw_can, synthetic
- Classification: `cleanup_error`
- Observation status: `no_frames_observed`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 22 across 3 source file(s)
- Layers: fake_backend, j2534_api, probe
- Clock domains (not cross-correlated): native_fake, probe

**Zero-frame result:** No frames observed during the capture interval. This does not by itself prove a defective CAN receiver.

No independent evidence of vehicle network traffic was supplied or invented.

## Filter configuration

- Source: `j2534_api.jsonl` sequence 3
- Filter type: `1`
- Mask: protocol `5`, flags `0x0`, DataSize `4`, data `00000000`
- Pattern: protocol `5`, flags `0x0`, DataSize `4`, data `00000000`
- FlowControl: not present
- Return code: `0`

## API call sequence

### j2534_api.jsonl (clock domain: probe)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruGetLastError -> PassThruReadMsgs -> PassThruStopMsgFilter -> PassThruGetLastError -> PassThruDisconnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruGetLastError -> PassThruClose`

## Raw CAN frames

No raw CAN frames recorded in this run.

## Diagnostic transaction

Not applicable to this run.

## Integration checks

| Check | Passed |
|---|---|
| `classification_matches_expected` | True |
| `cleanup_results_present` | True |
| `filter_is_pass_filter_1` | True |
| `filter_mask_00000000` | True |
| `filter_pattern_00000000` | True |
| `installed_hardware_dll_loaded_false` | True |
| `j2534_api_jsonl_exists` | True |
| `live_hardware_enabled_false` | True |
| `native_fake_dll_loaded` | True |
| `native_fake_jsonl_exists` | True |
| `no_write_method_on_backend` | True |
| `probe_jsonl_exists` | True |
| `process_is_32bit_python3` | True |
| `protocol_is_can_5` | True |
| `receive_only_true` | True |
| `synthetic_true` | True |
| `zero_transmit_api_count` | True |
| `zero_transmit_native_fake_count` | True |

- Overall scenario passed: `True`

## Errors and cleanup

- `j2534_api.jsonl` seq 5: PassThruReadMsgs rc=9 synthetic native fake timeout
- `j2534_api.jsonl` seq 8: PassThruDisconnect rc=7 synthetic native fake disconnect failure
- `native_fake.jsonl` seq 65: PassThruReadMsgs rc=9 
- `native_fake.jsonl` seq 69: PassThruDisconnect rc=7 
- `probe.jsonl` seq 2: RawCanReceiver rc=9 

- Cleanup PassThruStopMsgFilter: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruDisconnect: attempted=True, rc=7, ok=False, error=synthetic native fake disconnect failure
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.388Z | 10027093000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.389Z | 10027109000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.389Z | 10027109000000 | j2534_api | PassThruStartMsgFilter | api_call | 0 | 00000000 |
| 4 | 2026-12-22T19:32:36.389Z | 10027109000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 5 | 2026-12-22T19:32:36.389Z | 10027109000000 | j2534_api | PassThruReadMsgs | api_call | 9 |  |
| 6 | 2026-12-22T19:32:36.389Z | 10027109000000 | j2534_api | PassThruStopMsgFilter | api_call | 0 |  |
| 7 | 2026-12-22T19:32:36.393Z | 10027109000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 8 | 2026-12-22T19:32:36.393Z | 10027109000000 | j2534_api | PassThruDisconnect | api_call | 7 |  |
| 9 | 2026-12-22T19:32:36.394Z | 10027109000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 62 | 2026-12-22T19:32:36.388Z | 10027093000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 63 | 2026-12-22T19:32:36.389Z | 10027109000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 64 | 2026-12-22T19:32:36.389Z | 10027109000000 | fake_backend | PassThruStartMsgFilter | api_call | 0 |  |
| 65 | 2026-12-22T19:32:36.389Z | 10027109000000 | fake_backend | PassThruReadMsgs | api_call | 9 |  |
| 66 | 2026-12-22T19:32:36.389Z | 10027109000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 67 | 2026-12-22T19:32:36.389Z | 10027109000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 68 | 2026-12-22T19:32:36.389Z | 10027109000000 | fake_backend | PassThruStopMsgFilter | api_call | 0 |  |
| 69 | 2026-12-22T19:32:36.393Z | 10027109000000 | fake_backend | PassThruDisconnect | api_call | 7 |  |
| 70 | 2026-12-22T19:32:36.393Z | 10027109000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 71 | 2026-12-22T19:32:36.394Z | 10027109000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.382Z | 10027093000000 | probe | RawCanReceiver | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.389Z | 10027109000000 | probe | RawCanReceiver | receive_timeout | 9 |  |
| 3 | 2026-12-22T19:32:36.394Z | 10027109000000 | probe | RawCanReceiver | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 4935 bytes — SHA-256 `6c7e1b6b65770ceb069e139b4e53d78f5b6e4fb7441f5a3767ce8651e17863fb`
- `native_fake.jsonl` — 5960 bytes — SHA-256 `9a878ca9838a010dbe4743438cd38e753db8e97b476824db984c34e1f0e63192`
- `probe.jsonl` — 3763 bytes — SHA-256 `94e332f8d3ae80d95ebb5846dbe2515268ca5a31257d04d9bbb0f4ad299df423`

