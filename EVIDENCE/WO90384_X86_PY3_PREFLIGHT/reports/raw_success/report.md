# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-raw_success

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-raw_success
- Mode(s): raw_can, synthetic
- Classification: `frames_observed`
- Observation status: `frames_observed`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 27 across 3 source file(s)
- Layers: fake_backend, j2534_api, probe
- Clock domains (not cross-correlated): native_fake, probe

## Filter configuration

- Source: `j2534_api.jsonl` sequence 3
- Filter type: `1`
- Mask: protocol `5`, flags `0x0`, DataSize `4`, data `00000000`
- Pattern: protocol `5`, flags `0x0`, DataSize `4`, data `00000000`
- FlowControl: not present
- Return code: `0`

## API call sequence

### j2534_api.jsonl (clock domain: probe)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruReadMsgs -> PassThruGetLastError -> PassThruReadMsgs -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruReadMsgs -> PassThruReadMsgs -> PassThruGetLastError -> PassThruGetLastError -> PassThruStopMsgFilter -> PassThruDisconnect -> PassThruClose`

## Raw CAN frames

| CAN ID | Format | Payload | DataSize | RxStatus | TxFlags | ProtocolID | Timestamp | Raw Data |
|---:|---|---|---:|---:|---:|---:|---:|---|
| 0x00000123 | 11-bit standard | 112233 | 7 | 0 | 0x0 | 5 | 4097 | 00000123112233 |
| 0x000007DF | 11-bit standard | 0201000000000000 | 12 | 0 | 0x0 | 5 | 4098 | 000007DF0201000000000000 |
| 0x01ABCDEF | 29-bit extended | AABB | 6 | 0 | 0x0 | 5 | 4099 | 01ABCDEFAABB |

## Diagnostic transaction

Not applicable to this run.

## Integration checks

| Check | Passed |
|---|---|
| `classification_matches_expected` | True |
| `cleanup_results_present` | True |
| `complete_frames_preserved` | True |
| `filter_is_pass_filter_1` | True |
| `filter_mask_00000000` | True |
| `filter_pattern_00000000` | True |
| `frame_ids_preserved` | True |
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
| `timestamps_preserved` | True |
| `zero_transmit_api_count` | True |
| `zero_transmit_native_fake_count` | True |

- Overall scenario passed: `True`

## Errors and cleanup

- `j2534_api.jsonl` seq 6: PassThruReadMsgs rc=9 synthetic native fake timeout
- `native_fake.jsonl` seq 5: PassThruReadMsgs rc=9 
- `probe.jsonl` seq 4: RawCanReceiver rc=9 

- Cleanup PassThruStopMsgFilter: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruDisconnect: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruStartMsgFilter | api_call | 0 | 00000000 |
| 4 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruReadMsgs | api_call | 0 | 00000123112233 |
| 5 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 6 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruReadMsgs | api_call | 9 |  |
| 7 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruStopMsgFilter | api_call | 0 |  |
| 8 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruDisconnect | api_call | 0 |  |
| 9 | 2026-12-22T19:32:36.312Z | 10027031000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruStartMsgFilter | api_call | 0 |  |
| 4 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruReadMsgs | api_call | 0 |  |
| 5 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruReadMsgs | api_call | 9 |  |
| 6 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 7 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 8 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruStopMsgFilter | api_call | 0 |  |
| 9 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruDisconnect | api_call | 0 |  |
| 10 | 2026-12-22T19:32:36.312Z | 10027031000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.312Z | 10027031000000 | probe | RawCanReceiver | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.312Z | 10027031000000 | probe | RawCanReceiver | adapter_reception | 0 | 00000123112233 |
| 3 | 2026-12-22T19:32:36.312Z | 10027031000000 | probe | RawCanReceiver | receive_poll_ok | 0 |  |
| 4 | 2026-12-22T19:32:36.312Z | 10027031000000 | probe | RawCanReceiver | receive_timeout | 9 |  |
| 5 | 2026-12-22T19:32:36.312Z | 10027031000000 | probe | RawCanReceiver | can_frame_interpretation | 0 | 00000123112233 |
| 6 | 2026-12-22T19:32:36.312Z | 10027031000000 | probe | RawCanReceiver | can_frame_interpretation | 0 | 000007DF0201000000000000 |
| 7 | 2026-12-22T19:32:36.312Z | 10027031000000 | probe | RawCanReceiver | can_frame_interpretation | 0 | 01ABCDEFAABB |
| 8 | 2026-12-22T19:32:36.312Z | 10027031000000 | probe | RawCanReceiver | probe_result | 0 | 00000123112233 |

## Source log hashes

- `j2534_api.jsonl` — 5213 bytes — SHA-256 `397b441e110dbfebe6bc7480dc8d2d75793e57187df14f75dc347b286a6cccae`
- `native_fake.jsonl` — 6277 bytes — SHA-256 `894730a3a38a740234b365f6f8b198bad7895c59a52aa7742e306736419ea555`
- `probe.jsonl` — 8684 bytes — SHA-256 `27ac868208e0b2937ac27958954cb6ffe73f700d939dcba64814017fe0a9623e`

