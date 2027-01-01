# EL19A WO90375 — Channel 7B remaining software-gap closure V1

**Date:** 2027-01-01  
**Disposition:** `RECORD_ONLY` — bounded target-software clarification; no ROM, calibration, XML/XDF, hardware, or actuator work.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned Stage-16 listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Result

The two previously open selector-producer questions are closed by identifying both fields as per-sweep snapshots of upstream live flags. The Channel-7B X-query lineage is also closed to its upstream A552-corrected TP-like working quantity. The old `×400` interpretation of the `0x0F4AE` Y-axis is withdrawn; the applicable scale is `×50 diagnostic RPM/count`.

The slot-1 branch has been checked as a bounded negative: no active direct caller, producer, or consequential consumer is established. It is not required by the active Channel-7B output route.

**Software-side disposition:** the Channel-7B feed-forward PWM route is isolated through the MCU compare and PB5/TO7B output boundary. No remaining software question identified in this bounded pass blocks that conclusion. This does not identify a physical actuator or establish a closed-loop cam-phase controller.

## 2. `FFFF3620.bit3`: snapshot mirror and integrity/fail-safe source

### Snapshot relationship

At `sub_20DCE`, PCs `0x21280–0x21286`, the target copies `0x12` bytes from `FFFF3628` to `FFFF3616` using `sub_21FFC`.

Therefore:

- Snapshot destination: `FFFF3620 = FFFF3616 + 0x0A`.
- Live source: `FFFF3632 = FFFF3628 + 0x0A`.
- `FFFF3620.bit3` is the per-sweep mirror of `FFFF3632.bit3`, not an independently produced selector.

### Live writers and branch meaning

- **Clear:** `sub_BE2B8`, PCs `0xBE2C0–0xBE2CA`, applies `AND #0xF7` to clear bit 3. The routine is called at `0x2B2D6`, `0x2D3F2`, and `0xBC9CC`.
- **Set:** `sub_BE352`, PCs `0xBE830–0xBE836`, applies `OR #8` in case `U8[FFFFA071] == 3`; callsite `0x2B34E`. This is the RAM/ROM/DMAC integrity and fail-safe monitor.

The monitor checks RAM patterns `0x55555555/0xAAAAAAAA` and ROM checksum regions `[0x5FFE,0x6EFE]` and `[0x8200,0x100000]` against the stored values at `0x99DC/0x99E4`. The failure path also cuts ignition and fuel injection and forces Channel 7B period/compare state (`CYLR7B=4125`, `BFR7B=0x0339`; compare write at `0xBE90C`).

Thus the local source selection in `loc_AF538` now has a proven upstream meaning:

- `FFFF3620.bit3 = 0`: ordinary calculated-input branch (then `FFFF85F4.bit6` chooses the previous-sweep value or `0xFF`).
- `FFFF3620.bit3 = 1`: integrity/fail-safe fallback branch (`U8[FFFF85D0] > 0 ? 0x0339 : 0`).

The fail-safe monitor's associated fuel/ignition cut and forced timer compare make this an integrity override, not an ordinary VVT operating-mode selector.

## 3. `FFFF1E6C.bit5`: snapshot mirror and one-sweep event source

### Snapshot relationship

At `sub_20DCE`, PCs `0x21258–0x21272`, the target copies `0x0B` bytes from `FFFF1E6E` to `FFFF1E63` through `sub_21FFC`.

Therefore:

- Snapshot destination: `FFFF1E6C = FFFF1E63 + 9`.
- Live source: `FFFF1E77 = FFFF1E6E + 9`.
- `FFFF1E6C.bit5` is the per-sweep mirror of live `FFFF1E77.bit5`.

### Upstream event generation

`sub_AF374` (`0xAF374–0xAF40E`) derives `FFFF1E25.bit5`. It sets that request only when all of these conditions hold:

1. `FFFF860B.bit3 == 0`.
2. `FFFF1CA5 == 0x80` (neutral command).
3. `FFFF1E25.bit4 == 1`: low-RPM state derived from `U8[FFFF85A9]`, at 25 diagnostic RPM/count, against `ROM[0x8F2D]=40` (nominal 1,000-RPM threshold with 8-count / 200-RPM hysteresis).
4. `U8[FFFF84B4+6]` is above `ROM[0x8F31]=65` and at or below `ROM[0x8F30]=170`.
5. `U8[FFFF852A]` (0.08-V/count battery representation) is within `ROM[0x8FDC..0x8FDD]`.

`sub_AF410`, called from `sub_AE670) at `0xAE6CC`, consumes that request. When the request is set and `FFFF1F96 == 0`, it sets live `FFFF1E77.bit5` for one sweep, latches `FFFF1E25.bit1`, and reloads `FFFF1F96` to `ROM[0x8FC9]=10`. It clears the pulse on the following sweep at `0xAF45A`.

The snapshot then exposes the event as `FFFF1E6C.bit5`. `sub_AF484` detects its rising edge relative to previous-sweep `FFFF1E39.bit7` and starts the seven-sweep `FFFF85F4.bit6` pulse using `ROM[0x8FC8]=7`; that pulse selects `ROM[0x8F2C]=0xFF` in the calculated PWM branch.

This closes the ordinary software producer. The observable behavior is a one-sweep event under a low-RPM/neutral-command and status-qualified window, followed by a seven-sweep source-selection interval. A proposed physical purpose such as a solenoid unstick/clean cycle is not established by this software trace and is not adopted as a label.

## 4. Correct `FFFF85A4` scale and Channel-7B table coordinate

The existing arithmetic erratum `EVIDENCE/EL19A_FFFF85A4_RPM_SCALE_ERRATUM_2026-12-31.md` supersedes the earlier `×400` interpretation.

On the established producer path:

- `U16[FFFF85DA] = U16[FFFF8596] >> 6`.
- `U8[FFFF85A4] = min(U16[FFFF8596] >> 8, 255)`.
- Therefore `FFFF85A4 = FFFF85DA >> 2`.
- The diagnostic PID 0C representation gives `FFFF85DA` 12.5 diagnostic RPM/count, so `FFFF85A4` is 50 diagnostic RPM/count until byte saturation.
- `FFFF85A9` is a distinct query at 25 diagnostic RPM/count; do not transfer its scale to `FFFF85A4`.

The `0x0F4AE` breakpoints `24, 40, 56, 64, 72, 80, 88, 104` therefore display as `1,200, 2,000, 2,800, 3,200, 3,600, 4,000, 4,400, 5,200 diagnostic RPM`. This is a plausible engine-speed domain; the old 9,600–41,600-RPM conversion is withdrawn.

The independent timer/capture clock is not calibrated by this PID-derived scale. The axis conclusion is specifically a diagnostic-RPM coordinate derived from the known target data path.

## 5. `FFFF8494 >> 8`: Channel-7B query source and meaning

### Writer and rolling snapshot

The producer trace reused from `WO90257/WO90261` identifies:

1. In `sub_28C36`, the ECT-indexed lookup `0x10FEA` produces `W=U16[FFFF1848]`.
2. The `0x0A552` lookup supplies unsigned byte `M), a multiplicative correction (raw 128 is neutral).
3. The fixed-point arithmetic produces `N=floor(W×M/512)` and writes the intermediate to `FFFF84AC).
4. The corrected working word is `U16[FFFF8496] = min(4×N, 0xFFFF)` at `0x29302`.

The periodic snapshot in `sub_20DCE`, PCs `0x20E24–0x20E34), saves the previous `FFFF8494` to `FFFF8498`, then copies current `FFFF8496` into `FFFF8494`. The Channel-7B caller reads that rolling word at `0xAE8F2–0xAE8F8) and shifts it right eight bits.

### Exact Channel-7B query behavior

In `sub_AE8CE`, the second query supplied to the `0x0ADF2` / related lookup call is branch-selected:

- Normal data arm: `U16[FFFF8494] >> 8`.
- Bypass arm: literal `0xFF`.

The selected byte is passed as the second/X query to the `0x0F4CA` axis; the first/Y query is direct `U8[FFFF85A4]` against `0x0F4AE`.

The software lineage is therefore no longer unknown: the X query is the high byte of the A552-corrected, ECT-indexed TP-like working word, carried through a periodic RAM snapshot. It is **not proven engine load, MAF flow, cam angle, or calibrated time**. The precise physical engineering unit of the upstream TP-like word remains uncalibrated, and the bypass condition's higher-level physical interpretation is not assigned here.

Keep `FFFF84AC`, `FFFF8496`, and `FFFF8494` distinct; the separate operating-model path to `FFFF84AC` is not an alias for the `FFFF8496/FFFF8494` working-word path.

## 6. Slot-1 audit: bounded negative, non-blocking

The pinned Stage-16 listing has one direct call to `sub_AF17A`: the BSR at `0xAE6C4` in `loc_AE670`. Its delay slot sets `R4=0`, selecting slot 0.

- Slot 0 reads `U32[FFFF16E0]`, writes `FFFF1D74), and is mirrored after the callback sweep to `FFFF1D0A).
- The generic index-1 branch would read `U32[FFFF16E4]` and write `FFFF1D75` only if a caller supplied `R4=1`.
- No additional direct BSR/JSR/JMP/BRA/BRAF operand to `sub_AF17A` or named callback-table entry was found in the listing.
- `FFFF16E4` is an uninitialized RAM allocation in the inspected data map.
- No consequential consumer of `FFFF1D75` / post-sweep `FFFF1D0B` is established. The active BFR7B output path reads `FFFF1D0A`, not `FFFF1D0B`.

**Disposition:** the slot-1 branch is not part of the demonstrated active Channel-7B route and is non-blocking for software-path isolation. This is a bounded direct-reference negative, not a proof that an opaque computed/indirect dispatch can never select it. No further slot-1 search is recommended unless new evidence exposes an R4=1 caller or a real consumer.

## 7. Updated gap register and stop boundary

| Item | Status after this pass | Blocking for software-path isolation? |
|---|---|---|
| `FFFF3620.bit3` producer | Closed — live source, writers, fail-safe meaning and snapshot mirror proven | No |
| `FFFF1E6C.bit5` producer | Closed — live pulse writer, qualification gates and snapshot mirror proven | No |
| `FFFF85A4` / `0x0F4AE` scale | Corrected — ×50 diagnostic RPM/count; old ×400 withdrawn | No |
| `FFFF8494 >> 8` source | Closed to A552-corrected `FFFF8496` TP-like working word and periodic snapshot | No |
| `FFFF8494` engineering unit | Uncalibrated; no load/airflow/ms/cam-angle label justified | No |
| Slot-1 `FFFF16E4/FFFF1D75/FFFF1D0B` | Bounded negative; not used by demonstrated active output route | No |
| `0xFF` bypass-arm higher-level meaning | Unassigned; exact local behavior is known | No |

The remaining physical board/wiring/actuator identity and any real cam-phase feedback question are intentionally outside this bounded software pass. Other independent WO90375 branches (including the separate `0x0EEDE` lead and the `0x1109A/0x0971A` separation) retain their existing statuses; this report does not close WO90375 as a whole.

## 8. Reused source records

- `EVIDENCE/EL19A_WO90375_CHANNEL7B_PWM_AND_VVT_BOUNDARY_CLOSURE_V1_2027-01-01.md` — established software PWM chain, timer setup and MCU pin mux.
- `EVIDENCE/EL19A_FFFF85A4_RPM_SCALE_ERRATUM_2026-12-31.md` — controlling 50-RPM/count derivation.
- `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` — `0x10FEA` / `0x0A552` calculation into `FFFF8496`.
- `EVIDENCE/EL19A_WO90257_LOAD_AIRFLOW_QUERY_SCALE_V1.md` and `EVIDENCE/EL19A_WO90261_FFFF8496_FFFF8494_SOURCE_AUDIT_V1.md` — writer and rolling-snapshot closure.
- `CONTROL/WO90375.md` §§15–26 — prior bounded slot-1 and Channel-7 evidence, superseded where this report explicitly corrects it.

No ROM/LST/calibration/XML/XDF/axis payload, tool, or hardware was changed.
