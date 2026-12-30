# EL19A whole-zone cartography — Z21

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / whole-zone architectural overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z21 `0x0B437E–0x0B5818`, end-exclusive  
**Boundary:** preserved.

## 1. Zone result

Z21 is the HCAN1 receive and frame-processing envelope. Its working architecture is:

```text
Z21
├─ Z21-A  HCAN1 receive interrupt and mailbox polling
├─ Z21-B  frame-length/type validation
├─ Z21-C  payload staging and pointer-selected RAM destination
└─ Z21-D  status/acknowledgement and parser handoff
```

Z21 mechanics are high-confidence at the interrupt, mailbox, and byte-copy levels. CAN identifier semantics, external peer identity, and message meaning remain separate unresolved questions.

## 2. Cluster A — receive interrupt and mailbox service

`INT_HCAN1_RM1` at `0xB56F0` reads `HCAN1_IRR_W` at `FFFFD808` and `HCAN1_RXPR1_W` at `FFFFD840`. It services flagged mailbox data at:

- `FFFFDCC8` — mailbox 30;
- `FFFFDCA8` — mailbox 29;
- `FFFFDC68` — mailbox 27.

The handler copies eight-byte frame buffers through `sub_B57D8` and routes selected frames into `sub_B437E` and `sub_B5392`.

This proves receive/mailbox mechanics, not the identity of the sender or frame IDs.

## 3. Cluster B — frame validation and parser

`sub_B437E` checks the eight-byte length and branches on message-type nibbles. This is a frame-shape/type parser boundary. A message-type nibble is not automatically a CAN identifier, service ID, or peer identity.

The parser register should record each branch separately, including length gate, nibble test, destination, and first downstream consumer.

## 4. Cluster C — payload staging

`sub_B5392` validates an eight-byte message, uses the ROM field at `0x163A8`—the `+4` pointer from `off_163A4`—to obtain RAM destination `FFFF3DBC`, and copies seven message bytes into that buffer while updating `FFFF3DB2` and `FFFF3DAC` state.

The bounded path is:

```text
HCAN1 mailbox frame
    → sub_B57D8 frame copy
    → sub_B5392 validation
    → ROM[0x163A8] pointer
    → RAM FFFF3DBC destination
    → seven-byte payload copy
    → FFFF3DB2 / FFFF3DAC state updates
```

This is target-proven payload staging. The pointer-selected destination does not, by itself, identify the payload’s physical or protocol meaning.

## 5. Cluster D — status and acknowledgement

Z21 contains receive/parser status and acknowledgement state associated with the mailbox and frame-processing path. These state writes must remain separate from application-level interpretation. `INT_HCAN1_SLE1` reads `HCAN1_TXACK1_W` at `FFFFD830`, but TX acknowledgment belongs to the outbound lifecycle and should only be joined to Z20 where a direct state edge is proven.

## 6. Descriptor-table separation

The `0x163A4` pointer table and the `0x163A8` selected pointer used by `sub_B5392` are part of the bounded receive-staging path. They must not be merged with the separate `0x165F0` service-dispatch lookup until the parser index and downstream consumer prove convergence.

Likewise, the proposed full service-code-to-handler map remains unverified.

## 7. Zone-level conclusions

- Z21 is an HCAN1 receive/mailbox/parser/staging zone.
- Receive interrupt mechanics and mailbox addresses are high-confidence.
- Eight-byte frame validation and seven-byte payload staging are target-proven.
- `0x163A8 → FFFF3DBC` is a real pointer-selected staging edge.
- CAN ID, peer, service, and payload semantics remain unresolved.
- Z20 transmit and Z21 receive should not be paired by adjacency alone.

## 8. Highest-value Z21 drill-down

The next focused pass should trace the parser branch families:

1. enumerate mailbox-to-parser paths;
2. record all length/type gates in `sub_B437E` and `sub_B5392`;
3. map pointer/index production for `0x163A8` and `FFFF3DBC`;
4. follow the first consequential reader of staged payload bytes;
5. classify each branch as transport state, service dispatch, control input, monitor state, or unresolved;
6. keep `0x165F0` separate unless a direct index/consumer join is proven.

## 9. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.
