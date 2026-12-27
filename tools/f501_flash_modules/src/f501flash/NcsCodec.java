package f501flash;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/*
 * Isolated pure NCS word codec and CRC, adapted from RomRaider:
 *   RomRaider/src/main/java/com/romraider/maps/checksum/NcsCoDec.java
 *   https://github.com/RomRaider/RomRaider/blob/master/src/main/java/com/romraider/maps/checksum/NcsCoDec.java
 *   Encoding/decoding routines based on https://github.com/fenugrec/nissutils/blob/master/cli_utils/
 *
 * RomRaider Open-Source Tuning, Logging and Reflashing
 * Copyright (C) 2006-2021 RomRaider.com
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY PURPOSE; WITHOUT EVEN THE IMPLIED WARRANTY OF
 * MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE. See the GNU
 * General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the Free Software Foundation,
 * Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
 *
 * COMPATIBILITY BOUNDARY: This is the RomRaider reference codec. It does NOT
 * establish that f501 uses this codec or the same SCode interpretation.
 * SCode is always an explicit input; no donor SCode is embedded here.
 */
public final class NcsCodec {
    /** CRC polynomial 0x8408, initial value 0xFFFF, LSB-first per byte (RomRaider calcCrc). */
    private static final int CRC_POLY = 0x8408;

    public NcsCodec() {
    }

    /** Decode 32-bit big-endian words with explicit code (SCode). Length must be a multiple of 4. */
    public byte[] nisDecode(ByteBuffer inBuf, int code) throws F501FlashException {
        return transform(inBuf, code, false);
    }

    /** Encode 32-bit big-endian words with explicit code (SCode). Length must be a multiple of 4. */
    public byte[] nisEncode(ByteBuffer inBuf, int code) throws F501FlashException {
        return transform(inBuf, code, true);
    }

    /** Convenience overload for a byte array; requires 4-byte alignment. */
    public byte[] nisEncode(byte[] data, int code) throws F501FlashException {
        return nisEncode(ByteBuffer.wrap(data), code);
    }

    public byte[] nisDecode(byte[] data, int code) throws F501FlashException {
        return nisDecode(ByteBuffer.wrap(data), code);
    }

    private byte[] transform(ByteBuffer inBuf, int code, boolean encode) throws F501FlashException {
        if (inBuf == null) {
            throw new F501FlashException("NCS input buffer is null");
        }
        if ((inBuf.capacity() & 3) != 0 || (inBuf.limit() & 3) != 0) {
            throw new F501FlashException(String.format(
                    "NCS input length must be 4-byte aligned, got capacity=%d limit=%d",
                    inBuf.capacity(), inBuf.limit()));
        }
        ByteBuffer in = inBuf.duplicate().order(ByteOrder.BIG_ENDIAN);
        in.rewind();
        byte[] out = new byte[in.limit()];
        ByteBuffer outBuf = ByteBuffer.wrap(out).order(ByteOrder.BIG_ENDIAN);
        while (in.hasRemaining()) {
            int word = in.getInt();
            outBuf.putInt(encode ? encodeWord(word, code) : decodeWord(word, code));
        }
        return out;
    }

    /** Decode one 32-bit word (dH<<16|dL) using explicit code (cH<<16|cL). */
    public int decodeWord(int data, int code) {
        int dH = data >>> 16;
        int dL = data & 0xFFFF;
        int cH = code >>> 16;
        int cL = code & 0xFFFF;
        int kL = mess2(dH, dL, cL);
        int kH = mess1(dL, kL, cH);
        return (kH << 16) | kL;
    }

    /** Encode one 32-bit word (dH<<16|dL) using explicit code (cH<<16|cL). */
    public int encodeWord(int data, int code) {
        int dH = data >>> 16;
        int dL = data & 0xFFFF;
        int cH = code >>> 16;
        int cL = code & 0xFFFF;
        int kL = mess1(dH, dL, cH);
        int kH = mess2(dL, kL, cL);
        return (kH << 16) | kL;
    }

    // RomRaider nislib.c mess1
    private int mess1(int a, int b, int x) {
        int var0 = (x + b) & 0xFFFF;
        int var1 = var0 << 2;
        int var2 = var1 >>> 16;
        int var3 = var2 + var0 + var1 - 1;
        return (var3 ^ a) & 0xFFFF;
    }

    // RomRaider nislib.c mess2
    private int mess2(int a, int b, int x) {
        int var0 = (x + b) & 0xFFFF;
        int var1 = var0 << 1;
        int var2 = ((var1 >>> 16) + var0 + var1 - 1) & 0xFFFF;
        int var3 = var2 << 4;
        int var4 = var3 + (var3 >>> 16);
        return (a ^ var4 ^ var2) & 0xFFFF;
    }

    /** 16-bit CRC matching RomRaider NcsCoDec.calcCrc (unsigned 0..0xFFFF). */
    public int calcCrc(byte[] data) {
        int crc = 0xFFFF;
        for (byte raw : data) {
            int r5 = raw & 0xFF;
            for (int j = 0; j < 8; j++) {
                int r6 = crc & 1;
                crc >>>= 1;
                if (r6 != (r5 & 1)) {
                    crc ^= CRC_POLY;
                }
                r5 >>>= 1;
            }
        }
        return crc & 0xFFFF;
    }

    /** Byte-swapped ~CRC as used by the RomRaider reference transfer block trailer. */
    public int invertedSwappedCrc(byte[] data) {
        int invert = (~calcCrc(data)) & 0xFFFF;
        return ((invert << 8) | (invert >>> 8)) & 0xFFFF;
    }
}
