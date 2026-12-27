# EL19A FFFF8566 conditional service/loader write path — 2026-12-27

**Target:** Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, 1 MiB, big-endian  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** RECORD_ONLY. A conditional service/loader RAM-write capability is established. An actual descriptor or packet targeting `FFFF8566`, and any ordinary engine-runtime writer, remain unproven.

## 1. Result

The target firmware contains a registered service/loader write route that can copy a CRC-validated payload to an address in the RAM window `FFFF8500–FFFFBCFF`. `FFFF8566` is inside that window.

The route is conditional on two separate state checks:

1. The registered `0x74` handler `loc_1D64` selects the write-side parser only when `sub_33FE` reports service state `0x40`.
2. The parser checks bit 3 of `U8[FFFF83AD]`. When set, it takes the CRC-validated RAM-copy path.

The startup RAM-fill routine initializes `FFFF83AD` to `0xFF`, so this second gate begins enabled. This does not prove it remains enabled for the vehicle's entire operating life or that a packet has ever used the route.

## 2. The permission-byte state

During startup, `sub_2AA4` calls `sub_275C`. Its loop at `0x27A4–0x27B4` writes longword `0xFFFFFFFF` from `FFFF8260` through the longword at `FFFF83CC`. This includes the aligned longword at `FFFF83AC`, making `U8[FFFF83AD] = 0xFF` at initialization.

In `sub_1C5C`, PC `0x1C78` loads `R5 = FFFF83AC`. PC `0x1CA2` reads byte `R5+1`, i.e. `FFFF83AD`; PC `0x1CA8` tests bit 3. When that bit is set, the branch at `0x1CAA` enters the CRC-validation route beginning at `0x1CB8`. The alternative path reports/returns without performing the RAM copy.

This identifies the precise gate; it does not establish that the byte is immutable after startup.

## 3. Registered write/read service entries

The registration data around ROM `0x4D70–0x4E20` contains:

- Entry at `0x4DE4`: header bytes `74 00 00 00 A2 00 00 00`, with the associated handler pointer at `0x4DF0` resolving to `loc_1D64`.
- Adjacent entry at `0x4DFC`: header bytes `75 00 00 00 82 00 00 00`, with the associated pointer at `0x4E08` resolving to `loc_1620`.

The nearby data includes the ASCII identifier `LOADER80`. Taken together, these are strong internal evidence of a loader/service subsystem. They do **not** identify a public diagnostic standard or prove when the service is reachable from a running vehicle.

`loc_1D64` calls `sub_33FE`. That helper reads the word at `FFFF8230` and returns `(word << 1) >> 8`, equivalent to the unsigned word shifted right by seven. Thus a return value of `0x40` corresponds to raw `FFFF8230` values `0x2000–0x207F`. When the result is `0x40`, `loc_1D64` calls `sub_1C5C`; otherwise it selects `sub_16FC`, the complementary read-side route.

## 4. Conditional entry into service state 0x40

The status callback pair registered around `0x4D90` points to `loc_3EC6` and `loc_3F44`.

- `loc_3EC6` recognizes a bounded set of status bytes, including `0xFA`. For the matching path it stages the byte in `FFFF821C` and dispatches through `sub_3B90`.
- `loc_3F44` examines the staged status. Its `0xFA` branch reaches `loc_4004`.
- `loc_4004` requires `sub_33FE` to return `0x04` before calling `sub_3E54` with mask `0x40`.
- `sub_3E54(0x40)` rewrites the service-state word as `(old_word & 0x007F) | 0x2000` when that bit is not already set. A subsequent `sub_33FE` therefore reports `0x40`.

This is a target-backed conditional state transition through the communication/status callback machinery. The code proves the internal status handling and state change; it does not prove that a matching external status exchange occurred on the user's ECU.

## 5. Descriptor validation and actual copy operation

With service state `0x40`, `loc_1D64` enters `sub_1C5C`. The parser:

- Uses descriptor bytes 1–3 to build a 24-bit destination offset with the upper address byte forced to `0xFF`.
- Reads the payload length from descriptor byte 4.
- Checks the descriptor's expected marker and the CRC through `sub_15CC`; the caller compares the returned CRC state with residue `0xF0B8`.
- Checks that the destination and end address lie within the permitted RAM window beginning at `FFFF8500` and ending before `FFFFBD00`.
- Copies the payload starting at descriptor offset +5 to the selected destination, byte by byte.

The accepted payload length is bounded to 1–`0x30` bytes. Since `FFFF8566` is inside the destination window, a valid descriptor selecting destination `0xFF8566` can write it.

No actual descriptor selecting `0xFF8566`, matching payload, successful CRC exchange, or execution trace has been found. The conclusion is therefore **firmware capability**, not proof of a historical write.

## 6. How the state is cleared

The periodic callback poller `sub_36A6` is entered from the initialization/interrupt service chain and dispatches callback records rooted around `0x4D84`. It maintains a countdown at `FFFF8246`. When that countdown expires, its path calls `sub_3E90`.

`sub_3E90` stores the interrupt-vector marker at `FFFF8244` and normalizes `FFFF8230` to:

```
FFFF8230 = (FFFF8230 & 0x007F) | 0x0080
```

This clears the high-word service flags, including the `0x40` state, and returns the control word to the `0x80–0xFF` baseline range. The service state is therefore transient and has a timer/countdown-driven clear path.

## 7. Consolidated disposition

### PROVEN

- Startup initialization writes `0xFF` to `FFFF83AD`, so bit 3 starts set.
- `sub_1C5C` explicitly tests `FFFF83AD.bit3` before the CRC-validated write route.
- The `0x74` registration resolves to `loc_1D64`; its write-side parser is selected when `sub_33FE` reports state `0x40`.
- The parser validates descriptor data, CRC, destination range and payload length, then performs a bytewise RAM copy.
- `FFFF8566` is a legal destination for that copy.
- The service-state word has an explicit countdown/reset path that clears the `0x40` mode.

### INFERRED / LIMITED

- The registered entries, paired read/write handlers and `LOADER80` identifier strongly support a loader/service subsystem classification.
- The `0xFA` callback route is a candidate internal transition into service state `0x40`; no external exchange is available to establish its real-world trigger or use conditions.

### NOT PROVEN / OPEN

- No actual `0x74` descriptor targeting `0xFF8566` has been observed.
- No proof that this path has written `FFFF8566` in the user's ECU.
- No ordinary combustion-control/runtime producer for `FFFF8566` has been identified.
- No physical meaning, knock-sensor identity, knock-event semantics, update cadence or timing-retard role can be assigned to `FFFF8566` from this service path.
- The earlier inherited-`GBR` byte store at PC `0x64456` remains a separate unresolved candidate for the ordinary callback/runtime writer census.

## 8. Relationship to prior findings and next step

This is a follow-on to `EL19A_14EE2_FFFF8ACA_TO_FFFF8566_JOIN_TEST_2026-12-27.md` and the knock-sensor/timing-correction source trace. It does not overturn the earlier negative result for the tested callback candidates or establish the proposed `0x14EE2 → FFFF8ACA → FFFF8566` dataflow. It adds a separate, conditional service/loader write capability.

Keep the working conclusion as: **FFFF8566 has a possible service/loader ingress writer, but no confirmed ordinary engine-runtime producer and no target-proven knock meaning.** The next bounded discriminator is evidence of an actual `0x74` descriptor/transaction and its destination, not another broad static scan.

No ROM, LST, A2L, XML/XDF, calibration payload, axis/scaling, tooling or work-order lifecycle was changed. RECORD_ONLY.
