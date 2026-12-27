package f501read;

import java.util.Arrays;

/** Validation of f501 diagnostic responses (0x10 FB session and 0x23 memory read). */
public final class F501ResponseValidator {
    public static final byte SID_NEGATIVE = (byte) 0x7F;
    public static final byte SID_SESSION_POSITIVE = (byte) 0x50;
    public static final byte SID_READ_POSITIVE = (byte) 0x63;
    public static final byte SUBFUNC_READ_SESSION = (byte) 0xFB;
    public static final byte SID_READ_REQUEST = (byte) 0x23;

    private F501ResponseValidator() {
    }

    public static String decodeNrc(byte[] rsp) {
        if (rsp == null || rsp.length < 3 || rsp[0] != SID_NEGATIVE) {
            return "";
        }
        return String.format("negative response: requested SID 0x%02X, NRC 0x%02X",
                rsp[1] & 0xFF, rsp[2] & 0xFF);
    }

    public static void validateSessionResponse(byte[] rsp) throws F501ReadException {
        if (rsp == null || rsp.length == 0) {
            throw new F501ReadException("Missing 0x10 FB session response");
        }
        if (rsp[0] == SID_NEGATIVE) {
            throw new F501ReadException("0x10 FB rejected: " + decodeNrc(rsp));
        }
        if (rsp[0] != SID_SESSION_POSITIVE || rsp.length < 2
                || rsp[1] != SUBFUNC_READ_SESSION) {
            throw new F501ReadException(String.format(
                    "Malformed 0x10 FB response: expected 50 FB, got %s", hex(rsp)));
        }
    }

    /**
     * Validate a 0x63 response: SID 0x63, 4-byte echoed address equal to
     * expectedAddr, exactly expectedLen data bytes. Returns only the data bytes.
     */
    public static byte[] validateReadResponse(byte[] rsp, long expectedAddr, int expectedLen)
            throws F501ReadException {
        if (rsp == null || rsp.length == 0) {
            throw new F501ReadException(String.format(
                    "Missing 0x23 response for address 0x%06X", expectedAddr));
        }
        if (rsp[0] == SID_NEGATIVE) {
            throw new F501ReadException(String.format(
                    "0x23 rejected at 0x%06X: %s", expectedAddr, decodeNrc(rsp)));
        }
        if (rsp[0] != SID_READ_POSITIVE) {
            throw new F501ReadException(String.format(
                    "Invalid 0x23 response SID at 0x%06X: expected 0x63, got 0x%02X",
                    expectedAddr, rsp[0] & 0xFF));
        }
        if (rsp.length < 5) {
            throw new F501ReadException(String.format(
                    "Truncated 0x23 response at 0x%06X: %d bytes (need >= 5)",
                    expectedAddr, rsp.length));
        }
        long echo = ((long) (rsp[1] & 0xFF) << 24) | ((long) (rsp[2] & 0xFF) << 16)
                | ((long) (rsp[3] & 0xFF) << 8) | (rsp[4] & 0xFF);
        if (echo != expectedAddr) {
            throw new F501ReadException(String.format(
                    "Address progression error at 0x%06X: response echoed 0x%06X",
                    expectedAddr, echo));
        }
        int dataLen = rsp.length - 5;
        if (dataLen != expectedLen) {
            throw new F501ReadException(String.format(
                    "Response length mismatch at 0x%06X: expected %d data bytes, got %d",
                    expectedAddr, expectedLen, dataLen));
        }
        return Arrays.copyOfRange(rsp, 5, rsp.length);
    }

    public static String hex(byte[] b) {
        StringBuilder sb = new StringBuilder();
        for (byte x : b) {
            sb.append(String.format("%02X ", x & 0xFF));
        }
        return sb.toString().trim();
    }
}
