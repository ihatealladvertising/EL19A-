# EL19A CONSULT ignition-adjustment path — bounded target trace (2026-12-28)

**Disposition:** RECORD_ONLY / bounded static target trace. No ignition-adjustment function or degree conversion is confirmed. No calibration, XML/XDF, ROM, A2L, listing, tool, or live-ECU change.

## Pinned target and listing

- Target: `VERSA f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.
- Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated Stage-16 listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`.
- Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Listing size: 27,045,080 bytes; source archive: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`.

## 1. Existing ignition output path remains the reference

The target-side timing path already established in the ignition signal-path work remains:

`sub_4410E` selects/masks the map outputs held in `FFFF1324/FFFF1325` (the inspected ignition family includes ROM surfaces `0x09B2E`, `0x09C2E`, and `0x09DAE`). The preparation/composition route reaches `sub_46E42`, which writes `U8[FFFF1992]`; `sub_470CC` consumes that state and stages the timing byte at `FFFF85CB`; `sub_27720` consumes the staged value for the ATU-II timing/coil scheduling path.

This is the known route against which a CONSULT adjustment has to be joined. The current trace does **not** establish an adjustment addend entering `FFFF1992`, `sub_470CC`, `FFFF85CB`, or the ATU-II timer path.

## 2. CONSULT Mode $22 exposes the calculated timing byte

The sparse target Mode $22 CID directory (`0x13E94–0x144B0`) has five entries whose pointer field resolves to the same byte:

| CID | Target RAM address | Descriptor cross-reference |
|---|---|---|
| `0x1107` | `FFFF85CB` | Timing advance |
| `0x1108` | `FFFF85CB` | Timing advance |
| `0x1109` | `FFFF85CB` | Timing advance |
| `0x110A` | `FFFF85CB` | Timing advance |
| `0x113C` | `FFFF85CB` | Timing advance |

These are duplicate diagnostic views of one runtime byte, not five separate adjustment values. This gives us a firm CONSULT-observable point at the output of `sub_470CC`. It does not show that the Work Support adjustment writes this byte or that the value is saved to nonvolatile memory.

## 3. A request-side service 0x31 handler exists, but is not yet the ignition control

The SCI1/request-side service dispatcher `sub_2C2C0` reads the request service byte from `U8[FFFF8003]`. At `0x2C442–0x2C44A`, service `0x31` branches to `sub_306D0`. This is a distinct path from the CAN1 frame receive/parser cluster (`INT_HCAN1_RM1` → `sub_B437E` / `sub_B5392` → `sub_B49D0` dispatch).

### Exact behavior of sub_306D0

- It reads the selector byte `U8[FFFF8005]`.
- Selector 0 is a special branch: the value is copied to `FFFF2150+0x83C` (effective address `FFFF298C`) and a positive `0x71` response is constructed.
- For selector values 1–12, it indexes the UWORD table rooted at ROM `0x14610`. Selectors 1–8 map to the one-bit masks `0x0001, 0x0002, 0x0004, 0x0008, 0x0010, 0x0020, 0x0040, 0x0080`. Selectors 9–12 map to `0xFFFF` and are rejected by the handler.
- For accepted selectors 1–8, the mask is ORed into the byte at `FFFF9BD4` (the table-derived high-byte displacement is zero for these masks).
- The two request bytes `U8[FFFF8006]` and `U8[FFFF8007]` are staged to `FFFF2F00+0x36D` and `FFFF2F00+0x36E`, i.e. `FFFF326D` and `FFFF326E`.
- If `U8[FFFF2150+0x83C]` equals 1, the handler combines the staged bytes as `(FFFF326E << 8) | FFFF326D` and writes the UWORD to `FFFF2F00+0x41C`, i.e. `FFFF331C`.
- The handler constructs a positive `0x71` response through `sub_2B734`.

The table and instruction sequence show a selector/flag-oriented diagnostic control operation with a two-byte parameter path. They do **not** identify the eight flags, assign engineering units to the two-byte parameter, or demonstrate an ignition consumer. A bounded direct-symbol check of the pinned listing finds no other direct code references to `FFFF298C` or `FFFF331C`; computed/indexed/callback access beyond that direct-reference check remains open. In particular, no direct reader or conversion from `FFFF331C` to crank degrees is established.

Therefore service `0x31` is retained as a **candidate diagnostic control path to investigate**, not labelled as `TARGET IGN TIM ADJ` and not promoted as the requested ±2° feature.

## 4. Other leads that remain donor-only or protocol-distinct

- The alignment workbook places donor symbol `mADVADH` at target candidate offset `0x8268`, whose stock byte is `0x02`. The target scalar-alignment audit records no scanner candidate, no exact-width reader match and no XML fragment hit for that address. The numeric value 2 is not evidence that it is the ±2° adjustment limit. Adjacent `0x8269/0x826A` matches are equally unproven.
- Donor A2L measurement `vADVADJ` is a RAM symbol with no established EL19A equivalent. Donor RAM addresses such as `FFFF1F8E` must not be transferred to f501.
- The older CONSULT Active Command sequence `0A 82 xx` is protocol-family evidence for a temporary timing command, but it is not established as the f501 Work Support transaction. Do not use it to infer f501 request bytes or persistence.
- Nissan's 2008 Versa EC service information includes the Work Support item `TARGET IGN TIM ADJ`, described for target ignition timing adjustment under idle conditions. This corroborates the service feature's existence; it does not identify the f501 handler, selector, parameter encoding, or save behavior.

## 5. Current conclusion and next discriminator

**Not yet found:** the exact f501 handler invoked by `TARGET IGN TIM ADJ`, the value's signedness/offset/count-to-degree conversion, the ±2° clamp, the point where it enters the spark calculation, and any persistence behavior.

The next high-value discriminator is the **CAN1 Work Support callback route**: resolve the actual callback selected through the descriptor/dispatcher structure at `0x163A4` / `sub_B49D0`, then test whether its destination or state has a def-use path into the established ignition chain. Keep that separate from the SCI1 `0x31` handler until a request/handler identity is demonstrated. In parallel, only follow the SCI-side `FFFF331C` value far enough to decide whether a computed or callback reader takes it toward ignition; do not start another broad scalar sweep.

**No calibration edit is justified.** The existing ignition map labels and scales remain unchanged. The ±2° feature and its degree arithmetic remain OPEN.
