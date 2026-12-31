# EL19A f501: Static Closure of Boot/Diagnostic Protection Unknowns — V1

**WO:** WO90387 (2026-12-28)  
**Disposition:** RECORD_ONLY — static target-side evidence and offline module verification.  
**Target:** `VERSA f501.bin`, 1 MiB, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_15_V32_WO64794_TIMER11_2026-11-13.lst`.

**No ECU communication or programming was performed.** No J2534 DLL was loaded; no `0x27`, `10 85`, `31 81`, `31 82`, `34 82` or `34 83` request was sent; no active bypass or write path exists in the delivered code.

---

## 1. Boot `loc_400` RIPEMD-160 gate — reconciliation of WO90385

WO90385 described `loc_400` as a "boot-side integrity/protection check" without pinning the checked address space. Static closure corrects/refines that:

- `sub_3A0` at `0x3AC` sets **GBR = `0xFFFF826E`**.
- `0x3B4` sets **r12 = `0xFFFF8500`** (`word_492`); `sub_275C` reset initialization (WO65062) fills `FFFF8500..FFFF85E7` with `0x0000264C`, so `U32[FFFF8500] = 0x264C` (9,804 bytes).
- `loc_400` checks `byte[FFFF827D] == 1`; assembles length `r14 = U32[FFFF8500] = 0x264C`; calls `ripemd160_calculate_digest(r4=FFFF8500, r5=FFFF827E, r6=0x264C)` at `0x42C`.
- `loc_43A..0x45E` compares **20 bytes** (`r7=0x14`) of `byte[FFFFB14C + i]` (stored digest; `r13 = FFFF8500 + 0x264C = FFFFB14C`) against computed digest at `FFFF827E + i`. Mismatch writes status `8` to `FFFF827D`, then `2` (fail state) at `0x45C`, before `sub_54EA` at `0x462`.

**Conclusion:** this is a **RAM-region integrity/status gate over `FFFF8500..FFFFB14C`**, not a ROM flash checksum. `FFFF827D` has many readers/writers across boot and application (`0x454`, `0x45E`, `0xA0A`, `0xA16`, `0xB4A`, `0x51B9A`, `0x59946`, `0x74548`, `0x90E32`, …). Its enable provider and stored-digest writer remain unresolved. This does **not** remove the flash-safety concern: it adds an additional RAM-state protection gate whose override is unknown.

---

## 2. Diagnostic/programming handler identities

| PC | Routine | Established role |
|---|---|---|
| `0x2C2C0` | `sub_2C2C0` | CAN diagnostic service dispatcher; `r4=byte[FFFF8003]` SID. Routes `0x27` → `sub_2FC6C` (`0x2C3CE`, `0x2C532`), `0x34 0x83` → `sub_30B2C` (`0x2C3D8`), `0x36` → `sub_30D04`, `0x37` → `sub_30DAC`, `0x11` → `sub_30EF4`, `0x31/32/33` → `sub_306D0`/`sub_30540`/`sub_2FB8C`, `0x3B` → `sub_308B0`, etc. |
| `0x2FC6C` | `sub_2FC6C` | `0x27` SecurityAccess: subfunction `1` = seed, `2` = key (WO90385). |
| `0x2FE6C` | `sub_2FE6C` | `0x10`/`0x11`/`0xFE` session handler: checks `byte[FFFF82E2] & 0x40`, clears `FFFF82E0+0x0C` bit `0xEF` etc. **No `10 85` positive path established.** |
| `0x30B2C` | `sub_30B2C` | `0x34` CAN gate: `FFFF8444 & 0xC0`, `U32[FFFF8440] == 3` or state-2 with `UWORD[FFFFB36E]==UWORD[0x94C6]` and `byte[FFFF1D48]==0`; calls `sub_2B792`; else NRC `0x12`/`0x78`. |
| `0x30D04` | `sub_30D04` | `0x36` handler: compares 16-bit `UWORD[FFFF8005..6]` with `UWORD[FFFF8456]`; failure paths write `UWORD[FFFF8456]`/`FFFF8458`. |
| `0x30DAC` | `sub_30DAC` | `0x37` handler: checks `byte[FFFF8444] & 2` and `byte[FFFF8445] & 2`, calls `sub_2B792`, builds a `0x77` response. |
| `0x30830` | `sub_30830` | Generic negative-response builder (`7F <SID> <NRC>`). |
| `0x2B792` | `sub_2B792` | Session/protection state manager (`FFFF82E3` bits) dispatching via `0x2B7C8..0x2B7DC` table: `sub_2C0EA`, `sub_2C164`, `sub_2C18A`, `sub_2C220`, `sub_2C2C0`, `sub_31354`. |
| `0x31354` | `sub_31354` | **Hard halt trap:** sets `SR = 0xF0` (interrupts off) then `loc_3135E: bra loc_3135E` forever. Reached from `sub_2B792`'s protection path — invalid protected operations can lock the CPU, not just return NRC. |
| `0x2C220` | `sub_2C220` | SCI1/Consult byte dispatcher on `byte[FFFF8003]` (`0x80`, `0x81`, `0x1A`, `0x34`, …); **SCI1 Consult `0x34` → `sub_2C574`**, which validates via `sub_2BDA6`/`sub_2BDEA` and returns NRC `0x74`/`0x40`. This is distinct from CAN `0x34` in `sub_2C2C0`/`sub_30B2C`. |

No target handler for `10 85`, `31 81`, `31 82` or `34 82` transfer was established; the `0x2C574` Consult `0x34` path is **not** a CAN transfer-data handler.

---

## 3. `0x165F0` vs `0x163A4` tables (pinned)

- **`0x165F0` — CAN/UDS service dispatch table.** First `0x80` bytes: byte index table mapping service byte to slot `0x00..0x17` or `0xFF` (invalid). Read at `0xB4A28–0xB4A2C`: `r2 = byte[FFFF8003]` (or `FFFF3DA4`), `r6 = byte[0x165F0 + r0]`. At **`0x16670`**: 32-bit RAM callback pointer array (`FFFFB3xx`, `FFFFAFxx`, e.g. `FFFFB3CC`, `FFFFB3CD`, `FFFFB3BE`, …). **This is the service table; callback descriptors alone do not prove erase/transfer support.**
- **`0x163A4` — callback descriptor pointer table.** 32-bit entries read at `0xB493E–0xB4946`: `r0 = byte[FFFF3BA0]`, `r0 <<= 2`, `r0 = U32[0x163A4 + r0]`. Entries include `FFFF3BA4`, `FFFF3DBC`, `FFFF3D9D`, `00005000`, `00006380`, … used by CAN mailbox/protocol state (`FFFF3BA0`), not by service SID dispatch.

Both are referenced in the `0xB49xx–0xB53xx` diagnostic module, but they serve different indices and different roles.

---

## 4. RAM flash-kernel staging (`FFFF1800..FFFF1848`) — bounded negative confirmed

- `0x4B34` sets `r13 = 0xFFFFE800` (FTDAR register base), configures FTDAR bytes at `r13+1`, `+2`, `+6`, sets `VBR=0`, writes `0xFF` to `FFFF1800` (RAM status byte, not code), then calls **RAM word pointers** `FFFF1820` (Init) at `0x4BAE` and `FFFF1810` (Erase/Program) at `0x4C6E`, with error flags at `FFFF826F` bit `0x40`/`0x08`.
- In the pinned listing, **`FFFF1800..FFFF1848` is `UNDEFINED .res.b` RAM**; `word_FFFF1810` and `word_FFFF1820` are reserved data words, not ROM-resident code.
- Whole-listing search finds **zero `movca.l` instructions** and no copy/fill into `FFFF1800..FFFF1848`; no direct code reference to `0x4B34` was found. This confirms WO65505 and WO90382's bounded negative: the hardware primitive exists, but its RAM code provider and invocation route remain outside the statically evidenced application path.

---

## 5. Offline module verification and capability-gate update

- `F501ModuleTests`: **124 passed, 0 failed** (4 new capability assertions added). Covers ISO-TP framing, address encoding, `0x3F` chunk boundaries, response/NRC validation, incomplete transfers, file assembly, full 1 MiB mock read-back, and capability states.
- `F501RomReader --plan`: 9 stages, first blocked stage `PROGRAMMING_SESSION_ENTRY` (`10 85` UNESTABLISHED). `--simulate` fails closed with `lastCompletedStage=TARGET_IDENTIFICATION`; only `10 FB` sent.
- `F501Capabilities.java` updated:
  - `SECURITY_KEY_ALGORITHM_STATIC = ESTABLISHED` (WO90385 `sub_31382` static extraction only, constant `0xC6E19CF0`, offline vectors).
  - `SECURITY_KEY_ALGORITHM = UNESTABLISHED` (live usability), `SECURITY_SID_27_81_82 = UNESTABLISHED` (no live `0x27` exchange), all programming stages `UNESTABLISHED`, `RAM_FLASH_KERNEL_PROVISIONING = UNRESOLVED`, `BOOT_RAM_INTEGRITY_GATE = UNESTABLISHED`.

---

## 6. Evidence / uncertainty boundary

- **Target-proven statically:** `loc_400` RAM-digest gate bounds and failure status, handler identities above, `sub_31354` halt trap, `0x165F0`/`0x163A4` roles, `0x4B34` FTDAR setup and RAM-call boundary, `sub_31382` seed→key math.
- **Still unresolved:** `FFFF827D` enable provider and `FFFFB14C` stored-digest writer; live `0x27` behavior and attempt/cooldown timing; `10 85`, `31 81`, `31 82`, `34 82`, `34 83` formats and success criteria; RAM micro-ROM provisioning; CAN `0x7E0`/`0x7E8` RX mailbox activation on hardware.
- **Safety conclusion (bounded):** no flash-protection bypass or flash-programming path is proven. A separate Path-B SCI1 command handler has a conditional packet-directed byte-copy capability without a local destination-region check; its global authorization and memory-region behavior remain unresolved. This does not establish a flash write or protection bypass. `sub_31354` shows that invalid protected operations can halt the ECU rather than return a clean NRC. Stay read-only until every programming prerequisite is target-proven.

**No ECU connection, J2534 diagnostic/programming request, `0x27` exchange, erase, write or flash operation was performed. No ROM, LST, A2L, XDF/XML, calibration value, tuned image or workbook was modified.**


## 2026-12-31 scope note — conditional Path-B RAM-copy candidate

WO90391 V2 establishes a packet-directed byte-copy handler in the Path-B SCI1 state-5 command-`0x34` route. It is not evidence of a flash-protection bypass or a completed flash operation: the local helper performs ordinary byte stores, does not configure FTDAR, and has no call edge to `0x4B34`. Global authorization and destination-region behavior remain unresolved. See `EVIDENCE/EL19A_PATH_B_SERIAL_INGRESS_AND_COMMAND34_STAGING_TRACE_V2_2026-12-31.md`.
