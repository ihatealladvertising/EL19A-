package f501read;

import com.romraider.io.j2534.api.ConfigItem;
import com.romraider.io.j2534.api.J2534;
import com.romraider.io.j2534.api.J2534Impl;
import com.romraider.io.j2534.api.J2534Impl.Config;
import com.romraider.io.j2534.api.J2534Impl.Protocol;
import com.romraider.io.j2534.api.J2534Impl.TxFlags;
import com.romraider.io.j2534.api.Version;

/**
 * J2534 transport adapter reusing RomRaider's existing J2534 v0404 / ISO15765
 * implementation (com.romraider.io.j2534.api.J2534Impl), with the exact
 * initialization sequence from TestJ2534NCS / J2534ConnectionISO15765:
 *   open -> readVersion -> connect(0, 500000) -> setConfig(6 items)
 *   -> startFlowCntrlFilter(mask FF..FF, match 00 00 07 E8, flow 00 00 07 E0,
 *      ISO15765_FRAME_PAD)
 *
 * The J2534 DLL performs ISO-TP segmentation and reassembly; this adapter only
 * prepends the 4-byte CAN ID + single-frame PCI on transmit and validates the
 * reassembled response. It contains no erase, write, security or routine path.
 */
public final class J2534ReaderTransport implements F501Transport {
    private final String libraryPath;
    private J2534 api;
    private int deviceId = -1;
    private int channelId = -1;
    private int filterId = -1;

    public J2534ReaderTransport(String libraryPath) {
        this.libraryPath = libraryPath;
    }

    @Override
    public void open() throws F501ReadException {
        try {
            api = new J2534Impl(Protocol.ISO15765, libraryPath);
            deviceId = api.open();
            Version v = api.readVersion(deviceId);
            channelId = api.connect(deviceId, 0, 500000);
            api.setConfig(channelId,
                    new ConfigItem(Config.LOOPBACK.getValue(), 0),
                    new ConfigItem(Config.ISO15765_BS.getValue(), 0),
                    new ConfigItem(Config.ISO15765_STMIN.getValue(), 0),
                    new ConfigItem(Config.BS_TX.getValue(), 0xffff),
                    new ConfigItem(Config.STMIN_TX.getValue(), 0xffff),
                    new ConfigItem(Config.ISO15765_WFT_MAX.getValue(), 0));
            filterId = api.startFlowCntrlFilter(
                    channelId,
                    new byte[]{(byte) 0xff, (byte) 0xff, (byte) 0xff, (byte) 0xff},
                    IsoTp.CAN_ID_RESPONSE,
                    IsoTp.CAN_ID_REQUEST,
                    TxFlags.ISO15765_FRAME_PAD);
            if (v == null) {
                throw new F501ReadException("J2534 version readout was null");
            }
        } catch (F501ReadException e) {
            closeQuietly();
            throw e;
        } catch (Exception e) {
            closeQuietly();
            throw new F501ReadException("J2534 init failed (library=" + libraryPath + "): " + e.getMessage(), e);
        }
    }

    @Override
    public byte[] exchange(byte[] requestPayload, long timeoutMs) throws F501ReadException {
        if (api == null || channelId < 0) {
            throw new F501ReadException("J2534 transport is not open");
        }
        try {
            byte[] tx = IsoTp.encodeJ2534SingleFrame(requestPayload);
            api.writeMsg(channelId, tx, timeoutMs, TxFlags.ISO15765_FRAME_PAD);
            byte[] rx = api.readMsg(channelId, 1, timeoutMs);
            return IsoTp.decodeJ2534Response(rx);
        } catch (F501ReadException e) {
            throw e;
        } catch (Exception e) {
            throw new F501ReadException("J2534 exchange failed: " + e.getMessage(), e);
        }
    }

    @Override
    public String describe() {
        return "RomRaider J2534Impl ISO15765 (CAN 0x7E0 -> 0x7E8, 500000 baud, DLL=" + libraryPath + ")";
    }

    /** Close filter, channel and device only. No stop-diagnostics request is sent. */
    @Override
    public void close() throws F501ReadException {
        if (api == null) {
            return;
        }
        try {
            if (filterId >= 0) {
                api.stopMsgFilter(channelId, filterId);
            }
            if (deviceId >= 0) {
                api.disconnect(channelId);
                api.close(deviceId);
            }
        } catch (Exception e) {
            throw new F501ReadException("J2534 close failed: " + e.getMessage(), e);
        } finally {
            api = null;
            filterId = -1;
            channelId = -1;
            deviceId = -1;
        }
    }

    private void closeQuietly() {
        try {
            close();
        } catch (Exception ignored) {
            // preserve original initialization failure
        }
    }
}
