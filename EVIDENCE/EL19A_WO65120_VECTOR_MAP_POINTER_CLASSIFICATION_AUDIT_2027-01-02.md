# EL19A WO65120 ISR-map pointer-classification audit

**Date:** 2027-01-02  
**Work order:** WO90394 additive evidence reconciliation  
**Target:** VERSA f501.bin / FID `8CMCKRN5` / SH7058–SH705822N  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** `BOUNDED_SOURCE_CLASSIFICATION_CORRECTION`; no ROM, calibration, generator, tooling, ECU or hardware changes.

## Finding: the generated “ISR vector map” is a code-pointer candidate scan

The committed generator `EVIDENCE/WO65120_call_graph_generator.py` labels its section “ISR vector map” but its actual selection rule is broader than verified CPU-vector ownership:

- Lines 237–240 accept any 4-byte data declaration whose listing PC falls in `[0x20000,0x21A64)`.
- Lines 244–249 require a `.data.l` label that exists as a code-kind label and whose numeric value exactly matches that code address.
- Lines 251–256 then emit the row using the literal note `vector entry -> ISR`.

That logic establishes a static ROM longword-to-code-label correspondence inside the scanned range. It does not check an actual VBR vector-slot number, a documented CPU vector-table boundary, interrupt source identity, or runtime vector selection. Consequently, the 342-row `WO65120_isr_dispatch_map.tsv` population must be treated as **static code-pointer candidates** until each address is independently established as a CPU vector slot. The generated “vector” wording overstates the evidence.

Source identity: generator blob `4ac92933268c843a0c4b84701463568d3542bc3f`; output map blob `c98819a2bdf434224706affa479493c723d83b0d`.

## Two exact rows reclassified by independent callback-table evidence

### `0x217F4 → 0x00036814 → loc_36814`

- `0x21760` is the independently confirmed 62-entry ATU31 callback table dispatched by `sub_209A6` from `INT_ATU31_IMI3A`, under `FFFF8641` status gates.
- `0x217F4 - 0x21760 = 0x94 = 37×4`: zero-based slot 37 / one-based entry 38.
- The exact pointer value is `0x00036814`; `loc_36814` is the locally boundary-adjudicated entry `[0x36814,0x369A6)`.
- Therefore row `I243` is not evidence of a separate CPU-vector execution path. It is a callback-table pointer also captured by the broad scan. Its callback ownership is separately represented by graph edges `ABT1–ABT3`.

### `0x2187C → 0x000836EC → loc_836EC`

- `0x2187C` is the base of the independently confirmed 122-entry `sub_20DCE` callback table, entered from `INT_TRAPA62`.
- The pointer word at the base is table slot 0 / entry 1 and contains `0x000836EC`, targeting `loc_836EC`.
- The callback population register `EVIDENCE/WO90265_CALLBACK_122_POPULATION_V1.tsv` records index 0, address `0x2187C`, target `0x836EC`; the Channel-7 trace establishes the 122-entry table and its scheduler.
- Therefore row `I277` is likewise not evidence of a separate CPU-vector execution path. It is the first callback-table pointer also captured by the broad scan.

## Atlas classification update

- Preserve the original WO65120 TSV and generator unchanged as historical, reproducible outputs. Do not regenerate or rewrite those files under this WO.
- Retain the legacy row IDs `I243` and `I277` as provenance observations, but change their graph relationship type from `VECTOR_TO_ISR_HANDLER` to `LEGACY_STATIC_CODE_POINTER_MAP_OBSERVATION` and evidence status to `RECLASSIFIED_CALLBACK_TABLE_POINTER`.
- Retain their node IDs for traceability, but type the nodes as `STATIC_CODE_POINTER_CANDIDATE`, not `VECTOR_TABLE_ENTRY`. Their notes identify the generator's scan heuristic and the superseding table evidence.
- Add a typed pointer node for `0x2187C` and two callback-table relationships: table contains base entry word; word targets `LBL_loc_836EC`.
- The two table-owner reports close only these exact rows. The remaining WO65120 rows are not blanket-reclassified; each still needs actual vector-slot or independent callback-table evidence before a stronger label is assigned.

## Confidence and limits

**High confidence:** both addresses are genuine entries in two independently proven callback tables, with exact big-endian pointer values and exact table indexes. The generic vector label is invalid for these two rows as an exclusive execution classification.

**Not established here:** the complete CPU vector table boundary or the true disposition of every remaining one of the 342 generated code-pointer rows. No inference is made that every scanned pointer is a callback, nor that every other row is a genuine CPU vector.

