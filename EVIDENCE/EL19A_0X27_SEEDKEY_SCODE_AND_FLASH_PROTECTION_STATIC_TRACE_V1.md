# EL19A f501: `0x27` Seed/Key, `0x5FE0` Codec Constant and Flash-Protection Gates — Static Trace V1

**WO:** WO90385 (2026-12-28)  
**Disposition:** RECORD_ONLY — static target-side extraction and capability documentation.  
**Target:** `VERSA f501.bin`, 1,048,576 B, SH705822N, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_15_V32_WO64794_TIMER11_2026-11-13.lst`, SHA-256 `a5862d0b9e03ef401bdb08511997519ec010cb29c46ed73f5fcd00cef8948635`.  
**No ECU communication or programming was performed.** No J2534 DLL was loaded; no `0x27`, `10 85`, `31 81`, `31 82`, `34 82` or `34 83` request was sent; no active bypass or flasher was implemented.

---

## 1. `0x27` SecurityAccess dispatcher and extracted seed→key algorithm

### 1.1 Dispatch chain (target-proven from `.lst`)

| PC | Routine / role |
|---|---|
| `0x2C2C0` | `sub_2C2C0` — diagnostic service dispatcher. GBR=`FFFF8440`, request base `FFFF8000`; `r4 = byte[FFFF8003]` (SID), `r5 = FFFF8000`. |
| `0x2C3CE` | `cmp/eq #0x27, r0` → `loc_2C536` → `sub_2FC6C`. |
| `0x2C3D8` | `cmp/eq #0x34, r0` with `byte[FFFF8004] == 0x83` → `loc_2C546` → `sub_30B2C`. |
| `0x2C532` | Second `0x27` gate under `loc_2C4F8` → `loc_2C536` → `sub_2FC6C`. |
| `0x2FC6C` | `sub_2FC6C` — `0x27` state machine; `r0 = byte[FFFF8004]` (subfunction): `1` → `loc_2FC88` (requestSeed), `2` → `loc_2FD90` (sendKey), other → `sub_30830(0x27, 0x11)` (NRC `0x11`). |
| `0x30830` | `sub_30830` — negative-response/SID builder (`r4`=request SID, `r5`=NRC). |

### 1.2 Seed generation — `loc_2FC88` (`0x2FC88..0x2FD86`)

GBR=`FFFF8104`. All gates below branch to `sub_30830(0x27, NRC)` and abort seed issuance:

| PC | Gate | NRC |
|---|---|---|
| `0x2FC96` | `byte[FFFF99F1] & 0x80` set | `0x21` (busyRepeatRequest) |
| `0x2FCA4` | `byte[FFFF860D] & 0x20` set | `0x94` (manufacturer-specific) |
| `0x2FCB8` | `byte[FFFF858A] >= byte[0x8F22]` (`0x83` in pinned ROM) | `0x92` |
| `0x2FCC8` | `byte[FFFF1D48]` nonzero | `0x93` |
| `0x2FCD4` | `byte[FFFF8602] & 0x11` nonzero | `0x95` |
| `0x2FCE8` | `byte[FFFF37A1]` nonzero (cooldown) | `0x37` (requiredTimeDelayNotExpired) |
| `0x2FCF6` | `U32[FFFF844C] >= 2` (attempt counter) | `0x36` (exceedNumberOfAttempts) |

Seed construction (`loc_2FD06..0x2FD84`):
- `r6 = U16[0xF430]` (low 16 bits of `U32[ATUII_ICR0DH_W + 0x10]`, 0xF420 + 0x10), i.e. free-running timer entropy.
- `r7 = (U32[FFFFB310] << 16) + r6`; stored back to `FFFFB310` (`mov.l r7, @(h'30,r4)`, r4=`FFFFB2E0`).
- Response bytes at `FFFF810A+` (GBR+6, index `byte[FFFF8105]`): `67 01 <r7[31:24]> <r7[23:16]> <r7[15:8]> <r7[7:0]>` — SID `0x67`, subfunction echo `0x01`, 4-byte big-endian seed.
- `sub_2B734` and `sub_31382` are called; `U32[FFFF877C] = 1` (security state "seed issued").

### 1.3 Extracted seed→key transform — `sub_31382` (`0x31382`)

`sub_31382` is called **only** from `0x2FD7E` in the seed-generation path. GBR=`FFFF8448`, constant `dword_314DC = 0xC6E19CF0`, seed `U32[FFFFB310]`.

Local words: `[r15] = seed[31:16]`, `[r15+4] = seed[15:0]`.  
`UWORD[FFFF8456] = 0xC6E1` (`0xC6E19CF0 >> 16`).

1. `sub_3146C(a=seed_lo, c=0xC6E1)` with `seed_hi` as XOR input computes
   `c1 = low16(seed_hi ^ f4(seed_lo, 0xC6E1))`, where
   `f4(b,c) = (((b+c)&0xFFFF)<<2) + ((((b+c)&0xFFFF)<<2)>>16) + ((b+c)&0xFFFF) - 1`.
   `UWORD[FFFF8458] = c1`.
2. `sub_3148E` swaps the two local words: `[r15]=seed_lo`, `[r15+4]=seed_hi`.
3. `sub_31498(a=seed_hi, b=seed_lo, c=c1)` computes
   `k_hi = (seed_lo ^ f1(seed_hi,c1))`, where
   `t = (seed_hi + c1) & 0xFFFF`, `u = (t<<1) + ((t<<1)>>16) + t - 1`, `v = u & 0xFFFF`,
   `f1 = (v ^ ((v<<4) + (((v<<4)>>16)))) & 0xFFFF`.
4. `U32[FFFF8448] = (k_hi << 16) | seed_lo` (expected key).

**Offline arithmetic verification vectors** (from the extracted instructions; independent of any ECU):

| Seed (`FFFFB310`) | Computed expected key (`FFFF8448`) |
|---|---|
| `0x00000000` | `0x6A5C0000` |
| `0x12345678` | `0xE3625678` |
| `0xC6E19CF0` | `0xF5729CF0` |
| `0xFFFFFFFF` | `0x93FAFFFF` |

### 1.4 Key verification — `loc_2FD90` (`0x2FD90..0x2FE4C`)

- `r4 = U32[FFFF8005..FFFF8008]` assembled big-endian (4 key bytes from the request).
- Compared at `0x2FDF0` with `U32[FFFF8448]`.
- **Match:** proceeds to `loc_2FE14`, sets `U32[FFFF877C] = 2` (authenticated state), writes response `67 02` with buffer bytes `0x67`, `0x02`, ... via `sub_2B734`, and sets `byte[FFFF82E2] |= 0x08`.
- **Mismatch:** increments `U32[FFFF844C]` (attempt counter at `0x2FDFA`), writes `byte[FFFF37A1] = 0x64` (100-unit cooldown), sends `sub_30830(0x27, 0x35)` (invalidKey).
- Attempt counter `== 2` at `0x2FD9A` → branch to `loc_2FE14` failure path; counter `== 1` at `0x2FDAC` → `sub_30830(0x27, 0x36)`.

---

## 2. `0x5FE0` SCode-like constant and NCS-family word codec

`VERSA f501.bin` at `0x5FE0` contains **`0x124DCA1B`**. This is the same *offset* used by RomRaider's Frontier SCode extraction (`191*0x80 + 96 = 0x5FE0`), but the **value differs** from any Frontier/RomRaider donor SCode.

Target consumers of `U32[0x5FE0]`:

| PC | Use |
|---|---|
| `0x195E` | `mov.w word_1A4A, r6 ; h'5FE0`; `mov.l @r6, r7` → `sub_43C4(r4=src, r5=dst, r6=count, r7=0x124DCA1B)` at `0x1970`. |
| `0x5252` | `sub_5240`: `mov.l @r6, r2` (`0x5FE0`), used in a 4-byte block transform with RAM `FFFF83F6..`; caller at `0x550A`. |

`sub_43C4` uses three word helpers — `sub_448C` (x1 mess), `sub_4482` (word swap), `sub_4462` (x4 mess) — structurally the **same primitive family** as `sub_31382`'s `sub_31498` / `sub_3148E` / `sub_3146C`. For a 32-bit word `dH<<16|dL` and `code = cH<<16|cL = 0x124DCA1B`, `sub_43C4` produces `(dL << 16) | kH`, where `kH` equals the high 16 bits of RomRaider `NcsCoDec.decode(word, 0x124DCA1B)` (verified for `0x00000000`, `0x12345678`, `0x124DCA1B`, `0xFFFFFFFF`, `0xA5A5A5A5`). It is **not bit-identical** to `NcsCoDec.decode` or `NcsCoDec.encode` for any code tested.

**Compatibility boundary:** `0x124DCA1B` is evidence of an f501-resident NCS-family codec constant, but **no target evidence yet ties it to a `0x34` transfer SCode or to RomRaider's 136-byte block dialect**. Do not use it as a transfer SCode.

---

## 3. Flash-protection gates and circumvention dependency chain

### 3.1 Boot integrity gate (low ROM)

- `ripemd160_calculate_digest` at `0x830`, `ripemd160_compress_block` at `0x638`, constants `0xADC..0xAEC` (`67452301`, `EFCDAB89`, `98BADCFE`, `10325476`, `C3D2E1F0`) and RIPEMD-160 round constants at `0x7xx..0x82C`.
- `loc_400` (`0x400..0x45E`): gated by `byte[GBR+0xF] == 1`; assembles a 32-bit length at `[r12]`; computes RIPEMD-160 over `[r12, r12+len)` into `GBR+0x10`; compares **20 bytes** (`r7 = 0x14`) against the stored digest at `[r13]`; mismatch sets status `8`, then `2` (fail state at `0x45C`), before `sub_54EA` at `0x462`. This is the boot-side integrity/protection check consistent with the pinned Path B startup (WO90278, WO90382).

### 3.2 Diagnostic service allow-list and state flags

- `0x2BAAA` / `0x2C3CE` / `0x2C532`: SID allow-list and dispatch includes `0x27`, `0x34`, `0x11`, `0xA3`, `0xA4`, `0xAC`, `0x3B`, etc. Presence in the dispatcher is **not** proof of an enabled programming route.
- `byte[FFFF8444]`: bit `0x80` = protected/elevated session; bit `0x40` = extended capability (checked in `sub_2C2C0` at `0x2C2D6`, `0x2C2F8`, `0x2C316`, `0x2C500`, and `sub_30B2C` at `0x30B30`).
- `U32[FFFF8440]`: security/session level (0/1/2/3; `sub_30B2C` requires `== 3` or the state-2 gate).
- `U32[FFFF8448]` expected key; `U32[FFFF844C]` attempt counter; `byte[FFFF37A1]` cooldown; `U32[FFFF877C]` 0→1→2 seed/key state.
- `sub_30B2C` (`0x30B2C`) is the `0x34` handler/gate: requires `(FFFF8444 & 0xC0) == 0xC0` with subfunction not `0x80`/`0x83`, else NRC `0x12`; checks `U32[FFFF8440] == 3` (accept) or `== 2` with `UWORD[FFFFB36E] == UWORD[0x94C6]` and `byte[FFFF1D48] == 0`, then calls `sub_2B792` session manager; otherwise NRC `0x12` or `0x78` (responsePending).
- `sub_2B792` (`0x2B792`) manages `FFFF82E3` state bits and delegates through the `0x2B7C8..0x2B7DC` jump table (`sub_2C0EA`, `sub_2C164`, `sub_2C18A`, `sub_2C220`, `sub_2C2C0`, `sub_31354`).

### 3.3 Hardware flash primitive boundary

- `0x4B34` calls RAM-resident entries at `FFFF1820` (Init) and `FFFF1810` (Erase/Program), exact `FTDAR=3` setup (WO65505, WO65493).
- WO90382 (CLOSED, bounded negative): no statically evidenced application caller, command/session route, or micro-ROM staging source into `FFFF1800..FFFF1848`.
- `0x165F0` service table must be distinguished from the `0x163A4` callback descriptor table; callback descriptors alone do not prove erase/transfer support.

### 3.4 Theoretical circumvention dependency chain (architectural only — NOT implemented)

A future target-grounded programming route would have to satisfy **all** of the following in sequence; the missing items are hard blockers, so no active circumvention is available or implemented:

1. Pass or bypass the boot RIPEMD-160 integrity gate (`loc_400`) — **target verification value and override mechanism unresolved**.
2. Enter the elevated diagnostic session (`10 85` behavior on f501 — **UNESTABLISHED**).
3. Obtain a seed via `0x27 01` under `sub_2FC6C`'s seven gates, compute the key via `sub_31382` (`0xC6E19CF0`), and submit `0x27 02` to set `U32[FFFF8440]`/`FFFF8444` — **algorithm extracted here, but no live exchange performed**.
4. Establish a target-proven `0x34` transfer dialect and SCode plus a `31 81`/`31 82` erase/verify path — **UNESTABLISHED**; RomRaider's `0x34 0x82` 136-byte block and `0x124DCA1B` NCS-family constant are not proven compatible.
5. Provision the RAM flash micro-ROM at `FFFF1800..FFFF1848` and invoke `0x4B34` → `FFFF1820`/`FFFF1810` — **provider/staging unresolved (WO90382)**.

Because steps 1, 2, 4 and 5 remain unproven, this report documents **requirements and gates, not a working circumvention**. Nothing here authorizes or implements an active write/erase/security path.

---

## 4. Evidence / uncertainty note

- **Target-proven by static disassembly:** `0x27` dispatcher and state machine, seed source, `sub_31382` seed→key transform and constant `0xC6E19CF0`, NRC/gate conditions, `U32[0x5FE0] = 0x124DCA1B` and its `sub_43C4`/`sub_5240` NCS-family usage, boot RIPEMD-160 digest gate, `sub_30B2C`/`sub_2B792` protection flags, `0x4B34` primitive.
- **Not proven by target disassembly:** live `0x27` exchange success, boot digest stored value/location identity, whether `0x124DCA1B` is the `0x34` transfer SCode, `10 85` / `31 81` / `31 82` / `34 82` / `34 83` handler semantics and formats, RAM flash-kernel provider/staging, and any usable host programming route.
- **Uncertainty on CAN addressing:** `0x7E0`/`0x7E8` mailbox and dispatch evidence exists, but RX mailbox activation remains unproven (WO90384 / WO65108 / WO65258).
- **Boundary:** no Frontier or RomRaider SCode/security value was copied into f501; all donor codec behavior stays `is_target_proof=false` until target transfer-format proof exists.

**No ECU connection, J2534 diagnostic request, security-access exchange, erase, write or programming operation was performed. No ROM, LST, A2L, XDF/XML, calibration value, tuned image or workbook was modified.**

---

## Addendum (2026-12-28, WO90388) � corrected sub_31382 offline vectors

The section 1.3 vector table was generated by an early offline draft that used `<<6` for the second mess stage of `sub_31498`. The pinned listing shows `shll2 r2` twice at `0x314B4` and `0x314B6` (i.e. `<<4` after the first `shll` at `0x314A4`). Re-verified in `F501ModuleTests.testStaticSeedKeyReference` (WO90388):

| Seed | Corrected expected key (`FFFF8448`) |
|---|---|
| `0x00000000` | `0xD46F0000` |
| `0x12345678` | `0x6D075678` |
| `0xC6E19CF0` | `0x0D709CF0` |
| `0xFFFFFFFF` | `0x2A19FFFF` |

The `sub_31382`/`sub_3146C`/`sub_3148E`/`sub_31498` structure and constant `0xC6E19CF0` are unchanged; only the four offline test vectors are corrected. No live ECU exchange was performed.
