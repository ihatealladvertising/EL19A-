# WO90228 — 43-Root (+ `0x0EDA0`) Reconciliation V30

**Status:** **IN_PROGRESS** (`RECORD_ONLY`; no ROM, LST, A2L, calibration XML, `reader_source.json`, `FINDINGS/`, or closed-WO edits).
**Companion matrix:** `EVIDENCE/EL19A_WO90228_43_ROOT_RECONCILIATION_V30.tsv` (all **44** rows matching `EVIDENCE/EL19A_WO90228_VECTOR_TRACE_V6_43_ROOT_REGISTER.tsv`).

## 1. Cohort Summary (`44/44` Rows Reconciled; `43/44` First-Consumer Closed)

Across V1–V29 plus newly verified SH-2 disassembly traces in V30 against the pinned EL19A LST (`SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`):

- **11 roots newly closed or corrected in V30:**
  - `0x0E800` (`0x46ABA`) — **Query Erratum Corrected:** Query is OBD PID `0x0D` VSS (`min(4*U8[FFFF1215], 255)` copied from `U8[FFFF8531]`), **not** PID `0x43` Load (`U8[FFFF860B]`); `U8[FFFF860B].bit3` only gates snapshot capture at `0x46980`. Result `U8[FFFF1214]` feeds `(U16[FFFF85AC] - U16[FFFF1372]) < U8[FFFF1214]` at `0x46AF0..0x46B62` -> `U8[FFFF1FDE]=100`, `U8[FFFF1DE2].bit0`, `U8[FFFF1E73].bit7`.
  - `0x0E904` (`0x87C4E`, axis `0x0FA62`) & `0x0E914` (`0x8822C`, axis `0x0FA82`) — Dynamic queries `U16[FFFF2724+2*r11]` and `U16[FFFF295E+2*r13]` both share producer `min((U8[FFFF85A9]*U16[FFFF8494])>>4, 0xFFFF)` (`0x87606..0x87638` and `0x881C4..0x88206`); outputs `U8[FFFF2715+r13]` and `U8[FFFF2716+r13]` feed immediate multiplies with `U16[FFFF23DA+2*r13]` / `U16[FFFF23DC+2*r13]` into `sub_223FC` (`0x87C88` / `0x88270`).
  - `0x0EDF0` (`0x3C776`) — `U8[FFFF84B8]` AN27 ECT -> `U8[FFFF138C]` (`0x3C780`) -> immediate consumer `0x3C784..0x3C7A2` (`* U8[FFFF1387] -> sub_223FC -> U8[FFFF1386]`) + external compare at `0x3DBD8`.
  - `0x0EFA4` (`0x40746`) — `min(U16[FFFF85AE]>>1, 255)` -> `U8[FFFF13EA]` (`0x4074E`) -> lower-clamp `4*U8[FFFF13EA]` into `U16[FFFF1014]` at `0x41066..0x41078`.
  - `0x0F062` (`0xAAAF0`) & `0x1033C` (`0x75C36`) — Joined in `sub_75BF8`: divides `(U16[FFFF8494]<<8) / 0x1033C(U8[FFFF85A9]<<8)`, divides `(load_ratio<<7) / U8[FFFF2998]` (`0x0F062` @ `0x75C54`), writes `U8[FFFF3478]` -> `sub_20DCE@0x21248 -> U8[FFFF341C]` (**CAN OBD PID `0x04` Calculated Engine Load**), supplementing `0x0F062`'s external evap reads at `0x9EA5E`/`0xA6050`.
  - `0x0F426` (`0x6E3E8`) — `U8[FFFF84B8]` AN27 ECT -> `U8[FFFF2BF6]` (`0x6E3F4`) -> immediate consumers `0x6E46E` and `0x6E4AC` via `sub_224D8` updating `FFFF3494.bit7` and `FFFF3493.bit1` (plus `FFFF3085`/`FFFF3031`).
  - `0x100BE` (`0x41240`) — `GBR=FFFF1054`; `U8[FFFF84B8]<<8` -> `U16[FFFF1878]` (`0x41248`) -> immediately read at `0x4125E` and summed with `0x100DE` -> `U16[FFFF109C]` (`0x41270`).
  - `0x10266` (`0x66D0E`) & `0x10D42` (`0x66D18`) — Both query `min(U16[FFFF1000]*0x51, 0xFFFF)` where `U16[FFFF1000]` comes from `sub_6F69E@0x6F884` (`U16[FFFF9878]` batch); store `U16[FFFF10F6]` / `U16[FFFF1486]` -> consumed at `0x66D48..0x66D64` interpolating `[FFFF929C]`/`[FFFF929E]`.
  - `0x12A0E` (`0x6808C`) — `GBR=FFFF1054`; `U8[FFFF84B8]<<8` -> `U16[FFFF1726]` (`0x68096`) -> immediately read at `0x680AE`, summed with `0x12A2E` (`U16[FFFF1728]=0`), stored `U16[FFFF172A]`, clamped vs `U16[FFFF10CA]` -> `U16[FFFF1736]`.
- **Previously closed V1–V29 rows reconciled into V30:** 32 rows (including `0x0DE6E` V27, `0x0E9FC` V25/V29, `0x0ECEE` V26, `0x0F072/0x0F082` V21, `0x0F256` WO90254/V23, `0x0F33E` V28, `0x0F38E` V4, `0x1064C` V5, `0x10A84` V6/V25, and V24 `sub_3470C` RPM lineage across `FFFF85A4/A8/A9`).
- **Explicitly deferred row (`1/44`):** `0x0E974` (`0x3BB1A/0x3C042/0x4130E -> FFFF1F0C/1F0D/1F0E`) remains under open `WO90141 V2` (`do not duplicate`).

## 2. Adjacent V6/Limiter & Residual Boundaries Keeping `WO90228` `IN_PROGRESS`

1. **`0x0E974` (`WO90141 V2`)** and **`0x0A272` (`WO90255`: `U16[FFFF1336]` / `U16[FFFF120A]`)** remain open under their dedicated child WOs.
2. **Terminal actuator & VSL limits:** Global hard rev-limit (`0x095D6=6550 RPM`, `0x095DE=6250 RPM` -> `sub_48024 -> FFFF1C70 -> DCNT8A..D`) and `0x0F0B2` lower-side cut vote (`U8[FFFF8531]*4 -> U16[FFFF1472]` 25 RPM/LSB -> `sub_47BB4 -> sub_48876`) are closed; the `0x08570=0xFF` VSL gate leaves the active high-side VSL actuator search open, alongside indirect readers of `U8[FFFF10CE]` (`0x0DE6E`) and `0x000001FA` (`0x0ECEE`).
3. **XML sync reminder:** `0x0E800` in future `V23+` XML updates should swap out the stale PID `0x43` (`U8[FFFF860B]`) description for the proven PID `0x0D` VSS (`min(4*U8[FFFF1215], 255)`) coordinate (`RECORD_ONLY`: no XML modified here).
