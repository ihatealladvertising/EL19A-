# Theory-led cartography spot-check: Z18 callback and Channel-7 path (2026-12-27)

**Disposition:** RECORD_ONLY. This note tests whether Z18 is a coherent intake-cam/VVT control path or a periodic callback envelope containing independent correction/state and Channel-7 register paths. No ROM, LST, A2L, XML/XDF, calibration values, axes/scalings, tools, zone boundaries or work-order lifecycle changed.

**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Theory and predictions

The donor/A2L/XDF leads create a plausible but unconfirmed VVT theory:

- the 8×8 `0x0ADF2/0x0AF72` pair superficially resembles an intake-cam timing schedule from the VQ35/350Z screenshot;
- the callback also updates a Channel-7 BFR7B hardware buffer, and SH7058 Channel 7 has documented TIO7A–D PWM capability;
- the nearby `0x0A452` table had historical A2L brackets `mMKPVTCL` / `mTAMADRET`, suggesting a possible cam-related correction vocabulary.

A coherent VVT-control interpretation predicts more than shared callback placement. It should expose a target-side cam-angle/phase coordinate or a defensible phase/adaptation state, a lookup result feeding a command calculation, and an operand-level route from that calculation into a configured/active output channel whose pin mux is established.

The competing theory is that Z18 is a periodic callback bucket containing separate signal-conditioning, generic correction/state and peripheral-buffer updates. The following spot-check distinguishes these.

## 2. Callback structure

Z18 spans `0x0AE670–0x0AFB1A`. Callback entry `loc_AE670` is reached from entry 83 (zero-based index 82) of the distinct 122-entry callback list at ROM `0x2187C`, executed by Z01 `sub_20DCE` after the Z02 `INT_TRAPA62` entry.

Within `sub_AE670`, the relevant sequence includes:

1. `sub_AF290` and its returned index/state;
2. paired lookups in `sub_AE8CE`;
3. subsequent conditional correction/qualification helpers;
4. indexed state staging in `sub_AF17A`;
5. the separate `sub_AF410 → sub_AF484 → loc_AF538` Channel-7 buffer update.

These are children in one periodic callback. Their order and co-location are scheduling evidence, not proof that the paired lookups feed the BFR7B output.

## 3. Candidate A — paired 8×8 lookup family

### Target reader and queries

`sub_AE8CE` makes two separate `sub_22C00` calls:

| Root | Call PC | Geometry | Payload disposition |
|---|---:|---|---|
| `0x0ADF2` | `0xAE910` | 8×8 UBYTE | all cells `0x80`; neutral companion |
| `0x0AF72` | `0xAE928` | 8×8 UBYTE | varying raw values 128–188 |

Both calls share Y vector `0x0F4AE` and use separate X vectors `0x0F4CA` / `0x0F50A`. The Y query is `U8[FFFF85A4]`; on the known producer path this is a saturated RPM/400 bucket. The stored Y breakpoints 24–104 would therefore represent about 9,600–41,600 RPM on that path, not a conventional engine-speed schedule. This is a strong conflict with the 350Z screenshot interpretation, while retaining the known-path/freshness qualification.

The X query is `U16[FFFF8494] >> 8`. `FFFF8494` is a periodic shadow of an `0x0A552)-derived internal working value. It is **not** target-proven engine load or cam angle.

### Results and local consumer path

The lookup results stage separately:

- `0x0ADF2 → U8[FFFF1708]`
- `0x0AF72 → U8[FFFF1707]`

`sub_AE9EA` reads both results and uses temperature-like `U8[FFFF84BA]` plus ROM bounds `0x8F09/0x8F0A` to select an endpoint or interpolate the pair. It stores the combined byte at `FFFF1CA5`.

This is not an exclusive producer: `sub_AE942` can replace/override `FFFF1CA5` from alternate byte/UWORD sources or a special `0x80` sentinel path.

The subsequent local path is:

`FFFF1CA5 → sub_AEC4A → U8[FFFF1012] → sub_AEE10`

`sub_AEE10` reads the `0x0A452` 8×8 UBYTE surface using `FFFF85A4` and `FFFF84BA), stages the result at `FFFF130B`, then uses unsigned byte arithmetic: multiply by `(U8[FFFF1012] - 0x80)`, shift, divide by 100, add `0x8000), clamp and store UWORD `FFFF16FC`. The sibling zero-curve path stages `FFFF16DC); conditional arithmetic updates `FFFF16F0); the local combination is stored as `FFFF1700`.

This proves an internal multi-curve correction/state calculation. It does not prove an idle-air, spark, dwell, cam-angle or actuator command.

### A2L interpretation check

The historical donor candidates for `0x0A452` include `mMKPVTCL` and `mTAMADRET`. The `mTAMADRET` degree conversion (raw−128) is contradicted by the target's unsigned divide-by-100 composition. `mMKPVTCL` remains a donor vocabulary/structural lead only; the target-side path is still a generic correction calculation with no established physical endpoint.

**Candidate A result:** the paired lookup family does not satisfy the predicted RPM×load/cam-phase schedule contract, and its traced consumers remain internal correction/state. Retain the raw paired classification; do not assign degrees or VVT semantics.

## 4. Candidate B — Channel-7 BFR7B buffer update

### State lineage and output calculation

`sub_AF17A` writes an indexed state byte at:

- index 0: `FFFF1D74`
- index 1: `FFFF1D75`

The index is supplied by `sub_AF290), which uses the temperature-like `FFFF84BA` value and ROM threshold `0x8457), with an adjustment selected by `FFFF34E0.bit2).

After all 122 callbacks complete, `sub_20DCE` copies 0x6A bytes from `FFFF1D12` to `FFFF1CA8). Thus `FFFF1D74` is mirrored to `FFFF1D0A). The later `sub_AF538` calculation in callback 83 reads this prior-completed-sweep snapshot, not the value just written to `FFFF1D74` during the same sweep.

The BFR7B calculation is independently gated:

- one branch uses `FFFF85D0` to choose `0x0339` or zero;
- another selects ROM byte `0x8F2C` or the prior-sweep `FFFF1D0A` using `FFFF85F4.bit6`;
- the calculated byte is multiplied by ROM `0x8FD7 = 33) and `0x27 = 39), then divided by `0x50 = 80).

At PC `0xAF592`, the RTS delay-slot instruction writes a UWORD to `R2 + 0x12), where `R2 = FFFFF580`. The effective destination is `FFFFF592`, the symbol `ATUII_BFR7B_W`. This is a real Channel-7 B buffer-register write, not a write to `TCNT7A` at `FFFFF580`.

The inputs `U32[FFFF1054+0x68C]` / `U32[FFFF1054+0x690]` participate in the indexed writer's computed branch, but their physical meaning remains unresolved. The two values are not proven cam-phase values.

### Do the two candidate paths converge?

No direct operand-level edge is established from:

`FFFF1707/FFFF1708 → FFFF1CA5 → FFFF1012`

or from the separate Z13 lookup `0x0EEDE` / result `FFFF9026`, into the BFR7B computation. The fact that both paths execute inside `sub_AE670` is shared callback context only.

### Channel 7 setup and pin boundary

Existing initialization evidence in `sub_243AE` includes writes to Channel-7 timer-control bytes `TCR7A/TCR7B`, status handling, a `TIER7` word write of zero, and initialization of Channel-7 counter/cycle/buffer registers. Other gated setup routines `sub_BE2B8/sub_BE352` also write `CYLR7B` and `BFR7B`.

These observations establish Channel-7 configuration activity, but the currently reused evidence does not establish the active runtime start/mode and compare-transfer conditions needed to prove that the callback's buffer value is emitted on TIO7B. Nor does it establish a target PFC mux assignment, package pin or board-level connection.

The SH7058 hardware manual's identification of TIO7A–TIO7D as possible Channel-7 PWM outputs establishes MCU capability only. It does not establish use of TIO7B by this ROM or connection to an IVT solenoid.

**Index caveat:** `INDEX/sh7058_mmio_census.tsv` lists the setup writers to `FFFFF592` but omits the already traced runtime `sub_AF538` writer at `0xAF592`. Treat that census as incomplete for this address; do not use its current writer list as a complete negative audit.

**Candidate B result:** a hardware-buffer write exists, but its source fields, active timer/output configuration, PFC route and physical function remain unresolved. It is not enough to identify the path as VVT.

## 5. Overall disposition

**Supported:** Z18 is a periodic callback envelope containing at least two distinct software paths: a paired lookup / temperature-conditioned internal correction-state path and a separate indexed state / Channel-7 BFR7B buffer-update path.

**Narrowed / not supported:** the idea that the `0x0ADF2/0x0AF72` pair is the 350Z-style RPM×load intake-cam schedule. The known target query coordinates conflict with that interpretation, and no cam-phase consumer is shown.

**Still open:** whether the independent BFR7B path controls any physical PWM load, whether that load is an IVT/VVT actuator, whether `0x0EEDE` has a VTC-related function in Z13, and what the indexed U32 inputs mean.

Confidence is **HIGH** for callback placement, table/query/result mechanics, the separate BFR7B state path and effective MMIO address; **MEDIUM** for the generic periodic-correction/callback-bucket description; **LOW / OPEN** for physical actuator identity and any VVT assignment.

No definitions, units, table values, axes/scalings, output pins, physical actuators or zone boundaries are promoted by this report. `CONTROL/WO90375.md` remains OPEN and was not edited.

## 6. Next discriminators

The next small Z18 checks should be limited to:

1. resolve the source/meaning and state gates for U32 `FFFF16E0/FFFF16E4) and `FFFF85F4.bit6`, only far enough to see whether they are compatible with a cam command or unrelated state;
2. establish whether the Channel-7 timer is started/configured for buffer transfer and whether a target PFC write selects TIO7B;
3. stop treating callback co-location as a dataflow join. Only reopen the VVT hypothesis if one of those checks yields an actual phase-state → command → output path.

If those edges fail to converge, keep Z18 classified as mixed periodic state/correction and leave VVT unresolved rather than expanding the hypothesis.

## 7. Evidence reused

- `EVIDENCE/EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md`
- `EVIDENCE/EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md`
- `EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.md`
- `EVIDENCE/EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md`
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V14_DETAILED_ZONE_INSPECTION_2026-12-26.md`
- `CONTROL/WO65037.md`, `CONTROL/WO65106.md`, `CONTROL/WO65290.md`, `CONTROL/WO90040.md`, `CONTROL/WO90375.md`
- `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md`
- `INDEX/sh7058_mmio_census.tsv`

**Final boundary:** target-side theory test and existing-evidence reconciliation only. No new calibration definition, map semantics, physical sensor assignment, output-pin mapping, actuator identity or work-order status is claimed.
