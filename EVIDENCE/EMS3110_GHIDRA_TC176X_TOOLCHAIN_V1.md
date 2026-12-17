# EMS3110 TC176x Ghidra Toolchain and Import Baseline V1

**Date:** 2026-12-16  
**Work order:** WO90328 (IN_PROGRESS)  
**Scope:** Verify official processor support, runtime constraints, address mapping and import-preparation design. No machine-code disassembly has yet been executed.

## 1. Official Ghidra release

GitHub API confirms the latest official NSA Ghidra release at the time of this report:
- Tag: `Ghidra_12.2_build`
- Release: Ghidra 12.2
- Published: 2026-10-22
- Multi-platform asset: `ghidra_12.2_PUBLIC_20261016.zip`
- Asset size: 569,712,708 bytes
- Published SHA-256: `2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67`
- Release: https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.2_build

The official README at this release tag specifies a 64-bit JDK 25 runtime. The current analysis container has OpenJDK 21.0.12 and no Ghidra installation, so Ghidra 12.2 cannot yet be claimed as installed or tested here. The next setup needs an actual JDK 25 + release archive checksum verification + Ghidra headless launch smoke test.

## 2. Exact TriCore processor language

The official release-tagged processor definition:
https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.2_build/Ghidra/Processors/tricore/data/languages/tricore.ldefs

contains:
- Processor: `tricore`
- Endian: `little`
- Size: 32
- Variant: `TC176x`
- Language ID: `tricore:LE:32:tc176x`
- Description: Infineon TriCore TC1762/TC1766

The matching processor specification:
https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.2_build/Ghidra/Processors/tricore/data/languages/tc176x.pspec

is the language's TC176x memory/peripheral specification. Its generic default blocks include:
- `LDRAM.13` at `0xD0000000`, length `0x1E000`;
- `SPRAM.13` at `0xD4000000`, length `0x6000`;
- `LDRAM.14` at `0xE8400000`, length `0x1E000`;
- `SPRAM.14` at `0xE8500000`, length `0x6000`;
- a substantial SFR/peripheral symbol map including STM, ports, GPTA0, ADC, CAN, DMA and CPU registers.

These are generic TC176x language defaults. The exact M4R MCU derivative is not yet identified, so reconcile the imported memory map with the exact part datasheet and don't assume every generic default block is present at the exact addresses/size in the sample.

## 3. Endianness resolved

The M4R A2Ls use `BYTE_ORDER MSB_LAST`. ASAP2 documentation defines `MSB_LAST` as the most-significant byte stored last; that is little-endian object storage. This aligns with the Ghidra TriCore language's little-endian instruction/data representation and Infineon's TriCore byte-order documentation.

This does **not** prove that the M4R image is TC1766, but it removes the supposed A2L-vs-TriCore endianness contradiction. Calibration data layout still must be verified independently against A2L `RECORD_LAYOUT`, storage types and known values. Do not change the TriCore disassembler to big-endian based on a mistaken reading of `MSB_LAST`.

## 4. Firmware image/import preparation

Source ULP:
`EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP`

Pinned:
- Git blob SHA-1: `2fe577586ef311a16acd420a4f31347d4f90254b`
- Raw container SHA-256: `5440d64ef8e825b21830ee7fc55270125e5741120c991178be3956c3f8b027a0`
- Canonical normalized 1 MiB image SHA-256: `c4c8a275f49157de6878ad32dc32ea29d4e6a3f4facb6abc85074026226839f2`

Independent record-level validation:
- 27,561 total S-records: 4 S0 header, 27,556 S2 data, 1 S8 termination;
- 0 invalid records;
- 0 checksum failures;
- 909,312 bytes in data records;
- 909,312 distinct record-covered addresses (no overlap);
- 871,758 covered bytes whose value is not `0xFF`;
- S8 termination record carries address `0x000000`; do not treat this as confirmed reset entry.

Normalized regions:
- `0xA0020000–0xA003E400`: 123,904 bytes, exactly the A2L-declared CAL segment.
- `0xA0040000–0xA00FFC00`: 785,408 bytes, outside the A2L-declared CAL segment and absent from short M4R state S19 files.
- Gap: `0xA003E400–0xA0040000`, 7,168 bytes.

The new utility `tools/ems3110_srec_to_segments.py` and tests `tools/test_ems3110_srec_to_segments.py` are pushed to main. They:
- validate S-record byte counts and checksums;
- detect conflicting overlaps;
- normalize direct offsets into the `0xA0000000` flash alias and preserve already-aliased addresses;
- split contiguous segments and further split at the declared A2L CAL boundary;
- export exact region binaries with SHA-256 and an `image_manifest.json`;
- keep every region `executable=false` and the out-of-CAL region explicitly unclassified.

Workflow `.github/workflows/ems3110-srec-tests.yml` was added to run compile and unit tests under Python 3.12 on relevant pushes and pull requests. Its run must be observed and read back before the parser is considered validated.

## 5. First import procedure

Once Ghidra 12.2 is installed and the MCU derivative is confirmed:
1. Run `tools/ems3110_srec_to_segments.py` on the pinned ULP and retain the generated manifest.
2. Import each exported segment binary as a separate raw block at the exact manifest start address.
3. Select processor language `tricore:LE:32:tc176x` only if the physical/image MCU evidence supports TC176x.
4. Name the first block `A2L_CAL`; name the second `FLASH_EXTRA_UNCLASSIFIED`.
5. Preserve the 7,168-byte gap as an unmapped hole.
6. Do not initially mark the extra block executable. After processor confirmation, disassemble controlled windows and inspect instruction legality, branches, vector structure, and accesses to A2L RAM/peripheral addresses. Change execute permissions only after evidence supports it.
7. Do not call the whole image code-complete from file size, entropy or the S8 entry record alone.

## 6. Current status and limitations

- Official Ghidra TC176x language support is confirmed in release 12.2 source.
- The exact M4R MCU is not confirmed; TC1766 remains a family-level EMS3110 prior.
- Ghidra 12.2 is not installed in the current environment because it has JDK 25 requirement while the runtime has JDK 21.
- S-record parsing is now covered by an automated test workflow; the workflow result still needs verification.
- No executable instruction path, calibration reader, interrupt handler or actuator peripheral sink has yet been proven.
- WO90326 remains BLOCKED pending exact MCU/toolchain confirmation and a verified disassembly smoke test.

## 7. Sources

- Official Ghidra release: https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.2_build
- Official Ghidra install/build README (release tag): https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.2_build/README.md
- Official TC176x language: https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.2_build/Ghidra/Processors/tricore/data/languages/tricore.ldefs
- Official TC176x processor spec: https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.2_build/Ghidra/Processors/tricore/data/languages/tc176x.pspec
- ASAP2 byte-order definition: https://guide.intrepidcs.com/docs/asap2/main-toolbar/asap2-tools/project-settings/
- Infineon TriCore byte ordering: https://www.infineon.com/row/public/documents/10/44/infineon-aurix-architecture-vol1-usermanual-en.pdf



## 2026-12-17 compatible-release selection

Ghidra 12.2 remains a verified newer official release, but its JDK 25 requirement is not needed for this project. The official NSA **Ghidra 11.4.3** release tag `Ghidra_11.4.3_build` contains the required TC176x language variant for TC1762/TC1766 and is compatible with the installed JDK 21 runtime.

Pinned official source files:
- Release: https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_11.4.3_build
- TC176x language: https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_11.4.3_build/Ghidra/Processors/tricore/data/languages/tricore.ldefs
- TC176x specification: https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_11.4.3_build/Ghidra/Processors/tricore/data/languages/tc176x.pspec
- Runtime/build requirements: https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_11.4.3_build/README.md

Preferred deployment is the official 11.4.3 binary release, not a community processor add-on. The archive has not been obtained in this execution runtime: outbound download attempts did not produce a local archive. Therefore archive checksum verification, installation, headless launch and actual disassembly remain pending. Do not state that Ghidra is installed. This is an acquisition/runtime availability blocker, not a JDK incompatibility.


## 2026-12-17 Ghidra 11.4.3 acquisition, checksum and headless smoke-test PASS

The outbound-network limitation was transient and is no longer applicable in this runtime. The official NSA Ghidra 11.4.3 release archive was downloaded from the GitHub release asset and verified before use.

Pinned toolchain:
- Release tag: `Ghidra_11.4.3_build`
- Archive: `ghidra_11.4.3_PUBLIC_20251203.zip`, 456,551,841 bytes
- Published and computed SHA-256: `b22a8baebb14339f19903c54363ba7e01781930cc43ab430539aabce0d58547a` (MATCH)
- Java runtime: OpenJDK 21.0.12 LTS
- Language: `tricore:LE:32:tc176x`; processor: `tricore`; little-endian; 32-bit

Import and smoke test:
- Ran `python tools/ems3110_srec_to_segments.py` on the pinned ULP; it produced the same 909,312 covered bytes and the two exact segments (123,904 A2L_CAL bytes and 785,408 outside-CAL unclassified bytes).
- Imported only the outside-CAL unclassified segment as a raw binary with Ghidra `BinaryLoader`, base address `0xA0040000`, block name `FLASH_EXTRA_UNCLASSIFIED`, length 785,408 bytes.
- Used `-noanalysis` for the initial import; the block was explicitly changed to `execute=false` before controlled disassembly windows.
- Ghidra loaded `tricore:LE:32:tc176x` and decoded valid TriCore/TC176x instructions in multiple independent windows:
  - `0xA0048000`: `sh d0,#-0x8`, `mov d10,#0x1`, `mov d10,d10`, `mov d12,d10`, `j 0xA0048016`.
  - `0xA0080000`: `lea a13,[a0]-0x2fec`, `ld.bu d0,[a13]`, `ne d15,d15,d0`, `mov d0,#0x0`, `ld.bu d1,[a15]`.
  - `0xA00C0000`: `ld.bu d15,[a15]`, `jz d15,0xA00C0012`, `lea a2,[a0]-0x3812`, `ld.bu d15,[a2]`, `jnz d15,0xA00C0012`.
- A first zero-padded window at `0xA0040000` decodes as `nop`; the first non-zero byte is at offset `0x200` (`0xA0040200`). That window is treated as data/table/padding until flow evidence supports execution.

Disposition:
- Toolchain smoke test: **PASS**. The processor language loads and decodes TC176x instructions from the candidate segment.
- S-record parser/import preparation: previously validated by CI and re-run locally.
- The outside-CAL segment remains **CANDIDATE_ONLY**; instruction legality in sample windows does not prove the whole segment is executable code, does not prove function boundaries and does not prove the exact M4R silicon derivative.
- Raw extracted segments remain in the temporary runtime directory only and are not committed.
- Manifest: `EVIDENCE/EMS3110_GHIDRA_IMPORT_MANIFEST_V1.json`.
- Reproducible helper script: `tools/ghidra/ValidateTC176x.java`.

WO90328 closes as BOUNDED COMPLETE for toolchain validation and import/disassembly smoke testing. WO90326 remains BLOCKED pending confirmation of the exact M4R MCU derivative and a full executable-coverage/path-tracing pass.
