# EL19A Z08 Ignition Contract Closure

The Z08 ignition family is now represented as a query/selection/interpolation/endpoint chain rather than as three unqualified 16×16 tables.

## Confirmed map family

| Object | Geometry | Shared axes | Role currently supported |
|---|---|---|---|
| `0x09B2E` | 16×16 UBYTE | `0x0E4AC` / `0x0E4BC` | cold-transition surface |
| `0x09C2E` | 16×16 UBYTE | `0x0E4AC` / `0x0E4BC` | warm-family surface selected by state |
| `0x09DAE` | 16×16 UBYTE | `0x0E4AC` / `0x0E4BC` | alternate warm-family surface |

The three objects share the four-corner reader at `0x23254`. Each cell contributes the low seven bits to the interpolated numeric result; bit 7 is carried separately as a status/flag path.

## Query and selection contract

```text
runtime load/speed-domain states
    → transformed query values
    → axes 0x0E4AC and 0x0E4BC
    → loc_472DC map selection and coolant transition
    → 0x23254 four-corner interpolation
    → low-7-bit numeric result + separate bit-7 state
    → FFFF1324/FFFF1325
```

The warm selection uses `FFFF1D7D.bit7`; coolant thresholds at `0x8F09/0x8F0A` participate in the cold/warm transition. The target supports a map-family selection/blend mechanism, but not donor-derived names such as “high-octane” or “low-octane.”

## Endpoint contract

The sampled map value is not final spark advance. The bounded downstream path is:

`FFFF1324/1325 → FFFF1D13 → FFFF14BC/FFFF1D4C state selection → FFFF1CE2 alias/block copy → FFFF1088 bounded correction → FFFF1992 composition → FFFF85CB / Timer11 scheduling`

The conditional `0x0A0F2` lookup bounds the `FFFF1088` component. It should not be represented as a universal maximum for total ignition advance.

## Calibration representation

At the current evidence level, the safest representation is:

- raw UBYTE payloads at the three map objects;
- shared 16-point vectors at `0x0E4AC` and `0x0E4BC` in target storage order;
- no unconditional signed or degree conversion;
- separate documentation of the bit-7 status behavior;
- map-family selection described as state/coolant dependent;
- final spark units left open until the Timer11 conversion is closed.

## Remaining high-value discriminator

The remaining Z08 work is endpoint arithmetic, not map discovery: recover the exact query-index transforms and clamps, confirm editor-facing orientation against stored vector order, and close the `FFFF1992 → FFFF85CB → Timer11` timebase/scaling contract.
