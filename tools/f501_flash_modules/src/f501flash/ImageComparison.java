package f501flash;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Result of comparing two ROM images (or a read-back against an intended image). */
public final class ImageComparison {
    public static final class Range {
        public final long start;
        public final long endInclusive;
        public final int length;

        public Range(long start, long endInclusive) {
            this.start = start;
            this.endInclusive = endInclusive;
            this.length = (int) (endInclusive - start + 1);
        }

        @Override
        public String toString() {
            return String.format("0x%06X-0x%06X (%d B)", start, endInclusive, length);
        }
    }

    public final int lengthA;
    public final int lengthB;
    public final int comparedBytes;
    public final int lengthMismatchBytes;
    public final int changedBytes;
    public final boolean identical;
    public final List<Range> changedRanges;
    public final List<Long> firstChangedOffsets;

    public ImageComparison(int lengthA, int lengthB, int comparedBytes, int changedBytes,
                           List<Range> ranges, List<Long> firstOffsets) {
        this.lengthA = lengthA;
        this.lengthB = lengthB;
        this.comparedBytes = comparedBytes;
        this.lengthMismatchBytes = Math.abs(lengthA - lengthB);
        this.changedBytes = changedBytes + this.lengthMismatchBytes;
        this.identical = this.lengthMismatchBytes == 0 && changedBytes == 0;
        this.changedRanges = Collections.unmodifiableList(new ArrayList<>(ranges));
        this.firstChangedOffsets = Collections.unmodifiableList(new ArrayList<>(firstOffsets));
    }

    public String summary() {
        return String.format("lengthA=%d lengthB=%d compared=%d changedBytes=%d ranges=%d identical=%s",
                lengthA, lengthB, comparedBytes, changedBytes, changedRanges.size(), identical);
    }

    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder(summary());
        for (Range r : changedRanges) {
            sb.append(System.lineSeparator()).append("  ").append(r);
        }
        return sb.toString();
    }
}
