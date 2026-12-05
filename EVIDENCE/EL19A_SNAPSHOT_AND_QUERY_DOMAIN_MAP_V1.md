# EL19A Snapshot Alias & Query Physical Domain Map (V1)

- **Target ROM:** `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **Snapshot Engine (`sub_20DCE`, `0x20DCE..0x212BC`):** 24 RAM-to-RAM block copies + 70 scalar mirrors
- **Resolved RAM cells:** 35 primary/snapshot cells; 29 have a physical engineering unit; six are raw or mixed/query-state domains, while FFFF85CC and FFFF85A4 are fixed-query state candidates after WO65638. Callback execution, alternate writers and snapshot freshness/order remain open.
- **Resolved Map Axis Rows:** 59 rows across 22 unique maps: 47 physical-domain rows, 8 fixed-query rows for FFFF85A4, and 4 raw/mixed rows. 12 maps have at least one physical-domain row; 4 have BOTH X and Y physical domains proven after the FFFF85A4 correction.

## Key Proven Physical Chains
- **RPM Divider Chain (`sub_3470C` -> `OBD 0x0C` @ `0xB9062`):** `U16[FFFF85DA]` (`12.5 RPM/LSB`) -> `sub_20DCE@0x20F08` -> `U16[FFFF85B2]` remains the supported RPM path. The separate `0x34798` writer to `U8[FFFF85CC]` is **constant 0xFF**, not `FFFF85DA >> 2`: `0x34792 mov r5,r6` is an unconditional branch delay slot and overwrites the calculated value. The same 40-byte snapshot copies `FFFF85CC` to `FFFF85A4` at offset +8; these are fixed-query candidates, not RPM domains. The x4/x16 helper multipliers apply only to their respective reader/query paths and do not restore RPM meaning to FFFF85A4.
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
