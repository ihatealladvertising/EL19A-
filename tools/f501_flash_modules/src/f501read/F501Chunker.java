package f501read;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Address encoding and <= 0x3F chunk planning for the f501 0x23 read path. */
public final class F501Chunker {
    public static final int MAX_CHUNK = 0x3F;
    public static final int ROM_SIZE = 0x100000;

    private F501Chunker() {
    }

    public static final class Chunk {
        public final long address;
        public final int length;

        public Chunk(long address, int length) {
            this.address = address;
            this.length = length;
        }
    }

    /** Six-byte 0x23 parameter block: 4-byte big-endian address + 1-byte length. */
    public static byte[] encodeReadParams(long address, int length) throws F501ReadException {
        if (address < 0 || address > 0xFFFFFFFFL) {
            throw new F501ReadException("Address out of 32-bit range: " + address);
        }
        if (length < 1 || length > MAX_CHUNK) {
            throw new F501ReadException("0x23 length must be 1..0x3F, got " + length);
        }
        return new byte[]{
                (byte) 0x23,
                (byte) (address >>> 24), (byte) (address >>> 16),
                (byte) (address >>> 8), (byte) address,
                (byte) length};
    }

    public static List<Chunk> plan(long start, int length) throws F501ReadException {
        if (start < 0 || length < 1 || start + length > ROM_SIZE) {
            throw new F501ReadException(String.format(
                    "Range 0x%X + %d outside 1 MiB f501 ROM", start, length));
        }
        List<Chunk> chunks = new ArrayList<>();
        long addr = start;
        int remaining = length;
        while (remaining > 0) {
            int n = Math.min(MAX_CHUNK, remaining);
            chunks.add(new Chunk(addr, n));
            addr += n;
            remaining -= n;
        }
        return Collections.unmodifiableList(chunks);
    }
}
