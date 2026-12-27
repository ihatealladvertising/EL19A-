package f501flash;

/** Base checked exception for the isolated f501 flash-script foundation modules. */
public class F501FlashException extends Exception {
    private static final long serialVersionUID = 1L;

    public F501FlashException(String message) {
        super(message);
    }

    public F501FlashException(String message, Throwable cause) {
        super(message, cause);
    }
}
