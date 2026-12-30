# EL19A whole-zone cartography — Z20

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / whole-zone architectural overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z20 `0x0AFE5A–0x0B437E`, end-exclusive  
**Boundary:** preserved.

## 1. Zone result

Z20 is the outbound service and HCAN1 request envelope between the periodic/service-record layer and the HCAN1 controller. Its working architecture is:

```text
Z20
├─ Z20-A  service-record dispatcher
├─ Z20-B  transmit-priority / arbitration selection
├─ Z20-C  HCAN1 request and mailbox staging
└─ Z20-D  completion/status handoff
```

The zone proves controller-request mechanics and priority selection. It does not yet prove an external peer, CAN identifier semantics, payload meaning, or service-record physical identity.

## 2. Cluster A — service-record dispatcher

The Z20 entry region contains a service-record dispatcher that selects or walks service records before constructing outbound controller requests. The correct mapping unit is the record-selection branch and its resulting mailbox/request state, not an assumed diagnostic or network protocol label.

For each record path, the deep register should capture selector or iteration source, record base and stride, status/eligibility gates, request fields populated, first HCAN1 controller-facing write, and completion or retry state.

## 3. Cluster B — transmit priority and arbitration

Z20 contains HCAN1 transmit-priority/request mechanics. These paths establish that the firmware selects or stages outbound requests according to priority/state conditions. Priority is a software scheduling property; it does not by itself identify the CAN message, peer ECU, or diagnostic service.

Service record identity, priority class, CAN identifier semantics, and payload meaning must remain separate until target evidence joins them.

## 4. Cluster C — HCAN1 request/mailbox staging

The HCAN1-facing cluster stages controller requests and associated mailbox/request state. It forms the Z20 → Z21 transport boundary, but the Z21 receive/parser side remains a separate zone and should not be merged into Z20 merely because both access HCAN1 resources.

The first verified controller-register write is the appropriate endpoint for a Z20 outbound pathway. Any later CAN frame interpretation belongs to a separate protocol analysis.

## 5. Cluster D — completion and status handoff

Completion, busy, retry, or acknowledgement state should be tracked separately from request payload. A controller-side completion flag proves transaction lifecycle mechanics, not successful communication with a named peer.

The Z20→Z21 boundary should be recorded only where a direct HCAN1 register/mailbox or shared-state edge is present.

## 6. Zone-level conclusions

- Z20 is an outbound request/service and HCAN1 transmit-priority zone.
- Service-record selection and HCAN1 controller mechanics are distinct layers.
- Priority selection does not prove CAN message identity.
- Z20→Z21 is a transport boundary, not a semantic protocol proof.
- External peer and payload meaning remain unresolved unless independently established.

## 7. Highest-value Z20 drill-down

The next focused pass should trace the service-record dispatcher into the first HCAN1 controller writes: enumerate selectors, bases, strides, and gates; record outbound mailbox/request fields; map priority branches separately from payload construction; identify completion/retry state; and hand off only proven mailbox/register edges to Z21.

## 8. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.
