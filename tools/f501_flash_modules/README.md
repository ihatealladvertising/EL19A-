# f501 Flash-Script Foundation Modules (WO90383)

Isolated, read-only Java modules for the eventual one-off Nissan EL19A f501 ROM
flash script. **No ECU communication, J2534 hardware DLL load, or programming
command was performed.** All tests run offline against a simulated transport.

Target: `VERSA f501.bin`, 1 MiB, SH705822N, FID `8CMCKRN5`, SHA-256
`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Executed reader located and reused

The WO90386 reader artifact in the local workspace is
`C:\Users\Vivian\Downloads\read_can.bat`:

```
java -Djava.library.path=lib/windows -cp RomRaider.jar com.romraider.io.j2534.api.TestJ2534NCS op20pt32 r 0 0x100000
```

That is Java / RomRaider `TestJ2534NCS` (not a Python reader). Its transport is
`com.romraider.io.j2534.api.J2534Impl` (`J2534_v0404` + JNA), initialized with
ISO15765 protocol 6, 500000 baud, flow-control filter (`mask FF FF FF FF`,
`match 00 00 07 E8`, `flow 00 00 07 E0`, `ISO15765_FRAME_PAD`). The read path
uses `10 FB` followed by `0x23` requests with 4-byte BE address + 1-byte length
<= `0x3F`.

`f501read.J2534ReaderTransport` calls that exact RomRaider `J2534Impl` API —
it does **not** build a replacement J2534 v0404/JNA stack. In live J2534 mode
the DLL performs ISO-TP segmentation/reassembly via `startFlowCntrlFilter`;
`f501read.IsoTp` is used only for transmit PCI/CAN-ID prefixing, response
validation and the offline raw-CAN-frame mock.

Note on preserving behavior: `TestJ2534NCS`'s example `r` loop copies
`response[5..]` = `0x63` + 4-byte address echo + data (5 extra bytes per
chunk). `F501RomReader` preserves the transport, initialization, `0x23`
encoding and chunk size, while validating SID, echoed address and length and
writing **only the data bytes** after the echo.

## Build and run

Requires JDK 11+ (tested with JDK 21) and the existing RomRaider distribution
for `RomRaider.jar` and `jna.jar`:

```powershell
$root = 'C:\Users\Vivian\wo90351_mainport\tools\f501_flash_modules'
$jdkBin = '<path-to>\jdk-21.0.12\bin'
$rr = 'C:\Users\Vivian\Downloads\RomRaider1.1.0-experimental-amd64-windows\RomRaider'
$cp = "$rr\RomRaider.jar;$rr\lib\common\jna.jar"

& "$jdkBin\javac.exe" -encoding UTF-8 -cp $cp -d "$root\out\classes" `
    (Get-ChildItem "$root\src" -Recurse -Filter *.java | % FullName) `
    "$root\tests\f501flash\F501ModuleTests.java"
& "$jdkBin\java.exe" -cp "$root\out\classes;$cp" `
    f501flash.F501ModuleTests 'C:\Users\Vivian\wo90351_mainport\VERSA f501.bin'
```

`build_and_test.ps1` wraps these commands. Offline CLI examples:

```powershell
$cp = "$root\out\classes;$rr\RomRaider.jar;$rr\lib\common\jna.jar"
& "$jdkBin\java.exe" -cp $cp f501read.F501RomReader --plan
& "$jdkBin\java.exe" -cp $cp f501read.F501RomReader --rom '...\VERSA f501.bin' --simulate --range 0x4000:0x80
& "$jdkBin\java.exe" -cp $cp f501read.F501RomReader --rom '...\VERSA f501.bin' --full --out "$root\out\full_read" --compare '...\VERSA f501.bin'
```

`--transport j2534 --j2534-dll <path>` is accepted for future authorized use
only; it was **not** executed. Default `--transport mock` never loads a DLL.

## Module / interface map

| Module | Interface / key API | f501 purpose |
|---|---|---|
| `f501read.F501Transport` | `open()`, `exchange(payload, timeoutMs)`, `describe()`, `close()` | Single injected diagnostic interface shared by the reader and workflow; no write/erase/routine methods |
| `f501read.J2534ReaderTransport` | wraps RomRaider `J2534Impl` | J2534 v0404 / ISO15765 transport, 500000 baud, CAN `0x7E0` -> `0x7E8`, flow-control filter |
| `f501read.IsoTp` | `encodeJ2534SingleFrame`, `FrameAssembler`, `decodeJ2534Response`, `encodeMultiFrame` | Single/First/Consecutive/FlowControl frame types (`sub_B437E` PCI nibble dispatch); used for transmit prefix, response parsing and offline mock |
| `f501read.F501Chunker` | `encodeReadParams(addr, len)`, `plan(start, length)` | Six-byte `0x23` parameter encoding (4-byte BE address + 1-byte length <= `0x3F`) and address progression |
| `f501read.F501ResponseValidator` | `validateSessionResponse`, `validateReadResponse`, `decodeNrc` | `50 FB` session check, `0x63` SID, echoed address, exact length, NRC reporting |
| `f501read.F501RomReader` | `openReadSession`, `readRange`, `save`, CLI | Read-only ROM acquisition, `.bin` + `.meta.json` (target ID, range, byte count, SHA-256), comparison mode |
| `f501read.MockReaderTransport` | `Fault` injection enum | Offline ISO-TP / `0x23` simulation with NRC, truncation, missing, bad SID, bad address, bad sequence, malformed frame |
| `f501flash.RomImage` | `validateSize`, `identify`, `sha256`, `md5`, `compare`, `verifyReadback` | Exact 1 MiB validation, integrity metadata, stock/tuned separation, changed ranges, read-back verification |
| `f501flash.ImageComparison` | `changedBytes`, `changedRanges`, `firstChangedOffsets`, `identical` | Range-level diff reporting |
| `f501flash.NcsCodec` | `nisEncode`, `nisDecode`, `encodeWord`, `decodeWord`, `calcCrc`, `invertedSwappedCrc` | Isolated RomRaider reference NCS word codec + CRC; explicit SCode input, 4-byte word alignment |
| `f501flash.TransferBlockBuilder` | `buildBlock`, `buildBlocks`, `verifyBlock`, `blockAddress` | RomRaider reference `0x34 0x82` 128B -> 136B block dialect; **f501-compatible = false** |
| `f501flash.F501Capabilities` | `state(Capability)`, `note(Capability)` | Explicit established / unestablished / unresolved f501 capability registry |
| `f501flash.FlashWorkflow` | `plan`, `firstBlockedStage`, `run`, `readbackRange`, `transitionTo`, `expectResponse`, `abort` | 9-stage state machine; fail-closed on unverified f501 programming stages |

## Reused RomRaider components -> f501 purpose

| RomRaider source | Reuse | f501 purpose |
|---|---|---|
| `io/j2534/api/J2534Impl.java` (`Protocol.ISO15765`, `Config`, `TxFlags`, `startFlowCntrlFilter`, `writeMsg`, `readMsg`) | Called directly from `RomRaider.jar` in `J2534ReaderTransport` | J2534 v0404 CAN/ISO15765 transport, 500000 baud, `00 00 07 E0` / `00 00 07 E8` |
| `io/j2534/api/TestJ2534NCS.java` (`mask1`/`match1`/`tester`, `setConfig`, `0x10 FB` init, `0x23` `frame_len=0x3F`) | Sequence/pattern reference | Read-session setup and 6-byte `0x23` request geometry |
| `io/protocol/ncs/iso15765/NCSProtocol.java` (`constructElevatedDiagRequest` = `10 FB`, `READ_MEMORY_COMMAND=0x23`, `READ_MEMORY_RESPONSE=0x63`) | Constants/sequence reference | Confirms only the established read-session and read-memory SID constants |
| `maps/checksum/NcsCoDec.java` | Pure functions isolated in `f501flash.NcsCodec` (GPL-2.0 attribution in file header) | Reference codec/CRC; compared directly with RomRaider's compiled class in tests |
| `TestJ2534NCS.java` P/t block builder (lines 524-587) | Layout reproduced in `TransferBlockBuilder` | Reference `0x34 0x82` 136-byte block dialect only; P/t branches not executed or copied wholesale |

RomRaider's `P` and `t` programming branches, `uds1085`, `uds2781`, `uds2782`,
`uds3181`, `uds3182`, `uds3483`, `NCSProtocol` SCode-from-file extraction and
`NcsCoDec` SCode value `0xC2C0823F` were **not** copied into any executable
f501 path. `0xC2C0823F` appears only in `NcsCodec` test vectors as an explicit
RomRaider test SCode.

## Compatibility note

- **Confirmed f501 (target-established):** `0x7E0`/`0x7E8` mailbox evidence
  with remaining RX-mailbox-activation uncertainty, `sub_B437E` ISO-TP frame
  types, `10 FB` read session, `0x23` six-byte address/length with max `0x3F`,
  positive SID `0x63`.
- **RomRaider reference only (`f501Compatible = false`):** `NcsCodec`
  behavior, SCode interpretation, `0x34 0x82` 136-byte transfer block,
  `0x10 85`, `0x27 81/82`, `0x31 81/82`, `0x34 82/83`. Reproducing RomRaider's
  codec/CRC does **not** establish f501 compatibility.

## Offline test results

`out/test_results.txt`: **120 passed, 0 failed**, covering image size/hash,
modified-image acceptance, changed ranges, read-back verification, NCS
encode/decode/CRC parity against `com.romraider.maps.checksum.NcsCoDec` from
`RomRaider.jar`, 4-byte alignment and word ordering, 136-byte block layout and
address progression, 9-stage workflow ordering, fail-closed capability gate,
negative/malformed/missing/truncated/timeout/incomplete faults, chunk boundaries
(`0x3F`, `0x40`, `0x100`), full 1 MiB simulated read with exact pinned SHA-256
and metadata file output.

## Remaining protocol blockers

1. `10 85` programming-session behavior on f501 is not established.
2. `27 81` / `27 82` security exchange is not a usable programming exchange;
   f501 security-key algorithm is unknown.
3. `31 81` erase, `34 82` transfer, `31 82` ECU verification and `34 83`
   finalization are not established for f501.
4. NCS codec / SCode applicability to f501 is unproven; no donor SCode may be
   assumed.
5. Flash primitive at `0x4B34` calls RAM-resident `FFFF1820` / `FFFF1810`
   (WO65505), but runtime/stack/callback invocation and RAM micro-ROM
   provisioning remain unresolved (WO90382 closed bounded negative).
6. The service table around `0x165F0` must be distinguished from the callback
   descriptor table at `0x163A4`; callback descriptors alone do not establish
   erase/transfer support.
7. CAN `0x7E0` request / `0x7E8` response IDs are supported by mailbox and
   dispatch evidence, but RX mailbox activation remains documented as an
   uncertainty.

No ECU was connected and no J2534 diagnostic or programming request was sent.
