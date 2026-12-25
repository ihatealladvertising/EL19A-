# EL19A GOV / GOV3 Working Definitions — 2026-12-25

**Disposition:** working calibration definitions accepted for V23 review; target/consumer evidence checked, physical validation not required or claimed.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**XML:** `out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml`  
**Branch:** `main` (selectively promoted from review branch)  
**XML blob after main promotion:** `ea8256073bf9bd2480216c25e4b2137f6837ce3f`  
**Main promotion commit:** `14028ba166e88a8a605947c19af82f08abe2dce9`  
**Status:** selectively promoted to main; the preview retains its DO_NOT_RELEASE / staging-only guard.

## 1. Working map definitions

All three maps share the target lookup query U8[FFFF85A8], derived from the engine-speed signal by `min(U16[FFFF8596] >> 6, 255)`. The stored axis vector is `0, 32, 64, 96, 128, 160, 192, 224`; the target query conversion is 12.5 RPM per count, giving 0, 400, 800, 1200, 1600, 2000, 2400, and 2800 RPM.

The target byte-to-degree conversion on this path is **stored UBYTE − 128** (inverse: degrees + 128). The target routine sign-extends the selected result and subtracts 128 before staging it at FFFF1237.

| Target address | Working symbol / definition | Stored bytes | Displayed values |
|---|---|---|---|
| `0x0E840` | `mTGOV` — base/default GOV idle-deceleration ignition curve | `80 85 85 86 8C 90 94 97` | `0, 5, 5, 6, 12, 16, 20, 23°` |
| `0x0E848` | `mTGOV3` — conditional GOV3 idle-deceleration ignition curve | `7B 81 81 88 98 9E A1 A6` | `−5, 1, 1, 8, 24, 30, 33, 38°` |
| `0x0E858` | Dormant GOV feature-override curve; **not mGOV4** | `40 40 40 40 40 40 40 40` | `−64°` at every point |

The GOV3 vector is **not** uniformly more retarded than GOV: it is lower at the first three RPM points and higher from 1200 RPM onward. The XML now displays the actual values rather than relying on a simplified monotonic/temperature narrative.

## 2. Selector and scalar definitions

| Target address | Working symbol | Target value | Display | Basis |
|---|---|---:|---:|---|
| `0x875D` | `mGOV4` | `0x94` (148) | +20° | Third-gear special scalar, bypasses the normal RPM curve |
| `0x875E` | `mGOVCTL` | 100 | raw | GOV map inclusion/enable parameter copied to RAM shadow |
| `0x875F` | `mGOVDLY` | 94 | 940 ms | GOV3 setup delay, 10 ms/count |
| `0x8760` | `mGOVTW` | 128 | 78 °C | GOV switching coolant temperature, X−50 °C |

The donor A2L places the matching symbols at `mGOV4=0x8678`, `mGOVCTL=0x8679`, `mGOVDLY=0x867A`, and `mGOVTW=0x867B`. The target-side scalar alignment maps them to the EL19A addresses above. The A2L is used as a donor naming/conversion reference; target addresses and live behaviour are separately checked against the EL19A image and listing.

### Selector model

- `sub_441B0` is the target selection routine for the RPM-indexed GOV curve family. It uses the same RPM query/grid when choosing between `0x0E840` and `0x0E848`.
- The routine reads `mGOVDLY` at `0x875F`, compares it with a progress/counter value derived from U8[FFFF84BA], and updates a status bit that participates in the GOV3 branch guard.
- The routine conditionally copies `mGOVCTL` from `0x875E` to the RAM shadow at `FFFF1F9A+0x4C`; the nonzero shadow is a further guard for selecting `0x0E848`. Because the target byte is 100, it is represented as a raw parameter, not falsely normalized to a boolean.
- The **working selector interpretation** for mTGOV3 is warm coolant at/above mGOVTW (78 °C), idle state active, mGOVDLY setup complete, and in gear; it is not selected in Neutral. The target trace directly shows timer/status, shadow-enable, and mode/state guards. The donor A2L provides the coolant-threshold label and the target address/value alignment; the complete live coolant and idle-switch producer chain is not claimed as fully resolved by this trace.
- When the conditional GOV3 path is not selected, the routine falls back to `0x0E840`, except for the separate third-gear scalar branch.
- On the gear-position == 3 branch, when bit7 of U8[FFFF85FF+0x0C] is set, the routine reads `mGOV4` at `0x875D` instead of using the RPM curve. The scalar then follows the same raw−128 degree conversion. Its mode is A/C-associated in the donor/user working model; the exact live A/C input identity for this bit remains provisional.

## 3. Dormant branch and separate candidate

### `0x0E858` is not mGOV4

The target selects the `0x0E858` root only if ROM feature bit0 at `0x87C7` is set and U16[FFFF1C98] is below `0x4000`. In f501, bit0 at `0x87C7` is clear, so this branch is dormant. Its eight payload bytes are all `0x40`, which decode to −64° through the common raw−128 conversion. The XML preserves the RPM query axis but labels this as a dormant constant override, not as an active table and not as mGOV4.

The A2L cross-reference around `0x87C7` includes an ISC/A-C compensation flag candidate; this is a ROM feature/configuration bit, not proof of the live A/C switch state used by the third-gear mGOV4 branch.

### `0x0E828` remains separate

`0x0E828` is now named **GOV-family Load Correction Candidate**, not mTGOV or mTGOV3. Its target query is load-derived from U8[FFFF849A] × 2, and its static axis displays 0..87.5% load. Its raw payload is `4B 4B 4B 58 5D 5D 5D 5D` (75, 75, 75, 88, 93, 93, 93, 93). The result is combined with U8[FFFF1054+0x1DE] at `0x4B176`; the consequential downstream consumer remains unresolved. `0x0E830` and `0x0E838` remain constant-zero vectors and are not promoted as tunable GOV maps. No target equivalent is assigned to donor `mTGOVCLCH` or `mTGOVL`.

## 4. Evidence correction: 0x0E858 payload attribution

An earlier version of `FINDINGS/records/FND-000045.md` and the immutable historical paragraph in closed `CONTROL/WO90043.md` incorrectly attributed the `80 85 85 86 8C 90 94 97` vector to `0x0E858`. FND-000045 has now been corrected; WO90043 remains read-only. The target disassembly data area shows the correct layout:

- `0x0E840`: `80 85 85 86 8C 90 94 97`
- `0x0E848`: `7B 81 81 88 98 9E A1 A6`
- `0x0E858`: `40 40 40 40 40 40 40 40`

The annotated disassembly's data area at `0xE840` is the primary byte-placement evidence. The `sub_441B0` listing around `0x441B0-0x4427A` supplies the selection and raw−128 conversion evidence. `WO90161`'s constant-`0x40` reading is consistent with this corrected placement; the older FND/WO attribution should not be reused.

## 5. XML disposition

The V23 preview now:

- defines `0x0E840` as `mTGOV` and `0x0E848` as `mTGOV3`, both in degrees with the verified target RPM grid;
- defines `0x875D-0x8760` as `mGOV4`, `mGOVCTL`, `mGOVDLY`, and `mGOVTW` with the aligned conversions;
- retains `0x0E858` as a dormant constant override;
- labels `0x0E828` as a separate load-indexed GOV-family candidate; and
- leaves the release/staging guard intact.

This is the intended working-definition threshold: use the best-fit semantic labels and test them against subsequent calibration results. It is not presented as proof of physical actuator behaviour, nor as a reason to resume scanner development.


## Main-branch promotion note

This working-definition record is now present on `main`. The XML promotion was applied against the current main-branch preview after checking for newer merged work; specifically, the main-branch PULS0/PULS1/PULS2/PULS3 APC reconciliation was retained. The older review branch was not merged wholesale.


## 6. 2026-12-25 full `sub_441B0` branch and byte-semantics trace

The pinned Stage-16 listing resolves the branch hierarchy beyond the pointer labels:

- `0x44206–0x44220`: the override pointer `off_443BC` selects `0x0E858` only when `ROM[0x87C7].bit0=1` and `U16[FFFF1C98] < 0x4000`. Since f501 has `ROM[0x87C7].bit0=0`, this override is dormant.
- If the override is not selected, the conditional `mTGOV3` path reaches pointer `off_443C0` at `0x44244` only when `FFFF8600.bit7=0`, `FFFF3538.bit6=1`, `FFFF860B.bit3=1`, and the shadow byte `FFFF1F9A+0x4C` is nonzero. The status bit6 is the result of the `mGOVDLY` comparison against the progress byte read from `FFFF84BA`; `mGOVCTL` at `0x875E` is conditionally copied to that shadow.
- If the GOV3 branch is not taken (or the `FFFF8600.bit7` bypass takes the third-gear check), the selector tests `U8[FFFF1C7F] == 3` at `0x4424E`. It then tests `FFFF860B.bit7` at `0x44254`. Only when both are true does it load `mGOV4` from `0x875D` at `0x44258`; otherwise it selects the normal/default curve `0x0E840` at `0x44260`. Thus mGOV4 is a gated third-gear scalar alternative, not the `0x0E858` table.
- The selected curve/scalar is passed through the common `0x44274–0x4427E` conversion: `EXTS.B`, add `-128`, byte store to `FFFF1237`. A returned `0xFE` is signed as `-2`; `-2-128=-130`, stored low byte `0x7E` (126). This is the byte-level equivalent of raw-byte minus 128 modulo 256. The dormant `0x40` override produces `+64-128=-64`, stored as `0xC0` and subsequently read as signed `-64`. The `mGOV4` byte `0x94` similarly becomes `+20` in the byte staging representation.

The local consumer chain remains `FFFF1237 -> FFFF1239 -> FFFF1D38`. Its two identified consumers lead to conditional `FFFF14BC/FFFF1D4C` correction/state processing and a separate mode-5 `FFFF1D36` state path. The reviewed graph does not connect these values to `FFFF1992 -> FFFF85CB -> sub_27720 / ATU-II`. Accordingly, the target evidence establishes a wider, mode-dependent correction/state network, but does not establish base/final spark-timing participation and does not justify describing the routine as exclusively idle-deceleration timing.

**Coverage:** pinned Stage-16 target LST instruction trace; donor/user A/C association for mGOV4 remains provisional. No XML, ROM, LST, A2L or calibration changes.
