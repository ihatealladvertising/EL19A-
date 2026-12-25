# EL19A P030x misfire-classifier trace checkpoint (2026-12-25)

**Status:** additive, read-only DTC evidence checkpoint. No ROM, calibration XML, XDF, or work-order lifecycle changes. This report does not promote any diagnostic threshold into the tuneable calibration population.

**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, big-endian, 1 MiB.

**Working disassembly consulted:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst. Its exact blob hash is not pinned by this checkpoint; the committed INDEX/dtc_198_crosswalk.tsv is used as the independently committed DTC-slot/writer cross-check. Donor reference: upload/4y713/64811000p2_m.a2l (M4R A2L).

## 1. Confirmed P030x descriptor slots

The descriptor resolver uses 12-byte records beginning at ROM 0x12E38. The P-code is in bytes +6 and +7 of each record; this is the same layout used by the independently committed 198-slot crosswalk. The relevant slots are:

| Slot | P-code | Descriptor record | RAM status record |
|---:|---|---:|---:|
| 0x06 | P0304 | 0x12E80 | FFFFA086–FFFFA088 |
| 0x07 | P0303 | 0x12E8C | FFFFA089–FFFFA08B |
| 0x08 | P0302 | 0x12E98 | FFFFA08C–FFFFA08E |
| 0x09 | P0301 | 0x12EA4 | FFFFA08F–FFFFA091 |
| 0x0A | P0300 | 0x12EB0 | FFFFA092–FFFFA094 |

These are record-slot identities, not function names or cylinder numbers inferred from ordinal proximity. The slot-to-P-code mapping is supported by INDEX/dtc_198_crosswalk.tsv.

## 2. Direct status writers: current crosswalk points to sub_70D1A

The existing crosswalk attributes the direct status-byte writer sites for all five P030x slots to sub_70D1A. Its per-slot census is:

| Slot / code | Total writer sites | Direct writer sites | Helper writer calls |
|---|---:|---:|---:|
| 0x06 / P0304 | 18 | 18 | 0 |
| 0x07 / P0303 | 18 | 18 | 0 |
| 0x08 / P0302 | 18 | 18 | 0 |
| 0x09 / P0301 | 18 | 18 | 0 |
| 0x0A / P0300 | 19 | 17 | 2 |

Representative direct-writer PCs in sub_70D1A are grouped around 0x70D8C–0x711F6 and later branch blocks; the crosswalk preserves the complete per-slot PC lists. P0300 additionally has two indexed helper-writer callsites through sub_71F74 from sub_79776 at 0x79A44 and 0x79A54.

**Important separation:** sub_70D1A is the current crosswalk-backed direct status-writer family. The classifier and central resolver paths below are associated diagnostic logic, but must not be collapsed into a fully proven one-step chain to every P030x status byte.

## 3. Four-channel threshold classifier

Target sub_795AE (0x795AE–0x7960E) receives a threshold in r4 and a pointer in r5. It compares the threshold against four adjacent big-endian UWORD values at [r5], [r5+2], [r5+4], and [r5+6]. It accumulates one flag for each comparison and sets an aggregate flag when at least two of the four values satisfy the comparison.

The classifier is reached from the broader diagnostic path with two nearby ROM threshold bytes:

| Target ROM address | Target raw byte | Call site | M4R A2L candidate | M4R role |
|---:|---:|---|---|---|
| 0x894D | 0x06 | 0x7873E, threshold loaded in BSR delay slot | mMFNID at 0x884D | Idle-region TP lower limit |
| 0x894E | 0x06 | 0x78B8E / 0x78BEA, threshold loaded in BSR delay slot | mMFPID at 0x884E | Idle-region TP upper limit |

The M4R A2L groups mMFNID and mMFPID under KF7-500.26[17], “All range misfiring diagnosis”. The target addresses are each +0x100 relative to the M4R A2L addresses, and target code actually loads and passes those bytes to the four-UWORD comparator. This is a strong function-family and consumer-role cross-reference.

**Disposition:** retain 0x894D and 0x894E as provisional misfire-classifier threshold candidates associated with the mMFNID/mMFPID A2L roles. Do not import the donor physical conversions or claim that target raw 0x06 represents the same physical TP limits. The four UWORD input producer, input units, exact operating-region meaning, and relation to the sub_70D1A writer branches remain to be proven.

## 4. DTC resolver routing is a separate layer

sub_79A78 contains a conditional status/dispatch block that calls sub_71F74 with IDs 0x06, 0x07, 0x08, and 0x09 selected by bits in a state mask; another branch calls the resolver with ID 0x0A. This connects the classifier/state-management neighbourhood to the P030x descriptor namespace.

However, do not treat the mere call to sub_71F74 as proof that each branch is a direct failure writer. The current committed crosswalk explicitly records helper-writer callsites for P0300 at 0x79A44 and 0x79A54, while slots 0x06–0x09 are enumerated as direct writers in sub_70D1A. The shared dispatch call at 0x79A3A and its branch-predecessor argument setup need a callee-effect/argument-provenance reconciliation before changing that classification.

## 5. Additional M4R matches retained as leads, not target labels

- M4R mMFSPC at 0x8850 is described as the catalyst-criteria cylinder reference; mMFSPE at 0x8851 is the emission-criteria cylinder reference. Target code reads 0x8850 in sub_5B336 and its raw byte is 0xFF. No direct call edge from that routine to the P030x direct-writer path has been established. Keep this as a separate misfire-family address-collision lead, not a P030x cylinder-reference label.
- Other nearby M4R misfire symbols (including mMFDRPM, mMFDTV2/3, mMFNACD/E, mMFNCTD/E, and mNMFR1/2) define useful expected roles within KF7-500.26[17]. They remain donor-side clues until an f501 reader, arithmetic operation, or branch predicate matches each object.
- The M4R +0x100 offset pattern is corroborative but is not a universal address-translation rule. Every candidate still requires a target-side consumer check.

## 6. Corrections / claims not made

- The P030x descriptor layout is +6/+7 within each 12-byte record. Earlier exploratory wording that interpreted the first two bytes as the P-code was incorrect; the descriptor mapping in §1 is the corrected mapping.
- The four-UWORD comparator is confirmed, but the individual UWORD inputs are not yet mapped to named cylinders or physical quantities.
- The classifier's aggregate flag and sub_79A78 resolver routing do not, by themselves, prove that a particular individual P030x direct-writer site was triggered.
- No target physical scaling, threshold units, MIL strategy, catalyst-damage criterion, emissions criterion, counter threshold, or fault-clear condition is promoted by this checkpoint.
- No Nissan calibration symbol was added to XML/XDF. DTC records, status bytes and monitor thresholds remain diagnostic evidence, not tuneable maps.

## 7. Next bounded trace

1. Trace the direct writer blocks in sub_70D1A for slots 0x06–0x0A, preserving the exact store PC, destination byte/bit, index calculation, branch polarity, and the runtime condition that selects each slot.
2. Backtrace the four UWORD values compared by sub_795AE, including the origin of r5 at each callsite and whether the four entries are per-cylinder, per-event, or another four-channel quantity.
3. Reconcile sub_79A78 / sub_79776 / sub_71F74: recover branch-to-call argument provenance and the exact effect of each resolver call; distinguish readers, status tests, direct writes and helper-mediated writes.
4. Only after those target paths are resolved, test further M4R mMF* candidates one at a time against their exact f501 readers and calculations.

**No new scanner work is proposed. No work order was created, closed, or retargeted.** This checkpoint is an additive record of the read-only DTC investigation.