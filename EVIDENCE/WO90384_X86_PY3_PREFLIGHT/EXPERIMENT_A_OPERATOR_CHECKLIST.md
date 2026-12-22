# Experiment A — Passive Raw CAN Capture Operator Checklist

**Status:** PREPARED FOR REVIEW — NOT AUTHORIZED AND NOT EXECUTED.
No physical adapter, vehicle CAN bus or ECU was accessed in WO90384.

Configuration: `evidence/EXPERIMENT_A_CONFIG.json`
Prepared by: `preflight/experiment_a.py`

## Fixed configuration

| Parameter | Value |
|---|---|
| Experiment | Experiment A — passive raw CAN receive-only capture |
| Protocol | CAN (`5`) |
| Baud | `500000` |
| Filter | `PASS_FILTER` (`1`) |
| Mask | `00 00 00 00` |
| Pattern | `00 00 00 00` |
| Flow-control message | None |
| Transmission | Prohibited |
| Diagnostic addressing | None (`0x7E0`/`0x7E8` not used) |
| Diagnostic payloads | None |
| Capture duration | Configurable; default `5000` ms in `EXPERIMENT_A_CONFIG.json` |
| Read timeout | `100` ms per poll; poll count is calculated from duration |
| Max messages per read | `16` |
| Hardware-loading gate | Disabled |

## Before capture — operator checks

- [ ] Separate written authorization for live hardware use exists. Do not enable
      the hardware-loading gate or load any installed hardware DLL without it.
- [ ] Vehicle is stationary and secure: transmission in Park or Neutral,
      parking brake applied, no wheel motion, no person near moving parts.
- [ ] Ignition state is known and recorded before connecting. Confirm the planned
      state with the vehicle owner. Do not operate the starter or crank the
      engine for this capture unless separately authorized.
- [ ] Vehicle connection: OpenPort 2.0 is connected to the vehicle OBD-II port
      and USB host. No other application is using the adapter.
- [ ] Connector and harness are fully seated; no bent pins, corrosion or loose
      wiring. Keep the adapter and cable clear of heat and moving parts.
- [ ] Battery condition: measure and record battery voltage at rest. Confirm the
      battery can support the planned key-on period. Low voltage can cause
      control modules to shut down or stop transmitting.
- [ ] Confirm the adapter is not configured to transmit anything. The passive
      receiver exposes no `PassThruWriteMsgs` capability.
- [ ] Confirm no diagnostic tool is running and no `01 00` or other diagnostic
      request will be sent.
- [ ] Choose and record the capture duration (for example 5000 ms). The
      receiver polls for the calculated number of read timeouts.

## Expected bus activity

- Normal vehicle modules may send periodic status/heartbeat frames on the
  500 kbit/s CAN bus while the ignition is ON and modules are awake.
- Expected activity depends on ignition state and time since wake-up. Some
  modules may go silent after a timeout.
- With the ignition OFF, the bus may carry no frames or only limited activity.
- Do not assume a specific CAN identifier will appear. Experiment A records
  all complete frames allowed by the all-pass filter.
- Do not use provisional diagnostic identifiers `0x7E0`/`0x7E8`.

## During capture

- Start the passive receiver and wait for the configured capture duration.
- Do not send commands, press accelerator/brake pedals for diagnostics, or
  operate switches unless the approved test plan says to do so.
- Note any visible dashboard lamps, unusual noises, or events during capture
  with approximate time.

## Capture interpretation

- **Frames observed (`frames_observed`):** record every CAN identifier,
  payload, `DataSize`, `RxStatus`, `TxFlags`, `Timestamp` and full raw data.
  Keep complete frames; do not drop malformed messages. Compare identifiers
  and payloads with independent vehicle documentation or logs.
- **No frames observed (`no_frames_observed`):** report as **INCONCLUSIVE**
  unless independent evidence establishes that the vehicle network was
  producing observable traffic. An empty capture alone does not prove a
  defective CAN receiver, missing module traffic, or a wiring fault.
- Independent evidence means a separate source outside the harness, such as a
  known-good CAN analyzer capture or documented bus activity during the same
  ignition state. Record that evidence explicitly; never invent it.
- If malformed messages are preserved, report them separately and do not
  classify the whole capture as valid frames.
- Report API errors, receive errors and cleanup errors separately from bus
  observations.

## After capture — cleanup and records

- [ ] Confirm cleanup order completed: `PassThruStopMsgFilter`,
      `PassThruDisconnect`, `PassThruClose`. Record each return code.
- [ ] Confirm the filter was stopped and the channel was disconnected even if
      an earlier cleanup step failed.
- [ ] Save the machine-readable `result.json` and JSONL logs, the analyzer
      report, and SHA-256 hashes.
- [ ] Record ignition state, battery voltage, ambient conditions, vehicle
      identification and any events during the capture.
- [ ] Do not run Experiment B in the same session without separate authorization.

## Stop conditions

Stop and disconnect if any of these occur:

- Smoke, smell, heat, visible damage or loose connection.
- Battery voltage drops below the approved threshold.
- Unexpected vehicle behavior or warning lights.
- Adapter errors that suggest an electrical fault.
- Any request from the owner to stop.

## Safety boundary

This checklist prepares Experiment A only. It does not authorize live hardware
testing. The hardware-loading gate remains disabled until a separately reviewed
change and explicit authorization exist. Experiment B remains separately gated
and is not executed here.
