# EL19A — Six-field checksum verification (stock and tuner-modified)

**Status:** VERIFIED against both repository ROM artifacts; no ROM or definition file modified by this verification.  
**Target family:** Nissan EL19A / FID `8CMCKRN5` / SH7058 / SH705822N / 1 MiB.

## Inputs and identity

| Image | Repository path | Size | SHA-256 |
|---|---|---:|---|
| Stock | `VERSA f501.bin` | 1,048,576 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| Tuner-modified | `f501_MOD.bin` | 1,048,576 | `3d619dbede1800e46c0853ba386ec8f7ca5326bc8e95df240a570ddaa4a736d0` |

Both contain FID string `8CMCKRN5` at `0x13A98`. The stock SHA-256 matches the project's pinned target identity.

Git blob IDs at the time of verification:
- Stock: `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`
- Modified: `ee9c298ae883d92315b50e786d74f58681c6efde`

## Result: every checksum field passes in both images

| Group | Storage | Coverage / calculation | Stock stored = calculated | Modified stored = calculated |
|---|---:|---|---:|---:|
| ALTCKS ADD | `0x20404` | Big-endian U32 ADD over `[0x2040C, 0x224A0)` | `BD50288C` | `BD50288C` |
| ALTCKS XOR | `0x20408` | Same range | `73AA5332` | `73AA5332` |
| LOADER80 ALT2 XOR | `0x099DC` | U32 XOR over `[0x08200, 0x100000)`, excluding `0x08200`, `0x099DC`, `0x099E4`, `0x20000` | `4A7ADC08` | `431BD821` |
| LOADER80 ALT2 ADD | `0x099E4` | Same range | `73560FFE` | `EDBEA527` |
| Calibration 16-bit | `0x08200` | Big-endian U16 sum over `[0x08202, 0x20000)`, modulo `2^16` | `0D03` | `20D6` |
| Main 16-bit | `0x20000` | Big-endian U16 sum over `[0x20002, 0x100000)`, modulo `2^16` | `D433` | `D433` |

The ALTCKS bounds are stored in the SH705822 RAMF fields at `0x13B3C` and `0x13B40`: `0x2040C` and `0x2249E`. The nissutils alignment rule gives a 32-bit processing span of `0x2094` bytes, ending exclusive at `0x224A0`. Independently calculated ALTCKS values occur at the expected storage locations `0x20404` and `0x20408`.

## Target-runtime confirmation of ALTCKS

The pinned annotated disassembly establishes the firmware-side check:

- `sub_21574` (`0x21574–0x215A2`) loads the lower and upper range values from the `0x13B3C/0x13B40` metadata pair and initializes the state used by the integrity walk.
- `loc_215C6` (`0x215C6–0x21640`) walks the region in big-endian longwords, accumulating XOR and ADD. Its bounds are capped by the upper pointer. The stored-checksum pair is addressed through `0x20404`.
- `sub_21642` (`0x21642–0x2169E`) compares the running XOR against `0x20408`, then the running ADD against `0x20404`. A mismatch branches into a separate handler path; an exact match takes the return path.
- The entry gate at `0x215A4–0x215C4` is flag-conditioned, so this is a guarded runtime integrity check rather than a claim that it executes on every path or every boot.

The target loop's `mov.l`, `xor`, and `add` operations agree with the independent `nissutils` ALTCKS calculation. The RAMF profile and checksum result are therefore corroborated by the target's own code, not merely by a family-profile heuristic.

## Stock-to-modified differential

The two images differ at 658 byte positions grouped into 53 contiguous difference runs:
- 648 calibration-data bytes.
- 10 checksum bytes: two at `0x08200`, four at `0x099DC`, and four at `0x099E4`.

The main 16-bit word at `0x20000` is unchanged and still validates. The ALTCKS-covered code span `[0x2040C, 0x224A0)` is byte-identical, and both ALTCKS fields remain unchanged and valid. This is exactly the expected pattern for calibration edits confined below `0x20000`.

## Recalculation dependency order

For a general updater that might touch any of these regions, the dependency graph is:

1. **ALTCKS first:** calculate/store `0x20404` (ADD) and `0x20408` (XOR) from `[0x2040C, 0x224A0)`.
2. **Then ALT2 and main16:** these are independent of each other once ALTCKS is final. ALT2 includes the ALTCKS stored words; main16 also covers the ALTCKS region and stored pair.
3. **Calibration 16-bit last:** it covers the ALT2 stored words at `0x099DC/0x099E4`, so it must follow ALT2.

For the current tuner-modified image, ALTCKS and main16 do not need changed values because their covered bytes are unchanged; the recalculated ALT2 pair and cal16 are the ten checksum bytes that differ.

## Tooling and release boundary

- The existing `tools/nissan_sh705x_workbench.py::verify_checksums()` documents/checks the 32-bit generic and LOADER80 16-bit/ALT2 cases but does not yet include this separate EL19A ALTCKS check. Its checksum census should be extended before it is treated as the complete EL19A checksum validator.
- RomRaider's `alt2` manager alone is not a complete EL19A checksum solution. It does not account for the independent ALTCKS pair. Do not add a second XML checksum node until parser cardinality and update order are confirmed.
- This report verifies ROM-internal checksum consistency for the two files. It does not prove J2534/OpenPort write compatibility, ECU acceptance, or safe engine operation.
- No XML, ROM, or flashing artifact was changed in this verification.
