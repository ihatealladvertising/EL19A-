package f501flash;

import java.util.Collections;
import java.util.EnumMap;
import java.util.Map;

/**
 * Explicit f501 capability boundary. Unverified programming operations are
 * UNESTABLISHED or UNRESOLVED and must never be silently enabled by a default
 * configuration or by the existence of a RomRaider function.
 */
public final class F501Capabilities {
    public enum Capability {
        ISO_TP_DIAGNOSTIC_PATH,
        ROM_READ_SID_23,
        READ_SESSION_SID_10_FB,
        PROGRAMMING_SESSION_SID_10_85,
        SECURITY_SID_27_81_82,
        SECURITY_KEY_ALGORITHM,
        ERASE_SID_31_81,
        TRANSFER_SID_34_82,
        NCS_CODEC_AND_SCODE_COMPATIBILITY,
        ECU_VERIFY_SID_31_82,
        FINALIZE_SID_34_83,
        RAM_FLASH_KERNEL_PROVISIONING
    }

    public enum State {
        ESTABLISHED, UNESTABLISHED, UNRESOLVED
    }

    private static final Map<Capability, State> F501_STATE;
    private static final Map<Capability, String> EVIDENCE_NOTE;

    static {
        Map<Capability, State> s = new EnumMap<>(Capability.class);
        s.put(Capability.ISO_TP_DIAGNOSTIC_PATH, State.ESTABLISHED);
        s.put(Capability.ROM_READ_SID_23, State.ESTABLISHED);
        s.put(Capability.READ_SESSION_SID_10_FB, State.ESTABLISHED);
        s.put(Capability.PROGRAMMING_SESSION_SID_10_85, State.UNESTABLISHED);
        s.put(Capability.SECURITY_SID_27_81_82, State.UNESTABLISHED);
        s.put(Capability.SECURITY_KEY_ALGORITHM, State.UNRESOLVED);
        s.put(Capability.ERASE_SID_31_81, State.UNESTABLISHED);
        s.put(Capability.TRANSFER_SID_34_82, State.UNESTABLISHED);
        s.put(Capability.NCS_CODEC_AND_SCODE_COMPATIBILITY, State.UNESTABLISHED);
        s.put(Capability.ECU_VERIFY_SID_31_82, State.UNESTABLISHED);
        s.put(Capability.FINALIZE_SID_34_83, State.UNESTABLISHED);
        s.put(Capability.RAM_FLASH_KERNEL_PROVISIONING, State.UNRESOLVED);
        F501_STATE = Collections.unmodifiableMap(s);

        Map<Capability, String> n = new EnumMap<>(Capability.class);
        n.put(Capability.ISO_TP_DIAGNOSTIC_PATH,
                "sub_B437E (0xB437E) ISO-TP frame-type dispatch; 0x7E0 request / 0x7E8 response mailbox evidence (WO65108/WO65258), RX mailbox activation caveat remains");
        n.put(Capability.ROM_READ_SID_23,
                "0x23 handler matches six-byte address/length format, max 0x3F bytes/request, positive SID 0x63; executed WO90386 reader path");
        n.put(Capability.READ_SESSION_SID_10_FB,
                "0x10 FB read-session request present in RomRaider read path and f501 dispatcher");
        n.put(Capability.PROGRAMMING_SESSION_SID_10_85,
                "f501 behavior NOT established; RomRaider uds1085 is reference only");
        n.put(Capability.SECURITY_SID_27_81_82,
                "Not established as a usable programming exchange; no key algorithm");
        n.put(Capability.SECURITY_KEY_ALGORITHM, "Unknown; never guess or copy donor values");
        n.put(Capability.ERASE_SID_31_81,
                "Not established; 0x165F0 service table must be distinguished from 0x163A4 callback descriptor table");
        n.put(Capability.TRANSFER_SID_34_82,
                "Not established; 136-byte 0x34 0x82 layout is RomRaider reference dialect only");
        n.put(Capability.NCS_CODEC_AND_SCODE_COMPATIBILITY,
                "NcsCodec reproduces RomRaider behavior; f501 codec/SCode applicability unproven");
        n.put(Capability.ECU_VERIFY_SID_31_82, "Not established");
        n.put(Capability.FINALIZE_SID_34_83, "Not established");
        n.put(Capability.RAM_FLASH_KERNEL_PROVISIONING,
                "0x4B34 calls RAM-resident FFFF1820/FFFF1810 (WO65505); staging/provider unresolved (WO90382 closed bounded negative)");
        EVIDENCE_NOTE = Collections.unmodifiableMap(n);
    }

    private F501Capabilities() {
    }

    public static State state(Capability c) {
        return F501_STATE.get(c);
    }

    public static String note(Capability c) {
        return EVIDENCE_NOTE.get(c);
    }

    public static Map<Capability, State> all() {
        return F501_STATE;
    }

    public static boolean isEstablished(Capability c) {
        return F501_STATE.get(c) == State.ESTABLISHED;
    }
}
