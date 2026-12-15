# UNM_077 — five mode targets plus asymmetric ramp steps in sub_BF34C

Date: 2026-12-05
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90043.

## Exact seven-word vector

UNM_077 spans 0x09392–0x0939F, seven UWORD_BE values. Target ROM readback confirms:
- 0x9392 = 0x64AB
- 0x9394 = 0x64AB
- 0x9396 = 0x64AB
- 0x9398 = 0x64AB
- 0x939A = 0x64AB
- 0x939C = 0x014A
- 0x939E = 0x0062

The donor vector is 0x20BE, 0x3BF8, 0x5DAD, 0x8665, 0x8665, 0x014A, 0x00A4. Thus EL19A collapses five mode-dependent target values to one common target (0x64AB); the rise step remains 0x014A and the fall step changes from 0x00A4 to 0x0062.

## Actual readers and selector

sub_BF34C is called by loc_BF104 at 0xBF10A, after sub_830FE. The table pointer literals at 0xBF550–0xBF560 and 0xBF568/0xBF56C are not the read PCs.

Actual data reads:
- 0xBF3C8 reads U16[0x9392]
- 0xBF3D2 reads U16[0x9394]
- 0xBF3DC reads U16[0x9396]
- 0xBF3E6 reads U16[0x9398]
- 0xBF3F0 and fallback 0xBF44E read U16[0x939A]
- 0xBF40C reads U16[0x939C]
- 0xBF428 reads U16[0x939E]

The first five values are selected by a mode/index derived from U8[0x84C9], or the maximum of U8[0x84C9] and U8[0x84CA] when U8[0x8CBF].bit3 is set. The path is gated by U8[0x8CBE].bit0/bit1 and other status bits at 0x8CBF, 0x8CD3 and 0x87C8. The table is not an axis.

## Ramp behavior and RAM sinks

The current ramped value is U16[FFFF2150+0x5A8] = U16[FFFF26F8]. The selected one of the first five values is its target:
- If current is below target, the helper adds U16[0x939C] (0x014A), clamps at the target and stores at FFFF26F8 at 0xBF41C.
- If current is above target, it subtracts U16[0x939E] (0x0062), clamps at the target and stores at FFFF26F8 at 0xBF438.

A fallback branch can derive a value through sub_21AC0 and store it at the same FFFF26F8 location. The function then scales the current FFFF26F8 value using U16[FFFF2150+0x926] = U16[FFFF2A76], clamps the result, and writes the output at FFFF3492 at 0xBF58A.

The repeated target value means the selected mode no longer changes the target in EL19A, although the selector and status gates remain active. Physical units and the invocation cadence are not established.

## Disposition

Established: seven-word geometry and values, all actual read PCs, mode selector source, asymmetric ramp steps, current-value sink FFFF26F8 and final output FFFF3492. Keep as a raw mode-target/ramp vector; no physical label and no XML change.
