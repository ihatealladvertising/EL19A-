package f501flash;

import static f501flash.F501Capabilities.Capability.*;

import f501read.F501ReadException;
import f501read.F501RomReader;
import f501read.F501Transport;
import f501read.F501ResponseValidator;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Small 9-stage workflow/state component for the eventual one-off f501 flash
 * script. Requests are sent only through the injected reader transport.
 *
 * For f501, stages 3-8 are UNESTABLISHED. run() fails closed at the first
 * unavailable capability BEFORE any transport request for that stage; it never
 * silently skips or continues after a failed/negative/missing response.
 */
public final class FlashWorkflow {
    public enum Stage {
        IMAGE_VALIDATION,
        TARGET_IDENTIFICATION,
        PROGRAMMING_SESSION_ENTRY,
        SECURITY_AUTHORIZATION,
        ERASE,
        TRANSFER,
        ECU_VERIFICATION,
        FINALIZATION,
        READBACK_COMPARISON
    }

    public static final class StagePlan {
        public final Stage stage;
        public final F501Capabilities.Capability requiredCapability;
        public final F501Capabilities.State state;
        public final String note;

        public StagePlan(Stage stage, F501Capabilities.Capability cap) {
            this.stage = stage;
            this.requiredCapability = cap;
            this.state = cap == null ? F501Capabilities.State.ESTABLISHED : F501Capabilities.state(cap);
            this.note = cap == null ? "target-established read/local operation" : F501Capabilities.note(cap);
        }
    }

    private final F501Transport transport;
    private final byte[] intendedImage;
    private final long timeoutMs;
    private Stage currentStage = null;
    private Stage lastCompletedStage = null;
    private boolean aborted;
    private String abortReason = "";

    public FlashWorkflow(F501Transport transport, byte[] intendedImage, long timeoutMs) {
        this.transport = transport;
        this.intendedImage = intendedImage;
        this.timeoutMs = timeoutMs;
    }

    public static List<StagePlan> plan() {
        List<StagePlan> out = new ArrayList<>();
        out.add(new StagePlan(Stage.IMAGE_VALIDATION, null));
        out.add(new StagePlan(Stage.TARGET_IDENTIFICATION, READ_SESSION_SID_10_FB));
        out.add(new StagePlan(Stage.PROGRAMMING_SESSION_ENTRY, PROGRAMMING_SESSION_SID_10_85));
        out.add(new StagePlan(Stage.SECURITY_AUTHORIZATION, SECURITY_SID_27_81_82));
        out.add(new StagePlan(Stage.ERASE, ERASE_SID_31_81));
        out.add(new StagePlan(Stage.TRANSFER, TRANSFER_SID_34_82));
        out.add(new StagePlan(Stage.ECU_VERIFICATION, ECU_VERIFY_SID_31_82));
        out.add(new StagePlan(Stage.FINALIZATION, FINALIZE_SID_34_83));
        out.add(new StagePlan(Stage.READBACK_COMPARISON, ROM_READ_SID_23));
        return Collections.unmodifiableList(out);
    }

    /** First stage that cannot be executed on f501; null if all are established. */
    public static Stage firstBlockedStage() {
        for (StagePlan p : plan()) {
            if (p.state != F501Capabilities.State.ESTABLISHED) {
                return p.stage;
            }
        }
        return null;
    }

    public Stage currentStage() {
        return currentStage;
    }

    public Stage lastCompletedStage() {
        return lastCompletedStage;
    }

    public boolean isAborted() {
        return aborted;
    }

    public String abortReason() {
        return abortReason;
    }

    /** Enforce strictly sequential stage transitions; abort if out of order. */
    public void transitionTo(Stage next) throws F501FlashException {
        int expectedOrdinal = (lastCompletedStage == null) ? 0 : lastCompletedStage.ordinal() + 1;
        if (next.ordinal() != expectedOrdinal) {
            abort("Unexpected stage transition: " + lastCompletedStage + " -> " + next
                    + " (expected " + Stage.values()[expectedOrdinal] + ")");
            throw new F501FlashException(abortReason);
        }
        currentStage = next;
    }

    public void abort(String reason) {
        aborted = true;
        abortReason = reason;
        currentStage = null;
    }

    private void complete(Stage stage) {
        lastCompletedStage = stage;
        currentStage = null;
    }

    /**
     * Execute stages in order. Stops at first unavailable capability or failed
     * response; lastCompletedStage reports the last verified stage.
     */
    public void run() throws F501FlashException, F501ReadException, CapabilityUnavailableException {
        if (aborted) {
            throw new F501FlashException("Workflow already aborted: " + abortReason);
        }
        // Stage 1: image validation
        transitionTo(Stage.IMAGE_VALIDATION);
        RomImage.validateSize(intendedImage);
        complete(Stage.IMAGE_VALIDATION);

        // Stage 2: target identification (established 0x10 FB read session + image metadata)
        transitionTo(Stage.TARGET_IDENTIFICATION);
        if (transport == null) {
            abort("No transport injected for target identification");
            throw new F501FlashException(abortReason);
        }
        transport.open();
        byte[] rsp = transport.exchange(new byte[]{0x10, (byte) 0xFB}, timeoutMs);
        F501ResponseValidator.validateSessionResponse(rsp);
        complete(Stage.TARGET_IDENTIFICATION);

        // Stages 3-8: fail closed on f501
        Stage blocked = firstBlockedStage();
        if (blocked != null && blocked.ordinal() >= Stage.PROGRAMMING_SESSION_ENTRY.ordinal()) {
            StagePlan p = plan().get(blocked.ordinal());
            abort("f501 capability " + p.requiredCapability + " is " + p.state
                    + "; refusing programming stage " + blocked + " (" + p.note + ")");
            throw new CapabilityUnavailableException(abortReason);
        }
        // Never reachable for f501; no active erase/write/transfer path exists.
        abort("Programming stages are not implemented for f501");
        throw new CapabilityUnavailableException(abortReason);
    }

    /** Standalone established read-back of a bounded range via 0x10 FB + 0x23. */
    public ImageComparison readbackRange(long start, int length) throws F501FlashException, F501ReadException {
        if (intendedImage == null || transport == null) {
            throw new F501FlashException("Read-back requires an intended image and a transport");
        }
        if (start < 0 || length < 1 || start + length > intendedImage.length) {
            throw new F501FlashException("Read-back range outside intended image");
        }
        F501ResponseValidator.validateSessionResponse(
                transport.exchange(new byte[]{0x10, (byte) 0xFB}, timeoutMs));
        byte[] actual = F501RomReader.readRange(transport, start, length, timeoutMs);
        byte[] expected = new byte[length];
        System.arraycopy(intendedImage, (int) start, expected, 0, length);
        return RomImage.compare(expected, actual);
    }

    /** Validate an exact expected response, otherwise abort with a clear reason. */
    public void expectResponse(byte[] actual, byte[] expected, String label) throws F501FlashException {
        if (actual == null || actual.length == 0) {
            abort("Missing response for " + label + " (timeout=" + timeoutMs + " ms)");
            throw new F501FlashException(abortReason);
        }
        if (actual[0] == F501ResponseValidator.SID_NEGATIVE) {
            abort("Negative response for " + label + ": "
                    + F501ResponseValidator.decodeNrc(actual));
            throw new F501FlashException(abortReason);
        }
        if (actual.length != expected.length) {
            abort("Response length mismatch for " + label + ": expected "
                    + expected.length + ", got " + actual.length);
            throw new F501FlashException(abortReason);
        }
        for (int i = 0; i < expected.length; i++) {
            if (actual[i] != expected[i]) {
                abort("Malformed response for " + label + " at byte " + i + ": expected "
                        + String.format("0x%02X", expected[i] & 0xFF) + ", got "
                        + String.format("0x%02X", actual[i] & 0xFF));
                throw new F501FlashException(abortReason);
            }
        }
    }
}
