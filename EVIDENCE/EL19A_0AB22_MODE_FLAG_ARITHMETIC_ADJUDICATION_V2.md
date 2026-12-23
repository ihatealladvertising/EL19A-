# EL19A 0x0AB22 — centred-map arithmetic and neutral-gate adjudication V2

**Date:** 2026-12-23  
**Disposition:** Target-side arithmetic follow-up; supersedes the provisional direct-AFR / varying-fuel-correction hypothesis in V1. No donor scaling or work-order status promoted.  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, big-endian, 1 MiB  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f9d64fd6a  
**Annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## Result

The direct **Target AFR / continuously varying fuel-demand map** interpretation is not supported by EL19A's actual target-side consumer arithmetic.

The 8×8 surface at ROM 0x0AB22 is queried by RPM and load, but its cells are not passed through as AFR targets or as a varying fuel multiplier. They are centred around 0x80, multiplied by an 8-point curve that is constant at 0x80, shifted back to an unsigned byte, then passed through a 129/130 one-count hysteresis. For the actual stock target payload:

- Raw cell 0x80 (128) stays 0x80 and leaves the local state bit clear.
- Every non-neutral raw cell (138..158) becomes 148..188, asserts the local state bit, and is then replaced by 0x80.
- The final staged byte U8[FFFF1302] (alias FFFF1054+0x2AE) is therefore **0x80 for all 64 current cells**.

A downstream consumer, sub_5C2A4, checks whether this staged byte is greater than 0x80 before applying a further FFFF1DD2.bit4 / FFFF1C78+0x24 correction. With the current target payload the staged value is exactly 0x80, so that branch is bypassed.

The best bounded description is therefore:

**[P] RPM × Load Hysteretic Threshold Surface**

It may be an operating-state / eligibility / inhibit surface, but the identity of the flag and its wider purpose are not established. It may also be stale or functionally neutralized in this calibration. Do not label it a target AFR map, O2-feedback map, enrichment multiplier, or injector pulse-width table.

## Target lookup and axes

The pinned listing confirms sub_4E24C calls the 3D helper sub_22C38 at 0x4E2B8 with:

- Table: ROM 0x0AB22, 8×8 UBYTE.
- Y axis: ROM 0x0E24D; query U16[FFFF85B2]; raw breakpoints 40, 48, 64, 80, 88, 96, 112, 120; current x50 display = 2000, 2400, 3200, 4000, 4400, 4800, 5600, 6000 RPM.
- X axis: ROM 0x0E022; the preceding selection supplies either U8[FFFF849A] or 0xFF depending on FFFF1D81.bit5. The existing V23 x0.78125% display is retained as a declared axis presentation; the selected 0xFF branch and the producer/domain of FFFF849A remain separate caveats.

The earlier V23 axis-binding record noted competing structural hypotheses; this report does not upgrade the X query source to an unconditional absolute-load measurement.

## Exact post-lookup arithmetic

The target instruction window is 0x4E2BC–0x4E2DE:

1. The UBYTE map result is copied into R14 and centred: R14 = map_cell - 128.
2. U8[FFFF85A9] is passed as the index/query to sub_22DF8 with base 0x0EBB0.
3. The returned UBYTE is multiplied by the centred map value.
4. sub_223FC executes six arithmetic right shifts (SHAR), i.e. signed product >> 6.
5. The result is offset by 128 and clamped to 0..255.

The pinned target binary at 0x0EBB0 is exactly:

    80 80 80 80 80 80 80 80

This is a constant eight-point UBYTE vector. Because all eight knots are 128, the interpolation helper returns 128 for every query, including any clamped endpoint. Thus, for every current target cell:

    processed = clamp_u8(128 + (((map_cell - 128) * 128) >> 6))
              = clamp_u8(128 + 2 * (map_cell - 128))

No RPM-dependent multiplier variation is introduced by 0x0EBB0 in this ROM.

## Hysteresis and neutralization

The next instruction window (0x4E2F0–0x4E33E) uses:

- Runtime byte: U8[FFFF1D99+0x7F] = U8[FFFF1E18].
- Target ROM threshold byte 0x8D38 = 130.
- Target ROM threshold byte 0x8D3C = 129.
- Their difference is one count.

The branch is a Schmitt-style one-count hysteresis:

- When state bit7 is clear, the comparison input receives the +1 difference and the state is asserted when processed >=129.
- When state bit7 is set, no +1 is added and the state remains asserted while processed >=130; it clears below that.

For the actual target map payload, the processed cell values are:

| RPM row | Processed values, after centring and ×128/64 |
|---:|---|
| 2000 | 128, 128, 128, 128, 128, 128, 128, 170 |
| 2400 | 128, 128, 128, 128, 128, 128, 128, 178 |
| 3200 | 128, 128, 128, 128, 128, 128, 128, 178 |
| 4000 | 128, 128, 128, 128, 148, 178, 178, 178 |
| 4400 | 128, 128, 128, 148, 156, 178, 178, 178 |
| 4800 | 128, 128, 158, 166, 172, 188, 188, 188 |
| 5600 | 128, 166, 174, 188, 188, 188, 188, 188 |
| 6000 | 128, 166, 172, 188, 188, 188, 188, 188 |

So no cell lies in the 129/130 hysteresis band: each cell is either 128 or at least 148.

- For raw 128 cells, the state bit remains clear and the calculated byte written to FFFF1302 is 128.
- For every non-neutral cell, the state bit becomes/remains set; the following branch writes neutral 128 to FFFF1302 instead of the calculated 148..188.

**Consequently, FFFF1302 = 128 across the entire 8×8 target surface.** The map's cell variation is collapsed to the local state bit; it is not exported as a varying numeric setpoint or correction value.

## What is known about the local state bit

The effective byte address is FFFF1E18 (FFFF1D99 + 0x7F). The indexed RAM byte/bit xref contains five direct records for this address:

- sub_4E24C reads it at 0x4E2F2, writes it at 0x4E320, and reads it back at 0x4E322 to select the neutral fallback.
- sub_95D62 reads the same byte at 0x95D84 and writes it at 0x95D9E while setting bit5. In that routine the inspected test is bit5; it preserves the other bits, including bit7.

No other direct bit7 reader is present in the indexed xref. This supports calling bit7 a **local hysteretic state latch** in the currently indexed paths. It does not establish what subsystem the bit represents; indirect/pointer-mediated accesses remain outside the xref's proof boundary.

## Downstream boundary

The staged byte is read later in sub_4E24C at 0x4F4BC and 0x4F5B4. The routine's later logic writes/updates bit4 of U8[FFFF1DD2] at 0x4F602–0x4F60C. The indexed xref shows a later bit4 test in sub_5C2A4 at 0x5C316–0x5C31A. That routine only enters the FFFF1C78+0x24 correction branch when the staged byte exceeds 0x80; it does not enter that branch for the current constant 0x80 value.

Prior bounded records, CONTROL/ARCHIVE/2026-12-13/WO64854.md and WO64855.md, trace the subsequent FFFF1C78+0x24 state through FFFF1054+0x2AD and FFFF1054+0x468, with no named physical throttle endpoint. The present check does not promote that output to AFR, injector duration, or a named actuator.

The earlier V1 statement connecting the numerical 0x0AB22 output to the normal per-channel injector-pulse calculation through FFFF1C9A / sub_5425C is **withdrawn**: the target-side arithmetic above shows that the staged 0x0AB22 byte is 0x80 for every current cell, and this bounded investigation does not prove a varying 0x0AB22 contribution to that normal injection path. Keep the separate target-confirmed 0x0A552 / 0x10FEA TP correction evidence distinct.

## Donor comparison reassessment

The public Nissan-style mMTFA / Target AFR definition discussed in the preceding comparison has a striking structural resemblance: 8×8 UBYTE, load-like x0.78125 axis and RPM x50 axis, with a proposed donor conversion AFR = 1881.6/raw. That remains a donor pattern only.

EL19A's own target-side equation does **not** use that conversion. It centres the raw byte on 128, uses a constant 128 multiplier, passes the result through hysteresis, and neutralizes every non-neutral cell. Therefore the donor shape similarity is not a valid semantic equivalence and AFR = 1881.6/raw must not be placed in the EL19A XML.

The M4R Cmp_n_eal_ti_p_cor and Cmp_n_eal_ti_ofs2 comparisons remain unproven analogues, not target symbols. The earlier XDF/M4R no-match conclusion remains unchanged: no XDF anchor and no ranked M4R symbol for 0x0AB22.

## XML disposition

V23 is updated to:

- Name: **[P] RPM × Load Hysteretic Threshold Surface (0x0AB22)**.
- Keep 8×8 UBYTE, big-endian storage.
- Keep Raw_UBYTE for cells.
- Keep the current RPM and load axis definitions pending any separate X-query-source reassessment.
- Keep category Other//Unknown-Use & Unconfirmed Candidates//3D Surfaces.
- Do not add AFR, lambda, percentage fuel, or donor scale units.

## Confidence ledger

| Finding | Status |
|---|---|
| Target address, geometry and payload | Target binary verified |
| RPM axis address and x50 breakpoints | Target definition/callsite supported |
| X-axis ROM address and conditional query source | Target callsite; physical source caveat retained |
| 0x0EBB0 = eight UBYTE values of 128 | Target binary verified |
| sub_22DF8 factor / sub_223FC shift | Target instruction verified |
| 129/130 hysteresis and state bit7 | Target instruction and ROM operands verified |
| FFFF1302 = 128 for all 64 current cells | Exact static calculation from target bytes and instructions |
| Local state bit wider semantic identity | Unresolved |
| Direct target AFR / varying fuel correction | Contradicted by the observed target staging logic |
| Named closed-loop / O2-feedback role | Not proven |
| Physical actuator / injector endpoint for this table | Not proven |

## Source records

- CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml
- EVIDENCE/EL19A_WO90149_TRACE_V1.md and .tsv
- EVIDENCE/WO65118_ram_byte_bit_xref.tsv (pinned SHA in repository)
- EVIDENCE/WO90228_RESIDUAL_TRACE_V2.md
- EVIDENCE/EL19A_WO90228_MAP_CONSUMER_FOLLOWTHROUGH_V3.md
- EVIDENCE/EL19A_0AB22_FUEL_CONTROL_SYMBOL_ADJUDICATION_V1.md (partially superseded)
- CONTROL/ARCHIVE/2026-12-13/WO64854.md
- CONTROL/ARCHIVE/2026-12-13/WO64855.md

No ROM, LST, A2L, XDF or work-order lifecycle record was modified.
