# SCI1 RAM callback FFFF8478 and code/data-overlay audit — V1 (2027-01-02)

## Scope and result

This bounded static pass adjudicates two unresolved register-indirect calls in the SCI1/service-related code and checks the RAM target's other ROM-visible uses. Target authority is stock `VERSA f501.bin` (1 MiB; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`) and the pinned annotated listing `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`).

**Result:** unresolved calls at ROM PCs `0x2C8C6` and `0x31196` both target the same fixed RAM address, `FFFF8478`. The value comes directly from the ROM data word at `0x13B00`; it is not a mutable pointer fetched from a RAM slot. The RAM routine body and its extent are absent from the ROM listing. The same RAM address range is also read and written as ordinary data by other routines, so this is a code/data-overlay candidate, not a proven stable executable image.

The result identifies a plausible missing RAM-resident service callback that could form an intermediate handoff, but it does **not** establish that the callback calls ROM flash helper `0x4B34`. The full flash chain remains NO-GO.

## 1. Shared target provenance

The ROM structure beginning at `off_13AE8` contains:

| ROM address | Stored value |
|---|---|
| `0x13AE8` | `FFFF8000` |
| `0x13AEC` | `FFFF8471` |
| `0x13AF0` | `FFFF9840` |
| `0x13AF4` | `FFFFA072` |
| `0x13AF8` | `FFFF2118` |
| `0x13AFC` | `FFFF3B86` |
| `0x13B00` | `FFFF8478` |
| `0x13B04` | `FFFF9840` |
| `0x13B08` | `FFFF1000` |
| `0x13B1C` | `FFFFB61C` |

`0x13B00` is a literal `.data.l FFFF8478`. Both call sites load the base `0x13AE8` into R7, load the longword at offset `0x18` into R4, and execute `jsr @r4`. Thus the statically proven target is exactly `FFFF8478`.

| ROM call PC | Target construction | Call context |
|---|---|---|
| `0x2C8C6` | `R7=0x13AE8` at `0x2C878`; `R4=[R7+0x18]=FFFF8478` at `0x2C8C4` | `sub_2C74E` |
| `0x31196` | `R7=0x13AE8` at `0x3114C`; `R4=[R7+0x18]=FFFF8478` at `0x31194` | `sub_31070` |

This resolves the target address of two rows currently present in `EVIDENCE/WO65120_call_graph_unresolved.tsv`. Their RAM callee body remains unobserved. The generated call-graph products are deliberately not hand-edited; record this for the next controlled regeneration that can represent RAM callees consistently.

## 2. Call-site conditions and surrounding routes

### `0x2C8C6` — SCI1 poller path

- `sub_2C74E` is called from `sub_2C634` at `0x2C6CC`, through `sub_2C6DA`.
- In `sub_2C634`, `U8[FFFF860D].bit5 == 0` takes the `sub_2C6DA` / `sub_2C74E` path. When bit 5 is set, control instead enters the RAM-clear setup beginning at `0x2C652` and exits without that `sub_2C74E` call.
- `sub_2C74E` loads the structure at `0x13AE8`. Its buffer start is `FFFF8000` and its end marker is `FFFF8471`.
- The path reaching `0x2C8C6` first advances a longword pointer from the start through the buffer window, writing `IVECT1` (encoded immediate zero) at each step until the pointer is at or beyond `FFFF8471`. It then writes the ROM marker byte from `0x13AB4` to `FFFF8000` and calls `FFFF8478`.
- The buffer-fill loop's last longword store is at `FFFF8470..FFFF8473`; it does not overwrite the callback entry beginning at `FFFF8478`.

This is a static service/receive callback path. It does not establish that the receive window contained an accepted service frame or that the routine at `FFFF8478` was valid code at the time of invocation.

### `0x31196` — shared `sub_31070` callback

- `sub_31070` has direct BSR callers at `0x30BFA` and `0x30CCE`.
- Its selector branch checks `U8[FFFF8003] == 0x34`; when equal, it checks `U8[FFFF8004] == 0x83`.
- The `0x34/0x83` case branches around the bulk-clear block. The `0x34` case with second byte not equal to `0x83` enters that block. Other selector values also bypass it. Both routes rejoin; this comparison is not promoted to an authorization gate.
- In the bulk-clear block, the code fills the RAM interval beginning at `FFFF8478` and ending at `FFFFB61C` with `IVECT1` (zero), and separately clears the interval `FFFF1000..FFFF3B85`.
- Later, the common path calls `FFFF8478` at `0x31196` only when `U32[FFFF8440] == 5` and `U8[FFFF82E0].bit1 == 0`.

There is an unresolved control-flow tension: the `0x34` / second-byte-not-`0x83` branch clears the callback address range, but it rejoins the path that can call `FFFF8478` under the later state/flag gate. This pass does not prove the state/flag gate makes that combination impossible, nor does it identify a repopulation between the clear and call. The `0x34/0x83` route preserves the range through that particular clear block, but it is not an authorization conclusion.

## 3. Code/data overlay evidence at `FFFF8478..FFFF847F`

The same physical RAM bytes have other static uses:

- At `0x25314..0x2531C`, a result returned by `sub_2AA64` is shifted and stored at `FFFF847E`.
- At `0x525A0..0x525B0`, a result returned by `sub_2AA64` is shifted and stored at `FFFF847C`.
- `sub_20DCE` at `0x20E08..0x20E1A` copies the two words at `FFFF847C` and `FFFF847E` into `FFFF8478` and `FFFF847A`.
- Other routines read `U16[FFFF8478]` at `0x731BE` and `0x73962`, and read `U16[FFFF847A]` at `0xAE96E`.

Accordingly, `FFFF8478..FFFF847B` is not established as a permanently reserved code region. It is used as ordinary mutable data by other application paths, while the two service-related call sites treat its base address as executable. The defensible classification is **RAM code/data overlay with unresolved runtime contents and ownership**.

The ROM listing's RAM map marks `FFFF8478` and `FFFF847C` as undefined storage; it provides no instruction bytes or extent for the RAM routine. The copy from `FFFF847C` to `FFFF8478` shows one producer for those bytes, but does not establish that the copied values form a valid instruction sequence.

## 4. Relationship to Path-B staging and the flash helper

- The separate Path-B `sub_2C574` route remains a packet-directed RAM-copy capability: destination is supplied in `FFFF8005..FFFF8008`, count in `FFFF8009`, and payload begins at `FFFF800A`. Its traced helper has no destination-region allowlist. Therefore a packet could conditionally name `FFFF8478` as a destination; this is a capability observation, not proof that any frame did so.
- The `0x2C8C6` and `0x31196` call sites show that stock ROM contains service-related paths that can transfer control to the RAM address `FFFF8478`.
- No body bytes, entry extent, accepted packet, target-specific write, or source image for `FFFF8478` is available in the pinned ROM evidence.
- No evidence in this pass shows the RAM callback calling `0x4B34`, the `0x4C62` wrapper, or the `0x4C96` wrapper. The earlier negative direct-call/pointer scan for those ROM entries remains valid only within its stated limits; a RAM callback body is a possible unobserved dynamic link, not a proven edge.

## 5. Adjudication and disposition

Resolved target addresses in the current 228-row unresolved register:

| Call PC | Target | Status |
|---|---|---|
| `0x2C8C6` | `FFFF8478` | Target address resolved; RAM body/extent unresolved |
| `0x31196` | `FFFF8478` | Target address resolved; RAM body/extent unresolved |
| `0x4CFC` | `FFFF1010` | Resolved in the preceding flash-helper audit |

The other 225 unresolved observations remain unadjudicated by this bounded pass. The generated graph, summary, dispatch table, and unresolved TSVs were not modified.

**Disposition: NO-GO for the full flash chain.** This pass discovers a common RAM callback target and a code/data-overlay constraint, but does not prove a valid callback image or any path from it to `0x4B34`. Static-only: no ECU, bus, J2534, pin, RAM/SFR, boot-mode, erase, write, or programming operation was performed.

## Source anchors

- `0x13AE8..0x13B1C`: service buffer/region descriptor literals.
- `0x2C634..0x2C6CC`: bit-5-dependent setup and `sub_2C74E` call chain.
- `0x2C74E..0x2C8C8`: SCI1 poller and RAM callback call.
- `0x30BFA`, `0x30CCE`, `0x31070..0x31198`: `sub_31070` callers, branch, region clear, guards, and RAM callback call.
- `0x20DCE..0x20E1A`, `0x25314..0x2531C`, `0x525A0..0x525B0`, `0x731BE`, `0x73962`, `0xAE96E`: RAM overlay producers/consumers.
- Prior Path-B evidence: `EVIDENCE/EL19A_PATH_B_COUNT_GUARD_AND_FOUR_FLASH_RAM_ENTRYPOINTS_V1_2027-01-02.md` and `EVIDENCE/EL19A_PATH_B_SERIAL_INGRESS_AND_COMMAND34_STAGING_TRACE_V2_2026-12-31.md`.
- Prior flash boundary evidence: `EVIDENCE/EL19A_FLASH_HELPER_UNRESOLVED_INDIRECT_CALL_AUDIT_V1_2027-01-02.md`.