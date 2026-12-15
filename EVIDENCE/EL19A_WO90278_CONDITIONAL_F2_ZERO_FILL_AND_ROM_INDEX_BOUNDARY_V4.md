# EL19A WO90278 — conditional F2 zero-fill and ROM-index boundary (V4)

**Status:** ADDITIVE RECORD_ONLY continuation; WO90278 remains **IN_PROGRESS**.
**Target:** VERSA f501.bin · 1 MiB · SH705822N · FID 8CMCKRN5
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
**Target ROM Git blob:** 3c0b1a261a13801ecd703ba05f8f4e88d8bb4267
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
**Execution:** RECORD_ONLY. Target ROM and LST were read-only. No A2L, calibration XML, workbook, Findings record, or tool source changed.

## 1. Purpose and supersession boundary

This V4 increment supplements, but does not supersede, EL19A_WO90278_SELECTOR_ZERO_GATE_AND_STARTUP_ORDER_V3.md.

V3 remains controlling for:
- the status-0x0A path into sub_43B6C versus the separately gated status-0x0B selector-writer path;
- the sub_436F6 selector-zero early exit and the four observed DAD6 rows at selectors 1–4;
- the 0x0DAB6 HOLD_STRUCTURAL_CONFLICT_BANK0 disposition; and
- the fact that reset RAM fill does not prove first-event values because ATU0 is started and unmasked earlier.

V4 narrows one conditional clearing path and confirms the unchecked byte-index behavior of the status-0x0B writer. It does not resolve the first-use value of FFFF1146, event order, or the upper selector bound.

## 2. Conditional RAM-clear path in sub_2C634

The command dispatch is explicit:
- sub_2C220 tests U8[FFFF8003] == 0x80 at 0x2C220–0x2C22C and branches to loc_2C27A.
- loc_2C27A reads U8[FFFF8004]; comparison with 0x08 at 0x2C296 branches to loc_2C634 at 0x2C29A.

At sub_2C634:
- 0x2C63E–0x2C642 loads and tests U8[FFFF860D] with mask 0x20.
- 0x2C644 is bt loc_2C652. SH-2 tst sets T when the masked result is zero, so this branch is taken when FFFF860D.bit5 is **clear**.
- With bit 5 set, execution instead calls sub_2C6DA with r4=0x80 and returns through loc_2C6D0; it does not execute the bulk clear.

The bit-5-clear branch performs two zero-fill loops:
1. 0x2C684–0x2C698: start FFFF8478, end-exclusive FFFFB614, writing U32 zero at four-byte intervals. This range includes FFFF85C4.
2. 0x2C69A–0x2C6B2: start FFFF1000, end-exclusive FFFF3B86, writing U32 zero at four-byte intervals. This range includes FFFF1146.

The endpoint values are loaded from target ROM constants:
- ROM[0x13B00..0x13B03] = FF FF 84 78 → FFFF8478;
- ROM[0x13B1C..0x13B1F] = FF FF B6 14 → FFFFB614;
- ROM[0x13B08..0x13B0B] = FF FF 10 00 → FFFF1000;
- ROM[0x13AFC..0x13AFF] = FF FF 3B 86 → FFFF3B86.

**Disposition:** this is a real path that clears both the selector byte and the F2 staging byte, but it is conditional on command selector 0x80, subcommand 0x08, and bit 5 clear. No evidence in this trace establishes that the command path executes before the first ATU02/ATU12 event. It therefore cannot be promoted to a cold-start or first-event initializer.

## 3. Status-0x0B selector writer: gate and unbounded source index

The ATU02 handler establishes GBR=FFFF1054, so GBR+0xF2 is FFFF1146.

At 0x2689A–0x268CA:
- 0x2689E tests bit 7 of FFFF8684.
- 0x268A0 branches to loc_268E4 when the tested bit is clear.
- Therefore the selector lookup block, including 0x268CA, runs only when FFFF8684.bit7 is set.
- 0x268BC reads U8[FFFF1146]; 0x268C0–0x268C4 zero-extends it and indexes ROM[0x13C23 + index].
- There is no compare or clamp on that index before the byte read.
- 0x268CA is the delay-slot store of the bt/s at 0x268C8, so once this lookup block is reached, the fetched byte is written to FFFF85C4 for both the zero and nonzero lookup-result branches.

The target ROM's first five bytes at 0x13C23 are 00 01 02 03 04, matching the bounded steady-state prefix recorded in V3. The same unchecked 8-bit offset can address beyond that five-byte prefix. Two illustrative raw target reads are:
- index 0x0D: 0x13C23 + 0x0D = 0x13C30, byte 0x08;
- index 0x61: 0x13C23 + 0x61 = 0x13C84, byte 0xFF.

These latter bytes are adjacent ROM contents reached by an out-of-prefix index, not evidence that they are intentional members of a five-entry table. They show that the instruction sequence itself does not normalize an arbitrary staging byte to 0–4. The examples are static address checks only; they do not prove that FFFF1146 actually held either example value at runtime.

## 4. Consequence for the selector and DAD6 bound

The existing sub_436F6 reader has a zero-selector bypass but no upper-selector guard before its selector-relative DAD6 lookup. If a value above four were supplied to the nonzero branch, the address arithmetic would continue:
row_ptr = 0x0DAB6 + 0x20 × selector.

For example, selector 8 would calculate 0x0DBB6; selector 255 would calculate 0x0FA96, still within the 1 MiB ROM image. This is only address arithmetic, not proof that these rows are valid members of a logical calibration bank or that these selector values occur in service.

Accordingly:
- retain V3's known active rows 1–4 and its selector-zero bypass;
- retain 0x0DAB6 on HOLD_STRUCTURAL_CONFLICT_BANK0;
- do not promote a global maximum selector or full DAD6 bank extent;
- do not reinterpret the adjacent ROM bytes as calibrated table entries.

## 5. First-use disposition and next action

V3 establishes that the normal sub_2AA4 → sub_275C fill clears FFFF85C4 but not FFFF1146, and that ATU0 setup/unmask precedes that later fill in the inspected reset path. V4 adds a conditional command route that can clear both, but does not prove that route precedes the first event. The V2 feedback writer at 0x26A9E remains a feedback path, not a demonstrated first-use seed.

**Result:** first-use FFFF1146 remains **UNRESOLVED**; steady-state producer prefixes remain bounded to 0–4; no global selector maximum is established.

**Stop boundary:** no further broad reset/SCI/parser trace is added here. Under the active workpath anti-drift rule, continue into the handshake/loader start-up chain only if a specific calibration-map axis/scaling or Gemini-prioritized subsystem conclusion is directly blocked by that exact chain. WO90278 otherwise retains the unresolved first-event question without claiming a solution.

No physical unit, sensor identity, actuator role, or calibration semantics are assigned. WO90278 remains **IN_PROGRESS / RECORD_ONLY**.
