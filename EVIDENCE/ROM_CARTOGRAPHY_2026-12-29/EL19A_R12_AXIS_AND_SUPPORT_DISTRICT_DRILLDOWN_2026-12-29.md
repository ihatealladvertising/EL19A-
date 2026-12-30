# EL19A R12 Axis and Support District Drill-Down

This pass refines the R12 axis/lookup district using the address/query-variable inventory and direct-index evidence. The district contains explicit axes, query-index vectors, rescaled sensor curves, operational lookup tables, and unresolved definition-only candidates.

## Confirmed support objects

| Address | Geometry | Observed query/role | Disposition |
|---|---|---|---|
| `0x0E4AC` | 16×1 UBYTE | ignition-family X axis | verified explicit axis |
| `0x0E4BC` | 16×1 UBYTE | ignition-family Y axis | verified explicit axis |
| `0x0FD9C` | 8×1 UWORD BE | direct-index X axis; raw values 80…800 | verified explicit axis; units unresolved |
| `0x0E904` | 16×1 UBYTE | query combines `FFFF859C+0x0D` and `FFFF8494` | operational lookup candidate |
| `0x0E914` | 16×1 UBYTE | same query family, clamped to `FFFF2150+0x80E` | operational lookup candidate |
| `0x0E934` | 16×1 UBYTE | query from `FFFFA324+0x14` | unresolved operational lookup |
| `0x0E9AC` | 16×1 UBYTE | query from `FFFF84B7` / caller byte | unresolved query-index curve |
| `0x0E4D4` | 4×1 UBYTE | scaled/clamped `FFFF9860` input | short operational curve |
| `0x0E4E4`, `0x0E4EC` | 8×1 UBYTE | rescaled ECT-family query | derived/rescaled sensor curves |
| `0x0F406` | 32×1 UBYTE | ADC-filter query family | operational ADC lookup candidate |
| `0x0F4BE` | 4×1 UBYTE | startup/thermal state query | operational state curve |
| `0x10FEA` | 8×1 UWORD BE | rescaled NTC-derived query family | derived curve; physical label remains bounded |
| `0x0FEE0` | 32×1 UWORD BE | `FFFF184C` transfer curve | cross-zone conditioning curve |

## Neighborhoods

### R12-S1 — ignition axis support

`0x0E4AC` and `0x0E4BC` are the cleanest axis pair in the district. They are consumed by the three Z08 ignition surfaces and should remain separate axis objects rather than being duplicated into independent calibration payloads.

### R12-S2 — query-index and operational curves

The `0x0E900–0x0EB00` interval contains short UBYTE curves whose queries are runtime state bytes, scaled sensor values, or derived indices. These are not automatically tuneable maps. Their most useful classification is by query variable and downstream consumer.

### R12-S3 — rescaled sensor curves

Objects such as `0x0E4E4`, `0x0E4EC`, `0x0EDF0`, `0x0EFFC`, and `0x10FEA` are used in rescaled NTC-derived paths. They may be calibration-facing, but the physical sensor identity must remain bounded where the query-variable inventory marks it derived or unresolved.

### R12-S4 — ADC and state lookup district

`0x0F406` is a 32-point UBYTE ADC-filter lookup family with multiple possible RAM query sources. `0x0F4BE` is a short state-dependent curve. These are operational support objects until a single producer/consumer contract is closed.

### R12-S5 — direct-index support

`0x0FD9C` is the verified X axis for the four 8×8 direct-index surfaces. Additional objects around `0x0F6F2`, `0x0FCBC`, and `0x0FCDC` are definition-only or axis candidates in the current inventory and must not be promoted without target reader evidence.

### R12-S6 — cross-zone transfer support

`0x0FEE0` is a 32-entry UWORD transfer curve used in the Z05→Z06 conditioning path through `FFFF184C`. It is an important calibration-facing candidate, but its physical meaning should remain “transfer/conditioning curve” until the full source and consumer domain is closed.

## Census result

R12’s axis district is mixed but no longer undifferentiated. It contains at least five object classes: explicit calibration axes, query-index curves, derived sensor rescaling curves, ADC/state lookup curves, and cross-zone transfer curves. Definition-only axis candidates remain quarantined.

## Next discriminator

The highest-payoff follow-up is to close the direct-index caller-supplied Y axis and then trace `0x0F406` and `0x0FEE0` to their complete writer/consumer chains. Those traces will decide which support objects belong in the calibration layer and which are runtime-only.
