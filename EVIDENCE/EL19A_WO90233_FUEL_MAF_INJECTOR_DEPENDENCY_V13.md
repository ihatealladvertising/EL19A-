# WO90233 Fuel / MAF / Injector Dependency Checkpoint V13

Date: 2026-12-09  
Work order: CONTROL/WO90233.md — IN_PROGRESS  
Target ROM: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
Stage-16 listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
Corrected EA xref: WO65803, blob 2e7771338842e6700874ca00bfafea5fe8f1ceee  
Unresolved store inventory: WO65118, blob 9561c1abb75e213815a2efaab115e1ecf945930b  
XML baseline: \`CALIBRATIONS/EL19A_SH7058_tunable_v17.xml\`, read-only and unchanged

## 1. Disposition

V13 performs a targeted sink-side producer check of \`sub_5FA70\`, one of the largest unresolved indexed-access functions in the global RAM access inventory. The question is whether this function writes any of the signed UWORD slots \`FFFF119C/119E/11A0/11A2\`.

Result: the 23 indexed stores with an established \`FFFF1054\` base all resolve to other fixed offsets. Twelve additional register-indexed stores previously labelled with unknown base resolve through their local register definitions to \`FFFF2150\`, \`FFFF34B3\), or \`FFFF1054\` offsets outside the target channel array. Eleven remaining unresolved displacement stores are SP-relative stack-frame slots. The nearest resolved store is the UWORD at \`FFFF119A..FFFF119B\`, immediately before the target array.

This closes the examined \`sub_5FA70\` indexed-store candidate set for \`FFFF119C..FFFF11A3\`. It does not close every writer mechanism across the ROM; other computed-pointer roots, hand-written copy loops and callback paths remain open.

## 2. Function range and evidence inputs

- Function range in the pinned Stage-16 LST: \`sub_5FA70\`, PC \`0x5FA70..0x644B2\`.
- Function-local xref candidate counts: 191 indexed-store instructions in the resolved/unresolved inventory subset; 23 with explicit/proven \`FFFF1054\` base; 12 additional unknown-base indexed stores; 11 SP-relative local stack stores.
- GBR is not treated as one constant for the whole function. Individual local register and literal definitions are resolved at the actual store PCs. The function map classifies its overall GBR context as multiple/unresolved.
- The local prologue includes \`GBR=FFFF8E54\` at \`0x5FA86\`; the nearby fixed \`+0x148\), \`+0x14A\) and \`+0x1F8\) writers therefore belong to that separate block, not \`FFFF1054\`.

## 3. All 23 stores with proven FFFF1054 base

| PC(s) | Register/index construction | Effective destination | Result |
|---|---|---|---|
| \`0x60E02\` | R14=FFFF1054; R0=0x9A | \`FFFF10EE\` | Not target |
| \`0x610B6, 0x610C8, 0x6110A, 0x61122\` | R3=FFFF1054; R0=0x78<<2 = 0x1E0 | \`FFFF1234\` | Not target |
| \`0x612F0, 0x612F6\` | R14=FFFF1054; R0=0x2DC / 0x2DE | \`FFFF1330 / FFFF1332\` | Not target |
| \`0x61428, 0x6142E\` | R5=FFFF1054; R0=0x30C | \`FFFF1360\` | Not target |
| \`0x619CA, 0x619D0\` | R7=FFFF1054; R0=0x2FE / 0x300 | \`FFFF1352 / FFFF1354\` | Not target |
| \`0x61A78, 0x61A8A, 0x61A90\` | R3/R14=FFFF1054; R0=0x3F8 | \`FFFF144C\` | Not target |
| \`0x61ACE, 0x61ADA\` | R3=FFFF1054; R0=0x64<<2 = 0x190 | \`FFFF11E4\` | Not target |
| \`0x61F7A\` | R3=FFFF1054; R0=0x146 | \`FFFF119A..FFFF119B\` | Near match, but ends before FFFF119C |
| \`0x62552\` | R10=FFFF1054; R0=0xFFFFFFE2 then \`extu.b\` = 0xE2 | \`FFFF1136\` | Not target |
| \`0x633F0, 0x633FA\` | R10=FFFF1054; R0=0x186 | \`FFFF11DA\` | Not target |
| \`0x63A48\` | R3=FFFF1054; R0=0xFFFFFF98 then \`extu.b\` = 0x98 | \`FFFF10EC\` | Not target |
| \`0x63F4C, 0x63F58\` | R1/R3=FFFF1054; R0=0x47<<2 = 0x11C | \`FFFF1170\` | Not target |

For the near-match \`0x61F7A\`, the effective store span is two bytes at \`FFFF119A\) and \`FFFF119B\). The first byte of the target array is \`FFFF119C\); there is no overlap.

## 4. Twelve previously unknown-base indexed stores

The unresolved inventory listed these indexed stores without a base. Their local register definitions resolve as:

| PC(s) | Local base-register provenance | Index / destination | Result |
|---|---|---|---|
| \`0x60C20\` | R14 was loaded with FFFF2150 at \`0x60C0A\` | R0=0x202 → FFFF2352 | Not target |
| \`0x620CC\` | R13 was loaded with FFFF2150 at \`0x620A6\` | R0=0x201 → FFFF2351 | Not target |
| \`0x624C4\` | R12=FFFF34B3 loaded at \`0x623A8\`; unchanged at this store | R0=0xBA → FFFF356D | Not target |
| \`0x631D4, 0x631F0, 0x63218\` | R12 remains FFFF34B3 from \`0x623A8\` | R0=0xAF → FFFF3562 | Not target |
| \`0x6342A, 0x63430, 0x6344E\` | R10=FFFF1054 loaded at \`0x633EA\` / \`0x633F4\` | R0=0x191 / 0x2A1 → FFFF11E5 / FFFF12F5 | Not target |
| \`0x63616, 0x63640\` | R10 remains FFFF1054 from \`0x633F4\` | R0=0x1A8 / 0x1A6 → FFFF11FC / FFFF11FA | Not target |
| \`0x6377A\` | R10 remains FFFF1054 from \`0x633F4\` | R0=0x2C → FFFF1080 | Not target |

The direct store at \`0x63782\` is also at \`FFFF1054+0x2C = FFFF1080\`; it follows the same local R10 definition and is not an additional unresolved xref row.

## 5. Remaining displacement candidates

Eleven unresolved stores in this function use \`r15\)-relative frame slots, for example the \`h'90+var_8C\`, \`h'90+var_88\`, \`h'90+var_84\`, \`h'90+var_80\`, \`h'90+var_74\` and \`h'90+var_70\` forms. These are local stack-frame writes, not evidence of a direct global \`FFFF1054\)-based write. They are retained as local-frame accesses and not converted into global target addresses.

The other indexed-store bases in this function that were directly resolved by the xref inventory include \`FFFF2150\`, \`FFFF34B3\) and \`FFFFA378\). Those are distinct structures and do not overlap the target timer-input array on the access forms examined here.

## 6. Combined FFFF119C producer disposition

After V13, the following candidate classes have bounded exclusions:
- Direct and corrected effective-address writes: no statically resolved direct write at \`FFFF119C..FFFF11A2\`.
- Fixed GBR-relative candidates: earlier candidates resolve to other GBR bases/structures; sub_5FA70's prologue GBR is \`FFFF8E54\`, not \`FFFF1054\`.
- FFFF1054-based static indexed stores: adjacent candidates resolve to other offsets, including \`FFFF119A\) but not \`FFFF119C..FFFF11A3\`.
- Base-proven register-indirect stores in \`sub_28C36\) and nested \`sub_56AAA\): resolved to other offsets.
- Shared-copy helpers \`sub_21FFC\`, \`copy_longwords_by_size\`, \`sub_22008\) and 91 direct \`sub_2245C\` calls: no destination range overlaps the target array.

**Still open:** any other register root not yet joined to \`FFFF1054\`, computed-pointer writes, indirect callback/dispatch initialization, or a hand-written copy path not represented by the resolved candidate sets. This is not a global negative.

The three target readers remain \`sub_4A784@0x4A806\`, \`sub_4A912@0x4A942\) and \`sub_4B498@0x4B4F2\). \`sub_5425C\) remains excluded as a producer: its stores are \`FFFF1D66+2×channel\` and \`FFFF1054+0x574+2×channel\`.

## 7. Physical interpretation and next discriminator

No producer is yet established for the signed per-channel input. Its identity, physical unit and relationship to injector compensation or timer scaling remain unresolved. The new \`sub_5FA70\) sweep does not turn it into base pulse width, injector latency, fuel quantity, K, dead-time, or RPM.

Physical MAF sensor transfer, airflow/fuel-mass endpoint, injector K/dead-time, base fuel, target AFR/lambda and timer compare units remain NOT ESTABLISHED.

**Next useful discriminator:** identify a concrete callback or pointer-table path whose destination could land at \`FFFF119C..FFFF11A3\`. Do not repeat the sub_5FA70 indexed-store set, sub_28C36/sub_56AAA base-proven stores, or the completed direct/shared-copy-helper census.

## 8. Pins and validation

- VERSA f501.bin and Stage-16 listing hashes pinned above.
- Prior V12 report and matrix retained as immutable checkpoints.
- V13 matrix retains 52 data rows and 10 columns per row.
- V17 XML remains blob \`e9aa71f1de6efd1b49cd014ca4dea2e4146ad8ba\`; no XML write.
- No ROM, LST, A2L, tool, Findings/index or unrelated work-order file is modified by this bounded checkpoint.

**Disposition:** The high-count \`sub_5FA70\` indexed-store candidate cluster is bounded at target offsets and does not write \`FFFF119C+2×channel\`. That producer remains unresolved. WO90233 remains IN_PROGRESS.
