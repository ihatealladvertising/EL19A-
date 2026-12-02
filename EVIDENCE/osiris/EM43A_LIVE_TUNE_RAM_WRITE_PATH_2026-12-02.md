# EM43A Live Tune RAM Write Path — Resident Command Trace (2026-12-02)

**Work order:** WO70113 — Trace UpRev live-session commands into EM43A calibration RAM writes
**Worker:** `aistudio-sh705x-worker2`
**Lane:** aistudio
**Status:** investigation complete (publication pending)
**Parent objective:** Determine whether UpRev's live-tuning communications channel changes calibration values in the loaded RAM mirror, and identify the exact commands, payload shapes, destinations and write consumers if it does.
**Findings disposition:** RECORD_ONLY (host provenance / protocol-path work joined to resident evidence; no calibration semantic changed).

## 1. Purpose and evidence boundary

WO70113 is the target-side half of the UpRev live-tune investigation, following WO70114 (host side: live edit, Save, ECU Program/Commit). This report source-pins the resident-side answer:

1. What the resident UpRev patch service (`0x0BE48E` dispatch) actually does with incoming live-session commands;
2. What buffer writes the proven routines perform and where they land;
3. Whether any resident or host-controlled command establishes a calibration-mirror write into `[FFFF6040, FFFF6840)`;
4. Whether a distinct resident-side NVM programming route exists;
5. Which bounded negatives and unresolved edges remain.

Scope boundary: static ROM/patch-code and host-managed-binary analysis only. No installer execution, no licence bypass, no ECU communication, no flash programming, no vehicle testing. The host flash/Program sequence is recorded as a candidate NVM path but is not executed or claimed against EM43A.

## 2. Source pins

| Input | Path | Identity |
|---|---|---|
| Tuned decrypted ROMData | `EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin` | 1 MiB; SHA-256 `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` |
| Stock decrypted ROMData | `EVIDENCE/osiris/EM43A Back To Stock.OsirisROM.romdata.bin` | 1 MiB; SHA-256 `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c` |
| Resident protocol report | `EVIDENCE/osiris/OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md` | blob `faeabb56906f28dbed5a7ad1e9fe044340ecf9a1` |
| Resident-extension report | `EVIDENCE/osiris/OSIRIS_RESIDENT_EXTENSION_2026-12-01.md` | blob `2df7e99f05556d8a3c4d01c457030676a20c43b2` |
| Patch disassembly | `EVIDENCE/osiris/T3_patch_disasm.txt` | blob `0cfc40ba8d6dd2b508f984e0ff8e1b08436ae51e` |
| OEM/low-region disassembly | `EVIDENCE/osiris/T3_low_disasm.txt` | blob `c40d68ace698f5ff29cc44a3eaa825c3b3c7e92e` |
| Full run log | `EVIDENCE/osiris/T3_out.txt` | blob `c40cd706abe88ff8fc926c09220fe96797f1d7cc` |

Patch binary: 752 bytes of SH-2 patch code at `0x0BE424–0x0BE710`, installed via OEM pointer-table redirection (`0x028880 → 0x0BE424`, `0x02FF50 → 0x0BE48E`, `0x0BAA84 → 0x0BE5DC`).

## 3. Routine boundaries

### 3.1 Loader mirror write — `0x0BE424`

- Guard: `0xAA5555AA` at `FFFF6004`; copies exactly `0x800` bytes from flash `0x0C0000` into RAM `FFFF6040`.
- RAM mirror: `[FFFF6040, FFFF6840)` (flash `0x0C0000–0x0C07FF` → RAM `FFFF6040–FFFF683F`).
- Proven write, but it is the loader/initializer, not a host live-edit: source is flash, destination is the calibration mirror, extent 0x800.

### 3.2 Patch dispatch — `0x0BE48E`

- Only request code 17 enters the patch-specific dispatch.
- Reads `UBYTE[FFFF8003]` (compared against sign-extended `A1`); tests static `FF` at `0x0BE6E4` (signature record, not a runtime flag).
- Reads operation selector `UBYTE[FFFF8005]`: 1, 2 or 3 selects a local writer; invalid → OEM fallback `0x34214` with request code 18; failed guards → fall through with request code 17.

### 3.3 Local operations

| Op | Entry | Direction | Landing | Handoff |
|---|---|---|---|---|
| 1 | `0x0BE4D8` | caller pointer from `FFFF8006–FFFF8009` → copy 32 B → `FFFF810B + slot` | staging buffer, not the mirror | `0x2F01E`, R4=slot, R5=34; frame `[21, E1, <32>, 7E]` |
| 3 | `0x0BE51E` | static record at `0x0BE6D0 + ((UBYTE[FFFF8006] & 3) * 32)` → copy → `FFFF810B + slot` | staging buffer, not the mirror | `0x2F01E`, R4=slot, R5=34; frame `[21, E1, <32>, 7E]` |
| 2 | `0x0BE578` | `L = (UBYTE[FFFF8000] & 0x3F) - 6`; L>0 → copy L bytes `FFFF800A → caller` | response copy-out, not a mirror write | `0x2F01E`, R4=slot, R5=2; frame `[01, E1, 7E]` |

### 3.4 OEM frame assembly / staging handoff

- `0x2F01E`: saves R5 in R14; calls `0x2F700` (R4=slot, R5=end-index) for header formatting; calls `0x2F5DC` for slot-dependent trailer byte from ROM table `0xCDFE`; stores trailer at `FFFF810A + original R5`; loads `FFFF820E`, calls `0x2FAF0`, writes `origR5 + 1` to `FFFF820E` in the JSR delay slot.
- `0x2FAF0`: staged-frame sender; sends first staged byte from `FFFF810A` to SCI TDR `FFFFF00B`, updates SCI status/control. Callers include `0x2F01E` and `0x30114`; further references in `0x30014–0x30A94`.
- Single-byte output helper `0x2ED62`: saves registers, calls `0x35470`, writes byte to SCI TDR `FFFFF00B`, updates `FFFFF00C`. Reached from `0x35514`, `0x35526`, `0x3553A`, `0x35586`.
- Callback chain: table `0x2F0C8–0x2F0D4` entries `0x2FB48, 0x2FB6E, 0x2FC04, 0xFCA4`; `0x2FB48 → 0x2F9F2` (verified by raw opcode); `0x2FBE8` manip SCR; `0x2FC04` command-byte dispatcher with multiple comparisons.
- Immediate caller chain: `0x217F4 → 0x2ECA4 → BSR 0x2ECE6 → 0x2ED8C → … → 0x0BE48E`. Alternate entry: `0x37B18 → 0x37B98 → 0x2FB48 → 0x2F9F2`.

## 4. Command semantics and buffer-state map

- Request code 17 is the only patch-dispatchable code; the service is a structured OEM serial protocol, not a single-purpose byte transmitter.
- Request structure occupies `FFFF8000–FFFF800F`; selector at `FFFF8005`; caller destination/source pointers at `FFFF8006–FFFF8009`; response bytes at `FFFF800A+`; slot state at `FFFF8105`; staged marker at `FFFF810A + slot`; staging data at `FFFF810B + slot`; staging cursor at `FFFF820E`; secondary state at `FFFF8220`/`FFFF82E0`.
- Ops 1/3 payload: 32-byte staging copy; ops 2: variable length `L = (UBYTE[FFFF8000] & 0x3F) - 6`.

## 5. Candidate writes into the calibration mirror

| Candidate | Source | Destination | Space | Proven? | Notes |
|---|---|---|---|---|---|
| Loader init | flash `0x0C0000` + 0x800 | `FFFF6040` | RAM mirror `[FFFF6040, FFFF6840)` | **PROVEN** | `0x0BE424`; not a host live-edit |
| Resident ops 1/3 | caller / static record | `FFFF810B + slot` | staging buffer | **PROVEN (staging only)** | Not the mirror |
| Resident op 2 | `FFFF800A` → caller | caller ptr | response copy-out | **PROVEN (read-out)** | Not a write |
| Host live-RAM (WO70114 join) | `liveTuningSource[…]` | runtime-supplied ECU RAM addr | volatile ECU RAM | **PROVEN (host side)** | `updateRamISO`/`updateRamCAN` → `MemUpload` → `MemWrite` → OEM SCI (`A1 02 <addr BE> <data>`; CAN: `75 CF 46 …`). Destination bound via opaque `liveTuningRamOffset` supplied by missing editor; mirror overlap for EM43A not proven/joined |
| Host flash Program (WO70114 join) | decrypted `flashData` | ECU flash (erase/program/checksum/reset) | NVM | **PROVEN (host IL)** | `flashROMRoutine` (`34 81`/`34 82`, `WriteFlashData2` `24 <idx BE>`, checksum frame, `11 01` reset); no EM43A target-side PC proof |

## 6. Positive chains and bounded negatives

- **No complete positive calibration-mirror-write chain** from a host-controlled live-edit command through the resident service into `[FFFF6040, FFFF6840)` was established.
- **Bounded negative (established):** operations 1 and 3 stage a 32-byte payload at `FFFF810B + slot` and hand off to OEM framing `0x2F01E`; operation 2 copies bytes out. Staging and framing are not calibration stores; `0x2F01E` is not a flash-write routine.
- **Bounded negative (established):** the host live-RAM command (`A1 02 …`) is a distinct OEM SCI memory-write-by-address service from the resident selector-based staging service; the shared `A1`/`02` byte values are not an identity. The resident selector semantics differ from the host op-byte semantics.
- **Unresolved (honest):** the producer/scheduler behind the pointer table `0x217F4` and the complete command map at `0x2FC04`; the binding of host `liveTuningRamOffset` to a concrete EM43A mirror address; the meaning of the eight values at `0x0BE6F0`; full TX/RX continuation.
- **Unresolved (honest, cross-WO):** whether the host's volatile live-RAM write path is ever directed at the EM43A mirror by the missing editor, and whether any host-side path performs the subsequent NVM commit for EM43A.

## 7. NVM programming-route classification

- Host-side candidate NVM route exists in managed IL: load → validate length/checksum → request flash → erase/program/checksum/reset (WO70114). Candidate only; no EM43A target-side PC or executed sequence was joined in this WO.
- Resident-side: no proven NVM programming write into the mirror was found in the traced dispatch region; the traced service is framed as staging/response handling.

## 8. Closeout must state (WO70113)

- Whether any actual host-controlled writes into the calibration mirror were proven: **No** (as of this closeout).
- Exact source/destination/extent/first consumer: loader write proven (`0x0BE424`, flash→RAM `FFFF6040`, 0x800); no proven host→mirror write chain.
- Whether visible operations 1/2/3 were only protocol/signature handling: **Yes for staging/frame purposes** (bounded negative).
- Whether a distinct NVM write path exists: **Host candidate identified; EM43A-persisted proof not established** (unresolved).
- What exact host-side or post-tune sample is still required: pre-tune live RAM snapshot / post-commit readback sample, plus host-destination binding (`liveTuningRamOffset` → EM43A mirror) once the missing editor/UI boundary is resolved; the already-scoped post-tune artifact acquisition contract is recorded in `EVIDENCE/osiris/EM43A_POST_TUNE_READBACK_INVENTORY_2026-12-02.md` (no post-tune artifact available).

## 9. Outputs

- `EVIDENCE/osiris/EM43A_LIVE_TUNE_RAM_WRITE_PATH_2026-12-02.md` — this report.
- `EVIDENCE/osiris/EM43A_LIVE_TUNE_COMMAND_PATHS_2026-12-02.tsv` — command/handler/write/read matrix.
- `CONTROL/WO70113.md` — execution report.

## 10. Reproducibility

- Source pins: exact ROMData SHA-256, container/patch blob identities.
- IL: host managed routines (`CableInterface` `FlashMachine`/`CableInterface2`) via `dnfile`-based method-body dumps and call-graph resolution (WO70114 method anchors: `setLiveTuningMap` rid=282 rva=0x8930; `updateRamISO` rid=361 rva=0xe2f4; `updateRamCAN` rid=362 rva=0xe430; `MemWrite` rid=88 rva=0x4798; `MemUpload` rid=89 rva=0x4898; `ReadBytesIsoFast` rid=95 rva=0x4b3c; `Read32IsoFast` rid=145 rva=0x6d64; `flashROMRoutine` rid=331 rva=0xb3d4).
- ROM: patch disassembly text dumps (`T3_patch_disasm.txt`, `T3_low_disasm.txt`, `T3_out.txt`).
