# Theory-led confirmation spot-check — Z06 ADC query correction and state-derived adjustment

Date: 2026-12-27  
Target: Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
Scope: Z06 follow-through on the ADC4-derived `0x0FEE0` lookup query. Read-only target/disassembly reconciliation; no calibration edits.

## Result

Z06 is best described as an ADC-derived conversion/conditioning and filtering path with a strong, but still conditional, MAF relationship. The new discriminator is that the lookup query is not always the raw ADC code: after a one-time initialization, a state-derived correction is subtracted from the current ADC-derived sample.

This strengthens the interpretation of `0x0FEE0` as an ADC-indexed conditioning curve, but makes a direct voltage-axis import from donor A2L/XDF data less defensible. The physical input, correction purpose, ordinate units and any direct normal-fueling connection remain unresolved.

## ADC acquisition and raw numeric domain

- `sub_2AA64(4)` selects ADC0 channel 4 and reads `ADDR4` at `FFFFF808`.
- The caller applies three `SHLR2` operations (net right shift by six) and stages the result at `FFFF17B6`; the same acquisition is routed through `loc_37E18` to `FFFF848E`.
- The SH7058 ADC result format places the 10-bit conversion result in the upper ten bits of the 16-bit `ADDR` register. The caller's `>>6` therefore extracts the 10-bit ADC code (0–1023), rather than an arbitrary scaled engineering value.
- The shared sample is also used by the software P0102/P0103 diagnostic path. This supports an ADC input involved in the ECU's MAF-circuit diagnostics, but does not by itself prove the board-level connection from ECM terminal F11-45 to MCU AN4.

## Corrected query path

`sub_36D80` initializes and then adjusts `FFFF184C`:

1. On the first call, with `FFFF35C6.bit7` clear, it copies `FFFF848E` to `FFFF184C`, sets bit 7 and exits.
2. On subsequent calls, it derives a bounded correction from `FFFF2EDC` and the previous `FFFF184C`, then subtracts that correction from the current ADC sample.

The reconstructed arithmetic is:

```
C = U8(floor(floor(335 * FFFF2EDC / 65536)
             / min(previous_FFFF184C + 80, 65535)))

FFFF184C = U16(FFFF848E) - C
```

The division helper returns the low byte of the quotient, so the correction is bounded to 0–255 counts. The first-call bit is an initialization latch; it is not evidence of an RPM threshold or a demonstrated operating-mode selector.

The correction source `FFFF2EDC` is produced by `sub_36A80`. Its calculation depends on `FFFF2F51`, ROM thresholds around `0x82EA`, state at `FFFF35C6+1/+2`, and `FFFF371E+0x164`. The meanings and upstream producers of these inputs are not yet resolved. The inspected producer/query arithmetic contains no explicit RPM read or RPM comparison.

## Lookup geometry and donor-axis boundary

The Z05-tail caller at `0x369D0` calls `sub_22E98` with table `0x0FEE0` and query `FFFF184C << 4`. The 64-entry UWORD BE table has a monotonic payload and is indexed at effective query knots 0, 16, 32, …, 1008; the helper saturates at the last element for query values at or above `0x3F00`.

At nominal 5 V ADC reference, 16 counts correspond to 78.125 mV, close to the 0.08 V spacing in Nissan donor `mQTBL` definitions. With a 4.5–5.5 V reference range, the same step corresponds to approximately 70.3–85.9 mV. This is a structural match, not proof of the EL19A voltage axis:

- the actual ECU ADC reference/board arrangement is not established;
- `FFFF184C` is dynamically corrected after initialization and is not always the unmodified ADC code;
- donor A2L/XDF geometry does not prove target symbol identity, units or transfer function.

Do not import donor voltage or g/s scaling into the EL19A XML/XDF on this evidence.

## Updated disposition

| Item | Disposition |
|---|---|
| ADC0 channel 4 acquisition and 10-bit code extraction | Target-proven |
| `FFFF35C6.bit7` role | First-call initialization latch |
| Subsequent `FFFF184C` query | ADC-derived sample minus bounded state-derived correction |
| `0x0FEE0` | 64-entry UWORD lookup; ADC-derived, dynamically adjusted query |
| MAF relationship | Strong conditional hypothesis; software diagnostic association is present, physical pin continuity unverified |
| Voltage axis / ordinate units / direct g/s conversion | Unresolved; donor context only |
| RPM-triggered intervention | Not supported by inspected arithmetic |
| Normal-fueling connection | No proven edge to `FFFF8494` or `FFFF1024` |
| Throttle-motor / TPS-feedback controller | Not established |

## Next discriminator

Trace the upstream producers and qualification semantics of `FFFF2F51` and `FFFF371E+0x164`, then reconcile their timing/state inputs with `sub_36A80`. This is the highest-value next step for determining what the query correction compensates for and whether it is specific to airflow conditioning or a more general operating-state adjustment.

## Change boundary

RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration values, axes/scalings, scanner/tool source, zone boundaries or work-order lifecycle changed.
