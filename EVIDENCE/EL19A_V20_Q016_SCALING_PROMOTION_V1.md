# V20 Q0.16 Scaling Promotion — Target Arithmetic Evidence

**Status:** bounded integration evidence; no physical unit or surrounding subsystem identity assigned.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 1. Scope and source integrity

This integration starts from the validated V19 tunable XML, not the earlier V16 checkpoint. V19 XML SHA-256: `166e68c12a70e247a2641f30f54dd470e8d406c5dd43282a63222db76e9b1d24`. V20 XML SHA-256 after the two scoped changes: `3e39174829c3ee30788fb501609ec681d8f6a21b29202f9d107c3afd25e8f454`.

The V19 reader-source JSON is copied byte-identically to V20 (SHA-256 `c8b2ab0f80680c88c6cbab8536781bf376ff9217fc1436b442a3b5349a304c82`) because neither lookup contract, query, axis, geometry nor reader address changes in this Z-only increment.

## 2. 0x10286 — blend weight

Target evidence in `CONTROL/WO65278.md`:

- Caller `sub_66DF6` passes `r4=0x10286`, `r5=0x1072C), and `r6=UWORD[FFFF16C2]` to `sub_22F80) at `0x66E60`.
- The helper's returned UWORD is staged as a blend weight `w`.
- The next consumer computes `((A*(0x10000-w))+(B*w))>>16`. Thus the weight and its complement partition a 16-bit unity interval. The root Z conversion is exactly `raw/65536), a dimensionless fraction.
- The curve's physical role and donor symbol assignment remain unresolved. The donor percent lead is not used.

V20 uses the already-established `Coeff_Q16_Unitless` scaling. Axis `0x1072C) and query `U16[FFFF16C2]` are unchanged and remain raw/separate from Z scaling.

## 3. 0x108B4 — IIR coefficient

Target evidence in `EVIDENCE/EL19A_WO90198_TRACE_V1.md`:

- Caller `sub_5B5AC` passes data pointer `0x108B4` and query `U8[FFFF85A9]<<8` to `sub_22E7C`.
- Returned UWORD `a) is used in `y_new=(a*x+(0x10000-a)*y_prev)>>16`. This directly proves the root Z representation as `a/65536), dimensionless.
- The query grid is separate: V19's static RPM axis `U8[FFFF85A9]<<8`, 0..6000 RPM step 400, is retained byte-for-byte.
- The physical unit of the filtered signal and the producer of `FFFF85A9` remain unresolved. No filtered-signal physical label is added.

## 4. V20 integration changes

- Root `0x10286`: raw scaling changed to `Coeff_Q16_Unitless`; renamed/categorized as target-proven Q0.16 blend-weight curve; description documents formula and raw axis separation.
- Root `0x108B4`: raw scaling changed to `Coeff_Q16_Unitless`; renamed/categorized as target-proven Q0.16 IIR coefficient curve; description documents formula and confirms existing RPM query grid unchanged.
- The `Coeff_Q16_Unitless` scale reuses the exact V19 definition already applied to `0x093EC`: `x/65536), inverse `x*65536), units `1`.
- No axis scaling, query source, reader-source entry, storage width, endianness, extent or geometry was changed.

## 5. Batch boundary retained

WO90262's 73-row remainder still reconciles to 41 UBYTE + 32 UWORD. Two rows are target-proven dimensionless Q0.16 roots, one (`0x10954`) has signed-centering metadata only with physical unit unresolved, and eight rows remain `NOT_RECHECKED`. No physical dimensional-unit promotion is made by V20. Every other candidate remains raw under its existing disposition.

## 6. Structural count expectation

356 calibration roots; 365 axes; 721 inline scale elements. Raw-scaled roots fall from 329 to 327, non-raw-scaled roots rise from 27 to 29. Raw axes remain 275; physical axes remain 90; active non-`[CONST]` raw axes remain 158. Exactly two roots updated, 354 retained, 0 axes changed.

At this checkpoint the custom XML/block checks pass. Real-ROM `xml-audit`, exporter regression, work-order registry validation and main-branch readback remain pending. No claim of a validated V20 release is made before those checks pass.
