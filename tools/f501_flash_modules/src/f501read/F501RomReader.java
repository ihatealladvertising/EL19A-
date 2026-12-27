package f501read;

import f501flash.FlashWorkflow;
import f501flash.ImageComparison;
import f501flash.RomImage;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.List;

/**
 * Read-only f501 ROM reader/verifier. Preserves the executed WO90386 reader
 * behavior (RomRaider TestJ2534NCS "r 0 0x100000": 10 FB read session, 0x23
 * reads in <= 0x3F chunks, CAN 0x7E0 -> 0x7E8, ISO15765_FRAME_PAD) while adding
 * strict response validation, exact payload extraction, metadata and compare.
 *
 * Note: TestJ2534NCS's example r-loop copies response[5..] = SID + 4-byte
 * address echo + data (5 extra bytes per chunk). This reader validates SID
 * 0x63 and the echoed address, and writes ONLY the data bytes after the echo.
 */
public final class F501RomReader {
    private static final Path DEFAULT_ROM = Paths.get("VERSA f501.bin");
    private static final byte[] SESSION_READ = {0x10, (byte) 0xFB};

    private F501RomReader() {
    }

    public static void openReadSession(F501Transport transport, long timeoutMs) throws F501ReadException {
        F501ResponseValidator.validateSessionResponse(transport.exchange(SESSION_READ, timeoutMs));
    }

    public static byte[] readRange(F501Transport transport, long start, int length, long timeoutMs)
            throws F501ReadException {
        List<F501Chunker.Chunk> chunks = F501Chunker.plan(start, length);
        byte[] out = new byte[length];
        int offset = 0;
        for (F501Chunker.Chunk c : chunks) {
            byte[] req = F501Chunker.encodeReadParams(c.address, c.length);
            byte[] rsp = transport.exchange(req, timeoutMs);
            byte[] data = F501ResponseValidator.validateReadResponse(rsp, c.address, c.length);
            System.arraycopy(data, 0, out, offset, c.length);
            offset += c.length;
        }
        return out;
    }

    public static void save(byte[] data, long start, int readLength, String transportName,
                            Path outBase) throws IOException {
        Path bin = Paths.get(outBase.toString() + ".bin");
        Path meta = Paths.get(outBase.toString() + ".meta.json");
        if (bin.getParent() != null) {
            Files.createDirectories(bin.getParent());
        }
        Files.write(bin, data);
        String json = String.format(
                "{\"target_id\":\"%s\",\"requested_start\":%d,\"requested_length\":%d,"
                        + "\"bytes_written\":%d,\"sha256\":\"%s\",\"transport\":\"%s\","
                        + "\"session\":\"10 FB\",\"service\":\"0x23\",\"max_chunk\":63}",
                RomImage.TARGET_ID, start, readLength, data.length,
                RomImage.sha256(data), transportName.replace("\"", "'"));
        Files.write(meta, json.getBytes(StandardCharsets.UTF_8));
    }

    public static void main(String[] args) throws Exception {
        String transportKind = "mock";
        String j2534Dll = "";
        Path romPath = DEFAULT_ROM;
        Path outBase = null;
        Path comparePath = null;
        long start = 0;
        int length = -1;
        long timeout = 1000L;
        boolean planOnly = false;
        boolean simulate = false;

        for (int i = 0; i < args.length; i++) {
            String a = args[i];
            switch (a) {
                case "--transport": j2534Dll = ""; transportKind = need(args, ++i, a); break;
                case "--j2534-dll": j2534Dll = need(args, ++i, a); break;
                case "--rom": romPath = Paths.get(need(args, ++i, a)); break;
                case "--out": outBase = Paths.get(need(args, ++i, a)); break;
                case "--compare": comparePath = Paths.get(need(args, ++i, a)); break;
                case "--timeout": timeout = Long.parseLong(need(args, ++i, a)); break;
                case "--full": start = 0; length = RomImage.EXPECTED_SIZE; break;
                case "--range": {
                    String[] parts = need(args, ++i, a).split(":");
                    if (parts.length != 2) {
                        throw new IllegalArgumentException("--range expects START:LENGTH");
                    }
                    start = parseNum(parts[0]);
                    length = (int) parseNum(parts[1]);
                    break;
                }
                case "--plan": planOnly = true; break;
                case "--simulate": simulate = true; break;
                default: throw new IllegalArgumentException("Unknown option: " + a);
            }
        }

        if (planOnly) {
            for (FlashWorkflow.StagePlan p : FlashWorkflow.plan()) {
                System.out.printf("  %-24s cap=%-42s state=%s%n",
                        p.stage, p.requiredCapability, p.state);
            }
            System.out.println("First blocked f501 stage: " + FlashWorkflow.firstBlockedStage());
            return;
        }
        if (length < 0) {
            throw new IllegalArgumentException("Specify --full or --range START:LENGTH");
        }
        if ("j2534".equalsIgnoreCase(transportKind) && j2534Dll.isEmpty()) {
            throw new IllegalArgumentException("--transport j2534 requires --j2534-dll <path>");
        }

        byte[] reference = Files.readAllBytes(romPath);
        RomImage.validateSize(reference);
        byte[] image;
        try (F501Transport transport = "j2534".equalsIgnoreCase(transportKind)
                ? new J2534ReaderTransport(j2534Dll)
                : new MockReaderTransport(reference, MockReaderTransport.Fault.NONE)) {
            transport.open();
            System.out.println("Transport: " + transport.describe());
            if (simulate) {
                FlashWorkflow wf = new FlashWorkflow(transport, reference, timeout);
                try {
                    wf.run();
                } catch (f501flash.CapabilityUnavailableException expected) {
                    System.out.println("Fail-closed at " + FlashWorkflow.firstBlockedStage()
                            + "; last completed stage = " + wf.lastCompletedStage());
                    System.out.println("Reason: " + wf.abortReason());
                    ImageComparison simCmp = wf.readbackRange(start, length);
                    System.out.println("Established read-back check: " + simCmp.summary());
                }
                return;
            }
            openReadSession(transport, timeout);
            image = readRange(transport, start, length, timeout);
        }
        if (outBase != null) {
            save(image, start, length, transportKind, outBase);
            System.out.println("Saved " + outBase + ".bin (" + image.length
                    + " B, sha256=" + RomImage.sha256(image) + ")");
        }
        if (comparePath != null) {
            byte[] expected = Files.readAllBytes(comparePath);
            if (expected.length == RomImage.EXPECTED_SIZE && length < RomImage.EXPECTED_SIZE) {
                byte[] slice = new byte[length];
                System.arraycopy(expected, (int) start, slice, 0, length);
                System.out.println(String.format("Comparison (range 0x%X + %d vs reference): %s",
                        start, length, RomImage.compare(slice, image)));
            } else {
                System.out.println("Comparison: " + RomImage.compare(expected, image));
            }
        }
    }

    private static String need(String[] args, int idx, String opt) {
        if (idx >= args.length) {
            throw new IllegalArgumentException("Missing value for " + opt);
        }
        return args[idx];
    }

    private static long parseNum(String s) {
        String t = s.trim();
        if (t.toLowerCase().startsWith("0x")) {
            return Long.parseLong(t.substring(2), 16);
        }
        return Long.parseLong(t);
    }
}
