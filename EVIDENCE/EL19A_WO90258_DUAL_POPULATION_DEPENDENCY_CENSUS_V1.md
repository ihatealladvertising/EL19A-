# WO90258 — Dual-population dependency census (Population A primary, Population B reconciliation)

**Status:** IN_PROGRESS — Population B complete within its fixed 158-axis denominator; Population A partial (6-sink envelope, 143 input/dependency rows, 35 reachable ROM/literal sources). No whole-ECU completeness claim.

## Population A — sink-first discovery

Six roots cover ATU-II per-channel compare scheduling; ignition-driven channel-11 scheduling; Mode 01 PID 0x44 response; full Mode 01 PID dispatch; callback slot12 P1715/DTC slot90 update at FFFFA182..FFFFA184; and callback slot101 lookup-gated record-flag update at FFFFA29C. All six remain marked `PARTIAL_ROOT_CONFIRMED_INPUT_SET_INCOMPLETE`.

### FFFF361C.bit2 provenance

The P1715-compatible `sub_B38B2` path reads FFFF361C.bit2; it must be clear for the event-0x4A60 sentinel writes. After the 122-entry callback loop, `sub_2245C` copies 18 bytes from FFFF3628..FFFF3639 to FFFF3616..FFFF3627; source+6 (FFFF362E) maps to FFFF361C.

Callback slot66 (0x21980 -> loc_5BE56) calls `sub_5A0BE` when RAM FFFF8CD3.bit7 is set. The helper sets FFFF362E.bit2 if FFFF99F0.bit7 is clear and any of seven state bytes (FFFF9884, FFFF9885, FFFF98B2, FFFF98B3, FFFF98B4, FFFF988C, FFFF988D) is >=0x0B; otherwise it clears bit2. Producers of those seven bytes, FFFF99F0.bit7 and RAM FFFF8CD3.bit7 remain unresolved. If the helper is skipped, the previous bit may persist. No freshness or physical-signal claim is made; RAM FFFF8CD3 differs from ROM 0x8CD3.

Evidence: `EVIDENCE/EL19A_WO90232_FFFF361C_BIT2_PROVENANCE_V1.md`. Bounded path only; no global writer exclusion.

## Population B — independent V19 inventory

The fixed denominator is 158 active non-[CONST] raw axes; 117 [CONST] and 90 physical axes are excluded under the baseline. The census classes are 94 OBS_READER_SOURCE, 40 SWEEP_ONLY and 24 NO_READER_FOUND. This is complete only within Population B and does not define Population A.

## A/B reconciliation

193 rows: 35 A sources and 158 B axes.
- One exact match: table/data 0x0E904, axis 0x0FA62..0x0FA81 (16 UWORD BE), consumer 0x87C4E. Result passes through U16[FFFF23DA]/sub_223FC to compare 0x87CA4, gating the record update at FFFFA29C.
- 34 A sources absent from B; one B axis has a discovered A consumer; 157 B axes remain residual in the six-sink envelope.
- The old 0x093DA match was a table-start coincidence. Its coefficient block remains reachable from PA-SINK-0001, but the B row has no axis storage address and is not an axis match.
- Cross-ROM identity for the 11 new sources is NOT_TESTED; variant differences did not drive discovery.

## Four separate completion measures

1. **Consumer coverage:** incomplete; six roots identified, full target sink denominator unknown.
2. **Input coverage:** partial; 143 dependencies recorded, all six sink roots still marked incomplete.
3. **Provenance coverage:** partial; selected producers and copy aliases confirmed; upstream state/gate producers unresolved.
4. **Inventory reconciliation:** partial; one exact extent/consumer match; broader A sink/source populations incomplete.

Continue sink-first expansion across SCI, ports/PFC, remaining ATU-II/ADC paths, interrupt/callback command state and DTC/freeze-frame storage. Do not close WO90258 or claim whole-ECU coverage. Population B remains 158. No XML, reader-source, ROM, LST, A2L, scanner, manifest, Findings or denominator changes.

## Population A sink expansion checkpoint V7 — 2026-12-10

Population A expands from six to **14 identified sink roots**. The updated inventory has **169 input/dependency rows**, **37 reachable ROM/literal sources**, and a **195-row bidirectional A/B reconciliation**. These figures are a partial consumer-derived envelope; they do not constitute a complete ECU sink census.

New roots are SCI1 TDR1 (FFFFF00B), SCI2 TDR2 (FFFFF013), PCDR bit4 (FFFFF73E), PLDR bit5 (FFFFF75E), Timer1 GR1A/B/C/E, Timer5 GR5A/B, conditional Timer8 channel-O setup (DCNT8O FFFFF65C / DSTR bit15), and indexed software event-status storage at FFFFA074+3*event_id. Existing Timer11 PA-SINK-0002 is extended with four additional GR11A/B writer PCs. All roots remain PARTIAL_ROOT_CONFIRMED_INPUT_SET_INCOMPLETE.

The SCI/port trace is target-structural: SCI1/SCI2 TDR writes are confirmed; PCDR bit4 is cleared/set around SCI2 transfer; PLDR bit5 is conditionally toggled after an ATU-II counter/state check. Port direction/PFC and external pin/device function remain unresolved. Timer1/5 compare writers are confirmed, but channel-to-load identities and upstream RAM producers are not. Timer8 channel-O is only a conditional configuration candidate, not a proven recurring event. The event dispatcher writes indexed software event/status records and reaches dynamic ROM descriptor and handler pointer tables at 0x12E38 and 0x13780; neither table's upper bound is established.

Additional PFDR/PADR/PBDR/PLDR writes remain candidates where direction/PFC and downstream consequence were not established. ADC0->FFFF1D04 and ADC18/19/20 remain input/producer paths, not additional output roots; sensor identities are not assigned.

Reconciliation remains fixed to Population B's original 158 axes: one exact A/B match at 0x0FA62, 36 A sources absent from B, one B axis with an A consumer, and 157 B-axis residuals in the current partial envelope. The 0x093DA table-start coincidence remains withdrawn. Population B is complete only within its fixed 158-axis cohort; Population A remains partial and no broader ECU completeness claim is made. No XML/calibration baseline was modified.

**V7.1 instruction-PC erratum (2026-12-10):** In sub_5F116, 0x5F198 is the `OR #0x10,r0` instruction. The subsequent `mov.w r0,@(4,r7)` at **0x5F19A** performs the PCDR store. The V7 sink inventory and A9-IN-001 dependency row are corrected to cite 0x5F19A as the store PC; 0x5F198 is retained only as the bit-set arithmetic instruction. sub_5F070's set-bit store remains 0x5F0F4. The effective PCDR address remains FFFFF73E (PCIOR base FFFFF73A +4).
