# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-experiment_a_raw_empty

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-experiment_a_raw_empty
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

**Empty-capture interpretation:** An empty passive capture is INCONCLUSIVE unless independent evidence establishes that the vehicle network was producing observable traffic.

## Experiment A passive receiver configuration

- Capture duration: `500` ms
- Read timeout: `100` ms; polls: `5`
- Write capability exposed: `False`
- Diagnostic addressing used: `False`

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
| `baud_is_500000` | True |
| `capture_duration_configurable` | True |
| `classification_matches_expected` | True |
| `empty_capture_inconclusive` | True |
| `filter_is_pass_filter_1` | True |
| `j2534_api_jsonl_exists` | True |
| `json_result_written` | True |
| `live_hardware_enabled_false` | True |
| `mask_00000000` | True |
| `native_fake_jsonl_exists` | True |
| `no_diagnostic_addressing` | True |
| `pattern_00000000` | True |
| `poll_limit_matches_duration` | True |
| `probe_jsonl_exists` | True |
| `process_is_32bit_python3` | True |
| `protocol_is_can_5` | True |
| `synthetic_true` | True |
| `write_capability_not_exposed` | True |
| `zero_transmit_api_count` | True |
| `zero_transmit_native_fake_count` | True |

- Overall scenario passed: `True`

## Errors and cleanup

- `j2534_api.jsonl` seq 5: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `j2534_api.jsonl` seq 7: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `j2534_api.jsonl` seq 9: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `j2534_api.jsonl` seq 11: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `j2534_api.jsonl` seq 13: PassThruReadMsgs rc=16 synthetic native fake empty buffer
- `native_fake.jsonl` seq 182: PassThruReadMsgs rc=16 
- `native_fake.jsonl` seq 185: PassThruReadMsgs rc=16 
- `native_fake.jsonl` seq 188: PassThruReadMsgs rc=16 
- `native_fake.jsonl` seq 191: PassThruReadMsgs rc=16 
- `native_fake.jsonl` seq 194: PassThruReadMsgs rc=16 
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
| 1 | 2026-12-22T19:32:36.530Z | 10027250000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.533Z | 10027250000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.535Z | 10027250000000 | j2534_api | PassThruStartMsgFilter | api_call | 0 | 00000000 |
| 4 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 5 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 6 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 7 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 8 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 9 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 10 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 11 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 12 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 13 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruReadMsgs | api_call | 16 |  |
| 14 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruStopMsgFilter | api_call | 0 |  |
| 15 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruDisconnect | api_call | 0 |  |
| 16 | 2026-12-22T19:32:36.536Z | 10027250000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 179 | 2026-12-22T19:32:36.530Z | 10027250000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 180 | 2026-12-22T19:32:36.533Z | 10027250000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 181 | 2026-12-22T19:32:36.533Z | 10027250000000 | fake_backend | PassThruStartMsgFilter | api_call | 0 |  |
| 182 | 2026-12-22T19:32:36.535Z | 10027250000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 183 | 2026-12-22T19:32:36.535Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 184 | 2026-12-22T19:32:36.535Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 185 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 186 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 187 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 188 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 189 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 190 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 191 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 192 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 193 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 194 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruReadMsgs | api_call | 16 |  |
| 195 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 196 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 197 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruStopMsgFilter | api_call | 0 |  |
| 198 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruDisconnect | api_call | 0 |  |
| 199 | 2026-12-22T19:32:36.536Z | 10027250000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.530Z | 10027250000000 | probe | RawCanReceiver | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.536Z | 10027250000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 3 | 2026-12-22T19:32:36.536Z | 10027250000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 4 | 2026-12-22T19:32:36.536Z | 10027250000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 5 | 2026-12-22T19:32:36.536Z | 10027250000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 6 | 2026-12-22T19:32:36.536Z | 10027250000000 | probe | RawCanReceiver | receive_queue_empty | 16 |  |
| 7 | 2026-12-22T19:32:36.536Z | 10027250000000 | probe | RawCanReceiver | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 8439 bytes — SHA-256 `6861e53b2f7fb61f1e745c8d0c9e889496df4b0b311969fc3c9f1e77ac779821`
- `native_fake.jsonl` — 12199 bytes — SHA-256 `5be32e7fd30b24ad30f7e7add33c9eaae42dff8da520a932e0c4879c56fc5239`
- `probe.jsonl` — 6033 bytes — SHA-256 `bf6a027d52bdb517ea16e893d5976353bb31fdf221af3e94dc2ee24e9659958e`

