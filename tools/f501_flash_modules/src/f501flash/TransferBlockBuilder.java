package f501flash;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * RomRaider reference transfer-block dialect, verified from
 * TestJ2534NCS.java (P/t path, lines 524-587):
 *
 *   0x34 0x82 | 3-byte BE address | 0x80 (128) | 128 NCS-encoded bytes
 *   | 2-byte BE byte-swapped ~CRC  == 136 bytes total
 *
 * The CRC is computed over the first 134 bytes with NcsCodec.calcCrc (0xFFFF
 * initial, polynomial 0x8408). The trailer is byte-swapped (~crc).
 * The reference rejects images whose length is not a multiple of 0x80; there
 * is NO final partial block in this dialect.
 *
 * COMPATIBILITY BOUNDARY: ROMRAIDER_REFERENCE_TRANSFER_DIALECT,
 * f501Compatible = false. This builder does NOT establish that f501 accepts
 * 0x34 0x82 blocks, NCS encoding, or any particular SCode. No live ECU
 * transmission path is provided.
 */
public final class TransferBlockBuilder {
    public static final String DIALECT = "ROMRAIDER_REFERENCE_TRANSFER_DIALECT";
    public static final boolean F501_COMPATIBLE = false;
    public static final int DATA_SIZE = 0x80;
    public static final int BLOCK_SIZE = DATA_SIZE + 8; // 136
    public static final byte SID_TRANSFER_DATA = (byte) 0x34;
    public static final byte SUBFUNC = (byte) 0x82;

    private final NcsCodec codec;

    public TransferBlockBuilder() {
        this(new NcsCodec());
    }

    public TransferBlockBuilder(NcsCodec codec) {
        this.codec = codec;
    }

    /** Build one 136-byte reference block from exactly 128 plain bytes. */
    public byte[] buildBlock(long address, byte[] plainData, int scode) throws F501FlashException {
        if (plainData == null || plainData.length != DATA_SIZE) {
            throw new F501FlashException(String.format(
                    "Reference block requires exactly %d plain bytes, got %d",
                    DATA_SIZE, plainData == null ? -1 : plainData.length));
        }
        if (address < 0 || address > 0xFFFFFFL || (address & 0x7F) != 0) {
            throw new F501FlashException(String.format(
                    "Block address 0x%X must be 128-byte aligned and within 24 bits", address));
        }
        byte[] encoded = codec.nisEncode(plainData, scode);
        byte[] crcChunk = new byte[BLOCK_SIZE - 2]; // 134
        crcChunk[0] = SID_TRANSFER_DATA;
        crcChunk[1] = SUBFUNC;
        crcChunk[2] = (byte) (address >>> 16);
        crcChunk[3] = (byte) (address >>> 8);
        crcChunk[4] = (byte) address;
        crcChunk[5] = (byte) DATA_SIZE;
        System.arraycopy(encoded, 0, crcChunk, 6, DATA_SIZE);
        int trailer = codec.invertedSwappedCrc(crcChunk);
        ByteBuffer block = ByteBuffer.allocate(BLOCK_SIZE).order(ByteOrder.BIG_ENDIAN);
        block.put(crcChunk);
        block.putShort((short) trailer);
        return block.array();
    }

    /** Build all reference blocks for an image starting at startAddress. */
    public List<byte[]> buildBlocks(byte[] image, long startAddress, int scode)
            throws F501FlashException {
        if (image == null || image.length == 0 || (image.length % DATA_SIZE) != 0) {
            throw new F501FlashException(String.format(
                    "Reference dialect requires non-empty image length multiple of %d (no partial block)",
                    DATA_SIZE));
        }
        if (startAddress < 0 || startAddress > 0xFFFFFFL || (startAddress & 0x7F) != 0) {
            throw new F501FlashException("Start address must be 128-byte aligned and within 24 bits");
        }
        if (startAddress + image.length > 0x1000000L) {
            throw new F501FlashException("Block address progression exceeds 24-bit address space");
        }
        List<byte[]> blocks = new ArrayList<>();
        for (int off = 0; off < image.length; off += DATA_SIZE) {
            byte[] plain = new byte[DATA_SIZE];
            System.arraycopy(image, off, plain, 0, DATA_SIZE);
            blocks.add(buildBlock(startAddress + off, plain, scode));
        }
        return Collections.unmodifiableList(blocks);
    }

    /** Verify header fields and CRC residue of a constructed reference block. */
    public static void verifyBlock(byte[] block) throws F501FlashException {
        if (block == null || block.length != BLOCK_SIZE) {
            throw new F501FlashException("Reference block must be exactly 136 bytes");
        }
        if (block[0] != SID_TRANSFER_DATA || block[1] != SUBFUNC) {
            throw new F501FlashException("Reference block SID/subfunction is not 0x34 0x82");
        }
        if ((block[5] & 0xFF) != DATA_SIZE) {
            throw new F501FlashException("Reference block data length byte is not 0x80");
        }
        NcsCodec codec = new NcsCodec();
        int expected = codec.invertedSwappedCrc(java.util.Arrays.copyOf(block, BLOCK_SIZE - 2));
        int actual = ((block[BLOCK_SIZE - 2] & 0xFF) << 8) | (block[BLOCK_SIZE - 1] & 0xFF);
        if (expected != actual) {
            throw new F501FlashException(String.format(
                    "Reference block CRC trailer mismatch: expected 0x%04X, got 0x%04X",
                    expected, actual));
        }
    }

    /** Address encoded in bytes 2..4 of a constructed block. */
    public static long blockAddress(byte[] block) {
        if (block == null || block.length < 5) {
            throw new IllegalArgumentException("Block too short");
        }
        return ((long) (block[2] & 0xFF) << 16) | ((long) (block[3] & 0xFF) << 8)
                | (block[4] & 0xFF);
    }
}
