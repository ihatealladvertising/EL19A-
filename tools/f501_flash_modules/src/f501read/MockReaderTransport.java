package f501read;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Offline deterministic ISO-TP / f501 read mock. Serves 0x10 FB and 0x23 from
 * a read-only ROM byte array, using raw 8-byte CAN frames so the ISO-TP
 * assembler is exercised. No J2534 library, hardware DLL or ECU is touched.
 */
public final class MockReaderTransport implements F501Transport {
    public enum Fault {
        NONE, NRC, TRUNCATE, MISSING, BAD_SID, BAD_ADDR, BAD_SEQUENCE, MALFORMED_FRAME
    }

    private final byte[] rom;
    private final Fault fault;
    private boolean open;
    private int exchanges;

    public MockReaderTransport(byte[] rom) {
        this(rom, Fault.NONE);
    }

    public MockReaderTransport(byte[] rom, Fault fault) {
        this.rom = rom.clone();
        this.fault = fault == null ? Fault.NONE : fault;
    }

    @Override
    public void open() {
        open = true;
        exchanges = 0;
    }

    @Override
    public byte[] exchange(byte[] requestPayload, long timeoutMs) throws F501ReadException {
        if (!open) {
            throw new F501ReadException("Mock transport is not open");
        }
        exchanges++;
        byte[] reqFrame = IsoTp.encodeSingleFrame(requestPayload);
        byte[] reqPayload = new IsoTp.FrameAssembler().offer(reqFrame);
        if (reqPayload == null || reqPayload.length == 0) {
            throw new F501ReadException("Mock request produced no ISO-TP payload");
        }
        byte[] rspPayload = answer(reqPayload);
        if (rspPayload == null) {
            throw new F501ReadException("Missing response (timeout=" + timeoutMs + " ms)");
        }
        byte[] tapFrame = IsoTp.encodeFlowControlFrame();
        if (tapFrame.length != 8 || tapFrame[0] != 0x30) {
            throw new F501ReadException("Invalid flow-control frame");
        }
        List<byte[]> canFrames;
        if (rspPayload.length <= 7) {
            canFrames = new ArrayList<>();
            canFrames.add(IsoTp.encodeSingleFrame(rspPayload));
        } else {
            canFrames = IsoTp.encodeMultiFrame(rspPayload);
            if (fault == Fault.BAD_SEQUENCE && canFrames.size() >= 3) {
                byte[] bad = canFrames.get(2).clone();
                bad[0] = (byte) 0x2F;
                canFrames.set(2, bad);
            }
        }
        if (fault == Fault.MALFORMED_FRAME) {
            canFrames.set(canFrames.size() - 1, new byte[]{(byte) 0x0F, 0x01});
        }
        return IsoTp.reassembleCanFrames(canFrames);
    }

    private byte[] answer(byte[] req) {
        if (fault == Fault.MISSING) {
            return null;
        }
        int sid = req[0] & 0xFF;
        if (sid == 0x10) {
            return new byte[]{(byte) 0x50, req[1]};
        }
        if (sid != 0x23) {
            return fault == Fault.NRC ? new byte[]{(byte) 0x7F, (byte) sid, 0x11}
                    : new byte[]{(byte) (sid + 0x40)};
        }
        if (fault == Fault.NRC) {
            return new byte[]{(byte) 0x7F, 0x23, 0x31};
        }
        if (req.length < 6) {
            return new byte[]{(byte) 0x7F, 0x23, 0x13};
        }
        long addr = ((long) (req[1] & 0xFF) << 24) | ((long) (req[2] & 0xFF) << 16)
                | ((long) (req[3] & 0xFF) << 8) | (req[4] & 0xFF);
        int len = req[5] & 0xFF;
        if (len < 1 || len > 0x3F || addr < 0 || addr + len > rom.length) {
            return new byte[]{(byte) 0x7F, 0x23, 0x31};
        }
        byte[] data = Arrays.copyOfRange(rom, (int) addr, (int) addr + len);
        byte[] echoedAddr = new byte[]{
                (byte) (addr >>> 24), (byte) (addr >>> 16), (byte) (addr >>> 8), (byte) addr};
        if (fault == Fault.BAD_ADDR) {
            echoedAddr[3] ^= 0x01;
        }
        byte[] rsp = new byte[5 + data.length];
        rsp[0] = (byte) (fault == Fault.BAD_SID ? 0x62 : 0x63);
        System.arraycopy(echoedAddr, 0, rsp, 1, 4);
        System.arraycopy(data, 0, rsp, 5, data.length);
        if (fault == Fault.TRUNCATE && rsp.length > 6) {
            return Arrays.copyOf(rsp, rsp.length - 2);
        }
        return rsp;
    }

    @Override
    public String describe() {
        return "Offline mock ISO-TP / 0x23 reader (fault=" + fault + ", exchanges=" + exchanges + ")";
    }

    public int exchanges() {
        return exchanges;
    }

    @Override
    public void close() {
        open = false;
    }
}
