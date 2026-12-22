# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-experiment_a_raw_success

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-experiment_a_raw_success
- Mode(s): raw_can, synthetic
- Classification: `frames_observed`
- Observation status: `frames_observed`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 27 across 3 source file(s)
- Layers: fake_backend, j2534_api, probe
- Clock domains (not cross-correlated): native_fake, probe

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
| `baud_is_500000` | True |
| `capture_duration_configurable` | True |
| `classification_matches_expected` | True |
| `filter_is_pass_filter_1` | True |
| `frames_preserved` | True |
| `ids_and_payload_preserved` | True |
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

- `j2534_api.jsonl` seq 6: PassThruReadMsgs rc=9 synthetic native fake timeout
- `native_fake.jsonl` seq 173: PassThruReadMsgs rc=9 
- `probe.jsonl` seq 4: RawCanReceiver rc=9 

- Cleanup PassThruStopMsgFilter: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruDisconnect: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruStartMsgFilter | api_call | 0 | 00000000 |
| 4 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruReadMsgs | api_call | 0 | 00000123112233 |
| 5 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 6 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruReadMsgs | api_call | 9 |  |
| 7 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruStopMsgFilter | api_call | 0 |  |
| 8 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruDisconnect | api_call | 0 |  |
| 9 | 2026-12-22T19:32:36.516Z | 10027234000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 169 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 170 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 171 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruStartMsgFilter | api_call | 0 |  |
| 172 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruReadMsgs | api_call | 0 |  |
| 173 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruReadMsgs | api_call | 9 |  |
| 174 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 175 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 176 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruStopMsgFilter | api_call | 0 |  |
| 177 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruDisconnect | api_call | 0 |  |
| 178 | 2026-12-22T19:32:36.516Z | 10027234000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.516Z | 10027234000000 | probe | RawCanReceiver | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.516Z | 10027234000000 | probe | RawCanReceiver | adapter_reception | 0 | 00000123112233 |
| 3 | 2026-12-22T19:32:36.516Z | 10027234000000 | probe | RawCanReceiver | receive_poll_ok | 0 |  |
| 4 | 2026-12-22T19:32:36.516Z | 10027234000000 | probe | RawCanReceiver | receive_timeout | 9 |  |
| 5 | 2026-12-22T19:32:36.516Z | 10027234000000 | probe | RawCanReceiver | can_frame_interpretation | 0 | 00000123112233 |
| 6 | 2026-12-22T19:32:36.516Z | 10027234000000 | probe | RawCanReceiver | can_frame_interpretation | 0 | 000007DF0201000000000000 |
| 7 | 2026-12-22T19:32:36.516Z | 10027234000000 | probe | RawCanReceiver | can_frame_interpretation | 0 | 01ABCDEFAABB |
| 8 | 2026-12-22T19:32:36.516Z | 10027234000000 | probe | RawCanReceiver | probe_result | 0 | 00000123112233 |

## Source log hashes

- `j2534_api.jsonl` — 5330 bytes — SHA-256 `bbcd6d011331a3773070f11591265306c8b780137cb07760dbf1bf9c28d21970`
- `native_fake.jsonl` — 6296 bytes — SHA-256 `d61af0a3f9240de293f17f03bd63cd148099d16aaa99fc217ebc762d67d9f731`
- `probe.jsonl` — 8801 bytes — SHA-256 `93424e86a0d47feca189c9e8d371df33a31df3fbe282c62debfb3c805be97365`

