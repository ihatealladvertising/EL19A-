# EL19A Z08 Timer11 Endpoint Trace

This pass closes the currently supported endpoint chain from the Z08 ignition map family to the Timer11-facing state, without assigning an unproven physical unit to the intermediate words.

## Endpoint chain

```text
selected ignition map result
    → FFFF1324 / FFFF1325
    → FFFF1D13 correction state
    → FFFF14BC / FFFF1D4C state selection
    → FFFF1CE2 alias/block-copy state
    → FFFF1088 bounded correction
    → FFFF1992 composed ignition state
    → FFFF85CB Timer11-facing state
    → Timer11 scheduling path
```

## Interpretation of the boundary

`FFFF1992` is best treated as a composed ignition state, not automatically as degrees or timer counts. `FFFF85CB` is the next verified scheduling-facing state, but the final conversion into Timer11 register coordinates and timebase remains a separate endpoint question.

The `0x0A0F2` lookup bounds the `FFFF1088` correction component. Its role is therefore local to one correction branch; it must not be represented as a global spark ceiling unless an independent writer/consumer trace proves that behavior.

## What this closes

- The ignition map family has a verified downstream consumer chain.
- The selected map result is shown to pass through state-dependent correction and composition before scheduling.
- The Timer11-facing state is separated from the map payload itself.
- Map values, correction values, composed state, and hardware timer coordinates are no longer conflated in the cartography.

## What remains open

The remaining discriminator is a narrow one: capture the arithmetic and register writes between `FFFF85CB` and Timer11, then identify any timebase constant, prescaler, compare-register conversion, and saturation behavior. Until that is closed, the calibration representation should preserve the target’s stored scale and avoid claiming degrees, microseconds, or timer ticks for `FFFF1992` or `FFFF85CB`.

## Calibration consequence

The three Z08 map objects can be represented as raw target UBYTE surfaces with their shared axes and selection logic. Any editor conversion for final spark units should remain provisional until the Timer11 endpoint conversion is directly established.
