# EM43A UpRev-Added Lookup Object at Mirror Offset 0x0020 — WO70116 Object Dossier

**Source WO:** WO70116 — Characterize the UpRev-added EM43A lookup object at mirror offset 0x0020  
**Owner:** aistudio-sh705x-worker3  
**Lane:** aistudio  
**Date:** 2026-12-02  
**Status:** Bounded complete — object verified, no verified reader

## 1. Source Identities

| Input | Path | Identity |
|-------|------|----------|
| Tuned decrypted ROMData | `EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin` | 1 MiB; SHA-256 `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` |
| Stock decrypted ROMData | `EVIDENCE/osiris/EM43A Back To Stock.OsirisROM.romdata.bin` | 1 MiB; SHA-256 `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c` |
| Resident-extension report | `EVIDENCE/osiris/OSIRIS_RESIDENT_EXTENSION_2026-12-01.md` | blob `2df7e99f05556d8a3c4d01c457030676a20c43b2` |
| Low-region disassembly | `EVIDENCE/osiris/T3_low_disasm.txt` | blob `c40d68ace698f5ff29cc44a3eaa825c3b3c7e92e` |
| Patch disassembly | `EVIDENCE/osiris/T3_patch_disasm.txt` | blob `0cfc40ba8d6dd2b508f984e0ff8e1b08436ae51e` |
| Full analysis log | `EVIDENCE/osiris/T3_out.txt` | blob `c40cd706abe88ff8fc926c09220fe96797f1d7cc` |
| Patch extraction manifest | `EVIDENCE/osiris/UPREV_EM43A_PATCH_0BE424_0BE710.manifest.json` | blob `85a281a1e786d4916ec083231fe8c4ef5f3e52d2` |

## 2. Object Bytes and Placement (Revalidated)

### 2.1 Tuned image at ROM EA 0x0C0020–0x0C011F (256 bytes)

- SHA-256: `5fd59e139adf98130fb2b9ffdff3fce21e7fce8c70128149b1c18f5ce0712f5e`
- Non-zero bytes: 256 / 256
- Unique values: 43
- Value range: 0x22–0x5D
- First byte: 0x3C

### 2.2 Duplicate at ROM EA 0x7100–0x71FF (256 bytes)

- SHA-256: `5fd59e139adf98130fb2b9ffdff3fce21e7fce8c70128149b1c18f5ce0712f5e`
- **Byte-for-byte identical** to the object at 0x0C0020

### 2.3 Stock image comparison

| Location | Stock SHA-256 | Stock content | Tuned identical? |
|----------|--------------|---------------|------------------|
| 0x0C0020–0x0C011F | `3d6876a0146de8576eb2395a858de1213d1b92c65b779df3a331cfd5a4584546` | 0xFF fill (256/256 bytes) | No |
| 0x7100–0x71FF | `3d6876a0146de8576eb2395a858de1213d1b92c65b779df3a331cfd5a4584546` | 0xFF fill (256/256 bytes) | No |

Both stock locations are 0xFF fill (erased). The tuned image contains populated data at both locations. **This confirms the object is UpRev-added.**

### 2.4 Structure (observed, not inferred as semantics)

Organized as 16 rows × 16 columns of uint8:
- Rows 0–2: start with 0x3C, decreasing pattern
- Rows 3–15: start with 0x5D / 0x5B / 0x5C, decreasing pattern
- No assertion of 1D vs 2D orientation, axis count, or element meaning is made from byte patterns alone

## 3. Address-Domain Mapping

| Domain | Address | Notes |
|--------|---------|-------|
| ROM EA (tuned) | `0x0C0020–0x0C011F` | Primary object location |
| ROM EA (tuned) | `0x7100–0x71FF` | Byte-identical duplicate |
| File offset | `0x0C0020–0x0C011F` | Verified equal to ROM EA (flat image) |
| File offset | `0x7100–0x71FF` | Verified equal to ROM EA (flat image) |
| RAM EA (loaded) | `0xFFFF6060–0xFFFF6160` | Via page-zero loader copy |

### 3.1 Loader proof

The init hook at `0x0BE424` copies exactly `0x800` bytes from flash `0x0C0000` (page 0) to RAM `0xFFFF6040`, guarded by `0xAA5555AA` at `0xFFFF6004`. Mirror-relative offset `0x0020` corresponds to RAM `0xFFFF6060`. The object extent `[0x0C0020, 0x0C0120)` maps to RAM `[0xFFFF6060, 0xFFFF6160)`.

## 4. Pointer/Literal References to the Object

| Literal location | Value | Interpretation |
|------------------|-------|----------------|
| Flash `0x7580` | `0xFFFF6060` | RAM mirror of object base; stored in data table area, not code |
| Flash `0x7520` | `0x000BFFFD` | Flash address; unrelated to object |
| Flash `0x7578` | `0x000BFF90` | Flash address; ramp table area |
| Flash `0x757C` | `0x000BFFA0` | Flash address; ramp table area |

No 32-bit BE value equal to `0x0C0020` or `0xFFFF6060` was found in any executable code region. The only occurrence of `0xFFFF6060` is as a static literal in the data table at `0x7580`.

## 5. Apparent Lookup Routine at 0x0073C0

### 5.1 Disassembly

The region `0x73C0–0x74DC` (284 bytes) disassembles as SH-2 instructions including:
- Loads pointer-table literals from `0x7560`–`0x7584`
- Reads words from RAM `0xFFFF605E`, `0xFFFF85D6`, `0xFFFF8496`, `0xFFFF85AE`
- Reads byte from flash `0x000BFFFD` (via literal at `0x7520`)
- `jsr @r1` where `r1 = [0x7584] = 0x0002676C` (two call sites at `0x73F8` and `0x7424`)
- Passes `r4 = 0xFFFF6060` (object base in RAM) as table pointer to first call

### 5.2 Reachability: UNREACHABLE

- No branch (`bra`/`bsr`/`bf`/`bt`) targets any address in `0x73C0–0x74DC`
- No 32-bit value equal to any address in `0x73C0–0x74DC` appears in any function pointer table
- The region is preceded by 0xFFFF fill from `0x72E0–0x73BE` (no fall-through entry)
- All branches within the region are internal only

### 5.3 Helper at 0x0002676C

- Referenced as call target from literals at `0x7584` (two call sites)
- Workbench scan classifies `0x2676C` as `3D_AXIS`, `elem_type: uint8`, `dim1: 16`, `dim2: 16` — i.e., data, not executable code
- Not disassembled as code in any evidence
- Cannot be verified as a callable helper

## 6. Query Inputs and Axes

No query input producer was located. No axis array was traced to any reader of this object. The low-region ramp tables at `0x0BFF90` and `0x0BFFA0` appear as literals at `0x7578` and `0x757C` in the apparent lookup routine, but since that routine is unreachable and the helper is data, no query/axis contract can be established.

## 7. Functional Role

Cannot be determined. No reader PC was located. No output consumer was traced. The object exists as data in flash and is loaded into RAM, but no verified execution path reads from it. No physical calibration name, units, or tuning semantics are assigned.

## 8. Summary of Proven vs Unresolved

| Aspect | Proven | Unresolved |
|--------|--------|------------|
| Object exists at 0x0C0020 (tuned) | Yes (SHA-256 verified) | — |
| Object exists at 0x7100 (tuned) | Yes (byte-identical duplicate) | — |
| Stock has 0xFF at both locations | Yes | — |
| Object loaded to RAM 0xFFFF6060 | Yes (via page-zero loader) | — |
| Address 0xFFFF6060 referenced | Yes (literal at flash 0x7580) | — |
| Reader code located | No | No code reads 0xFFFF6060 or 0x0C0020 |
| Lookup routine at 0x73C0 reachable | No | Unreachable, no caller |
| Helper at 0x2676C callable | No | Classified as data (3D_AXIS) |
| Query/axis contract | No | No producer traced |
| First output consumer | No | No consumer traced |
| Physical functional role | No | Not assigned |

## 9. Limitations

- Static analysis only; no dynamic execution performed
- The apparent lookup routine at 0x73C0 and helper at 0x2676C could not be verified as executable code
- No reader PC for the 0x0020 object was located despite whole-image scans for branches, function pointer entries, and literal addresses
- Geometry (16×16 uint8) is observed from byte patterns, not proven from an actual reader
