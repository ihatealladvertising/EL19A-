# WO90274 — Ignition, spark and dwell signal-path checkpoint V1 (shared-RAM correction)

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. No ignition calibration changes or operational claim.

## Established terminal target path
WO90228 V14 directly traces sub_470CC (0x470CC–0x471C0, GBR=FFFF85C4) into U8[FFFF85CB] with branch arithmetic over 0x0841D, U8[FFFF1992], 0x08E5B, 0x08435, 0x086F1 and the sub_803EC/FFFF1E64.bit0 gate. PID-0E reads that state. sub_470CC passes it to sub_27720 (0x27720–0x27880), which checks 0x08A9B and writes the target coil timer at FFFFF5C0 near 0x27856–0x27868. This is a proven terminal timing/timer route. It does not prove that the candidate tables below feed it.

## Candidate traces
- **0x0E19C / 0x0E1B7:** Read at 0x42B90 / 0x42F58, indexed by R13; FFFF1D7F.bit7 selects the branch and output is staged FFFF1C8A. Related 16×16 surfaces 0x9C2E/0x9DAE use U8[FFFF849A], U16[FFFF85B2], axes 0xE4AC/0xE4BC and affect adjacent FFFF100x state. No def-use join to FFFF85CB or FFFFF5C0 is proven. mMKLMRTH/mMKLMRTR and 1-degree units remain donor hypotheses; branch semantics are unresolved.
- **0x0E2ED:** Reads at 0x5AB5A/0x5B240/0x5B26A through sub_22F28 on axis 0x0DE6E. One query derives from signed difference U8[FFFF1D3B]-U8[FFFF1D4C], gated by FFFF1DCA.bit4. Returned value enters 0xFF00-centred multiply/difference arithmetic and signed clamp, including FFFF1054+0x7A state. No timing output join. Juke mPIADVAT Pearson 0.996019 and 1/256 are donor-only.
- **0x0E434:** Reads at 0x449F2 through sub_22DF8, using a byte derived from U16[FFFF8494] in GBR=FFFF1054; output to GBR+0x0A. Another adjacent read at 0x44A0E uses sub_22E10 and stores GBR+0x0B. 0xE424 is a separate table. This is target reader/store evidence, not a proven coolant-degree or spark role.
- **0x0E43C / 0x0E4CC:** Exact target readers are not isolated. In particular E46C/E47C calls at 0x44C70/0x44C7E do not establish E4CC. Donor rail names mTADVC1/mTA5TP remain hypotheses.
- **0x0E520:** Read at 0x6137A via sub_22EFC, axis 0x0E032, after an 0x80000-centred guard. Result enters indexed state and scalar products but not a proven ignition sink. Exact copies are present in Qashqai, BB13D and 9SA1A only.
- **0x0E5C0:** Read at 0x6F318 through sub_22EFC, axis 0x0DFB0. Its all-zero vector selects an invalid-sentinel branch; it is not positive timing calibration evidence.
- **0x0E668:** Read at 0x5FB80 via sub_22EFC, axis 0x0E03A. Returned byte is multiplied by 3 and staged in local GBR state, then a neighbouring scheduler clamps a field to at least 1. Many small donor vectors collide; no timing/dwell consumer is proven.

## Shared RPM query provenance
U16[FFFF85B2] is the periodic snapshot mirror of U16[FFFF85DA]: sub_20DCE copies 0x28 bytes from FFFF85C4 to FFFF859C, with source +0x16 (FFFF85DA) mapped to destination +0x16 (FFFF85B2). The source U16[FFFF85DA] is written from U16[FFFF8596]>>3 in the loc_3470C delay slot at 0x3477A. Target Mode 01 PID 0x0C serializes U16[FFFF85DA] at 12.5 RPM/LSB on the unsaturated response path. This establishes RPM provenance for the source word. For the 0x9C2E/0x9DAE pair, FFFF85B2 is passed as the UWORD query to the helper's second-axis search; any additional physical/table conversion remains caller-specific. This does not close the map result path to FFFF85CB or the coil timer.

U8[FFFF85A4] is a separate, narrower periodic query: its known path yields floor(RPM/400), saturated at 255. It is not interchangeable with the UWORD RPM snapshot FFFF85B2/FFFF85DA.

## Cross-ROM and hardware limits
The TSV keeps the five DAT images, Qashqai 1TRKH1HN6 and both distinct 14ME6B revisions separate, with container/member/decoded hashes, raw FID, CPU and coverage. Missing ZIP container hashes are unresolved. Exact payload copies and Pearson similarity remain calibration-only observations. M4R labels/scales are quarantined. No MR20 per-image code path parity is established. The timer's peripheral/channel, clock, output action, compare polarity and physical coil-driver/pin connection remain open.

Sources: WO90228 V14 SHA 60a105d3f9607301b4f68f6f9f2c0272e4c7db5a; pinned target LST SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO90232 axis/query report SHA e5c23d359b57ce4aaa12108e787f064b3c5e6826; WO90245 writer precedence SHA baa89ddbeff270488e1e03583b610c247c6abac1; joint rail SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385.

WO90274 remains IN_PROGRESS pending candidate-to-timing joins, exact E43C/E4CC reader proof, hardware boundary and donor-image code traces.
## MR20 reader-path candidate checkpoint — 2026-12-14

Two existing target candidates now have image-specific CFG rows in the linked context register:

**`0x0E520` (8x1 UBYTE):** exact payload copies are recorded in Qashqai `0x0F443` (call `0x6FB52`, axis `0x0EEC4`), BB13D `0x0F64F` (call `0x6E0EE`, axis `0x0F0D0`) and 9SA1A `0x1066F` (call `0x76552`, axis `0x10162`). All three use the same visible stack-derived `0x80000 - ((U16[stack[8]] + 0x79C0) * 16)`-family guard/query form and flow to separate scheduler helper calls (`0x21B74`, `0x21BB8`, `0x21B50`). This is a strong structural donor comparison, not proof of a spark/dwell role; the target's own query uses U16[FFFF8E24] and local state.

**`0x0E2ED` (16x1 UBYTE):** the exact-payload cohort already recorded in V1 has donor table addresses Qashqai `0x0F191`, BB13D/9AH3E `0x0F39D`, and 9SA1A `0x103BE`. The linked context shows their callsite families, one-byte axes (`0x0ED3A`, `0x0EF52`, `0x0FFB4`), signed/unsigned RAM-difference queries, branch gates and downstream helper consumers (`0x2309C`, `0x2314C`, `0x23100`). These are not the same raw query RAMs as EL19A's `FFFF1D3B - FFFF1D4C` path; donor units and functional role remain unresolved.

Seven donor-only rows were added to the ignition TSV. The exact-payload links are retained as calibration correspondence only. None of these rows establishes a def-use join to EL19A's proven `FFFF85CB` timing byte or `FFFFF5C0` coil timer, nor does it identify a physical ignition sensor, temperature domain or timing correction.

## 2026-12-25 EL19A GOV correction-to-timing join audit

**Disposition:** RECORD_ONLY / bounded static target trace. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration or lifecycle change.

### Target-proven route from sub_441B0

- The selected 8-point curve/scalar path in `sub_441B0` produces `FFFF1237`, then the local signed-clamped correction composition writes `FFFF1239` and `FFFF1D38`. The query is `U8[FFFF85A8] = min(U16[FFFF8596] >> 6, 255)` (12.5 RPM/count), and the curve helper uses the implicit 0,32,...,224 grid. The `0x0E858` override is dormant in f501 because ROM `0x87C7.bit0=0`; the normal/default and conditional curve branches remain separate.
- The pinned listing has two code reads of `FFFF1D38`: `0x44ECE` and `0x59F74`. They are distinct consumers and must not be collapsed.

### First consumer A — conditional FFFF14BC correction

- `sub_44E74` reads `FFFF1D38` at `0x44ECE` on the branch where `U8[FFFF860B].bit3=1` (the `tst #8` / `bf loc_44EBE` polarity is verified from SH-2 T-bit semantics). That branch contributes to the bounded byte written at `FFFF1054+0x468 = FFFF14BC`.
- `FFFF14BC` is not always the selected candidate. `sub_45114` selects `FFFF14BC` when `U8[FFFF101F]` is 1 or 2; otherwise it selects `FFFF14BD` when `FFFF99F0.bit6` is set, or when `FFFF860B.bit3` is set. On the remaining path it selects `FFFF14BC`.
- Therefore a target dataflow exists from the `sub_441B0` result through `FFFF1D38 -> FFFF14BC -> FFFF1D4C` only under the relevant branch combination (notably `FFFF860B.bit3=1` and `FFFF101F` equal to 1 or 2). The meanings and reachability of these mode/state values are not assigned here.

### First consumer B — separate FFFF1D36 state path

- The mode-5 branch at `0x59F1A-0x59F3A` reaches `0x59F46`, reads `FFFF1D38` at `0x59F74`, and stores a UWORD at `FFFF1D36` at `0x59FF2`.
- In the complete pinned listing, the only code references to `FFFF1D36` are reads at `0x59FAA` / `0x59FC4` and the write at `0x59FF2`, all inside this dispatcher routine. This is a mode/state accumulator path; it is not the writer of `FFFF14BD` and no route from `FFFF1D36` to the final timing byte is demonstrated.

### FFFF14BD is an independent candidate

- The actual `FFFF14BD` writer is `sub_44FDA` at `0x45106`, after the `0x1063C/0x1064C` lookup/scale calculation. Its inputs include `U8[FFFF84B8]`, `U8[FFFF84B7]`, `U16[FFFF84F8]` and `FFFF12F2`; it does not read `FFFF1D36` or `FFFF1D38`.
- Thus the older statement that the `0x59F46` path produces `FFFF14BD` is superseded by this pinned-listing check: that path writes `FFFF1D36`; `FFFF14BD` is written at `0x45106` by `sub_44FDA`.

### FFFF1D4C downstream and terminal timing boundary

- `sub_45114` stores the selected `FFFF14BC/FFFF14BD` byte into `FFFF1D4C` at `0x4515A`. Its two direct readers are `sub_5AACA` at `0x5AB24` and `sub_5B1F4` at `0x5B222`; both form a signed `FFFF1D3B - FFFF1D4C` delta and feed reciprocal lookups using `0x0E2ED/0x0DE6E`.
- The reviewed downstream outputs are internal state/record fields (`FFFF1D18`, `FFFF1DB6.bit3`, `FFFF11F2`, `FFFF26A8`) and `FFFF10CE`. The bounded search for `FFFF10CE` has no direct-symbol reader, but indexed/computed-pointer/copy/callback readers remain explicitly open.
- The proven terminal timing route remains distinct: `sub_46E42` writes `FFFF1992` (`0x470B6`), `sub_470CC` consumes it and stages `FFFF85CB`, then `sub_27720` programs the ATU-II timer path. This audit establishes no def-use edge from `FFFF1D38`, `FFFF1D4C`, the reciprocal outputs, or `FFFF1D36` into `FFFF1992` / `FFFF85CB` / the timer programming.

**Conclusion:** the GOV-family routine is not proven to be exclusively idle-deceleration timing; its result can enter a wider, mode-dependent correction/state network. However, the traced branch terminates in `FFFF1D4C` and reciprocal state calculations, not in the proven base/final spark-timing scheduler. Do not describe it as part of the base-ignition calculation without a further causal consumer. Do not downgrade or rename the existing V23 objects on this evidence.

**Coverage limit:** this is a pinned-listing direct-symbol/GBR-path result, not a proof against every indirect or callback consumer. The unresolved `FFFF10CE` indexed/computed/callback boundary and the broader `sub_46E42` composition work remain under WO90274 / WO90228 as applicable.

Sources: pinned Stage-16 LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; FND-000045; WO90043; WO64849 (older candidate attribution superseded as noted above); WO90197; WO90228 reciprocal-query report; WO90366 terminal timing trace; WO90274.


## 2026-12-25 EL19A GOV correction-to-timing join audit

**Disposition:** RECORD_ONLY / bounded static target trace. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration or lifecycle change.

### Target-proven route from sub_441B0

- The selected 8-point curve/scalar path in `sub_441B0` produces `FFFF1237`, then the local signed-clamped correction composition writes `FFFF1239` and `FFFF1D38`. The query is `U8[FFFF85A8] = min(U16[FFFF8596] >> 6, 255)` (12.5 RPM/count), and the curve helper uses the implicit 0,32,...,224 grid. The `0x0E858` override is dormant in f501 because ROM `0x87C7.bit0=0`; the normal/default and conditional curve branches remain separate.
- The pinned listing has two code reads of `FFFF1D38`: `0x44ECE` and `0x59F74`. They are distinct consumers and must not be collapsed.

### First consumer A — conditional FFFF14BC correction

- `sub_44E74` reads `FFFF1D38` at `0x44ECE` on the branch where `U8[FFFF860B].bit3=1` (the `tst #8` / `bf loc_44EBE` polarity is verified from SH-2 T-bit semantics). That branch contributes to the bounded byte written at `FFFF1054+0x468 = FFFF14BC`.
- `FFFF14BC` is not always the selected candidate. `sub_45114` selects `FFFF14BC` when `U8[FFFF101F]` is 1 or 2; otherwise it selects `FFFF14BD` when `FFFF99F0.bit6` is set, or when `FFFF860B.bit3` is set. On the remaining path it selects `FFFF14BC`.
- Therefore a target dataflow exists from the `sub_441B0` result through `FFFF1D38 -> FFFF14BC -> FFFF1D4C` only under the relevant branch combination (notably `FFFF860B.bit3=1` and `FFFF101F` equal to 1 or 2). The meanings and reachability of these mode/state values are not assigned here.

### First consumer B — separate FFFF1D36 state path

- The mode-5 branch at `0x59F1A-0x59F3A` reaches `0x59F46`, reads `FFFF1D38` at `0x59F74`, and stores a UWORD at `FFFF1D36` at `0x59FF2`.
- In the complete pinned listing, the only code references to `FFFF1D36` are reads at `0x59FAA` / `0x59FC4` and the write at `0x59FF2`, all inside this dispatcher routine. This is a mode/state accumulator path; it is not the writer of `FFFF14BD` and no route from `FFFF1D36` to the final timing byte is demonstrated.

### FFFF14BD is an independent candidate

- The actual `FFFF14BD` writer is `sub_44FDA` at `0x45106`, after the `0x1063C/0x1064C` lookup/scale calculation. Its inputs include `U8[FFFF84B8]`, `U8[FFFF84B7]`, `U16[FFFF84F8]` and `FFFF12F2`; it does not read `FFFF1D36` or `FFFF1D38`.
- Thus the older statement that the `0x59F46` path produces `FFFF14BD` is superseded by this pinned-listing check: that path writes `FFFF1D36`; `FFFF14BD` is written at `0x45106` by `sub_44FDA`.

### FFFF1D4C downstream and terminal timing boundary

- `sub_45114` stores the selected `FFFF14BC/FFFF14BD` byte into `FFFF1D4C` at `0x4515A`. Its two direct readers are `sub_5AACA` at `0x5AB24` and `sub_5B1F4` at `0x5B222`; both form a signed `FFFF1D3B - FFFF1D4C` delta and feed reciprocal lookups using `0x0E2ED/0x0DE6E`.
- The reviewed downstream outputs are internal state/record fields (`FFFF1D18`, `FFFF1DB6.bit3`, `FFFF11F2`, `FFFF26A8`) and `FFFF10CE`. The bounded search for `FFFF10CE` has no direct-symbol reader, but indexed/computed-pointer/copy/callback readers remain explicitly open.
- The proven terminal timing route remains distinct: `sub_46E42` writes `FFFF1992` (`0x470B6`), `sub_470CC` consumes it and stages `FFFF85CB`, then `sub_27720` programs the ATU-II timer path. This audit establishes no def-use edge from `FFFF1D38`, `FFFF1D4C`, the reciprocal outputs, or `FFFF1D36` into `FFFF1992` / `FFFF85CB` / the timer programming.

**Conclusion:** the GOV-family routine is not proven to be exclusively idle-deceleration timing; its result can enter a wider, mode-dependent correction/state network. However, the traced branch terminates in `FFFF1D4C` and reciprocal state calculations, not in the proven base/final spark-timing scheduler. Do not describe it as part of the base-ignition calculation without a further causal consumer. Do not downgrade or rename the existing V23 objects on this evidence.

**Coverage limit:** this is a pinned-listing direct-symbol/GBR-path result, not a proof against every indirect or callback consumer. The unresolved `FFFF10CE` indexed/computed/callback boundary and the broader `sub_46E42` composition work remain under WO90274 / WO90228 as applicable.

Sources: pinned Stage-16 LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; FND-000045; WO90043; WO64849 (older candidate attribution superseded as noted above); WO90197; WO90228 reciprocal-query report; WO90366 terminal timing trace; WO90274.


## 2026-12-25 FFFF10CE indirect-reader boundary reconciliation

**Disposition:** RECORD_ONLY / cross-work-order scope reconciliation. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration or lifecycle change.

- Rechecked the unresolved `FFFF10CE` boundary against the target reciprocal-query trace, WO90228 V30 and the WO90265 indexed/computed writer audit.
- `FFFF10CE` is the byte at `FFFF1054+0x7A`. The WO90265 V1 audit is a writer-side census of effective writes rooted at `FFFF1000` / `FFFF1054`; its callback-parent overlap is a screening set. It does not enumerate read-side consumers of `FFFF10CE` and cannot close this reader question.
- WO90228 V30 independently retains external indirect/computed/callback readers of `FFFF10CE` as open. The 0xDE6E reciprocal-query report is explicit that its fixed-symbol search found only the RAM declaration and that `GBR+0x7A` cannot be resolved by displacement alone because multiple distinct GBR bases use that offset.
- Therefore neither the 215-row indexed-writer audit nor the callback-parent inventory is evidence that `FFFF10CE` is consumed, ignored, copied, or routed into timing. No target-proven reader or terminal timing join is added by this reconciliation.

**Next discriminator:** a reader-side, effective-address trace for loads/copies/callbacks resolving specifically to `FFFF1054+0x7A` (or an alias of `FFFF10CE`), then follow only any resulting value into the already-proven `FFFF1992 -> FFFF85CB -> ATU-II timer` path. Until that is done, preserve the current internal-state-only classification as provisional at the indirect-reader boundary; do not downgrade the GOV path or promote it to final spark timing.

**Sources:** `EVIDENCE/EL19A_WO90228_0DE6E_RECIPROCAL_QUERY_AND_STATE_FOLLOWTHROUGH_V1.md`; `EVIDENCE/EL19A_WO90228_43_ROOT_RECONCILIATION_V30.tsv`; `CONTROL/WO90228.md`; `CONTROL/WO90265.md`; `EVIDENCE/EL19A_WO90265_SLOT36_V8_V17_STORE_PC_UNION_V18.tsv`; pinned Stage-16 LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.


## 2026-12-25 FFFF10CE indexed reader found — sub_5B29C

**Disposition:** RECORD_ONLY / target RAM-xref reconciliation. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration or lifecycle change.

- The global `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` contains a unique effective-address read row for `FFFF10CE`: PC `0x5B31A`, `sub_5B29C`, `mov.b @(r0,r7),r2`, classified as a register-indexed byte read with base `FFFF1054`. This resolves the prior indirect-reader uncertainty for at least one concrete reader; it is not a textual fixed-symbol reference.
- The same xref records the producer at `0x5B28C` (`sub_5B1F4`, byte write through base `FFFF1054`) and the reader at `0x5B31A` at the same effective byte. The access pair is therefore target-proven: `sub_5B1F4 -> FFFF10CE -> sub_5B29C`.
- `sub_5B29C` establishes GBR=`FFFF1D99` at `0x5B2A6`; its xref rows also show a read of `FFFF1DCA` at `0x5B2A8` and a byte write to `FFFF1DCA` at `0x5B32A` (`GBR+0x31`). Thus the function both consumes the 10CE byte and updates the 1DCA state byte. The full arithmetic and exact bit-level transfer from 10CE to 1DCA have not yet been instruction-by-instruction reconstructed.
- `sub_5AACA` separately reads `FFFF1DCA` at `0x5AB28` and tests bit `0x10`. Its two direct callers are `0x5BF40` and `0x5BF60` in the same parent `sub_5BD7C` that calls `sub_5B29C`. This gives a real continuation from the 10CE reader into a state byte used as a gate on the reciprocal correction routine; it is not yet a join to final spark timing.
- Reused FND-000074 / REC-000076: on its enabled threshold path, `sub_5AACA` can clear `FFFF1DCA.bit4` when its result is zero; target ROM threshold `0x092DC=0xFFFF` forces zero for every UWORD input on that path. Do not collapse this later clear into the earlier `sub_5B29C` update or assume every branch executes.
- A second xref reader of `FFFF1DCA` exists at `0xB271A` in `sub_B263C`, with bit-4 test at `0xB271E`. Its function-level role and any downstream relationship to ignition remain untraced.

**Current disposition:** `FFFF10CE` is not orphaned. It is consumed by `sub_5B29C` and participates in a state-update routine that reads/writes `FFFF1DCA`; that byte gates `sub_5AACA` and is also inspected in `sub_B263C`. The target-proven path still ends at internal state/correction logic in the evidence reviewed here. No connection to `FFFF1992 -> FFFF85CB -> ATU-II timer` is established. Preserve existing V23 names and raw scaling; do not downgrade or promote spark semantics.

**Sources:** `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` (blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`); `EVIDENCE/WO65116_function_gbr_map.tsv`; `EVIDENCE/WO65120_function_call_summary.tsv`; `EVIDENCE/EL19A_WO90228_0DE6E_RECIPROCAL_QUERY_AND_STATE_FOLLOWTHROUGH_V1.md`; FND-000074 / REC-000076; pinned Stage-16 LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.


### FFFF1DCA's second reader — ISR observation boundary

- The second effective-address reader at `0xB271A` belongs to `sub_B263C`. The function's GBR is independently established as `FFFF2F00` by WO65116; it is called by `sub_B05B4`, which is an ISR entry from vector `0x2183C` (WO65120 ISR dispatch map).
- WO65118 records the `FFFF1DCA` read/test at `0xB271A/0xB271E` (mask `0x10`) and a byte write by the same function to `FFFF2F9F` at `0xB27B8`. This is an interrupt-context observation/state-record branch, not a direct timer or coil-register access.
- The exact data/control dependence between the bit test and the `FFFF2F9F` write is not asserted from the xref alone. `FFFF2F9F` also has separate writer/reader history in WO65238; do not collapse those paths or infer its physical meaning.

This second reader strengthens the conclusion that `FFFF1DCA` is shared state observed outside the reciprocal routine. It does not establish a final spark path. The remaining high-value trace is the instruction-level formula/guard analysis of `sub_5B29C` from `FFFF10CE` to its `FFFF1DCA` update, then a bounded first-sink check of the ISR record path if it adds causal information.


### 2026-12-25 — `sub_5B29C` instruction-level `FFFF1DCA.bit4` update reconstructed

Source: pinned Stage-16 annotated listing (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`), with effective-address cross-check against WO65118 and GBR confirmation from WO65116. This replaces the prior “arithmetic/guards open” boundary for this function.

**Entry and early guard**
- `0x5B2A8` reads the old `FFFF1DCA` byte under GBR=`FFFF1D99`; `0x5B2AC` saves it in `r13`.
- `0x5B2AE–0x5B2B2` tests ROM byte `0x08CD3.bit4`. If set, execution branches directly to the calculation block at `0x5B2C2`.
- If that option bit is clear, the function tests `FFFF8606.bit3` (`0x5B2B6–0x5B2BA`). If set, it also proceeds to `0x5B2C2`. Otherwise it tests `FFFF8600.bit3` (`0x5B2BC–0x5B2C0`): if set, it branches to the clear-bit path at `0x5B326`; if clear, it proceeds to the calculation.
- Thus the early proceed condition is `08CD3.bit4 OR FFFF8606.bit3 OR NOT FFFF8600.bit3`. The byte/bit mechanics are established; the physical meaning of these gates is not.

**Calculation and threshold gates**
- At `0x5B2C6–0x5B2D2`, the function reads `U8[FFFF1054+0x491] = U8[FFFF14E5]`, zero-extends it, sets `r0=255`, and passes `r1=4*U8[FFFF14E5]` (the `SHLL2` is the JSR delay-slot instruction) to `sub_21AC0`. The helper is the shared signed/fixed-point division routine; no physical unit is assigned to this intermediate.
- On return, `0x5B2D6–0x5B2E6` forms `r14=4-r0`, then writes `3*low8(r14)` as a byte to `FFFF1054+0x19B = FFFF11EF`. This is an intermediate state value, not a calibration-table write.
- First acceptance gate: pass if `U16[FFFF33EC] > U16[0x91D4]` (`0x5B2E8–0x5B2EE`); otherwise the fallback must pass `U8[FFFF85A9] > U8[0x835B]` (`0x5B2F0–0x5B2FA`). Failure goes to the clear-bit path.
- Second gate: if `FFFF3544.bit7` is set (`0x5B2FC–0x5B306`), the `0x8956` comparison is bypassed. If it is clear, the computed byte in `r5` must be greater than or equal to `U8[0x8956]` (`0x5B308–0x5B312`); otherwise bit4 is cleared.
- Final gate: `U8[FFFF10CE] < U8[0x828F]` is required. The code reads the threshold at `0x5B314–0x5B318`, reads the indexed `FFFF1054+0x7A` byte at `0x5B31A`, and uses `cmp/ge` / `bt` at `0x5B31C–0x5B31E` to clear bit4 when the runtime byte is greater than or equal to the threshold.
- If all applicable gates pass, `0x5B320–0x5B324` sets bit4 in the saved old byte. Every failure/early reject reaches `0x5B326–0x5B328`, which clears bit4 while preserving the other saved bits. `0x5B32A` writes the resulting byte to `FFFF1DCA`.

**Disposition**
- The full target dataflow is now: `sub_5B1F4 -> FFFF10CE -> sub_5B29C`; `sub_5B29C` conditionally sets or clears `FFFF1DCA.bit4` using the guards and thresholds above.
- This makes the bit4 state a gated threshold/result flag, not a direct copy of `FFFF10CE`. It remains an internal correction/state gate consumed by `sub_5AACA`, with a separate ISR-context reader in `sub_B263C`.
- No new edge to `FFFF1992 -> FFFF85CB -> ATU-II timer` or the proven terminal spark path is established. No ignition semantic label, ROM/XML change, or calibration change follows from this trace.


### 2026-12-25 — ISR reader resolves to a bit-preserving mirror at FFFF3030

Pinned Stage-16 listing, with GBR map and the existing bounded dynamic-slot reader audit WO65172:

- `sub_B263C` is entered only after its local option gates pass: `U8[0x08CD3].bit7` set at `0xB2648–0xB2650`, then `U8[0x87C8].bit7` set at `0xB2654–0xB2660`. Otherwise it exits via `loc_B299A`.
- The function establishes GBR=`FFFF2F00` at `0xB2644–0xB2646`, then sets `r13=FFFF1D99` at `0xB2664` and `r4=0x12F` at `0xB2668`.
- At `0xB271A`, `r13+0x31` reads `FFFF1DCA`; `0xB271E` tests mask `0x10`. Meanwhile `r6=GBR+r4=FFFF302F`; `0xB2720` reads `@(1,r6)=FFFF3030`. The conditional `AND #0xEF` / `OR #0x10` at `0xB2722–0xB2726`, followed by the store at `0xB2728`, copies `FFFF1DCA.bit4` into `FFFF3030.bit4`, preserving the other bits.
- This is the first consequential sink of the ISR reader: a bit-for-bit state mirror into a byte in the dynamic `FFFF2F00+0x12F` record slot. It is not the later `FFFF2F9F` store at `0xB27B8`; that is a distinct field in the same function and has no demonstrated dependency on this bit test.
- Reused WO65172 bounded reader evidence shows later read/modify/write activity on `FFFF3030` by `sub_B263C` and `sub_B3258`, but the listed later operations update masks `0x20`, `0x80`, and `0x04`; `sub_B3258` updates bit7. Those operations preserve bit4 and do not demonstrate a downstream test/use of bit4. WO65172 explicitly leaves exhaustive readers and physical semantics open.

**Disposition:** the second `FFFF1DCA.bit4` reader is no longer an unresolved xref-only boundary. It mirrors the bit into `FFFF3030.bit4` under the ISR routine's option gates. The destination belongs to a dynamic record slot also populated by `sub_B2300` through a separate source-selection path; do not infer that the slot is exclusively ignition-derived. No final timing/coil sink or physical semantics are established.


### 2026-12-25 — `FFFF1DCA.bit4` selects reciprocal-query preparation in `sub_5AACA`

The prior description “correction branch gate” is now refined: bit4 does not simply disable the reciprocal lookup.

- `sub_5BD7C` calls `sub_5B29C` at `0x5BF00` in the `loc_5BEF8` branch. The normal continuation then calls `sub_5AACA` at `0x5BF40`, followed by `sub_5ACE0` and `sub_5AD0E` (`0x5BF44–0x5BF4C`). A separate parent branch calls `sub_5AACA` at `0x5BF60`; do not assume that alternate caller has just executed `sub_5B29C`.
- In `sub_5AACA`, the preliminary status gates at `0x5AAE4–0x5AAF0` either skip to the common exit or enter the query path at `0x5AB20`.
- `0x5AB20–0x5AB26` computes the signed byte delta `FFFF1D3B - FFFF1D4C`. `0x5AB28–0x5AB2C` tests `FFFF1DCA.bit4`: if bit4 is clear, execution follows the primary query-preparation path; if bit4 is set, it branches to the alternate path at `loc_5ABAA`.
- The alternate path uses additional state/status tests (`FFFF1D91.bit3`, `FFFF1D86.bit3`, and fields under `FFFF85FF`) and may source a fallback value from ROM `0x8E56`. The primary and alternate paths reconverge at `loc_5ABDA`.
- Both paths then share the reciprocal lookup setup at `0x5ABEE–0x5ABFA`: data `0x0E2ED`, axis `0x0DE6E`, and helper `sub_22F28`. Thus bit4 selects how the query/intermediate is prepared; it does not, by itself, bypass the common reciprocal lookup.
- The routine writes its result/state through `FFFF1D18` and related intermediate fields. The target `0x092DC=0xFFFF` threshold can force the enabled-path result to zero; the zero path at `0x5ACC8` clears `FFFF1DCA.bit4`. The parent then calls `sub_5AD0E`, which consumes `FFFF1D18` and updates `FFFF1DB6.bit3`.

**Updated interpretation boundary:** the proven loop is now `sub_5B1F4 -> FFFF10CE -> sub_5B29C -> FFFF1DCA.bit4 -> sub_5AACA query-mode selection -> common reciprocal lookup -> FFFF1D18 -> threshold/flag-state updates`. This is a conditional internal correction/state loop with feedback. It is not a proven base ignition timing or terminal coil-timer input; no edge to `FFFF1992/FFFF85CB/ATU-II` has been established.


### 2026-12-25 — Separate `FFFF1DB6.bit3` from the neighboring bit4 status family

The `FFFF1DB6` byte must not be treated as a single-purpose correction flag.

**Bit 3 writer**
- `sub_5AD0E` is called once in the indexed call summary: `sub_5BD7C -> sub_5AD0E` at `0x5BF4C`.
- It reads UWORD `FFFF1D18` at `0x5AD14`, reads the existing `FFFF1DB6` byte at `0x5AD18`, tests the word for zero at `0x5AD1A`, then clears only mask `0x08` when zero or sets only mask `0x08` when nonzero. It stores the preserved byte at `0x5AD22`.
- This is an explicit `FFFF1D18 != 0 -> FFFF1DB6.bit3=1` state encoding, not a direct copy of any physical sensor or timing value.

**Other identified accesses are not bit3 consumers**
- The bounded WO65118 fixed-offset/GBR xref has the following other `FFFF1DB6` accesses: `sub_45354` reads/writes the byte while modifying a separate `0x04` flag; `sub_5A020` reads/writes it while setting or clearing `0x10`; `sub_5A160`, `sub_5A2B4`, `sub_5A3BA`, and `sub_5AD68` explicitly test or clear `0x10`.
- These routines therefore concern bit2/bit4 or preserve the whole byte; they do not establish a read/test/use of bit3. In particular, the apparent downstream consumers previously listed from the same byte are **not** proven consumers of the bit3 written by `sub_5AD0E`.
- Within this bounded xref, no separate bit3 test/read consumer is identified. This is not a claim that every computed, copied, DMA, or unindexed access across the entire ROM has been exhaustively excluded.

**Updated stop boundary:** `FFFF1D18 -> sub_5AD0E -> FFFF1DB6.bit3` is a proven internal status write. Its downstream bit3 consumer is presently unlocated. The adjacent bit4 family has its own consumers and must remain separate. Neither bit family currently supplies a demonstrated edge into `FFFF1992/FFFF85CB/ATU-II` or final coil timing.


## 2026-12-25 FFFF1DB6.bit4 consumer follow-through — separate state branches

**Disposition:** RECORD_ONLY / bounded pinned Stage-16 instruction trace. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration, or closed-WO changes.

### sub_5AD68 — FFFF1DD1 is local to this routine

- With GBR=FFFF1D99, sub_5AD68 reads FFFF1DD1 and tests FFFF1DB6.bit4.
- If bit4 is clear, it initializes FFFF1E7C+0x2C to IVECT1. If bit4 is set, the routine may copy ROM byte 0x8DB2 into FFFF1E7C+0x2C when FFFF3628+6.bit2 is set and FFFF1E0B.bit0 is clear; otherwise it clears FFFFDD1.bit2 in the working byte.
- It then conditionally sets/clears bit3 based on FFFF3628+6.bit2, and reconciles bit4 against the selected FFFF1E7C+0x2C value. It writes FFFF1DD1 within the same routine.
- The pinned listing's code references to FFFF1DD1 are confined to this routine (reads/writes at 0x5AD6E, 0x5ADA8, 0x5ADC2, 0x5ADC8, 0x5ADE2). No external reader is established. Do not treat FFFF1DD1 as a demonstrated spark/timer hand-off.

### sub_5A3BA -> FFFF1D7C.bit5 -> sub_48024

- sub_5A3BA runs in the sub_5BD7C state pass at 0x5BF34. It conditionally sets or clears only mask 0x20 in FFFF1D7C after checking 0x8CCC+7.bit7, 0x8B0E.bit0, 0x87C8 bits7/6, FFFF861A+4.bit3, FFFF35CB+4.bit3, FFFF3628+6.bit2, and FFFF1DB6.bit4. The bit5 result is therefore a gated state flag, not a direct timing value.
- sub_48024 tests FFFF1D7C.bit5 at 0x48032. The flag selects between two pairs of UWORD thresholds from ROM 0x95D6 (offsets 0/8 versus 6/0xE); subsequent comparisons update FFFF1DFD bits and return a Boolean derived from FFFF1DFD.bit6.
- Its caller sub_47B5C at 0x47B8A ORs that Boolean into an aggregate status byte/register (r14), alongside results from several sibling subroutines. This is a validation/status aggregation path. It is not a demonstrated write into FFFF1992, FFFF85CB, or ATU-II timer programming.
- Thus FFFF1D7C.bit5 has a real downstream consumer, but the traced consumer is a threshold/status check. The flag's physical meaning remains unresolved.

### Other bit4 consumers — bounded outcomes

- sub_5A160: FFFF1DB6.bit4 gates the ROM UWORD 0x97D2 write to FFFF20D0 (FFFF20CA+6), then the same routine reads that word at 0x5A1E6. Its conditional effect on FFFF1DCB.bit5 is resolved in the 2026-12-25 follow-through below; a separate initialization/record-preparation write to the same slot occurs at 0x28F0A.
- sub_5A2B4: when bit4 is set and its additional FFFF3628+6.bit2 / FFFF1E0C.bit7 gates pass, it sets FFFF1D7C.bit6 and writes ROM byte 0x8F15 to FFFF1F9A+0xF2. Its subsequent local logic tests that slot and can set/clear bit5 in FFFF1DE3. This is distinct from FFFF1D7C.bit5. The FFFF1F9A+0xF2 slot is also read by sub_48B9C under a FFFF1D7C.bit6 gate, where it participates in a bounded local threshold adjustment; no terminal timing sink is shown.
- sub_5AD68: the FFFF1DD1 / FFFF1E7C+0x2C state behavior above is confined to that routine on the direct-symbol references examined.

### Stop boundary

The bit4 family has consequential effects on internal defaults, state flags, a table-like RAM slot and a status-aggregation routine. These traces do not establish that any of those outputs feed the proven FFFF1992 -> FFFF85CB -> sub_27720 -> ATU-II timer path. Keep the FFFF1DB6.bit3 consumer gap separate and open. Preserve the existing calibration labels and classifications; no downgrade or semantic promotion is justified.

**Sources:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO65118 RAM xref; WO65120 call summary; WO65116 GBR map; existing WO90274 target-path ledger.


## 2026-12-25 FFFF1DE3.bit5 and FFFF20D0 consumer trace

**Disposition:** RECORD_ONLY / bounded target trace using the pinned Stage-16 listing and corrected WO65803 RAM xref. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration, or closed-WO changes.

### FFFF1DE3.bit5 — sub_47DBC consumer found

- The corrected WO65803 xref confirms the direct access sequence: sub_5A2B4 reads/writes/tests FFFF1DE3 at 0x5A2C0/0x5A32E/0x5A330; sub_47DBC reads it at 0x47DC2 and can clear bit5 at 0x47DF0. sub_47B5C calls sub_47DBC at 0x47B6A.
- In sub_47DBC, bit5 set returns immediately. With bit5 clear, the calculation proceeds only when FFFF1D91.bit1 is set and FFFF1D86.bit1 is clear; the opposite states return without the calculation.
- On the calculation path, it reads ROM byte 0x8F15 and U8[FFFF1F9A+0xED] (= U8[FFFF2087]), subtracts the latter from the former, then writes the low byte through base FFFF1054 at offset 0x63C: destination FFFF1690. It then clears FFFF1DE3.bit5 while preserving the other bits.
- sub_5A2B4's set branch can seed FFFF1F9A+0xED with ROM byte 0x8F15 when it sets FFFF1DE3.bit5; that same bit5 then suppresses the sub_47DBC calculation. The clear-bit branch can therefore represent the alternate calculation path, but the actual runtime/history of the RAM slot is not established.
- FFFF1690 has no direct-symbol reader in the pinned listing. The unresolved/indexed xref does not resolve a consumer for this exact computed destination. Leave its next reader and all physical units/semantics OPEN; do not identify the result as spark advance or a timing trim.

### FFFF20D0 — conditional input to FFFF1DCB.bit5

- The corrected WO65803 xref confirms two UWORD writes to FFFF20D0: PC 0x5A17A in sub_5A160, and PC 0x28F0A in the larger sub_28C36/record-preparation block. Both source ROM UWORD 0x97D2. The only corrected-xref read is PC 0x5A1E6 in sub_5A160.
- In sub_5A160, FFFF1DB6.bit4 is copied into r4 (mask value 0 or 0x10). If bit4 is clear, the routine writes ROM[0x97D2] to FFFF20D0 and r4 remains zero; the later r4==0 test rejects the FFFF1DCB.bit5 set path regardless of the word value. If bit4 is set, r4 is nonzero; when FFFF8613+2.bit4 is set, the 20D0 read is bypassed, and when that status bit is clear the word is read. A nonzero FFFF20D0 takes the clear path; zero permits the remaining enable gates to decide whether FFFF1DCB.bit5 is set.
- Therefore FFFF20D0 is a conditional suppressor of the FFFF1DCB.bit5 set path only for the combination FFFF1DB6.bit4=1 and FFFF8613+2.bit4=0. It is not a general-purpose or unconditional timing input. The target ROM value at 0x97D2 has not been promoted to a named calibration/threshold semantic here.

### FFFF1DCB.bit5 — downstream status consumers

- The corrected WO65803 xref shows the target-side access set: sub_5A160 reads/writes it; sub_5BA8A reads/writes it; sub_5ACE0, sub_5AFF2, sub_5B772, sub_B2300, sub_B263C, and sub_B360A read/test it.
- sub_5AFF2 uses bit5 to gate whether FFFF1D86.bit3 may be set; when bit5 is set it takes the clear-bit3 path. sub_5B772 branches on bit5 and updates other status fields plus local FFFF1054-based words (including offsets 0x494/0x496 and nearby fields). sub_5BA8A re-evaluates/writes bit5 and uses the resulting state to select later FFFF1DE0.bit1 and local word-update paths. These are consequential internal state/record effects, but their outputs have not been joined to the final timing scheduler.
- sub_5ACE0 also tests bit5, but the conditional branches reconverge on the same fixed zero store to FFFF1C78+5 (= FFFF1C7D); bit5 does not change that routine's stored result on the traced paths.
- ISR-side paths copy the source status into other record flags: sub_B2300 uses FFFF1DCB.bit5 to set/clear FFFF302F.bit7; sub_B263C uses it to set/clear FFFF302F.bit0. sub_B360A has another bit5 test in a dynamic record-processing path; its downstream field is not assigned here. FFFF302F remains a shared record byte, not exclusive ignition provenance.
- None of these traced consumers or outputs establishes an edge to FFFF1992, FFFF85CB, or ATU-II timer programming. Keep this state network separate from the proven terminal timing path.

**Coverage boundary:** the corrected WO65803 xref is used for fixed/effective RAM accesses; dynamic/indexed/callback reads beyond those resolved rows remain open. Sources: pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO65803 corrected xref blob 2e7771338842e6700874ca00bfafea5fe8f1ceee; WO65116 GBR map; WO65120 call summary.


## 2026-12-25 FFFF1690 / FFFF1D86.bit3 / FFFF1DE0.bit1 follow-through

**Disposition:** RECORD_ONLY / bounded Stage-16 instruction and RAM-xref reconciliation. WO90274 remains IN_PROGRESS. No calibration/XML/ROM changes.

### FFFF1690 — effective writer address resolved; consumer still open

- sub_47DBC loads UWORD 0x063C at PC 0x47DE2, computes r6 = ROM[0x8F15] - U8[FFFF1F9A+0xED], loads base FFFF1054 at 0x47DE8, and stores byte r6 at 0x47DEA. Therefore the actual destination is FFFF1054+0x063C = FFFF1690.
- WO65118 unresolved xref row for PC 0x47DEA is index_not_provable with base FFFF1054. The pinned instruction window resolves the index operand directly to 0x063C, so the writer EA is now proven despite the older unresolved label.
- Neither WO65803 corrected fixed/effective xref nor the WO65118 unresolved-site index identifies a read of FFFF1690. This is a bounded index inventory result, not a global negative against DMA/copy/callback or other unindexed accesses. No consumer, unit, or physical meaning is assigned. Keep FFFF1690 OPEN.

### FFFF1D86.bit3 — producer and state-machine consumer

- sub_5AFF2 reads the FFFF1D86 byte at 0x5B016, derives its candidate status from the bit3 test at 0x5B01A–0x5B01C plus other local gates, and writes the byte back at 0x5B112. The bit3 set path is 0x5B108–0x5B10C; the clear path is 0x5B10E–0x5B110.
- sub_5AACA reads FFFF1D86 at 0x5ABB0 and tests mask 0x08 at 0x5ABB2. This bit participates in selecting the alternate query-preparation branch alongside FFFF1D91.bit3. The paths reconverge before the common reciprocal lookup pair already traced (0x0E2ED/0x0DE6E), with downstream internal state including FFFF1D18 and the FFFF1DB6.bit3 update chain.
- Thus FFFF1D86.bit3 is a genuine control input to the internal reciprocal/state routine. This still does not establish a direct write into FFFF1992, FFFF85CB, or ATU-II timer programming. Keep separate from base/final spark timing.

### FFFF1DE0.bit1 — same-routine state gate; other byte bits are distinct

- sub_5BA8A updates FFFF1DE0 at 0x5BC0E, sets or clears mask 0x02 at 0x5BC32/0x5BC38, then tests that same bit at 0x5BC3E. If bit1 is set, the routine continues into the FFFF1D52 / FFFF1054-based bounded word calculation; if clear, it exits that branch at 0x5BCA4.
- Other xref entries for FFFF1DE0 must not be mistaken for bit1 consumers: sub_40790 tests mask 0x10, sub_A8736 tests mask 0x20, and sub_68C28 has a computed byte access. Their exact bit1 dependence is not established by the cited accesses. The downstream consumer set for bit1 beyond sub_5BA8A remains open.
- This gives bit1 an internal state-gating role within sub_5BA8A, not an independently identified calibration input or terminal timing sink.

**Boundary:** The current evidence extends the internal state/control graph, but no new terminal timing join is established. Preserve all existing XML labels and classifications. Sources: pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO65118 unresolved xref blob 9561c1abb75e213815a2efaab115e1ecf945930b; WO65803 corrected xref blob 2e7771338842e6700874ca00bfafea5fe8f1ceee; WO90274.


## 2026-12-25 — FFFF1DB6.bit3 downstream reader found in sub_79A78

**Disposition:** bounded target instruction trace; additive correction to the earlier “bit3 consumer not located” stop. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration, or closed-WO changes.

### Effective address and branch

- WO65118 contains a register-indexed read at PC 0x79B7A in sub_79A78: `mov.b @(r0,r6),r0`, base FFFF1D99. The pinned listing resolves the index: PC 0x79B76 loads FFFF1D99 into r6 and PC 0x79B78 loads 0x1D into r0. Therefore the effective read at 0x79B7A is exactly FFFF1D99+0x1D = FFFF1DB6.
- PC 0x79B7C tests mask 0x08, i.e. FFFF1DB6.bit3. SH-2 T semantics matter: T=1 when the masked result is zero, and the following `BT loc_79B90` at 0x79B7E branches on T=1. Thus **bit3 clear** skips the conditional block; **bit3 set** falls through it.
- sub_79A78 establishes GBR=FFFF34B0 at 0x79A84. On the bit3-set path, it loads ROM byte 0x8DC5 and stores it at FFFF38DF+0x113 = FFFF39F2 (0x79B80–0x79B88), then sets mask 0x01 at GBR+0xA0 = FFFF3550.bit0 (0x79B8A–0x79B8E).
- The earlier independent branch at 0x79B66–0x79B74 can also write ROM[0x8DC5] to the same FFFF39F2 slot and set FFFF3550.bit1, under its own FFFF99E8.bit5 gate (the byte is FFFF99EA.bit5 copied into the FFFF99E8 snapshot). Do not attribute that bit1 write to FFFF1DB6.bit3; the bit3-controlled write is the later, distinct bit0 path.

### First consequential continuation

- The same routine later reads FFFF39F2 again at 0x79CEC and tests it at 0x79CEE. A nonzero value branches to loc_79CF8; zero falls through loc_79CF2, which ANDs 0xF0 into FFFF3550, clearing its low nibble while preserving the high nibble.
- Therefore FFFF1DB6.bit3 is not an isolated status flag: when set, it causes a ROM-byte seed into a record slot and sets FFFF3550.bit0; that record slot is then tested later in the same routine to select the final local state/flag path. The byte's exact runtime payload and any cross-function consumers of FFFF39F2 / FFFF3550.bit0 are not established here.
- WO65118's other resolved FFFF3550 reads at 0x78D34 and 0x790AE test masks 0x20 and 0x10, respectively; they are not bit0 consumers. No terminal timing sink is identified by this continuation.

### Updated chain and boundary

The previously established `U16[FFFF1D18] != 0 -> FFFF1DB6.bit3=1` writer at sub_5AD0E now has a direct target reader: `FFFF1DB6.bit3 -> sub_79A78 -> conditional FFFF39F2 seed / FFFF3550.bit0 -> same-routine FFFF39F2 test`. This supersedes the earlier bounded stop that no bit3 consumer had been located. The WO65118 xref did contain the 0x79B7A indexed row; its bit dependency was not apparent until the pinned instructions resolved the index and following TST.

The 0x092DC=0xFFFF threshold still forces zero on its enabled subtraction path, but earlier gates can bypass that threshold path and an alternate ROM-derived fallback exists. Do not infer that FFFF1DB6.bit3 is globally forced clear in the target.

This closes the first bit3 consumer gap only. The cross-function use of FFFF39F2 and FFFF3550.bit0, and any relationship to FFFF1992 / FFFF85CB / ATU-II timing, remain open. Preserve all current XML labels and calibration classifications.

**Sources:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO65118 RAM xref; WO65116 GBR map (sub_79A78 GBR=FFFF34B0); WO65120 call summary; WO90274.


## 2026-12-25 — FFFF39F2 / FFFF3550.bit0 cross-function consumer check

**Disposition:** bounded indexed-xref follow-through; no effective-address promotion. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration, or closed-WO changes.

### FFFF39F2 — one cross-function indexed-read candidate, not yet resolved

- The WO65118 unresolved-access inventory contains a read at PC 0x83550 in sub_831DC: `mov.b @(r0,r7), r2`, with base FFFF38DF and an unresolved register index. This is a plausible read of the FFFF38DF record region, but the current evidence does **not** resolve r0 to 0x113. Therefore it is not yet a proven read of FFFF39F2 and must not be counted as a confirmed consumer.
- The same function has other unresolved indexed reads through base FFFF38DF at 0x83260, 0x8348A, 0x834AC and 0x8352C. The 0x83550 candidate sits in the same sub_831DC routine already known from WO90224 to process indexed endpoint/state data and update FFFF9994 / FFFF18FC; that broader context does not prove this specific record slot is read.
- WO65118 and the corrected WO65803 resolved xref contain no fixed/effective-address read of FFFF39F2. The 0x83550 candidate remains the concrete next instruction window to resolve; inspect the live values/definitions of r0 and r7 immediately before it and follow the loaded r2 value to its first branch/store/return consumer.
- Related-family caution: WO64830 documents FFFF39F0/FFFF39F1 zero/nonzero checks and further state/counter effects. Those are adjacent record slots, not proof that FFFF39F2 has the same semantics or that its payload is consumed by the same routines.

### FFFF3550.bit0 — no proven downstream reader yet

- The corrected WO65803 fixed/effective xref lists two reads of FFFF3550, both in sub_77608: PC 0x78D34 tests mask 0x20 and PC 0x790AE tests mask 0x10. Neither reads/tests bit0. The previously established sub_79A78 write sets bit0; no fixed/effective bit0 consumer is established by this xref.
- The unresolved index inventory has many computed accesses based on FFFF34C1, but none has been resolved here to effective address FFFF3550. Those candidates are not evidence of bit0 use until the index and tested mask are proven.
- Consequently, the current supported chain stops at: FFFF1DB6.bit3 -> sub_79A78 -> conditional FFFF39F2 seed and FFFF3550.bit0 set -> same-routine FFFF39F2 test. Cross-function FFFF39F2 use and downstream FFFF3550.bit0 use remain OPEN.

### Timing boundary

No new edge reaches FFFF1992, FFFF85CB, sub_27720, or ATU-II timer programming. This branch remains an internal record/status path of unresolved physical purpose; do not classify it as spark timing or downgrade any existing ignition/GOV definition.

**Sources:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO65118 unresolved xref blob 9561c1abb75e213815a2efaab115e1ecf945930b; WO65803 corrected xref blob 2e7771338842e6700874ca00bfafea5fe8f1ceee; WO90224; WO64830; WO65116; WO90274.


## 2026-12-25 correction and completed local trace — FFFF39F2 / FFFF3550.bit0

### Correction: the sub_831DC@0x83550 candidate is definitively NOT FFFF39F2

The pinned Stage-16 listing resolves the instruction sequence directly:

- 0x8354A loads r7 = FFFF38DF.
- 0x8354C loads r0 = -20 (0xEC); 0x8354E executes EXTU.B r0,r0, making r0 = 0xEC.
- 0x83550 reads FFFF38DF + 0xEC = **FFFF39CB**, not FFFF39F2 (which would require offset 0x113).
- 0x83552 tests that FFFF39CB byte and 0x83554 branches on nonzero. This is a local gate; r2 is not the FFFF39F2 payload.

Therefore the prior IGN-GOV-39F2-INDEXED-CANDIDATE interpretation at 0x83550 is superseded. Do not carry it as a possible FFFF39F2 consumer. The other indexed reads in sub_831DC remain separate offsets: 0x8352C uses 0xF5 -> FFFF39D4; 0x83572 uses 0x17 -> FFFF38F6.

### Actual FFFF39F2 write/read behavior inside sub_79A78

- FFFF39F2 is the byte at FFFF38DF + 0x113.
- sub_79A78 writes ROM byte 0x8DC5 to that exact slot at 0x79B10, 0x79B3E, 0x79B6E and 0x79B88 under separate state conditions. These writes also set distinct bits 3, 2, 1 or 0 in the local GBR byte at FFFF3550 (GBR=FFFF34B0, offset 0xA0).
- The bit0 write is specifically at 0x79B8E, following the FFFF1DB6.bit3 test at 0x79B7A–0x79B7E. With bit3 set, the routine writes ROM[0x8DC5] to FFFF39F2 and ORs bit0 into FFFF3550.
- Later in the same routine, 0x79CE8–0x79CF6 reads FFFF39F2 using offset 0x113. If that byte is zero, it ANDs FFFF3550 with 0xF0, clearing the low nibble (including bit0). If nonzero, the branch skips that clear.

Thus FFFF39F2 is a same-routine state byte whose zero/nonzero value gates preservation of the low nibble of FFFF3550. FFFF3550.bit0 is set by the FFFF1DB6.bit3-conditioned branch, but can be cleared by the later FFFF39F2 zero check. This is a proven local feedback relationship, not a separate downstream consumer in another function.

### Cross-function boundary and timing

- The corrected WO65803 fixed/effective xref shows FFFF3550 reads at 0x78D34 (bit5) and 0x790AE (bit4) only; neither is a bit0 read. No separate fixed/effective FFFF39F2 reader is established.
- The 0x83550 sub_831DC read is FFFF39CB and is removed from the FFFF39F2 candidate list. Dynamic/copy/indirect access coverage is still bounded by the existing xref methodology; no claim of absolute absence is made.
- No edge from this local state relationship reaches FFFF1992, FFFF85CB, sub_27720 or ATU-II timer programming. Physical purpose remains unresolved. No ignition/GOV classification is downgraded; no XML, ROM, LST, A2L, calibration or closed-WO changes.

**Evidence:** pinned Stage-16 listing SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549, especially 0x79B04–0x79B8E, 0x79CE8–0x79CF6 and 0x8354A–0x83554; WO65803 corrected xref blob 2e7771338842e6700874ca00bfafea5fe8f1ceee; WO90274.


## 2026-12-25 — ROM[0x8DC5] source identity and four FFFF39F2 seeding gates

**Disposition:** target-byte identity and all four local store conditions resolved from the pinned Stage-16 listing. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration, or closed-WO changes.

### Source byte and its A2L identity

- `off_79D1C` at 0x79D1C contains pointer value 0x00008DC5 and is annotated `byte_8DC4+1`. The target listing data at `byte_8DC4` is `FF 64 00`; therefore **ROM[0x8DC5] = 0x64 = 100**.
- `EVIDENCE/EL19A_scalar_alignment.tsv` maps `mTMFD2` (donor address 0x8C46) to EL19A address 0x8DC5, with EL19A raw value 100 and donor value 100, Tier A. The aligned A2L fragment names it **“Misfire judgement cancellation delay”**, uint8, units ms, expression `x*0.1`; its decoded scalar value is therefore 10.0 ms.
- The same byte is also used as a seed for related record slots: sub_784E0 stores it at FFFF38DF+0x100 (=FFFF39DF), +0x112 (=FFFF39F1), and +0x111 (=FFFF39F0) before calling sub_79A78; other paths at 0x7AA20 and 0x7AADA seed FFFF39F1 and FFFF39F0.
- **Scope qualification:** the A2L identity describes the source calibration scalar. In sub_79A78, the byte is copied unchanged into FFFF39F2; the later local use at 0x79CEC is only a zero/nonzero test. No 10 ms countdown, elapsed-time arithmetic, or physical misfire endpoint is demonstrated by this local path. Do not infer that the whole sub_79A78 routine is a misfire-timer routine from the scalar name alone.

### The four FFFF39F2 write gates

All four stores write the same `ROM[0x8DC5] = 0x64` to `FFFF38DF+0x113 = FFFF39F2`. Each then ORs a different bit into `GBR+0xA0 = FFFF3550` (GBR is FFFF34B0).

1. **0x79B10 — bit3 / FFFF3550.bit3.** The preceding code forms `q` from `u = U8[FFFF9860+0x5E]`: if u >= 0x80, q=u; if 1 <= u <= 0x7F, q=0x100-u; if u=0, q=1. The store is reached when q >= r6. The selected r6 comes from ROM[0x893F] or ROM[0x8940]. On this target both bytes are 0x8E, so the numeric condition is simply **q >= 0x8E**. Selection still has side effects: FFFF99F0.bit6 set writes ROM[0x84D9] to FFFF363C+0x12 (=FFFF364E) and selects the fallback; otherwise a nonzero FFFF364E or FFFF84BA < ROM[0x8ED7] (0x46) also selects the fallback. The alternate path selects 0x893F, but the two threshold bytes are equal at 0x8E.
2. **0x79B3E — bit2 / FFFF3550.bit2.** Writes when **FFFF860B.bit3 differs from FFFF860F.bit3**. These are the two bit3 tests from the bytes loaded at 0x79B1A and 0x79B26.
3. **0x79B6E — bit1 / FFFF3550.bit1.** Writes when **FFFF860B.bit7 differs from FFFF860F.bit7**, or when those bit7 states are equal and **FFFF99E8.bit5 is set**. The FFFF99E8 read is the byte at offset +1 from the FFFF99E7 base loaded at 0x79B5E.
4. **0x79B88 — bit0 / FFFF3550.bit0.** Writes when **FFFF1DB6.bit3 is set**. The preceding TST #8 / BT sequence at 0x79B7C–0x79B7E branches around this store when bit3 is clear.

### Local consequence and boundary

- After the four conditional writes, 0x79CEC reads FFFF39F2 and tests only zero/nonzero. A zero value reaches 0x79CF2–0x79CF6 and clears the low nibble of FFFF3550 with mask 0xF0; a nonzero value skips that clear. Since every identified seed writes 0x64, a seed is nonzero; this local branch does not evaluate the 10.0 ms scaled value.
- **PC correction:** 0x79B0E loads the word offset 0x113; the actual first `mov.b r2,@(r0,r4)` store is at **0x79B10**. The other store PCs are 0x79B3E, 0x79B6E, and 0x79B88.
- The four writes and local zero/nonzero feedback are proven. Cross-function/dynamic use of FFFF39F2, the downstream meaning of FFFF3550 low-nibble flags, and any join to FFFF1992 / FFFF85CB / ATU-II timing remain open. No ignition/GOV classification is downgraded.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549 (especially 0x8DC4–0x8DC6, 0x8938–0x8940, 0x8ED7, 0x784E0–0x784F8, 0x79A78–0x79CF6, 0x7AA20 and 0x7AADA); `EVIDENCE/EL19A_scalar_alignment.tsv` SHA 0862519bb733b5cd287d46560ccc8631f1449e18; `EVIDENCE/EL19A_scalars_A2L_aligned_v2_fragment.xml` SHA 0470fdf4aa7be2022843c345013c9a84918d185f; WO65118; WO65116; WO65803 corrected xref blob 2e7771338842e6700874ca00bfafea5fe8f1ceee; WO90274.


## 2026-12-25 — FFFF39F2 call gate into sub_7A204 and counter-state processing

**Disposition:** the FFFF39F2 consumer trace advances beyond the final cleanup test. A nonzero FFFF39F2 value gates a call to sub_7A204, which updates bounded internal counters in FFFFA378. The scalar is still not used as a numeric delay/count. WO90274 remains IN_PROGRESS.

### Newly resolved FFFF39F2 read at 0x79C84

- After the preceding internal threshold/counter work in sub_79A78, PC 0x79C84 reloads base FFFF38DF and PC 0x79C86 loads index 0x113; PC 0x79C88 reads **FFFF39F2**.
- sub_79A78 loaded the incoming `U8[FFFF34B7]` into r0 at 0x79A88 and saved it in r12 at 0x79A8C. At 0x79C84–0x79C8A it tests FFFF39F2; the delay-slot instruction at 0x79C8E restores r12 to r0 before either branch path.
- On the nonzero path, `or #0x10,r0` at 0x79C90 sets bit4, then BSR sub_7A204 at 0x79C92 executes its delay-slot store at 0x79C94 **before entering the helper**. The store writes `r12 | 0x10` to `FFFF34B7` (GBR+7). On the zero path, 0x79CAA applies `and #0xEF,r0` and 0x79CAC writes `r12 & 0xEF` to the same byte. Thus this sub_79A78 path sets/clears bit4 and preserves the other bits, including bit6; 0x79C94 does not capture a helper return value.
- The caller's `or #0x10,r0` is not established as a helper argument: sub_7A204 reloads `FFFF34C1+0x8F` into r0 at entry (0x7A20A–0x7A210). A separate bit6 update path exists in sub_93122 (stores FFFF34B7 at 0x931F0); its input/meaning is not joined to the FFFFA378 counter family.

### sub_7A204 bounded effect

- The helper reads U8[FFFF34C1+0x8F], tests bit3 at 0x7A212, and uses that byte as a local selector for its counter-update groups.
- It updates longword counter slots under base FFFFA378, including offsets 0xCB8, 0xCBC, 0xCCC, 0xCD0, 0xCC0, 0xCD4 and 0xCC4; additional branches update 0xCD8 and 0xCC8. These are saturating additions: it computes a step through sub_21BE4 using U16[FFFF859C+0xA] multiplied by 25 and divisor argument 0x60, adds the resulting value when the unsigned addition will not overflow, otherwise stores 0xFFFFFFFF.
- The update groups are separately gated by the saved selector byte and by U8[FFFF84B4+6] compared with 0x32 (50). The helper is therefore a bounded internal counter/rate-state updater, not a direct timing-register writer. The physical meanings/units of these counters and the helper's returned status byte are not assigned here.
- sub_79A78's later 0x79CEC–0x79CF6 read remains a second FFFF39F2 zero/nonzero test; zero clears FFFF3550 low nibble. The nonzero call gate and final nibble-clear test are distinct uses.

### Sibling-slot comparison and stop boundary

- In sub_79A78, FFFF39F1 (offset 0x112) is tested at 0x79BB4–0x79BB8 and FFFF39F0 (offset 0x111) at 0x79BBE–0x79BC4. A nonzero sibling byte exits to loc_79CCA; both zero are required to proceed through the later record/counter qualification. These checks are separate from the FFFF39F2 call gate at 0x79C84.
- Elsewhere, sub_780xx has zero/nonzero checks of offsets 0x111 and 0x112 at 0x780CC, 0x780DC and further related windows; this supports status-gate use for the sibling slots only. It does not establish a cross-function read of offset 0x113.
- The current pinned-LST pass establishes FFFF39F2 reads at 0x79C84 and 0x79CEC, both inside sub_79A78. No separate cross-function FFFF39F2 read or direct FFFF3550.bit0 consumer is established. The new consequence is a **cross-function call triggered by the same-routine read**, not a direct helper read of FFFF39F2.
- No link to FFFF1992, FFFF85CB, sub_27720, ATU-II, spark advance or coil output. The 10.0 ms A2L scaling is not applied in this path; the raw 0x64 acts as a nonzero enable value in the observed logic. Do not relabel this as a 10 ms timer or downgrade any existing ignition/GOV classifications.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; sub_79A78 PCs 0x79BB0–0x79CF6; sub_7A204 PCs 0x7A204–0x7A47C; WO64830 sibling-slot evidence; WO90274.


## 2026-12-25 — FFFFA378 accumulator family: saturation gate and bounded consumers

**Disposition:** the FFFF39F2-gated helper's FFFFA378 writes are now resolved as a small saturating accumulator family. Direct literal-offset references in the pinned listing are confined to sub_79A78 and sub_7A204; no independent reader or physical diagnostic/actuator sink is established. Dynamic/indirect consumers remain outside this bounded result. WO90274 remains IN_PROGRESS.

### Accumulator group and update behavior

- The nine U32 slots are `FFFFA378+0xCB8`, `+0xCBC`, `+0xCC0`, `+0xCC4`, `+0xCC8`, `+0xCCC`, `+0xCD0`, `+0xCD4`, and `+0xCD8`.
- In sub_79A78, when FFFF864A.bit6 is clear, the routine checks all nine slots against `0xFFFFFFFF`. Any already-saturated slot branches to the common FFFF39F2 gate at 0x79C84. If none is saturated, it calculates the step from `U16[FFFF859C+0xA] * 0x19` through sub_21BE4 with divisor argument 0x60, and saturating-adds that step to the +0xCB8 slot (0x79C6A–0x79C82). FFFF864A.bit6 set bypasses this preflight/update and proceeds to the same FFFF39F2 gate.
- The nonzero FFFF39F2 branch at 0x79C84–0x79C94 calls sub_7A204. That helper updates the remaining slots in selector/temperature-gated groups, with each add clamped to `0xFFFFFFFF` on overflow. The repeated pairings are CB8/CCC, CBC/CD0, CC0, CC4, CD4, CD8/CC8, with group selection also influenced by U8[FFFF34C1+0x8F] and U8[FFFF84B4+6] compared against 0x32. The exact per-branch slot sequence remains as shown in the pinned listing; do not assign physical meanings to individual slots.
- The shared increment source remains `sub_21BE4(25 * U16[FFFF859C+0xA], 0x60)`. The `mTMFD2` raw value 0x64 is not used as an increment, multiplier, divisor or elapsed-time quantity; it only gates the call from sub_79A78.

### Consumer search and boundary

- A targeted exact-literal scan for the nine offsets (CB8, CBC, CC0, CC4, CC8, CCC, CD0, CD4, CD8) finds the code references in sub_79A78 and sub_7A204. Other matches are data words/tables or the associated offset literals. No additional instruction-level direct reader of this exact counter family was found in the pinned Stage-16 listing.
- This does **not** prove the slots have no consumers: accesses through copied structures, pointer arithmetic, block transfers, or dynamic indices may not appear as those exact literals. The global FFFFA378 base is used widely elsewhere, but that fact alone does not identify these nine slots as consumers.
- Current supported interpretation: internal saturating accumulators with a group-completion/saturation gate. Their units, semantic names, persistence/reporting destination, and physical/diagnostic meaning remain unknown. Do not call them milliseconds, misfire counts, or ignition retard accumulators without independent evidence.
- No direct join to FFFF1992, FFFF85CB, sub_27720, ATU-II, spark advance or coil output. No XML or calibration label changes.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; sub_79A78 0x79BE0–0x79CF6; sub_7A204 0x7A204–0x7A47C; exact-offset search for CB8/CBC/CC0/CC4/CC8/CCC/CD0/CD4/CD8; WO90274.


## 2026-12-25 correction — FFFF3550 selector is consumed by sub_7A204

**This supersedes the earlier bounded conclusion that FFFF3550.bit0 had no downstream reader.** The earlier WO65803 fixed/effective xref found only the bit5/bit4 readers in sub_77608; it did not capture this computed indexed read through FFFF34C1.

### Effective address and direct bit consumers

- At sub_7A204 entry, 0x7A20A loads base FFFF34C1; 0x7A20C–0x7A20E forms index 0x8F; 0x7A210 reads the byte at FFFF34C1+0x8F = **FFFF3550** and saves it to the stack.
- The helper then tests each low-nibble bit as a branch mask:
  - 0x7A212 tests bit3; set branches to 0x7A2A0, skipping update group 1.
  - 0x7A2A2 tests bit2; set branches to 0x7A342, skipping update group 2.
  - 0x7A344 tests bit1; set branches to 0x7A3E8, skipping update group 3.
  - 0x7A3EA tests bit0; set branches to 0x7A476, skipping update group 4.
- Therefore **all four FFFF3550 low-nibble bits are direct consumers** in sub_7A204. Each set bit suppresses its corresponding counter-update group. This is a cross-function producer/consumer relationship: sub_79A78 sets bits3..0 under the four distinct gates, and the nonzero FFFF39F2 branch calls sub_7A204, which reads and uses those same bits.

### Group correspondence

- Bit3 clear permits group 1: depending on U8[FFFF84B4+6] versus 0x32, update CCC (with CB8 precheck) or CBC (with CB8 precheck).
- Bit2 clear permits group 2: depending on the same threshold, update CC0 or CD0 (with CB8 precheck).
- Bit1 clear permits group 3: update CD4 or CC4 (with CB8 precheck).
- Bit0 clear permits group 4: update CC8 or CD8 (with CB8 precheck).
- The independent sub_79A78 path can also increment CB8 after its all-nine saturation preflight. These are U32 saturating accumulator slots; no physical semantics or units are established.

### Corrected interpretation and boundary

- FFFF3550 is not merely local feedback. It is a four-bit update-suppression selector consumed by sub_7A204. The FFFF39F2 nonzero test gates whether the helper is called; FFFF3550 bits then select which of its four update groups execute.
- This resolves the bit0-consumer gap and supersedes the earlier statements in this report/WO that no downstream FFFF3550.bit0 consumer was established. The fixed/effective xref's bit5/bit4 results remain valid but were incomplete for the computed FFFF34C1+0x8F access.
- The selector/accumulator path still does not establish what the four originating conditions mean physically, what the accumulators measure, or a path to FFFF1992 / FFFF85CB / sub_27720 / ATU-II / spark or coil output. Do not relabel these as misfire counts, elapsed milliseconds, or ignition-retard values.
- The caller's `or #0x10,r0` caveat remains: sub_7A204 overwrites r0 at entry; the actual selector is loaded independently from FFFF3550.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; sub_79A78 0x79B10–0x79CF6; sub_7A204 0x7A20A–0x7A476; WO65118/WO65803 prior bounded xref; WO90274.


## 2026-12-25 — bit3 gate resolved to throttle-position snapshot delta

**Correction:** the second input in sub_34200 is **FFFF8587**, not FFFF8547. The GBR-relative operand at 0x34216 is `dword_8574+0x13-0x8534 = 0x53`; with GBR=FFFF8534 the effective address is FFFF8587.

### Source and snapshot identity

- `U8[FFFF84BD]` is a direct Call-B-derived byte written by sub_65548 at 0x65590. Existing WO65173/WO90316 evidence joins it byte-for-byte to diagnostic PID 0x11 (Throttle Position) and PID 0x45 (Relative Throttle Position). Do not infer an engineering scaling from the raw byte alone.
- At sub_33F66's conditional snapshot path, 0x341CC loads `U8[FFFF84B0+0x0D] = U8[FFFF84BD]`; 0x341E4 writes it to `U8[FFFF8534+0x53] = U8[FFFF8587]`. The same byte is also mirrored to FFFF84B1 and FFFF1957–FFFF195C.
- Snapshot refresh is conditional. In the path through loc_33FF8, the code branches to loc_341CC if `U8[FFFF1E44+0x0D] & 0x14 != 0x14`; otherwise it also branches there if `U8[FFFF3628+6].bit1` is set. Other branches continue through the separate calculation path. This is a conditionally refreshed TPS snapshot, not a second independent sensor input.
- The service body at loc_33F58 calls sub_33F66 and then sub_34200 (0x33F5E), so the delta calculation follows the snapshot/update logic in the same body.

### Delta encoding and selector threshold

- sub_34200 loads `U8[FFFF84BD]` at 0x34212 and `U8[FFFF8587]` at 0x34216, computes current-minus-snapshot at 0x3421C, sign-extends and clamps the signed difference to [-128,+127] at 0x3421E–0x34236, then biases it by -128 and writes the byte to `U8[FFFF9916+0x5E]` at 0x34244.
- sub_20DCE initializes r12=0xF0 at 0x20DEA and later passes r0=r12, r2=FFFF9916, r1=FFFF9860 to sub_2245C at 0x20F46–0x20F48. sub_2245C copies the requested byte range from source r2 to destination r1. Therefore the copied field at `FFFF9860+0x5E` is the encoded delta from `FFFF9916+0x5E`.
- sub_79A78 decodes that byte into q: u>=0x80 => q=u; 1<=u<0x80 => q=0x100-u; u=0 => q=1. For ordinary signed deltas this is `q=0x80+abs(delta)`; the clamped -128 endpoint encodes as zero and takes the special q=1 case.
- The target's selected threshold bytes ROM[0x893F] and ROM[0x8940] are both 0x8E. Consequently the FFFF3550.bit3 producer at 0x79B10 is set when the magnitude of the current-vs-snapshot TPS byte delta is **at least 14 counts**, except for the special -128 endpoint. When set, sub_7A204 treats bit3 as a skip mask and suppresses counter-update group 1.
- This is a **TPS-byte change threshold**, not a rate-per-time calculation: no elapsed-time normalization is applied in this path. Do not label it TPS rate or percentage points.

### Updated interpretation

- The first of the four FFFF3550 suppression bits is now explained as a throttle-position snapshot-delta gate. The other three bit producers remain as previously documented (two FFFF860B/FFFF860F state comparisons and FFFF1DB6.bit3); their physical meanings remain open.
- The temperature selector U8[FFFF84BA] is separately sourced from the AN27/NTC curve/filter/mirror path (WO90248). It is not the same as FFFF84B8, and physical ECT-versus-IAT wiring plus absolute units remain unresolved. sub_7A204 compares this byte against 0x32 to choose the paired counter slot within each enabled group.
- The A2L identity of ROM[0x8DC5] as mTMFD2 (“Misfire judgement cancellation delay”) remains a source-calibration identity. Its raw nonzero value gates the counter helper, which then consumes the TPS-delta selector and AN27-derived NTC byte. This is consistent with a misfire-judgement qualification/cancellation context, but the counter meanings, diagnostic endpoint and final actuator/timing join remain unproven.
- No XML/ROM/LST/A2L/calibration edits and no closed-WO changes.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; sub_33F66 0x33F66–0x341F6; sub_34200 0x34200–0x34244; sub_20DCE 0x20DCE–0x20F48; sub_2245C; WO65173; WO90316; WO90248; WO90274.


## 2026-12-25 — FFFF860B/860F comparisons are snapshot-transition gates

### Exact snapshot order

- In sub_20DCE, 0x20FC4 loads base FFFF860B and 0x20FC8 loads FFFF860F. The routine reads the old byte FFFF860B at 0x20FCC and old adjacent FFFF860C at 0x20FCE, then writes them to FFFF860F and FFFF8610 at 0x20FD0/0x20FD2.
- It then loads FFFF860D at 0x20FD4, reads FFFF860D/FFFF860E at 0x20FD8/0x20FDA, and writes those bytes into FFFF860B/FFFF860C at 0x20FDC/0x20FE0.
- Thus after the refresh: **FFFF860F is the previous FFFF860B snapshot; FFFF860B is refreshed from FFFF860D.** This is a whole-byte snapshot/refresh sequence, not independent bit writers.

### Effect on the two selector producers

- **FFFF3550.bit2 (producer 0x79B3E):** the routine compares the boolean bit3 values of refreshed FFFF860B and previous-snapshot FFFF860F. It sets bit2 on a mismatch. In the context of the copy order, this is a bit3 transition/change detector between the incoming FFFF860D state and the prior FFFF860B state. WO65059's bounded audit found no independent ROM bit3 writer for FFFF860D/860B; this does not exclude an external or indirect dynamic source.
- **FFFF3550.bit1 (producer 0x79B6E):** it sets bit1 when the refreshed and previous-snapshot bit7 values differ, or when they match and FFFF99E8.bit5 is set. Thus bit1 is a bit7 transition gate with an additional status-bit inhibit condition.
- In sub_7A204, set bit2 skips counter group2; set bit1 skips counter group3. Both are therefore update-suppression conditions based on the snapshot comparison/status logic.
- Existing WO65062/WO65059 boundaries remain: the byte copy is proven, but the physical meaning and dynamic origin of source bits (especially FFFF860D.bit3/bit7), and the meaning of FFFF99E8.bit5, are not established. Do not label them transmission range, neutral, coolant, or a particular actuator mode.

### Combined selector status

- bit3: current TPS byte versus conditionally refreshed TPS snapshot; magnitude threshold >=14 counts except signed -128 special endpoint.
- bit2: FFFF860D.bit3 versus previous FFFF860B.bit3 snapshot mismatch.
- bit1: FFFF860D.bit7 versus previous FFFF860B.bit7 mismatch, or equal with FFFF99E8.bit5 set.
- bit0: FFFF1DB6.bit3 internal correction-state flag.
- All four set bits suppress their corresponding sub_7A204 counter-update group. This establishes the four-way update mask, not the physical meaning of the counters or a terminal spark/timing endpoint.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; sub_20DCE 0x20FC4–0x20FE0; sub_79A78 0x79B18–0x79B8E; sub_7A204 0x7A20A–0x7A476; WO65059; WO65062; WO90274.


## 2026-12-25 — FFFF99E8.bit5 is a snapshot of FFFF99EA.bit5

- The pinned listing at sub_20DCE establishes the relevant scalar copy **FFFF99EA -> FFFF99E8**: read source `U8[FFFF99E9+1] = FFFF99EA` at 0x210AA, then write destination `U8[FFFF99E7+1] = FFFF99E8` at 0x210AE. Distinct neighbouring copies in the same block are `FFFF99E8 -> FFFF99EC` (read 0x2109E, write 0x210A4) and `FFFF99E9 -> FFFF99E7` (read 0x210AC, write 0x210B2). Do not attribute 0x210AC/0x210B2 to the EA-to-E8 copy.
- Therefore the additional condition in the FFFF3550.bit1 producer at 0x79B6E is the bit5 state from the FFFF99EA source, observed through its FFFF99E8 snapshot. It is not an independent flag generated by sub_79A78.
- The source FFFF99EA.bit5's physical/software meaning, all writers, and the relative scheduling of sub_20DCE versus the 0x79A78 service path remain unresolved. WO65187's FFFF99E7.bit3 gate investigation is separate; its bit3 result must not be conflated with the bit5 access at FFFF99E8.
- Combined bit1 condition remains: set update-suppression bit1 if refreshed/current FFFF860B.bit7 differs from previous FFFF860F.bit7, OR if those bits match and the snapshotted FFFF99EA.bit5 is set. sub_7A204 consumes bit1 at 0x7A344 to skip group3.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; sub_20DCE PCs 0x210AA–0x210B2; snapshot map EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.json SHA f3ac3693459b9e0804df918298fed0f3ef023166; WO65187; WO90274.


## 2026-12-25 correction — FFFF99EA.bit5 read path and Mode 22 status output

### Source snapshot and writer boundary

- Correction to the preceding snapshot description: `sub_20DCE` reads `FFFF99EA` at 0x210AA and writes it to `FFFF99E8` at 0x210AE. The separate read/write at 0x210AC/0x210B2 is `FFFF99E9 -> FFFF99E7`; 0x2109E/0x210A4 is `FFFF99E8 -> FFFF99EC`.
- The apparent write candidate at 0x2C07A is false: at that PC r6 still equals FFFF8444, so the effective destination is FFFF8445. The FFFF99E9 base is loaded only later at 0x2C07C.
- A confirmed effective write to FFFF99EA occurs in `sub_684DE`: it reads the byte via FFFF99E9+1 at 0x68524 and writes it back at 0x6859A. The preceding branch paths use `AND #0xEF` or `OR #0x10` (0x68592/0x68596), so this writer changes **bit4 only** and preserves bit5. The reviewed direct/effective aliases therefore do not identify a bit5 writer. This is method-bounded, not a universal no-writer claim; dynamic pointers, block copies, DMA or other unreviewed producers remain possible.
- `FFFF99EA.bit5` is read as `U8[FFFF99E8+2]` at 0x2AC46 in sub_2ABE0; the instruction tests mask 0x20. If bit5 is clear, the code ORs 0x08 into the local reason accumulator r12; if set, it does not add that reason bit.

### Mode 22 status output

- sub_2ABE0 stores the assembled reason byte at 0x2AC78 using base `FFFF2150` (loaded into r9 at 0x2AC72) and index `0x8DE` (loaded at 0x2AC74). Effective destination: `FFFF2150+0x8DE = FFFF2A2E`.
- sub_2B054 calls sub_2ABE0 at 0x2B05C. The current `INDEX/consult_mode22_pid_map.tsv` maps CID `0x1302` to FFFF2A2E, with ROM mask 0x0E41F and paired 2-byte parameter metadata. Thus FFFF99EA.bit5 contributes to a **Consult Mode 22 status/reason data item**. The specific condition bit is set in that output byte when FFFF99EA.bit5 is clear. It is not a demonstrated P030x DTC code, MIL command, or spark/coil output.
- The same sub_2ABE0 routine populates neighbouring output bytes FFFF2A2F–FFFF2A32 at indices 0x8DF–0x8E2. The Mode 22 map associates these with CIDs 0x1303, 0x1304, 0x1305 and 0x1301 respectively. Keep the precise per-reason meanings unassigned unless independently resolved.

### DTC and accumulator boundary

- This Mode 22 status output establishes a diagnostic reporting use for FFFF99EA.bit5; it does **not** establish that the FFFFA378+CB8..CD8 accumulator family feeds the output.
- Existing P030x DTC handling uses different FFFFA378 offsets (+0x474 and +0x476) and its own state gates. Same base address is not a def-use edge. No direct reader, copy path or diagnostic sink for the nine CB8..CD8 counters has been established.
- FFFF99EA.bit5 source writer and software/physical meaning remain unresolved. Do not label it a misfire flag solely from mTMFD2/A2L naming or the Mode 22 association.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; sub_20DCE 0x2109E–0x210B2; sub_684DE 0x68520–0x6859A; sub_2ABE0 0x2AC44–0x2AC78; sub_2B054 0x2B054–0x2B05C; `INDEX/consult_mode22_pid_map.tsv` SHA 0a0fe8fd5616fe7535d3bdac2c368cddce77bfa8; WO64830; WO90274.


## 2026-12-25 correction — 0xBE196 word-store candidate resolves outside FFFF99EA

- The apparent word-store at PC 0xBE196 is the RTS delay-slot instruction of `sub_BE166`, but the live base register is **R1=FFFFB2C4**, loaded from `word_BE22E=0xB2C4` at 0xBE166. Therefore `mov.w r0,@(6,r1)` at 0xBE196 writes U16 at **FFFFB2CA**, not FFFF99EA.
- The adjacent `word_BE232=0x99E4` load and GBR=FFFF99E4 setup occur later in the separate routine `loc_BE19C` at 0xBE19E–0xBE1A0; that later base must not be retroactively applied to R1 in sub_BE166.
- The value written at 0xBE196 is the bitwise complement of the lower of U16[FFFF2D2C+0x14A] and U16[ROM 0x959A], after the branch-specific moves at 0xBE186/0xBE18C or 0xBE18E/0xBE192. That value construction belongs to FFFFB2CA and does not establish a source for FFFF99EA.bit5.
- This candidate is excluded. The current bounded source audit still has no demonstrated bit5 writer for FFFF99EA. The confirmed FFFF99EA byte RMW at sub_684DE@0x6859A changes bit4 only, preserving bit5; other dynamic/indirect/external writers remain possible.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; sub_BE166 0xBE166–0xBE198; separate GBR setup at loc_BE19C 0xBE19C–0xBE1A0; WO90274.

## 2026-12-25 — CID 0x1302 six-bit status byte decomposed

- The initial value of local accumulator r12 in sub_2ABE0 is selected at 0x2AC16–0x2AC20: when U8[FFFF8603].bit2 is set, the delay-slot move selects zero; otherwise the routine selects 0x80. This initial 0x80 bit is outside the low-six-bit mask at ROM 0x0E41F (0x3F).
- The routine then ORs the six low output bits from six source predicates: output bit5 when U8[FFFF8602].bit0 is clear (0x2AC28–0x2AC30); bit4 when U8[FFFF860D].bit7 is clear (0x2AC3A–0x2AC42); bit3 when U8[FFFF99EA].bit5 is clear (0x2AC46–0x2AC4E); bit2 when U8[FFFF35BB].bit2 is clear (0x2AC50–0x2AC58); bit1 when U8[FFFF1E3D].bit7 is set (0x2AC5A–0x2AC64); and bit0 when U8[FFFF860D].bit3 is clear (0x2AC66–0x2AC70).
- The assembled byte is stored to FFFF2A2E at 0x2AC78. The ROM mask 0x3F confirms the low six bits as the relevant mask for the paired Mode 22 item; the additional initialization state is bit7 and is outside that mask.
- This makes the CID 0x1302 value a six-condition status/reason bitmap. FFFF99EA.bit5 contributes specifically to output bit3 with inverted polarity (source bit clear -> output bit set). The other five predicates are distinct inputs, not proof of five named fault types. Do not promote the bit to a misfire flag, P030x DTC, MIL command, or ignition/coil signal.
- The FFFF99EA.bit5 writer remains unresolved. The confirmed sub_684DE write at 0x6859A changes bit4 only and preserves bit5; the sub_20DCE snapshot path reads FFFF99EA and copies it to FFFF99E8 without writing a new value to the live byte.
- No link from this status byte or the FFFFA378+0xCB8..+0xCD8 accumulator family to P030x DTC storage or the terminal FFFF1992 -> FFFF85CB -> ATU-II timing path is established. No XML/ROM/LST/A2L/calibration edits; WO90274 remains IN_PROGRESS.

## 2026-12-25 correction — FFFF99EA.bit5 writer found: loc_39EF8 filtered threshold latch

**Disposition:** RECORD_ONLY / pinned-target trace. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L, calibration or closed-WO changes.

- The WO65118 effective-address xref lists the write at PC 0x39F92 under function label `sub_39E7A`. The pinned LST resolves the true code boundary: `sub_39E7A` returns at 0x39EE2 (delay-slot store 0x39EE4); the separate entry `loc_39EF8` begins at 0x39EF8, and the ROM pointer table at 0x21790 contains the address 0x00039EF8. PC 0x39F92 is inside `loc_39EF8`. Use `loc_39EF8` as the writer attribution; retain the xref function-column value only as a bucket-label discrepancy.
- `loc_39EF8` sets GBR=FFFF1860 and reads U8[FFFF18B9] at 0x39F08. Its sole direct xref writer is `sub_B1708` at 0xB1714, which copies a byte from FFFF2F00+0x139 = FFFF3039 into FFFF1860+0x59 = FFFF18B9. The physical meaning/producer of that record byte is not established here.
- When U8[FFFF18B9] equals 0xFF, the special path at 0x39F88–0x39F92 clears bit1 of FFFF1E4D and clears bit5 of FFFF99EA; it bypasses the filter calculation.
- Otherwise, the routine computes a Q8 weighted filter update using prior U16[FFFF1892], input U8[FFFF18B9] and ROM byte 0x89A6 as the coefficient. It writes the updated U16 state to FFFF1892 at 0x39F52 and its high byte to FFFF1890 at 0x39F58.
- The prior FFFF1E4D byte is loaded at 0x39F14. If its bit1 is already set, the routine adds ROM[0x85E4] to the filtered result as a state-dependent hysteresis margin (0x39F5E–0x39F68). It compares the resulting value against ROM[0x85E5] at 0x39F72; at 0x39F76/0x39F78 it sets/clears FFFF1E4D.bit1 accordingly and stores the byte at 0x39F7A.
- It then mirrors the resulting FFFF1E4D.bit1 into FFFF99EA.bit5 at 0x39F7E–0x39F92: if bit1 is clear, TST/BT branches to AND 0xDF and clears bit5; if bit1 is set, the fall-through ORs 0x20 and sets bit5. The 0xFF special path clears both bits, so the same polarity holds there. This is a direct mirror, not an inversion.
- The only exact FFFF99EA byte-write rows in the WO65118 xref are 0x39F92 and 0x6859A. The latter is `sub_684DE`, which modifies bit4 only (AND 0xEF / OR 0x10) and preserves bit5. Thus the target's identified bit5 writer is now located; no universal exclusion of external, dynamic or unindexed writes is claimed.
- `sub_2ABE0` sets CID 0x1302 output bit3 when FFFF99EA.bit5 is clear. Consequently, after `loc_39EF8` updates the mirror, CID 0x1302 bit3 represents the inverse of FFFF1E4D.bit1. The six-bit output remains a composite status/reason byte; no exact physical signal name, DTC/P030x/MIL meaning, or terminal spark/ATU-II/coil link is proven.
- The adjacent FFFF1E4D xref writes in `sub_3E3C0`, `sub_3E448`, `sub_69B24` and `sub_B3924` modify bits0/2, bit0, bit7 and bit4 respectively; they do not establish another bit1 producer. The read at 0x35D5E tests bit6, not bit1. Bit1's direct threshold/hysteresis state role is therefore established within this bounded xref, while unindexed/dynamic/external accesses remain outside its guarantee.
- No connection from this filter latch or CID 0x1302 to FFFFA378+0xCB8..+0xCD8, P030x DTC storage (+0x474/+0x476), or the terminal FFFF1992 -> FFFF85CB -> ATU-II path is established.

**Evidence:** pinned Stage-16 LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO65118 xref SHA 2665ee62669ddcc141c1f659c0a1d4ac2cdaf423; ROM pointer entry 0x21790; `loc_39EF8` 0x39EF8–0x39FA0; `sub_39E7A` 0x39E7A–0x39EE4; `sub_B1708` 0xB1708–0xB1724; `sub_2ABE0` 0x2ABE0–0x2AC78; `sub_684DE` 0x684DE–0x685A4; WO90274.

## 2026-12-25 final close-out — FFFF3039 callback source boundary and ROM filter constants

**Disposition:** RECORD_ONLY / bounded target trace complete for this branch. WO90274 remains IN_PROGRESS for its wider spark/coil and cross-ROM work. No XML, ROM, LST, A2L, calibration or closed-WO changes.

### Input transfer and dispatch

- `callback_process_records_dispatch_30` begins at 0xB01F4. It iterates the callback record table based at FFFF9A66; for each record, it reads bytes [2] and [3] at 0xB0244 / 0xB024E and assembles the 16-bit dispatch key in r5 at 0xB0250–0xB0254.
- When that key equals 0x6000, the compare at 0xB030A–0xB0310 branches to loc_B03BC, which calls sub_B1708 at 0xB03BE.
- sub_B1708 loads base FFFF2F00 and adds constant offset 0x0139, so its register-indirect read at 0xB1710 is exactly U8[FFFF3039]. It copies that byte to FFFF1860+0x59 = FFFF18B9 at 0xB1714.
- Thus the source is a byte in the FFFF2F00 record/buffer area, selected by callback dispatch key 0x6000. The exact producer of FFFF3039 is **not** resolved: the pinned listing has only an undefined RAM declaration for that byte, and WO65118's RAM xref has no read/write row for effective address FFFF3039. The source read is register-indirect after base-plus-index arithmetic, which is why the existing xref records the destination write to FFFF18B9 but not the source effective address. Do not label FFFF3039 as a sensor, DTC, CAN signal or physical input without the missing producer.
- This is the stopping boundary for the external/source side of this branch: callback key 0x6000 -> FFFF2F00+0x139 -> FFFF18B9 is proven; the data source upstream of FFFF3039 remains open.

### Filter constants and exact latch behavior

- Correct address class: the filter margin and threshold are **ROM constants**, not RAM bytes. The code's pointer is 0x000085E4; target ROM contains ROM[0x85E4]=0x05 and ROM[0x85E5]=0x14. The pointer to 0x000089A6 resolves into the ROM byte sequence at 0x89A0 and gives ROM[0x89A6]=0x40.
- `loc_39EF8` forms the weighted update from prior U16[FFFF1892] and U8[FFFF18B9]: `((previous * 0xC0) + (input * 0x40 * 0x100)) >> 8`, with the conditional one-count correction at 0x39F46–0x39F4E. Therefore the history weight is 0xC0/0x100 (75%) and the new input weight is 0x40/0x100 (25%). The updated U16 is stored at FFFF1892; its high byte is also mirrored to FFFF1890.
- The previous FFFF1E4D.bit1 state supplies hysteresis. If that bit was already set, ROM[0x85E4] (5) is added to the filtered result before comparison against ROM[0x85E5] (20). If it was clear, no margin is added. The new bit1 is set when the adjusted result is >=20 and cleared otherwise. In equivalent terms, the turn-on threshold is 20; once set, the latch can remain set down to a filtered value of 15. These are raw internal filtered units; no engineering scale or physical unit is assigned.
- U8[FFFF18B9]=0xFF is a sentinel path: it bypasses the filter, clears FFFF1E4D.bit1 and clears FFFF99EA.bit5.
- On the normal path, FFFF99EA.bit5 mirrors FFFF1E4D.bit1. sub_2ABE0 sets CID 0x1302 output bit3 when FFFF99EA.bit5 is clear, so CID bit3 is the inverse of the filtered threshold latch.
- Therefore the best-supported software description is **a 75/25 smoothed, hysteretic threshold latch driven by the byte staged under callback dispatch key 0x6000**. Its physical/diagnostic signal identity remains unresolved. It is not proven to be a misfire flag, P030x DTC, MIL command, spark correction, or coil-control input.

### Final boundary

- FFFF99EA.bit5 writer and mirror polarity are resolved; its diagnostic output contribution to Mode 22 CID 0x1302 is resolved.
- FFFF3039's callback-dispatch read path is resolved, but its upstream producer and physical meaning are not.
- The nine FFFFA378+0xCB8..+0xCD8 accumulators remain unjoined to the Mode 22 output and P030x DTC slots (+0x474/+0x476).
- No causal edge from this filtered latch, its source record, or the accumulator family to FFFF1992 -> FFFF85CB -> sub_27720 / ATU-II timer is established. Do not fold this branch into the base/final spark calculation.


## 2026-12-25 — `sub_441B0` selector hierarchy and signed-byte result

**Disposition:** RECORD_ONLY / pinned-target static trace. WO90274 remains IN_PROGRESS. No XML, ROM, LST, A2L or calibration edits.

### Table selection and priority

- `off_443BC` at `0x443BC` points to `0x0E858`, selected at `0x4421E` only if `ROM[0x87C7].bit0=1` and `U16[FFFF1C98] < 0x4000`. f501's ROM bit is clear, so this eight-byte `0x40` / −64 override is dormant.
- If that feature override is not selected, `0x0E848` (pointer `off_443C0`, selected at `0x44244`) requires `FFFF8600.bit7=0`, `FFFF3538.bit6=1`, `FFFF860B.bit3=1`, and nonzero shadow `FFFF1F9A+0x4C`. The status bit is updated from the progress byte at `FFFF84BA` and `mGOVDLY` at `0x875F`; the shadow is conditionally copied from `mGOVCTL` at `0x875E`.
- When the GOV3 vector is not selected, the routine tests `FFFF1C7F==3` and `FFFF860B.bit7=1`. If both are true, it loads `mGOV4` at `0x875D` (`0x94`) at `0x44258`, bypassing the RPM curve. If either is false, it selects `0x0E840` at `0x44260`. The `FFFF8600.bit7` set path also bypasses the GOV3 selection tests and reaches this third-gear check.
- In f501, the selection priority is therefore: dormant feature override if its ROM/runtime gates become true; otherwise conditional GOV3 curve; otherwise third-gear `mGOV4` scalar when its two gates pass; otherwise base/default `0x0E840` curve.

### Signed-byte conversion

At `0x44274–0x4427E`, the selected helper/scalar result is sign-extended with `EXTS.B`, adjusted by `-128`, and stored as a byte at `FFFF1237`. For a returned `0xFE`, the signed intermediate is `-2`; after subtracting 128, the byte store retains `0x7E` (126), equivalent to the raw UBYTE value minus 128 modulo 256. The dormant override's `0x40` entries yield `64-128=-64`, stored as `0xC0` and subsequently interpreted as signed `-64`. `mGOV4=0x94` follows the same transform to +20.

### Result and final-timing boundary

The selected value enters `FFFF1237`, is combined locally into `FFFF1239` and `FFFF1D38`, and then enters the two previously traced consumer branches: conditional `sub_44E74 -> FFFF14BC -> FFFF1D4C` correction/state processing, and mode-5 `sub_59F1A -> FFFF1D36` state processing. This proves participation in a broader, mode-dependent correction/state network. It does **not** prove that the network is part of base/final spark timing: no def-use join to `FFFF1992`, `FFFF85CB` or `sub_27720` / ATU-II is established. Equally, the evidence does not justify calling `sub_441B0` exclusively idle-deceleration timing.

**Conclusion:** selector, table/scalar priority, signed-byte conversion and local downstream paths are traced to their current evidence boundary. Base/final spark-timing participation remains unresolved; do not infer it from the GOV labels or donor description.

**Source:** pinned Stage-16 LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, especially `0x441B0–0x4427E`, `0x444BE–0x4454E`; FND-000045; WO90043 (historical selector evidence, with superseded byte attribution); WO90274.

## 2026-12-27 EL19A FFFF1D54 aggregate, delayed feedback and downstream-consumer checkpoint

**Disposition:** RECORD_ONLY / bounded pinned-listing trace. WO90274 remains **IN_PROGRESS**. No ROM, LST, A2L, XML/XDF, calibration, scaling, or lifecycle changes. No physical units or final-spark interpretation are assigned.

### Corrected RAM attribution: FFFF1094 is separate

- Correction: `loc_5C1B6` does **not** write `FFFF1094`. At PC `0x5C1EC`, the live base is `FFFF1D12`; the word store at base+`0x40` writes **`FFFF1D52`**.
- `FFFF1094` is a separate UBYTE written by `sub_76736` at PC `0x7691E` with GBR=`FFFF1054`. The same routine reads it at `0x76C7E` and compares it with UBYTE `FFFF849A`. This is a local derived comparison value; no def-use join to the `FFFF1D54/FFFF1D52` network or `FFFF1992 -> FFFF85CB -> ATU-II` path is established.

### FFFF1D54 is a three-component normalized aggregate

- `sub_5C802` builds `FFFF1D54` from three independently calculated word components: `sub_5C704` writes `FFFF14A4`; `sub_5C764` writes `FFFF15FC`; and `sub_5C7AA` writes `FFFF14C2`.
- These conversions share ROM multiplier `0x5C3` and live divisor/gate byte `FFFF859C+0x0D`. When the gate is zero the aggregate takes the invalid/sentinel `0xFFFF` path; otherwise the three normalized values are summed and saturated at `0xFFFF`.
- The state-dependent source fields were traced through `loc_3C478 / sub_3F500`: `sub_3FE2A` prepares `FFFF140F`; `sub_3F998` prepares `FFFF1410`; and `sub_3F700` prepares `FFFF141A`. Correction: the `FFFF1410` writer is `sub_3F998`, **not** the adjacent `sub_3FAE8`. `sub_3FF2E` and `sub_3FF8E` prepare the additional state bytes at `FFFF1054+0x3CA` and `+0x3C8` used within the `sub_3F998` calculation. Units/physical roles remain unresolved.

### Map-derived update joins the aggregate and a delayed feedback cycle

- In `loc_5C6A8`, `sub_5C802` creates `FFFF1D54`; `sub_5C680` forms `FFFF1D50 = FFFF1552 - FFFF1D54`; the tail path `loc_5C1B6` forms `FFFF1D52 = FFFF1558 - FFFF1D54), with signed-16-bit clamping.
- `sub_5BFC8` consumes candidate-map differential `FFFF108E`, `FFFF1D3B`, `FFFF1D4C` and `FFFF1301`, using ROM lookup pair `0x0E2ED/0x0DE6E), and writes `FFFF1558`.
- `sub_5C0A0` calls `sub_5C148`, which reads `FFFF26A8`; the returned byte is staged at `FFFF137F` and combined with `FFFF1D4E` and `FFFF1554` to form `FFFF1556`.
- `sub_5C0F2` blends `FFFF1556` into the map-derived `FFFF1558` using ROM weight byte `0x88B6`. Thus `FFFF1558` combines lookup-driven state and a separate `FFFF26A8` correction channel.
- `FFFF1D52` is read by `sub_5BA8A`, which derives `FFFF14F0`; the bounded/minimum path writes `FFFF14F2`; `sub_5BCCE` contributes to `FFFF14EC`; and `sub_5AACA` uses `FFFF14EC` with the `FFFF1D3B - FFFF1D4C` path to update `FFFF26A8`.
- Dispatcher order proves a one-pass delay. Table entries `0x2198C` (zero-based index 68), `0x2199C` (index 72), and `0x219C0` (index 81) execute in that order: the first consumes prior feedback state, the second refreshes selector/map state, and the third calculates the next `FFFF1D52`. Their one-based entry numbers are 69, 73 and 82.

### Additional consumer and final-timing boundary

- `sub_6E350), reached from table entry `0x218DC` (index 24), consumes `FFFF14EC` alongside `FFFF14ED`. Its bounded comparison includes a `+10` allowance and it writes a separate byte at `FFFF2A53`. This branch also intersects unresolved lookup pair `0x0AB62/0x0AB72`; no physical/function label is assigned to that pair here.
- The separate proven final-timing route remains `sub_46E42 -> FFFF1992 -> sub_470CC -> FFFF85CB -> sub_27720 -> ATU-II`. No def-use join from `FFFF1D52`, `FFFF14F0/F2/EC`, `FFFF26A8`, `FFFF1556/58` or `FFFF2A53` into `FFFF1992`, `FFFF85CB` or timer programming has been established.
- Describe this as a **state-dependent, map-influenced feedback/control network with a one-dispatch-cycle delay**. Do not translate its values into degrees of advance, dwell, torque, fueling or throttle angle, and do not call it part of the base/final spark command without a causal join.

### Next bounded traces

1. Resolve the producer, range and source meaning of `FFFF859C+0x0D`, which gates/scales all three aggregate components.
2. Trace the inputs to `sub_3F700` fields `FFFF1054+0x3D0/+0x3D2`, then the inputs to `sub_3FE2A` and `sub_3F998` only as needed to identify component roles.
3. Trace consumers of `FFFF2A53` and `FFFF26A8` toward a physical output or a proven join to the terminal timing route.
4. Keep `0x0AB62/0x0AB72` semantics open until their query construction and consumer chain are target-proven.

**Evidence:** pinned Stage-16 annotated LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; target `VERSA f501.bin` SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; WO90228, WO90232 and WO90274.

## 2026-12-27 FFFF85A9 RPM-proxy producer and aggregate-component input checkpoint

**Disposition:** RECORD_ONLY / bounded target-side trace against the pinned Stage-16 listing. WO90274 remains **IN_PROGRESS**. No ROM, calibration payload, XML, XDF, A2L, axis, or scaling changes.

### FFFF85A9 producer: the unresolved structure-copy path is now closed

The earlier WO65736 census correctly found no direct fixed-displacement, indexed, or explicit GBR-relative store to FFFF85A9. Its remaining indirect/bulk-copy boundary is now closed by the following target path:

- sub_34476 (entered from 0x34464) tests FFFF99E9.bit3. When set, it calls sub_21BE4 with numerator 0x02DC6C00 (48,000,000) and UDWORD FFFF85E4 as the divisor, clamps the quotient to UWORD, and stores it at FFFF8596 in the RTS delay slot at 0x344A2. When the gate is clear, FFFF8596 receives the IVEсT1 sentinel.
- loc_3470C reads FFFF8596, shifts right by three, and writes the result to FFFF85CE at 0x3472C.
- sub_346E0 reads FFFF85CE from source-structure offset +0x0A, shifts right by four, saturates at 0xFF, and writes byte FFFF85D1 at 0x346F8. Thus, on the valid path, FFFF85D1 = min(FFFF8596 >> 7, 255).
- In sub_20DCE, the call at 0x20F08 invokes sub_21FFC with destination base FFFF859C, source base FFFF85C4, and length 0x28 supplied in the delay slot at 0x20F0A. This copies source offset +0x0D (FFFF85D1) to destination offset +0x0D (FFFF85A9).

Accordingly, FFFF85A9 is a live, timer-capture-derived RPM proxy populated by a structure copy; it is not a directly written sensor byte or a merely externally seeded field. Its independent target lookup-axis use establishes 25 RPM/count. The byte representation therefore spans 0–6375 RPM in that axis convention, with saturation at 255. The sub_3F700 threshold FFFF85A9 >= 0x0C corresponds to approximately 300 RPM on that convention.

**Boundary:** this proves the timer-derived quotient and the data movement into FFFF85A9; it does not identify the physical timer channel, the capture source wiring, or the absolute hardware clock basis. Do not rename the field as a particular crank/cam sensor or claim its raw capture units are known. The earlier direct-writer census is superseded only at its stated residual structure-copy boundary; its negative direct-store counts remain valid.

### FFFF141A source: held candidate plus a thresholded state-change term

sub_3F700 prepares the component source FFFF141A (base FFFF1054+0x3C6) through a two-part state calculation:

- On the ROM feature path gated by ROM[0x87CA].bit3, it reads candidate source byte FFFF13C9 at 0x3F7A6, multiplies it by ROM byte 0x8547, applies the fixed-point transform, adds the signed ROM byte at 0x8228 (0xFB, or −5), and clamps the candidate to UBYTE. The candidate is staged at base+0x3D4.
- It compares the new candidate with retained byte base+0x3D0. The absolute difference is compared with ROM byte 0x8B7A (=3); the retained value is updated only when the difference is greater than 3. Otherwise the previous value is held. This is a small deadband/hold mechanism, not a direct pass-through.
- It maintains internal history bytes including FFFF10DE, FFFF10DC, FFFF10DF, FFFF10E0, and FFFF10E1. A delta involving the current and retained state selects a gain from the ROM block at 0x8535, with fallback values from 0x8744.
- The gain term is calculated only when FFFF85A9 >= ROM[0x8B79] (0x0C). On the valid path, the selected gain is multiplied and shifted before being stored as a UWORD at base+0x3D2. Below the threshold, that field receives the invalid sentinel.
- sub_228F0 supplies a further validity check. Its invalid branch writes the sentinel to base+0x3C6; its valid branch adds retained base+0x3D0 and base+0x3D2, then writes the result to base+0x3C6 = FFFF141A.

**Unresolved input:** FFFF13C9 is read at 0x3F7A6; its producer and physical identity were not established in this pass. The output's units and physical role also remain unassigned.

### FFFF1410 source: a status-gated composite sum

sub_3F998 writes FFFF1410 (base+0x3BC) after composing multiple state-selected terms. Its main gate checks ROM status byte 0x8399 bits 1 and 5 and uses status byte FFFF85FF+0x0C to select which ROM terms are valid. The calculation selects values from ROM blocks 0x8B5A and 0x8B6A, stages several intermediates at base offsets 0x3BF, 0x3C0, 0x3C4, 0x3BD, 0x3BE, and 0x3C9, then adds the two separately prepared bytes below and saturates the composite result to UBYTE at base+0x3BC.

- sub_3FF2E prepares base+0x3CA (FFFF141E). It compares state bytes base+0x3FE and base+0x401, with FFFF1F9A+0x7E/+0x7F branch conditions, and selects one of four ROM bytes from 0x8B7C; invalid paths return the sentinel.
- sub_3FF8E prepares base+0x3C8 (FFFF141C). It requires ROM[0x87CA].bit3 and tests FFFF99E8.bit5; the valid branch reads ROM byte 0x8B6D, while the alternate path stores the invalid sentinel.

This is a composite, state-/status-dependent channel. Neither the individual terms nor FFFF1410 have an established physical unit or actuator role.

### FFFF140F source: coefficient multiplication; FFFF1016 producer remains open

sub_3FE2A writes FFFF140F (base+0x3BB). On one branch it reads UBYTE FFFF1016 and UBYTE FFFF1C71, multiplies them, passes the product through sub_223FE, adds the ROM offset at 0x87C7+0xDF, and clamps the result to UBYTE. Other status-selected paths use ROM coefficient bytes at 0x878D or 0x8916 with offsets at 0x87C7+0x9F or +0xAD.

The provenance of FFFF1C71 is now explicit: loc_28C5A reads ROM byte 0x8A20 at 0x28C96 and stores it to FFFF1C71 at 0x28C9E; the same byte is mirrored to FFFF1C77 at 0x28CA0. Thus FFFF1C71 is a copied ROM calibration coefficient, not evidence of a live sensor.

**Correction:** FFFF1016 is confirmed here only as an input read by sub_3FE2A (base FFFF1000+0x16). This pass did not establish its writer. The earlier tentative attribution of its production to sub_3F52E is withdrawn; do not assign it that producer or a physical meaning until a separate writer trace proves it.

### Aggregate interpretation and next bounded targets

The three source fields remain FFFF140F, FFFF1410, and FFFF141A, converted by sub_5C704, sub_5C764, and sub_5C7AA into the three terms summed by sub_5C802 as FFFF1D54. They are now better characterized as separate state-/status-derived quantities, with a timer-derived RPM proxy participating as a gate/divisor. Their physical units and final actuator destination remain unknown. No inference about spark degrees, dwell, torque, throttle angle, or fueling is justified.

**Next:** (1) trace the writer and origin of FFFF13C9; (2) trace the writer of FFFF1016; (3) identify only the state meanings needed to interpret base+0x3FE/+0x401 in the FFFF1410 branch; and (4) continue the existing FFFF26A8 / FFFF2A53 consumer work toward a physical endpoint. Preserve the demonstrated separation from the proven FFFF1992 -> FFFF85CB -> sub_27720 / ATU-II terminal timing path unless an actual def-use join is found.

**Evidence:** Stage-16 annotated LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; target ROM SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a; target-side instruction sites listed in the accompanying TSV rows.
