# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-raw_receive_error

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-raw_receive_error
- Mode(s): raw_can, synthetic
- Classification: `receive_api_error`
- Observation status: `receive_api_error`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 20 across 3 source file(s)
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

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruGetLastError -> PassThruReadMsgs -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruClose`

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

- `j2534_api.jsonl` seq 5: PassThruReadMsgs rc=7 synthetic native fake read failure
- `native_fake.jsonl` seq 44: PassThruReadMsgs rc=7 
- `probe.jsonl` seq 2: RawCanReceiver rc=7 synthetic native fake read failure

- Cleanup PassThruStopMsgFilter: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruDisconnect: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruStartMsgFilter | api_call | 0 | 00000000 |
| 4 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 5 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruReadMsgs | api_call | 7 |  |
| 6 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruStopMsgFilter | api_call | 0 |  |
| 7 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruDisconnect | api_call | 0 |  |
| 8 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 41 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 42 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 43 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruStartMsgFilter | api_call | 0 |  |
| 44 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruReadMsgs | api_call | 7 |  |
| 45 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 46 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 47 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruStopMsgFilter | api_call | 0 |  |
| 48 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruDisconnect | api_call | 0 |  |
| 49 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.356Z | 10027062000000 | probe | RawCanReceiver | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.356Z | 10027062000000 | probe | RawCanReceiver | receive_api_error | 7 |  |
| 3 | 2026-12-22T19:32:36.356Z | 10027062000000 | probe | RawCanReceiver | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 4383 bytes — SHA-256 `65311f4351da45471a0350115c222bea47b33e3d5711cb7298dcfe7455004e74`
- `native_fake.jsonl` — 5381 bytes — SHA-256 `e6ac4cafd956d259af4886654ac55150bcc9b129da37e8efe77947bc669f6981`
- `probe.jsonl` — 3748 bytes — SHA-256 `70677e569ddcd85ea2a516a8c0f19201cbe1427e8a20a69fe399eb6c2758b4e5`

