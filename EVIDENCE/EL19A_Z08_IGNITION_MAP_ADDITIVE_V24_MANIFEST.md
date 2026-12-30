# EL19A Z08 ignition map additive overlay

The current target is `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, with the V24 preview XML/XDF as its derived editable form. `CALIBRATIONS/f501_ETC.xml` is an obsolete electronic-throttle-only definition and is not a valid target for these maps.

The three existing target-backed surfaces are retained and supplemented by `CALIBRATIONS/EL19A_Z08_ignition_maps_additive_v24_fragment.xml`:

| Surface | Address | Shape | Storage |
|---|---:|---:|---|
| Cold transition | `0x09B2E` | 16×16 | raw UBYTE |
| Warm A | `0x09C2E` | 16×16 | raw UBYTE |
| Warm B | `0x09DAE` | 16×16 | raw UBYTE |

Both axes are explicitly recorded as raw target UBYTE payloads at `0x0E4AC` and `0x0E4BC`. No signed, degree, load-percent, or RPM conversion is applied in this overlay. For each cell, bits 0–6 are the numeric payload and bit 7 is propagated separately as a status/selector flag. Map-family selection/blending remains state- and coolant-dependent through `loc_472DC`, `FFFF1D7D.bit7`, and ROM coolant thresholds `0x8F09/0x8F0A`.

This is additive: it does not delete or rewrite the existing curated entries, whose donor-facing labels and legacy scalings remain available for comparison.
