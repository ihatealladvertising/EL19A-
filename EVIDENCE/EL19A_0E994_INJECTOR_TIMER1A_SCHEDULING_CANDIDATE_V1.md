# EL19A 0x0E994 — Injector Timer-1A Scheduling Candidate

**Target:** VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** PROVISIONAL LABEL — promote as an injector Timer-1A scheduling/service-interval curve; raw cells only.

## Proposed definition label

**Injector Timer-1A Scheduling Interval Curve (0x0E994)**

- Storage: 8 × UBYTE, big-endian byte order (byte elements).
- Raw target bytes: `AA AA B4 BE BE BE C8 C8`.
- Presentation: 8-point curve with static index 0..7; physical axis and engineering units unresolved.
- Do not scale as milliseconds, crank angle, injector pulsewidth, duty cycle, or dwell time.

## Target-side evidence

The eight-byte object at ROM `0x0E994` feeds runtime `FFFF15A8`, then `loc_4AA7C`, which updates `FFFF1D15` / `FFFF1D3A`. Shadow copies are maintained at `FFFF1CAB` / `FFFF1CD0`. The scheduled task at `0x4D02C` conditionally schedules Timer-1A through `sub_28400`, using `ATUII_GR1A_W` at `FFFFF444` relative to `TCNT1A` at `FFFFF440`, and reaches `sub_28794`.

`sub_28794` writes the four-channel compare bank `DCNT8A–D` at `FFFFF640–FFFFF646`. The normal fuel-delivery path independently converges on this same four-channel output bank. The target therefore supports an injector-scheduler association for this interval curve.

## Donor-map cross-check and limits

- The M4R dwell family (`ip_td_fac_max/min`, `ip_td_fac`, `ip_td_st_fac`, `ip_td_temp_fac`, `ip_td`, `ip_td_mpl`) has not been matched to this target object; do not call this dwell.
- The VQ40/SH7058 XDF has separate injector dead-time and minimum-pulsewidth objects (donor addresses `0x8538`, `0x8D0C`, `0x95DE`). These are useful category references only; they do not establish the meaning or scaling of EL19A `0x0E994`.
- The current checked-in V23 XML snapshot and M4R/XDF crosswalk do not yet contain an entry for `0x0E994`. This note records the candidate and proposed label without rewriting that older 431-root snapshot.

## Remaining unknowns

Exact timer tick duration, conversion to time units, index-axis meaning, whether the curve schedules event spacing or another service interval, and physical channel-to-cylinder wiring remain unresolved. This is not a direct injector on-time or duty-cycle calibration.

## Decision

**Keep the provisional label and move on.** Confidence is high for injector Timer-1A scheduler association, moderate for the narrower “scheduling interval curve” interpretation, and low/unassigned for physical units. Preserve raw UBYTE cells.
