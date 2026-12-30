# EL19A Z21 payload staging to consumer drill-down

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded receive-payload trace  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z21 `0x0B437E–0x0B5818`.

## 1. Result

The target-proven receive path reaches a pointer-selected RAM staging buffer, but the first consequential application consumer is not closed in the available evidence. The current classification is therefore **HCAN1 receive transport / payload staging — application endpoint unresolved**.

```text
HCAN1 receive mailbox
    → INT_HCAN1_RM1
    → sub_B57D8 eight-byte frame copy
    → sub_B437E / sub_B5392 validation and type parsing
    → ROM[0x163A8] pointer
    → seven-byte copy to FFFF3DBC
    → FFFF3DB2 / FFFF3DAC state updates
    → later application consumer not yet proven
```

## 2. Proven write path

`INT_HCAN1_RM1 @ 0xB56F0` reads `HCAN1_IRR_W` at `FFFFD808` and `HCAN1_RXPR1_W` at `FFFFD840`, then services flagged mailbox buffers at `FFFFDCC8`, `FFFFDCA8`, and `FFFFDC68`.

Selected frames are copied through `sub_B57D8` and routed into `sub_B437E` / `sub_B5392`. `sub_B5392` validates an eight-byte frame, uses the `+4` ROM pointer field at `0x163A8`, and copies seven message bytes into `FFFF3DBC` while updating `FFFF3DB2` and `FFFF3DAC`.

This establishes the receive-to-RAM staging edge. It does not establish message ID, peer, service, or payload semantics.

## 3. Field separation

The staged fields must remain distinct:

- `FFFF3DBC`: seven-byte payload destination;
- `FFFF3DB2`: receive/parser state updated alongside the copy;
- `FFFF3DAC`: additional receive/parser state updated alongside the copy;
- frame length and type nibbles: parser inputs, not automatically payload bytes;
- `0x163A8`: pointer-selected destination source, not a service-code lookup by itself.

No field should be labelled as a command, authorization state, sensor value, or diagnostic result without a later consumer trace.

## 4. Descriptor separation

The `0x163A4/0x163A8` pointer path remains distinct from the separate `0x165F0` service-dispatch lookup. The current evidence proves that `0x163A8` supplies a RAM staging destination in this receive path. It does not prove that the parser uses `0x165F0`, nor that the two tables share an index domain.

The proposed complete service-code-to-handler map remains unverified.

## 5. Consumer census status

The next-reader search must include:

1. direct literal reads of `FFFF3DBC`, `FFFF3DB2`, and `FFFF3DAC`;
2. GBR-relative or structure-offset aliases of those fields;
3. block-copy destinations derived from the staged buffer;
4. parser callbacks or dispatch tables reached after `sub_B5392`;
5. later state consumers in Z20, Z22, and application zones.

Until that census is complete, the correct stop boundary is the staged receive buffer itself.

## 6. Current classification

| Layer | Status |
|---|---|
| Receive interrupt and mailbox selection | HIGH |
| Eight-byte frame copy and validation | HIGH |
| Seven-byte payload staging | HIGH |
| Pointer-selected destination mechanics | HIGH |
| Message/service identity | UNRESOLVED |
| First application consumer | OPEN |
| External peer identity | UNRESOLVED |
| Z20 request/response pairing | UNRESOLVED |

## 7. Next discriminator

Perform a complete later-reader census for the three staged fields and follow each branch to its first meaningful consumer. Stop when each branch can be classified as transport state, service dispatch, control input, monitor state, diagnostic state, or unresolved.

## 8. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.
