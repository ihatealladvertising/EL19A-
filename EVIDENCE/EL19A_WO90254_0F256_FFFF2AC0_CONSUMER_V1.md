# WO90254 — 0x0F256 / FFFF2AC0 result and downstream state boundary V1

**Disposition:** CLOSED — BOUNDED COMPLETE / RECORD_ONLY. The stored U8 shadow at FFFF2AC0 has no fixed-address reader established by the pinned listing or corrected fixed-address xref. The lookup return remains live in R4 and is consumed locally by a VSS-conditioned diagnostic/qualification calculation. That calculation reaches FFFF292C and FFFF2A2C, then a separately gated FFFF22B2 state byte which is read back and mirrored to FFFF22A2. The 0x0F256 table is not established as a VSL/limiter or physical actuator input.

**Target ROM:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Listing archive:** `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`, blob `d07ae7727a23b6781cfcae7babcbd448f8429d20`; contains the pinned 27,045,080-byte listing member.  
**Corrected RAM xref:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`.  
**Unresolved dynamic-index xref:** `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv`, blob `9561c1abb75e213815a2efaab115e1ecf945930b`.

## 1. Lookup query and stored shadow

The target call in `sub_A8736` is at PC `0xA8AC4`: the 16-point UBYTE lookup at ROM `0x0F256` is called through `sub_22E10`. Its query is U8 `FFFF8531` multiplied by four and bounded before the call. The PID-0D representation for FFFF8531 is 2 km/h per source count; the helper index therefore advances in 8 km/h increments on that diagnostic representation. This proves a VSS-derived query coordinate, not the map's physical function.

The return is moved from R0 to R4 at `0xA8AC8` and stored as a shadow byte at `FFFF2150+0x970 = FFFF2AC0` at `0xA8ACE`. The return remains live in R4 after that store. A separate state/selector branch in the same routine has a default/initialization write to the same shadow offset at `0xA88AC` (the value is the immediate symbol `IVECT1`; no further numeric meaning is assigned here). The sibling companion byte at `FFFF2ABC` is stored separately and is not merged with the lookup result.

## 2. Live-register consumer — corrected effective addresses

The live return in R4 enters the local calculation under the branch determined by U8 `FFFF1C70`. The coefficient read at `0xA8AF6` uses R7 = `FFFF1054`, so the byte is `U8[FFFF13E6]`. It is not the base for later R11-indexed stores.

WO90228 V16 corrected the prior effective-address error: R11 remains `FFFF2150` through the relevant sequence. The bounded target path is:

| PC | Operation | Exact target field | Result role |
|---|---|---|---|
| `0xA8B28` | byte store using R11 + `0x7DC` | `FFFF292C` | bounded lookup-derived result |
| `0xA8B2E` / `0xA8B3C` | read then saturated UWORD update at R11 + `0x8DC` | `FFFF2A2C` | persistent local accumulator |
| `0xA8B40` | byte read using R11 + `0x974` | `FFFF2AC4` | independent branch/gate input |
| `0xA8B60` | delay-slot byte store using R11 + `0x162` | `FFFF22B2` | bounded result from the qualifying `sub_21AC0` path |
| `0xA8BCC` | alternate byte store | `FFFF22B2` | `0xFF` sentinel branch |
| `0xA8C28` / `0xA8C2C` | read then copy byte | `FFFF22B2` → `FFFF22A2` | local state mirror |

The first field `FFFF2AC0` is therefore a stored shadow; the evidenced immediate arithmetic consumer uses the still-live R4 value. The corrected path is not the V13-attributed `FFFF1830/FFFF1930/FFFF11B6` path. V16 withdraws those effective-address attributions for these instructions.

## 3. Stored-shadow read search and exact remaining boundary

- The pinned listing's fixed-literal search for `FFFF2AC0` finds its RAM declaration and the two `sub_A8736` write placements described above, but no instruction that reads the fixed offset `FFFF2150+0x970`.
- The corrected fixed-address RAM xref has no exact read row for `FFFF2AC0`, nor for the corrected intermediate fields `FFFF292C`, `FFFF2A2C`, `FFFF22B2` or `FFFF22A2`. This is a fixed-address result only.
- The older unresolved-index xref retains **2,714** `index_not_provable` accesses with base `FFFF2150`, spread across **399** functions. Those accesses include multiple data widths and unrelated dynamic offsets. They are not evidence that any one of them addresses +`0x970`; equally, without resolving their run-time indices, they cannot be converted into a global no-reader conclusion for FFFF2AC0.
- No concrete separate pointer/callback path to the exact +`0x970` byte was established in this bounded pass. The unresolved class is specifically run-time indexed access through an FFFF2150 base whose index is not known from the global xref.

Thus the shadow byte has no proven fixed-offset consumer, while the live return has a proven in-function software consumer. Global dynamic-index coverage of the broader FFFF2150 structure remains outside this one-root trace.

## 4. Functional and diagnostic boundary

The exact caller context previously traced in WO90228 places `sub_A8736` inside the gated service rooted at `sub_70620` (call at `0x708CA`). WO90228 V16 also records the P0128 / DTC slot-150 trip and clear service calls from `sub_A8736`. The proven effect is a VSS-conditioned internal diagnostic/qualification state update and accumulator path.

It does **not** prove a road-speed limiter, hard-rev threshold, injector suppression, fuel cut, throttle intervention, or terminal physical actuator. Do not promote a physical VSL label or any cell scaling from the VSS query alone. Keep `0x0F256` raw/provisional.

## 5. Reused evidence and closeout

- `EVIDENCE/EL19A_WO90228_V13_F256_REGISTER_CONSUMER.md`, blob `28ba9abe2fbef308bd1db11443ce1974daee5535`, provides the query and live-register starting trace.
- `EVIDENCE/EL19A_WO90228_F256_EFFECTIVE_ADDRESS_RECONCILIATION_V16.md`, blob `53670ce57c7b68b12cb0d8164a813ce1b7d9e8cb`, corrects the local R11/R7 base attribution and establishes the FFFF292C/FFFF2A2C/FFFF22B2/FFFF22A2 path.
- WO65803 fixed-address xref and WO65118 unresolved dynamic-index xref are used as above; neither is treated as complete indirect-pointer coverage.

No XML, ROM, LST, A2L, global xref, tooling, Findings, or other work-order lifecycle file was changed. WO90254 closes with a precise bounded result; WO90228 remains IN_PROGRESS for the wider 43-root cohort and independent VSL/actuator endpoint.
