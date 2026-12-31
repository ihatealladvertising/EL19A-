# EL19A User Program Mode Entry and Flash Micro-ROM Staging Trace

**Disposition:** BOUNDED COMPLETE — no statically evidenced f501 application path to the flash primitive or micro-ROM staging source was found. **RECORD_ONLY.**

**Work order:** [WO90382](../CONTROL/WO90382.md)  
**Target:** VERSA `f501.bin`, FID `8CMCKRN5`, SH705822N, 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Scope:** Static/read-only analysis; no ECU communication, security access, reset, erase, write, or programming action.

## Result

The target contains a genuine SH7058 User Program Mode flash routine starting at ROM `0x4B34`. It configures the flash controller and calls RAM-resident micro-ROM entry points at `FFFF1820` and `FFFF1810`.

The available target-side evidence does **not** identify an external caller, command/session route, or application-side source that stages the required micro-ROM bytes into `FFFF1800..FFFF1848`.

The only SCI receive path found in the relevant low-address call chain accumulates incoming bytes in `FFFF7000`, then proceeds through digest/state processing at `sub_54EA`. That chain does not statically reach `0x4B34` or supply the flash workspace. Further, for the pinned ROM's resolved reset inputs, `sub_3A0` is on the Path-A fall-through after TRAPA; the target's reset calculation selects Path B instead (WO90278). This SCI chain is therefore not evidence of an active normal-startup programming session on this image.

**Conclusion:** the flash primitive is present, but its invoker and the provider of its RAM micro-ROM remain outside the statically evidenced application path. This is a bounded negative, not proof that an external loader, alternate execution environment, or runtime-supplied pointer cannot invoke it.

## 1. Flash primitive (reused from WO65505)

- `0x4B34` is the routine entry; `0x4B40` is an instruction within the routine.
- `FFFFE800` is the SH7058 flash control/status register (`FCCS`). `FTDAR=H'03` maps the micro-ROM destination to `FFFF1800`.
- The routine sets up flash mode, masks interrupts, sets `VBR=0`, and operates the handshake byte at `FFFF1800`.
- At `0x4BB0` it calls `FFFF1820` (Init) with `r4=0x0FA0` and `r5=0`; at `0x4C74` it calls `FFFF1810` (Erase/Program).
- The literal pool includes `0x4D4C = FFFF1800`, `0x4D54 = FFFF1820`, and `0x4D64 = FFFF1810`.

These primitive/register facts are already documented in [WO65505](../CONTROL/WO65505.md). This report does not reinterpret the runtime fields that share the RAM region.

## 2. Entry reachability

No statically visible external caller to `0x4B34`/`0x4B40` was found in the checked references:

- Direct `BSR`, `BRA`, and conditional-branch target scans over executable regions `[0x00000,0x08000)` and `[0x20000,0xC2CC8)` found only branches internal to the `0x4B34..0x4D3C` routine.
- PC-relative literal-load checks found no external load of `0x4B34` or `0x4B40`.
- The aligned/even 32-bit ROM pointer scan found no plausible absolute pointer to either address.
- The Stage-16 function-call summary has no direct caller node for either address. The reviewed reset/SCI chain ends at `sub_54EA` and its helper descendants, not the flash routine.

Dynamic-transfer caveats remain. [WO65031](../CONTROL/WO65031.md) records stack-sourced call targets at `0x20C7E`, `0x20CA4`, and `0x20CB0`, and runtime-record callback fields at `0x2C8C6` and `0x31196`; their runtime values are unresolved. The `0x4CFC` forwarded-register call is **inside** the flash routine, not an entry caller. These cases prevent an absolute claim that no possible execution could ever reach `0x4B34`.

## 3. SCI receive path and handoff

The embedded disassembly shows this conditional chain:

```
Poweron_Reset (0x264C)
  Path-A fall-through at 0x26BE
    -> sub_3A0 (0x03A0)
       -> sub_45DC (0x45DC)
          -> sci_receive_message_assembler (0x46D6)
       -> RIPEMD-160 digest calculation and digest-byte comparison
       -> sub_54EA (0x54EA)
```

- `Poweron_Reset` calls `sub_3A0` at `0x26C8..0x26CA` only on the fall-through branch after the TRAPA decision. WO90278 derives reset-state byte `0xFE` from `ROM[0x8080]=0xEE` and `ROM[0x8000]=0xFF`; with the reset signature, this selects Path B through TRAPA #`0x3E`. Path B does not execute the Path-A `sub_3A0` chain.
- `sub_3A0` repeatedly calls `sub_45DC` at `0x3CC`. Depending on SCI status/state, `sub_45DC` calls the receive assembler at `0x465E` or `0x466C`.
- `sci_receive_message_assembler` writes the received SCI byte to `FFFF7000 + index` at `0x4706`; parser counters/state are maintained around `FFFF7104` and `FFFF7224`. `receive_header_length_update` at `0x47D4` updates the expected frame length from the header.
- `sub_3A0` performs a RIPEMD-160 digest calculation and compares 20 digest bytes before calling `sub_54EA` at `0x462`.
- `sub_54EA` is gated by `U8[FFFF83D6] == 0x10`. It calls `sub_4FF4` and `sub_50F4`; on its successful result path it then calls `sub_51FE`, `sub_5240`, and `sub_52E2`. The call summary further records `sub_5240 -> sub_5782 -> sub_5604` and helper descendants. No edge in this recorded chain reaches `0x4B34`/`0x4B40`.

This is a receive-and-post-receive processing path, not a proven flash-command dispatcher. No target command byte, session selector, authorization gate, or request format for User Program Mode was identified.

## 4. Micro-ROM staging boundary

WO65505's RAM-overlay audit remains controlling:

- `movca.l` is absent from the ROM.
- No block-copy/fill routine was found targeting `FFFF1800..FFFF1848`.
- The code-entry cells `FFFF1820`, `FFFF1830`, `FFFF1838`, and `FFFF1840` have no ordinary runtime stores in the audited forms.
- The flash routine's own write at `0x4B60` sets `U8[FFFF1800]=0xFF` for the flash-mode handshake; it is not a micro-ROM transfer.
- The SCI parser's receive destination is `FFFF7000`, not `FFFF1800`. No source/destination/length transfer from this receive buffer into the flash workspace was found in the reviewed chain.

The bytes that execute at `FFFF1820` and `FFFF1810` are therefore not shown being staged by the inspected application path. Their source/provider remains unresolved and may be outside this ROM image.

## 5. Host protocol comparison withheld

The archived UpRev EM43A material describes host operations using numeric services such as `0x34`, `0x24`, and `0x11`. No corresponding f501 target-side request or handler was established here. Those numbers are not mapped onto EL19A, and no programming request should be inferred from them.

## Sources and provenance

- Target identity: `VERSA f501.bin`, SHA-256 above; MD5 `46991697c502052752a2cabcb84c9e27`.
- [WO65505](../CONTROL/WO65505.md), blob `5c60a389e1ae7974cfaa36540e44ceaebd26744c`: flash primitive, RAM overlay, register sequence, and bounded no-staging result.
- [WO65031](../CONTROL/WO65031.md), blob `24fabe89665fd51d39b1465727df025df762ac74`: indirect-transfer census and unresolved runtime-pointer caveats.
- [WO90278](../CONTROL/WO90278.md), blob `e0f61867448cbe525b4f78aae45ee551011bd230`: reset Path-A/Path-B analysis and Path-B selection from the pinned ROM inputs.
- `EVIDENCE/WO65120_function_call_summary.tsv`, blob `1bd318b15fa540ed5b629723c7f4618517db302f`: Stage-16 function-call summary.
- Disassembly retrieval: `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`, blob `d07ae7727a23b6781cfcae7babcbd448f8429d20`. Its sole embedded member is named `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`. The archive wrapper is Stage-14-named; the embedded listing SHA-256 was **not independently recomputed in this pass**. WO90382 records the canonical Stage-16 listing hash as `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; this report does not claim the extracted member was byte-for-byte verified against that pin.

## Closeout

**Acceptance:** bounded negative established. No source-pinned caller/session gate or micro-ROM provider exists in the statically evidenced application chain. Runtime/stack/callback-supplied invocation and external loader/micro-ROM provisioning remain unresolved.

**Disposition:** `RECORD_ONLY`. No calibration semantics changed, so no FND/REC entry is warranted. No ROM, LST, A2L, XML/XDF, calibration values, tools, scanners, or workbooks were modified.


## 2026-12-31 post-close scope refinement — Path-B generic copy candidate

WO90391 has since established a separate Path-B SCI1 state-5 command-`0x34` handler (`sub_2C574`) that reads a packet-supplied big-endian destination pointer from `FFFF8005..FFFF8008`, a count from `FFFF8009`, and payload from `FFFF800A`, then performs byte stores and readback verification. The local helper has no destination-region check and can conditionally target RAM staging addresses if an accepted packet supplies them. This is a generic RAM-copy/staging candidate, not proof of an accepted transaction, valid micro-ROM contents, handler installation, or flash programming. The original bounded negative remains valid for the low-address direct application caller and direct `0x4B34` invocation search; do not interpret it as absence of all generic Path-B copy code. See `EVIDENCE/EL19A_WO90382_PATH_B_GENERIC_COPY_ADDENDUM_V1_2026-12-31.md` and WO90391 V2.
