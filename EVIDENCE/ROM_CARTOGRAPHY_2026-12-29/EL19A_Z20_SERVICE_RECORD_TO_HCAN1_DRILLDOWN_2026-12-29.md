# EL19A Z20 service-record to HCAN1 drill-down

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded outbound transport trace  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z20 `0x0AFE5A–0x0B437E`.

## 1. Result

Z20’s strongest closed pathway is the service-record loop in `sub_AFE5A` through the HCAN1 transmit-priority registers:

```text
30 service records at FFFF9A66
    → sub_AFE5A record walk / selection
    → HCAN1_TXPR1_W = FFFFD820
    → HCAN1_TXPR0_W = FFFFD822
    → HCAN1 transmit request/priority hardware
```

This proves outbound controller-request mechanics and a 30-record service population. It does not identify CAN IDs, payload meaning, peer ECU, or the physical service represented by any record.

## 2. Service-record layer

`sub_AFE5A` walks the 30-record region rooted at `FFFF9A66`. The record loop is the software source for outbound request selection, but the current bounded evidence does not close every record’s internal fields, stride semantics, or payload construction.

The register therefore distinguishes:

- record population and iteration: target-supported;
- record eligibility/priority: partially bounded;
- request payload fields: not fully reconstructed;
- CAN identifier semantics: unresolved;
- external peer identity: unresolved.

## 3. Controller-facing endpoint

At the bounded transmit path:

- `0xB0020` loads `HCAN1_TXPR1_W` at `FFFFD820`;
- `0xB0024` writes the selected word;
- `0xB0028` writes `HCAN1_TXPR0_W` at `FFFFD822`.

These are controller transmit-priority/request writes. They are the correct Z20 endpoint for the current pass. A priority-register write is not itself a proof of message ID, payload, or successful transmission.

## 4. Priority versus payload

The current map keeps three layers separate:

```text
service-record selection
    → priority/request mask
    → HCAN1 controller request
```

The priority/request mask should not be mistaken for a complete CAN frame. Payload staging, identifier configuration, and mailbox data may occur in other regions or through startup/controller configuration. Those edges require independent joins.

## 5. Z20 → Z21 boundary

Z21 contains the HCAN1 receive/parser side, including `INT_HCAN1_RM1`, `sub_B437E`, and `sub_B5392`. The Z20 outbound request path should connect to Z21 only through directly proven shared controller/mailbox state. The existence of adjacent HCAN1 transmit and receive handlers does not prove a request/response pairing for any particular service record.

## 6. Completion and open edges

Still open:

- complete field layout and stride of the 30 records at `FFFF9A66`;
- exact eligibility and priority calculation for each record;
- where CAN identifiers and payload bytes are configured;
- TX acknowledgment/completion path after `HCAN1_TXPR0/1` writes;
- record-to-message and message-to-peer semantics;
- any direct Z20/Z21 request-response correlation.

## 7. Next discriminator

The next bounded Z20 exercise should trace one record at a time from `FFFF9A66` through the priority calculation and identify the first request-data or mailbox field beyond `TXPR0/1`. It should then follow the corresponding acknowledgment state, without assigning an external protocol label.

## 8. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.
