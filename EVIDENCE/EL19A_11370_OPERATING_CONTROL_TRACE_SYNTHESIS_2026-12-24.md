# EL19A 0x11370 operating-control trace synthesis — 2026-12-24

**Target:** Nissan EL19A / MR18DE / SH7058 / FID 8CMCKRN5  
**ROM:** `EVIDENCE/VERSA f501.bin` (MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Scope:** Integrate the existing target-side traces around `0x11370`, its caller, and the paired status qualification path. This is a synthesis checkpoint, not a new global xref or physical-endpoint claim.

## Established caller and map context

The callback dispatcher `sub_20DCE` sweeps the 123-entry callback table. Its Trustful entry at `0x21898` reaches `loc_6ED74`, which calls `sub_6F8EC` and then tail-enters `loc_67D94`. The normal-bank callback is a separate entry at `0x21894` and runs sequentially in the same dispatcher sweep; the evidence does not establish an exclusive Normal/Trustful mode selector.

In `loc_67D94`, maps `0x121C4` and `0x123C4` are looked up using axes `0x128DE` and `0x12E18`, with queries `U16[FFFF1026]` and `U16[FFFF8500]`. Their UWORD results stage at `FFFF1732` and `FFFF1734`, then blend with weight `FFFF158C` into `FFFF1028`. This is a Trustful-specific dataflow, distinct from the normal-bank maps `0x0D456/0x0D656`, whose weighted/capped result is staged at `FFFF10C0`.

## 0x11370 local correction and state gate

The actual reads in `loc_67D94` are:

| ROM address | Target value | Read PC | Verified effect |
|---|---:|---:|---|
| `0x11738` | `0x0000` UWORD_BE | `0x67E2E` | Gates whether the UNM_155/156 path is entered |
| `0x11384` | `0x00` UBYTE | `0x67E56` | Multiplier that forces the correction numerator and division result to zero |
| `0x11370` | `0xFF` UBYTE | `0x67E60` | Subtracted from that zero result; nonnegative clamp leaves the correction at zero |
| `0x113C4` | `0x015E` UWORD_BE | `0x67ED8` | First state threshold |
| `0x113C6` | `0x02FC` UWORD_BE | `0x67F22` | Second threshold; unreachable in this reader's current control-flow graph |

For `qY=U16[FFFF84FE]>0`, the path bypasses UNM_155/156, writes `FFFF172C=0`, and stages `qY` at `FFFF172E`. Only `qY=0` reaches the correction and first-threshold logic. In that case, `0x11384=0` forces the correction calculation to zero; subtracting `0x11370=0xFF` and clamping still yields `FFFF172C=0`. The first threshold comparison fails and sets `FFFF35AC.bit5`; the second threshold read is bypassed.

The routine then compares `FFFF35AC.bit5` with `FFFF3589.bit7`. If they differ, both are cleared; if they agree, they are preserved. Later mode/state gates select either the residual at `FFFF172E` or the original `U16[FFFF1026]`, storing the selected UWORD at `FFFF1730`. The exact later gates are documented in FND-000060 and REC-000061.

## Separate twin threshold reader

The exact-value pair `0x091EE=0x015E` / `0x091F0=0x02FC` is a separate placement, read by `sub_66CDC` at `0x66FA4` / `0x66FDA`, called from `loc_66C80` (callback-table entry `0x2189C`). It controls `FFFF3589.bit7` and stages a UWORD at `FFFF10EC`. Its first query is `U16[r10+0x2A]`, with the absolute R10 base unresolved in that local path; its second query is `U16[FFFF1000]`. Do not transfer the query semantics of the `0x113C4/0x113C6` reader to this twin.

## Software-role conclusion and limits

The strongest current software-level description is **Trustful correction post-processing with dual-path operating-state qualification**. The evidence supports a common qualification/synchronization mechanism across the two threshold readers, but it does not establish a physical subsystem identity.

In particular:
- `FFFF1028` is consumed by later arithmetic/state paths, including a coefficient-based calculation staging `FFFF10CA`; no named actuator or hardware endpoint is established by the bounded trace.
- `FFFF1730` and `FFFF10EC` are internal UWORD staging outputs; their eventual physical consumers remain unresolved.
- Separate accesses to nearby bytes (including `0x11371` and `0x11377`) have not been shown to belong to the `loc_67D94` calculation. Do not treat `0x11370–0x113DF` as one packed operating-control structure.
- Do not label this as torque, throttle, airflow, ignition, injector, traction-control, or limp-mode logic without a further target-side consumer trace.

## Existing evidence anchors

- `FND-000060` / `REC-000061`: `0x11370/0x11384`, `0x113C4/0x113C6`, `0x11738`, actual read PCs, path reachability, status synchronization, and `FFFF1730`.
- `FND-000072` / `REC-000074`: separate `0x091EE/0x091F0` reader, `FFFF3589.bit7`, and `FFFF10EC`.
- `WO65097`: normal-bank versus Trustful map paths and first downstream RAM-stage consumers; physical subsystem unresolved.
- `WO65347`: dispatcher sweep and distinct sequential normal/Trustful callback entries.

**Disposition:** retain the ROM objects as raw/provisional. No XML, ROM, LST, A2L, workbook, or work-order status change is made by this synthesis. The next bounded step is to trace the producers and downstream consumers of `FFFF1730` and `FFFF10EC` far enough to determine whether either reaches a named control or hardware-facing endpoint.
