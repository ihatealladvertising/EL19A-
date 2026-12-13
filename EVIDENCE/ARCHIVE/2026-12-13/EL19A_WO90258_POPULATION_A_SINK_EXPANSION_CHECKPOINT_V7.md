# WO90258 Population A sink expansion checkpoint V7 — 2026-12-10

## Scope and pinned evidence

This is an additive sink-first continuation of WO90258 using the pinned target disassembly:
- Target: VERSA f501.bin, FID 8CMCKRN5, SH7058 big-endian.
- LST: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst.
- LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- Listing: 509,428 lines / 27,045,080 bytes.
- Method: inspect target instructions and SFR map declarations, resolve effective addresses from established base registers plus displacements, and follow bounded caller/interrupt paths. Literal/comment-name scans alone are not treated as sink discovery.

Population A remains partial. This checkpoint does not assert whole-firmware sink completeness.

## Confirmed additions

### SCI1 and SCI2 transmit data registers

SCI1 TDR1 is FFFFF00B. sub_2C0EA reads U8[FFFF810A] at 0x2C138 and writes it to TDR1 at 0x2C13C. INT_SCI1_TXI1 reads an indexed byte from a GBR-relative transmit buffer at 0x2BB9C, writes TDR1 at 0x2BB9E, increments U16[FFFF8210], and compares against U16[FFFF820E]. Queue origin and the complete SCI1 TX/RX call graph remain open.

SCI2 TDR2 is FFFFF013. Multiple helpers write command/control and caller-buffer bytes. INT_SCI2_TXI2 reads U8[FFFF2F00+0x327+index], with index U8[FFFF9830] and a five-byte bound, then writes TDR2 at 0xAE2D0. sub_5D0D6 accepts R4 operation/command, R5 caller buffer pointer and R6 length on the inspected path. Protocol meaning and complete caller payload provenance remain unresolved.

### Port data register paths

PCDR bit4 at FFFFF73E is accessed via PCIOR base FFFFF73A plus offset +4. In sub_5F070, bit4 is cleared at 0x5F090 and set at 0x5F0F4 around SCI2 transfer/polling; sub_5F116 repeats a clear/set pair at 0x5F136/0x5F19A. Port direction/PFC mode, pin identity and external function are not proven.

PLDR bit5 at FFFFF75E is accessed via PLIOR base FFFFF756 plus offset +8. sub_24960 clears bit5; sub_2496E toggles it by read/modify/write. In sub_2C74E, an ATU-II counter delta is compared against 0x4E20 and gated branches invoke the toggle. External line/device identity remains unknown.

### Timer compare expansion

Timer1 compare stores resolve to GR1A/B/C/E at FFFFF444/F446/F448/F44C. Confirmed write PCs include 0x266EC, 0x26842, 0x26868, 0x50310 and 0x26F12. Inputs include FFFF1054+0x23C, FFFF1054+0x348, FFFF1990+0x2A0, FFFF1990+0x29E, sub_25D36-derived terms, and FFFF19BC/FFFF1E67 state gates. External load identity is unresolved.

Timer5 compare stores resolve to GR5A FFFFF4E2 at 0x281FE and GR5B FFFFF4E4 at 0x2833C from INT_ATU51_IMI5A/B. Both paths combine countdown/snapshot RAM with ATU-II counter/capture state, then add a bounded relative delay to TCNT5. RAM producers and channel-to-load identity remain unresolved.

Timer11 PA-SINK-0002 now includes additional GR11A/B writes at 0x26486, 0x264DC, 0x265A6 and 0x26652. The later paths establish R10=FFFF1054 before the +0x23C access. The 0x26486 path reads R8+0x23C; R8 base and caller/stack provenance remain unresolved and are not aliased to FFFF1054.

Timer8 channel-O remains a configuration candidate, not a proven recurring schedule: when R14==0, code writes literal 0x0753 to DCNT8O FFFFF65C at 0x53652 and sets DSTR bit15 at 0x5365A. The caller/runtime recurrence has not been established.

### Software event/status record storage

sub_71F74 establishes GBR=FFFFA074, computes a 3*event_id record offset and ORs bit6 into record status byte +2 at 0x72142/0x722A4. This is software event/status state, separate from P1715 DTC slot90 (PA-SINK-0005) and callback slot0xB8 (PA-SINK-0006). The path reaches two indexed ROM pointer sources: 0x12E38+4+4*event_id (descriptor pointer read at 0x72AC4) and 0x13780+4*event_id (handler pointer read at 0x72B22). Their upper bounds/extents and the event-ID universe are unknown.

## Candidates and input-only paths not promoted to new roots

Additional PFDR writes at 0x2167E/0x8380E/0xAA800 and other PADR/PBDR/PLDR writes remain port candidates: direction/PFC configuration, caller purpose or downstream physical consequence was not established. No claim is made that all port writers have been found. PDDR at FFFFF746 is used as an input in the Timer5 alternate branches.

ADC conversions remain input/producer paths, not new sinks. ADC0->FFFF1D04 is a confirmed upstream input to the existing Timer8 compare compensation branch; its sensor identity is unresolved. Channel18 is sampled by sub_2AA64 and passed through sub_223FE/sub_5D864 into a FFFF1E54-related state path; channels19/20 are sampled into FFFF1798 state. Their downstream consumers/sensor identities are not joined to a new root here.

## Inventory and fixed-cohort reconciliation

- Population A sink roots: 14 total (six existing plus eight additions). All 14 remain partial.
- Input/dependency matrix: 169 rows (143 existing plus 26 additive inputs).
- Population-A reachable ROM/literal sources: 37 (35 existing plus two indexed event pointer tables).
- A/B reconciliation: 195 rows = 37 A sources plus 158 B axes.
- Exact A/B match: one, at axis 0x0FA62.
- A sources absent from B: 36.
- B axes with an identified A consumer: one.
- B-axis residuals in the current partial 14-root envelope: 157.
- Population B remains exactly 158 active non-[CONST] axes and complete only within that fixed cohort.

The previous 0x093DA table-start coincidence remains withdrawn; it is not an axis extent match. Cross-ROM identity for the two new indexed pointer tables is NOT_TESTED.

## Separate completion measures and boundaries

1. Sink discovery: 14 identified roots; complete target sink denominator unknown.
2. Consumer/callsite discovery: partial; SCI TX/RX paths, Timer1/Timer5 full caller sets, event-ID universe, callback and indirect routes remain open.
3. Input enumeration: 169 rows, incomplete; upstream RAM writers, status gates and alternate branches remain unenumerated.
4. ROM provenance: 37 sources, partial; indexed table extents and cross-ROM identities not tested.
5. Population B: 158/158 complete only for its fixed cohort.
6. A/B join: 195 rows, partial consumer envelope; 157 B residuals are not claims of global non-use.
7. Broader ECU/system coverage: not established. Computed pointers, callback/interrupt scheduling, register aliases, runtime-generated addresses, unannotated code/data boundaries and undiscovered sink classes remain blind spots.

Disposition: RECORD_ONLY. WO90258 remains IN_PROGRESS. No XML/calibration baseline, reader-source JSON, ROM, LST, A2L, tooling, scanner, manifest, Findings/index or WO90247 changes.
