# EL19A Z21 SID-Index Lookup & Z17 Gap Code Verification — 2026-12-28

**Disposition:** RECORD_ONLY; read-only architectural cartography.  
**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Scope:** closes the `0x165F0` service-index lookup discriminator from `EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V2_2026-12-28.md` and classifies the three unassigned Z17 gaps (`0x0A4E30–0x0A5090`, `0x0A8E00–0x0A9700`, `0x0AB050–0x0ABD58`). No security-access key extraction, SCode/encryption analysis, or live ECU communication.

## 1. Z21 HCAN1 / ISO-TP Dispatcher (`sub_B437E`, `0xB4A14–0xB4A44`)

`sub_B437E` (`0xB437E..0xB440C`) validates `U8[FFFF3B88 + 0x15] == 0` and `DLC == 8`, then dispatches on the ISO-TP PCI upper nibble (`0x00` SF → `0xB4674`, `0x10` FF → `0xB45DE`, `0x20` CF → `0xB4474`, `0x30` FC → `0xB43C2`).

At `0xB4A14–0xB4A44`, the incoming diagnostic SID byte (`@r10`) indexes two 64-byte ROM lookup tables:

- **`ROM[0x165F0..0x1662F]`** — SIDs `0x00..0x3F`
- **`ROM[0x16630..0x1666F]`** — SIDs `0x80..0xBF` (`add #-128, r2` at `0xB4A1C`)

If the looked-up entry is `0xFF`, the dispatcher rejects the request with **NRC `0x11` (`serviceNotSupported`)** (`mov #0x11, r6` at `0xB4A44`). Otherwise, it stores the resolved service index to `U8[FFFF3B88 + 1]` (`0xFFFF3B89`).

### Complete registered SID inventory (23 entries)

| SID | Index | Family |
|---|---|---|
| `0x01`–`0x04`, `0x06`–`0x09` | `0x0F`–`0x16` | OBD-II Modes |
| `0x10` | `0x00` | DiagnosticSessionControl |
| `0x12` | `0x02` | ReadFreezeFrameData |
| `0x14` | `0x03` | ClearDiagnosticInformation |
| `0x17` | `0x04` | ReadStatusOfDTC |
| `0x21` | `0x05` | ReadDataByLocalIdentifier |
| `0x22` | `0x06` | ReadDataByCommonIdentifier |
| `0x23` | `0x07` | ReadMemoryByAddress |
| `0x27` | `0x08` | SecurityAccess (registered; key algorithm out of scope / unresolved) |
| `0x2C` | `0x09` | DynamicallyDefineLocalIdentifier |
| `0x30` | `0x0A` | InputOutputControlByLocalIdentifier |
| `0x31` | `0x0B` | StartRoutineByLocalIdentifier |
| `0x32` | `0x0C` | StopRoutineByLocalIdentifier |
| `0x3B` | `0x0D` | WriteDataByLocalIdentifier |
| `0x3E` | `0x0E` | TesterPresent |
| `0xA0` | `0x17` | Vendor-specific (`0x16630 + 0x20`) |

### Safety confirmation for `tools/f501_flash_modules`

In the normal EL19A application dispatcher:

- **`0x11`, `0x34`, `0x36`, and `0x37` all map to `0xFF` → NRC `0x11` (`serviceNotSupported`).**
- This confirms `F501Capabilities` must keep `TRANSFER_SID_34_82` and `FINALIZE_SID_34_83` marked `UNESTABLISHED` / fail-closed rather than attempting RomRaider's `0x34` sequence against the application image.
- `0x165F0`/`0x16630` is strictly a **SID-to-service-index byte map**, distinct from the `0x163A4`/`0x163B0` 24-byte-stride callback/descriptor structures.

## 2. Z17 Unassigned Gaps — All Three Are Executable SH-2 Code

Direct inspection of `VERSA f501.bin` confirms none of the three Z17 gaps is `0xFF`/`0x00` padding:

| Gap | Range | Size | `0xFF` / `0x00` | First 8 bytes | Literal-pool / anchor summary |
|---|---|---:|---:|---|---|
| Gap 1 | `0x0A4E30–0x0A5090` | `608 B` | `23` / `41` | `43 0B 00 09 A0 22 00 09` (`jsr @r3; nop; bra`) | Calls/links `0xA0690`; refs `0x84A9/84AA`, `0x8A87`, `0x8AF0`, `0x9264/9266`, `FFFF1054`, `FFFF1D99`, `FFFF2150`, `FFFF34C1`, `FFFF35CB`, `FFFF371E`, `FFFF3A98` (District 5 continuation) |
| Gap 2 | `0x0A8E00–0x0A9700` | `2,304 B` | `26` / `103` | `8F 02 65 03 A0 01 E5 FF` (`bf/s; mov; bra; mov`) | 19 ROM cal refs (`0x849F`, `0x85C3`, `0x885C`, `0x88B8`, `0x88C9`, `0x8CF0`, `0x8EBD`, `0x928A`, `0x9300`, `0x94C4`, `0x94DC`, `0x94FA`, `0x9540`, `0xC0D6`, `0xE11C`, `0xEBC0`, `0xFB02`, `0xFBF0`, `0x12844`) + `FFFF8494`, `FFFF84B4`, `FFFF84D4`, `FFFF859C`, `FFFF860B`, `FFFF9736..FFFF9F40` |
| Gap 3 | `0x0AB050–0x0ABD58` | `3,336 B` | `108` / `422` | `00 09 AF 86 4F 26 4F 22` (`nop; bsr; lds.l; sts.l`) | Contains `0x00015554`, `0xFFFF5556`, `0xFFFFAAAA`, `0x0007FFFF`, `0x00080000`, `FFFF8901`, `FFFF8B2D`, `FFFF9F4C/9F4D` (half-ROM `0x80000` boundary / alternating-bit pattern routine) |

## 3. Boundaries

- Static read-only SH-2 analysis only.
- No seed-key (`0x27`) algorithm, SCode/encryption value, or flash-protection bypass is included or inferred.
- `WO90382` boundary remains unchanged: no statically evidenced application caller or RAM micro-ROM staging path to `0x4B34`.
