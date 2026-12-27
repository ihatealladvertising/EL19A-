package f501read;

/** Clear, read-only failure for the EL19A f501 read/verify utility. */
public final class F501ReadException extends Exception {
    private static final long serialVersionUID = 1L;

    public F501ReadException(String message) {
        super(message);
    }

    public F501ReadException(String message, Throwable cause) {
        super(message, cause);
    }
}
