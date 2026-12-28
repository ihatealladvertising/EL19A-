# EL19A f501: Offline Supporting Side for Safe Flashing Assessment — V1

**WO:** WO90388 (2026-12-28)  
**Disposition:** RECORD_ONLY — all work below is offline, read-only, or simulated.  
**Target:** `VERSA f501.bin`, 1 MiB, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_15_V32_WO64794_TIMER11_2026-11-13.lst`.

**No ECU was connected; no J2534 DLL was loaded; no `0x27`, `10 85`, `31`, `34` request, erase, write or bypass was performed. No ROM, LST, A2L, XDF/XML, calibration value, tuned image or workbook was modified.**

---

## 1. Static censuses (each bounded item on my side)

| Item | Method / result |
|---|---|
| **Boot RAM integrity gate enable (`FFFF827D`)** | Only two literal-pool references to `FFFF827D` exist in the listing: `0x14E4` (GBR set in `sub_14DE`) and `0x2A70` (which **clears** `FFFF827D` to 0 at `0x2A76`). In `sub_3A0` (GBR=`FFFF826E`), `0x400`/`0x430` read and `0x454`/`0x45E` write `GBR+0xF`; other `@(h'F,gbr)` sites resolve to different GBR bases (`FFFF8260`, `FFFF84B8`, …) and are **not** `FFFF827D`. The setter that enables `FFFF827D = 1` and the writer of the 20-byte digest at `FFFFB14C` remain **unresolved** (bounded negative). |
| **`10 85` session subfunction scan** | `sub_2FE6C` (`0x2FE6C..0x30000`) compares only `0x10`, `0x11` and `0xFE` (`0x2FE80`, `0x2FE84`, `0x2FEB0`, `0x2FEB4`); no `0x85` subfunction handler. `PROGRAMMING_SESSION_SID_10_85` stays `UNESTABLISHED`. |
| **`0x31` handler subfunction scan** | `sub_306D0`, `sub_30540`, `sub_2FB8C`, `sub_30830` contain no `cmp/eq #h'..` subfunction dispatch for a proven `31 81` erase. `ERASE_SID_31_81` stays `UNESTABLISHED`; `0x163A4`/`0x165F0` descriptors are not proof of support. |
| **Halt-trap caller** | `sub_31354` (`SR=0xF0`, `bra loc_3135E` infinite loop) is referenced only at `0x2B724`/`0x2B726` as the last entry of `sub_2B792`'s `0x2B7C8..0x2B7DC` dispatch table. |
| **RAM kernel staging (`FFFF1800..FFFF1848`)** | Whole-listing literal search finds **0** `FFFF18xx` literals and **0** `movca.l` instructions; `FFFF1800..FFFF1848` is `UNDEFINED .res.b` RAM and no direct `0x4B34` code reference was found. `RAM_FLASH_KERNEL_PROVISIONING` stays `UNRESOLVED` (confirms WO65505/WO90382/WO90387). |

## 2. Offline candidate ROM inspection (`RomInspectMain`)

New read-only CLI `f501flash.RomInspectMain` validates exact 1 MiB size, SHA-256/MD5, separates identity from integrity, reports changed ranges, flags protection-sensitive windows (`0x00000..0x04000`, `0x04000..0x05000`, `0x5FE0`, `0x163A4`, `0x165F0`, `0x2C2C0`, `0x2FC6C`, `0x30B2C`, `0x31354`), maps changed bytes onto V23 definitions, and prints an explicit NO-GO verdict.

Local 1 MiB images inspected (full report: `tools/f501_flash_modules/out/f501_MOD_inspection.txt`):

| Image | SHA-256 | Size / stock | Diff vs stock | Protection flags | V23 defs touched |
|---|---|---|---|---|---|
| `f501_MOD.bin` (repo root & `Downloads`, identical) | `3d619dbede1800e46c0853ba386ec8f7ca5326bc8e95df240a570ddaa4a736d0` | 1 MiB, tuned | **658 B in 53 ranges** | **none** | 4: `0x9B2E` cold ign trim (196 B), `0x9C2E` warm/high-octane trim (210 B), `0x9DAE` warm/regular trim (210 B), `0xAB22` Target AFR Map (32 B); plus small scalars at `0x8200`, `0x99DC`, `0x99E4` |
| `Downloads\f501 - Copy.txt` | `bfe037e8…` | 1 MiB, stock | 0 B | none | 0 |
| `Downloads\VERSA f501.bin` | `bfe037e8…` | 1 MiB, stock | 0 B | none | 0 |

**Safety assessment of `f501_MOD.bin`:** structurally a valid f501-sized tuned image with changes confined to familiar ignition-trim/AFR calibration areas and zero protection-sensitive differences — **but still NO-GO for flashing** because `10 85`, `31 81`, `34 xx`, `31 82`, `34 83` and RAM kernel staging remain unestablished/unresolved.

## 3. Corrected `sub_31382` offline vectors + programmatic tests

WO90385's original vector table used an early draft shift `<<6` in the second mess stage of `sub_31498`; the pinned listing has `shll2 r2` twice at `0x314B4`/`0x314B6` after `shll r2` at `0x314A4` → `<<4`. A dated addendum in `EVIDENCE/EL19A_0X27_SEEDKEY_SCODE_AND_FLASH_PROTECTION_STATIC_TRACE_V1.md` preserves the original text and records the corrected vectors, now asserted in `F501ModuleTests.testStaticSeedKeyReference`:

| Seed | Corrected expected key (`FFFF8448`) |
|---|---|
| `0x00000000` | `0xD46F0000` |
| `0x12345678` | `0x6D075678` |
| `0xC6E19CF0` | `0x0D709CF0` |
| `0xFFFFFFFF` | `0x2A19FFFF` |

This is **offline arithmetic verification only** — no key-generation or security-access tool is exposed, and `SECURITY_SID_27_81_82` / `SECURITY_KEY_ALGORITHM` remain `UNESTABLISHED` in `F501Capabilities` (`SECURITY_KEY_ALGORITHM_STATIC = ESTABLISHED` records the static extraction).

## 4. Offline test and capability-gate verification

- `F501ModuleTests`: **148 passed, 0 failed** (`tools/f501_flash_modules/out/test_results.txt`), including the 4 `sub_31382` vector assertions and two independent full 1 MiB simulated reads byte-identical with matching SHA-256.
- `F501RomReader --plan`: 9 ordered stages, `First blocked f501 stage: PROGRAMMING_SESSION_ENTRY`. `--simulate`: fail-closed at `TARGET_IDENTIFICATION`, only `10 FB` sent, established read-back check passes.
- `TransferBlockBuilder.DIALECT = ROMRAIDER_REFERENCE_TRANSFER_DIALECT`, `F501_COMPATIBLE = false`; no default SCode embedded in any shipped module (`0xC6E19CF0` appears only in offline test arithmetic, `0x124DCA1B` only in evidence documentation).

## 5. Remaining items that are not on my side

Physical OpenPort driver/DLL verification, stable vehicle power, read-only `10 FB` + `0x23` full 1 MiB dump (two identical reads matching `bfe037e8…`), and off-machine backup storage belong to the hardware owner. All target-proven programming prerequisites remain blocked; no live `10 85`/`27`/`31`/`34` exchange or kernel invocation is authorized.
