# EL19A FFFF1CAE / FFFF1CCC producer-source listing recheck V1 — 2026-12-31

## Scope

Additive follow-up to `CONTROL/WO64828.md` and the `FFFF85DF` producer/timing-bound reconciliation. This pass used the Library copy of:

`EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_WO64683_64684_CHECKPOINT_2026-11-11.lst`

Target remains stock `VERSA f501.bin`, FID `8CMCKRN5`. Scope is restricted to the two input words consumed by the established `FFFF85DF` producer:

- `FFFF1CAE` = `FFFF1C78 + 0x36`
- `FFFF1CCC` = `FFFF1C78 + 0x54`

No ROM, calibration, XML/XDF, ECU, or hardware changes were made.

## Listing observations

1. The producer at `0x59B58` loads both fields directly from the `FFFF1C78` GBR object:
   - `0x59B64`: `mov.w @((word_FFFF1CAE - h'FFFF1C78),gbr), r0`
   - `0x59B68`: `mov.w @((word_FFFF1CCC - h'FFFF1C78),gbr), r0`
   This confirms their consumption as UWORD inputs at the already-recorded producer, not their upstream origin.

2. A nearby `FFFF1CA8` object access at `0x5F53C` stores a word at object offset `0x22`, i.e. `FFFF1CCA`. It is two bytes before `FFFF1CCC` and is not a write to the target field. The surrounding routine reads that word back at `0x5F546`; this local path does not establish either target producer.

3. The indexed store at `0x4A9A0` is in `sub_4A912`, which is called from the four-channel loop at `0x4AD16`. The call delay slot passes `r13` as the first argument; the loop initializes `r13=0` and exits when it reaches 4. Inside `sub_4A912`, the index is formed as `r1 = 2 * U8(r4)`. The saved `FFFF1CA8` base is advanced by `0x12`, so the effective word destinations are `FFFF1CBA`, `FFFF1CBC`, `FFFF1CBE`, and `FFFF1CC0`. This is a bounded four-channel sequence and does not reach `FFFF1CAE` or `FFFF1CCC`. The earlier shorthand “four-entry word sequence” is clarified here: the byte stride is two and the four effective addresses are listed explicitly.

4. Other inspected `FFFF1CA8` accesses in the listing include offsets `0x3C`, `0x42`, and `0x54` (for example the `0x6EE2E` neighborhood). These belong to the distinct `FFFF1CA8` object. Do not conflate same-named nearby runtime objects or infer an alias to `FFFF1C78` without a proven pointer assignment.

5. The exact target-field labels in this listing occur as direct reads in the `0x59B58` producer neighborhood. This is a useful negative result for literal-address references, but it does not rule out computed pointers, copied structures, interrupt/DMA ingress, or writes through aliases not resolved by this pass.

## Disposition

- The established `FFFF85DF` producer and downstream timing-bound interpretation remain unchanged.
- The two upstream values remain unresolved. No physical meaning, engineering unit, sensor identity, or calibration label is assigned.
- WO64828's direct GBR-root/constant-offset writer audit remains the controlling bounded negative result. This pass adds local object-base disambiguation; it does not claim a complete global indirect-writer closure.
- Next admissible work remains a targeted audit of computed-pointer aliases, whole/partial structure-copy destinations, and peripheral/interrupt ingress capable of reaching `FFFF1C78+0x36` or `FFFF1C78+0x54`. Avoid reopening already-closed direct GBR-root enumeration or the downstream timing path.

## Source references

- `CONTROL/WO64828.md` — existing direct GBR-root and constant-offset writer audit.
- `CONTROL/WO65062.md` and `CONTROL/WO64847.md` — prior address-rooted producer/consumer evidence and historical wording.
- `EVIDENCE/EL19A_FFFF85DF_PRODUCER_TO_TIMING_BOUND_RECONCILIATION_V1_2026-12-31.md` — established producer arithmetic and downstream timing-bound path.
- Annotated listing named above, inspected at ROM addresses `0x4A912`, `0x4AD00`, `0x59B58`, `0x5F536`, and `0x6EE2E`.
