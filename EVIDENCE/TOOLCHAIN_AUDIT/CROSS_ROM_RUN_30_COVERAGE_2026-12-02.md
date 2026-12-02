# Cross-ROM export run coverage audit — Actions run #30

**Run:** [46814085758](https://github.com/ihatealladvertising/EL19A-/actions/runs/46814085758)  ·  **Artifact:** [sh7058-cross-rom-machine-exports](https://github.com/ihatealladvertising/EL19A-/actions/runs/46814085758/artifacts/15573005881)
**Artifact ZIP SHA-256:** `393427570d48484681a1cf1a69301fdb7757919235af6b1fe3a1b838a5be035f`
**Pinned code commit:** `7155a4ca9baf9389b0d153625a64fcb75f1c9daa` · **Python:** 3.11.18

## What actually ran

The command invoked `tools/sh7058_cross_rom_scanner.py` with VERSA plus seven fixed siblings. The downloaded artifact has 32 files and expands to 52,876,600 bytes. Its manifest contains 8 scan summaries and 7 cross-ROM comparisons.

| Image | Calls | Resolved | Unresolved | Helpers | Unique resolved bases | Geometry conflicts |
|---|---:|---:|---:|---:|---:|---:|
| VERSA f501.bin | 377 | 362 | 15 | 34 | 291 | 0 |
| 23710-EL13A-08-C11-MR18DE-CVT.bin | 377 | 362 | 15 | 34 | 291 | 0 |
| 23710-8W83B-08-C11-MR18DE-AT.bin | 376 | 360 | 16 | 34 | 290 | 0 |
| 23710-EE310-07-C11-MR18DE-MT.bin | 325 | 308 | 17 | 37 | 248 | 0 |
| unknown_EM62B_SH7055.bin.zip | 338 | 334 | 4 | 34 | 274 | 0 |
| CF48D.bin | 375 | 356 | 19 | 34 | 278 | 0 |
| Nissan Tiida_C12W_3DD9A_705828N.bin | 753 | 726 | 27 | 37 | 581 | 1 |
| Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip | 603 | 594 | 9 | 37 | 482 | 1 |

**Totals across image runs:** 3,424 calls; 3,302 resolved; 122 unresolved; 284 helper detections; 2,735 per-ROM unique resolved bases summed across eight images. The unique-base sum is not a cross-ROM deduplicated count.

## Input identities

| Input | Decoded ROM SHA-256 | Container SHA-256 | Decoded bytes | Selected archive member |
|---|---|---|---:|---|
| VERSA f501.bin | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | 1048576 | — |
| EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` | 1048576 | — |
| EVIDENCE/23710-8W83B-08-C11-MR18DE-AT.bin | `b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606` | `b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606` | 1048576 | — |
| EVIDENCE/23710-EE310-07-C11-MR18DE-MT.bin | `680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f` | `680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f` | 524288 | — |
| EVIDENCE/unknown_EM62B_SH7055.bin.zip | `67af622b358cbac25f9c8a4fd5fbcb9a04b37c98fe110dfe8f111450f2636495` | `b5231ec0acfb6180b102e92189b2d1001c550c920a64e5e663e599f2ce795f49` | 524288 | unknown_EM62B_SH7055.bin |
| EVIDENCE/CF48D.bin | `fceae3e61f6517b1eb287c4938984498bfa5164688c3985d98baeeaaf52b04f1` | `fceae3e61f6517b1eb287c4938984498bfa5164688c3985d98baeeaaf52b04f1` | 1048576 | — |
| EVIDENCE/Nissan Tiida_C12W_3DD9A_705828N.bin | `28119daaca1a0641e739ed85d74eacc134988dace10bf00a09875196c9186d42` | `28119daaca1a0641e739ed85d74eacc134988dace10bf00a09875196c9186d42` | 1048576 | — |
| EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip | `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2` | `26199e277156bbc7a4834d32c3125db6f0748a974e71e760c7c8d78341b6bace` | 2097152 | Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.bin |

For the two ZIP inputs, the original archive hash is retained separately from the extracted firmware payload hash. EM62B decoded to 524,288 bytes; Qashqai decoded to 2,097,152 bytes.

## Seven comparison summaries

| Donor | Exact payload | Nontrivial exact | Relocated exact | Same address + helper kind | Same-address exact |
|---|---:|---:|---:|---:|---:|
| EL13A | 257 | 160 | 3 | 291 | 254 |
| 8W83B | 250 | 155 | 249 | 14 | 1 |
| EE310 | 188 | 96 | 188 | 0 | 0 |
| EM62B | 117 | 37 | 117 | 0 | 0 |
| CF48D | 103 | 31 | 103 | 0 | 0 |
| Tiida 3DD9A | 217 | 31 | 217 | 0 | 0 |
| Qashqai | 241 | 71 | 241 | 0 | 0 |

Method string in source manifest: `same-address+shared-helper-kind; exact-payload SHA-256 plus byte-length; unique sibling table bases`. Preserve the scanner's definitions; these counts are structural leads, not semantic equivalence.

## Artifact integrity

Downloaded artifact SHA-256 matches GitHub artifact digest. **25/25 outputs** in `export_manifest.json` were independently checked against ZIP contents for SHA-256 and byte size. Tool source hashes in the manifest: scanner `9cafbc13...62bc7`; SH705x processor `95391728...c1143ba`; Nissan SH705x profile `bcd325e8...cfc1e8`.

## Audit conclusion

This is a real, reproducible remote execution of the cross-ROM scanner over 8 images (VERSA + 7 donors). It is not a 36-profile run. It also is not an all-541-image run or evidence that the remaining ~98 candidate ROMs were covered. The next coverage module must join the 36 WO90026 profile SHA-256 identities and every other existing donor profile against all available Actions manifests/output files to establish exact tool-by-tool coverage.

Static scanner output is structural evidence only. It does not demonstrate runtime behavior, semantic names/units, tuneability or portable calibration meaning.