# EL19A V23 ignition definition reconciliation — 2026-12-25

**Status:** bounded target-evidence reconciliation and V23 definition sync. This does not close WO90274 or claim that all physical ignition semantics are resolved.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.

## 1. MBT reference and trim semantics

The working Nissan strategy model is:

\[
\theta_{\mathrm{basic}}=\theta_{\mathrm{MBT}}+\Delta\theta_{\mathrm{trim}}
\]

Positive trim advances; negative trim retards. This is the owner's strategy interpretation framework, not target-side proof that a particular EL19A table stores a direct signed degree delta.

- `0x0A0F2` is the strongest current EL19A timing-state correction input. It is an 8×8 UBYTE lookup queried by load-derived `U8[FFFF84A4]` and timer-capture/delta-derived `U8[FFFF85D1]`. The latter's physical coordinate remains unresolved, so its XML axis is now raw rather than RPM.
- The result is centered by subtracting `0x80` into signed `FFFF1088`. `sub_46E42` combines that with `FFFFB374` and conditional state terms, then writes `FFFF1992`; `sub_470CC` stages the result at `FFFF85CB` and passes it into the ATU-II Timer11 scheduling path.
- This proves a conditional contribution to timing state, not a direct MBT-relative trim, not the MBT baseline, and not a degrees-per-count scale.
- `0x09B2E`, `0x09C2E` and `0x09DAE` remain ignition timing trim candidates, with the frozen cold-engine / warm-high-octane / warm-regular-fuel labels retained as XDF/donor cross-references rather than fully proven target operating semantics. The selector audit in FND-000031 / WO70084 supersedes the older shorthand: `FFFF1D7D.bit7` is the pointer chooser (`0` → `0x09C2E`, `1` → `0x09DAE`), and its initializer copies ROM `0x87CB.bit7`; the pinned byte is `0x01`, so the post-initialization bit is clear and `0x09C2E` is selected. These two 256-byte payloads are identical, so the pointer choice is numerically neutral. `FFFF1D81.bit5` is not the map selector: it gates 2-read versus 3-read lookup-path shape. It is `1` at reset and no writer to bit 5 was found in the pinned image; ROM `0x8CD1.bit1` is also `1`, enabling the three-read variants. `0x09B2E` is conditionally read under the separate `FFFF84BA` threshold branches (constants `0x78` and `0x6E`). No target-side octane/fuel input has been tied to a selector that changes the calibration payload. The candidate family is not proven to encode direct MBT deltas or degrees; high-bit marker semantics and x−64 donor conversion remain unresolved.
- Accordingly, all four objects remain raw UBYTE. No MBT reference producer or physical angular conversion is claimed.

## 2. GOV / GOV3 family

- `0x0E828` is the strongest current GOV-family candidate, not a proven GOV/GOV3 identity. Its target query is a clamped load-derived value from `U8[FFFF849A]`; its result is first combined with `U8[FFFF1054+0x1DE]`. The consequential downstream consumer and a causal path into final spark timing remain unresolved.
- The rail/corpus crosswalk returns competing donor identities: `mTGOV`, `mTGOV3`, `mTGOVCLCH`, `mTGOVL`, `mTGNSTST2`, `mTGZAS` and other non-GOV alternatives. It does not uniquely identify the target root.
- `0x0E830` and `0x0E838` are constant zero vectors. `0x0E840`, `0x0E848` and `0x0E858` are separate branch-selected vectors; their inspected results reach internal correction/staging fields, but no physical spark-angle endpoint is proven. They are not assigned GOV/GOV3 labels.
- No EL19A trace demonstrates that GOV deceleration timing bypasses the normal MBT-related path. Donor descriptions of coolant additions, Drive/Neutral selection, clutch/lean modes and x−128 degree conversion are not imported.

## 3. Dwell and APC pulse/charge timing

The latest target-side trace supersedes the older broad conclusion that `0x0E708` is a dead output. Its RAM copy at `FFFF11BD` is not read, but the lookup result remains live in a register.

- `0x0E708` is queried with `max(U8[FFFF852A],1)`. `FFFF852A` is a snapshot of the AN0/ADDR0-derived control-module-voltage byte; OBD PID 0x42 establishes 0.08 V per query count. The 8 fixed knots therefore display as 0.00 through 17.92 V in 2.56 V steps, with a runtime floor of 0.08 V.
- The live result multiplies the companion `0x0E700` result and a ROM-derived factor. The composite feeds `FFFF1D4D`, is copied to alias `FFFF1CE3`, and is read by `INT_ATU11_IMI11B` in Timer5 GR5A/GR5B interval computation. Timer5 schedules Timer11 and APC pulse-output control.
- Initialization selects all four APC outputs, PD8/PULS0 through PD11/PULS3. The normal spark scheduler also uses Timer11/APC.
- `0x0E700` is not an RPM curve in this stock ROM: its query is forced to raw value 8 by the caller's ROM clamp constants. Its result is nevertheless used as the companion factor in the same composite.
- The exact V6 payload correspondences to `mTDWLNE` (`0x0E700`) and `mTDWLVB` (`0x0E708`) support the dwell-family hypothesis. Target evidence gives a strong ignition APC pulse/charge-timing relationship, but it does not distinguish coil dwell itself from another ignition-synchronous APC pulse interval correction.
- Still unresolved: dwell time in milliseconds or other physical Z units, PULS channel-to-cylinder mapping, external coil driver/harness routing, and the board-level voltage-sense net. Raw UBYTE cells are retained.

## 4. V23 definition changes

- Reclassified `0x0A0F2` as a provisional conditional ignition timing-state correction input; corrected its Y axis to raw timer-capture/delta query coordinates.
- Clarified `0x09B2E/0x09C2E/0x09DAE` as raw ignition timing trim candidates under the MBT-relative framework, without asserting degree scaling.
- Identified `0x0E828` as a provisional GOV-family candidate, keeping competing donor matches and missing downstream sink explicit.
- Replaced false RPM/battery/donor-only dwell labels on `0x0E700/0x0E708` with target-grounded APC pulse timing descriptions. `0x0E708` now has a control-module-voltage display axis (0.08 V/count); `0x0E700` retains a raw query axis and notes its fixed value of 8 in this ROM. Z values remain raw.

## 5. Remaining definition boundaries

The following are **not closed** by this pass:
- The EL19A MBT reference producer, direct MBT-relative map identity, signed angular scale and complete ignition correction composition.
- The exact target root(s) and mode logic for GOV/GOV3, their downstream spark consumer, and whether any GOV path bypasses the normal timing strategy.
- Whether the E708-derived APC interval is coil dwell specifically, its physical time unit, cylinder/channel allocation and external driver/harness connection.

WO90274 remains IN_PROGRESS. No ROM bytes, A2L source, historical closed WO reports, or work-order lifecycle fields are changed by this reconciliation.

## Sources

- `CONTROL/WO90274.md`, `FINDINGS/records/FND-000087.md`, `FINDINGS/reconciliations/REC-000093.md`.
- `EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md` (2026-12-23 follow-ups on ADDR0/PID 0x42, E708 live result, Timer5/Timer11/APC, PD8–PD11).
- `EVIDENCE/EL19A_VVT_XML_GOV_CROSSCHECK_2026-12-22.md` (2026-12-24 GOV boundary).
- `CONTROL/WO65203.md`, `CONTROL/WO65290.md`, `EVIDENCE/EL19A_MR18_MR20_IGNITION_SIGNAL_PATH_V1.md`.


## 6. User-directed ignition-map label freeze — 2026-12-25

The V23 display labels are frozen as follows:

- `0x09B2E`: **Ignition Timing Trim — Cold Engine** (donor-family analogue `mMADVTRMC`).
- `0x09C2E`: **Ignition Timing Trim — Warm / High-Octane** (donor-family analogue `mMADVTRMH`; selected when mode bit 5 is set in the inspected target branch).
- `0x09DAE`: **Ignition Timing Trim — Warm / Regular Fuel** (donor-family analogue `mMADVTRMR`; default placement when mode bit 5 is clear in the inspected target branch).

The freeze applies to display labels and selector-role naming only. It does **not** promote cells to degrees, apply an `x-64` conversion, prove a direct MBT-relative delta, or resolve bit 7. All three remain raw UBYTE maps with the established target axes.

Cell-value boundary: `0x09B2E` is the distinct payload; `0x09C2E` and `0x09DAE` are byte-for-byte identical. The cell values distinguish the first payload from the shared pair, but cannot distinguish the two members of that pair. Their separate frozen labels are supported by the target's selector/call-path evidence, not by different stored cell values. The supplied `sentra_RR.jpg` was reviewed as a reference presentation; its source-side “low/high detonation” wording is not imported as a direct EL19A physical-mode claim.

No ROM bytes, table extents, axes, scalings, or work-order lifecycle fields were changed. WO90274 remains IN_PROGRESS.


## 7. Selector-process correction — 2026-12-25

The detailed caller/selector audit in `FINDINGS/records/FND-000031.md` and `CONTROL/WO70084.md` supersedes the earlier shorthand that mode bit 5 selects the high-octane map.

- `FFFF1D7D.bit7` is the actual `0x09C2E` / `0x09DAE` map-pointer chooser. Its initializer at PC `0x29164` takes the bit from ROM `0x87CB.bit7`; pinned ROM byte `0x87CB=0x01` clears the bit. Thus `0x09C2E` is selected after initialization. The two target payloads are byte-identical, so this choice does not change lookup values.
- `FFFF1D81.bit5` is a 2-read / 3-read path-shape gate within `sub_472DC`; it is not an octane-map selector. The full symbolic-reference scan found no writer to bit 5; the RAM mirror is `0xFF` at reset, so the bit is 1 in the pinned image. The only writes to this byte set or clear bit 7.
- ROM `0x8CD1=0x86` has bit 1 set and is the second gate, so the three-read path variants are active in the pinned build. The separate threshold input `FFFF84BA` chooses which sub-path is taken against ROM bounds `0x8F09=0x78` and `0x8F0A=0x6E`; its producer/physical meaning is not located.
- No target-side fuel/octane input or runtime process has been shown to switch between numerically distinct high-octane and regular-fuel payloads. Do not tune `0x09C2E` under the assumption that the current firmware selects it conditionally for high-octane fuel.

This correction supersedes the prior sentence in §1 that attributed `0x09C2E` selection to mode bit 5. No WOs were reopened or changed.
