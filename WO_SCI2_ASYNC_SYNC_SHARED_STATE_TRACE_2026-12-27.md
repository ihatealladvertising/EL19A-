# WO — SCI2 asynchronous service and synchronous recovery state trace
Date: 2026-12-27
Target: Nissan VERSA EL19A / f501.bin (SH7058)
Status: bounded trace recorded; endpoint identity and application semantics remain unresolved.

## Scope
This note consolidates the target-disassembly trace of the SCI2 synchronous register access path, the asynchronous five-byte service, and the fault-gated synchronous recovery routine. It also records the next cross-reference boundary: identify non-serial consumers of the four shared record fields without assigning an external-device identity prematurely.

Primary source used: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.

## 1. Three distinct SCI2 paths

### A. Synchronous command / register access
- `sub_5D0D6` transmits a 16-bit command high byte then low byte, followed by the caller-supplied payload.
- For selector/command `0x1FA4`, the payload length is `0x16` (22 bytes). Confirmed callers include `sub_2A382` and `sub_ACED0`; their payload sources differ.
- `sub_5D2AC` performs a two-byte register read: selector is zero-extended and doubled; byte addresses `2*selector` and `2*selector+1` are read and combined high-byte first.
- `sub_5D920` repeats a word read and compares results, retrying up to three attempts. A stable result clears `FFFF362F.bit6`; failure sets it and returns zero.
- The synchronous access helpers have multiple unrelated firmware callers. They are shared transport primitives, not evidence by themselves of a single dedicated external device.
- The SCI2 synchronous setup uses `SMR2=0x80`; the asynchronous initializer uses `SMR2=0x00`. The synchronous cleanup does not itself establish that asynchronous mode is restored.

### B. Asynchronous service
- Startup conditionally calls `sub_AE230`, which configures SCI2 asynchronous mode (including `SMR2=0x00`, `BRR2=0x3B`, and transmit enable), then calls `sub_AE4D8`.
- The recurring service sequence in `sub_AE1F2` is: `sub_AD134`, `sub_AD4B4`, `sub_AD710`, `sub_AD9D0`, `sub_ADE6C`, `sub_AE072`.
- TX frames are five bytes total, stored at `FFFF2F00+0x327..+0x32B`. TXI sends the remaining bytes after the first byte is loaded by `sub_AE258`.
- TX-complete interrupt `INT_SCI2_TEI2` enables receive after every transmission. Therefore the phases are request/response-capable, not fire-and-forget.
- RXI/ERI stores up to five received bytes at `FFFF2F00+0x322..+0x326`; do not assume every transaction necessarily fills all five bytes.

#### State / frame / accepted response map
| Pre-send state (`FFFF2F00+0x2FB`) | TX bytes 0..3 | Wait state | Accepted response byte 1 |
|---|---|---|---|
| 1 | `03 AD FF FF` | 2 | `AD` or `CE` |
| 4 | `03 20` + low/high bytes of `FFFFB2E0+0x5A` | 5 | `23`, `A4`, or `31` |
| 6 | `03 2C FF FF` | 7 | `2C` |
| 9 | `03 B0 FF FF` | A | `B0` |
| C | `03 2A` + low/high bytes of `FFFFB2E0+0x41C` | D | `2A` or `C8` |

The trailer calculation is state-dependent: states 1/6/9 use the first three bytes plus the `FF` sentinel convention; states 4/C use the sum of the first four bytes. Do not simplify this to one universal checksum formula.

### C. Receive validation and fixed ROM option byte
- ROM byte `byte_87D8` at `0x87D8` is fixed at `0x01`; it is not a RAM state variable.
- Its bit 1 is clear. TX builders consequently generate their trailer; the optional RX sum-of-first-four-bytes versus fifth-byte validation branch in `sub_AD710` is skipped for the current ROM value.
- The fixed outgoing byte `0x03` is confirmed in all listed frame prefixes, but its meaning (node address, message class, etc.) is not established.

## 2. Response data and state effects in sub_AD9D0
- State 2 / response `AD`: RX bytes at `FFFF2F00+0x324` and `+0x325` are combined first-byte-high, second-byte-low and stored at `FFFFB2E0+0x58`. The service advances to state 4 and sets bit 0 in `FFFFB2E0+0x28`.
- State 2 / response `CE`: takes a distinct error/retry/status route; it is not the same data-return path.
- State 5: derives comparison bytes from `FFFFB2E0+0x58` and `+0x5A`; for response `0x23`, compares these with RX payload bytes `+0x324/+0x325`. A match advances to state 6; mismatch takes an error route. Responses `0xA4` and `0x31` have separate handling.
- State 7 / response `2C`: advances to state 8 and sets bit 0 in `FFFFB2E0+0x34`.
- State A / response `B0`: advances to state B.
- State D / response `2A`: clears `FFFFB2E0+0x34` and `+0x28`, then returns the service state to zero.
- State D / response `C8`: alternate state/retry path; do not conflate with the `2A` completion branch.

These are transport/state-machine facts. No physical units or application labels are assigned to the words at `+0x58`, `+0x5A`, `+0x28`, or `+0x34`.

## 3. Synchronous recovery shares the same four fields
`sub_AE4D8` is invoked after asynchronous initialization. It first tests `FFFF362F.bit6`, the synchronous-read consistency-failure latch. If the latch is clear it exits. If set, it makes up to four stable word reads through `sub_5D920`, checking the latch between reads, and copies results into the asynchronous service record:

| Register selector | Byte addresses read | Destination |
|---|---:|---|
| `0xFF` | `0x1FE/0x1FF` | `FFFFB2E0+0x58` |
| `0xF7` | `0x1EE/0x1EF` | `FFFFB2E0+0x28` |
| `0xFE` | `0x1FC/0x1FD` | `FFFFB2E0+0x5A` |
| `0xFD` | `0x1FA/0x1FB` | `FFFFB2E0+0x34` |

This is strong evidence that the asynchronous service and this synchronous recovery routine share a logical state record. It does not establish that every other synchronous caller talks to the same endpoint, nor does it identify the external component.

## 4. Cross-reference boundary and current conclusion
- The complete `FFFFB2E0` record is referenced by many other functions at unrelated offsets. For example, a separate code path around `0x385F8..0x38632` uses `FFFFB2E0+0x56`; other functions access fields around `+0x6D`, `+0x4A`, and other regions. A raw base-address cross-reference is therefore not enough to infer that all uses belong to this SCI2 endpoint.
- In the reviewed serial routines, `+0x58`, `+0x5A`, `+0x28`, and `+0x34` have the roles described above. The available bounded review has not yet isolated a non-serial functional consumer that would justify naming their application meaning.
- Do not label these fields as throttle position, throttle target, pedal state, or any other physical quantity without a consumer-side arithmetic/output trace.
- Keep command `0x1FA4` separate from the asynchronous five-byte protocol. Shared SCI2 hardware does not establish shared framing or endpoint identity.

## 5. Next bounded action
Trace only direct consumers and writers of the four exact offsets `FFFFB2E0+0x58`, `+0x5A`, `+0x28`, and `+0x34`, including any code that temporarily sets GBR to `FFFFB2E0`. Exclude other B2E0 offsets unless a concrete dataflow edge links them. Prioritize determining whether these values feed an application output, a status publication path, or only serial transaction sequencing. Preserve raw semantics until a consumer chain proves more.

## Evidence PCs
- Synchronous routines: `sub_5D0D6`, `sub_5D2AC`, `sub_5D920`, `sub_5D984`, `sub_5D79E`, `sub_5D828`.
- Async scheduler and state machine: `sub_AE1F2` at `0xAE1F2`; `sub_AD4B4`; `sub_AD710`; `sub_AD9D0` at `0xAD9D0`; `sub_AE072`.
- SCI2 initialization/interrupts: `sub_AE230`; `sub_AE258`; TXI `0xAE2AC`; TEI `0xAE2FC`; RXI/ERI `0xAE338`.
- Fault-gated synchronous recovery: `sub_AE4D8` at `0xAE4D8`.
