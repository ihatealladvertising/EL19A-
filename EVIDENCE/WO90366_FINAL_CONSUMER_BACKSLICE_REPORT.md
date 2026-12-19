# WO90366 — Final-consumer backslice results

**Date:** 2026-12-19  
**Status:** BOUNDED COMPLETE — repository-side source reconciliation and target-byte verification complete; unresolved semantic edges retained.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Scope and method

This is a bounded, source-evidence backslice from the already established normal-control consumers in WO90355–WO90357. It is not a new whole-ROM trace or a generic dependency graph.

Work performed:
- Read the three committed trace reports and their exact TSV/JSON evidence bundles from current `main`.
- Cross-checked reported ROM-backed inputs against the pinned V22 XML and `EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`.
- Read the repository's target ROM bytes directly, decoded the 1 MiB image and independently recomputed its SHA-256. It matches the stated target identity exactly.
- Reused current Findings and prior bounded WOs to correct superseded interpretations instead of repeating completed traces.
- Recorded new placements/operands separately from existing objects, code-path flags, immediate constants and unresolved inputs.

No ROM, XML, A2L, calibration values, scanner/source tools, V22 baseline or V23 staging artifacts were changed by this work.

## 2. New target-backed calibration candidates

### 2.1 `0x10AA4` — missing 16×1 UWORD lookup curve

**Disposition: NEW TARGET PLACEMENT — highest-confidence addition from this backslice.**

The target calls the UWORD lookup helper `sub_22E7C` with either:
- `0x10AA4` when the transformed query is below `0x3C00`, using `query << 2`; or
- `0x10A84` when the transformed query is at/above `0x3C00`, using `query - 0x3C00`.

This split is present in both the normal update `sub_3723C` (lookup call at `0x372A8`) and the P0101 monitor `sub_76736` (lookup region `0x76786–0x767C8`). Both paths use the same fixed-grid UWORD lookup helper. The helper's 16-entry endpoint access establishes a 32-byte table; the matching existing `0x10A84` XML definition supplies the static grid `0x0000..0xF000`, step `0x1000`.

V22 already contains `0x10A84` as 16×1 UWORD but contains neither a root nor axis row for `0x10AA4`. The V22 `0x10AC4` object is a separate, immediately following 16-word constant surface; it does not occupy or alias `0x10AA4`. The target extent `0x10AA4–0x10AC3` is exactly 32 bytes and does not overlap it.

Target ROM values at `0x10AA4`, UWORD BE:

```
04FF 3FFF 6CFF 8DFF A1FF AEFF B6FF BCFF
C1FF C5FF C7FF C9FF CAFF CBFF CCFF CCFF
```

**Suggested staging identity:** `RAW_0x10AA4_2D_IMPL_uint16_16x1`  
**Suggested axes:** reuse the same 16-point static raw grid as `0x10A84`.  
**Function:** shared branch-selected lookup curve feeding the FFFF857A normal-control state and the P0101 monitor result.  
**Do not claim:** physical airflow, MAF transfer, torque, load, percentage or a donor A2L symbol. The query is a transformed internal state; its physical domain remains unresolved.

The existing `tools/reconcile_wo90358_v23.py` has a `CONSUMER_ANCHORS` entry for `0x10AA4`, but it only emits rows for objects already found in the V22 inventory. Because `0x10AA4` is absent from that inventory, the current reconciliation function drops the anchor instead of proposing a new root. V23 integration needs an explicit target-local missing-placement path; do not solve this with a hard-coded XML patch or a second scanner.

### 2.2 `0x87C6` — exact one-pole filter coefficient

**Disposition: NEW TARGET-VERIFIED SCALAR; function established, physical signal domain unresolved.**

Target byte: `0x1A` (26). In `sub_36A26`, when the filter gate is enabled, it computes:

```
new_state = (command * 26 + old_state * (256 - 26)) >> 8
```

A ±1 endpoint-change rule prevents rounding from leaving the filtered state stuck while it differs from the input. If the gate is disabled, the command is copied directly. The destination is `FFFF1810`; the command/input is `FFFF1840`.

This is a one-pole filter coefficient (`26/256`), not a gain on an error term. The target function and exact coefficient are established by WO65313/WO65493 and the WO90355 edge bundle. V22 has no `0x87C6` scalar.

**Suggested representation:** raw UBYTE coefficient, with a description giving the exact formula. A unitless ratio display is mathematically defensible but raw-byte presentation is safer for the first staging pass. Do not assign physical units to the filtered signal.

### 2.3 `0x8811` — weighted-path selector/depth

**Disposition: NEW TARGET-VERIFIED CONTROL SCALAR; tunability should remain HOLD pending project policy review.**

Target byte: `0x04`. In `sub_388B4`, nonzero selects the weighted-update path; the code passes `value - 1` (3) to the existing weight-selection helper, blends the previous internal state with the current target contribution, applies a one-count step rule and clamps the result into `FFFF9992`. With the target value 4, the selected path uses the four-way weighting branch.

This is a selector/depth parameter in a weighted internal-state update, not a physical gain or percentage. WO65313 records the exact target value and branch mechanics. V22 does not contain `0x8811`.

**Suggested representation:** raw UBYTE; describe as a weighted-update selection/depth operand. Do not automatically expose as a production tuning control.

### 2.4 `0x88CE` — per-channel injector judgement threshold operand

**Disposition: NEW TARGET-VERIFIED SCALAR; role established at the gate, input producer and physical unit unresolved.**

Target byte: `0x08`. `sub_4A912` reads it at `0x4A922`, zero-extends it, and shifts left seven places, giving a comparison threshold of `0x0400`. At `0x4A942`, this threshold is compared against the signed channel-selected word `U16[FFFF119C + 2*ch]`; the path then participates in per-channel fire/skip state updates in `FFFF100E`.

The associated WO90258 dependency matrix records the exact ROM read, scale operation, comparison operand, channel indexing and unresolved producer. V22 does not contain `0x88CE`.

A donor A2L alignment row suggests the name `mLASNIA` / “Interrupt injection judgement delta-TP”, but this is not target proof of milliseconds or of the donor symbol's full semantics. Keep the target description literal: **per-channel injector judgement threshold operand (raw UBYTE; multiplied by 128 in code)**.

### 2.5 `0x8307` and `0x830B` — AFM-labelled scalar operands with unresolved sink context

**Disposition: NEW PROVISIONAL RAW SCALAR CANDIDATES.**

Target values:
- `0x8307 = 0xB3` (179)
- `0x830B = 0x2D` (45)

The WO90355 edge records show `sub_36E02` reading the filtered internal value `FFFF1810`, comparing it with `FFFF1820`, and using a byte from the `0x8304` parameter block (including offset +7 = `0x830B`). WO65493 records `0x8307` as the corresponding gain operand in the same calculation family. The scalar-alignment TSV proposes `mAFMRCGL` for `0x8307` and `mAFMTC` for `0x830B`; those are useful vocabulary leads, not sufficient to adopt A2L scaling/units.

The sink interpretation is not closed: `FFFF1820` has no RAM writer in the pinned listing and also appears as a code-call target in a reset/programming path; `FFFF1838` has no producer in that listing. Therefore do not claim that these two operands have a fully established operational AFM effect or import the donor scaling. Keep their target bytes and candidate symbol correspondence, with raw scaling and explicit unresolved downstream context.

### 2.6 `0x8578` and `0x8E64` — injector-compensation formula operands

**Disposition: ROM ALGORITHM OPERANDS; retain raw and do not assume tuner exposure.**

Target values:
- `0x8578 = 0x5C` (92)
- `0x8E64 = 0x4B` (75)

In the existing `sub_50088` path, these values participate in the battery-dependent compensation term:

```
((0xAF - U8[FFFF852A]) * 92) / 75 + 75
```

The result contributes to the per-channel injector timer-building path through `FFFF1D6E` and `sub_4A784`. WO90356's edge file and the earlier WO90252 target-source report contain this path. Both bytes are absent from V22.

These are real target ROM operands but may be implementation constants rather than intended calibration knobs. Keep them in the candidate/operand ledger for generator recognition and review; do not turn them into recommended tuning scalars without further evidence of calibration intent.

## 3. Important corrections and existing-object findings

### 3.1 Correct the WO90356 `sub_5425C` destination misattribution

The WO90356 edge row at `0x54326–0x5433C` labels a store as `FFFF119C+2*ch`. Its own base calculation resolves to `FFFF1054 + 0x574 = FFFF15C8`, not `FFFF119C`.

The later and more specific WO90233 V8 explicitly supersedes the earlier attribution: `sub_5425C` writes `FFFF1D66+2*ch` and `FFFF15C8+2*ch`; it does **not** write `FFFF119C+2*ch`. The producer of `FFFF119C+2*ch` remains unresolved; confirmed readers include `sub_4A784`, `sub_4A912` and `sub_4B498`.

This matters for `0x88CE`: it compares against `FFFF119C`, and we cannot currently claim that it is comparing the output of `sub_5425C` or use that false link to assign fuel-quantity units.

### 3.2 `0x0FEE0` is already defined; keep geometry and physical semantics distinct

The V22 XML correctly uses 64×1 UWORD BE at `0x0FEE0` (128 bytes, `0x0FEE0–0x0FF5F`). Current Findings FND-000021 / REC-000024 / REC-000039 supersede older 32-point descriptions. The MAF trace establishes a target lookup path from ADC selector 0x04 through `FFFF17B6`, `FFFF848E), query `FFFF184C << 4`, and `0x0FEE0`, yielding `FFFF84A6` and `FFFF1840`. This contribution is then filtered into `FFFF1810`.

However, WO65313/WO65493 show that this is an internal level/target-shaping contribution; it is not proven to be a physical MAF voltage-to-flow transfer. The PID 0x10 serializer separately reads `FFFF84A8` and multiplies by `0x8438 = 0x5C`. That output conversion does not prove the physical identity or units of the ADC4 source. Keep the raw curve and do not relabel it as a sensor flow map.

### 3.3 `0x10A84` is already present; `0x10AA4` is its missing sibling

V22 contains `0x10A84` as raw 16×1 UWORD, with a 16-point 0..0xF000 static grid. The lower-range sibling `0x10AA4` is independently read by the same helper and is absent from V22. `0x10AC4` exists as a distinct 16×1 constant surface whose bytes are all `0xFD50`; it must not be mistaken for the missing `0x10AA4` object.

### 3.4 Ignition maps are reader/scheduler-confirmed; spark-degree scaling is not

The WO90357 path selects `0x09B2E`, `0x09C2E` or `0x09DAE`, reads them through `sub_22CB8`, stages the result and continues through ignition correction/timing scheduling. Their 16×16 UBYTE geometry and shared axes are established. Current Findings FND-000031/FND-000032/REC-000034 define the exact reader contract and the bit-7 rule:
- the row query is UWORD `FFFF85B2` against 4× the stored `0x0E4BC` breakpoints;
- the column query is UBYTE `FFFF849A` or constant `0xFF` against raw `0x0E4AC` breakpoints;
- bit 7 is carried from the sampled P00 corner, not interpolated as a numeric component.

The current V22 entries use a provisional `x-64` spark-degree presentation. The reader findings do not prove that the map cell payload is direct spark advance in degrees; the functional path establishes participation in ignition scheduling, not a physical map-value unit. The V23 reconciliation should preserve raw UBYTE values/bit-7 treatment and the known axes, while marking map data-value semantics unresolved. Do not present the current `x-64` degree display as proven target scaling.

### 3.5 Existing operand values independently read from the target

The hash-verified target ROM contains:
- `0x8307=B3`, `0x830B=2D`, `0x87C6=1A`, `0x8811=04`, `0x88CE=08`;
- `0x8578=5C`, `0x8E64=4B`, `0x8B60=01`, `0x96A0=0000`, `0x8438=5C`;
- `0x93DA–0x93E1` = `36 14 2B 8E 0F 7A 1D 46`, i.e. UWORD BE `[13844, 11150, 3962, 7494]`.

`0x8438` and the `0x93DA` coefficient block are already represented in the current calibration material; they are not new placements. The target `0x93DA` values should be used instead of any stale prose claiming they are four 100-valued coefficients.

## 4. Explicit exclusions from new calibration definitions

- `0x8B60=0x01`: a build/path flag used by the `sub_3709C` branch, not a map or axis.
- `0x96A0=0x0000`: a zero-valued subtraction operand in the PID 0x10 computed-output path; retain as code-path evidence, not a tunable calibration.
- `0x8CD3=0x80`: a bit gate in the ignition-path family; it is a selector/condition, not an axis.
- `0x8F09/0x8F0A`: used in the ignition reader path as structural bounds/gates, not proof of an additional table axis placement.
- `0x0E5B` is used as an immediate divisor constant (`3675`) in the PID 0x44 calculation; it is not a ROM object at address `0x0E5B`.
- `0x8438` (92) is already a V22 root for the PID 0x10 response conversion.
- `0x93DA` is already represented as a four-word coefficient object.

## 5. Recommended V23 action list

1. Add a raw target-backed 16×1 UWORD root at `0x10AA4`, with the same static grid as `0x10A84`; retain its independent target payload and its two consumer paths.
2. Add or queue review of raw target scalars `0x87C6`, `0x8811` and `0x88CE`, preserving their exact descriptions and not over-promoting tunability.
3. Keep `0x8307`/`0x830B` and `0x8578`/`0x8E64` in the raw/provisional operand ledger; do not import A2L units or claim production tunability.
4. Correct the injector trace crosswalk so `sub_5425C` writes `FFFF15C8`, not `FFFF119C`; leave the `FFFF119C` producer open.
5. Correct ignition map descriptions/scalings so the data are not presented as target-proven spark degrees; preserve target reader/axis findings and bit-7 corner semantics.
6. Keep `0x0FEE0` as the verified 64-point raw object with an internal level/target-shaping annotation; do not call it a physical MAF transfer.
7. Fix the existing V23 integration path so a consumer-confirmed target object missing from the V22 inventory (here `0x10AA4`) is emitted as a new candidate rather than silently omitted.
8. Complete all repository-side EL19A work even if the EL91A expected-positive package remains unavailable; that missing package blocks benchmark precision/recall claims, not these target-side definitions.

## 6. Stop boundary

This bounded backslice identifies the missing `0x10AA4` placement and additional ROM-backed scalar/operand candidates, and corrects one material trace-edge attribution. It does not close:
- the physical source/unit for ADC4 / `FFFF848E` / `0x0FEE0`;
- the producer of `FFFF119C+2*ch`;
- the operational significance of the `0x8307`/`0x830B` operands while `FFFF1820` remains unproduced;
- physical units or tunability for `0x88CE`, `0x8578) and `0x8E64`;
- the physical data-value interpretation of ignition maps `0x09B2E/0x09C2E/0x09DAE`.

These are boundaries for the definition, not reasons to withhold structurally proven raw objects. All are recorded as attribute-level uncertainty rather than global object rejection.
