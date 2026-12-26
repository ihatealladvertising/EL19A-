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

## V23 staging definition and save-path algorithm tests

A non-production staging copy of the V23 XML was created on branch `staging/el19a-v23-alt2-checksum`:

`CALIBRATIONS/STAGING/EL19A_8CMCKRN5_curated_v23_alt2_checksum_STAGE_ONLY.xml`

The staging XML adds exactly one built-in RomRaider manager node after `</romid>`:

`<checksum type="alt2" start="0x08200" end="0x100000" sumloc="0x099E4" xorloc="0x099DC" skiploc="0x20000" />`

The staged file has one `<rom>`, one `<checksum>`, balanced tag structure, and the expected five attributes. Removing the inserted staging comment and checksum node restores the production V23 XML byte-for-byte. The production V23 XML on `main` remains unchanged and still has no checksum node.

### Code-faithful no-change save test

Using the pinned `f501_MOD.bin` bytes and a direct reproduction of RomRaider `CalculateALT2` / `ChecksumALT2.update()` semantics:

| Field | Existing value | Recalculated value |
|---|---:|---:|
| cal16 `0x08200` | `20D6` | `20D6` |
| main16 `0x20000` | `D433` | `D433` |
| ALT2 XOR `0x099DC` | `431BD821` | `431BD821` |
| ALT2 ADD `0x099E4` | `EDBEA527` | `EDBEA527` |

After applying the calculated writes, **zero bytes differ** from the input `f501_MOD.bin`. This verifies no-change byte preservation for the algorithm and parameters; it is not a claim that the RomRaider desktop application itself was launched.

### Sacrificial one-cell edit

In a disposable in-memory copy only, the first cell of the confirmed 16×16 main fuel compensation table at `0x0A552` was changed from `0x7F` to `0x80`. The same update algorithm then produced:

| Field | Before | After recalculation |
|---|---:|---:|
| cal16 `0x08200` | `20D6` | `71D6` |
| main16 `0x20000` | `D433` | `D433` |
| ALT2 XOR `0x099DC` | `431BD821` | `431B2721` |
| ALT2 ADD `0x099E4` | `EDBEA527` | `EDBEA627` |

Exactly four byte offsets differ from the original modified image after recalculation:

- `0x0A552`: `7F → 80` (the sacrificial map cell)
- `0x08200`: `20 → 71` (cal16 high byte)
- `0x099DE`: `D8 → 27` (ALT2 XOR byte)
- `0x099E6`: `A5 → A6` (ALT2 ADD byte)

The recalculated values read back from those stored fields match the calculated outputs. Main16 stays unchanged because the edit is below its coverage start. ALTCKS values at `0x20404/0x20408` remain unchanged, as does their covered code region. The sacrificial binary was not saved or committed.

### What remains before the staging definition is promoted

The staged XML structural checks and algorithm-level tests passed, but the actual RomRaider GUI load/save path has **not** been exercised in this environment. That is the remaining desktop integration gate: load the staged XML with `f501_MOD.bin`, confirm four checksums validate, save a no-edit copy and compare SHA-256/bytes, then perform a disposable single-cell edit and compare the four changed checksum locations. Keep the ALTCKS pair validated afterward. Only after that should the checksum node be considered for promotion into production V23.

## Tooling and release boundary

- The existing `tools/nissan_sh705x_workbench.py::verify_checksums()` documents/checks the 32-bit generic and LOADER80 16-bit/ALT2 cases but does not yet include this separate EL19A ALTCKS check. Its checksum census should be extended before it is treated as the complete EL19A checksum validator.
- RomRaider's built-in `alt2` manager updates four fields: ALT2 ADD/XOR, calibration 16-bit, and main 16-bit. Its calculation starts the 32-bit pass at `start+4`, excludes the two ALT2 storage words and `skiploc`, folds the newly calculated ALT2 words into the calibration 16-bit sum, and calculates main16 from `skiploc+2` to `end`. The proposed EL19A parameters are `start=0x08200`, `end=0x100000`, `sumloc=0x099E4`, `xorloc=0x099DC`, `skiploc=0x20000`.
- **Important scope qualification:** for the present tuner-calibration edit envelope, the ALTCKS-covered bytes `[0x2040C, 0x224A0)` and stored ALTCKS pair are unchanged. In that case, a correctly configured RomRaider `alt2` manager is sufficient to recalculate the four affected/covered LOADER80 fields while leaving the already-valid ALTCKS pair intact; this matches the observed stock-to-`f501_MOD.bin` differential. It is not a universal EL19A updater if code or ALTCKS-covered bytes change.
- RomRaider's XML unmarshaller accepts each `<checksum>` element and adds its manager to a `LinkedList`; its ROM validation/update methods iterate the list. Thus multiple managers are supported at the manager-list level. A second ALTCKS manager would still require an implementation/factory type; no built-in ALTCKS manager was found in the inspected source.
- For a universal updater, recalculate ALTCKS first; then main16 and ALT2 (independent of one another after ALTCKS); then cal16 last. This respects main16/ALT2 inclusion of the ALTCKS pair and cal16 inclusion of ALT2's stored words.
- This report verifies ROM-internal checksum consistency for the two files. It does not prove J2534/OpenPort write compatibility, ECU acceptance, or safe engine operation.
- No XML, ROM, or flashing artifact was changed in this verification.


## Second verification image: modified calibration baseline

A second repository image, `checksum_verify2.bin` on `main`, was fetched and independently recalculated using the same target-specific ALTCKS range and RomRaider `alt2` calculation order.

- File size: 1,048,576 bytes (1 MiB).
- FID at `0x13A98`: `8CMCKRN5`.
- Git blob SHA: `ee9c298ae883d92315b50e786d74f58681c6efde`.
- This is an exact Git-blob identity match for the known `f501_MOD.bin`; it is not a third, distinct ROM image.
- Result: all six checksums pass.

| Checksum | Storage | Stored | Independently recalculated |
|---|---:|---:|---:|
| ALTCKS ADD | `0x20404` | `BD50288C` | `BD50288C` |
| ALTCKS XOR | `0x20408` | `73AA5332` | `73AA5332` |
| ALT2 XOR | `0x099DC` | `431BD821` | `431BD821` |
| ALT2 ADD | `0x099E4` | `EDBEA527` | `EDBEA527` |
| ALT2 calibration 16-bit | `0x08200` | `20D6` | `20D6` |
| ALT2 main 16-bit | `0x20000` | `D433` | `D433` |

### Paired image interpretation

The first verification image, `checksum_verify.bin` on `staging/el19a-v23-alt2-checksum`, has Git blob SHA `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267` and is the exact stock `VERSA f501.bin` baseline. It also passes all six checksums.

Comparing the two checksum-passing images:

- ALTCKS ADD/XOR remain `BD50288C` / `73AA5332`.
- ALT2 XOR changes from `4A7ADC08` to `431BD821`.
- ALT2 ADD changes from `73560FFE` to `EDBEA527`.
- Calibration 16-bit changes from `0D03` to `20D6`.
- Main 16-bit remains `D433`.

This is the expected outcome for the known calibration-only modification: the four LOADER80/ALT2-managed stored values reflect the calibration change, while the independent ALTCKS pair and main16 remain valid and unchanged. The pair therefore establishes checksum consistency on both the untouched stock baseline and the existing tuned baseline.

**Test boundary:** this is an independent binary-level calculation using the inspected RomRaider source semantics. It is not a claim that the staged XML was loaded and saved by the RomRaider desktop application; that GUI round-trip test remains outstanding. It also does not establish OpenPort/J2534 write compatibility or ECU acceptance.


## Third saved test: edited calibration cells from original stock f501

The third test image, `modified_cell_checksum.bin` on `main`, was compared against the original stock image `checksum_verify.bin` (Git blob `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`). It was initially compared against `f501_MOD.bin`; that was the wrong parent image for this test. The correct stock comparison was rerun and supersedes the earlier change-count attribution.

- Test image size: 1,048,576 bytes (1 MiB).
- FID: `8CMCKRN5`.
- Test image Git blob SHA: `bf51ab21817719026d8b17f6249ff1fa9672c9ab`.
- Exact byte differences from stock: 15 bytes total, in five contiguous runs.
- All 15 differences are below `0x20000`: five calibration-data bytes and ten ALT2 checksum bytes.
- No byte changed in the ALTCKS-covered range or either ALTCKS stored word; neither main16 byte changed.

### Calibration data differences from stock

| Calibration object | Address | Stock | Test image | Interpretation from current V23 definitions |
|---|---:|---:|---:|---|
| Hard Rev Limiter Entry RPM (Normal Mode) | `0x095D6` | `0x020C` (524 × 12.5 = 6,550 RPM) | `0x0230` (560 × 12.5 = 7,000 RPM) | Normal-mode entry raised by 450 RPM |
| Hard Rev Limiter Entry RPM (Alternate Gate, bit5) | `0x095DC` | `0xFFFE` | `0x1B58` | Replaces the documented disabled sentinel; currently defined as Raw_UWORD |
| Hard Rev Limiter Recovery RPM (Normal Mode) | `0x095DE` | `0x01F4` (500 × 12.5 = 6,250 RPM) | `0x021C` (540 × 12.5 = 6,750 RPM) | Normal-mode recovery raised by 500 RPM |

Caution: the current V23 definition deliberately treats the alternate-gate values at `0x095DC` and `0x095E4` as Raw_UWORD because stock `0xFFFE` is a disabled sentinel. The test changes the alternate entry at `0x095DC` from that sentinel to `0x1B58`, while the paired alternate recovery value at `0x095E4` remains `0xFFFE`. This makes the alternate entry no longer stock-disabled, but leaves its recovery entry at the disabled sentinel. Do not treat `0x1B58` as a verified 7,000-RPM value or regard this pair as a validated operating calibration without resolving its target comparison units and branch behavior. The normal-mode pair has interpretable x12.5 scaling; the alternate pair does not yet.

### Checksum results

| Checksum | Storage | Stock | Test image stored | Recalculated from test image |
|---|---:|---:|---:|---:|
| ALTCKS ADD | `0x20404` | `BD50288C` | `BD50288C` | `BD50288C` |
| ALTCKS XOR | `0x20408` | `73AA5332` | `73AA5332` | `73AA5332` |
| ALT2 XOR | `0x099DC` | `4A7ADC08` | `AEDCDFDC` | `AEDCDFDC` |
| ALT2 ADD | `0x099E4` | `73560FFE` | `8EB0104A` | `8EB0104A` |
| ALT2 calibration 16-bit | `0x08200` | `0D03` | `AC85` | `AC85` |
| ALT2 main 16-bit | `0x20000` | `D433` | `D433` | `D433` |

This is a third, distinct image and the first tested image that exposes these specific rev-limiter scalar edits against the stock f501 baseline. The result is fully consistent with the four-field RomRaider ALT2 update behavior: ALT2 XOR, ALT2 ADD, and calibration16 changed to the newly calculated values; main16 stayed valid and unchanged. Both independent ALTCKS values also remain valid because the ALTCKS-covered region was untouched.

If this file was produced by loading the stage-only V23 XML and saving through the RomRaider desktop application, it is a successful real save-path test of that XML checksum manager for calibration edits below `0x20000`. The binary itself proves the resulting checksums are correct; the exact GUI procedure is not independently observable from the file alone.
