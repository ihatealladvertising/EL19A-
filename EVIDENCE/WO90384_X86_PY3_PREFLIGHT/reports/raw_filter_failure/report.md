# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-raw_filter_failure

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-raw_filter_failure
- Mode(s): raw_can, synthetic
- Classification: `filter_error`
- Observation status: `not_attempted`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 15 across 3 source file(s)
- Layers: fake_backend, j2534_api, probe
- Clock domains (not cross-correlated): native_fake, probe

**Zero-frame result:** No frames observed during the capture interval. This does not by itself prove a defective CAN receiver.

No independent evidence of vehicle network traffic was supplied or invented.

## Filter configuration

- Source: `j2534_api.jsonl` sequence 4
- Filter type: `1`
- Mask: protocol `5`, flags `0x0`, DataSize `4`, data `00000000`
- Pattern: protocol `5`, flags `0x0`, DataSize `4`, data `00000000`
- FlowControl: not present
- Return code: `7`

## API call sequence

### j2534_api.jsonl (clock domain: probe)

`PassThruOpen -> PassThruConnect -> PassThruGetLastError -> PassThruStartMsgFilter -> PassThruDisconnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruStartMsgFilter -> PassThruGetLastError -> PassThruGetLastError -> PassThruDisconnect -> PassThruClose`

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

- `j2534_api.jsonl` seq 4: PassThruStartMsgFilter rc=7 synthetic native fake filter failure
- `native_fake.jsonl` seq 57: PassThruStartMsgFilter rc=7 

- Cleanup PassThruStopMsgFilter: attempted=False, rc=None, ok=True, error=filter was not active
- Cleanup PassThruDisconnect: attempted=True, rc=0, ok=True, error=None
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.374Z | 10027093000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.374Z | 10027093000000 | j2534_api | PassThruConnect | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.374Z | 10027093000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 4 | 2026-12-22T19:32:36.382Z | 10027093000000 | j2534_api | PassThruStartMsgFilter | api_call | 7 | 00000000 |
| 5 | 2026-12-22T19:32:36.382Z | 10027093000000 | j2534_api | PassThruDisconnect | api_call | 0 |  |
| 6 | 2026-12-22T19:32:36.382Z | 10027093000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 55 | 2026-12-22T19:32:36.374Z | 10027093000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 56 | 2026-12-22T19:32:36.374Z | 10027093000000 | fake_backend | PassThruConnect | api_call | 0 |  |
| 57 | 2026-12-22T19:32:36.374Z | 10027093000000 | fake_backend | PassThruStartMsgFilter | api_call | 7 |  |
| 58 | 2026-12-22T19:32:36.374Z | 10027093000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 59 | 2026-12-22T19:32:36.374Z | 10027093000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 60 | 2026-12-22T19:32:36.382Z | 10027093000000 | fake_backend | PassThruDisconnect | api_call | 0 |  |
| 61 | 2026-12-22T19:32:36.382Z | 10027093000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.374Z | 10027093000000 | probe | RawCanReceiver | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.382Z | 10027093000000 | probe | RawCanReceiver | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 3445 bytes — SHA-256 `182b85b5d623f4d4ec420493ea2a6ff699ae2a2235e08e51a5ae85c80bb20e6b`
- `native_fake.jsonl` — 4190 bytes — SHA-256 `269a4a25630b7d438c171d18e16df96c59ea9d28cd93c8c6f587a22b0fdfb1ab`
- `probe.jsonl` — 3035 bytes — SHA-256 `3afedf11f4561b3ec57030eed87a62d775b3554d3761c84dfc0f5cfe0e275c14`

