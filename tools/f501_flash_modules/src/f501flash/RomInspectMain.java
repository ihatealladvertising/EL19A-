package f501flash;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import javax.xml.parsers.DocumentBuilderFactory;
import org.w3c.dom.Element;
import org.w3c.dom.NodeList;

/**
 * Offline read-only ROM inspection and safety triage for f501 candidate images.
 * Validates size/hash, separates target identity from integrity, reports changed
 * ranges, flags protection-sensitive regions, and maps changed bytes onto the
 * pinned V23 XML definitions. Never connects to an ECU or writes any ROM.
 */
public final class RomInspectMain {
    private static final Object[][] RISK_REGIONS = {
        {0x00000, 0x04000, "boot/vector/RIPEMD-160 region"},
        {0x04000, 0x05000, "low ROM incl. 0x4B34 flash primitive"},
        {0x05FE0, 0x05FE4, "U32[0x5FE0] SCode-like constant"},
        {0x163A4, 0x16424, "0x163A4 callback descriptor table"},
        {0x165F0, 0x166F0, "0x165F0 service dispatch + 0x16670 pointers"},
        {0x2C2C0, 0x2C570, "sub_2C2C0 CAN diagnostic dispatcher"},
        {0x2FC6C, 0x2FE68, "sub_2FC6C 0x27 SecurityAccess state machine"},
        {0x30B2C, 0x30D00, "sub_30B2C 0x34 gate"},
        {0x31354, 0x31364, "sub_31354 halt trap"}
    };

    private static final class Def {
        final long addr;
        final int ext;
        final String name;
        Def(long addr, int ext, String name) { this.addr = addr; this.ext = ext; this.name = name; }
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.err.println("Usage: java -cp <cp> f501flash.RomInspectMain <candidate.bin> [stock.bin] [v23.xml]");
            System.exit(2);
        }
        Path candidate = Paths.get(args[0]);
        Path stock = args.length > 1 ? Paths.get(args[1]) : Paths.get("VERSA f501.bin");
        Path xml = args.length > 2 ? Paths.get(args[2])
                : Paths.get("CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml");

        byte[] cand = RomImage.load(candidate);
        byte[] ref = RomImage.load(stock);
        RomImage.Identity id = RomImage.identify(cand);
        System.out.println("=== OFFLINE f501 CANDIDATE INSPECTION (read-only, no ECU) ===");
        System.out.println("file         : " + candidate.toAbsolutePath());
        System.out.println("target_id    : " + id.targetId);
        System.out.printf("size         : %d (required %d, valid=%s)%n",
                id.sizeBytes, RomImage.EXPECTED_SIZE, id.sizeValid);
        System.out.println("sha256       : " + id.sha256);
        System.out.println("md5          : " + id.md5);
        System.out.println("stock_match  : " + id.isStock() + " (a tuned image MUST differ from stock hash)");
        System.out.println("identity_basis: " + id.identityBasis);

        if (!id.sizeValid) {
            System.out.println("VERDICT      : REJECT — not exactly 1 MiB (truncated/padded image)");
            return;
        }
        RomImage.validateSize(ref);
        ImageComparison cmp = RomImage.compare(ref, cand);
        System.out.println("diff_vs_stock: " + cmp.summary());
        System.out.println("changed_ranges (" + cmp.changedRanges.size() + "):");
        for (ImageComparison.Range r : cmp.changedRanges) {
            if (r.start > 0x20000) break; // print leading ranges; summary below gives total
            System.out.println("  " + r);
        }

        System.out.println("protection_sensitive_region_flags:");
        boolean flagged = false;
        for (Object[] reg : RISK_REGIONS) {
            int n = 0;
            long lo = Math.max(((Number) reg[0]).longValue(), 0);
            long hi = Math.min(((Number) reg[1]).longValue(), cand.length);
            for (long a = lo; a < hi; a++) {
                if (ref[(int) a] != cand[(int) a]) n++;
            }
            if (n > 0) {
                flagged = true;
                System.out.printf("  FLAG %-45s 0x%05X-0x%05X : %d changed bytes%n",
                        reg[2], ((Number) reg[0]).longValue(), ((Number) reg[1]).longValue() - 1, n);
            }
        }
        if (!flagged) {
            System.out.println("  none (all protection-sensitive windows identical to stock)");
        }

        List<Def> defs = loadDefs(xml);
        int[] hits = new int[defs.size()];
        long[] firstOff = new long[defs.size()];
        java.util.Arrays.fill(firstOff, -1);
        for (int i = 0; i < defs.size(); i++) {
            Def d = defs.get(i);
            long end = Math.min(d.addr + d.ext, cand.length);
            for (long a = d.addr; a < end; a++) {
                if (ref[(int) a] != cand[(int) a]) {
                    hits[i]++;
                    if (firstOff[i] < 0) firstOff[i] = a;
                }
            }
        }
        List<Integer> order = new ArrayList<>();
        for (int i = 0; i < defs.size(); i++) if (hits[i] > 0) order.add(i);
        order.sort(Comparator.comparingInt((Integer i) -> hits[i]).reversed());
        System.out.println("V23 definitions touched: " + order.size() + " of " + defs.size());
        for (int i : order.subList(0, Math.min(40, order.size()))) {
            Def d = defs.get(i);
            System.out.printf("  %4d B @ 0x%05X  %s%n", hits[i], firstOff[i], d.name);
        }
        System.out.println("VERDICT      : OFFLINE VALIDATION COMPLETE ONLY. NO-GO for flashing — "
                + "f501 10 85 / 31 81 / 34 xx / 31 82 / 34 83 and RAM kernel staging remain UNESTABLISHED/UNRESOLVED.");
    }

    private static List<Def> loadDefs(Path xml) throws Exception {
        if (!Files.exists(xml)) return new ArrayList<>();
        var dbf = DocumentBuilderFactory.newInstance();
        dbf.setFeature("http://apache.org/xml/features/nonvalidating/load-external-dtd", false);
        var doc = dbf.newDocumentBuilder().parse(xml.toFile());
        NodeList all = doc.getElementsByTagName("table");
        List<Def> out = new ArrayList<>();
        for (int i = 0; i < all.getLength(); i++) {
            Element e = (Element) all.item(i);
            String sa = e.getAttribute("storageaddress");
            if (sa == null || sa.isEmpty()) continue;
            String type = e.getAttribute("type");
            if ("X Axis".equals(type) || "Y Axis".equals(type)) continue;
            String st = e.getAttribute("storagetype");
            int w = "uint16".equals(st) || "int16".equals(st) ? 2 : 1;
            int sx = parseInt(e.getAttribute("sizex"), 1);
            int sy = parseInt(e.getAttribute("sizey"), 1);
            int ext = sx * sy * w;
            if (ext < 1) continue;
            out.add(new Def(Long.decode(sa), ext, e.getAttribute("name")));
        }
        return out;
    }

    private static int parseInt(String s, int def) {
        try { return s == null || s.isEmpty() ? def : Integer.decode(s); }
        catch (Exception e) { return def; }
    }
}
