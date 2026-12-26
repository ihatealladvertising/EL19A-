# EL19A NATS / IMMU CAN1 path — evidence note (2026-12-26)

**Scope:** documentation-only target-ROM cartography. No ROM, disassembly, XML, XDF, A2L, scaling, or tooling changes.

## Target identity and source

Target: Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058/SH705822N.

Primary source: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (pinned project listing).

## Finding: target-side NATS/IMMU communications subsystem identified

The strongest target-side anchor is a CAN1 receive / message-dispatch cluster around `0xB46xx–0xB5Dxx`, with a shared communication-state block around `FFFF3DA4–FFFF3DBB`.

Evidence chain:

1. `INT_HCAN1_RM1` at `0xB56F0` handles CAN1 receive-mailbox events. It checks the receive interrupt/mailbox status, copies received mailbox data into a work buffer, and routes the received message through common handlers. The path is CAN1, not SCI/K-line.
2. The frame parser at `0xB5392` checks the staged frame shape and control state, stages the leading command/selector and payload bytes into the `FFFF3DBx` communication block / associated callback context, then marks the request for dispatch. This is a protocol receive/dispatch boundary; the payload's authorization meaning is not decoded here.
3. The queue helper at `0xB49BE` stages a byte into the receive-buffer window based on the current buffer index at `FFFF3BA0`, subject to the slot's existing state.
4. The dispatcher at `0xB49D0` consults a table rooted at `0x163A4` and shared state rooted at `FFFF3DA4`. It routes work according to the current communication state and callback metadata.
5. Outbound message setup is present in the same cluster (including `sub_B5356` and its callers); the communication block is initialized by `sub_B4B86`, called from the startup/setup sequence near `0x29D48`.

The A2L reference file independently labels overlapping RAM in this area as immobilizer-related: EEPROM-write request, immobilizer receive bytes, transmit bytes, and a transmit counter. That naming is useful corroboration, but A2L semantics remain cross-file reference rather than proof of the target's authentication decision. The target listing itself proves the code accesses this RAM and that CAN1 frames are being processed.

## Boundary / confidence

- **High confidence:** a dedicated target-side CAN1 message receive, buffering, and callback-dispatch subsystem uses the `FFFF3DA4–FFFF3DBB` RAM window.
- **High confidence:** the A2L's immobilizer naming makes this a strong NATS/IMMU communications candidate, and the target code's protocol path is consistent with it.
- **Not yet proven:** the exact message/callback that represents successful NATS authorization, the key/challenge verification routine, and the final engine-operation permission consumer.
- **Not established:** a direct NATS-to-spark/coil inhibit edge. No verified path from this communication subsystem into the terminal ignition event/output scheduler has been demonstrated.

## Prior lead correction

The earlier `0x3D38A–0x3D534` / `0x8D9C` lead is **withdrawn as NATS evidence**. The reviewed code does not connect that timing/state helper to the CAN1 immobilizer communication block.

Likewise, A2L bit labels attached to `FFFF432D` must not be promoted as target NATS status flags: the target listing does not establish a corresponding reader/writer path for that proposed bitfield.

## Safe next investigation boundary

Continue with diagnostic observability: identify target-proven NATS-related DTC/status serialization and the normal service-level authorization result, then compare it with documented key registration / BCM pairing behavior. Keep the actual anti-theft authorization and engine-inhibit implementation separate from calibration work. Do not infer an ignition patch point from the communication dispatcher.

