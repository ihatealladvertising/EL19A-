# EL19A Stage 2 RAM Retention and Restore Boundary — 2026-12-31

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**Scope:** Static audit of the current Stage-2 patcher / CAN live protocol. No ECU runtime or bench retention test was performed.  
**Status:** Target-code behavior is established; physical key-off retention timing is not.

## 1. Finding

The current Stage-2 `A2` live-edit commands write the calibration **RAM mirror**, not the Flash-backed map pages. The patched ECU code has no `A2` Flash-commit operation. Therefore a dialed-in RAM image is not an automatically permanent ECU calibration.

The current design supports **warm-restart preservation when the RAM header guard survives**, but does not provide nonvolatile storage of the live edits. On a cold initialization (guard absent), the hook reloads Flash Page 1 into the mirror. On any map switch, the selected Flash page replaces the entire mirror. The next start after actual power loss must therefore be assumed to return to the Flash baseline unless a tested RAM-retention condition or an external restore procedure is provided.

## 2. Direct write path: `A2` writes only to RAM

In `tools/uprev_live_sci_port.py`, `can_live_rw_handler`:

1. Parses the 24-bit offset and access width.
2. Checks the header guard and mirror bounds/alignment.
3. Computes `r5 = ram_data_base + offset`.
4. For write subcommand `0x02`, stores the supplied byte, word or longword directly through `@r5` (`mov.b`, `mov.w`, or `mov.l`).
5. Reads the just-written RAM value back and returns it in the positive response.

The destination is the RAM mirror at `ram_data_base` (for EL19A Stage 2, `0xFFFF4140`). These stores do not point to the Flash page area and do not invoke a Flash erase/program routine.

The corresponding documented protocol supports:
- `0x01`: read 1 / 2 / 4 bytes from the RAM mirror;
- `0x02`: write 1 / 2 / 4 bytes to the RAM mirror;
- `0x03`: report guard / mirror base / layout;
- `0x04`: select a Flash-backed page and copy it into RAM;
- `0x05`–`0x07`: status, expected page CRC and table-descriptor information.

There is no `A2` subcommand to commit the live mirror to nonvolatile Flash.

## 3. Init-hook behavior

`init_ram_copy_hook` reads the guard magic at `ram_base + 4`:

- **Guard present:** it skips page copy and CRC initialization, preserving the RAM mirror and its header. This is the implemented warm-restart path.
- **Guard absent:** it clears the header, copies the configured Flash Page 1 into `ram_data_base`, verifies CRC-32 against the build-time Page 1 CRC, then publishes the active-page state and guard magic last.

The guard is a word in the RAM header, not an independently persistent record. The code does not establish that the guard or the mirror remains powered through a key-off interval. It only establishes the conditional behavior if the guard is still present when the init hook executes.

Accordingly:
- A software / warm restart that leaves the RAM contents intact can preserve edits.
- A key-off / key-on cycle may preserve edits only if the relevant ECU RAM rail retains the data and guard; this must be measured on the actual vehicle.
- A full power removal or battery disconnect should be treated as losing the volatile mirror. On the next cold init, Page 1 is reloaded from Flash.
- The current code must not be described as nonvolatile or battery-independent live-tune persistence.

## 4. Map switching discards unsaved live edits

CAN subcommand `0x04` verifies the CRC of the requested Flash page and then calls `copy_page_raw` with that page as source and the RAM mirror as destination. This replaces the **entire** mirror and updates the active-page header. It does not merge previous edits or first save them elsewhere.

The tool documentation explicitly states that live edits are volatile and replaced by the selected page. Therefore a host workflow must treat every map switch as a reload boundary and reapply that page's saved live profile after selection.

## 5. What is available now versus what is missing

### Available in the current patcher

- Flash pages can be prepared offline at build time using `--map-page` or `--map-table` and embedded into a patched ROM.
- The ECU can read / write selected values in the RAM mirror over CAN.
- The ECU reports page CRCs and live-table descriptor offsets / lengths.
- A host can read the descriptor payloads and save an external snapshot; the firmware read interface is byte/word/longword granular.
- A warm restart can retain the mirror if the guard remains present.

### Not implemented by the current Stage-2 patcher

- No live ECU Flash erase/program/commit command for the Stage-2 pages.
- No nonvolatile storage of the A2 live edits in ECU EEPROM or another persistent device.
- No built-in host-side cold-start profile restore / automatic replay.
- No verified vehicle-specific statement about how long RAM remains retained after key-off.

The patcher's offline output-ROM generation and an external tuning-shop flash are separate from the ECU's live `A2` write service. Do not conflate them.

## 6. Recommended one-shot-flash-compatible persistence design

Until a true in-ECU nonvolatile commit path is separately proven and made safe, use the safe Flash Page 1 as the fallback and design an **external host profile save / restore** workflow:

1. At the shop, after Stage-2 dial-in, read back the selected live descriptors and save them to a versioned profile tied to the exact patched-ROM hash, page index, descriptor manifest, page size and calibration revision.
2. On every ECU connection, query `A2 03`, `A2 03 01`, `A2 05`, `A2 06` and `A2 07` to verify guard, page count/size, active page, expected CRCs, and descriptor layout before replay.
3. After a cold initialization, restore the saved values through `A2 02` writes and verify each write by readback. If the manifest or base ROM/page identity differs, refuse the replay rather than writing stale offsets.
4. After every `A2 04` map switch, reapply the profile belonging to the newly selected page; otherwise the live changes have been replaced by that page's Flash baseline.
5. Save a fresh snapshot after each accepted tuning session. Keep an untouched copy and a human-readable delta / revision log.

The app / host restore controller is **not part of the current patcher** and must be implemented and tested before the live dial-in can be called persistent across cold starts. The Flash baseline remains the fail-safe state if no restore occurs.

## 7. Consequences for the calibration plan

- Stage 1 must remain safe and driveable on its own for 91 RON and the intended temperature range.
- Stage 2 still provides the major post-flash dial-in capability, but its final settings persist across a cold start only if the host restore workflow is used or a separate validated nonvolatile mechanism is added.
- The descriptor ranking remains valid as a tuning-value / footprint analysis; it does not itself solve profile persistence.
- Do not freeze the final descriptor manifest until the restore format and host transaction ordering can represent every selected descriptor, including shared aliases and paired maps.
- Do not change ECU Flash-writing code as part of this documentation finding. Any Flash commit implementation requires a separate target-side safety analysis and validation.

## 8. Evidence pointers

- `tools/uprev_live_sci_port.py`: `init_ram_copy_hook` assembly at approximately lines 1782–1824; CAN live handler at approximately lines 2056–2340; map-switch handler at approximately lines 2390–2490.
- `tools/uprev_live_sci_port.md`: init semantics in §3; map-switch replacement semantics in §4; A2 protocol and descriptors in §6–7; current limits in §10.
- The generated patcher manifest records `init_policy` as cold copy / CRC / guard and warm-preserve, and `switch_policy` as a CRC-verified whole-page copy into RAM. The patcher documentation also states that EL19A output is CAN-only and is not committed/flashed by this work.

**Change boundary:** Documentation / static implementation audit only. No ROM bytes, calibration values, patcher source, XML/XDF definitions, ECU state, or flash-write behavior changed.
