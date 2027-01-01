# EL19A Path-B SCI1 priority installation and VBR context V2

**Date:** 2027-01-01  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058-SH705822N / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Disposition:** RECORD_ONLY. No ROM/calibration or tooling changes.

> **V2 supersedes the priority-startup and VBR-context interpretation in lifecycle report V1 Section 5 and its Section 8 addendum.** V1 correctly traced the latch lifecycle and consumer masks, but incorrectly classified the `INT_TRAPA62` / `sub_259C4` route as an exceptional path outside the pinned reset flow. The actual f501 `Poweron_Reset` predicate selects that path before the `sub_2AA4` fallback.

## 1. Executive result

The pinned f501 reset image takes the VBR=`0x20004` alternate-vector scheduler branch:

```
Poweron_Reset
  -> boot predicate (0x8000/0x8080 and signature at 0xFFF84)
  -> VBR = 0x20004
  -> TRAPA #0x3E
  -> alt vector entry 0x200FC
  -> INT_TRAPA62
  -> sub_24D98
  -> sub_246EC
  -> sub_259C4
  -> IPRK[SCI1] = 9
  -> periodic scheduler loop
```

This is selected by the pinned ROM bytes and is not merely a possible later diagnostic path. `sub_259C4` installs SCI1 IPRK priority 9 at PC `0x259F0`, before `INT_TRAPA62` enters its recurring callback loop at `0x2508E). The subsequent loop lowers the SR interrupt mask to 8 via the `0x3C8F` mask at `0x25092–0x25094). The principal ATU callback `loc_2B380` later uses IMASK 7 before calling `sub_2BEAC`; priority 9 is above both masks, so an enabled SCI1 ERI/RXI event is statically eligible to pre-empt the principal latch consumer.

The lifecycle report's set/cleanup/consume findings remain valid. This V2 corrects when priority 9 is installed and which VBR table applies to stock startup.

## 2. Exact Poweron_Reset predicate on the pinned ROM

The code at `0x267E–0x26A6` performs two checks before consulting the signature:

1. `off_26E0` supplies address `0x8000); `off_26E4` supplies `0x8080).
2. The pinned listing has ROM byte `[0x8000] = 0xFF) at PC-addressed data row `0x8000), and `[0x8080] = 0xEE) at row `0x8080).
3. Instructions `0x268A–0x2692` compute:
   `R6 = [0x8000] & ([0x8080] | 0xF0) = 0xFF & (0xEE | 0xF0) = 0xFE).
4. The compare at `0x2698` checks this result against `0xFF). It is unequal, so the `BT/S loc_26BE` at `0x269A` is not taken.
5. The comparison at `0x26A4` checks `R6 >= 0xF0). `0xFE >= 0xF0`, so the `BF loc_26BE` at `0x26A6` is not taken either.

The signature check therefore executes:

- `0x26A8`: R5 = `0x000FFF80`.
- `0x26AA`: R6 = immediate signature `0x4E4855F9`.
- `0x26AC`: load dword from `[0xFFF84]`.
- The listing's ROM data at `0xFFF80) is `01 FF FF FF 4E 48 55 F9 ...`; consequently `[0xFFF84] = 0x4E4855F9).
- `CMP/EQ` at `0x26AE` sets T=1; `BT loc_26B8` at `0x26B0` is taken. The byte `[0xFFF80]=0x01` is not consulted on this matching-signature branch; that byte test at `0x26B2–0x26B6` is the fallback used only when the dword signature does not match.

At `loc_26B8`, the code loads the literal `0x20004`, writes VBR at `0x26BA), then executes `TRAPA #0x3E` at `0x26BC`. The alternate branch is therefore selected for the pinned f501 values. The fallback at `loc_26BE` (`sub_2AA4`, then VBR=0) is not the branch selected by these pinned constants.

## 3. Alternate vector entry and priority writer

The alternate table begins at `0x20004). At `0x200FC), offset `0xF8` from that base, its User TRAPA 62 entry contains pointer `0x00025004`, `INT_TRAPA62`. Thus the `TRAPA #0x3E` from `0x26BC` enters `INT_TRAPA62) at `0x25004`.

The relevant initial sequence is:

- `INT_TRAPA62` begins at `0x25004`; it configures its timer/status environment and sets SR IMASK 15 at `0x25034–0x2503C`.
- It calls `sub_24D98` at `0x2508A` before entering the recurring loop at `0x2508E).
- `sub_24D98` at `0x24D98` calls `sub_246EC` at `0x24D9A).
- `sub_246EC` at `0x246EC` calls `sub_259C4` via the literal pointer at `0x246FC).
- `sub_259C4` sets R5=`FFFFED00` and writes word `0x798F` at `FFFFED14) (PC `0x259F0`). IPRK occupies bits 11–8, so `0x798F` configures SCI1 priority 9.
- Only after this call returns does `INT_TRAPA62` reach its recurring loop at `0x2508E`; that loop waits for its event/status condition and calls `sub_20DCE` at `0x250A8`.
- After `sub_24D98` returns, `0x25092–0x25094` applies R14=`0x3C8F` to SR. The resulting IMASK field (SR bits 7–4) is `0x8`.

The direct call chain is bounded in the pinned listing: `sub_259C4` has the direct call at `0x246FC`; `sub_246EC` is called at `0x24D9A`; `sub_24D98` is called at `0x2508A). No ordinary direct call from the Path-B parser itself to `sub_259C4` is required to explain the priority installation.

## 4. Consequence for the FFFF82E0.bit6 consumer

The previous timing report established:
- SCI1 ERI1 and RXI1 vectors share `INT_SCI1_RXI1` at `0x2B82C`.
- That ISR calls `sub_2B88A) at `0x2B83E` before parser checks.
- The qualified `sub_2B88A` path sets E0.bit6 at `0x2B8B8` when SSR1.FER is set and PCDR_W.bit1 is clear.
- The main ATU callback group calls `loc_2B380` at slot 41; that wrapper sets IMASK 7 before calling `sub_2BEAC` at `0x2B39E`.
- Progression-zero arms state 1 only on a later PCDR_W.bit1=SET sample; progression 1 consumes E0.bit6 and clears it at `0x2BEEA`.

The corrected boot-priority result now closes the startup prerequisite for the main ATU path: the selected pinned reset route installs SCI1 priority 9 before the recurring scheduler loop. Priority 9 exceeds the main wrapper's IMASK 7 and the loop's IMASK 8. Once the SCI1 receiver/interrupt request is enabled by the relevant state setup, SCI1 can pre-empt the principal `sub_2BEAC` consumer. There is no need to wait for the later Path-B State-5 `0x80/0x08` branch to install priority 15 before SCI1 is eligible.

The separate `sub_31070` call still runs its particular `sub_2BEAC` invocation under IMASK 15 and cannot be pre-empted by SCI1 during that call. That limitation is unchanged.

## 5. VBR context inventory and TRAPA #0x3F

The main-vector and alternate-vector outcomes must be distinguished by the **current** VBR, not merely by the site of a TRAPA instruction.

| VBR write / restore | Target | Interpretation |
|---|---|---|
| `Poweron_Reset@0x26BA` | `0x20004` | Selected on pinned f501 boot predicate; enters alt TRAPA62 vector |
| `alt_Poweron_Reset@0x21AAE` | `0x20004` | Reinstalls alternate table before JMP to `INT_TRAPA62` |
| fallback `Poweron_Reset@0x26C4` | `0` | Used only when preceding boot predicate branches to `loc_26BE`; not selected by pinned f501 constants |
| `sub_91C@0x982` / restore `0x9C8` | `FFFF8500` / saved VBR | Temporary custom vector context, restored before exit |
| `sub_91C@0xC4A` / restore `0xC8C` | `FFFF8500` / saved VBR | Second temporary custom vector context, restored before exit |
| `0x4B78` / `0x4C3E` | R10 / saved R11 | Temporary VBR context, saved and restored |
| `loc_154E@0x157C` | `FFFF8504` | Conditional registered-service `0x71` custom TRAPA#0x3E vector; runtime handler content is separate/unobserved |
| `sub_B86C0@0xB8764` | `0` | Explicit switch to main VBR for TRAPA#0x3E; accompanying IPR write is IPRL, not IPRK |
| `loc_ABA04` | no write | Reads VBR and compares it with `0x13B4C`; this is a context check only |

Under VBR=`0x20004`, the vector at `0x20100` (User TRAPA 63, immediate `0x3F`) points to `alt_Poweron_Reset`. That handler sets VBR to `0x20004` again and jumps to `INT_TRAPA62`, which reruns its setup including the IPRK priority configuration.

Under VBR=0, the SH7058 instruction-exception vector formula is `VBR + (vector number × 4)`. Therefore TRAPA#3E reads vector slot `0x000000F8`, which contains `loc_26F8`; TRAPA#3F reads `0x000000FC`, which contains `Poweron_Reset` at `0x264C`. `loc_26F8` calls `sub_2AA4` at `0x270A` and performs the fallback reset/setup sequence; `Poweron_Reset` re-evaluates the pinned boot predicate, which selects VBR `0x20004` and TRAPA#3E into `INT_TRAPA62`. The earlier V2 assignments of VBR-zero TRAPA#3E/#3F to `0x4304`/`0x4250` were incorrect and are withdrawn. Those addresses are not the main-table targets for these trap immediates. This vector formula is confirmed by SH7058 Hardware Manual Rev.3 Table 6.4.

The six literal TRAPA#3F callsites remain context-sensitive: `0x24B94`, `0x24C48`, `0x2A17C`, `0x2C946`, `0x9A964`, and `0xACF72`. In particular, the Path-B poller call at `0x2C946` runs with the current VBR context; if VBR is still `0x20004`, it enters `alt_Poweron_Reset` and restarts the alternate scheduler; if a later code path has switched VBR to 0 or a custom RAM table, the vector target differs. Do not globally assign one vector target to all six callsites without the runtime VBR state.

## 6. Corrected startup-to-priority conclusion

**Resolved statically for the pinned f501 image:** the initial reset predicate passes its two ROM-address gates, the tail signature matches, VBR is set to `0x20004`, TRAPA#0x3E enters `INT_TRAPA62`, and the scheduler setup calls `sub_259C4` to set SCI1 IPRK priority 9 before recurring callbacks begin.

This supersedes the lifecycle V1 statement that priority 9 is installed only through a separate TRAPA/alternate-reset context and does not follow from the ordinary pinned reset flow. The branch at `0x26BE` and `sub_2AA4` zero-priority fallback are not selected by the pinned constants.

**Still unobserved:** actual SCI1 SCR1 enable time relative to the first ATU callbacks; actual FER flag events and PCDR_W.bit1 samples; actual VBR switches caused by event-driven custom callbacks or registered service; actual E0.bit6 set/consume; and any successful Path-B packet or flash handoff. Static boot branch and priority-write reachability do not prove a live vehicle event.

**Next useful discriminator:** overlay the first callback-group run with the state-0/state-1 SCI1 setup and determine whether the shared SCI1 handler is eligible immediately after its RIE/RE setup, while preserving the distinction between VBR=0, VBR=0x20004 and custom RAM vector contexts.

No ROM, calibration, A2L, XML/XDF, LST, workbook, scanner/tooling, live ECU or hardware changes.


## 7. Selected-path RAM initialization — corrected

The fallback initializer `sub_275C` is not called by the selected pinned f501 boot branch. However, the selected alternate scheduler has its own earlier Path-B state initializer: `sub_24C70`, called from `INT_TRAPA62` at `0x25062`.

- The boot guards take `loc_26B8`: VBR=`0x20004), then TRAPA #0x3E to `INT_TRAPA62`.
- `INT_TRAPA62` calls `sub_24DA2` at `0x2505E), then `sub_24C70` at `0x25062), before `sub_24EA8), `sub_24E42), `sub_24F42), the `sub_24D98` priority-setup call, and the recurring scheduler loop at `0x2508E).
- In `sub_24C70`, GBR is set to `off_13AE8`; the range descriptor contains start `FFFF8000` and end comparison `FFFF8471`. The loop at `0x24D38–0x24D40` writes zero longwords in four-byte increments while the pointer is below that end.
- The last aligned store begins at `FFFF8470`; the cleared byte span is therefore `[FFFF8000, FFFF8474)`.

This clears the relevant Path-B startup state on the selected f501 route: `FFFF8212`, `FFFF821C..FFFF821F`, `FFFF8220..FFFF8223`, `FFFF8224..FFFF8227`, `FFFF82E0..FFFF82E3`, and `FFFF82E5). In particular, E0.bit6, the E3 parser bits, both U32 protocol/progression words, and the counter begin at zero after this loop.

The earlier `sub_275C` fill description remains correct for its fallback callers, but it is no longer the only known initializer for these fields and must not be used as the explanation for the selected boot. The selected route's Path-B initialization is provided by `sub_24C70`.

See [selected alternate-scheduler RAM initialization audit V1](EL19A_PATH_B_ALT_SCHEDULER_RAM_INITIALIZATION_AUDIT_V1_2027-01-01.md) for the exact loop, additional ranges, callback boundary and bounded writer cross-check.

**Supersession:** this section withdraws the earlier Section 7 statement that the selected f501 path's Path-B RAM initialization remained open. Runtime events and later writers remain separate questions.



## 8. 2027-01-01 — Main VBR-zero TRAPA vector correction

This section corrects the VBR-zero TRAPA target paragraph in Section 5 above; it is written here as an explicit erratum for downstream work-order references.

Renesas SH7058 Hardware Manual Rev.3 Table 6.4 defines instruction-exception vector addresses as `VBR + (vector number × 4)`. The TRAPA immediate is the vector number. In the pinned LST's main vector table:
- `0x000000F8) (VBR 0 + 0x3E×4) contains `0x000026F8`, `loc_26F8`.
- `0x000000FC) (VBR 0 + 0x3F×4) contains `0x0000264C`, `Poweron_Reset`.

The LST bytes at vector-table line `off_60` place `loc_26F8` at offset `0x98` from `0x60` (= `0xF8`) and `Poweron_Reset` at `0xFC). `loc_26F8` calls `sub_2AA4` at `0x270A), so the fallback `sub_275C` zero-fill can be invoked through VBR-zero TRAPA#3E. A VBR-zero TRAPA#3F re-enters `Poweron_Reset`; with the pinned ROM guards/signature it selects VBR=`0x20004` and transfers to `INT_TRAPA62` through TRAPA#3E.

Under VBR=`0x20004`, the same calculations resolve to `0x200FC` → `INT_TRAPA62` for #3E and `0x20100` → `alt_Poweron_Reset` for #3F. Under custom RAM VBR values, the vector targets are correspondingly table-dependent.

**Withdrawn statement:** main VBR-zero TRAPA#3E/#3F targets are not `0x4304`/`0x4250`. Do not use that mapping in any callsite analysis. It does not change the selected pinned boot result (VBR=`0x20004), IPRK9 installation, or the still-open question of which initialization calls execute before first Path-B use.

Manual reference: Renesas SH7058 Hardware Manual Rev.3, Table 6.4, [official manual](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual).
