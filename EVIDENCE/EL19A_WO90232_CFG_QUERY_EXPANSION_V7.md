# WO90232 — CFG & Query Lineage Expansion V7

**Status:** **IN_PROGRESS** (`RECORD_ONLY`; no ROM, LST, A2L, calibration XML, `reader_source.json`, `WO90247`, or closed-WO edits).
**Companion matrix:** `EVIDENCE/EL19A_WO90232_CFG_QUERY_EXPANSION_V7.tsv` (19 resolved target tables/roots).

## 1. Key Target-Side SH-2 Resolutions (V7)

1. **`0x0C0D6` (`16x16 uint16`, one of 15 `EL19A != EL13A` differing raw-axis roots):**
   - Sole caller `sub_A91C0 @ 0x0A91E8 -> sub_A95BA`: X axis `0x0FBF0` receives `extu.w(U16[0xFFFF85B2])` (`@(0x16, FFFF859C)` = **12.5 RPM/LSB**), Y axis `0x0FB02` receives `U16[0xFFFF8494]`, zero-gate `R6 = U8[0xFFFF1C70]` (cylinder-cut mask).
   - Stores `U16[0xFFFF2936]` (`0xFFFF2150 + 0x7E6` @ `0xA95E2`, forced `0` when `U8[FFFF1C70] != 0`).
   - Downstream consumer `0xA924A..0xA927A -> sub_A9580` computes `(U16[FFFF2936] * ((U8[FFFF2934] * U16[FFFF293A]) / 20)) / 100 -> U32[0xFFFF2930]`, then `sub_A953A` writes `U32[FFFF2930] - U32[FFFF293C] -> U32[0xFFFF2434]` (`+0x2E4`).
2. **`0x0E800` (`0x046ABA`) — Query Erratum Corrected (`PID 0x0D VSS`, not `PID 0x43 Load`):**
   - `U8[0xFFFF860B].bit3` only gates snapshot capture at `0x46980`, which copies `U16[FFFF85AC] -> U16[FFFF1372]` and `U8[0xFFFF8531]` (`0xFFFF84D4 + 0x5D`, PID `0x0D` VSS `2 km/h/LSB`) `-> U8[0xFFFF1215]` (`0x4699A..0x469A0`).
   - `0x46AA0..0x46ABC` evaluates `sub_22E10` with `min(4*U8[FFFF1215], 255)` (`0.5 km/h` per query LSB) and stores `U8[FFFF1214]`.
   - Consumer `0x46AF0..0x46B62` compares `(U16[FFFF85AC] - U16[FFFF1372]) < U8[FFFF1214]`, setting `U8[FFFF1FDE]=100`, `U8[FFFF1DE2].bit0`, and `U8[FFFF1E73].bit7`.
3. **`U16[0xFFFF9878]` 11-Table Batch Producer & Consumer Closure (`0x09F7E`, `0x10206`, `0x10226`, `0x10246`, `0x10CC2`, `0x10CE2`, `0x12A4E`, `0x12A6E`, `0x12A8E`, `0x12D18`, `0x12D38`):**
   - **Producer (`0x0651A8..0x065242` -> `sub_20DCE @ 0x020F40..0x020F48`):** Computes `U16[0xFFFF992E] = max(min((min(max(U16[FFFF9858]-ROM_U16[0x942E]-6, 0), limit) * 0x320) / ROM_U16[0x91B4], 0xFFFF), min_floor)` (`limit = ROM_U8[0x8380]` if `FFFF1E47.bit3` else `0x71A`, `min_floor = 0x3E8` or `0x320`); `sub_20DCE` snapshots `0xFFFF9916 -> 0xFFFF9860`, mapping `U16[FFFF992E] -> U16[0xFFFF9878]`. Companion `U16[FFFF992C]` feeds the `0x0B622` path.
   - **Consumers (`sub_6F69E` & `sub_6F8EC`), gated by `U8[0xFFFF1E13].bit3` (`@(0x7A, FFFF1D99)`):**
     - `sub_6F69E`: selects `0x10CC2`/`0x10CE2` (`bit3=1`) or `0x10206`/`0x10226` (`bit3=0`) on `0x109B4` -> `U16[FFFF2B4E]`/`U16[FFFF2B50]` -> blends by `U16[FFFF28E6]` (`0x0C3D6`) -> `U16[FFFF2286]` -> scales by `0x10246` (`U16[FFFF29AC]`) or `0x8000` -> `sub_21AC0((val*0x2D7+0x49), ...)` -> **`U16[0xFFFF1000]`** (`0x6F882..0x6F884`), feeding `0x0C756`, `0x10266`, and `0x10D42`.
     - `sub_6F8EC`: selects `0x12D18`/`0x12D38` (`bit3=1`) or `0x12A4E`/`0x12A6E` (`bit3=0`) on `0x12C3E` -> blends -> `U16[FFFF2C76]` -> scales by `0x12A8E` (`U16[FFFF2C8E]`) -> `U16[FFFF2C78]`.
4. **Paired Dynamic Lookup Pair `0x0E904` (`0x087C4E`, axis `0x0FA62`) & `0x0E914` (`0x08822C`, axis `0x0FA82`):**
   - Both receive `min((U8[0xFFFF85A9]*U16[0xFFFF8494])>>4, 0xFFFF)` (`0x087606..0x087638` -> `U16[FFFF2724+2*r11]`; `0x0881C4..0x088206` -> `U16[FFFF295E+2*r13]`), store `U8[FFFF2715+r13]` / `U8[FFFF2716+r13]`, and immediately multiply by `U16[FFFF23DA+2*r13]` / `U16[FFFF23DC+2*r13]` -> `sub_223FC`.
5. **OBD PID `0x04` Load Join (`0x0F062` + `0x1033C`) & ECT Curves (`0x100BE`, `0x12A0E`):**
   - `sub_75BF8` divides `(U16[FFFF8494]<<8)/0x1033C(U8[FFFF85A9]<<8)`, divides `(load_ratio<<7)/U8[FFFF2998]` (`0x0F062` @ `0x75C54`), and writes `U8[FFFF3478] -> U8[FFFF341C]` (**PID `0x04` Calculated Engine Load**).
   - `0x100BE` (`U16[FFFF1878]`) immediately feeds `+ 0x100DE -> U16[FFFF109C]`; `0x12A0E` (`U16[FFFF1726]`) immediately feeds `+ 0x12A2E(0) -> U16[FFFF172A] -> clamp vs U16[FFFF10CA] -> U16[FFFF1736]`.

## 2. Open Boundaries (`WO90232` Remains `IN_PROGRESS`)

- Remaining `UNRESOLVED_ADJUDICATION_QUEUE_V1` tables (14 remaining `EL19A != EL13A` raw-axis roots + remaining unresolved-query non-constant tables across `WO90271`–`WO90275`), the 158-axis Population B denominator, and Population A bidirectional closure keep `WO90232` `IN_PROGRESS`.
- `U16[FFFF8494]` underlying physical Tp/load unit conversion, `U16[FFFF9858]` physical domain upstream of `U16[FFFF9878]`, and XML promotion await a dedicated schema/XML turn (`WO90247` remains untouched).
