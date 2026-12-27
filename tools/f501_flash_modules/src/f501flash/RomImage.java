package f501flash;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.List;

/**
 * ROM image validation, integrity metadata and comparison for the f501 target.
 *
 * Target identification uses only established fields: exact 1 MiB size, ECU
 * SH705822N, FID 8CMCKRN5 and the pinned stock SHA-256. A tuned image is
 * accepted as a valid f501-sized image when its size matches; its whole-file
 * SHA-256 will differ from stock by design. No invented identity signature or
 * address mapping is used.
 */
public final class RomImage {
    public static final int EXPECTED_SIZE = 0x100000;
    public static final String STOCK_SHA256 =
            "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a";
    public static final String TARGET_ID = "Nissan EL19A / MR18DE MT / SH705822N / FID 8CMCKRN5";
    public static final String IDENTITY_BASIS =
            "exact 1 MiB size + established ECU/FID metadata; no ROM byte signature asserted";

    private RomImage() {
    }

    public static final class Identity {
        public final int sizeBytes;
        public final String sha256;
        public final String md5;
        public final String targetId;
        public final boolean stockHashMatch;
        public final boolean sizeValid;
        public final String identityBasis;

        public Identity(int sizeBytes, String sha256, String md5) {
            this.sizeBytes = sizeBytes;
            this.sha256 = sha256;
            this.md5 = md5;
            this.targetId = TARGET_ID;
            this.stockHashMatch = STOCK_SHA256.equalsIgnoreCase(sha256);
            this.sizeValid = sizeBytes == EXPECTED_SIZE;
            this.identityBasis = IDENTITY_BASIS;
        }

        public boolean isStock() {
            return sizeValid && stockHashMatch;
        }
    }

    public static byte[] load(Path path) throws IOException {
        return Files.readAllBytes(path);
    }

    public static void validateSize(byte[] image) throws F501FlashException {
        if (image == null) {
            throw new F501FlashException("Image is null");
        }
        if (image.length != EXPECTED_SIZE) {
            throw new F501FlashException(String.format(
                    "Image size %d != required %d (0x%X) bytes for f501",
                    image.length, EXPECTED_SIZE, EXPECTED_SIZE));
        }
    }

    public static Identity identify(byte[] image) {
        if (image == null) {
            throw new IllegalArgumentException("Image is null");
        }
        return new Identity(image.length, sha256(image), md5(image));
    }

    public static String sha256(byte[] data) {
        return digest("SHA-256", data);
    }

    public static String md5(byte[] data) {
        return digest("MD5", data);
    }

    private static String digest(String algo, byte[] data) {
        try {
            MessageDigest md = MessageDigest.getInstance(algo);
            byte[] d = md.digest(data);
            StringBuilder sb = new StringBuilder(d.length * 2);
            for (byte b : d) {
                sb.append(String.format("%02x", b & 0xFF));
            }
            return sb.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("Missing digest algorithm " + algo, e);
        }
    }

    /** Compare two images byte-by-byte, reporting contiguous changed ranges. */
    public static ImageComparison compare(byte[] a, byte[] b) {
        if (a == null || b == null) {
            throw new IllegalArgumentException("Cannot compare null image");
        }
        int n = Math.min(a.length, b.length);
        int changed = 0;
        List<ImageComparison.Range> ranges = new ArrayList<>();
        List<Long> firstOffsets = new ArrayList<>();
        long runStart = -1;
        for (int i = 0; i < n; i++) {
            if (a[i] != b[i]) {
                changed++;
                if (runStart < 0) {
                    runStart = i;
                }
                if (firstOffsets.size() < 64) {
                    firstOffsets.add((long) i);
                }
            } else if (runStart >= 0) {
                ranges.add(new ImageComparison.Range(runStart, i - 1));
                runStart = -1;
            }
        }
        if (runStart >= 0) {
            ranges.add(new ImageComparison.Range(runStart, n - 1));
        }
        if (a.length != b.length) {
            ranges.add(new ImageComparison.Range(n, Math.max(a.length, b.length) - 1));
        }
        return new ImageComparison(a.length, b.length, n, changed, ranges, firstOffsets);
    }

    /** Verify a read-back against the intended image; fails clearly on incomplete/mismatch. */
    public static ImageComparison verifyReadback(byte[] intended, byte[] readback)
            throws F501FlashException {
        if (intended == null || readback == null) {
            throw new F501FlashException("Read-back verification received a null image");
        }
        ImageComparison cmp = compare(intended, readback);
        if (!cmp.identical) {
            throw new F501FlashException("Read-back verification failed: " + cmp.summary()
                    + (cmp.changedRanges.isEmpty() ? "" : "; first range " + cmp.changedRanges.get(0)));
        }
        return cmp;
    }

    public static String identityJson(Identity id) {
        return String.format(
                "{\"target_id\":\"%s\",\"size_bytes\":%d,\"size_valid\":%s,"
                        + "\"sha256\":\"%s\",\"md5\":\"%s\",\"stock_hash_match\":%s,"
                        + "\"identity_basis\":\"%s\"}",
                id.targetId, id.sizeBytes, id.sizeValid, id.sha256, id.md5,
                id.stockHashMatch, id.identityBasis);
    }
}
