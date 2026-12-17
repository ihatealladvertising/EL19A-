# EL19A Blue-sky — Top-five bounded investigation brief

**Date:** 2026-12-16  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N / SH7058 / big-endian / 1 MiB / SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Source:** EL19A research XML and exact/shape/axis hypothesis sidecars from the MR18/MR20/M4R cohort.  
**Purpose:** Select five high-information candidates while avoiding duplication of already-active EL19A work.

## Ranked shortlist

| Rank | Work order | Target | Leading donor hypothesis | Why this is high payoff |
|---:|---|---|---|---|
| 1 | WO90330 | 0x0E934 | V4Y713 SH7058 mTHPAMB exact payload+geometry; M4R air-load integral correction and preventive-knock alternatives | Strong target-side query/axis trace plus an exact same-architecture donor anchor and two meaningful, competing M4R hypotheses. |
| 2 | WO90331 | 0x0F38E / 0x0F092 | M4R IAT/coolant linearization at 0x0F38E; air-load correction at 0x0F092 | Very high shape correlations, but target query is a computed difference rather than a proven sensor-voltage input. Good discriminator against false semantic transfer. |
| 3 | WO90332 | 0x100BE / 0x12A0E | M4R key-off throttle-closure temporization; competing map/ISC limiter descriptions | Same U16 payload reused in two different target call/consumer paths. Strong M4R match; determine whether it maps to either, both, or neither target use. |
| 4 | WO90333 | 0x0DE6E / 0x0E2ED | M4R engine-air-load integral correction; competing SH7058 mPIADVAT/mADVPIAT family | High M4R correlation and seven-family target payload conservation, but target uses a reciprocal data/axis pair with signed state-delta queries. |
| 5 | WO90334 | 0x0EB40 | M4R intake/coolant sensor linearization | Lower shape correlations, but a concrete unresolved target query/consumer boundary and historical deferred export status make this a useful new target trace. |

## Dispatch

All five WOs are OPEN, P1, independent and have no hard dependencies. They can be assigned to five workers in parallel. Each order specifies whether to reuse existing target traces or perform a new bounded trace; none asks a worker to duplicate WO90228 or older broad inventories.

## Active-work overlap exclusions

Not reissued:
- 0x0F072 / 0x0F082, 0x0F38E target trace, 0x0E904 / 0x0E914 and associated limiter/threshold work already in WO90228.
- Fuel/transient work already in WO90273 / WO90232.
- Spark/dwell work already in WO90274.
- 0x10ECA / 0x12B5E already traced under WO90208 / WO90215.
- 0x0EA3C already covered within the EM43A/M4R first-pass programme (WO90293).
- 0x0DE6E / 0x0E2ED target mechanics already documented under WO70026, WO90150 and WO90228; WO90333 is donor-semantic adjudication only.

## Shared safeguard

M4R/EMS3110 is admitted as engine-family reference evidence, not SH7058 code or hardware evidence. Keep all M4R-derived claims source-pinned, donor-only and provisional. Similarity ranks candidates; A2L axis/input/function relationships adjudicate them. No XML/table label/scaling/axis promotion is authorized by these WOs.
