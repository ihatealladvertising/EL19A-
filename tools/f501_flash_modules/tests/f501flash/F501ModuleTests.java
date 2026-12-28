package f501flash;

import com.romraider.maps.checksum.NcsCoDec;
import com.romraider.util.HexUtil;
import f501read.F501Chunker;
import f501read.F501ReadException;
import f501read.F501ResponseValidator;
import f501read.F501RomReader;
import f501read.MockReaderTransport;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Arrays;
import java.util.List;
import java.util.Random;

/** Offline unit + integration tests. No J2534 hardware DLL or ECU is accessed. */
public final class F501ModuleTests {
    private static int passed;
    private static int failed;

    private static void check(boolean cond, String label) {
        if (cond) {
            passed++;
        } else {
            failed++;
            System.out.println("FAIL: " + label);
        }
    }

    private static void eq(Object expected, Object actual, String label) {
        boolean ok = expected == null ? actual == null : expected.equals(actual);
        check(ok, label + " (expected=" + expected + ", actual=" + actual + ")");
    }

    private static class ExpectedFailure extends Exception {
        ExpectedFailure(String m) { super(m); }
    }

    private static void expectFail(Class<? extends Exception> type, ThrowingRunnable r, String label) {
        try {
            r.run();
            failed++;
            System.out.println("FAIL: " + label + " (no exception thrown)");
        } catch (Exception e) {
            if (type.isInstance(e)) {
                passed++;
            } else {
                failed++;
                System.out.println("FAIL: " + label + " (wrong exception " + e.getClass().getSimpleName()
                        + ": " + e.getMessage() + ")");
            }
        }
    }

    @FunctionalInterface
    private interface ThrowingRunnable {
        void run() throws Exception;
    }

    public static void main(String[] args) throws Exception {
        Path romPath = args.length > 0 ? Paths.get(args[0]) : Paths.get("VERSA f501.bin");
        byte[] stock = RomImage.load(romPath);

        testImage(stock);
        testNcsCodec();
        testTransferBlocks();
        testChunkingAndResponses();
        testMockFaults(stock);
        testWorkflow(stock);
        testUnregisteredApplicationSids(stock);
        testStaticSeedKeyReference();
        testIntegrationAndSave(stock, romPath);

        System.out.printf("%nOFFLINE TESTS: %d passed, %d failed%n", passed, failed);
        if (failed > 0) {
            System.exit(1);
        }
    }

    private static void testImage(byte[] stock) throws Exception {
        RomImage.Identity id = RomImage.identify(stock);
        check(id.sizeValid, "stock is exactly 1 MiB");
        check(id.sizeBytes == RomImage.EXPECTED_SIZE, "stock size 1048576");
        eq(RomImage.STOCK_SHA256, id.sha256, "stock SHA-256");
        check(id.isStock(), "stock recognized via pinned hash");
        eq(RomImage.TARGET_ID, id.targetId, "established target identification only");
        check(RomImage.identityJson(id).contains("8CMCKRN5"), "identity JSON includes FID");

        expectFail(F501FlashException.class,
                () -> RomImage.validateSize(Arrays.copyOf(stock, 1024)), "reject short image");
        expectFail(F501FlashException.class,
                () -> RomImage.validateSize(Arrays.copyOf(stock, RomImage.EXPECTED_SIZE + 1)),
                "reject oversize image");

        byte[] tuned = stock.clone();
        tuned[0x12345] ^= 0x5A;
        RomImage.Identity tunedId = RomImage.identify(tuned);
        check(tunedId.sizeValid, "tuned image has valid 1 MiB size");
        check(!tunedId.isStock(), "tuned image is not stock by full-file hash");
        check(!tunedId.sha256.equals(id.sha256), "tuned hash differs");

        ImageComparison single = RomImage.compare(stock, tuned);
        eq(1, single.changedBytes, "single changed byte");
        eq(1, single.changedRanges.size(), "one changed range");
        eq(0x12345L, single.changedRanges.get(0).start, "changed range start");
        eq(0x12345L, single.firstChangedOffsets.get(0), "first changed offset");

        byte[] multi = tuned.clone();
        multi[0x12346] ^= 0x01;
        multi[0x90000] ^= 0xFF;
        ImageComparison cmp = RomImage.compare(stock, multi);
        check(!cmp.identical, "multi-change comparison not identical");
        eq(3, cmp.changedBytes, "3 changed bytes");
        eq(2, cmp.changedRanges.size(), "2 changed ranges");
        eq(0x12345L, cmp.changedRanges.get(0).start, "range 1 start");
        eq(0x12346L, cmp.changedRanges.get(0).endInclusive, "range 1 end");
        eq(0x90000L, cmp.changedRanges.get(1).start, "range 2 start");

        RomImage.verifyReadback(tuned, tuned.clone());
        passed++;
        expectFail(F501FlashException.class,
                () -> RomImage.verifyReadback(tuned, stock), "read-back mismatch fails clearly");
        expectFail(F501FlashException.class,
                () -> RomImage.verifyReadback(tuned, Arrays.copyOf(tuned, 100)),
                "incomplete read-back fails clearly");
    }

    private static void testNcsCodec() throws Exception {
        NcsCodec ours = new NcsCodec();
        NcsCoDec ref = new NcsCoDec();

        // RomRaider NcsCoDec.main() test vector (explicit test SCode, NOT f501 SCode)
        String binText = "FFFF22E4000115F8000116A000011724000117C80002B9C4E00180F884F820088B1B62F0E7EC9625D9142"
                + "6209623656062637205645C60430274901D7501655C029C760560530624D20D420B75019013D60C029C9011A00"
                + "40624E4AC644CB18BE5127F204F266EF66DF66CF66BF66AF6000B69F697B481050848035EFFFF22E4";
        int scode = 0xC2C0823F;
        byte[] bin = HexUtil.asBytes(binText);
        ByteBuffer in = ByteBuffer.allocate(bin.length).order(ByteOrder.BIG_ENDIAN).put(bin);
        byte[] ourEnc = ours.nisEncode(in, scode);
        byte[] refEnc = ref.nisEncode(ByteBuffer.wrap(bin).order(ByteOrder.BIG_ENDIAN), scode);
        check(Arrays.equals(ourEnc, refEnc), "nisEncode matches RomRaider test vector");
        check(ours.calcCrc(ourEnc) == (ref.calcCrc(refEnc) & 0xFFFF), "CRC matches RomRaider (0xD10D)");
        eq(0xD10D, ours.calcCrc(ourEnc), "RomRaider CRC test vector 0xD10D");
        eq(0x2EF2, (~ours.calcCrc(ourEnc)) & 0xFFFF, "RomRaider ~CRC test vector 0x2EF2");
        eq(0xF22E, ours.invertedSwappedCrc(ourEnc), "RomRaider LE ~CRC test vector 0xF22E");

        byte[] ourDec = ours.nisDecode(ourEnc, scode);
        byte[] refDec = ref.nisDecode(ByteBuffer.wrap(refEnc).order(ByteOrder.BIG_ENDIAN), scode);
        check(Arrays.equals(ourDec, refDec), "nisDecode matches RomRaider");
        eq(binText.toLowerCase(), HexUtil.asHex(ourDec).toLowerCase(), "encode/decode round trip");

        // Second RomRaider CRC vector (all-FF payload + B9BC trailer)
        String vec2 = "348300000030FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF"
                + "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFB9BC";
        eq(ref.calcCrc(HexUtil.asBytes(vec2)) & 0xFFFF, ours.calcCrc(HexUtil.asBytes(vec2)),
                "CRC matches RomRaider on 0x3483 finalization vector");

        // Word/boundary/alignment checks against RomRaider across SCode and word values
        long seed = 0x5A5A1234L;
        Random rnd = new Random(seed);
        for (int trial = 0; trial < 6; trial++) {
            int code = trial == 0 ? 0 : (trial == 1 ? 0xFFFFFFFF : rnd.nextInt());
            byte[] data = new byte[128];
            rnd.nextBytes(data);
            byte[] e1 = ours.nisEncode(data, code);
            byte[] e2 = ref.nisEncode(ByteBuffer.wrap(data).order(ByteOrder.BIG_ENDIAN), code);
            check(Arrays.equals(e1, e2), "nisEncode 128B parity trial " + trial + " code=" + Integer.toHexString(code));
            check(Arrays.equals(ours.nisDecode(e1, code), data), "nisDecode round trip trial " + trial);
            eq(ours.calcCrc(e1), ref.calcCrc(e1) & 0xFFFF, "CRC parity trial " + trial);
        }
        int w = 0x1234ABCD;
        eq(ref.nisEncode(ByteBuffer.allocate(4).order(ByteOrder.BIG_ENDIAN).putInt(w), 0x01020304)[3] & 0xFF,
                ours.nisEncode(ByteBuffer.allocate(4).order(ByteOrder.BIG_ENDIAN).putInt(w), 0x01020304)[3] & 0xFF,
                "single-word big-endian ordering");
        eq(0xFFFF, ours.calcCrc(new byte[0]), "CRC of empty buffer is initial 0xFFFF");
        expectFail(F501FlashException.class, () -> ours.nisEncode(new byte[5], 1),
                "reject non-4-byte-aligned NCS input");
    }

    private static void testTransferBlocks() throws Exception {
        eq("ROMRAIDER_REFERENCE_TRANSFER_DIALECT", TransferBlockBuilder.DIALECT, "transfer dialect label");
        check(!TransferBlockBuilder.F501_COMPATIBLE, "reference dialect explicitly NOT f501-compatible");

        NcsCodec codec = new NcsCodec();
        TransferBlockBuilder builder = new TransferBlockBuilder(codec);
        byte[] plain = new byte[TransferBlockBuilder.DATA_SIZE];
        for (int i = 0; i < plain.length; i++) {
            plain[i] = (byte) (i * 3 + 7);
        }
        int scode = 0xC2C0823F; // explicit test input only
        long addr = 0x8200L;
        byte[] block = builder.buildBlock(addr, plain, scode);
        eq(136, block.length, "reference block is 136 bytes");
        eq((byte) 0x34, block[0], "block byte0 = 0x34");
        eq((byte) 0x82, block[1], "block byte1 = 0x82");
        eq(0x8200L, TransferBlockBuilder.blockAddress(block), "block address BE24 bytes2..4");
        eq((byte) 0x80, block[5], "block byte5 = 0x80 (128 data bytes)");
        check(Arrays.equals(codec.nisEncode(plain, scode), Arrays.copyOfRange(block, 6, 134)),
                "bytes 6..133 are NCS-encoded payload");
        int trailer = ((block[134] & 0xFF) << 8) | (block[135] & 0xFF);
        eq(codec.invertedSwappedCrc(Arrays.copyOf(block, 134)), trailer, "trailer = byte-swapped ~CRC");
        TransferBlockBuilder.verifyBlock(block);
        passed++;
        System.out.println("Reference block CRC residue over all 136 bytes: "
                + String.format("0x%04X", codec.calcCrc(block)));

        byte[] bad = block.clone();
        bad[135] ^= 0x01;
        expectFail(F501FlashException.class, () -> TransferBlockBuilder.verifyBlock(bad),
                "corrupted CRC trailer rejected");

        byte[] image = new byte[0x80 * 3];
        Arrays.fill(image, (byte) 0xA5);
        List<byte[]> blocks = builder.buildBlocks(image, 0x8200L, scode);
        eq(3, blocks.size(), "3 full blocks");
        eq(0x8200L, TransferBlockBuilder.blockAddress(blocks.get(0)), "block 0 address");
        eq(0x8280L, TransferBlockBuilder.blockAddress(blocks.get(1)), "block 1 address");
        eq(0x8300L, TransferBlockBuilder.blockAddress(blocks.get(2)), "block 2 address");
        for (byte[] b : blocks) {
            TransferBlockBuilder.verifyBlock(b);
        }
        passed++;

        expectFail(F501FlashException.class,
                () -> builder.buildBlocks(new byte[0x80 + 1], 0x8200L, scode),
                "no final partial block in reference dialect");
        expectFail(F501FlashException.class,
                () -> builder.buildBlock(0x8201L, plain, scode), "reject misaligned block address");
        expectFail(F501FlashException.class,
                () -> builder.buildBlock(0x1000000L, plain, scode), "reject >24-bit block address");
    }

    private static void testChunkingAndResponses() throws Exception {
        eq(0x3F, F501Chunker.MAX_CHUNK, "0x3F max chunk");
        byte[] req = F501Chunker.encodeReadParams(0x00012345L, 0x3F);
        eq(6, req.length, "0x23 request parameter block is 6 bytes");
        eq((byte) 0x23, req[0], "request SID 0x23");
        eq("00 01 23 45 3F", F501ResponseValidator.hex(Arrays.copyOfRange(req, 1, 6)),
                "4-byte BE address + 1-byte length");
        expectFail(F501ReadException.class, () -> F501Chunker.encodeReadParams(0, 0x40),
                "reject length > 0x3F");
        eq(1, F501Chunker.plan(0, 0x3F).size(), "0x3F is one chunk");
        eq(2, F501Chunker.plan(0, 0x40).size(), "0x40 is two chunks (0x3F + 1)");
        eq(5, F501Chunker.plan(0, 0x100).size(), "0x100 is five chunks (0x3F x4 + 0x04)");
        eq(0x04, F501Chunker.plan(0, 0x100).get(4).length, "final chunk is 0x04");

        byte[] ok = new byte[]{0x63, 0x00, 0x01, 0x23, 0x45, 0x11, 0x22};
        check(Arrays.equals(new byte[]{0x11, 0x22},
                F501ResponseValidator.validateReadResponse(ok, 0x12345L, 2)), "valid 0x63 response");
        expectFail(F501ReadException.class,
                () -> F501ResponseValidator.validateReadResponse(new byte[]{0x7F, 0x23, 0x31}, 0, 2),
                "negative response rejected with NRC");
        expectFail(F501ReadException.class,
                () -> F501ResponseValidator.validateReadResponse(new byte[]{0x62, 0, 0, 0, 0, 1}, 0, 1),
                "wrong SID rejected");
        expectFail(F501ReadException.class,
                () -> F501ResponseValidator.validateReadResponse(new byte[]{0x63, 0, 0, 0, 1, 1}, 0, 1),
                "address echo mismatch rejected");
        expectFail(F501ReadException.class,
                () -> F501ResponseValidator.validateReadResponse(new byte[]{0x63, 0, 0, 0, 0, 1}, 0, 2),
                "truncated payload rejected");
    }

    private static void testMockFaults(byte[] stock) throws Exception {
        MockReaderTransport t = new MockReaderTransport(stock);
        t.open();
        F501RomReader.openReadSession(t, 1000);
        byte[] got = F501RomReader.readRange(t, 0x1000, 0x100, 1000);
        check(Arrays.equals(Arrays.copyOfRange(stock, 0x1000, 0x1100), got),
                "0x100-byte multi-chunk read via mock ISO-TP matches ROM");
        check(t.exchanges() == 1 + 5, "one session + five 0x23 exchanges");
        t.close();

        for (MockReaderTransport.Fault fault : new MockReaderTransport.Fault[]{
                MockReaderTransport.Fault.NRC, MockReaderTransport.Fault.TRUNCATE,
                MockReaderTransport.Fault.MISSING, MockReaderTransport.Fault.BAD_SID,
                MockReaderTransport.Fault.BAD_ADDR, MockReaderTransport.Fault.BAD_SEQUENCE,
                MockReaderTransport.Fault.MALFORMED_FRAME}) {
            final MockReaderTransport ft = new MockReaderTransport(stock, fault);
            ft.open();
            expectFail(F501ReadException.class, () -> {
                F501RomReader.openReadSession(ft, 1000);
                F501RomReader.readRange(ft, 0x2000, 0x80, 1000);
            }, "fault " + fault + " fails clearly");
            ft.close();
        }
    }

    private static void testWorkflow(byte[] stock) throws Exception {
        List<FlashWorkflow.StagePlan> plan = FlashWorkflow.plan();
        eq(9, plan.size(), "9 workflow stages");
        eq(FlashWorkflow.Stage.IMAGE_VALIDATION, plan.get(0).stage, "stage 1 is image validation");
        eq(FlashWorkflow.Stage.READBACK_COMPARISON, plan.get(8).stage, "stage 9 is read-back comparison");
        eq(FlashWorkflow.Stage.PROGRAMMING_SESSION_ENTRY, FlashWorkflow.firstBlockedStage(),
                "first blocked f501 stage is 10 85");
        for (int i = 2; i <= 7; i++) {
            check(plan.get(i).state == F501Capabilities.State.UNESTABLISHED,
                    "programming stage " + plan.get(i).stage + " is UNESTABLISHED");
        }
        check(F501Capabilities.state(F501Capabilities.Capability.RAM_FLASH_KERNEL_PROVISIONING)
                == F501Capabilities.State.UNRESOLVED, "RAM kernel provisioning is UNRESOLVED");
        check(F501Capabilities.state(F501Capabilities.Capability.SECURITY_KEY_ALGORITHM_STATIC)
                == F501Capabilities.State.ESTABLISHED, "static sub_31382 algorithm is ESTABLISHED");
        check(F501Capabilities.state(F501Capabilities.Capability.SECURITY_KEY_ALGORITHM)
                == F501Capabilities.State.UNESTABLISHED, "live key usability remains UNESTABLISHED");
        check(F501Capabilities.state(F501Capabilities.Capability.SECURITY_SID_27_81_82)
                == F501Capabilities.State.UNESTABLISHED, "live 0x27 exchange remains UNESTABLISHED");
        check(F501Capabilities.state(F501Capabilities.Capability.BOOT_RAM_INTEGRITY_GATE)
                == F501Capabilities.State.UNESTABLISHED, "boot RAM integrity gate remains UNESTABLISHED");

        MockReaderTransport t = new MockReaderTransport(stock);
        t.open();
        FlashWorkflow wf = new FlashWorkflow(t, stock, 1000);
        expectFail(CapabilityUnavailableException.class, wf::run, "f501 programming fails closed");
        eq(FlashWorkflow.Stage.TARGET_IDENTIFICATION, wf.lastCompletedStage(),
                "last completed stage reported");
        check(wf.isAborted(), "workflow aborted after capability gate");
        eq(1, t.exchanges(), "only 10 FB sent; no 10 85/27/31/34 requests");

        ImageComparison rb = wf.readbackRange(0x4000, 0x80);
        check(rb.identical, "established read-back comparison succeeds via simulated transport");

        FlashWorkflow wf2 = new FlashWorkflow(t, stock, 1000);
        expectFail(F501FlashException.class,
                () -> wf2.transitionTo(FlashWorkflow.Stage.TRANSFER),
                "out-of-order stage transition aborts");
        check(wf2.isAborted(), "out-of-order transition sets aborted");

        FlashWorkflow wf3 = new FlashWorkflow(t, stock, 1000);
        expectFail(F501FlashException.class,
                () -> wf3.expectResponse(new byte[]{0x7F, 0x23, 0x31}, new byte[]{0x63}, "test"),
                "negative response aborts expectResponse");
        FlashWorkflow wf4 = new FlashWorkflow(t, stock, 1000);
        expectFail(F501FlashException.class,
                () -> wf4.expectResponse(null, new byte[]{0x63}, "test"),
                "missing response aborts expectResponse");
        FlashWorkflow wf5 = new FlashWorkflow(t, stock, 1000);
        expectFail(F501FlashException.class,
                () -> wf5.expectResponse(new byte[]{0x63, 0}, new byte[]{0x63}, "test"),
                "wrong length aborts expectResponse");
        t.close();
    }

    /**
     * Confirms Z21 application dispatcher table ROM[0x165F0..0x1662F] does not
     * register 0x11/0x34/0x36/0x37 (returns 0xFF -> NRC 0x11 serviceNotSupported)
     * and that offline workflow guards stay fail-closed.
     */
    private static void testUnregisteredApplicationSids(byte[] stock) throws Exception {
        final int sidTableBase = 0x165F0;
        int[] unregistered = {0x11, 0x34, 0x36, 0x37};
        for (int sid : unregistered) {
            eq(0xFF, stock[sidTableBase + sid] & 0xFF,
                    String.format("application SID 0x%02X is unregistered (0xFF) in ROM[0x165F0]", sid));
            MockReaderTransport t = new MockReaderTransport(stock);
            FlashWorkflow wf = new FlashWorkflow(t, stock, 1000);
            expectFail(F501FlashException.class,
                    () -> wf.expectResponse(new byte[]{0x7F, (byte) sid, 0x11},
                            new byte[]{(byte) (sid + 0x40)},
                            String.format("SID 0x%02X NRC 0x11", sid)),
                    String.format("NRC 0x11 for unregistered SID 0x%02X aborts workflow", sid));
            check(wf.isAborted(), String.format("workflow aborted on SID 0x%02X NRC 0x11", sid));
        }
        check(F501Capabilities.state(F501Capabilities.Capability.TRANSFER_SID_34_82)
                == F501Capabilities.State.UNESTABLISHED, "TRANSFER_SID_34_82 remains UNESTABLISHED");
        check(F501Capabilities.state(F501Capabilities.Capability.FINALIZE_SID_34_83)
                == F501Capabilities.State.UNESTABLISHED, "FINALIZE_SID_34_83 remains UNESTABLISHED");
        check((stock[sidTableBase + 0x23] & 0xFF) == 0x07, "SID 0x23 mapped to index 0x07");
        check((stock[sidTableBase + 0x10] & 0xFF) == 0x00, "SID 0x10 mapped to index 0x00");
        check((stock[sidTableBase + 0x27] & 0xFF) == 0x08, "SID 0x27 mapped to index 0x08");
        check((stock[sidTableBase + 0x31] & 0xFF) == 0x0B, "SID 0x31 mapped to index 0x0B");
    }

    private static void testIntegrationAndSave(byte[] stock, Path romPath) throws Exception {
        MockReaderTransport t = new MockReaderTransport(stock);
        t.open();
        F501RomReader.openReadSession(t, 1000);
        byte[] full = F501RomReader.readRange(t, 0, RomImage.EXPECTED_SIZE, 1000);
        t.close();
        check(Arrays.equals(stock, full), "full 1 MiB read-back via simulated transport matches stock");
        eq(RomImage.STOCK_SHA256, RomImage.sha256(full), "full read SHA-256 equals pinned stock hash");

        // Second independent full read (fresh transport) -> two-read comparison
        MockReaderTransport t2 = new MockReaderTransport(stock);
        t2.open();
        F501RomReader.openReadSession(t2, 1000);
        byte[] full2 = F501RomReader.readRange(t2, 0, RomImage.EXPECTED_SIZE, 1000);
        t2.close();
        check(Arrays.equals(full, full2), "two independent full 1 MiB reads are byte-identical");
        eq(RomImage.sha256(full), RomImage.sha256(full2), "two-read SHA-256 comparison matches");

        Path outBase = Paths.get("out", "test_full_read");
        F501RomReader.save(full, 0, RomImage.EXPECTED_SIZE, "mock", outBase);
        byte[] saved = Files.readAllBytes(Paths.get(outBase + ".bin"));
        check(Arrays.equals(full, saved), "saved .bin matches read bytes");
        String meta = new String(Files.readAllBytes(Paths.get(outBase + ".meta.json")), StandardCharsets.UTF_8);
        check(meta.contains("8CMCKRN5") && meta.contains(RomImage.STOCK_SHA256)
                && meta.contains("\"bytes_written\":1048576"), "metadata has target/range/count/hash");
    }

    /**
     * Offline verification of WO90385's statically extracted sub_31382
     * seed->key arithmetic (constant 0xC6E19CF0). Reference test vectors only;
     * no live 0x27 exchange or security-access capability is exposed.
     */
    private static void testStaticSeedKeyReference() {
        eq(0xD46F0000L, staticSub31382(0x00000000L), "sub_31382 vector seed 0x00000000");
        eq(0x6D075678L, staticSub31382(0x12345678L), "sub_31382 vector seed 0x12345678");
        eq(0x0D709CF0L, staticSub31382(0xC6E19CF0L), "sub_31382 vector seed 0xC6E19CF0");
        eq(0x2A19FFFFL, staticSub31382(0xFFFFFFFFL), "sub_31382 vector seed 0xFFFFFFFF");
    }

    private static long staticSub31382(long seed) {
        int seedHi = (int) ((seed >>> 16) & 0xFFFF);
        int seedLo = (int) (seed & 0xFFFF);
        int k = 0xC6E19CF0;
        int c0 = (k >>> 16) & 0xFFFF;
        // sub_3146C: c1 = low16(seed_hi ^ f4(seed_lo, c0))
        int t0 = (seedLo + c0) & 0xFFFF;
        long r2 = ((long) t0 << 2);
        long f4 = (r2 + (r2 >>> 16) + t0 - 1) & 0xFFFFFFFFL;
        int c1 = (seedHi ^ (int) f4) & 0xFFFF;
        // sub_3148E swaps [r15] and [r15+4]; sub_31498 uses seed_hi, seed_lo, c1
        int t = (seedHi + c1) & 0xFFFF;
        long u = ((long) t << 1);
        u = (u + (u >>> 16) + t - 1) & 0xFFFFFFFFL;
        int v = (int) (u & 0xFFFF);
        long w = (long) v << 4;
        int f1 = (v ^ (int) ((w + (w >>> 16)) & 0xFFFF)) & 0xFFFF;
        int kHi = (seedLo ^ f1) & 0xFFFF;
        return ((long) kHi << 16) | (seedLo & 0xFFFFL);
    }
}
