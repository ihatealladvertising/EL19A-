# WO90394 — Master Function Atlas calibration/metrology cross-reference integration V1

**Date:** 2027-01-01 (project workday; repository UTC activity crossed midnight)  
**Work order:** WO90394 — OPEN.  
**Disposition:** additive graph integration; RECORD_ONLY.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058–SH705822N / SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 1. Source corpus and pinning

Used Master Xref Pool v1.3.0 Actions artifact **18269867837**, ZIP SHA-256 `b2462f3dcd42f8609ae87105865ddb27486b3397998ec0851b3ab5c8ed52c775`. The artifact manifest reports 5,633 A2L COMPU_METHOD records, 134,410 A2L declarations from seven parsed A2Ls, 5,947 XDF items, 7,267 WinOLS/DAMOS records, 84 RomRaider XML documents, 77,887 xref groups and 263,792 group members. Source inventory: 292 unique contents, 329 aliases, 189 archive containers. The pool's six parse errors are the known incompatible Renault OLS variants.

The target-side inputs were pinned at execution: target metrology register V2 blob `a65c6eb040c1f472b09ddd54bef71f89080058b4`; RAT_FUNC direction audit V2 blob `e2286acddabe7f17b20831d38e07ecbc95681796`; WO90390 runtime-edge ledger blob `50fb02e640bd6f42e1393567ea36db9f1648550d`. The source links in this supplement use source-scoped A2L keys: the SHA-256 is part of each A2L source and COMPU_METHOD node identity, so same-named `COMP_xxxx` methods in different A2Ls never collapse into one node.

## 2. Deliverables

- `EL19A_MASTER_FUNCTION_XREF_METROLOGY_NODES_V1_2027-01-01.tsv` — typed node layer for target ROM objects, metrology rows, A2L source records, source-local symbol/method bindings, RAT_FUNC audit records, runtime paths, code labels and RAM fields.
- `EL19A_MASTER_FUNCTION_XREF_METROLOGY_RELATIONSHIPS_V1_2027-01-01.tsv` — directed machine-joinable graph edges with stable IDs, node types, evidence status, confidence, provenance and caveats.

Validation: **305 nodes; 344 edges; 0 dangling references; 0 duplicate semantic edges.** Runtime import: 45 calibration paths from the WO90390 ledger, 55 label-reference edges, 129 RAM-reference edges. Metrology: 14 target metrology-address nodes and 22 RAT_FUNC V2 audit records linked to source-specific methods.

## 3. RAT_FUNC handling

Each source-local method is linked to its original symbol/method token and V2 direction-audit record. Declared RAT_FUNC direction remains **PHYS → INT**, (INT=f(PHYS)). The parser's analytic inverse is the **INT → PHYS** presentation equation. The V2 parser/direction audit and V3 verification support conversion-direction correctness; they do not establish that a donor unit applies to EL19A.

The graph keeps axis conversions and characteristic Z/value conversions as separate relationships. In particular, target axis agreement does not import donor Z scaling.

## 4. Key target/donor dispositions

| Target | Source-pinned lead | Status |
|---|---|---|
| `0x0EBC8` | V6/Juke/4Y713 `mTKUBAS` FIX_AXIS | Donor -40…100°C grid corroborates target query grid. Donor Z 1/128 is not transferred. |
| `0x0EBD8` | `mLKUBIC/mTKUBIC2`, COMP_0009 | Donor x0.78125% corroborates target 0.78125%/count. Z 1/64 remains raw. |
| `0x0EBE8` | `mLKUBN/mTKUBN2`, COMP_0000 | Donor x25 RPM/count corroborates target-proven query scale. Z 1/64 remains raw. |
| `0x094AC/0x094AE` | `mINTEGLV/mINTEGRV` | 1/s² donor hypothesis only; target application equation/role not closed. |
| `0x09657/0x09659` | `mPROPGLV/mPROPGRV` | 1/s² donor hypothesis only; target reader/application not established. |
| `0x09828` | `mTPSLMT` | Exact payload/reader analogue; target milliseconds/timebase not proven. |
| `0x0906C/0x0906E/0x09070/0x09074` | `mINTMAX/MIN` family | Grouped many-to-many candidate only; no one-to-one mapping imposed. |
| `0x08578/0x08E64` | no transferable output RAT_FUNC | Target-side voltage/timer arithmetic retained; output timer tick and injector pin duration unresolved. |

## 5. Connection to the Master Function Atlas

All 45 WO90390 runtime-ledger rows were materialized as runtime-path nodes and linked to their target ROM-object addresses. Reader/consumer names are carried as code-label references, not pre-labelled confirmed function extents. RAM references preserve whether they came from the query, result or consumer field in the source ledger. This makes a stable bridge for the eventual WO90394 function inventory without repeating WO90390's query/arithmetic investigations.

The generated pool's full 5,633 COMPU_METHOD / 134,410 declaration corpus is not flattened into 139,000 unfiltered graph edges. Only explicit target-metrology crosswalks are linked; the full pool remains intact and searchable. Existing xref groups remain candidate search leads, not target semantics.

## 6. Guardrails and non-claims

No ROM, V23/V24 XML/XDF, calibration data, A2L sources, parser, scanner, tool, ECU state or hardware was changed. Donor addresses remain source-local. The 0x0906C…0x09074 group remains ambiguous. The 0x08578/0x08E64 output duration remains uncalibrated. This supplement does not complete WO90394's full function inventory, call/dispatch reconciliation, physical-region/functional-zone coverage counts or ranked solve queue. WO90394 remains OPEN.
