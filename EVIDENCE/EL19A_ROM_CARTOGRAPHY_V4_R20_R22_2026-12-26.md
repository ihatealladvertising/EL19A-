# EL19A f501 ROM cartography — R20/R21/R22 refinement (V4)

Disposition: RECORD_ONLY / focused data-region refinement, 2026-12-26. Physical region boundaries are unchanged. This pass subdivides selected logical objects in R20, R21 and R22, corrects the R22 broad class, and records target-reader relationships to functional zones. No ROM bytes, disassembly, A2L, XML/XDF, calibration scaling, scanner or tool source changed.

Target: VERSA f501.bin, 1,048,576 bytes, FID 8CMCKRN5, SH7058 / SH705822N. SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a. MD5 46991697c502052752a2cabcb84c9e27.

Listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst. SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Scope and map model

This is an additive refinement of V3. The physical regions R20–R22 retain their current address boundaries. New logical overlays identify individual objects and preserve residual gaps where the schema is not known. A target read is evidence that an object is used; it does not by itself establish physical sensor/actuator meaning or engineering units.

R20 = [0x144B0, 0x150A0), 3,056 bytes.
R21 = [0x150A0, 0x154E0), 1,088 bytes.
R22 = [0x154E0, 0x16678), 4,504 bytes.

## 2. R20 — mixed diagnostic records and operational lookup curves

R20 is not one homogeneous diagnostic directory. It contains a CID-like record family, a separate copied buffer, and multiple lookup objects reached from different application paths.

### 2.1 CID-like header and 144-record bank

- Header: [0x14658, 0x14664), 12 bytes.
- Header bytes: 04 10 04 40 FF FF FF FF FF FF FF FF.
- Record bank: [0x14664, 0x148A4), 576 bytes = 144 × 4-byte rows.
- Each row is UWORD_BE followed by 00 FF. All 144 UWORD values are unique and lie in 0x0000–0x01FF; all 144 trailers are 00 FF.
- The pinned listing has zero literal loads of 0x14664. This is a bounded negative only; computed/indexed access remains possible.
- No CID-to-DTC-SupMask relation, trailer-mask meaning or standardized diagnostic service semantics are established.

This is distinct from the sparse Consult Mode $22 directory in R19.

### 2.2 Adjacent 9-byte copied buffer

[0x148A4, 0x148AD) is a separate 9-byte buffer. sub_319EC loads 0x148A4 and copies nine bytes. It is not a continuation of the 144-row bank. The purpose beyond the bounded copy is unresolved.

### 2.3 Explicit-axis UBYTE lookup at 0x14EE2

- Axis: [0x14EDA, 0x14EE2), 8 bytes.
- Curve: [0x14EE2, 0x14EEA), 8 UBYTE values: 20, 10, 5, 3, 3, 2, 2, 1.
- Caller at 0x55526 invokes sub_22EFC at 0x55546.
- The query is derived from U16[FFFF85B2]; the returned byte is written to FFFF8ACA at 0x55550 and read by the sub_55518 routine family.
- The physical purpose and complete query-axis interpretation remain unresolved. Do not import donor names or units.

### 2.4 Two paired-axis UWORD curves at 0x14FDC and 0x14FFC

Two separate 8-point BE UWORD curves use sub_22F54 from sub_5FA7E.

- Pair A axis [0x14FCC, 0x14FDC), curve [0x14FDC, 0x14FEC).
- Pair B axis [0x14FEC, 0x14FFC), curve [0x14FFC, 0x1500C).
- Both curve payloads are 2, 4, 8, 16, 32, 64, 128, 256.
- Query staging is at FFFF90F2 / FFFF9174; result bytes are written to FFFF90F3 / FFFF9175.
- The results feed separate arithmetic paths in the sub_5FA7E/sub_5FA70 family.

Identical curve payloads do not establish identical semantic roles. The axis/query engineering domains remain unresolved.

### 2.5 TVO-indexed offset contribution at 0x1501C

[0x1501C, 0x1502C) is an 8-point BE UWORD curve on the implicit grid 0, 8192, …, 57344. sub_65B3A calls sub_22E60 at 0x65B58 with query min(0xFFFF, U16[FFFF33E6+0x06] << 7). FFFF33EC is the established TVO-coordinate state in the existing ETC pipeline.

The result is staged at FFFF2150+0x54E and combined with FFFF2150+0x2F2, saturating into FFFF2150+0x64A. This is a target-proven TVO-indexed offset contribution. The M4R injector-efficiency candidate name is quarantined and rejected for EL19A. The physical unit and final mechanical meaning remain unresolved.

## 3. R21 — three-array inspection group and independent tail curves

### 3.1 Sixteen-entry RAM inspection / threshold group

The bases 0x150A0, 0x150E0 and 0x15120 are used by a routine around 0x815B0 to inspect 16 RAM locations and compare pointed-to values against per-entry thresholds. The three bases are spaced by 0x40 bytes. Their grouped envelope is provisionally [0x150A0, 0x15160), 0xC0 bytes.

The 16-entry traversal is supported, but each array's exact field types, whether every slot is a RAM pointer or threshold value, and the complete consumer set have not been reconstructed. Keep MEDIUM structural confidence and do not assign one field schema to all three arrays.

### 3.2 Residual R21 interval

[0x15160, 0x154D0) remains mixed/unclassified. Do not absorb it into the 16-entry group solely by adjacency.

### 3.3 Two independent 8-point UBYTE curves at the R21 tail

- 0x154D0–0x154D8: 8-point UBYTE curve read by sub_22DF8 at 0x98586.
- 0x154D8–0x154E0: separate 8-point UBYTE curve read by sub_22DF8 at 0x98948.
- Both use the implicit grid 0, 32, …, 224.
- Their query construction comes from separate RAM state groups around FFFF987A and FFFF98FC.

Both are reader-backed raw lookup objects. Their downstream consumers and physical domains remain unresolved. Donor knock-family analogues are quarantined; do not call these knock maps.

## 4. R22 — mixed runtime lookup, pointer and service-dispatch structures

The earlier R22 primary class VECTOR is misleading if read as an interrupt-vector table. R22 contains target-read runtime lookup bases, a CAN receive destination pointer field and OBD response-dispatch data. No interrupt-vector table is established in this region.

V4 broad classification: MIXED_STRUCTURED_DATA / DATA. Physical interval remains [0x154E0, 0x16678).

### 4.1 State-gated lookup bases at 0x154E0 and 0x15529

A target path around 0x99D68 reads U8[FFFF2150+0x7B0] = FFFF2900. Under U8[FFFF3514].bit6, the value is tested against 0x48 and 0x62, indexes ROM lookup bases 0x154E0 and 0x15529, and reaches sub_5CD8C around 0x99DA2.

The reader and state gate are established. Exact extents, element type, stride, terminator and the helper's behavior remain unresolved because the trace stopped before entering sub_5CD8C. Treat 0x154E0 and 0x15529 as separate lookup islands with unknown extents. Do not label them knock maps, DTC masks or actuator tables.

### 4.2 CAN1 receive-staging pointer field at 0x163A8

The four-byte ROM field [0x163A8, 0x163AC) contains the BE32 RAM destination FFFF3DBC. sub_B5392 uses it while processing a validated eight-byte CAN1 frame and copies seven payload bytes into that destination, updating FFFF3DB2/FFFF3DAC state.

This is a confirmed pointer field. The containing object beginning around 0x163A4 has not been fully sized. The pointer does not identify the external peer, CAN ID, BCM relationship or immobilizer/security meaning.

### 4.3 OBD response-dispatch neighborhood at 0x16578–0x1659C

The dispatch neighborhood maps response selector 0x46 to loc_BAE96, the OBD Mode $06 result-definition walker. Neighboring selectors 0x43, 0x44 and 0x47 are consistent with adjacent OBD response handlers.

This is a cross-link from R22 to the Mode $06 reader in Z22 and the 43-row descriptor table in R23. It does not make R22 part of the 43-row table. The exact full dispatch-table stride, terminator and end boundary remain unresolved.

## 5. Cross-zone relationships

| ROM object | Functional zone | Target-backed relationship | Remaining boundary |
|---|---|---|---|
| 0x14EE2 | Z11 | Lookup result stored at FFFF8ACA | Physical curve purpose |
| 0x14FDC / 0x14FFC | Z13 | Separate lookup results at FFFF90F3 / FFFF9175 | Query and physical domains |
| 0x1501C | Z14 | TVO-indexed offset contribution into FFFF279A path | Engineering unit |
| 0x154D0 / 0x154D8 | Z17 | Two distinct fixed-grid UBYTE lookups | Downstream effect and physical domain |
| 0x154E0 / 0x15529 | Z17 | FFFF3514.bit6-gated lookup and helper route | Extents, types and helper behavior |
| 0x163A8 | Z21 | CAN1 receive parser copies payload into FFFF3DBC | Peer/message semantics |
| 0x16578 neighborhood | Z22 | Selector 0x46 routes to Mode $06 walker | Complete dispatch-table schema |

The cross-zone relationships show why physical adjacency is not subsystem ownership: R20 contains objects read from Z11, Z13 and Z14; R21 contains a Z17 lookup pair; R22 links Z17 qualification, Z21 CAN receive and Z22 OBD reporting.

## 6. Region disposition

- R20: mixed CID-like records, a copied neighbor buffer and operational lookup curves. MEDIUM confidence for mixed composition; each structure has its own evidence grade.
- R21: a 16-entry inspection group, residual interval and two tail curves. MEDIUM confidence for the grouped structure; the middle interval remains unresolved.
- R22: mixed structured data with state-gated lookup islands, a CAN receive pointer and OBD dispatch neighborhood. MEDIUM confidence for mixed-data classification; individual extents remain partial.

## 7. Preserved distinctions

- R19's sparse Consult Mode $22 CID directory is separate from R20's 144×4 CID-like bank.
- The R20 00 FF trailers are not a DTC SupMask.
- R20 curves remain raw where the target does not establish engineering units.
- 0x1501C is a TVO-indexed offset contribution; no donor injector-efficiency semantics transfer.
- 0x154D0 / 0x154D8 are not labeled knock control.
- 0x154E0 / 0x15529 remain untyped in extent and physical role.
- 0x163A8 proves a CAN receive staging destination, not peer identity or security semantics.
- R22 is not described as an interrupt-vector table.
- No new physical sensor/actuator identity is promoted.

## 8. Evidence reused

- CONTROL/WO65090.md — ROM-verified CID-like header and 144×4 bank.
- CONTROL/WO70095.md and FINDINGS/records/FND-000037.md — bounded no-literal-reader result and separate 9-byte buffer.
- EVIDENCE/EL19A_WO90217_TRACE_V1.md — 0x14EE2 geometry, query and FFFF8ACA store.
- EVIDENCE/EL19A_WO90187_TRACE_V1.md — 0x14FDC / 0x14FFC payloads, axes, callers and result stores.
- CONTROL/WO65110.md, CONTROL/WO65162.md, CONTROL/WO65239.md and INDEX/catalog_179_consumer_summary.tsv — 0x1501C, 0x154D0 and 0x154D8 reader evidence.
- EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md — TVO coordinate lineage.
- EVIDENCE/EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md — R21 16-entry path and R23/R24 distinctions.
- CONTROL/ARCHIVE/2026-12-13/WO65422.md — 0x154E0 / 0x15529 state-gated reader path.
- EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md and CONTROL/WO90380.md — 0x163A8 CAN receive staging relationship.
- EVIDENCE/EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md — selector 0x46 dispatch to Mode $06 walker.

Disposition: RECORD_ONLY. No physical region address boundary, functional-zone boundary, ROM byte, LST, A2L, XDF, XML, calibration scaling, scanner/tool source or existing work-order lifecycle changed.
