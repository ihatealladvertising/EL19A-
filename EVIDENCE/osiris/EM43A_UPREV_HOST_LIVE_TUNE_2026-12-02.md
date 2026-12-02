# EM43A UpRev host live-edit, Save and ECU Program/Commit paths (2026-12-02)

**Work order:** WO70114
**Worker:** `aistudio-sh705x-worker2`
**Status:** bounded static host-code review; no installer execution, no ECU/vehicle access, no licence bypass.
**Scope:** legacy UpRev Osiris host binaries recovered from the user-supplied legacy installer payload, plus joins against the already published target-side resident/OEM protocol evidence.
**Findings disposition:** RECORD_ONLY (host provenance/protocol path work; no EL19A calibration semantic changed).

## 1. Purpose and evidence boundary

WO70114 requires three operations to be kept separate:

1. **live edit / ECU RAM update** - host sends calibration bytes to a volatile ECU RAM destination;
2. **local Save/Export** - host serialises an `.OsirisROM`/project container to local storage;
3. **ECU Program/Commit** - host drives an ECU erase/program/verify sequence that persists across power cycle.

This report follows the actual IL bodies and buffer directions. Method names alone are not treated as proof. The top-level editor UI (`ROMeditor.exe`) is **not present** in the available managed payload; that is stated explicitly as an opaque boundary rather than reconstructed from metadata names.

All host identities below were recomputed from the exact carved bytes in this session. The carving provenance is the legacy installer `UpRev Installer.exe` (SHA-256 `09cef6c1c1366cce9b9999af65f371d0a48ccf709281fe14d6d0e4ef907ba46a`, 131,871,088 bytes) as recorded in the prior inventory note; the carved `UpRev.dll` identity independently matches the previously reported SHA-256.

## 2. Versioned host asset inventory

Carved payload directory: `extracted/UpRevInstaller_PE/` (external, read-only). Each filename encodes `pe_<offset>_<size>.bin`.

| artifact_id | assembly | version | size (bytes) | SHA-256 | MVID | carved file | role in this report |
|---|---|---|---|---|---|---|---|
| `UPR-UPREV-DLL` | `UpRev` | 1.0.8957.27035 | 53,248 | `589f52a09d71e92784fa5bfc192e46a2ef1d04dda61be03ac42c9c6462e00113` | `f2b39baa-28a7-4a33-b358-7503589f2530` | `pe_006104a40_53248.bin` | Osiris container, keyset, crypto helpers, `SaveToFile` |
| `UPR-CABLE-DLL` | `CableInterface` | 1.0.8957.27036 | 192,512 | `29df41deac9511e3bbf2afadc6723a71e5b5409ec14fe2b37d831598d02eea54` | `5845ead5-93cb-4fa0-91d6-fa7317805393` | `pe_00532fe58_192512.bin` | FTDI transport, `CableInterface2`, `FlashMachine` live-RAM and flash routines |
| `UPR-CABLEMGR-DLL` | `CableManager` | 1.0.8957.27037 | 65,536 | `b80aa2cc873a08c0e863dbf2c6ac693c3d2d2f9250caa43df86903cafa4ed136` | `2b2d64b6-2d1f-4d78-9228-c1c5f4071e7f` | `pe_00535ee58_65536.bin` | cable check / licence UI only |
| `UPR-DIAG-DLL` | `DiagTool` | 1.0.8957.27037 | 151,552 | `8f8a1894ffe58fced47ac76a9b0f327a073915fb865c86cc48fb497f622cb34a` | `dc7af1b8-7823-470d-a930-88ffa8d24db9` | `pe_005375c58_151552.bin` | engineer/debug forms (stub programming, CRC helpers) |
| `UPR-GFX-DLL` | `UpRevGraphics` | 1.0.8957.27035 | 196,608 | `31f1551f9419ed5bd1f57855808f35ed567e609330abc4582c11da43fab6f98f` | `3bdc4346-8847-450c-a201-a4848e630bdc` | `pe_006111a40_196608.bin` | colour/gradient controls, `FlashOptions` dialog |
| `UPR-UTIL-DLL` | `Utilities` | 1.0.8957.27035 | 32,768 | `37be1faee1561cfc821313a55ee1dbf49528f3dfd0260a7ad42162cf5175cee7` | `0ac038d7-6952-4a06-9610-0f8c119d3c72` | `pe_006141a40_32768.bin` | byte-array helpers used by container writer |

Additional carved assemblies inspected for completeness (not transport/editor): `Database` 1.0.0.0 `fa226237...` (`pe_00536ee58_28160.bin`), `ROMdownloader` 1.0.0.0 `bb605c01...` (`pe_005c2f2c8_93696.bin`), `FileDlgExtenders` 1.3.0.0 `d1782a31...` (`pe_005bdc1e8_44544.bin`).

Same-named binaries were not conflated. `TunerSuite.exe` is native and Wibu AxProtector-wrapped; it was not executed, deprotected or emulated. The current TunerSuite managed code is therefore out of reach, and this report deliberately stays on the legacy managed payload.

## 3. IL anchors

All RVAs are method RVAs inside the stated assembly. IL was dumped with a metadata/IL dumper and method bodies were extracted verbatim.

### 3.1 Transport and RAM primitives (`CableInterface`)

| method | rid | rva |
|---|---|---|
| `CableInterface2::MemWrite` | 88 | `0x4798` |
| `CableInterface2::MemUpload` | 89 | `0x4898` |
| `CableInterface2::mem_write_iso` | 86 | `0x4684` |
| `CableInterface2::mem_write_can` | 87 | `0x470c` |
| `CableInterface2::Read32IsoFast` | 145 | `0x6d64` |
| `CableInterface2::ReadBytesIsoFast` | 95 | `0x4b3c` |
| `CableInterface2::address_to_bytes` | 85 | `0x465d` |
| `CableInterface2::SendGenericPacket` | 105 | `0x5180` |
| `CableInterface2::WriteFlashData2` | 126 | `0x5bd4` |
| `CableInterface2::FTDIInterface::FT_*` | ImplMap | native P/Invoke |

`CableInterface2` is the only assembly in this payload that references `FTD2XX.DLL` (ImplMaps `FT_OpenEx`, `FT_Read`, `FT_Write`, `FT_SetUSBParameters`, `FT_Purge`, `FT_Close`, `FT_GetStatus`, `FT_ListDevices`, `FT_SetTimeouts`, `FT_SetLatencyTimer`). `UpRev.dll` has **zero** ModuleRefs/ImplMaps and cannot itself perform transport.

### 3.2 Live-RAM path (`CableInterface.FlashMachine`)

| method | rid | rva |
|---|---|---|
| `setLiveTuningMap` | 282 | `0x8930` |
| `updateRamISO` | 361 | `0xe2f4` |
| `updateRamCAN` | 362 | `0xe430` |
| `stopLiveTuning` | 283 | `0x8998` |
| `RequestRAMDump` | 319 | `0xa434` |
| `get_LiveTuningActiveMap` | 220 | `0x817b` |
| `data_log_and_live_tune_routine` | 315 | `0xa298` (stub, throws) |

### 3.3 ECU Program/Commit path (`CableInterface.FlashMachine`)

| method | rid | rva |
|---|---|---|
| `LoadOsirisROM` | 266 | `0x84fc` |
| `RequestFlash` (load key/data wrapper) | 278 | `0x8838` |
| `RequestFlash` (mode selection) | 277 | `0x87a8` |
| `RequestFlashCAN` | 279 | `0x8909` |
| `flashROMRoutine` | 331 | `0xb3d4` |
| `flash_sh2a_routine` | 374 | `0xf374` |
| `setFlashSize` | 371 | `0xf1f4` |
| `WriteEncryptedImage` | 376 | `0xf73c` |

### 3.4 Local Save path (`UpRev`)

| method | rid | rva |
|---|---|---|
| `UpRev.OsirisROM::SaveToFile(string)` | 255 | `0x58a7` |
| `UpRev.OsirisROM::SaveToFile(string,?,bool)` | 256 | `0x58b2` |
| `UpRev.OsirisROM::SaveToFile(string,?,bool,bool)` | 275 | `0x5ed8` |
| `UpRev.OsirisROM::SaveToFile2` | 259 | `0x5978` |
| `UpRev.OsirisROM::ToUpRevFile` | 276 | `0x5efc` |
| `UpRevFile.UpRevFile::SetChunkData` | 50 | `0x2bf8` |
| `UpRevFile.UpRevFile::WriteToFile` | 52 | `0x2c84` |

## 4. Live-edit model (host side)

### 4.1 State held by `FlashMachine`

The relevant fields are (all IL-confirmed):

| field | type | meaning |
|---|---|---|
| `flashData` | `byte[]` | complete working ROM image |
| `liveTuningSource` | `byte[]` | source image/slice the editor mutates |
| `liveTuningSourceOffset` | `uint` | offset of the active map inside `liveTuningSource` |
| `liveTuningRamOffset` | `uint` | ECU RAM destination base |
| `liveTuningMapSize` | `uint` | active map length |
| `liveTuningActiveMap` | `uint` | active map identifier |
| `liveTuningRamCopy` | `byte[]` | mirror of what the ECU currently holds |
| `liveTuningCancelled` | `LiveTuningCancelDelegate` | cancellation callback |

`setLiveTuningMap(byte[] source, uint sourceOffset, uint ramOffset, uint mapSize, uint activeMap, LiveTuningCancelDelegate cancel)` stores those six values under a monitor lock; it performs **no** transport I/O.

`stopLiveTuning()` nulls `liveTuningRamCopy`/`liveTuningSource` and zeroes the offset/size/active-map fields.

`data_log_and_live_tune_routine` is the `DataLogAndLiveTune` state worker; its body throws `"datlogging not implemented in FlashMachine"`. It is **not** the live-tune writer.

### 4.2 Working-image / dirty-state model

This is a **full-image plus RAM mirror with compare-on-send** model, not an explicit dirty-cell list:

- `flashData` holds the whole working ROM image (`LoadOsirisROM` stores the decrypted `OsirisROM.DecryptedROM` there; `RequestFlash` also accepts a raw `byte[]`).
- `liveTuningSource` points at the edit buffer (a slice of the project/ROMData image). The editor mutates it in place; the available assemblies do not expose the edit UI.
- `liveTuningRamCopy` is lazily initialised by `updateRamISO`/`updateRamCAN` via a 32-byte-at-a-time read (`ReadBytesIsoFast(liveTuningRamOffset, liveTuningMapSize)`).
- On every update call, the host copies `liveTuningMapSize` bytes from `liveTuningSource + liveTuningSourceOffset` into a temporary buffer under the monitor, then compares that buffer against `liveTuningRamCopy` **byte by byte in 32-byte windows**. A window is sent only if at least one byte differs; the mirror is updated after a successful write.

Consequence: there is no persistent dirty-bit map and no host-side address/value queue. Granularity at the transport is a 32-byte block, even when a user changed one cell. The *semantic* edit granularity (single cell vs whole table) is decided by the missing editor and cannot be established from these assemblies.

### 4.3 Wire commands emitted by the live-RAM path

`updateRamISO` -> `MemUpload(liveTuningRamOffset + blockOffset, buffer, blockOffset, 32, false)` -> `MemWrite(addr, 32-byte slice, flag=false)` -> `SendGenericPacket` -> FTDI.

`MemWrite` (`rid=88`) builds one of two frames (32-bit address big-endian, confirmed by `address_to_bytes` `rid=85`):

- flag `false` (used by `updateRamISO`): `A1 02 <addr[31:24]> <addr[23:16]> <addr[15:8]> <addr[7:0]> <data...>`; success requires reply byte 0 = `0x66` and reply byte 2 = `0xE1`.
- flag `true` (alternate path): `23 A1 02 <addr...> <data...>`; success requires reply byte 0 = `0x66` and reply byte 2 = `0x63`.

`mem_write_iso` (`rid=86`) sends `A1 02 <addr...> <data...>` and requires reply `0x66 .. 0xE1`.
`mem_write_can` (`rid=87`) sends `75 CF 46 <addr...> <data...>` and requires reply byte 0 = `0x66` and reply byte 2 = `UDSResponse(0x23)`.

`Read32IsoFast` (`rid=145`) sends `A1 01 <addr...>` and requires reply `0x66 .. 0xE1`, then copies 32 bytes from reply offset 3. `ReadBytesIsoFast` loops `Math.Min(32, remaining)` over `Read32IsoFast`.

Address width/domain: 32-bit unsigned, big-endian on the wire, emitted as a 4-byte field. The available host code contains **no literal EM43A calibration address** (`0xFFFF6040`, `0xFFFF6840`, `0x0BE48E`, `0xFFFF8005` are absent). The destination is supplied at runtime through `setLiveTuningMap(..., ramOffset, ...)` by the missing editor.

## 5. Local Save / Export path

`OsirisROM::SaveToFile(path, ...)` (`rid=275`) is:

1. `ToUpRevFile(...)` (`rid=276`) builds a `NissanFlash.NismoFlashFile` (an `UpRevFile.UpRevFile` subclass), sets `FileDescription = "UpRev Osiris ROM File"`, version major/minor, and obtains a `ROMData` chunk copy via `GetChunkCopy("ROMData ")`.
2. Depending on password/vendor/tune arguments it decrypts the chunk copy with `NissanUtils.decryptArray(chunk, ROMKey>>16, ROMKey)`, optionally rewrites the signature (`ModifySignature` at offset 162/161 using `VendorId`), and re-encrypts with `NissanUtils.encryptArray`.
3. It writes chunks with `SetChunkData(chunkId, bytes)`: `ROMData `, and depending on inputs `Password `, `EncrData`, plus copies of existing chunks `StubName`, `Keys    `, `CELData2`, `Password`, `Verify  `, `Notes   `, `TuneDesc`, `TuneVer`. Tune metadata is set via `NismoFlashFile.setTuneDesc`/`setTuneVer`/`setBitmap`.
4. `WriteToFile(path)` (`rid=52`) opens `new FileStream(path, FileMode.Create/OpenOrCreate)` and a `BinaryWriter`, writes a fixed 96-byte header (description, version, chunk count at offset 72), then every `FileChunk.WriteToBinaryWriter`.

`SaveToFile2` (`rid=259`) is an alternate writer that reads the existing `ROMData ` chunk, allocates `chunk.Length + 8`, and writes a version-2 container.

`SetChunkData` (`rid=50`) only constructs a `FileChunk` (`set_ID`, `set_Data`, `set_OB=1`) and calls `AddChunk`; it is purely in-memory.

**Conclusion:** the Save path is a local filesystem/container serialisation. It contains no `CableInterface`, `diagInterface`, `SendGenericPacket`, `MemWrite`/`MemUpload`, `FT_*` or `FlashMachine` call. Saving an artifact therefore does **not** prove or perform an ECU write. This directly supports H4.

## 6. ECU Program/Commit path

### 6.1 Entry and image loading

- `LoadOsirisROM(OsirisROM)` (`rid=266`) validates `RomImage` length (`isValidROMLength`), verifies `DecryptedROM` checksum (`NissanChecksum.ChecksumValid`), stores `keyUnlock`, `keyStub`, `keyROM`, `checksum`, `stubName`, `verify`, and sets `flashData = DecryptedROM`. If the checksum is bad it errors out.
- `RequestFlash(byte[] rom, ?, bool useCAN)` (`rid=278`) rejects internal states 8/9 (no cable/ECU), clears live tuning, accepts only ROM lengths {524288, 1048576, 1310720, 1572864, 2097152}, stores `flashData = rom`, and sets `InternalState = 44`.
- `RequestFlashCAN` (`rid=279`) = `LoadOsirisROM` then `RequestFlash`.
- `Guard: checkIfSkippingFlash` is a `MessageBox` confirmation, not a write.

### 6.2 `flashROMRoutine` (`rid=331`)

For a CAN-capable ECU: `resetCAN(2016, 2024)`, `SetCANSessionType(250)`.

Erase/programming sequence actually emitted:

1. Up to 6 attempts: `SendGenericPacket(0, {0x34, 0x81})`, requiring reply byte 0 = `0x66` and reply byte 2 != `0x7F`; 1000 ms retry sleep.
2. Up to 16 attempts: `SendGenericPacket(0, {0x34, 0x82}, timeout 10000)`, same reply test.
3. For every 32-byte block of `flashData`: copy block, `NissanUtils.encryptArray(block, keyROM>>16, keyROM)`, then `WriteFlashData2(blockIndex (16-bit), block, 0)`, retried up to 15 times per block and up to 3 outer rounds; progress reported as percent of `progressSize`.
4. After the last block, `status_message(19)`, then a checksum frame: a 3-byte array whose bytes 1-2 are `checksum >> 8` and `checksum & 0xFF` (byte 0 comes from a data-initialised 3-byte static array; the exact byte was not resolved from the token), sent with `SendGenericPacket(0, frame, 10000)`. Success is tested as reply byte 2 != `0x7F`.
5. Up to 5 attempts of `SendGenericPacket(0, {0x11, 0x01}, 10000)` (ECU reset), then `InternalState = 49`.

`WriteFlashData2` (`rid=126`) sets `txData = {0x24, index>>8, index&0xFF}`, sends a 12-byte prepared header + those 3 bytes + the 32-byte encrypted block directly through FTDI (`FT_Purge`, `sendData`, `FT_Purge`), waits up to 5000 ms for a packet with `getPacket`, and returns success when packet byte 0 = `0x06`.

`flash_sh2a_routine` (`rid=374`) is the SH-2A variant: it computes a flash size via `setFlashSize` (524288 / 458752 / 196608 / 1310720 / 2097152 depending on ROM type and ARC status), constructs `Checksum` objects, and reuses the same loader/stub upload helpers (`flashUploadStubRoutine`, `loader10/50/80UploadStubRoutine`).

### 6.3 What is and is not established

- **Established:** a complete host-side persistent programming sequence exists in IL: image load, length/checksum gates, erase requests, 32-byte encrypted block programming with index, checksum finalisation, ECU reset. Buffer direction is host -> ECU.
- **Not established:** that this sequence is the one used for EM43A by the missing editor, and that the EM43A target executes it. No EM43A target-side PC for the `0x34`/`0x24`/`0x11` sequence is proven in the resident evidence. The generic Nissan flash path must not be promoted to EM43A persistence proof.

## 7. Target-side cross-reference (existing resident/OEM evidence)

Source: `EVIDENCE/osiris/OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md` (blob `faeabb56906f28dbed5a7ad1e9fe044340ecf9a1`) and `EVIDENCE/osiris/OSIRIS_RESIDENT_EXTENSION_2026-12-01.md`.

The resident dispatch hook at `0x0BE48E`:

- tests `UBYTE[FFFF8003]` against `0xA1` (byte compare against sign-extended `FFFFFFA1`);
- reads operation selector `UBYTE[FFFF8005]`; selector 1/2/3 selects a local writer, invalid falls through to OEM handler `0x34214` with request code 18, failed guards fall through with request code 17;
- op 1 copies 32 bytes from a caller pointer at `FFFF8006-FFFF8009` into `FFFF810B + slot`, then calls `0x2F01E` with R4=slot, R5=34;
- op 3 copies one of four static 32-byte records at `0x0BE6D0 + ((UBYTE[FFFF8006] & 3) * 32)` into `FFFF810B + slot`, then `0x2F01E` R5=34;
- op 2 copies `L = (UBYTE[FFFF8000] & 0x3F) - 6` bytes from `FFFF800A` back to a caller-supplied destination, then `0x2F01E` R5=2.

Observed frame examples (conditional on slot=1): ops 1/3 -> `[21, E1, <32 bytes>, 7E]`; op 2 -> `[01, E1, 7E]`.

Critical distinctions:

1. **The resident `0x0BE48E` service is not a calibration-RAM writer.** Its ops 1/3 stage a 32-byte payload into `FFFF810B + slot` and hand it to OEM frame assembly `0x2F01E`; its op 2 copies bytes *out* to a caller pointer. None writes into `FFFF6040-FFFF683F`.
2. **The host live-RAM command does not match the resident service.** Host writes are `A1 02 <addr> <data>` (OEM SCI "write memory by address") and host reads are `A1 01 <addr>`. The resident service is keyed on a different request structure (`UBYTE[FFFF8003]`, `UBYTE[FFFF8005]`, caller pointers at `FFFF8006`). The numeric `A1`/`02` coincidence is not an identity: in the host frame `A1 02` are the first two bytes, whereas the resident selector lives at `FFFF8005`; and resident selector `2` is a read-back operation, not a write.
3. **No host constant references the mirror.** The host never emits `FFFF6040`, `FFFF6840`, `FFFF8005` or `FFFF8000`; `liveTuningRamOffset` is supplied externally by the missing editor. Therefore the host's live path cannot be joined to the precise EM43A mirror without the missing caller.
4. **Target page layout supplies no selector for `liveTuningActiveMap`.** `EVIDENCE/osiris/EM43A_MAP_SELECTION_TRACE_2026-12-01.md` (WO70111, Worker 3) shows five byte-identical 0x800-byte pages at `0x0C0000-0x0C27FF`; only page 0 is referenced, and the init hook copies exactly `0x800` bytes from `0x0C0000` to `FFFF6040`. No reachable selector state, no `base + index*0x800` code and no consumer of pages 1-4 was found. Consequently the host's `liveTuningActiveMap` / `mapSize` are host-side identifiers; no proof binds them to a target page index, and live tuning of the `FFFF6040` copy is a host/RAM operation with no demonstrated nonvolatile or page-switch semantics.

Net: the host live-RAM path is an OEM memory-write service whose ROM handler is **not yet traced**. The resident UpRev patch service is a separate constrained staging/request service. WO70113 (target-side resident command/RAM-write) remains the correct place to establish any precise store into `[FFFF6040, FFFF6840)`. The WO70111 bounded negative additionally removes any page-selection target that could have mapped `liveTuningActiveMap` onto the five flash pages.

## 8. Opaque boundaries

1. **`ROMeditor.exe` is absent from the 125 carved managed assemblies.** It appears only as a filename string in the native 14 MB payload `pe_0045ab5b8_14163968.bin`. The scalar/table edit UI, the call into `setLiveTuningMap`, the `liveTuningRamOffset` value, the Save menu action and the Flash/Program menu action are therefore **unavailable**. Any claim about which UI gesture triggers which path would be fabrication.
2. No available assembly instantiates or drives `FlashMachine` except `CableInterface`'s own `DTCListener`/`MBListener`. `DiagTool` only calls static `CRC16`/`FormatCANStub`; `UpRevGraphics` contains no flash/live-tune calls, only `FlashOptions` dialog buttons that set `FlashChoice` and close.
3. `TunerSuite.exe` is AxProtector-protected native code; it was not executed or deprotected. Current-product protocol compatibility with the legacy payload is unproven.
4. The 3-byte checksum prefix byte in `flashROMRoutine` is data-initialised (token `D6876C0B...`, `__StaticArrayInitTypeSize=3`); bytes 1-2 are proven, byte 0 was not resolved from the IL data.

## 9. Hypothesis results

| Hypothesis | Result | Basis |
|---|---|---|
| H1 - immediate individual cell/field writes | **Weakened at transport level** | Transport granularity is a 32-byte block diff; a one-cell change still produces a 32-byte `MemUpload`. The UI trigger is opaque. |
| H2 - batched table/page/block writes | **Supported (32-byte blocks)** | `updateRamISO/CAN` diffs `liveTuningMapSize` in 32-byte windows and sends only changed windows. Whole-table sending would occur only if every window changed. |
| H3 - separate host working image + dirty state | **Supported** | Full `flashData` image, `liveTuningSource` edit slice, `liveTuningRamCopy` mirror; dirty state derived per call, no explicit dirty list. |
| H4 - Save writes only a local project/file | **Supported** | `SaveToFile` -> `ToUpRevFile` -> `SetChunkData` -> `WriteToFile(FileStream/BinaryWriter)`; no transport call. |
| H5 - distinct Flash/Program commits persistent memory | **Host path supported; target persistence unresolved** | Full IL erase/program/checksum/reset sequence exists; no EM43A target-side proof and no joined UI caller. |
| H6 - legacy editor exposes the path; modern tool opaque | **Partially supported** | Legacy managed `CableInterface`/`UpRev` is fully inspectable; the top-level legacy editor `ROMeditor.exe` and modern protected TunerSuite are not. |

## 10. Cross-workorder joins

- **WO70107 / WO70113:** the resident `0x0BE48E` selector/`0x2F01E` framing evidence is reused, not repeated. This report adds the negative that the host live-RAM command is a different service and does not address the resident mirror. The precise store into `[FFFF6040, FFFF6840)` remains WO70113's acceptance target.
- **WO70114 prerequisite:** none; executed directly from host IL plus the already-closed target reports.

## 11. Reproduction

- Identity: `dnfile` metadata read for `Assembly.Name`/`MajorVersion`/`MinorVersion`/`BuildNumber`/`RevisionNumber`, `Module.Mvid`, plus SHA-256 over exact file bytes.
- IL: generalized `dnfile`-based method-body dumper over `MethodDef.Rva`; method bodies extracted by name; call paths resolved with a call-graph index over all 541 `CableInterface` methods.
- Every byte sequence quoted above is taken from the cited method body, not from a name or a prior note.

## 12. Readback

Published together with `EM43A_UPREV_HOST_METHOD_PATHS_2026-12-02.tsv` and `CONTROL/WO70114.md`; remote readback of all three paths is recorded in `CONTROL/WO70114.md` before the WO is marked CLOSED.
