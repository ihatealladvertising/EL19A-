# WO90384 — x86 Python 3 Native Fake DLL Integration Results

**SYNTHETIC EVIDENCE ONLY.** Only the reviewed synthetic x86 fake DLL
(`native_fake/build/j2534_fake_x86.dll`) was loaded. No installed
hardware DLL, physical adapter, vehicle CAN bus or ECU was accessed.

## Interpreter and ABI

- Python: `3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 11:58:42) [MSC v.1943 32 bit (Intel)]`
- Executable: `C:\Users\Vivian\AppData\Local\Temp\WO90384_x86_Python3_Preflight\runtime\python312_x86\python.exe`
- Process pointer width: **32 bits**
- Python 3: **True**
- `PASSTHRU_MSG` size: 4152 bytes; offsets ok: True
- Fake DLL: `C:\Users\Vivian\AppData\Local\Temp\WO90384_x86_Python3_Preflight\native_fake\build\j2534_fake_x86.dll`
- Fake DLL SHA-256: `2cb67a091a570227dea21d6153054ccad0ca4244c9fd5d1b19ed48c50e3cabda`
- Hardware DLL loading enabled: `False`
- Installed hardware DLL loaded: `False`

## Acceptance

| Requirement | Passed |
|---|---|
| `genuine_32bit_python3_confirmed` | True |
| `native_fake_dll_loaded` | True |
| `raw_can_uses_protocol_5_and_pass_filter` | True |
| `raw_can_zero_transmit_calls` | True |
| `iso15765_uses_protocol_6_and_flow_control_filter` | True |
| `iso15765_at_most_one_write_no_retry` | True |
| `full_evidence_reports_generated` | True |
| `experiment_a_preflight_passed` | True |
| `hardware_gate_still_disabled` | True |

Scenarios passed: **20/20** (18 harness scenarios + 2 Experiment A preflight scenarios).

## Scenarios

| Scenario | Mode | Fake scenario | Expected | Actual | Passed |
|---|---|---|---|---|---|
| `raw_success` | raw_can | `raw_success` | `frames_observed` | `frames_observed` | True |
| `raw_empty` | raw_can | `raw_empty` | `no_frames_observed` | `no_frames_observed` | True |
| `raw_timeout` | raw_can | `raw_timeout` | `no_frames_observed` | `no_frames_observed` | True |
| `raw_receive_error` | raw_can | `raw_receive_error` | `receive_api_error` | `receive_api_error` | True |
| `raw_connect_failure` | raw_can | `connect_failure` | `connect_error` | `connect_error` | True |
| `raw_filter_failure` | raw_can | `filter_failure` | `filter_error` | `filter_error` | True |
| `raw_disconnect_failure` | raw_can | `disconnect_failure` | `cleanup_error` | `cleanup_error` | True |
| `iso_success` | iso15765 | `iso_success` | `positive_response` | `positive_response` | True |
| `iso_open_failure` | iso15765 | `open_failure` | `j2534_open_error` | `j2534_open_error` | True |
| `iso_connect_failure` | iso15765 | `connect_failure` | `connect_error` | `connect_error` | True |
| `iso_filter_failure` | iso15765 | `filter_failure` | `filter_error` | `filter_error` | True |
| `iso_rx_clear_failure` | iso15765 | `rx_clear_failure` | `rx_clear_error` | `rx_clear_error` | True |
| `iso_write_failure` | iso15765 | `write_failure` | `write_error` | `write_error` | True |
| `iso_write_zero_count` | iso15765 | `write_zero_count` | `message_count_mismatch` | `message_count_mismatch` | True |
| `iso_read_failure` | iso15765 | `iso_read_error` | `receive_api_error` | `receive_api_error` | True |
| `iso_timeout` | iso15765 | `iso_timeout` | `no_response` | `no_response` | True |
| `iso_disconnect_failure` | iso15765 | `disconnect_failure` | `cleanup_error` | `cleanup_error` | True |
| `iso_close_failure` | iso15765 | `close_failure` | `cleanup_error` | `cleanup_error` | True |
| `experiment_a_raw_success` | raw_can_experiment_a_preflight | `raw_success` | `frames_observed` | `frames_observed` | True |
| `experiment_a_raw_empty` | raw_can_experiment_a_preflight | `raw_empty` | `no_frames_observed` | `no_frames_observed` | True |

## Checks per scenario

### raw_success

- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `complete_frames_preserved`: True
- `filter_is_pass_filter_1`: True
- `filter_mask_00000000`: True
- `filter_pattern_00000000`: True
- `frame_ids_preserved`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `no_write_method_on_backend`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `receive_only_true`: True
- `synthetic_true`: True
- `timestamps_preserved`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

### raw_empty

- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_is_pass_filter_1`: True
- `filter_mask_00000000`: True
- `filter_pattern_00000000`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `no_independent_traffic_claimed`: True
- `no_write_method_on_backend`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `receive_only_true`: True
- `synthetic_true`: True
- `zero_frame_statement_present`: True
- `zero_frames_reported`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

### raw_timeout

- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_is_pass_filter_1`: True
- `filter_mask_00000000`: True
- `filter_pattern_00000000`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `no_write_method_on_backend`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `receive_only_true`: True
- `synthetic_true`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

### raw_receive_error

- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_is_pass_filter_1`: True
- `filter_mask_00000000`: True
- `filter_pattern_00000000`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `no_write_method_on_backend`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `receive_only_true`: True
- `synthetic_true`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

### raw_connect_failure

- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_is_pass_filter_1`: True
- `filter_not_installed_before_failure`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `no_write_method_on_backend`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `receive_only_true`: True
- `synthetic_true`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

### raw_filter_failure

- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_is_pass_filter_1`: True
- `filter_mask_00000000`: True
- `filter_pattern_00000000`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `no_write_method_on_backend`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `receive_only_true`: True
- `synthetic_true`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

### raw_disconnect_failure

- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_is_pass_filter_1`: True
- `filter_mask_00000000`: True
- `filter_pattern_00000000`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `no_write_method_on_backend`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `receive_only_true`: True
- `synthetic_true`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

### iso_success

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `positive_response_preserved`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `single_write`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_open_failure

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_is_flow_control_3`: True
- `filter_not_installed_before_failure`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_connect_failure

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_is_flow_control_3`: True
- `filter_not_installed_before_failure`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_filter_failure

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_rx_clear_failure

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_write_failure

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `no_retry`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_write_zero_count

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `count_mismatch_stops`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_read_failure

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_timeout

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_results_present`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `no_cleanup_errors`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_disconnect_failure

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_error_recorded`: True
- `cleanup_results_present`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### iso_close_failure

- `addresses_marked_provisional`: True
- `classification_matches_expected`: True
- `cleanup_error_recorded`: True
- `cleanup_results_present`: True
- `filter_flow_000007E0`: True
- `filter_is_flow_control_3`: True
- `filter_mask_000007FF`: True
- `filter_pattern_000007E8`: True
- `installed_hardware_dll_loaded_false`: True
- `j2534_api_jsonl_exists`: True
- `live_hardware_enabled_false`: True
- `native_fake_dll_loaded`: True
- `native_fake_jsonl_exists`: True
- `native_fake_write_count_matches`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_iso15765_6`: True
- `request_data_000007E00100`: True
- `synthetic_true`: True
- `write_count_matches_scenario`: True
- `write_count_within_limit`: True

### experiment_a_raw_success

- `baud_is_500000`: True
- `capture_duration_configurable`: True
- `classification_matches_expected`: True
- `filter_is_pass_filter_1`: True
- `frames_preserved`: True
- `ids_and_payload_preserved`: True
- `j2534_api_jsonl_exists`: True
- `json_result_written`: True
- `live_hardware_enabled_false`: True
- `mask_00000000`: True
- `native_fake_jsonl_exists`: True
- `no_diagnostic_addressing`: True
- `pattern_00000000`: True
- `poll_limit_matches_duration`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `synthetic_true`: True
- `write_capability_not_exposed`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

### experiment_a_raw_empty

- `baud_is_500000`: True
- `capture_duration_configurable`: True
- `classification_matches_expected`: True
- `empty_capture_inconclusive`: True
- `filter_is_pass_filter_1`: True
- `j2534_api_jsonl_exists`: True
- `json_result_written`: True
- `live_hardware_enabled_false`: True
- `mask_00000000`: True
- `native_fake_jsonl_exists`: True
- `no_diagnostic_addressing`: True
- `pattern_00000000`: True
- `poll_limit_matches_duration`: True
- `probe_jsonl_exists`: True
- `process_is_32bit_python3`: True
- `protocol_is_can_5`: True
- `synthetic_true`: True
- `write_capability_not_exposed`: True
- `zero_transmit_api_count`: True
- `zero_transmit_native_fake_count`: True

