package f501read;

/**
 * Minimal ISO-TP message transport. Implementations may wrap a J2534 v0404
 * ISO15765 channel or an offline deterministic mock. No write/erase/routine
 * operations are exposed.
 */
public interface F501Transport extends AutoCloseable {
    void open() throws F501ReadException;

    /**
     * Send one diagnostic payload (SID + parameters, without CAN ID or PCI)
     * and return the reassembled response payload (SID + parameters).
     */
    byte[] exchange(byte[] requestPayload, long timeoutMs) throws F501ReadException;

    String describe();

    @Override
    void close() throws F501ReadException;
}
