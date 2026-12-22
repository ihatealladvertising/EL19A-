# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-raw_empty

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-raw_empty
- Mode(s): raw_can, synthetic
- Classification: `no_frames_observed`
- Observation status: `no_frames_observed`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 44 across 3 source file(s)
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

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruGetLastError -> PassThruReadMsgs -> PassThruGetLastError -> PassThruReadMsgs -> PassThruGetLastError -> PassThruReadMsgs -> PassThruGetLastError -> PassThruReadMsgs -> PassThruGetLastError -> PassThruReadMsgs -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruClose`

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
| `no_independent_traffic_claimed` | True |
| `no_write_method_on_backend` | True |
| `probe_jsonl_exists` | True |
| `process_is_32bit_python3` | True |
| `protocol_is_can_5` | True |
| `receive_only_true` | True |
| `synthetic_true` | True |
| `zero_frame_statement_present` | True |
| `zero_frames_reported` | True |
| `zero_transmit_api_count` | True |
| `zero_transmit_native_fake_count` | True |

- Overall scenario passed: `True`

## Errors and cleanup

- `j2534_api.jsonl` seq 5: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `j2534_api.jsonl` seq 7: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `j2534_api.jsonl` seq 9: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `j2534_api.jsonl` seq 11: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `j2534_api.jsonl` seq 13: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `native_fake.jsonl` seq 14: PassThruReadMsgs rc=16 
- `native_fake.jsonl` seq 17: PassThruReadMsgs rc=16 
- `native_fake.jsonl` seq 20: PassThruReadMsgs rc=16 
- `native_fake.jsonl` seq 23: PassThruReadMsgs rc=16 
- `native_fake.jsonl` seq 26: PassThruReadMsgs rc=16 
- `probe.jsonl` seq 2: RawCanReceiver rc=16 
- `probe.jsonl` seq 3: RawCanReceiver rc=16 
- `probe.jsonl` seq 4: RawCanReceiver rc=16 
- `probe.jsonl` seq 5: RawCanReceiver rc=16 
- `probe.jsonl` seq 6: RawCanReceiver rc=16 

- Cleanup PassThruStopMsgFilter: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruDisconnect: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.332Z | 10027046000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruStartMsgFilter | api_call | 0 | 00000000 |
| 4 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 5 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 6 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 7 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 8 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 9 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 10 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 11 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 12 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 13 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 14 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruStopMsgFilter | api_call | 0 |  |
| 15 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruDisconnect | api_call | 0 |  |
| 16 | 2026-12-22T19:32:36.333Z | 10027046000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 11 | 2026-12-22T19:32:36.332Z | 10027046000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 12 | 2026-12-22T19:32:36.332Z | 10027046000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 13 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruStartMsgFilter | api_call | 0 |  |
| 14 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 15 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 16 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 17 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 18 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 19 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 20 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 21 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 22 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 23 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 24 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 25 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 26 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 27 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 28 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 29 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruStopMsgFilter | api_call | 0 |  |
| 30 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruDisconnect | api_call | 0 |  |
| 31 | 2026-12-22T19:32:36.333Z | 10027046000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.331Z | 10027046000000 | probe | RawCanReceiver | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.333Z | 10027046000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 3 | 2026-12-22T19:32:36.333Z | 10027046000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 4 | 2026-12-22T19:32:36.333Z | 10027046000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 5 | 2026-12-22T19:32:36.333Z | 10027046000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 6 | 2026-12-22T19:32:36.333Z | 10027046000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 7 | 2026-12-22T19:32:36.333Z | 10027046000000 | probe | RawCanReceiver | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 8231 bytes — SHA-256 `d70ea0e1ec5fb88fa3db812d26f2aefea46f9764ae815194d680202d1558b204`
- `native_fake.jsonl` — 12178 bytes — SHA-256 `32d12a4a20c04762d5d904e7c0eb0d17fe66b0bfe76946bf3cb8be862e6403bb`
- `probe.jsonl` — 5929 bytes — SHA-256 `b88d908a159184d35fb68b6ef18c09949ac55fda39ee5d5620bb137daf7e9943`

