# EM43A Context-Aware Scan Pilot — 2026-12-12

## Status and scope

Successful end-to-end context-aware scans were run against both pinned, decoded EM43A payloads using the ROM-verified SH7058 profile. This is a structural candidate-discovery report, not a calibration definition or a physical-semantics report. No ROM, listing, A2L, XML definition, calibration value, scanner implementation, or EL19A evidence was changed by the pilot.

The execution harness is in draft PR #73. It runs the current façade in both directions and retains the full machine dossiers as an Actions artifact.

## Inputs and identity

| Image | Repository path | Size | SHA-256 | Parsed identity |
|---|---|---:|---|---|
| Stock | EVIDENCE/EM43A.bin | 1,048,576 | cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c | FID 6CMCAZNP2; SH705822N; LOADER80 |
| Osiris-tuned | EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin | 1,048,576 | a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca | FID 6CMCAZNP2; SH705822N; LOADER80 |

The .OsirisROM wrappers were not passed to the scanner. The pre-decoded 1 MiB ROMData payloads above were used. Both independently parsed the same FID and CPU tag. The captured SH7058-profile run is run 49058156170; its input hashes match the repository pins.

## Reproduction

Stock target, tuned comparison image:

    python tools/context_aware_scantool.py --rom EVIDENCE/EM43A.bin --out-dir out/em43a/stock --profile SH7058 --address-space file_offset --compare-rom EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin

Tuned target, stock comparison image:

    python tools/context_aware_scantool.py --rom EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin --out-dir out/em43a/tuned --profile SH7058 --address-space file_offset --compare-rom EVIDENCE/EM43A.bin

Tool run: 49058156170 (success).
Artifact: em43a-context-aware-scan-sh7058, artifact ID 16652517794.
Artifact archive SHA-256: 551c46ad7b2eda8422ad649100f20c178b44f7f2f112057eaa1236d934833b7f.
Stock manifest deterministic ID: 958085e280053611519545ae51488d64bbe3d1e066ac4974a4d41e0d806e0da4.
Tuned manifest deterministic ID: 147843f8713dfb3167569e59bd92d525b5ab786ce2e272ca6b3425410063a428.
Python runtime: 3.11.18. Both manifests report exit status 0, run status success, no warnings and no errors.

The preceding UNKNOWN-profile run (49057792086) produced the same helper/call/table/axis observations. A comparison of the two runs confirmed that helper records, call records, table records, layout, summary, axis records and observations are identical after normalizing profile-derived candidate identity fields. The SH7058 run is the authoritative artifact linked above.

## What the end-to-end façade actually did

The façade completed target decode and metadata parsing, extracted SH7058 helper routines and indirect helper calls, built per-address catalogues and extent records, ran the explicit reciprocal cross-ROM comparison, and wrote the run manifest and evidence dossier.

The scan found 35 helper routines and 374 indirect JSR helper-call observations in each image:

| Metric | Stock | Tuned |
|---|---:|---:|
| 2D_AXIS / 2D_IMPL / 3D_AXIS / 3D_IMPL helper counts | 9 / 10 / 14 / 2 | 9 / 10 / 14 / 2 |
| 2D_AXIS / 2D_IMPL / 3D_AXIS / 3D_IMPL call counts | 132 / 179 / 60 / 3 | 132 / 179 / 60 / 3 |
| Resolved helper calls | 359 / 374 | 339 / 374 |
| Unresolved helper calls | 15 / 374 | 35 / 374 |
| Distinct table candidate bases | 290 | 282 |
| Axis candidates | 147 | 137 |
| Implicit grids | 12 | 12 |
| Geometry / axis conflicts in target catalogue | 0 | 0 |

Stock candidates comprised 245 vectors and 45 grids; tuned candidates comprised 243 vectors and 39 grids. Most candidates were single-call objects (255 stock, 250 tuned). Only 35 stock and 32 tuned bases had more than one call site. Thus 290 / 282 is a structural-candidate count, not a count of 290 / 282 confirmed physical calibration maps.

All reported table bases lie in the scanner's inferred calibration window [0x04000, 0x20000). The layout is an inference produced by the scanner; it is not a universal SH7058 memory-map assertion.

## Highest-value stock-side candidate leads

The strongest multi-use 2D leads are:

| Stock file offset | Geometry | Explicit axes detected | Call count |
|---|---|---|---:|
| 0x0CA9E | 16×16 U16, 512 bytes | 0x0DFD9 (16 U8), 0x0FAEC (16 U16) | 8 |
| 0x11BC4 | 16×16 U16, 512 bytes | 0x124A4 (16 U8), 0x125E4 (16 U16) | 5 |
| 0x0A49A | 16×16 U8, 256 bytes | 0x0DFA1 (16 U8), 0x0E049 (16 U8) | 2 |
| 0x0AA6A | 8×8 U8, 64 bytes | 0x0DF5D (8 U8), 0x0DD52 (8 U8) | 1 |
| 0x0D59E | 8×8 U16, 128 bytes | 0x100D8 (8 U16), 0x100C8 (8 U16) | 1 |
| 0x0D61E | 16×16 U16, 512 bytes | No explicit axes exported | 1 |

Other repeated-call vectors worth retaining include 0x0F0A6 (32×1 U8, 8 calls), 0x0DFFD (16×1 U8, 5 calls), 0x0F3AE (32×1 U16, 5 calls), 0x0FAEC (16×1 U16, 4 calls), 0x10B86 (32×1 U16, 4 calls), and 0x124F4 (32×1 U16, 4 calls). They are not physically named by this scan.

0x0CA9E and 0x11BC4 have the same 512-byte payload SHA-256 (ce2972def2fcd512d72135f96e0a023be05a529b83a06df3ee4af799001a303a), but separate caller groups and separate axis pairs. Both source candidates are preserved; the evidence does not justify choosing one origin as the unique source.

## The decisive stock-to-tuned mirror finding

The same-base candidate comparison is unusually clean:

- 282 table bases occur in both target catalogues.
- For all 282, the table payload hashes, geometry variants and exported axis variants are identical at the same file offsets.
- Eight additional stock candidate bases have no tuned ROM-backed candidate at that same address; there are no tuned-only candidate bases in the current helper catalogue.
- At the exact same caller PCs, stock R4 points to those eight stock candidates while tuned R4 points into the explicit RAM mirror range.

The eight stock-side candidates and tuned call arguments are:

| Stock candidate | Geometry / extent | Tuned R4 at same caller PC(s) | Tuned call PCs |
|---|---|---|---|
| 0x0A49A | 16×16 U8 / 256 B | 0xFFFF66A0 | 0x2CC6C, 0x3B732 |
| 0x0AA6A | 8×8 U8 / 64 B | 0xFFFF6260 | 0x51448 |
| 0x0CA9E | 16×16 U16 / 512 B | 0xFFFF62A0 | 0x68940, 0x6BE4A, 0x6D96C, 0x6DA18, 0x6DE96, 0x6F44E, 0x7238A, 0x723F0 |
| 0x0D59E | 8×8 U16 / 128 B | 0xFFFF67C0 | 0x6D99A |
| 0x0D61E | 16×16 U16 / 512 B | 0xFFFF64A0 | 0x5F3E2 |
| 0x0EAA0 | 16×1 U8 / 16 B | 0xFFFF67B0 | 0x4010C |
| 0x0FB0C | 64×1 U16 / 128 B | 0xFFFF6160 | 0x3A42A |
| 0x11BC4 | 16×16 U16 / 512 B | 0xFFFF62A0 | 0x6BF4A, 0x6CB8A, 0x6CEB2, 0x6CF94, 0x72684 |

These account for exactly 20 tuned helper calls whose R4 values are in the alias page. 0x0CA9E and 0x11BC4 both point to the same tuned RAM object at 0xFFFF62A0; their identical payload hashes and separate axis pairs are why they must remain dual source candidates rather than be counted as two independent mirror destinations.

The existing target-hash-pinned alias file is EVIDENCE/osiris/EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json. It binds [RAM_EA 0xFFFF6040, 0xFFFF6840) to [ROM_EA 0x0C0000, 0x0C0800), length 0x800, with copy-hook provenance at PC 0x0BE424. It pins the tuned decoded-ROM SHA-256 used in this run. The old Nissan workbench report WO70112 already validates six supplied OEM-to-mirror object claims; this pilot did not repeat those direct byte checks.

The 0x0EAA0 → 0xFFFF67B0 callsite is an additional candidate inside the page alias (backing ROM EA 0x0C0770 by page offset). It is not one of the six supplied object-crosswalk rows. Retain it as a new alias-resolved candidate lead, not as an already verified OEM-source/mirror byte match.

## Cross-ROM profile comparison

The separate cross-ROM profiler emitted 253 exact table-pair rows:

| Stratum | Pair rows |
|---|---:|
| Exact table and axes identical | 194 |
| Exact table, relocated, axes identical | 58 |
| Exact table identical, axis evidence changed | 1 |

The 58 relocated rows represent 29 unordered address pairs (the profile retains reciprocal directions). The profiler also reports 172 shared nonuniform axis vectors, 48 of them relocated; 177 table pairs with exact query-RAM-set matches; 58 with exact destination-RAM-set matches; and 206 code-shape matches.

Every cross-ROM pair explicitly carries semantic_equivalence_asserted=false and is_target_proof=false. These are structural/content comparisons, not claims of physical calibration meaning or semantic equivalence.

The single axis-presence mismatch is on the 16×1 U16 object at 0x0FAEC. The stock-side profile records an axis pointer at 0x0CA9E; the tuned caller now passes 0xFFFF62A0 instead. Given the documented mirror alias this is a strong pointer-relocation explanation, but the current context-aware profiler cannot join the RAM pointer to its ROM backing address. It must not be reported as a changed axis vector.

## End-to-end strengths and boundaries

Strengths demonstrated:

- Correctly parses and pins both 1 MiB payloads, FID, CPU tag and loader metadata.
- Repeats the same 35 helper / 374 call extraction on both images.
- Emits per-call instruction context, raw R4/R5/R6 values, candidate extents, axis links, per-address catalogue, conflict and unresolved records.
- Retains reciprocal stock↔tuned comparisons and exact output hashes in the run package.
- The SH7058-profile rerun reproduced the same structural candidate set as the earlier UNKNOWN-labelled run; profile normalization changes candidate identity labels, not the helper/call observations.

Boundaries exposed:

1. The helper-call argument resolver uses bounded linear register context (56 bytes plus call delay slot), not complete path-sensitive caller CFG/dataflow proof. A candidate is a strong structural lead, not a proven physical calibration function.
2. The default scan uses an inferred [0x04000, 0x20000) calibration window. It does not automatically extend to the tuned mirror backing page at 0x0C0000, even though the loader copy proves the page alias.
3. The context-aware run does not consume the existing EM43A alias map. It therefore records 20 tuned R4 mirror pointers as non_rom_base and omits the corresponding tuned mirror-backed candidates from the catalogue.
4. No A2L, XML, MasterROM index, donor reference index, reader trace, direct-reader audit or direct-reader scan was supplied. The four optional providers were not requested; zero unavailable providers does not mean those sources were present.
5. The run returned zero direct-reader candidates/observations. The previously reported Osiris-added data/pointer area around 0x006500–0x007974 is not represented by this helper-call candidate list. That region and inline/direct readers require a separately bounded inspection.
6. This run does not export calibrated symbol names, physical units, scaling, axis meaning or tune-value interpretations.

## Next bounded action

WO90289 (OPEN) captures the follow-up: add opt-in, image-hash-pinned address-alias consumption to the context-aware scan façade, reusing the existing EM43A alias map and preserving raw RAM registers plus ROM-EA/file-offset provenance. The key acceptance discriminator is to resolve the 20 known tuned R4 mirror calls without mapping out-of-page RAM pointers or changing no-alias behavior. Preserve the dual 0x0CA9E / 0x11BC4 origin, the 0x0AA6A fragment qualification, and the additional 0x0EAA0 lead as separate evidence states.

Until that alias-aware run is complete, the reliable conclusion is: the tool has found a large, useful first candidate universe, and it has independently exposed exactly where its present address-space coverage fails for this tuned EM43A variant. These are not yet ready-to-name calibration definitions.