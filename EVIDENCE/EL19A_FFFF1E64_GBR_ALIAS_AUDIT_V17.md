# EL19A FFFF1E64 literal and GBR-alias writer boundary — V17

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

V17 expands the FFFF1E64 gate audit from direct literal references to the known adjacent GBR bases. This remains a bounded negative, not a complete proof that no computed or bulk writer exists.

## 1. Literal FFFF1E63 base census

The listing contains 45 code references loading literal base FFFF1E63. In the 20 inspected code contexts that access base+1 (FFFF1E64), each operation is a byte read/test. None stores through the literal FFFF1E63 base. The helper references to FFFF1E64 are reads in the shared gate path; no direct literal store is identified.

## 2. Adjacent GBR-base audit

The following routines explicitly set GBR to FFFF1E54:
- sub_28C6E: inspected writes target fields at other offsets; no store to GBR+0x10 (FFFF1E64).
- sub_3BA88: inspected writes include FFFF1E57 and FFFF1E58 plus other non-adjacent fields; no store to GBR+0x10.
- sub_3BFC8: inspected writes include FFFF1E58 and other fields; no store to GBR+0x10.

sub_51E48 sets GBR to FFFF1E58. Its inspected stores target fields such as FFFF1E9B–FFFF1E9D, FFFF1EA0/EA2, FFFF1EB8 and others; no store to GBR+0x0C (FFFF1E64) is present.

The common-looking @(h'10,gbr) write at 0x051B8A is not an alias: its enclosing routine has GBR=FFFF897C, so the destination is FFFF898C, not FFFF1E64.

## 3. Startup and generic copy boundary

The documented sub_275C startup fill ranges do not include FFFF1E64. sub_20DCE's inspected sub_2245C copy calls use destinations in the FFFF84xx/related state regions, not FFFF1E64. The pinned listing has many other sub_2245C callers, so this does not close every generic-copy destination or indirect DMA path.

## 4. Current conclusion

No direct literal-base or inspected adjacent-GBR writer to FFFF1E64 has been found. Its startup value and runtime transitions remain unknown. Do not infer zero, one, or a validity default from uninitialized RAM declarations. The gate could still be modified through a computed pointer, table-driven destination, bulk copy outside inspected startup paths, or another non-literal alias.

## 5. Remaining work

1. Trace all sub_2245C and other bulk-copy callsites with destination arguments that can resolve into the FFFF1Exx block.
2. Trace table-driven and indirect writes into the FFFF1E54–FFFF1E6F structure.
3. Inspect DMA setup and descriptors for a destination overlapping FFFF1E64.
4. Establish the first gate value before the first eligible sub_2088C call.
5. Continue the first-use and IPR lifecycle path mapping from V15/V16.

## 6. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. Keep raw capture values raw. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve six successor-only axis corrections and 0x0ADF2. WO90091 remains independent.