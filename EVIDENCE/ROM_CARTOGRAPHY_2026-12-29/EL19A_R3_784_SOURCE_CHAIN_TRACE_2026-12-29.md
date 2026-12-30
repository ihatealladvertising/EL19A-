# EL19A `r3+0x784` source-chain trace

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded producer-consumer trace  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N

## 1. Result

The immediate Z14 → Z13 handoff is confirmed, and the first consequential Z13 uses can be bounded. The source object behind the caller-provided `r3+0x784` is not yet uniquely identified; the trace therefore stops at the `sub_644B2` caller setup boundary.

```text
Z14 sub_644B2
    U16[r3 + 0x784] → U16[FFFF8E22]

Z13 sub_5FA70
    U16[FFFF8E22] → U16[FFFF2150 + 0x784]
    → state-dependent comparisons / arithmetic
    → separate curve readers and state writes
```

This is a shared state-record edge, not proof of a VVT/VTC, purge, sensor, or actuator identity.

## 2. Evidence chain

| Edge | Address / routine | Established operation | Grade |
|---|---|---|---|
| R3-784-01 | Z14 `sub_644B2` | Writes U16 `FFFF8E22` from the word at caller-provided `r3+0x784` | HIGH |
| R3-784-02 | Z13 `sub_5FA70` | Reads U16 `FFFF8E22` and stages it at `FFFF2150+0x784` | HIGH |
| R3-784-03 | Z13 `sub_5FA70` | Uses the copied state in bounded comparisons and subsequent state/lookup logic | MEDIUM_HIGH |
| R3-784-04 | Z13 `sub_5FA70` | Calls curve readers including `sub_22EFC` for `0x0E520` and `0x0EEDE` in separate branches | HIGH mechanics / LOW semantics |
| R3-784-05 | Z13 `sub_5FA70` | Curve results are staged into nearby runtime state, including `FFFF2150+0x798` / `FFFF9026` for the separately documented `0x0E04A` path | MEDIUM |

## 3. Important separation

The `FFFF8E22` state word must not be merged with the nearby curve paths merely because they occur in `sub_5FA70`. The repository evidence separately records:

- `0x0E520` called through `sub_22EFC` at `0x6137A`;
- `0x0EEDE` called through `sub_22EFC` at `0x626A2`;
- a separate `0x0E04A` / `sub_22EFC` path whose result is staged at `FFFF2150+0x798` and `FFFF9026`.

Those are calibration-linked readers, but they are not yet proven to consume the `FFFF8E22` word. The `FFFF8E22` handoff remains a state-record edge until an explicit data dependency is found.

## 4. Stop boundary

The next missing structural fact is the setup of `r3` at the caller of `sub_644B2`:

```text
caller of sub_644B2
    → r3 base assignment
    → source object at r3+0x784
    → sub_644B2 write to FFFF8E22
```

The current evidence does not justify substituting a named RAM object for `r3+0x784`, nor treating the value as a physical sensor quantity. A direct `.data.l` pointer search would also be insufficient if `r3` is a structure base or inherited register value.

## 5. Next bounded discriminator

Inspect the immediate caller setup around the `sub_644B2` call and record:

1. the instruction that defines `r3`;
2. whether `r3` is a fixed RAM base, a copied structure pointer, or a caller argument;
3. the first writer of the word at `r3+0x784`;
4. whether the source word is refreshed before each `sub_644B2` call;
5. the first consumer after `FFFF2150+0x784` that changes the path’s role.

## 6. Non-changes

No ROM bytes, listing, calibration XML/XDF, axis/scaling, zone boundary, or work-order lifecycle was changed. No physical semantic label was promoted.
