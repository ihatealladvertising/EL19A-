# WO90382 Synthetic Evidence Report — native-fake-x86, py3-x86-raw_connect_failure

> **SYNTHETIC EVIDENCE ONLY — NOT REAL HARDWARE OBSERVATIONS.**
> All API calls were made to a deterministic fake PassThru backend.
> No OpenPort, vehicle CAN bus or ECU was accessed.

## Run summary

- Run ID(s): native-fake-x86, py3-x86-raw_connect_failure
- Mode(s): raw_can, synthetic
- Classification: `connect_error`
- Observation status: `not_attempted`
- Synthetic: `true`; hardware observation: `false`
- Live hardware gate: `disabled`
- Records: 11 across 3 source file(s)
- Layers: fake_backend, j2534_api, probe
- Clock domains (not cross-correlated): native_fake, probe

**Zero-frame result:** No frames observed during the capture interval. This does not by itself prove a defective CAN receiver.

No independent evidence of vehicle network traffic was supplied or invented.

## Filter configuration

No filter installation call was recorded.

## API call sequence

### j2534_api.jsonl (clock domain: probe)

`PassThruOpen -> PassThruGetLastError -> PassThruConnect -> PassThruClose`

### native_fake.jsonl (clock domain: native_fake)

`PassThruOpen -> PassThruConnect -> PassThruGetLastError -> PassThruGetLastError -> PassThruClose`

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
| `filter_not_installed_before_failure` | True |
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

- `j2534_api.jsonl` seq 3: PassThruConnect rc=7 synthetic native fake connect failure
- `native_fake.jsonl` seq 51: PassThruConnect rc=7 

- Cleanup PassThruStopMsgFilter: attempted=False, rc=None, ok=True, error=filter was not active
- Cleanup PassThruDisconnect: attempted=False, rc=None, ok=True, error=channel was not connected
- Cleanup PassThruClose: attempted=True, rc=0, ok=True, error=None

## Timeline (per source; clock domains not merged)

Timelines are shown per source. No cross-system millisecond timing is inferred because independent clock domains were not reconciled.

### j2534_api.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.356Z | 10027062000000 | j2534_api | PassThruOpen | api_call | 0 |  |
| 2 | 2026-12-22T19:32:36.373Z | 10027078000000 | j2534_api | PassThruGetLastError | api_call | 0 |  |
| 3 | 2026-12-22T19:32:36.373Z | 10027078000000 | j2534_api | PassThruConnect | api_call | 7 |  |
| 4 | 2026-12-22T19:32:36.374Z | 10027093000000 | j2534_api | PassThruClose | api_call | 0 |  |

### native_fake.jsonl — domains: native_fake

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 50 | 2026-12-22T19:32:36.356Z | 10027062000000 | fake_backend | PassThruOpen | api_call | 0 |  |
| 51 | 2026-12-22T19:32:36.371Z | 10027078000000 | fake_backend | PassThruConnect | api_call | 7 |  |
| 52 | 2026-12-22T19:32:36.371Z | 10027078000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 53 | 2026-12-22T19:32:36.371Z | 10027078000000 | fake_backend | PassThruGetLastError | api_call | 0 |  |
| 54 | 2026-12-22T19:32:36.374Z | 10027093000000 | fake_backend | PassThruClose | api_call | 0 |  |

### probe.jsonl — domains: probe

| Seq | UTC timestamp | Monotonic ns | Layer | Component | Event | RC | Raw Data |
|---:|---|---:|---|---|---|---:|---|
| 1 | 2026-12-22T19:32:36.356Z | 10027062000000 | probe | RawCanReceiver | probe_start | 0 |  |
| 2 | 2026-12-22T19:32:36.374Z | 10027093000000 | probe | RawCanReceiver | probe_result | 0 |  |

## Source log hashes

- `j2534_api.jsonl` — 1933 bytes — SHA-256 `aff111e3194641993f846baebadab56eebc3d6ee9900e6d47dc384bd41d8e035`
- `native_fake.jsonl` — 2810 bytes — SHA-256 `047905dff03b884341e541ebe711d0c8ee4689d629f0dee797fe2a165f5dfa22`
- `probe.jsonl` — 2768 bytes — SHA-256 `4c6f1f14d6104ad597d21cb496fef6994a60aa948b7587464424aad2cac46288`

