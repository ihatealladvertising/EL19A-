# Osiris / UpRev resident protocol trace — EM43A (2026-12-01)

**Purpose:** Additive, read-only continuation of the existing Osiris decryption and resident-extension evidence. This report records the OEM SCI framing and callback paths reached by the UpRev patch, corrects one callback-disassembly misstatement from the immediately preceding chat response, and preserves the remaining scheduler/whitelist uncertainties.

## Input identity and evidence boundary

- Tuned plaintext ROMData: `EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin`
- Length: 1,048,576 bytes.
- SHA-256: `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca`.
- This session independently opened the already tracked plaintext ROMData at `/mnt/data/files/EM43A.OsirisROM.romdata.bin` and checked the instruction words cited below directly against the hash-pinned 1 MiB image.
- Stock/tuned container and plaintext identities, container framing, XOR masking, CRC treatment and ROMData cipher equations are documented in [OSIRIS_RESIDENT_EXTENSION_2026-12-01.md](OSIRIS_RESIDENT_EXTENSION_2026-12-01.md). The corrected container-record boundary and workbench regression are documented in [OSIRIS_WORKBENCH_IMPORT_2026-11-30.md](OSIRIS_WORKBENCH_IMPORT_2026-11-30.md).
- No source ROM, decrypted ROM, parser, workbench code, calibration XML, workbook or Findings record was modified for this closeout.

## 1. Established decryption and patch context

The existing resident-extension report establishes the following, retained here as context rather than re-derived claims:

1. The Osiris container is parsed independently of the flat ROMData payload. The corrected record framing uses the 0x74/0x78 boundary as documented by the parser correction; do not revive the superseded 0x78-vs-0x74 historical extraction claims in older notes.
2. The chunk masking/CRC stage and the ROMData word transform are separate stages. The ROMData transform is a reversible two-round 16-bit ARX operation applied independently to each big-endian 32-bit word; full-image round-trip and independent-implementation checks are recorded in the resident-extension report.
3. The tuned EM43A ROM contains the UpRev banner and 752 bytes of SH-2 patch code at `0x0BE424–0x0BE710`, placed in stock-erased flash.
4. The init hook at `0x0BE424` uses the `0xAA5555AA` guard at `FFFF6004` and copies 0x800 bytes from flash `0x0C0000` into RAM `FFFF6040`.
5. Three OEM pointer-table entries were redirected: `0x028880 → 0x0BE424`, `0x02FF50 → 0x0BE48E`, and `0x0BAA84 → 0x0BE5DC`. The dispatch hook retains `0x34214` as the OEM fallback target.
6. The tuned patch also retargets OEM data pointers into the RAM window `FFFF6040–FFFF67C0`. The reset/vector area was not changed; this is a data-driven OEM hook, not a new reset/exception-vector installation.

Architecture evidence supports SH-2 big-endian decoding. File offset == CPU address remains a working mapping consistent with the image and cross-references, not a separately proven hardware flash-map fact.

## 2. Resident patch request dispatch and buffer operations

The dispatch hook at `0x0BE48E` examines incoming request code R5 and the OEM RAM request structure:

- Only request code 17 enters the patch-specific dispatch.
- It reads `UBYTE[FFFF8003]`. The byte comparison against `FFFFFFA1` is reachable because SH-2 `MOV.B` sign-extends byte `A1` to `FFFFFFA1`.
- It tests byte `0x0BE6E4`, which is a static `FF` byte inside the signature record at `0x0BE6D0`; it is not a runtime RAM enable flag.
- It reads operation selector `UBYTE[FFFF8005]`: selector 1, 2 or 3 selects one of the local writers. Invalid selector falls through to OEM handler `0x34214` with request code 18. Failed guards fall through with request code 17.

The three operations have materially different buffer directions:

| Operation | Input / copy | OEM handoff |
|---|---|---|
| 1 (`0x0BE4D8`) | Reads a 32-bit caller pointer from `FFFF8006–FFFF8009`; copies 32 bytes **from caller memory into** `FFFF810B + slot`. | Calls `0x2F01E` with R4=slot, R5=34. |
| 3 (`0x0BE51E`) | Selects one of four 32-byte static records at `0x0BE6D0 + ((UBYTE[FFFF8006] & 3) × 32)`; copies the selected record into `FFFF810B + slot`. | Calls `0x2F01E` with R4=slot, R5=34. |
| 2 (`0x0BE578`) | Reads a 32-bit caller destination pointer from `FFFF8006–FFFF8009`; computes `L = (UBYTE[FFFF8000] & 0x3F) - 6`; when L>0 copies L bytes **from FFFF800A to caller memory**. | Calls `0x2F01E` with R4=slot, R5=2. |

Each local writer reads slot/index from `FFFF8105` and writes marker `E1` at `FFFF810A + slot`.

**Interpretation:** operations 1 and 3 stage a 32-byte payload for OEM framing; operation 2 copies variable-length OEM response bytes back to a caller-supplied address. This is consistent with a constrained request/response or live-access service. It does not by itself prove the caller is a calibration-table reader, nor does it establish that the eight address-like values in static block 1 are an allowlist.

Static block 1 at `0x0BE6F0` contains eight unresolved values:
`0000E1BC, 0000E1CC, 0000DD52, 0000DF5D, 0000E049, 0000DFA1, 0000FAEC, 0000DFD9`.
Their exact roles and whether they designate calibration tables remain open.

## 3. OEM frame assembly at 0x2F01E

The local writers reuse the OEM routine at `0x2F01E`; it is not a flash-write routine.

- It saves original R5 in R14.
- Calls `0x2F700` with R4=slot and R5=end-index to format the header.
- Calls `0x2F5DC` to generate a slot-dependent trailer byte from the ROM table at `0xCDFE`.
- Stores that byte at `FFFF810A + original R5`.
- Loads `FFFF820E`, calls `0x2FAF0`, and writes `original R5 + 1` to `FFFF820E` in the JSR delay slot.

For slot 1, the observed framing logic implies:
- Operations 1/3: `[21, E1, <32-byte payload>, 7E]` (35 bytes).
- Operation 2: `[01, E1, 7E]` (3-byte notification after the variable-length response has already been copied out).
- OEM fallback handler `0x34214`: `[03, 7F, R4_low, request_code, 7E]`.

These byte examples are explicitly conditional on slot=1. The runtime slot value at `FFFF8105` has not been resolved, so do not generalize the examples as the only frame shape.

## 4. SCI transmission and callback path

Two distinct OEM transmission paths are present:

### 4.1 Single-byte output helper

`0x2ED62` saves registers, calls `0x35470` through its PC-relative literal, then writes R4's byte to SCI TDR `FFFFF00B` and updates SCI SSR `FFFFF00C`. It does **not** call `0x2FAF0`.

The helper is reached indirectly from code around `0x35514`, `0x35526`, `0x3553A` and `0x35586`. The callers supply distinct byte values, including `0x55`, `0x08` and `0xCC`. The semantics of the larger `0x35470` service remain outside this closeout.

### 4.2 Staged-frame sender

`0x2FAF0` sends the first staged byte from `FFFF810A` to SCI TDR `FFFFF00B`, then updates SCI status/control. Direct BSR callers include `0x2F01E` and `0x30114`; additional function-pointer references occur in the `0x30014–0x30A94` region.

The available trace establishes the initial staged-byte handoff and state/control manipulation. It does not yet establish the complete per-byte continuation, terminal condition, or exact interrupt-driven scheduling mechanism.

### 4.3 Callback table and a correction

The function-pointer table at `0x2F0C8–0x2F0D4` contains:
- `0x2FB48`
- `0x2FB6E`
- `0x2FC04`
- `0x2FCA4`

The dispatch code around `0x2EF00` loads and invokes these entries indirectly. The code at `0x2EF58` loads the first pointer and calls `0x2FB48`. The separate path at `0x37B18` also calls `0x2FB48` through pointer `0x37B98`.

**Verified callback correction:** `0x2FB48` DOES branch to `0x2F9F2`. Direct ROM words at `0x2FB48` are:

```
2FB48  960F   ; MOV.W literal, R6
2FB4A  8462   ; MOV.B @(2,R6), R0       ; SCI SCR at FFFFF00A
2FB4C  CB70   ; OR #70, R0
2FB4E  AF50   ; BRA 0x2F9F2
2FB50  8062   ; MOV.B R0, @(2,R6)       ; branch delay slot
```

The branch target calculation is `PC_after_delay + signext(disp12)×2 = 0x2F9F2`. A preceding chat response incorrectly said this was not a branch; that statement is superseded by the raw opcode verification above. The callback reads SCI SCR, sets bits selected by `0x70`, writes the result in the delay slot, then enters common processing at `0x2F9F2`.

`0x2FBE8` is a separate SCI SCR manipulator: it reads `FFFFF00A`, masks with `0xAF`, and writes the result back, clearing bits `0x10` and `0x40`.

`0x2FC04` is a command-byte dispatcher with multiple command comparisons and distinct handler branches. This supports a structured OEM serial protocol rather than a single-purpose byte transmitter. The complete command-to-handler semantic map is not yet closed.

## 5. Caller and scheduling boundary

The immediate call chain into the enclosing dispatcher is:

```
pointer table entry 0x217F4 -> 0x2ECA4
0x2ECA4
  BSR at 0x2ECE6 -> 0x2ED8C
0x2ED8C ... enclosing service / callback-dispatch region ... 0x2F01E
```

This establishes the immediate caller and the ordinary subroutine call from `0x2ECA4` into `0x2ED8C`. It does **not** identify the owner of the pointer table at `0x217F4` or prove that the table is a periodic task table.

Evidence for an alternate callback route: `0x37B18` invokes `0x2FB48` through `0x37B98`. That proves another entry into this callback, not another invocation of the complete `0x2ED8C` dispatcher.

**Scheduling conclusion:** task/poll-driven execution is a plausible working model, but it is not yet proven. No direct SCI vector-to-`0x2ECA4` or SCI vector-to-`0x2ED8C` connection has been established. Likewise, an SCI ISR setting flags consumed by the service routine has not been excluded. Do not classify the complete dispatcher as ISR-only or as definitely both. The unresolved test is to identify the code that owns/invokes the table at `0x217F4`, then trace SCI vector handlers for writes to state consumed by `0x2ECA4` / `0x2ED8C`.

## 6. Overall interpretation and confidence

- **High confidence:** Osiris container/ROMData decryption is reproducible under the published decoder checks; the tuned ROM contains a live SH-2 resident patch installed through OEM pointer-table redirection.
- **High confidence:** patch operations stage/copy payloads through OEM RAM buffers and reuse OEM frame construction and SCI transmission.
- **Moderate confidence:** this is a restricted request/response service suitable for live access to selected data. The protocol mechanics support this interpretation, but the exact exposed data set and calibration semantics remain unverified.
- **Unresolved:** meaning of the eight values at `0x0BE6F0`; slot producer; complete TX/RX state machine; table owner/scheduler behind `0x217F4`; direct SCI interrupt linkage; complete command semantics.
- **Not established:** that all eight values are calibration table addresses, that the service exposes only those eight tables, or that it is necessarily invoked by both periodic task and SCI interrupt.

## 7. No-repeat / next bounded tests

1. Resolve the eight `0x0BE6F0` values against the decrypted image as code/data pointers and trace their first reads/consumers. Keep candidate identity separate from whitelist semantics.
2. Trace ownership and iteration of the function-pointer table containing `0x2ECA4` at `0x217F4`. Identify the dispatcher caller and scheduling cadence.
3. Trace SCI vector handlers and their RAM writes; compare those writes with the state consumed by `0x2ECA4`, `0x2ED8C`, `0x2F9F2` and `0x2FAF0`.
4. Complete the byte-by-byte TX/RX continuation from the staged buffer, including length termination, buffer-slot producer and error/timeout paths.
5. Finish the `0x2FC04` command map only where it discriminates live-access request types.

## Findings disposition

**NOT REQUIRED for this bounded protocol/firmware report.** This closeout records firmware control flow and protocol hypotheses, not a new EL19A calibration identity, scaling, axis, or physical semantic finding. Preserve the unresolved calibration-address question as a follow-on investigation; do not create a calibration Finding from address resemblance alone.

## Changed artifacts

- `CONTROL/WO90007.md` — completed coordinator-owned work order.
- `EVIDENCE/osiris/OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md` — this additive protocol/caller/scheduling report.

No binary, decrypted image, original ROM, parser, script, calibration definition, workbook, Findings index or active worker FIFO was changed.
