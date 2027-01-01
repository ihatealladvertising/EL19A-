# EL19A 7,000 rpm high-side soft-limit follow-up V1

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY — bounded target-side recheck; no ROM, calibration values, XML/XDF, patcher or ECU contents changed.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Question and result

The intended calibration design boundary is a **7,000 rpm soft throttle intervention**. This note asks whether the stock f501 target contains a target-proven high-side RPM comparison and a consequential throttle-control path at that expected value.

**Result: no such stock 7,000 rpm soft-throttle path has been identified.** The exact hard-cut path is proven, but it is a separate injector intervention at 6,550 rpm entry / 6,250 rpm recovery in the stock normal branch. The most plausible table candidates have been excluded for specific target-side reasons. The current evidence supports **UNRESOLVED / POSSIBLY ABSENT** for a separate stock high-side soft limiter, not a global proof of absence.

The 7,000 rpm value remains a design target supplied for the calibration plan; it is **not** a discovered stock ROM setpoint.

## 2. Current target facts

### 2.1 Hard injector cut — proven, separate path

The normal branch reads `U16[FFFF85B2]` (12.5 rpm/count) against:

- `0x095D6 = 0x020C = 524` → **6,550 rpm entry**;
- `0x095DE = 0x01F4 = 500` → **6,250 rpm recovery**.

The branch is in `sub_48024`, followed through the latched cut-request state, `FFFF1C70`, `FFFF100E`, and `sub_28794` to ATUII `DCNT8A..D` injector-firing suppression. The alternate words `0x095DC` / `0x095E4` are selected by `FFFF1D7C.bit5` but contain stock `0xFFFE` disabled sentinels. See [FND-000090](../FINDINGS/records/FND-000090.md).

This establishes the current stock hard cut; it does not establish a soft throttle threshold.

### 2.2 `0x102E6` — excluded as a soft limiter

The January 1 APP-to-commanded-throttle trace closes the stock reader chain: `sub_6758C` evaluates `0x102E6` at `0x6766E` into `FFFF2B8C`, where it participates in the stock torque-arbitration path through `loc_67388` / `sub_67C96`.

All eight stock UWORD entries are `0xFFFF`, yielding a maximum/no-cap-compatible value. This object is therefore **not** a 7,000 rpm RPM-indexed soft rev limiter. This corrects the earlier provisional title/interpretation without changing the XML.

### 2.3 `0x0F3D6` / `0x0F3DE` — TVO opening schedules, not the missing high-side cut

These are target-TVO upper-opening schedules. Their stored RPM axes end at 3,200 rpm. Their query `U8[FFFF85A9]` uses 25 rpm/count and saturates at 6,375 rpm; the top table value is consequently carried above the final knot. Their traced results enter internal flow/QH0 and event/monitor calculations, not a proven 7,000 rpm ETC cut command.

They remain relevant to upper-band throttle-opening headroom, but must not be relabelled or tuned as a soft rev limiter.

### 2.4 `0x0F0B2` — lower-side degraded-mode candidate, not a high-side limiter

The `0x0F0B2` path is indexed by vehicle-speed-related state and contributes on the below-threshold side of its comparison. Its provisional association is APS/TPS degraded-operation / software-limp-home logic. The donor symbol correlation does not change the target comparator polarity. It is not evidence of a normal high-side 7,000 rpm throttle intervention.

## 3. Corrected ETC / MAF interpretation

The January 1 APP-to-commanded-throttle trace establishes software command values including `FFFF33EC` and `FFFF33EA/FFFF33E2`, but does not join them to a physical motor, H-bridge, throttle-driver PWM/GPIO output or external-controller command.

The related `0x0FEE0` conditioning path must be kept separate from a rev-limit claim:

- `FFFF1810` is the current filtered value in the inspected path;
- `FFFF1820` is the previous filtered sample copied from `FFFF1810`;
- `sub_36E02` forms a lead/lag or derivative-style MAF compensation from those samples.

Thus `FFFF1820` is **not** established as actual TPS feedback, and `0x0FEE0` is not a proven RPM-indexed soft limiter. The ADC4-to-physical-MAF input bridge remains conditional/unproven.

## 4. Remaining boundary

The reviewed static route does not show a high-side RPM comparison reducing the software target or reaching a throttle actuator. The following remain bounded open edges rather than inferred limiter inputs:

- computed/indirect task dispatch and any unreviewed consumer that could combine RPM state with the software throttle-command path;
- upstream source and complete semantics of `U32[FFFF2EDC]`, `U8[FFFF2F51]` and `FFFF371E+0x164` in the reviewed ETC-conditioning context;
- any independent off-chip throttle supervisor/controller interface. The ROM-wide peripheral and HCAN1 checks have not identified a unique ETC command endpoint.

No global writer/consumer census or runtime vehicle measurement was performed in this follow-up. Absence of a direct RPM operand in the bounded `sub_36A80` calculation does not exclude an indirect dependency elsewhere.

## 5. Disposition and next discriminator

- Record the stock high-side 7,000 rpm soft limiter as **NOT LOCATED / UNRESOLVED / POSSIBLY ABSENT**.
- Retain the stock hard injector-cut identification separately at 6,550 / 6,250 rpm.
- Keep `0x102E6`, `0x0F3D6` / `0x0F3DE`, and `0x0F0B2` excluded from the soft-limiter identity for the reasons above.
- Do not assign a fabricated stock RPM value to a missing soft-limit table or change calibration bytes to make one appear.
- The next software-only discriminator is a narrowly scoped review of computed/indirect task dispatch and input provenance for a high-side RPM condition that affects `FFFF14C8`, `FFFF33EA` or the relevant throttle command state. Stop at the proven software boundary if no such bridge is found; an external-controller claim requires separate interface evidence.

## 6. Evidence reused

- [APP-to-commanded-throttle full software-chain trace](EL19A_APP_TO_COMMANDED_THROTTLE_FULL_CHAIN_TRACE_V1_2027-01-01.md) — closes `0x102E6` to torque arbitration, records the software throttle-command endpoints, and corrects `FFFF1820` to previous filtered MAF state.
- [7,000 rpm soft-limit and Sport axis coverage V1](EL19A_7000RPM_SOFT_LIMIT_AND_SPORT_AXIS_COVERAGE_V1_2026-12-31.md) — prior candidate adjudication and Sport axis coverage.
- [7,000 rpm ETC boundary and Sport re-grid design V2](EL19A_7000RPM_ETC_BOUNDARY_AND_REGRID_DESIGN_V2_2026-12-31.md) — TVO schedule consumers and software/physical output boundary.
- [QH0/ETC selector and output-state boundary](EL19A_ETC_QH0_SELECTOR_AND_OUTPUT_BOUNDARY_V1_2026-12-31.md) — corrected MAF derivative interpretation and physical actuator stop boundary.
- [WO90228](../CONTROL/WO90228.md) — hard-rev and residual RPM/VSL investigation; remains IN_PROGRESS.

**No ROM, calibration cell, scalar, XML/XDF, patcher, ECU state, vehicle hardware or live operating value changed. RECORD_ONLY.**
