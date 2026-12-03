# A2L function-anchor v1.1 reconciliation

**Disposition:** normalized donor-reference evidence; no EL19A semantic promotion.

## Source/output discrepancy

The v1 summary reports 185 anchors and 2,502 bracket rows. The fetched v1 JSONL contains 214 rows and its bracket TSV contains 2560 data rows. The excess is exactly 29 CF48D anchor records and 58 CF48D bracket records. Every excess record is byte-identical to an existing row. V6 entries are not duplicated.

The donor metadata contains 265 CF48D declarations with 265 unique source identities. The generator previously iterated every repeated --family CLI argument independently. A repeated CF48D argument is the likely cause; the original invocation record is unavailable, so this cannot be proven from repository evidence alone.

## Normalized v1.1 result

- Anchors: **185** (156 V6; 29 CF48D).
- Bracket rows: **2502** (2444 V6; 58 CF48D).
- Crosswalk rows retained unchanged: **108**.
- Nearest-group correct: **263/2502 (0.105116)**.
- Mean held-out name-order score: **0.893016**.

Crosswalk match-basis counts: EXACT_PAYLOAD_SAME_GEOMETRY_ROM_ONLY 26; EXACT_PAYLOAD_SAME_GEOMETRY_SYMBOL 4; EXACT_PAYLOAD_SAME_GEOMETRY_TYPED_DONOR_V6 48; EXACT_CONSTANT_PAYLOAD_V6_FALSE_FRIEND 6; GEOMETRY_ONLY_CONSTANT_FALSE_FRIEND 24.

The original v1 files are preserved. v1.1 collapses only exact duplicates; conflicting rows abort; crosswalk rows are not deduplicated. This restores the reported denominator but **does not fix bracket quality**: nearest-group accuracy remains low at 0.105116. No donor name, unit, axis, conversion, scale or physical description is promoted into EL19A.

## Hashes

- anchors JSONL SHA-256: `c4bdb2ae36537c84ec5366a021d7429d51e31a2f24ac17251a4e834223124a1a`
- brackets TSV SHA-256: `c32ea0272da17fc9b2852a6140edf71503a2a5ad79e670c834a3739fe75da090`
- crosswalk TSV SHA-256: `2aa00473e8602f2ee1d0a47b77dd69f024934e5d6af9c3e3c449695241d2a448`
- summary JSON SHA-256: `810909f0e34d4eb204354caff777273c190360bb698fd0423fd137122d10d3df`

Source v1 blobs: anchors `26619d4f52348499e55f78170f14739d91d3a706`; brackets `36342ab9cd50663207412b750707cbf4b75d469d`; crosswalk `a01ea26757ea12e29debaf430a87c45a254ac469`; summary `a3e37fbb04b65a63ee24aeb6aed592094b37fab6`.
