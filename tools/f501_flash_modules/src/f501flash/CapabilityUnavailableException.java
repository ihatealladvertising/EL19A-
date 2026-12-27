package f501flash;

/** Raised when an f501 programming capability is not established and must fail closed. */
public final class CapabilityUnavailableException extends Exception {
    private static final long serialVersionUID = 1L;

    public CapabilityUnavailableException(String message) {
        super(message);
    }
}
