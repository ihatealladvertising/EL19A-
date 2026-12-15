# EL19A FFFFB2E4 — stateful neighbor-word update trace (V1)

**Disposition:** RECORD_ONLY. Immediate direct update paths are established; serial/pointer-mediated alternative, initialization beyond the observed fallback, and runtime scheduling remain open. No physical meaning or unit assigned.

## Pinned target

- ROM: `VERSA f501.bin`, 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Both local files were re-hashed in this investigation and match the pins.
- Fresh ROM/LST comparison for `[0x65604,0x656FE)`: 250 bytes, zero mismatches.
- Fresh ROM/LST comparison for fallback routine `[0x64B5C,0x64BC8)`: 108 bytes, zero mismatches.

## Direct state-update routine: sub_65604

The routine saves the caller's GBR, loads `0xB2E0` and sets `GBR=FFFFB2E0`. It reads the current state `S=U16[FFFFB2E2]`, zero-extends it, and compares it with `0x0190).

The adjacent word `U16[FFFFB2E4]` is updated only when `S < 0x0190). The branch at `0x6562C` goes directly to `loc_65674` when `S >= 0x0190`, bypassing both neighbor-word update alternatives.

The selector is `U8[FFFFB600]`: the routine loads the base literal `FFFFB5FE` at `0x6562E`, reads offset +2 at `0x65630), and tests bit 4 at `0x65632`.

### Alternative A — selector bit 4 set: +2

- `BT/S loc_65648` at `0x65634` is taken when bit 4 is set; its delay-slot instruction at `0x65636` loads `U16[FFFFB2E4]`.
- The old word is saved locally, incremented by 2 at `0x6563A`, and stored back as a UWORD at `0x6563C`.
- Thus the direct expression is `B2E4' = U16(B2E4 + 2)` (16-bit wrap semantics).
- The companion `U16[FFFFB322]` is read at `0x6563E`; the code computes `B322' = U16(B322 - 2)` at `0x65640–0x65646`, with the final NOT in the BRA delay slot. If the incoming pair obeys `B322 = U16(~B2E4)`, this preserves that complement relation for the +2 branch.

### Alternative B — selector bit 4 clear: +24 with UWORD clamp

- The not-taken path from `0x65634` reaches `0x65648`; `EXTU.W` zero-extends the loaded B2E4 value.
- The routine adds `0x18` at `0x6564C`, compares against `0xFFFF` at `0x65650`, and replaces an overflowing result with `0xFFFF` at `0x65654`.
- The UWORD store at `0x65658` therefore implements `B2E4' = min(0xFFFF, U16(B2E4) + 24)`.
- The companion B322 calculation uses `U16(~B322) + 24`; if the addition fits in UWORD, it stores the low-word complement of that result. If the high-nibble overflow test at `0x65666` fails, the routine instead stores the literal `IVECT1 = 0x0000264C` at `0x65672`. Therefore do **not** claim B322 is always the exact complement of B2E4 after the +24 path: the overflow case is a distinct sentinel.
- Under the outer `S < 0x0190` gate, the B2E4 +24 value itself cannot overflow UWORD. The B322-side overflow test is based on the companion's prior value and is kept separate.

## Other directly observed source path: fallback in sub_64B5C

When either fallback guard is true — `U8[FFFFA1AA].bit7 == 1 OR U8[FFFFB5E9].bit6 == 1` — the fallback reads `U16[ROM 0x9190] = 0x00C8` and writes:

- `U16[FFFFB2E2] = 0x00C8` at `0x64BAA`;
- `U16[FFFFB320] = 0xFF37` at `0x64BAE`;
- `U16[FFFFB2E4] = 0x00C8` at `0x64BB2`;
- `U16[FFFFB322] = 0xFF37` at `0x64BB6`.

The two B2E4/B322 values are initialized as a complement pair in this fallback branch. The guard polarity and ROM constant are reused from the completed WO90044 trace; the routine bytes were freshly rechecked here.

## Known access/use context

- `sub_64BE6` reads `S16[FFFFB2E4]` at `0x64BFA` and uses it in `FFFF9936 = U16((2 × U16[FFFF2CAE]) - S16[FFFFB2E4])`. The signed read is material: no zero-extension is performed before subtraction.
- `sub_64E18` reads B2E4 to construct neighbor bounds; the completed update trace for B2E2 does not itself establish B2E4's producer.
- `sub_65604` has one previously verified static caller in `sub_28C36`: call at `0x297D4` through pointer-table word `0x298B8 = 0x00065604` (WO90046). This is static call evidence only, not a runtime cadence claim.

## Explicit open boundary

- In the alternate branch of `sub_64B5C`, a later `sub_5D2AC` call is passed `R5=FFFFB2E4`, `R4=4`; its indirect payload/store path is not resolved here. WO90047 explicitly excludes tracing that call in its bounded scope, so it remains open.
- No global RAM writer census, arbitrary pointer-alias search, or unique-writer claim was performed.
- Reset/initialization outside the observed fallback, call scheduling, update cadence, and the physical meaning/units of B2E4 remain unresolved.

**Conclusion:** FFFFB2E4 is demonstrably a stateful UWORD neighbor value: `sub_65604` conditionally advances its prior value by 2 or 24 (with UWORD clamp on +24), while `sub_64B5C` has a guarded ROM-constant fallback to `0x00C8`. The serial/pointer-mediated alternative remains unresolved. No XML change.
