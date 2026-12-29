# EL19A Snapshot Alias & Query Physical Domain Map (V1)

- **Target ROM:** `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **Snapshot Engine (`sub_20DCE`, `0x20DCE..0x212BC`):** 24 RAM-to-RAM block copies + 70 scalar mirrors
- **Resolved RAM cells:** 35 primary/snapshot cells; 29 have a physical engineering unit; six are raw or mixed/query-state domains, while FFFF85CC and FFFF85A4 are fixed-query state candidates after WO65638. Callback execution, alternate writers and snapshot freshness/order remain open.
- **Resolved Map Axis Rows:** 59 rows across 22 unique maps: 47 physical-domain rows, 8 fixed-query rows for FFFF85A4, and 4 raw/mixed rows. 12 maps have at least one physical-domain row; 4 have BOTH X and Y physical domains proven after the FFFF85A4 correction.

## Key Proven Physical Chains
- **Diagnostic RPM display chain (`sub_3470C` -> OBD PID 0x0C @ `0xB9062`):** `U16[FFFF85DA]` -> `sub_20DCE@0x20F08` -> `U16[FFFF85B2]`. PID 0x0C multiplies by 50 and SAE decodes by /4, so the displayed axis conversion is `raw*12.5 RPM` and a ×4 breakpoint helper displays `x*50 RPM`. This is a target diagnostic display relationship; the physical timer-capture calibration remains unresolved. The separate `0x34798` writer to `U8[FFFF85CC]` is **constant 0xFF**, not `FFFF85DA >> 2`: `0x34792 mov r5,r6` is an unconditional branch delay slot and overwrites the calculated value. The same 40-byte snapshot copies `FFFF85CC` to `FFFF85A4` at offset +8; these are fixed-query candidates, not RPM domains. The separate `FFFF85D4` path is `U16[FFFF8596]>>5`; `FFFF85AC` is its snapshot mirror via `sub_20DCE` → `sub_21FFC` (source FFFF85C4, dest FFFF859C, length 0x28). WO65099/WO65092 show `FFFF8596` is reciprocal timer-rate-derived from `FFFF85E4`, with hardware timebase/event identity unresolved. Do not label `FFFF85D4` or `FFFF85AC` as 3.125 RPM/count. The x4/x16 helper multipliers apply only to their respective reader/query paths and do not restore RPM meaning to FFFF85A4 or FFFF85AC.
- **Engine Load (`OBD 0x43` @ `0xB9AEE`):** `U8[FFFF84A4]` (`2 * U8 * 100 / 255 %`, approx `x * 0.78125%`, `128 = 100%`) -> `sub_20DCE@0x20E36` -> `U8[FFFF849A]`. Used directly (`x1` via `sub_233CC`) on Load axes `0x0E4AC`, `0x0E002`, `0x0E022`, `0x0E339`.
- **Temperatures (`OBD 0x05` / `0x0F`):** `U8[FFFF349E] -> U8[FFFF3442]` (ECT `A-40 degC`); `U8[FFFF99A4] -> U8[FFFF98EE]` (IAT `A-40 degC`).
- **Throttle / Pedal (`OBD 0x11 / 0x45 / 0x49`):** `U8[FFFF84BD] -> U8[FFFF84B6]` (TPS `%`); `U8[FFFF84BF] -> U8[FFFF84B8]` (rescaled `[10..180] -> [0..255]` in `sub_35570`); `U16[FFFF9932] -> U16[FFFF987C]` (APP1 `%`).
- **Reader Helper Matrix Orientation (`sub_231F8 / 23254 / 232D0`):** `R5 / axis1` is **Y (row index, multiplied by row stride `nx`)**, and `R6 / axis2` is **X (column index, `+1` inner stride)**.


## Erratum — FFFF85A4 / FFFF85CC RPM false promotion (2026-12-05)

The prior V1 text and JSON incorrectly assigned `raw * 50 RPM` to `U8[FFFF85CC]` and its snapshot mirror `U8[FFFF85A4]`. This is superseded by exact instruction-level evidence:

- WO65626 resolves `0x34798 C0 38` under `GBR=FFFF8594` to `U8[FFFF85CC]`.
- WO65638 proves the candidate `U16[FFFF85CE] >> 5` is overwritten. `0x34792 mov r5,r6` is the delay slot of `0x34790 bf loc_34794`, executes on both paths, and forces `r6=0xFF`; `0x34798` stores that constant byte.
- WO65103 proves `sub_20DCE` copies 40 bytes from `FFFF85C4` to `FFFF859C` at `0x20F08`; source offset +8 (`FFFF85CC`) maps to destination offset +8 (`FFFF85A4`).

All eight `resolved_register_axis_rows` that query `FFFF85A4` have therefore been reclassified as fixed-query candidates, not RPM. Affected map/dimensions: `0xA0E2 Y`, `0xADF2 Y`, `0xAFF2 X/Y`, `0xB012 Y`, `0xB112 Y`, `0xB212 Y`, and `0xAF72 X`. The map axes remain raw ROM breakpoints. This does not prove every runtime read always sees 0xFF: callback conditions, alternate writers and snapshot freshness/order remain open.

The supported RPM paths through `FFFF85DA` and its exact `FFFF85B2` mirror are unchanged. The corrected JSON now distinguishes physical-domain axis rows from fixed-query and raw/mixed rows. See `EVIDENCE/EL19A_85A4_QUERY_CONSTANT_RECONCILIATION_V1.tsv` for the eight row-level records.


## Helper-axis profile erratum — sub_22D68 / sub_230E8 (2026-12-05)

The helper-axis contract in the accompanying JSON has been corrected after direct LST inspection. The earlier `sub_22D68` X/Y multiplier labels were reversed.

- `sub_22D68` at `0x22D68`: R5 is the first/X axis pointer and is passed to `sub_23494`, whose UBYTE breakpoint comparison performs `×16`; R6 is the second/Y axis pointer and is passed to `sub_2340C`, whose UWORD breakpoint comparison is `×1`.
- Target callsites load X=`0x0E2C9` into R5 and Y=`0x0FEC0` into R6 (e.g. `0x6614A–0x66150`, `0x6B6D6–0x6B6E0`). REC-000021 / WO65131 independently pin the map's X/Y geometry.
- The `sub_230E8` trust-twin has the same pointer/element-width ordering: R5/X UBYTE through `sub_2364C` ×16; R6/Y UWORD through `sub_2360C` ×1. Its callers load X=`0x128AE`, Y=`0x129EE`.

The corrected helper contracts are:
- `sub_22D68`: X ×16; Y ×1.
- `sub_230E8`: X ×16; Y ×1.

This corrects only the helper multiplier/axis-role profile. It does not resolve all query sources. At `0x6B6E0`, R7 is loaded from `U16[FFFF859C+0x10]` (= `FFFF85AC`), a raw timer/counter-derived query coordinate with physical units unresolved. The helper's ×16 is a query-coordinate transform only; it does not establish an RPM or other physical scale. Other callsites and stack query arguments remain under WO90091. Source: annotated LST lines 26269–26295, 26847–26864, 27649–27680, 27690–27720; WO65131; WO65293; REC-000021.


## Erratum — FFFF85AC / FFFF85D4 are timer-rate-derived, not RPM (2026-12-05)

The previous V1 record labelled `FFFF85D4` and its snapshot mirror `FFFF85AC` as `raw*3.125 RPM`. This was an unsupported conversion and is superseded by WO65099 and WO65092:

- At `0x3475C`, `loc_3470C` stores `U16[FFFF8596] >> 5` to `FFFF85D4`: after shifting right four into R13, it executes one additional `shlr` at 0x34758.
- The `sub_20DCE` 0x28-byte copy call to `sub_21FFC` at 0x20F08 uses source FFFF85C4 and destination FFFF859C; source offset +0x10 (FFFF85D4) maps to destination offset +0x10 (FFFF85AC).
- `FFFF8596` is derived from the timer-capture delta `FFFF85E4` through a reciprocal calculation with numerator 48,000,000. The hardware timebase/event identity and conversion to RPM are not proven. WO65099 explicitly says not to assume RPM.

The `0xBB56 Y` view and `0x0CD56 X` callsite `0x6B6E0` therefore use a **raw timer-rate-derived query coordinate**. For `0x0CD56 X`, the helper multiplier ×16 is supported, so display the axis as `stored*16 raw timer-rate units`; do not display `x*50 RPM`. The separate `FFFF85DA/FFFF85B2` PID 0x0C diagnostic display path remains distinct and is not evidence for the physical scale of `FFFF85AC`.

Source pins: WO65099 blob `f3fe185e059e0877cd92405905c99ffa08457cf5`; WO65092 blob `5427dede8ee9b81d131a4c4bc95d0cf75244e41d`.


## WO90091 helper-profile erratum — 2026-12-05

The earlier helper-axis profile paragraph and same-day X/Y correction are superseded. Exact sub_22D68 row-major indexing proves that R5 is the Y/row axis and R6 is the X/column axis: CD56 Y=0x0E2C9 uses sub_23494 UBYTE×16; CD56 X=0x0FEC0 uses sub_2340C UWORD×1. The matching-shape 11FC4 trust reader uses Y=0x128AE / R5 / sub_2364C UBYTE×16 and X=0x129EE / R6 / sub_2360C UWORD×1. See EVIDENCE/EL19A_CD56_AXIS_QUERY_RECONCILIATION_V2.md and map_axis_register_v2.tsv, map_reader_query_register_v2.tsv, map_axis_vectors_v2.jsonl, and EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V2.tsv. V1 inputs are retained; V2 is the corrected successor.

## Trust-reader helper proof addendum — 2026-12-05

sub_230E8 is now directly traced in the pinned target listing: it passes R5 to sub_2364C (UBYTE×16), R6 to sub_2360C (UWORD×1), then sends the first result to the row offset and the second to the column offset at loc_235B0. Therefore the 11FC4 trust placement has Y=0x128AE/R5/×16 and X=0x129EE/R6/×1. This is direct target helper/indexing evidence, not merely a same-shape donor or reader analogy. All five trust callsites and their R7/stack operands are recorded in EVIDENCE/EL19A_CD56_AXIS_QUERY_RECONCILIATION_V2.tsv.


## WO90091 final dimension/query correction — 2026-12-05

The earlier WO90089/WO90090 prose describing the 0x6B6E0 FFFF85AC query as an X-axis view is superseded. The exact sub_22D68 indexing proof places R7 on the first R5 search, which is the row/Y axis. Thus 0x6B6E0 is a Y query for axis 0x0E2C9, whose stored breakpoints are compared ×16. FFFF85AC remains timer/counter-derived with engineering units unresolved; do not infer RPM or any physical conversion. The previous sentence assigning X=0x0FEC0 to this query was wrong; X=0x0FEC0 is the second R6 column axis and is compared ×1. See EVIDENCE/EL19A_CD56_AXIS_QUERY_RECONCILIATION_V2.md/.tsv and the corrected V2 axis/query registers and crosswalk.
