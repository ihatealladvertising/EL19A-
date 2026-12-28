# EL19A Mode $06 / upstream A/F / DTC reconciliation — 2026-12-28

**Disposition:** ADDITIVE / RECORD_ONLY. This checkpoint reconciles the Mode $06 descriptor results, upstream A/F and heater monitor paths, DTC writer slots, and the per-cylinder TID 0B completion gate. It corrects a snapshot-length inference and records new upstream DTC writer candidates without treating unreviewed call arguments as closed proof.

**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N, big-endian.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Mode $06 architecture and result fields

The Mode $06 descriptor table begins at ROM `0x16750` and contains 43 records with a `0x20`-byte stride, ending at `0x16CAF` inclusive. The response selector `0x46` reaches the descriptor walker and serializer (`loc_BAE96`, `sub_BADE4`, `sub_BACF2`). These are diagnostic definition/formatting structures, not tunable calibration maps.

The established A2–A5 result addresses remain:

| MID | Cylinder association | TID 0C current-cycle UWORD | TID 0B ten-cycle EWMA UWORD |
|---|---:|---:|---:|
| A2 | 1 | `FFFFB464` | `FFFFB46E` |
| A3 | 2 | `FFFFB466` | `FFFFB470` |
| A4 | 3 | `FFFFB468` | `FFFFB472` |
| A5 | 4 | `FFFFB46A` | `FFFFB474` |

The UASID `0x24` interpretation is count units (one count per bit). The cylinder attribution has the separate medium-confidence selector/phase caveat in WO90377; the descriptor addresses and TID roles are not themselves dependent on that physical phase hypothesis.

## 2. Critical copy-length correction: no Mode $06 producer bridge

At `0x2124E–0x21254`, the target constructs a copy of **`0x5C` bytes**, with source `FFFFB4A8` and destination `FFFFB374`. The effective spans are:

- Source: `[FFFFB4A8, FFFFB504)`.
- Destination: `[FFFFB374, FFFFB3D0)`.

This is a byte count, not `0x5C` longwords. It therefore does **not** copy into the A2–A5 result region `FFFFB464–FFFFB474), nor into the larger upstream monitor words at `FFFFB3F4–FFFFB41E). It cannot be used to connect the callback-produced `FFFFB4A8` block to the A2–A5 Mode $06 values.

The separately proven `FFFFB4A8[0]` timing-correction path remains valid: callback 73 (`loc_467CE → sub_43CA0`) writes a selected correction; callback 79 may later overwrite the word through the conditional `sub_BE352 → sub_2391A → sub_23B50` serial-result path; the subsequent 0x5C-byte copy stages it at `FFFFB374`. That staging path is part of the timing calculation and is not a Mode $06 per-cylinder producer.

The corrected fixed-effective-address RAM xref has no resolved direct rows for the eight exact A2–A5 result words. This remains a bounded negative for that xref, not a global absence claim: computed stores, pointers and opaque copy routes would still need separate evidence. No edge from `FFFF3382`, the five `FFFF2D2C`-relative indexed series, or `FFFF2D64/FFFF2D68/FFFF2D6C` to the eight result words is established.

## 3. TID 0B completion is shared and conditionally written

The four A2–A5 TID 0B descriptors use the same completion condition: `FFFFB608 + 0x06`, mask `0x0010`, i.e. **`FFFFB60E.bit4`**. The descriptor formatter can zero the reported result when this gate is clear. This is a result-availability/completion gate, not the calculation of the EWMA data itself.

The bit is cleared on the inspected misfire initialization path, but it is not correct to call it globally dormant:

- `sub_23B50` updates `FFFFB60E.bit4` inversely from bit 0 of the serial response associated with request `0x1FB9`: response bit 0 set clears the flag; response bit 0 clear sets it.
- The recurring path reaches `sub_23B50` only conditionally through callback 79 and its staged-result/gate sequence. It is not a setter in the inspected `0x75E70–0x79B00` misfire block.
- The shared flag update does not prove that `sub_23B50` writes `FFFFB46E/470/472/474`. No target-side TID 0B EWMA formula, cycle history update, rounding, clamping or reset cadence is established.

**Disposition:** TID 0B result producer unresolved; shared completion gate is conditionally updated outside the misfire block. Do not describe the result itself as proven populated or globally dormant.

## 4. Upstream A/F and heater monitor anchors

The current descriptor/producer map gives the following target RAM and constant relationships. They are diagnostic result inputs and bounds; the units of raw values should not be inferred beyond the descriptor's decoded UASID.

| MID/TID | Target value source | Bound sources | Current interpretation |
|---|---|---|---|
| 41/81 | `U16[FFFFB402] × 5` | `U16[0x913C] × 5`; `U16[0x913A] × 5 − 1` | Upstream A/F heater diagnostic family |
| 01/83 | `U16[FFFFB41A] × 5` | `U16[FFFFB41E] × 5`; max sentinel `0xFFFF` | Upstream A/F diagnostic result |
| 01/84 | `U16[FFFFB41A] × 5` | min `0`; `U16[FFFFB41C] × 5 − 1` | Upstream A/F diagnostic result |
| 01/85 | `U16[FFFFB3F8] × 5` | min `0`; `U16[0x95A2] × 5 − 1` | Upstream A/F diagnostic result |
| 01/86 | `U16[FFFFB3FA] × 5` | `U16[0x95A4] × 5`; max sentinel `0xFFFF` | Upstream A/F diagnostic result |
| 01/87 | `U16[FFFFB3F6] × 2` | `U16[0x96E8] × 2`; max sentinel `0xFFFF` | Upstream A/F family; individual test label provisional |
| 01/88 | `U16[FFFFB3F4] × 2` | `U16[0x9590] × 2`; max sentinel `0xFFFF` | Upstream A/F family; individual test label provisional |
| 01/8B | `U16[FFFFB3FC] × 5` | `U16[0x9168] × 5`; max sentinel `0xFFFF` | Upstream A/F family; individual test label provisional |

For `sub_86900`, the target-side P0031/P0032 diagnostic trace is already stronger than a descriptor-only assignment:

- The routine reads `U16[FFFF9864]` and `U16[FFFF9890]` for the selected index zero. `FFFF9890` is the periodic snapshot of `FFFF9946` via `sub_20DCE`; its direct source-side writer is still unresolved.
- ROM bounds `0x913C=78` and `0x913A=956` are used under engine/temperature/status qualification.
- P0031 slot 186 is passed as `r4=0xBA` at `0x86AAE`; P0032 slot 187 is passed as `r4=0xBB` at `0x86AF2`. A shared helper site also has a separate `r4=0xFF` no-fault route.
- Qualified in-range processing stores a monitor sample at `FFFFB536` and sets `FFFFB612.bit4`. These are monitor result/state effects, not proof of a heater PWM or output-driver register.

The raw 430/450 constants at `0x95A2/0x95A4` are read by `sub_86D9C` in different dynamic expressions. Donor scalar names `mLVAFSMN/mLVAFSMX` are contextual only; target physical sensor identity, sample units and equivalence of the two dynamic inputs remain unproven.

## 5. DTC slot reconciliation and corrections

P-code alone is not a unique key in this ROM. The same P-code can occur in multiple records with different group/subcode pairs and different monitor paths.

| Slot | P-code | Group/subcode | Current disposition |
|---:|---|---|---|
| 113 | P0131 | `0x2B/0x07` | Candidate `sub_896EE` trip path; exact argument/branch trace pending |
| 114 | P0132 | `0x2B/0x06` | Candidate `sub_896EE` trip path; exact argument/branch trace pending |
| 117 | P0130 | `0x2B/0x02` | Separate P0130 record; existing indexed readers, no accepted direct writer in current crosswalk |
| 184 | P0133 | `0x3D/0x07` | No direct trip writer identified |
| 185 | P0133 | `0x3D/0x06` | `sub_86D9C@0x88416 → sub_A6E1C` monitor-completion call; no fault-trip call established |
| 186 | P0031 | `0x3D/0x03` | Confirmed `sub_86900@0x86AAE → sub_71F74` |
| 187 | P0032 | `0x3D/0x02` | Confirmed `sub_86900@0x86AF2 → sub_71F74` |
| 188 | P0133 | `0x3E/0x07` | Confirmed `sub_88AB4@0x88B04 → sub_71F74`; completion also at `0x88B9A` |
| 189 | P0133 | `0x3E/0x06` | Confirmed `sub_88AB4@0x88BC0 → sub_71F74`; completion also at `0x88C12` |
| 196 | P0130 | `0x4B/0x02` | Candidate `sub_89EA8` trip path; exact argument/branch trace pending |

### Candidate writer-site corrections awaiting exact branch review

The reported upstream A/F pass identifies candidate argument values:

- `sub_896EE`: reported `r4=0x71` / `0x72` paths corresponding to slots 113/114 (P0131/P0132).
- `sub_89EA8`: reported `r4=0xC4` at `0x8A270`, corresponding to slot 196 (P0130).

The function-call inventory independently lists `sub_896EE` and `sub_89EA8` as calling `sub_71F74`, but the existing DTC crosswalk currently contains no indexed direct writer for slots 113, 114 or 196. Until the exact argument setup, predicates and branch dominance are captured against the pinned listing, retain these as **candidate writer-site corrections** and do not silently rewrite the 198-slot crosswalk.

### Withdrawn attribution at 0x87CDA

The earlier working attribution of `sub_86D9C@0x87CDA` as a P0133/slot-184 trip is withdrawn. The reconciled argument is `r4=0x47` when `r13 != 0` (slot 71, P0120), otherwise `r4=-1` (the no-fault/pass exit). This call is not a P0133 writer.

The four P0133 records must remain separate. Slots 184/185 belong to group `0x3D`; slots 188/189 belong to group `0x3E`. Only slots 188/189 have the presently established direct trip calls in `sub_88AB4`.

## 6. Open boundaries and next bounded work

1. Capture the instruction-level argument setup and controlling predicates for the reported `sub_896EE` calls to slots 113/114 and `sub_89EA8` call to slot 196; then reconcile the DTC writer index without collapsing duplicate P-codes.
2. Trace the source-side writer for `U16[FFFF9946]` and distinguish it from the `FFFF9860` snapshot consumed by `sub_86900`.
3. Find the actual producers of A2–A5 TID 0C result words `FFFFB464/466/468/46A`, following computed/pointer/copy destinations; do not use the unrelated 0x5C-byte `FFFFB4A8 → FFFFB374` copy as that bridge.
4. Trace TID 0B EWMA result producers `FFFFB46E/470/472/474` separately from the shared `FFFFB60E.bit4` completion gate. Prove any weighting formula and update/reset cadence from target instructions.
5. Keep the `FFFF3382` phase/cylinder selector and `FFFF2D2C`-relative intermediate series separate until a real def-use path reaches a Mode $06 result word.

**Change boundary:** evidence and project-state documentation only. No ROM, listing, A2L, XDF, XML, calibration values, axes/scalings, scanner, scripts or work-order lifecycle were changed. WO90377 and WO90274 remain IN_PROGRESS; this checkpoint does not close either work order.
