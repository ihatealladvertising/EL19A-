# EL19A 0x0E994 — RPM-indexed control-limit candidate (corrected)

**Target:** VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** PROVISIONAL LABEL — RPM-indexed control-limit/correction input. Retain raw UBYTE cells.

> **Correction:** The earlier “Injector Timer-1A Scheduling Interval Curve” interpretation in this record was incorrect and is withdrawn. The cited `0x4D02C` code is a diagnostic/status routine, not the injector Timer-1A service task. No target evidence in this trace connects `0x0E994` to Timer-1A, the injector Timer-8 compare bank, injector pulse duration, or ignition dwell.

## Proposed definition label

**[P] RPM-Indexed Control Limit / Correction Curve (0x0E994)**

- Storage: 8 × UBYTE, byte elements.
- Raw target bytes: `AA AA B4 BE BE BE C8 C8` = `[170, 170, 180, 190, 190, 190, 200, 200]`.
- Query: `U8[FFFF85A9]`, target-defined as engine speed at 25 RPM/count.
- Lookup helper: `sub_22DF8`; its fixed 8-point query grid is raw `0, 32, 64, 96, 128, 160, 192, 224`, equivalent to 0–5600 RPM in 800-RPM steps.
- Keep raw UBYTE Z values. Do not import donor scaling or assign milliseconds, crank degrees, injector pulsewidth, duty cycle or dwell units.

## Target reader and selector

At PC `0x4FEAE`, the selected branch loads `R4=0x0E994` through `off_4FF30`, then branches to `loc_4FED2`. The caller supplies `R5=U8[FFFF859C+0x0D]=U8[FFFF85A9]`; `0x4FED8` calls `sub_22DF8`.

The `0x0E994` branch is conditional:
- `U8[FFFF34C1+0x57].bit7` must be clear;
- the GBR-relative status byte at `+0x51` must have bit 5 set and bit 6 clear.

Other selector states choose a different source: `0x0E98C` or the byte at `0x87DC`. The alternative `0x0E98C` vector is eight copies of `0x8C`; this supports a distinct conditional branch rather than treating `0x0E994` as an unconditional RPM schedule.

## Result destination and downstream use

After lookup, the result is clamped to a maximum of `0xE0`, shifted left once, and stored as a UWORD at `FFFF1054+0x554 = FFFF15A8` (store at PC `0x4FEF2`).

The separate routine beginning at `loc_4AA7C` reads `U16[FFFF15A8]` at PC `0x4AAE6`. It combines that limit with:
- an engine-speed-derived term, selected from `U16[FFFF84F8]` or `U16[FFFF85B2]` according to `FFFF99F0.bit6`;
- the minimum of four words at `FFFF1D24, FFFF1D26, FFFF1D28, FFFF1D2A`;
- the additional bound at `FFFF1D60`.

The result is clamped, compared against twice the derived value, and passed through `sub_21AC0` and `sub_21D18`. The routine writes derived bytes to `FFFF1D15` and `FFFF1D3A` (GBR=`FFFF1D12`, offsets `+3` and `+0x28`).

This proves the curve is an RPM-indexed input to a conditional bounded-control calculation. It does not yet identify the higher-level feature or prove that the output controls injection, spark, throttle, a physical timer, or a particular actuator.

## Donor-map and release boundaries

- The M4R dwell family (`ip_td`, `ip_td_fac`, `ip_td_fac_max/min`, `ip_td_st_fac`, `ip_td_temp_fac`, `ip_td_mpl`) has not been matched to this target object.
- The VQ40/SH7058 XDF's injector dead-time and minimum-pulsewidth entries are separate donor objects; they do not establish this curve's function.
- The current checked-in V23 XML/XDF snapshot has no `0x0E994` entry. This evidence update does not rewrite that older snapshot.

## Next bounded discriminator

Trace the writers/readers and branch role of the five bound words `FFFF1D24..FFFF1D2A` and `FFFF1D60`, then enumerate downstream readers of `FFFF1D15` and `FFFF1D3A`. That is the shortest remaining route to identifying the control feature. Do not repeat the completed injector fuel calculation or infer a Timer-1A relationship from timer register names elsewhere in the ROM.

## Decision

**Keep the provisional label and move on from the Timer-1A hypothesis.** Confidence is high for the RPM query, selector, result destination and bounded downstream calculation; moderate for the descriptive “control limit/correction” role; low/unassigned for the higher-level feature and physical units.


## Additive follow-through — bound input at FFFF1D60

The downstream bound used by `loc_4AA7C` is not an isolated scalar. The global RAM xref identifies two writer paths to `U16[FFFF1D60]`:

- `sub_4F6DE`, store at PC `0x4FBAA`;
- `sub_4FBC2`, store at PC `0x4FCA2`.

These routines also populate the neighbouring `FFFF1D58/1D5A/1D5C/1D5E` words. In `sub_4FBC2`, the sequence uses four separate 16-point UBYTE lookups at ROM `0x0F33E`, `0x0F34E`, `0x0F35E`, and `0x0F36E`, all queried from `U8[FFFF84B8]` via `sub_22E10`; each lookup is combined with a shared UWORD at `FFFF1054+0x2FA` and fixed-point arithmetic before the state stores. The sibling `sub_4F6DE` also writes the same five-word group by a separate path, including an RPM-query lookup at `0x0E4CC`.

This makes the `0x0E994`-derived bound part of a wider multi-input, state-dependent calculation. It does not prove an injector or ignition output. The nearest unresolved discriminator remains the four-word min-array read at `FFFF1D24..FFFF1D2A` (its dynamic writer path is not represented in the current global xref) and the eventual readers of output bytes `FFFF1D15` / `FFFF1D3A`.
