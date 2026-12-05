# EL19A Snapshot Alias & Query Physical Domain Map (V1)

- **Target ROM:** `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **Snapshot Engine (`sub_20DCE`, `0x20DCE..0x212BC`):** 24 RAM-to-RAM block copies + 70 scalar mirrors
- **Proven Physical RAM Domains:** 35 primary/snapshot RAM cells anchored directly to OBD Mode 01 CAN/K-line handlers, Consult Mode 22, and `sub_34710` RPM divider chain
- **Resolved Map Axis Rows:** 58 rows across 21 unique maps (6 maps with BOTH X and Y physical domains proven)

## Key Proven Physical Chains
- **RPM Divider Chain (`sub_34710` -> `OBD 0x0C` @ `0xB9062`):** `U16[FFFF85DA]` (`12.5 RPM/LSB`) -> `sub_20DCE@0x20F08` -> `U16[FFFF85B2]`. Derived in `sub_34710`: `U16[FFFF85D4] -> U16[FFFF85AC]` (`3.125 RPM/LSB`) and `U8[FFFF85CC] -> U8[FFFF85A4]` (`50 RPM/LSB`, clamped 255). Combined with `sub_2344C` (`x4` in `sub_22BC0/22C38/22C78/22CB8`), uint8 RPM axes like `0x0E4BC` (`[8..128]`) scale cleanly as `x * 50 RPM = [400..6400 RPM]`. Combined with `sub_23494` (`x16` in `sub_22D68`), uint8 axes scale as `x * 200 RPM`.
- **Engine Load (`OBD 0x43` @ `0xB9AEE`):** `U8[FFFF84A4]` (`2 * U8 * 100 / 255 %`, approx `x * 0.78125%`, `128 = 100%`) -> `sub_20DCE@0x20E36` -> `U8[FFFF849A]`. Used directly (`x1` via `sub_233CC`) on Load axes `0x0E4AC`, `0x0E002`, `0x0E022`, `0x0E339`.
- **Temperatures (`OBD 0x05` / `0x0F`):** `U8[FFFF349E] -> U8[FFFF3442]` (ECT `A-40 degC`); `U8[FFFF99A4] -> U8[FFFF98EE]` (IAT `A-40 degC`).
- **Throttle / Pedal (`OBD 0x11 / 0x45 / 0x49`):** `U8[FFFF84BD] -> U8[FFFF84B6]` (TPS `%`); `U8[FFFF84BF] -> U8[FFFF84B8]` (rescaled `[10..180] -> [0..255]` in `sub_35570`); `U16[FFFF9932] -> U16[FFFF987C]` (APP1 `%`).
- **Reader Helper Matrix Orientation (`sub_231F8 / 23254 / 232D0`):** `R5 / axis1` is **Y (row index, multiplied by row stride `nx`)**, and `R6 / axis2` is **X (column index, `+1` inner stride)**.
