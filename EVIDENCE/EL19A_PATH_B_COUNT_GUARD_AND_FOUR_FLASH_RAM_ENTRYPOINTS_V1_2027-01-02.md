# Path-B command-0x34 count-guard review and four flash RAM-entrypoint census — V1 (2027-01-02)

## Scope and result

This bounded static follow-up covers two questions:

1. Does either direct caller of Path-B `sub_2C574` validate the packet count at `FFFF8009` against the third-segment receive extent before invoking `sub_2BDA6`?
2. Is `FFFF1800..FFFF1848` the only RAM-code dependency of the ROM flash routine at `0x4B34`, and can the code image extent/source be recovered from stock f501?

**Result:** no count-versus-received-length validation appears in either audited `sub_2C574` caller or the shared handler. The additive frame checksum validates received segments but does not relate the copy descriptor's count to the fresh payload length. Separately, the ROM flash path contains four RAM code entrypoints, not just two: `FFFF1820`, `FFFF1810`, `FFFF1020`, and `FFFF1010`. The RAM code bytes and their required extents remain absent/unresolved in the stock application image. The existing full-chain NO-GO remains.

Static work only. No live ECU, J2534, bus, RAM/SFR, pin, or flash operation was performed.

## 1. Exact stock-ROM byte verification

The library contains two 1 MiB copies of the stock `VERSA f501.bin`; both are byte-identical and have SHA-256:

```
bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
```

The local `f501_MOD.bin` has SHA-256 `3d619dbede1800e46c0853ba386ec8f7ca5326bc8e95df240a570ddaa4a736d0`. It differs from stock at 658 byte positions overall, but has **zero differences** in ROM `0x4B34..0x4D7F`, covering the flash routine, its two adjacent wrapper routines, and the associated entrypoint pointer literals. This means the modified calibration image does not change the flash-entry code or those pointer constants.

The bytes at stock ROM `0x4B34..0x4D7F` were read directly and correlate with the Stage-16 annotated listing. The four big-endian literals are present exactly once each:

| ROM literal | Stored target | Code call site |
|---|---|---|
| `0x4D54` | `FFFF1820` | `0x4BB0` |
| `0x4D5C` | `FFFF1020` | `0x4C28` |
| `0x4D64` | `FFFF1810` | `0x4C74` |
| `0x4D6C` | `FFFF1010` | `0x4CBC`, `0x4CD4`, `0x4CFC` loop |

The literals identify RAM entry addresses only. They do not contain the code bytes located at those RAM addresses.

## 2. Both Path-B command-0x34 callers converge without a descriptor-length guard

### 2.1 State-5 selector dispatcher

The State-5 dispatcher at `sub_2C220` compares the staged first selector byte at `FFFF8003`. On `0x34`, `0x2C242–0x2C246` branches directly to `sub_2C574`. This branch performs selector dispatch; it does not inspect `FFFF8009`, compare the requested copy count with `FFFF8107), or establish a destination allowlist.

### 2.2 Poller dispatch

A second caller is at `0x2C90A–0x2C912`: when its command byte equals `0x34`, it calls the same `sub_2C574` function through the pointer at `0x2C970`. No descriptor-count comparison is performed in the immediate dispatch block. Its outer polling and framing gates are separate from the count field.

### 2.3 Shared handler and checksum boundary

At `sub_2C574`:

- `sub_2BD74` is called with `R4=0` from the `0x2C57E` delay slot.
- Destination is assembled from `FFFF8005..FFFF8008`.
- The byte at `FFFF8009` is loaded at `0x2C588` and passed as `R6` to `sub_2BDA6`.
- `R5=5` is the source offset, so payload begins at `FFFF800A`.

The shared helper does not compare the descriptor count against `FFFF8107` or constrain the destination range. No additional count guard was found in either direct caller path.

The `sub_2BD18` segmented checksum uses the independently derived segment-length bytes `FFFF8105..FFFF8107` for the areas beginning at `FFFF8000`, `FFFF8003`, and `FFFF8005`. It compares an additive checksum with `FFFF8104`. This provides framing/integrity over the received message segments; it does **not** enforce that the application-level copy descriptor count at `FFFF8009` is no greater than the number of fresh payload bytes in the third segment.

Combined with the preceding V1 frame-extent note:

- A correctly staged phase-zero selector-0x34 frame can provide 255 bytes in the third segment.
- Five bytes are consumed by the destination/count descriptor, leaving up to 250 fresh payload bytes.
- Counts 1–250 can terminate normally in `sub_2BDA6`; counts 251–255 are not explicitly rejected and appear to wrap its byte source index before it can reach the non-wrapped end comparison.
- On shorter third segments, a descriptor count larger than the fresh payload extent can make the helper read stale/unreceived buffer tail bytes unless an as-yet-unidentified global guard prevents it.

This is a static absence within the audited direct call chain, not a global claim that no other policy or external authorization exists.

## 3. Four RAM-resident code entrypoints in the flash routine

### 3.1 `FFFF1820` and `FFFF1020` in the `0x4B34` routine

The ROM routine starting at `0x4B34` performs two distinct RAM-base probes and invokes two RAM entrypoints:

1. It loads base `FFFF1800`, writes `0xFF` to `[FFFF1800]`, reads it back, and inspects the result. It then loads `FFFF1820` and executes `jsr @r6` at `0x4BB0`, with `R4=0x0FA0` and `R5=IVECT1`.
2. It later loads base `FFFF1000`, writes `0xFF` to `[FFFF1000]`, reads it back, and inspects the result. It then loads `FFFF1020` and executes `jsr @r6` at `0x4C28), again with `R4=0x0FA0` and `R5=IVECT1`.

These are independent RAM target addresses. The byte writes/readbacks are marker/access checks; the code does not copy or construct the routine bytes in either region before the calls.

### 3.2 `FFFF1810` wrapper

ROM routine `0x4C62`:

- preserves its incoming `R4` into `R5`;
- loads `R4=FFFF8328`;
- writes `0x5A` to the byte at `FFFFE804` (FTDAR base `FFFFE800` plus offset 4);
- loads the pointer literal for `FFFF1810`;
- calls `jsr @r6` at `0x4C74).

The RAM routine's code and required byte extent are not present in the caller. No direct ROM callsite for entry `0x4C62` was established in this bounded review, so its own invocation/reachability must remain separate from the existence of the call instruction inside it.

### 3.3 \`FFFF1010\` wrapper (actual entry \`0x4C96\`)

The wrapper begins at \`0x4C96\`, not \`0x4C94\`. Address \`0x4C94\` is the \`mov.l @r15+,r14\` delay-slot instruction of the preceding wrapper's \`rts\` at \`0x4C92\`; it completes the \`0x4C62\` wrapper epilogue. The next routine prologue starts at \`0x4C96\`.

The \`0x4C96\` routine calls \`FFFF1010\` at three instruction sites:

- \`0x4CBC\` after loading \`R4=7\`;
- \`0x4CD4\` after loading \`R4=8\`;
- \`0x4CFC\` inside a loop whose \`R4\` values begin at 8 and advance through 15, with loop status tracked via \`FFFF8271\`. The listing loads \`FFFF1010\` into R12 at \`0x4CF0\`, moves R12 to R5 at \`0x4CF8\`, and calls through R5 at \`0x4CFC\`.

This establishes multiple parameterized calls to the RAM entrypoint, not the implementation or its code size. As with \`0x4C62\`, this audit does not establish a direct ROM caller for the wrapper entry \`0x4C96\`.

## 4. RAM map and source/extent boundary

The pinned Stage-16 listing marks the RAM address bytes at `FFFF1010` and `FFFF1020` as undefined/reserved in the application map, and likewise marks the `FFFF1800` area as RAM rather than stock ROM code. The `FFFF1000` area is also a live application data structure, with many normal-mode accesses to other offsets; its use as the base of a flash-mode RAM entrypoint does not define the length of an uploaded code image.

The `FFFF1800..FFFF1848` window remains a dual-use application-data / flash-code overlay. In normal execution, `FFFF1810` is a filter state written by `sub_36A26`, while `FFFF1820` is read by normal code and is also a flash-mode call target. The existence of the additional `FFFF1000`-based entrypoints shows that the flash-side RAM dependency is not limited to the 72-byte `FFFF1800..FFFF1848` window.

The stock ROM bytes inspected here include the entrypoint pointer literals but no code bytes or byte-count/extent descriptor for the four RAM routines. The ROM routine passes register arguments to the RAM entries, but no source pointer + source length for provisioning their code is recovered from these call sites. The earlier bounded census in WO65505 remains a negative for ordinary fixed-copy/movca.l staging into the `FFFF1800` window; Path-B's generic destination-copy helper is an additional conditional transport capability, not evidence that a valid image is available.

**No exact code-image size may be inferred** from the four entry addresses, from the spacing between them, from the marker byte locations, or from the `R4=0x0FA0` argument. That argument's operational meaning is not assigned here. The 250-byte Path-B payload capacity shows only that a packet could carry enough bytes to cover a small routine image if such an image and accepted transfer existed.

## 5. Current technical disposition

- Path-B `sub_2C574` has two statically identified callers; neither immediate path applies a count-vs-frame-length bound before the common `sub_2BDA6` sink.
- The additive segment checksum is not that bound and is not a keyed authorization mechanism.
- The stock flash routine references four RAM code entrypoints: `FFFF1820`, `FFFF1020`, `FFFF1810`, and `FFFF1010`.
- The `FFFF1000` and `FFFF1800` regions have normal-running data uses and separate flash-mode RAM call targets. Required code extents and source payloads remain unresolved.
- Path-B packet-directed RAM copy could in principle target either RAM window; no valid payload, actual write, complete handler installation, dynamic call to `0x4B34`, or flash operation is proven.

**Disposition: NO-GO for treating the full flash chain as understood.** WO90391 remains OPEN/P1. Static work only; no ECU request, live capture, J2534, pin/RAM/SFR probe, boot-mode transition, erase/program action, ROM modification, or calibration change was performed.

## Source anchors

- Exact stock `VERSA f501.bin`: SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- `f501_MOD.bin`: 658 differing bytes overall versus stock; zero differences in `0x4B34..0x4D7F`.
- Stage-16 annotated listing:
  - `0x4B34..0x4C60`: flash routine and `FFFF1820` / `FFFF1020` calls.
  - `0x4C62..0x4C92`: `FFFF1810` wrapper.
  - `0x4C96..0x4D3C`: `FFFF1010` wrapper/loop (`0x4C94` is the prior wrapper's return-delay-slot pop).
  - `0x4D54`, `0x4D5C`, `0x4D64`, `0x4D6C`: four RAM-entrypoint literals.
  - `0x2C242..0x2C246`, `0x2C90A..0x2C912`, `0x2C574..0x2C5B2`: two selector-0x34 callers and shared handler.
  - `0x2BD18`, `0x2BDA6`: additive segmented checksum and byte-indexed copy helper.
- `CONTROL/WO65505.md`: existing bounded negative for ordinary fixed-copy/movca.l transport into the `FFFF1800` overlay.
- `EVIDENCE/EL19A_PATH_B_COMMAND34_EXTENDED_FRAME_EXTENT_AND_RAM_COPY_LIMIT_V1_2027-01-02.md`: phase-zero 255-byte third-segment and 250-byte terminating-copy analysis.


## 2027-01-02 — Caller and function-boundary reconciliation

A follow-up traced the high-level path to the routine at \`0x4A32\` and corrected the broad function-attribution issue in the current WO65120 candidate graph. The type-3 sender is the short routine \`0x4A32..0x4A68\`: it prepares a response, calculates its checksum, transmits it, and returns. It is called from \`sub_1082\` at \`0x12D8\`; for selector \`0x34\` in the separate \`FFFF7000\` message buffer, the \`R4=0x40\` response path is selected after a destination-copy readback mismatch. This is not a call to the flash helper.

The interval \`0x4A32..0x4D3E\` in the master function index is marked \`INDEX_DERIVED_CANDIDATE_UNADJUDICATED\` and crosses multiple control-flow boundaries: the type-3 sender ends at \`0x4A68\`; a separate RTE-terminated handler spans \`0x4A7C..0x4B32\`; the flash helper spans \`0x4B34..0x4C60\`; the \`FFFF1810\` wrapper spans \`0x4C62..0x4C94\`; and the \`FFFF1010\` wrapper starts at \`0x4C96\` and spans through \`0x4D3E\`. \`0x4C94\` is a delay-slot pop completing the \`0x4C62\` wrapper, not an independent function entry.

The aggregated call-graph edges at \`0x4BB0\`, \`0x4C28\`, \`0x4C74\`, \`0x4CBC\`, \`0x4CD4\`, and \`0x4CFC\` therefore do not belong to the \`0x4A32\` type-3 sender. No statically resolved inbound call edge or fixed ROM dispatch-table target was found for the separate entries \`0x4B34\`, \`0x4C62\`, or \`0x4C96\`; aligned ROM pointer-literal scans were also negative. This is not proof of unreachability because computed targets, unresolved indirect calls, RAM-resident dispatch, or another execution context remain possible.

The type-3 message path through \`FFFF7000\` remains distinct from the Path-B SCI1 state-5 \`sub_2C574\` path through \`FFFF8000\`, despite both using numeric selector \`0x34\`. Full flash-chain disposition remains NO-GO; WO90391 remains OPEN/P1. See \`EVIDENCE/EL19A_TYPE3_CALLER_AND_FLASH_HELPER_BOUNDARY_RECONCILIATION_V1_2027-01-02.md\` for the source-pinned trace.
