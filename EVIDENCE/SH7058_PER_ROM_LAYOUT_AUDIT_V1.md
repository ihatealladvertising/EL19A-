# SH705x per-ROM boundary and address-map audit — V1

**Disposition:** THREE-IMAGE PER-ROM AUDIT PASSED; no global calibration boundary selected.
**Work order:** `CONTROL/WO90283.md`
**Workflow:** [Run 49015286288](https://github.com/ihatealladvertising/EL19A-/actions/runs/49015286288), conclusion SUCCESS.
**Artifact:** `sh705x-per-rom-layout-audit-3d15555681c03bdc3a2140a38dcc1b8441444a13`, ID `16634381563`.
**Artifact ZIP SHA-256:** `63afb94324e1f1db0e591d7669fbe76ac509be1e28adbe6c5d333daf3bdce5d3`.
**Artifact expires:** 2027-03-12T19:18:28Z.

## 1. Image identity and metadata anchors

| Image | Decoded size | FID | CPU | Loader | Reset PC | RAMF pointers | IVT distinct handlers |
|---|---:|---|---|---|---:|---:|---:|
| EL19A Versa | 1 MiB | `8CMCKRN5` | SH705822N | LOADER80 | `0x0264C` | 16 | 7 |
| Qashqai | 2 MiB | `1TRKH1HN6` | SH705828N | LOADER80 | `0x0261C` | 16 | 7 |
| 14ME6B reference | 1 MiB | `2XHK1Q4DP` | SH705828N | LOADER80 | `0x02470` | 16 | 10 |

All decoded image SHA-256s were checked against the pre-pinned identities:
- EL19A: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Qashqai: `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2`
- 14ME6B: `059508601a8c259535446df0e3cc6a0e76676576099ff72e898bab91d5e26354`

The container and member identities are distinct:
- EL19A is a raw 1 MiB file; container/input SHA equals decoded SHA.
- Qashqai ZIP container: 643,447 bytes, SHA-256 `26199e277156bbc7a4834d32c3125db6f0748a974e71e760c7c8d78341b6bace`. Selected BIN member: 2 MiB, DEFLATE compression, member SHA and size exactly match the decoded image.
- 14ME6B ZIP container: 642,620 bytes, SHA-256 `391fafb2b5a0a82e550519c8684695d1f550258c4b4e755f8f9dbae713ad93cd`. Selected BIN member: 1 MiB, DEFLATE compression, member SHA and size exactly match the decoded image.

## 2. Observed byte regions and erased-fill runs

Regions below are based on contiguous `0xFF` runs of at least 256 bytes. “Active region” is only the complement of those reported long fill runs; it is not a claim that every byte is code or calibration data.

**EL19A — six reported fill runs; seven complement regions**
- Fill: `[0x05C94,0x05FE0)` (844 B), `[0x06000,0x06EFE)` (3,838 B), `[0x06F2E,0x08080)` (4,434 B), `[0x08100,0x08200)` (256 B), `[0x17118,0x20000)` (36,584 B), `[0xC2CC8,0xFFF80)` (250,552 B).
- Complement regions: `[0x00000,0x05C94)`, `[0x05FE0,0x06000)`, `[0x06EFE,0x06F2E)`, `[0x08080,0x08100)`, `[0x08200,0x17118)`, `[0x20000,0xC2CC8)`, `[0xFFF80,0x100000)`.

**Qashqai — seven reported fill runs; seven complement regions**
- Fill: `[0x05D9C,0x05FE0)` (580 B), `[0x06000,0x06EFE)` (3,838 B), `[0x06F2E,0x08080)` (4,434 B), `[0x08100,0x08200)` (256 B), `[0x19260,0x20000)` (28,064 B), `[0xEF964,0xFFF80)` (67,100 B), `[0xFFF88,0x200000)` (1,048,696 B).
- Complement regions: `[0x00000,0x05D9C)`, `[0x05FE0,0x06000)`, `[0x06EFE,0x06F2E)`, `[0x08080,0x08100)`, `[0x08200,0x19260)`, `[0x20000,0xEF964)`, `[0xFFF80,0xFFF88)`.
- The erased run beginning at `0x19260` coincides with the end of the supplied reference envelope (exclusive), but this run is byte evidence, not a claim that every object ends there.

**14ME6B reference — seven reported fill runs; eight complement regions**
- Fill: `[0x05AAC,0x05FE0)` (1,332 B), `[0x06000,0x06400)` (1,024 B), `[0x06480,0x06EFE)` (2,686 B), `[0x07030,0x08080)` (4,176 B), `[0x08100,0x08200)` (256 B), `[0x1BFD4,0x20000)` (16,428 B), `[0xF11B4,0xFFF80)` (60,876 B).
- Complement regions: `[0x00000,0x05AAC)`, `[0x05FE0,0x06000)`, `[0x06400,0x06480)`, `[0x06EFE,0x07030)`, `[0x08080,0x08100)`, `[0x08200,0x1BFD4)`, `[0x20000,0xF11B4)`, `[0xFFF80,0x100000)`.

The Qashqai decoded image is 2 MiB; its long erased run from `0xFFF88` through the end of image includes the entire upper 1 MiB OBD-dump tail, apart from an eight-byte non-fill island at `0xFFF80..0xFFF87) immediately before it. This agrees with a 1 MiB active-image hint plus an erased upper half, while retaining the literal byte-run evidence.

## 3. Checksum coverage is a distinct layer

All three images report valid `cal16` and `main16` checksum records from the existing LOADER80 verifier.

| Checksum | Stored at | Covered interval (start inclusive, end exclusive) | Status |
|---|---|---|---|
| cal16 | `0x08200..0x08201` | `[0x08202,0x20000)` | OK |
| main16 | `0x20000..0x20001` | EL19A / 14ME6B: `[0x20002,0x100000)`; Qashqai: `[0x20002,0x200000)` | OK |

For Qashqai, the supplied prior-inspection calibration-object reference envelope is `[0x08200,0x19260)` (end-exclusive; last referenced byte `0x1925F`). The erased run begins exactly at `0x19260`. The valid cal16 checksum coverage continues to `0x20000`, including `0x19260..0x1FFFF` erased padding. This is the direct reason checksum coverage is not treated as the calibration-object end.

The prior Qashqai reference envelope is explicitly labelled user-supplied and not independently re-derived by this audit. The legacy helper-profile inference returns `code_start=0x20000`, `calibration_low=0x04000`, `calibration_high=0x20000` on all three images; the audit records this solely as `HEURISTIC_COMPARISON_ONLY`, not authoritative per-image layout.

## 4. Helper/direct reader references and address mapping

| Image | Helpers | Helper calls | Direct candidates | Resolved direct observations |
|---|---:|---:|---:|---:|
| EL19A | 34 | 377 | No new direct scan | No new direct scan |
| Qashqai | 37 | 603 | 1,740 | 8,221 |
| 14ME6B | 38 | 649 | No direct scan in this stage | No direct scan |

Qashqai direct-read coverage had zero routine-budget omissions. The earlier Stage-2 scan retains its larger unresolved-base/provenance and unsupported/unknown-transition counts; they are not converted into negative evidence by this layout pass.

Address mapping is reported by distinct relation:
- EL19A raw input file offsets to decoded offsets: identity supported by exact matching size and SHA-256.
- Qashqai and 14ME6B ZIP container offsets to archive-member offsets: unresolved; the ZIP compression/container byte positions are not treated as decoded ROM positions.
- Qashqai and 14ME6B selected archive-member offsets to decoded ROM offsets: identity supported by exact member SHA-256 and size equality.
- ROM-EA candidates to decoded offsets: only individual helper/direct pointer reference points are recorded. No global ROM-EA origin or full map is inferred.
- RAM effective addresses remain a separate address space and are not normalized into flash offsets.

EL19A direct-reader objects came only from the closed WO70090 audited register (12 objects / 11 access paths) with the exact Git blob SHA-1 pins, bound to the EL19A ROM and Stage-16 LST identities. No new EL19A reader census was run. Its listing-derived extents and the known overlaps/sub-vectors remain attributed to their original audit, not represented as freshly decoded payload proof.

## 5. Published artifact and validation

Workflow run `49015286288` completed SUCCESS. Focused layout evidence tests passed, the three-image audit/acceptance passed, and the artifact was uploaded and fetched back.

Artifact ID: `16634381563`; artifact ZIP SHA-256: `63afb94324e1f1db0e591d7669fbe76ac509be1e28adbe6c5d333daf3bdce5d3`.

Inside the artifact:
- `sh705x_layout_evidence.json` — SHA-256 `bf68ef4f0f0b1dac93ee3d76e204b94f3bb32b6907294110cd6fedd78cc42657`, 2,467,626 bytes.
- `sh705x_layout_regions.tsv` — SHA-256 `4ae8697ab310fcde95a34ae5d76389846c751c6ddf23cfb459c5b66edf9c426d`, 742,010 bytes.
- `sh705x_address_maps.tsv` — SHA-256 `efc469763ed60784354de12606c6eec4634417c14ef88b91ee6c9f83061fa083`, 613,766 bytes.
- `sh705x_layout_run_manifest.json` and matching `sh705x_layout_summary.json`.

## 6. Boundary and semantic limits

No single calibration boundary is selected. Fill-run complements are byte-region hints only; checksum coverage is not a calibration-object boundary; helper layout bands are heuristics; ROM-EA maps remain local reference points unless independent mapping evidence exists. Donor A2L/XML and cross-ROM associations are not used to assign physical labels, axes, units or scaling here.

No ROM, LST, A2L, calibration XML/V22, Findings, workbook or tune values were changed.
