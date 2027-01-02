# EL19A WO90375 — MR18DE PHASE / POS / IVT terminal reconciliation V1

**Date:** 2027-01-01  
**Disposition:** `RECORD_ONLY` — external service-information cross-check plus bounded firmware receive-path audit.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned Stage-16 LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive result

The MR18DE service documentation confirms that POS and PHASE are distinct Hall-effect sensor functions, and that the intake valve timing (IVT) solenoid has a separate ECM PWM output.

The firmware has a proven Channel-7B PWM path through SH7058 PB5/TO7B and, in the later targeted audit, a separate PD4/TIO1E channel-1E falling-edge capture path into GR1E with IME1E enabled. The MR18DE service information assigns ECM terminal 65 to PHASE and terminal 61 to POS. The target ECU board connections from PD4 to terminal 65 and from PB5 to terminal 73 have not been demonstrated. Therefore:

- **Channel-7B timer/PWM → PB5/TO7B:** target-software/MCU function established.
- **ECM terminal 73 → MR18DE IVT solenoid terminal 2:** service-manual harness function established for the MR18DE Versa family; year-specific physical harness/ECU variation should still be respected.
- **PB5/TO7B → ECU board driver → ECM terminal 73:** not established.
- **PD4/TIO1E → GR1E / enabled IMI1E interval handler:** target firmware path established; this is the strong PHASE-receiver candidate.
- **ECM terminal 65 PHASE sensor → PD4/TIO1E board net:** not established; physical terminal-to-package route remains open.
- **Cam target-versus-actual phase loop:** not established by the current target trace.

This makes the Channel-7B path a strong IVT-output candidate, but not yet a physically closed solenoid circuit or a complete VVT controller.

## 2. MR18DE service-information cross-check

### 2.1 POS and PHASE are separate sensors

The 2008 Versa MR18DE P0340 page identifies CMP SENSOR (PHASE) as a Hall-IC camshaft sensor whose protrusion identifies a particular cylinder. The 2008 P0335 page separately identifies CKP SENSOR (POS) as the Hall-IC crankshaft sensor facing the crank signal plate and detecting engine-revolution fluctuation.

This distinction is important: an RPM-capable capture path is not automatically the PHASE input. The service description also says PHASE can provide cylinder-identification timing for fallback engine control when POS is inoperative; that is a fail-operational sensor role, not proof that both signals share an ECU input.

Model-year-adjacent MR18DE Versa P0340 diagnostics explicitly check PHASE sensor connector terminal 3 to ECM terminal 65, and terminal 2 to ECM terminal 63. The exact 2008 PHASE description is confirmed, while the explicit terminal-number continuity procedure retrieved here is from the 2009 MR18DE Versa manual; treat terminal 65 as a strong same-family pinout cross-check, not an independently verified 2008 board trace.

The model-year 2008 POS description is separate. Related Versa/MR18DE diagnostic procedures assign the POS signal to ECM terminal 61 and its sensor ground to terminal 62. Again, the pin number is external service information, not an ECU PCB-to-MCU mapping.

### 2.2 IVT solenoid output

MR18DE Versa P0075 service information identifies ECM terminal 73 as the IVT control solenoid output and checks continuity from ECM terminal 73 to solenoid connector terminal 2. Solenoid terminal 1 is the supply side. The service information describes the command as ON/OFF pulse-duty control: longer pulse width advances cam angle; shorter pulse width retards; equal ON/OFF widths stop oil flow and hold the angle.

The retrieved terminal-73 continuity and pulse-width descriptions are from 2007/2011 MR18DE Versa documentation. They strongly corroborate the same-engine-family IVT assignment, but do not prove the internal F501 ECU PCB trace or replace an exact part-number-matched 2008 connector/board inspection.

## 3. Target receive-path audit

### 3.1 Active ICI route

The pinned vector table at `0x20154` points ATU02_ICI0A to `INT_ATU02_ICI0A`. The adjacent ICI0B, ICI0C and ICI0D vector entries at `0x2015C`, `0x20164`, and `0x2016C` point to `alt_Poweron_Reset`. IRQ0–IRQ7 entries at `0x20104–0x20120` also point to the fallback vector.

The active ICI0A handler reads ICR0A and stores the captured count to `FFFF14E0` (`0x268B2–0x268BA`). Its known downstream path through `sub_257AC` forms interval/engine-speed state, including `FFFF85E4`, `FFFF8596`, and the PID 0x0C lineage. The separate `sub_25804` path uses a different previous-sample cell and produces `FFFF1C64) and related state.

That makes ICI0A a strong engine-speed/reference-pulse candidate, consistent with a POS-like role. It is **not** enough to identify its physical wire as ECM terminal 61, because the harness-to-board and board-to-MCU nets are not traced. Nor is it evidence that ICI0A is the PHASE signal.

### 3.2 Channel-1E capture path — supersedes the prior bounded negative

The 2027-01-02 PHASE receiver cross-check establishes PD4/TIO1E muxing, TIOR1C=0x06 falling-edge capture into GR1E, TIER1A=0x0010 (IME1E), and direct GR1E reads in INT_ATU12_IMI1AE. This is the second capture path beside channel-0 ICI0A. See [the dedicated receive-path cross-check](EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md). The board route from ECM terminal 65 to PD4 remains unproven.

### 3.3 GPIO and ADC boundary — Port H input bank found

Startup configures Port H explicitly. In `sub_258C` and again in `sub_258A4`, the target writes `PHDR=0x0000`, `PHIOR=0x8E00`, and `PHCR=0x0000`. The SH7058 manual defines PHIOR bit 1 as output and bit 0 as input for general I/O; therefore Port H bits 0, 1, 2, 4, 5, 7, 12, 13 and 14 used by the callback are input pins. The PHDR data register is at `FFFFF72C`.

The dynamic input read at PC `0x34840` belongs to scheduled callback `loc_34820`, pointer at `off_21760+0x34` / ROM `0x21794`. (The MMIO census' attribution of PC `0x34840` to helper `sub_346E0` is incorrect; `sub_346E0` ends at `0x346F6`.) The callback samples PHDR bits and reduces them to boolean mode/state flags: bit 0→`FFFF9A09.bit1`; bit 1→`FFFF8602.bit7`; bit 2 or 4, selected by `byte_8F69.bit1`,→`FFFF35BB.bit2`; bit 5→`FFFF9A06.bit0`; bit 7→`FFFF9A0B.bit0`; bits 12/13/14→bits 1/2/0 of `FFFF861E`. It composes a status byte at `FFFF1860+0x89`. This path does not capture edges, time transitions, count pulses, or calculate cam angle/phase.

This closes a previously missed **polled GPIO receive path**, but it does not identify which Port H pin is wired to external ECM terminal 65. It also does not demonstrate a cam-phase timing/angle measurement. A discrete diagnostic/presence use of one input is not excluded; the exact terminal-to-MCU mapping remains open.

The separate `PBDR_W` read at PC `0x3B782` is a read-modify-write of the output latch in `sub_3B2B0`; startup sets `PBIOR=0xFFFF`, so it is not a sensor-sampling path. The ROM pointer at `0x15498` has no established dataflow to PHASE.

The reviewed ADC0 setup still does not demonstrate a PHASE pulse input: it scans an analog channel group, whereas MR18DE PHASE is documented as a Hall-IC pulse source.

**Receive-side disposition:** Port H remains a real polled discrete input bank for boolean state/mode flags. The strongest software-side PHASE-receiver candidate is now PD4/TIO1E/GR1E; no Port H bit or board net is mapped to ECM terminal 65, and no captured-count-to-angle conversion is established.

## 4. Correction to the prior FFFF3632.bit3 explanation

A previous conversational statement incorrectly implied that `FFFF33D8 == 3` caused `FFFF3632.bit3` to be set. That is withdrawn.

The controlling software-gap report records the actual semantics:
- `FFFF3620.bit3` is a post-callback snapshot of live `FFFF3632.bit3`.
- `sub_BE2B8` clears the live bit.
- `sub_BE352` sets the live bit when the monitor result byte `FFFFA071 == 3`.
- The monitor is a RAM/ROM/DMAC integrity/fail-safe path. Its fallback also participates in fuel/ignition cut and forces Channel-7B fallback compare state.

`FFFF33D8` is passed into the monitor as an argument for the check; it is not the condition that sets the selector bit. The relevant control is the monitor result at `FFFFA071). The bit therefore represents an integrity/fail-safe override, not a normal cam/VVT operating mode.

Controlling target detail: [Channel-7B remaining software-gap closure V1](EL19A_WO90375_CHANNEL7B_REMAINING_SOFTWARE_GAPS_CLOSURE_V1_2027-01-01.md).

## 5. VVT tuning implications

The candidate calibration path remains:

`0x0ADF2/0x0AF72` → temperature/state selection → `0x0A452/0x0E12C` correction stages → `0x0F48E` conditioning → slot-0 normalization → `FFFF1D74` → previous-sweep `FFFF1D0A` → BFR7B compare → PB5/TO7B.

The newer software-gap report corrects the `0x0F4AE` Y coordinate to 50 diagnostic RPM/count and traces the X query to an A552-corrected ECT-indexed TP-like working word. The X word's engineering unit remains uncalibrated. This is still a nonlinear, state-conditioned feed-forward chain; `0x0AF72` is neither a proven cam-angle target nor a direct pulse-width table.

The MR18DE service description establishes what the IVT solenoid command does when it reaches that actuator. It does not establish that this target Channel-7B pin is connected to the actuator. Nor does the present evidence justify converting `0x0AF72` raw values into degrees or duty.

**Disposition:** keep `0x0AF72` and its companion/correction surfaces unchanged until the PB5-to-terminal-73 path and the PHASE receive path are identified, and until command-to-actual-cam response can be measured. Do not relabel unrelated `0x0A342/0x0A382` surfaces as VVT.

## 6. Next discriminators

1. Obtain a part-number-matched F501 ECU PCB/board image or schematic, or perform an unpowered continuity trace from ECM connector terminal 73 back through the board driver to the SH7058 PB5 pad; establish driver topology and polarity.
2. Trace ECM connector terminal 65 through the F501 board to PD4/TIO1E (SH7058 package function). The target mux, capture mode, interrupt enable and GR1E consumer are now identified; the physical net and count-to-angle reference remain the open questions.
3. Identify whether the target's ICI0A signal actually lands on the POS terminal 61 path or another pin. Keep that distinct from PHASE until proven.
4. Once both paths are joined, use a non-invasive scope/logging setup to compare commanded Channel-7B waveform, PHASE edges, and measured cam response. Only then estimate command polarity/transfer and build a measured operating schedule.
5. Separate physical output verification from calibration optimization; first establish which physical signal changes, then test whether changing `0x0AF72` changes it and whether torque improves.

## 7. Source references

- [2008 Versa MR18DE P0340 — CMP SENSOR (PHASE)](https://charm.li/Nissan-Datsun/2008/Versa%20L4-1.8L%20%28MR18DE%29/Repair%20and%20Diagnosis/A%20L%20L%20%20Diagnostic%20Trouble%20Codes%20%28%20DTC%20%29/Testing%20and%20Inspection/P%20Code%20Charts/P0340/)
- [2008 Versa MR18DE P0335 — CKP SENSOR (POS)](https://charm.li/Nissan-Datsun/2008/Versa%20L4-1.8L%20%28MR18DE%29/Repair%20and%20Diagnosis/A%20L%20L%20%20Diagnostic%20Trouble%20Codes%20%28%20DTC%20%29/Testing%20and%20Inspection/P%20Code%20Charts/P0335/)
- [2009 Versa MR18DE P0340 — PHASE connector terminal 3 to ECM terminal 65](https://charm.li/Nissan-Datsun/2009/Versa%20L4-1.8L%20%28MR18DE%29/Repair%20and%20Diagnosis/A%20L%20L%20%20Diagnostic%20Trouble%20Codes%20%28%20DTC%20%29/Testing%20and%20Inspection/P%20Code%20Charts/P0340/From%20VIn%20%23386334/)
- [2009/2012 Versa MR18DE P0335 — POS signal terminal 3 to ECM terminal 61](https://charm.li/Nissan-Datsun/2012/Versa%20Hatchback%20L4-1.8L%20%28MR18DE%29/Repair%20and%20Diagnosis/A%20L%20L%20%20Diagnostic%20Trouble%20Codes%20%28%20DTC%20%29/Testing%20and%20Inspection/P%20Code%20Charts/P0335/)
- [2011 Versa MR18DE P0075 — IVT pulse-duty function and ECM terminal 73 to solenoid terminal 2](https://charm.li/Nissan-Datsun/2011/Versa%20L4-1.8L%20%28MR18DE%29/Repair%20and%20Diagnosis/A%20L%20L%20%20Diagnostic%20Trouble%20Codes%20%28%20DTC%20%29/Testing%20and%20Inspection/P%20Code%20Charts/P0075/)
- [2007 Versa MR18DE P0075 — terminal 73 continuity and IVT circuit reference](https://boredmder.com/FSMs/Nissan/Versa/2007/EC.pdf#page=176)

No ROM, calibration, XML/XDF, A2L, ECU state, PCB, harness or hardware was changed.


## 2027-01-02 receive-path correction

This report's earlier §3.2 statement that the reviewed ATU1 handlers did not expose a second capture path is superseded. Target sub_243AE writes TIOR1C=0x06 and TIER1A=0x0010; sub_258A4 configures PD4/TIO1E; INT_ATU12_IMI1AE reads GR1E and performs timer-interval arithmetic. The dedicated report records all PCs and the remaining external net caveat. The separate channel-0 POS/ICI0A candidate and the terminal-73/PB5 output uncertainty remain unchanged.
