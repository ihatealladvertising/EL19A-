# EL19A `r3+0x784` source-chain follow-up

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded consumer closure  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N

## 1. New result

The upstream source object is still unresolved, but the first consequential consumer of `FFFF8E22` is now bounded. In `sub_5FA70`, the value is used to form the query for the `0x0EEDE` eight-point curve through `sub_22EFC` at `0x626A2`.

```text
r3+0x784
    → U16[FFFF8E22]                  (sub_644B2, 0x6442A–0x64434)
    → query transform: U16 >> 2 >> 2 >> 2 >> 1, low-byte use
    → sub_22EFC(0x0EEDE)             (call at 0x626A2)
    → result comparisons at 0x626B8 / 0x626DE
    → state writes at FFFF28E8 and GBR+0x1D2
```

This is a real data dependency. It narrows the logical role of the word to a query/input for a state-dependent curve branch, but it does not establish the curve’s physical identity or units.

## 2. Updated pathway register

| Edge | Location | Operation | Result |
|---|---|---|---|
| R3-784-01 | `sub_644B2` | `U16[r3+0x784] → U16[FFFF8E22]` | Wider record copy; source base unresolved |
| R3-784-02 | `sub_5FA70` | `U16[FFFF8E22] → U16[FFFF2150+0x784]` | Shared state staging |
| R3-784-03 | `sub_5FA70 @ 0x62652–0x626A2` | `FFFF8E22` is shifted right by 2, 2, 2, and 1, then reduced to a byte query | Query into `0x0EEDE` |
| R3-784-04 | `sub_22EFC @ 0x626A2` | Eight-point UBYTE curve lookup using axis `0x0E04A` | Return compared against GBR+`0x1AE` and `FFFF1234`-derived state |
| R3-784-05 | `0x626B0`, `0x626D0` | Lookup branch writes/stages result | `FFFF28E8`, GBR+`0x1D2` |

## 3. Fresh versus retained state

Existing trace evidence also shows that diagnostic/state-refresh eligibility can cause retained `FFFF8E22` to be used instead of a fresh `FFFF8F2E` value at the `0x62554–0x62568` branch. This means the word has a freshness/eligibility dimension in addition to its numeric query use.

That branch must remain separate from the physical meaning of the value. “Retained” proves state lifecycle behavior; it does not prove that the word is a sensor reading, a cam angle, purge density, or another named quantity.

## 4. What remains open

- The caller setup that defines `r3` before `sub_644B2`.
- The first writer of the source word at `r3+0x784`.
- Whether the source record is refreshed by `sub_644B2` on every eligible pass or copied conditionally.
- The physical domain and units of the `0x0EEDE` curve/query.
- Whether the `FFFF28E8` / GBR+`0x1D2` results feed a later control endpoint or only qualification/state logic.

The nearby `0x0E520` and `0x0E04A` readers remain separate; no convergence with `FFFF8E22` is asserted for those paths.

## 5. Next discriminator

The next bounded trace should inspect the caller immediately before `sub_644B2` and identify the definition of `r3`. If `r3` is a structure base, trace only field `+0x784` and its writer. If it is a copied pointer or argument, record the pointer handoff and stop at the first unresolved indirect producer.

## 6. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes, scalings, zone boundaries, or work-order lifecycle was changed. No physical semantic label was promoted.
