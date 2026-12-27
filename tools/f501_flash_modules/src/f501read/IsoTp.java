package f501read;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * ISO 15765-2 (ISO-TP) framing for the EL19A diagnostic CAN channel.
 *
 * Frame types match the PCI high nibble dispatch observed in sub_B437E
 * (0xB437E): 0=Single, 1=First, 2=Consecutive, 3=FlowControl.
 * J2534 ISO15765 FLOW_CONTROL_FILTER carries a 4-byte CAN ID prefix followed
 * by the ISO-TP frame; the J2534 DLL performs flow control and reassembly.
 */
public final class IsoTp {
    public static final byte[] CAN_ID_REQUEST = {0x00, 0x00, 0x07, (byte) 0xE0};
    public static final byte[] CAN_ID_RESPONSE = {0x00, 0x00, 0x07, (byte) 0xE8};
    public static final byte[] FLOW_CONTROL = {0x30, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
    public static final int CAN_FRAME_DATA = 8;
    public static final byte PAD = 0x00;

    public enum FrameType {
        SINGLE(0x00), FIRST(0x10), CONSECUTIVE(0x20), FLOW_CONTROL(0x30);

        private final int nibble;

        FrameType(int nibble) {
            this.nibble = nibble;
        }

        public int nibble() {
            return nibble;
        }

        public static FrameType of(int pci) throws F501ReadException {
            int n = pci & 0xF0;
            for (FrameType ft : values()) {
                if (ft.nibble == n) {
                    return ft;
                }
            }
            throw new F501ReadException(String.format("Unknown ISO-TP PCI frame type 0x%02X", pci & 0xFF));
        }
    }

    private IsoTp() {
    }

    /** Build a J2534 ISO15765_FRAME_PAD transmit message (CAN ID + single frame + 0-pad). */
    public static byte[] encodeJ2534SingleFrame(byte[] payload) throws F501ReadException {
        if (payload == null || payload.length < 1 || payload.length > 7) {
            throw new F501ReadException("Single-frame payload must be 1..7 bytes, got "
                    + (payload == null ? "null" : payload.length));
        }
        byte[] msg = new byte[4 + CAN_FRAME_DATA];
        System.arraycopy(CAN_ID_REQUEST, 0, msg, 0, 4);
        msg[4] = (byte) payload.length;
        System.arraycopy(payload, 0, msg, 5, payload.length);
        Arrays.fill(msg, 5 + payload.length, msg.length, PAD);
        return msg;
    }

    /** Build a raw 8-byte CAN single frame (no CAN ID prefix). */
    public static byte[] encodeSingleFrame(byte[] payload) throws F501ReadException {
        byte[] full = encodeJ2534SingleFrame(payload);
        return Arrays.copyOfRange(full, 4, full.length);
    }

    /** Build a raw 8-byte CAN flow-control frame (BS=0, STmin=0). */
    public static byte[] encodeFlowControlFrame() {
        return FLOW_CONTROL.clone();
    }

    /**
     * Split a payload into raw 8-byte CAN frames: one First Frame followed by
     * Consecutive Frames with 1-based wrapping sequence numbers.
     */
    public static List<byte[]> encodeMultiFrame(byte[] payload) throws F501ReadException {
        if (payload == null || payload.length < 8 || payload.length > 0xFFF) {
            throw new F501ReadException("Multi-frame payload must be 8..4095 bytes, got "
                    + (payload == null ? "null" : payload.length));
        }
        List<byte[]> frames = new ArrayList<>();
        byte[] ff = new byte[CAN_FRAME_DATA];
        ff[0] = (byte) (0x10 | ((payload.length >> 8) & 0x0F));
        ff[1] = (byte) (payload.length & 0xFF);
        int copied = Math.min(payload.length - 2, 6);
        System.arraycopy(payload, 0, ff, 2, copied);
        frames.add(ff);
        int offset = copied;
        int sn = 1;
        while (offset < payload.length) {
            byte[] cf = new byte[CAN_FRAME_DATA];
            cf[0] = (byte) (0x20 | (sn & 0x0F));
            int n = Math.min(7, payload.length - offset);
            System.arraycopy(payload, offset, cf, 1, n);
            Arrays.fill(cf, 1 + n, cf.length, PAD);
            frames.add(cf);
            offset += n;
            sn = (sn & 0x0F) + 1;
        }
        return frames;
    }

    /**
     * Parse a J2534 ISO15765 response into the diagnostic payload starting at SID.
     *
     * Two J2534 DLL layouts exist in practice:
     *  - RomRaider/TestJ2534NCS + NCSProtocol expect [CAN ID(4)][SID][params...]
     *    (the DLL strips the ISO-TP PCI after reassembly),
     *  - some DLLs retain the first-frame PCI: [CAN ID(4)][PCI][SID][params...].
     * Both are accepted, with CAN ID, frame type and declared length checked.
     */
    public static byte[] decodeJ2534Response(byte[] msg) throws F501ReadException {
        if (msg == null || msg.length < 6) {
            throw new F501ReadException("Missing or truncated J2534 response message");
        }
        for (int i = 0; i < 4; i++) {
            if ((msg[i] & 0xFF) != (CAN_ID_RESPONSE[i] & 0xFF)) {
                throw new F501ReadException(String.format(
                        "Unexpected response CAN ID %02X %02X %02X %02X (expected 00 00 07 E8)",
                        msg[0] & 0xFF, msg[1] & 0xFF, msg[2] & 0xFF, msg[3] & 0xFF));
            }
        }
        int sidIdx = 4;
        int first = msg[4] & 0xFF;
        if (first != 0x50 && first != 0x63 && first != 0x7F) {
            FrameType type = FrameType.of(first);
            if (type == FrameType.SINGLE) {
                int declared = first & 0x0F;
                if (msg.length - 5 != declared) {
                    throw new F501ReadException(String.format(
                            "ISO-TP single-frame length %d != declared %d", msg.length - 5, declared));
                }
            } else if (type == FrameType.FIRST) {
                if (msg.length < 7) {
                    throw new F501ReadException("Truncated ISO-TP First Frame");
                }
                int declared = ((first & 0x0F) << 8) | (msg[5] & 0xFF);
                if (declared > 0 && msg.length - 6 != declared) {
                    throw new F501ReadException(String.format(
                            "ISO-TP reassembled length %d != declared %d", msg.length - 6, declared));
                }
            } else {
                throw new F501ReadException("Unexpected standalone ISO-TP " + type + " frame in J2534 response");
            }
            sidIdx = 5;
        }
        return Arrays.copyOfRange(msg, sidIdx, msg.length);
    }

    /** Stateful ISO-TP assembler for raw 8-byte CAN frames (offline mock / tests). */
    public static final class FrameAssembler {
        private byte[] expected;
        private int received;
        private int nextSn = 1;

        public byte[] offer(byte[] frame) throws F501ReadException {
            if (frame == null || frame.length != CAN_FRAME_DATA) {
                throw new F501ReadException("ISO-TP frame must be exactly 8 CAN data bytes");
            }
            FrameType type = FrameType.of(frame[0] & 0xFF);
            switch (type) {
                case SINGLE: {
                    int len = frame[0] & 0x0F;
                    if (len < 1 || len > 7) {
                        throw new F501ReadException("Invalid ISO-TP single-frame length " + len);
                    }
                    reset();
                    return Arrays.copyOfRange(frame, 1, 1 + len);
                }
                case FIRST: {
                    int len = ((frame[0] & 0x0F) << 8) | (frame[1] & 0xFF);
                    if (len < 8 || len > 0xFFF) {
                        throw new F501ReadException("Invalid ISO-TP first-frame length " + len);
                    }
                    expected = new byte[len];
                    int n = Math.min(len - 2, 6);
                    System.arraycopy(frame, 2, expected, 0, n);
                    received = n;
                    nextSn = 1;
                    return null;
                }
                case CONSECUTIVE: {
                    if (expected == null) {
                        throw new F501ReadException("Consecutive frame without First Frame");
                    }
                    int sn = frame[0] & 0x0F;
                    if (sn != nextSn) {
                        throw new F501ReadException(String.format(
                                "ISO-TP sequence error: expected SN %d, got %d", nextSn, sn));
                    }
                    int n = Math.min(7, expected.length - received);
                    if (n < 1) {
                        throw new F501ReadException("ISO-TP consecutive frame exceeds declared length");
                    }
                    System.arraycopy(frame, 1, expected, received, n);
                    received += n;
                    nextSn = (sn & 0x0F) + 1;
                    if (received == expected.length) {
                        byte[] done = expected;
                        reset();
                        return done;
                    }
                    return null;
                }
                case FLOW_CONTROL:
                    throw new F501ReadException("Unexpected ISO-TP Flow Control frame on response path");
                default:
                    throw new F501ReadException("Unsupported ISO-TP frame type " + type);
            }
        }

        public void reset() {
            expected = null;
            received = 0;
            nextSn = 1;
        }
    }

    /** Reassemble a full response from raw CAN frames for offline verification. */
    public static byte[] reassembleCanFrames(List<byte[]> frames) throws F501ReadException {
        FrameAssembler asm = new FrameAssembler();
        byte[] result = null;
        for (byte[] f : frames) {
            byte[] done = asm.offer(f);
            if (done != null) {
                if (result != null) {
                    throw new F501ReadException("Multiple complete ISO-TP messages in one response");
                }
                result = done;
            }
        }
        if (result == null) {
            throw new F501ReadException("Incomplete ISO-TP frame sequence (missing response)");
        }
        return result;
    }
}
