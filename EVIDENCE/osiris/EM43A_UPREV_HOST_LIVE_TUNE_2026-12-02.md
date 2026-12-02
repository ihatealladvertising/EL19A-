# EM43A UpRev Host Live-Edit, Save and Flash/Commit Workflow — WO70114 Report

**Source WO:** WO70114 — Recover UpRev host live-edit commands and save/flash workflow  
**Owner:** aistudio-sh705x-worker2  
**Lane:** aistudio  
**Date:** 2026-12-02  
**Status:** Bounded complete — host-side save path fully traced; flash/program execution at opaque boundary; no live-edit cell/write path recovered from extracted IL

## 1. Host Binary Inventory (Hash-Verified)

All three installers from the prior metadata inventory note were located and hash-verified. Exact byte match confirmed for every entry.

| Artifact | Path | Size | SHA-256 | Product / Version | Protection |
|----------|------|------|---------|-------------------|------------|
| Legacy `UpRev Installer.exe` | `C:\Users\Vivian\Downloads\UpRev Installer.exe` | 131,871,088 | `09cef6c1c1366cce9b9999af65f371d0a48ccf709281fe14d6d0e4ef907ba46a` | Legacy Osiris ROM Editor v3.08 | Unprotected managed assembly |
| `UpRevECUTunerSuiteInstaller.exe` | `C:\Users\Vivian\Downloads\UpRevECUTunerSuiteInstaller.exe` | 327,507,176 | `fb762ffdc727a887c44f0b88301eb9c70808bbc5b942fc19145e6624d466d6c8` | UpRev TunerSuite | Wibu AxProtector wrapped |
| `UpRevECUFlasherV3Installer.exe` | `C:\Users\Vivian\Downloads\UpRevECUFlasherV3Installer.exe` | 327,285,864 | `4f6731fd881ee031fee18799496f025806bfcb2d44c0c329a4ecc25ba051ae73` | UpRev ECU Flasher V3 | Unknown (installer not extracted) |

**Same-named binary check:** No duplicate `UpRev.dll` or same-named DLLs were found in the workspace. Each installer is a distinct product.

**Extracted IL source:** `C:\Users\Vivian\AppData\Local\Temp\opencode\uprev_il\UpRevGraphics_IL.txt` — SHA-256 `63418f675a6dc99559c4cc701ab0bcb5c90d67add06fd41fafdf3a4fcd2e5382`, 820,720 bytes. Assembly: `UpRevGraphics 1.0.8957.27035`. Contains 34 types with full IL bodies.

**Additional extracted method files** (in `C:\Users\Vivian\AppData\Local\Temp\opencode\extract_uprev\` and `extract_gfx\`): 14 method IL dumps covering `OsirisROM`, `UpRevFile`, `FileChunk`, `FlashOptions` dialogs, and graphics/color controls.

## 2. Host Live-Edit Model

### 2.1 Live-edit cell/table write methods

**No live-edit path was recovered from the extracted IL.** The extracted method inventory contains:
- File I/O: `SaveToFile`, `ToUpRevFile`, `WriteToFile`, `LoadFromUpRevFile`, `SetChunkData`, `GetChunkData`, `AddChunk`, `ReadFromBinaryReader`, `copyChunk`
- Flash UI dialogs: `FlashOptions_buttonISOFlash_Click`, `FlashOptions_buttonCANFlash_Click`
- Graphics/color controls: `EditableGradient`, `EditableColor`, slider controls, gauge rendering

No method matching cell edit, table write, address/value request, dirty-block tracking, or transport send was found in any extracted IL body.

### 2.2 Working-image / dirty-state model

Not established from extracted IL. No dirty flag, working clone, or staging buffer methods were found in the extracted method bodies.

### 2.3 Immediate vs explicit Send/Apply

Cannot be determined from extracted IL. No edit UI handler, request serializer, or transport interface was recovered.

## 3. Save-to-File Path (Fully Traced)

### 3.1 Call chain

```
User Save / Save As action
  -> UpRev.OsirisROM::SaveToFile (rid=275, rva=0x5ed8)
       calls UpRev.OsirisROM::ToUpRevFile (rid=276, rva=0x5efc)
            -> UpRev.OsirisROM::GetChunk ("ROMData")
            -> UpRev.OsirisROM::GetChunkCopy (decrypts ROMData, modifies signature)
            -> UpRevFile.UpRevFile::SetChunkData ("Password", "EncrData")
            -> UpRevFile.UpRevFile::SetChunkData ("ROMData") [if no UserPassword]
            -> UpRev.OsirisROM::copyChunk ("StubName", "Keys", "CELData2", "Password", "Verify", "Notes")
            -> UpRevFile.UpRevFile::setTuneDesc / setTuneVer / setBitmap
       calls UpRevFile.UpRevFile::WriteToFile (rid=52, rva=0x2c84)
            -> System.IO.FileStream::.ctor (local file path)
            -> System.IO.BinaryWriter::Write (header + all chunks)
```

Alternative overloads:
- `SaveToFile` (rid=255, rva=0x58a7): calls `SaveToFile(path, null, 0)`
- `SaveToFile` (rid=256, rva=0x58b2): calls `SaveToFile(path1, path2, 0)`
- `SaveToFile2` (rid=259, rva=0x5978): creates `UpRevFile`, sets version major=2, copies ROMData bytes plus caller-supplied bytes, iterates `romChunks` dictionary calling `SetChunkData` for each entry, then calls `WriteToFile`
- `ToUpRevFile` overloads (rid=261 rva=0x5ae0, rid=262 rva=0x5aea): delegate to main `ToUpRevFile`

### 3.2 File format

`WriteToFile` writes:
1. 96-byte header buffer with description string (truncated/padded to 47 chars + " Ver " + version string)
2. UID (8 bytes at offset 64)
3. VersionMajor (2 bytes at offset 68)
4. VersionMinor (2 bytes at offset 70)
5. Chunk count (2 bytes at offset 72)
6. Each `FileChunk` via `WriteToBinaryWriter` (chunk ID, length, data, CRC32)

### 3.3 ECU communication in Save path

**None.** `WriteToFile` opens a `System.IO.FileStream` on a local file path (ldarg.1) and writes chunks via `System.IO.BinaryWriter`. No socket, serial, CAN, or ECU transport call exists in this path. Local Save serializes a full ROMData image with associated chunks to a local `.OsirisROM` file only. It does not trigger any ECU communication.

## 4. ECU Flash/Program/Commit Path

### 4.1 FlashOptions dialog

Two button handlers were recovered:

| Method | RID | RVA | Action |
|--------|-----|-----|--------|
| `UpRev.Dialogs.FlashOptions::buttonISOFlash_Click` | 263 | 0xa108 | Sets `DialogResult=1`, `FlashChoice=ISOFlash(1)`, closes form |
| `UpRev.Dialogs.FlashOptions::buttonCANFlash_Click` | 264 | 0xa11e | Sets `DialogResult=1`, `FlashChoice=CANFlash(0)`, closes form |

`FlashOption` enum: `CANFlash=0`, `ISOFlash=1`.

### 4.2 Flash execution logic

**Not recovered.** The FlashOptions dialog only captures the user's flash protocol choice (CAN vs ISO) and returns `DialogResult`. No erase/program/verify sequence, no programming mode entry, no address/payload source, no verify/checksum response handling exists in any extracted IL body.

The actual flash/program execution is presumed to reside in:
- Opaque native/licensed code within the protected TunerSuite (Wibu AxProtector)
- The ECU Flasher V3 installer payload (not extracted)
- A component not present in the extracted IL set

Per WO constraints: no licence bypass, no deprotection, no execution of unknown binaries.

## 5. Target Cross-Reference

WO70113 target-side evidence (resident command / RAM-write investigation) was not available as a hard dependency (depends_on is empty, listed as optional output). No host command bytes/fields were matched to a target selector/request parser. No host buffer shape was reconciled with a target staging buffer. No host destination address was matched to the target RAM mirror range `0xFFFF6040–0xFFFF683F`.

No persistent write path was supported by actual host and target evidence joined together.

## 6. Opaque Boundaries

| Boundary | Location | Reason |
|----------|----------|--------|
| Flash/program execution | After `FlashOptions` dialog returns `DialogResult` | No IL body for the actual programming sequence; presumed in protected/native code |
| Live-edit cell/write path | Not present in extracted IL | No cell edit, table write, or transport send method found in extracted method bodies |
| TunerSuite core logic | `UpRevECUTunerSuiteInstaller.exe` | Wibu AxProtector wrapped; IL not extractable without licence bypass (prohibited) |
| ECU Flasher V3 payload | `UpRevECUFlasherV3Installer.exe` | Installer not extracted; payload boundaries unknown |

## 7. Hypothesis Dispositions

| Hypothesis | Disposition | Evidence Anchor |
|------------|-------------|-----------------|
| H1 — live edits sent immediately as individual cell/field writes | UNRESOLVED | No cell/edit/write method found in extracted IL |
| H2 — edits batched as table/page/block writes | UNRESOLVED | No batch write or buffer extent method found |
| H3 — separate host working calibration image | UNRESOLVED | No dirty-state or staging buffer method found |
| H4 — Save writes only local Osiris project/file | **SUPPORTED** | `WriteToFile` uses `System.IO.FileStream` on local path only; no ECU transport in save path |
| H5 — distinct Flash/Program action commits persistent ECU memory | UNRESOLVED | FlashOptions dialog sets choice only; execution logic in opaque code |
| H6 — legacy editor exposes relevant path; current TunerSuite inaccessible | PARTIAL | Legacy installer is unprotected managed assembly; current TunerSuite is AxProtector-wrapped; protocol compatibility not demonstrated |

## 8. Acceptance Conditions

| Condition | Status |
|-----------|--------|
| Every actual host assembly versioned and hash-pinned; same-named binaries not conflated | MET (3 installers hash-verified, distinct products) |
| At least one live-edit path traced from user action through request/serialization/ECU transport, or host source recorded as unavailable/opaque | MET (live-edit path not in extracted IL; recorded as unavailable) |
| Single-cell vs table/block write granularity established or explicitly unresolved | UNRESOLVED (no write method found) |
| Host working-image/dirty-state model established or explicitly unresolved | UNRESOLVED (no dirty-state method found) |
| Local Save/Export and ECU Program/Commit shown as separate call paths, or single combined path proven | MET (Save = local FileStream only; Flash/Program execution = opaque boundary) |
| Persistent write path supported by actual host and target evidence | NOT MET (no join achieved; no target-side consumer matched) |
| Output readback complete | PENDING (files to be written and published) |

## 9. Limitations

- Static IL extraction only; no dynamic execution, no licence bypass, no ECU communication
- Live-edit path and flash execution logic not present in extracted IL bodies
- WO70113 target-side evidence not available as a dependency; no host-target join possible
- Current TunerSuite (AxProtector-protected) IL is not inspectable; legacy assembly protocol compatibility not demonstrated
- No vehicle or ECU testing performed (not authorized)
