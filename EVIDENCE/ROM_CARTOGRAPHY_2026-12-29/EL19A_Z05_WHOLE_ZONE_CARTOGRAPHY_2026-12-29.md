# EL19A whole-zone cartography — Z05

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / whole-zone architectural overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z05 `0x031DAA–0x036A26`, end-exclusive  
**Boundary:** preserved.

## 1. Zone result

Z05 is a diagnostic/status-record and response-assembly zone with a distinct transfer-curve bridge into Z06:

```text
Z05
├─ Z05-A  diagnostic/status record readers
├─ Z05-B  request response assembly
├─ Z05-C  selector-driven handler dispatch
└─ Z05-D  transfer-curve handoff into Z06
```

Z05 is not a normal engine-control calculation zone. Its status/response mechanics must remain separate from the Z05→Z06 transfer-curve path, which may feed airflow/throttle conditioning.

## 2. Cluster A — diagnostic/status record readers

Z05 reads and interprets diagnostic/status structures prepared by upstream request and state machinery. A record read proves diagnostic state access, not the source monitor’s physical identity or a complete DTC qualification path.

For each reader, the deep register should capture record base, slot/index source, fields read, status masks, response/state destination, and first downstream consumer.

## 3. Cluster B — request response assembly

Z05 assembles response data from selected status/diagnostic state. Response bytes should be tracked independently from the internal status records that feed them. A response builder is not necessarily the producer of the underlying fault or sensor state.

## 4. Cluster C — selector-driven dispatch

`sub_31DAA` begins at the Z05 boundary and is called from Z04 `sub_31B88` for selector 1. This provides a concrete Z04→Z05 request-side edge. Other selector values may route to adjacent handlers, but their semantics must remain selector-specific until the branch and response sink are traced.

## 5. Cluster D — transfer-curve bridge into Z06

The Z05 tail initiates the `0x0FEE0` transfer-curve lookup consumed by Z06. This is a distinct dataflow from the diagnostic response builders:

```text
Z05 tail
    → sub_369D0 / 0x0FEE0 transfer curve
    → FFFF84A6 / FFFF1840 conditioning state
    → sub_36A26 first-order lag
    → Z06 airflow/throttle feedback path
```

The transfer curve’s software role is target-supported as a conditioning bridge. Its physical domain and units remain object-specific and should not be inferred from donor names alone.

## 6. Zone-level conclusions

- Z05 is primarily diagnostic/status and response infrastructure.
- The Z04→Z05 selector-1 handoff is concrete.
- Diagnostic record reads and response construction must remain separate from monitor producers.
- `0x0FEE0` is a meaningful Z05→Z06 bridge and deserves focused follow-up.
- No DTC slot, sensor identity, or physical unit is promoted by the zone map alone.

## 7. Highest-value Z05 drill-down

The most valuable next pass is the `0x0FEE0` transfer-curve pathway: close its query, output, first-order lag, and Z06 consumer while preserving the separate diagnostic response paths. After that, enumerate selector-driven response handlers and their status-record fields.

## 8. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.
