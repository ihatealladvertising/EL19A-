# Worker 1 — Known-answer end-to-end canaries

**Mode:** READ_ONLY / RECORD_ONLY.
**Repository:** `main` at `e429f5fb7bea4f97871b1e051158f742992eb8fe`.
**Target:** `VERSA f501.bin`, decoded SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## What the main CLI can and cannot do

The main CLI finds helper-call tables and axes, then joins optional evidence to those candidates. It does not run direct-reader discovery and it has no per-address query.

Live run facts for the two canary addresses and the control:

| Address | Scanner candidate | Scanner axis | Note |
|---|---:|---:|---|
| `0x10BAE` (canary 1) | 0 | 0 | only reachable from the audited direct-reader register |
| `0x0F316` (canary 2) | 0 | 0 | only reachable from the audited direct-reader register |
| `0x0AFF2` (control) | 1 | 0 | helper-candidate, as expected |

So the CLI cannot express these two canaries as target objects. This is the limitation the brief asks to report, and it matches Part C: the direct-reader path is not part of the main run. The audit does not substitute another object.

The canary content below is loaded from the pinned audited register with `load_direct_reader_audit`, not from the main CLI. Reproduce it with the command at the end.

## Canary 1 — WO90203 / `0x10BAE`

Loaded object `WO90203-0x10BAE` (regression anchor in `lib/romtool/evidence/direct_reader_audit_provider.py`), plus `FND-000043` / `REC-000046` for the surrounding chain.

Established, and preserved by the loader:

| Item | Value | Source |
|---|---|---|
| object extent | `0x10BAE..0x10BBE`, 16 bytes, 8 x UWORD big-endian | audited anchor |
| access class | `DIRECT_INDEXED_READ` | audited anchor |
| reader PC | `0x5C93E` (`mov.w @(r0,r4)`) in `sub_5C91A` | audited anchor |
| index expression | `U8[FFFF84AE] * 2`, selector range 0..7 | audited anchor |
| pointer derivation | base `0x10BAE` loaded at `0x5C934`, selector read at `0x5C936`, doubled at `0x5C93C` | FND-000043 |
| query RAM | `FFFF84AE` current selector; `FFFF84B2` previous selector | FND-000043 |
| producer | `sub_20DCE` copies `FFFF84B0 -> FFFF84AE` at `0x20EC4` | FND-000043 |
| ROM gate | `0x8CD3=0x80` and `0x87C8=0x00`, so two writer paths are disabled at their first gate | FND-000043 |
| result arithmetic | `min(0xFFFF, (U16[FFFF8510] * table[U8[FFFF84AE]]) >> 15)` at `FFFF287E` | FND-000043 |
| first meaningful consumer | threshold and status comparisons after `FFFF287E` | FND-000043 |
| overlap | six bytes shared with audited object `DI-011` at `0x10BB8..0x10BBE` | audited anchor |

Still unresolved: the physical meaning of the selector and the coefficient vector. No unit, scale or map axis is claimed. The target ROM does not prove a physical domain.

What each layer keeps today:

| Layer | Keeps | Drops |
|---|---|---|
| main CLI dossier | nothing for this address (no candidate) | the whole canary |
| audited loader | every field in the table above | the FND/REC narrative fields |
| reader-trace provider | nothing, unless the source is JSON | all TSV rows after the first |

## Canary 2 — WO90280 / `0x0F316`

Loaded object `WO90280-0x0F316` (regression anchor), plus `CONTROL/WO90280.md`.

Established, and preserved by the loader:

| Item | Value |
|---|---|
| packed parent span | `0x0F316..0x0F31E`, 8 bytes |
| subvector 1 | `0x0F316..0x0F31A`, 4 bytes, reader PC `0x45BFC` |
| subvector 2 | `0x0F31A..0x0F31E`, 4 bytes, reader PC `0x45C14` |
| access class | `PACKED_PARENT_WITH_TWO_INDEXED_SUBVECTORS` |
| index range | branch-selected lookup at `0x45BFC` / `0x45C14` clamps and derives index `R7` to 0..3 |
| byte source | prior target trace and the pinned Stage-16 listing, not a new raw read |

Explicitly unresolved:

- the upstream physical query;
- the downstream consumer boundary;
- the split of the XML object (WO90280 forbids a split in that work order);
- whether the two subvectors form one logical table.

The loader keeps both subranges and both reader PCs. It does not merge them. `is_target_proof` is false and `physical_semantics` is `UNRESOLVED` for both canaries, which is the correct boundary.

## Consequence for acceptance

A canary test cannot pass through the main CLI today. The smallest change that would let it pass is the opt-in direct-reader flag in G07 of `WORKER1_GAP_AND_FIX_REGISTER.tsv`, plus the candidate join from G02. Until then, any claim that the unified run explains these two objects is untested.

## Reproduce

```bash
cd EL19A-
D=$(cygpath -u "$(python -c 'import tempfile;print(tempfile.gettempdir())')")/w1canary
mkdir -p "$D"
git show HEAD:EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_object_register_v1.tsv > "$D/obj.tsv"
git show HEAD:EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_access_paths_v1.tsv > "$D/path.tsv"
# then load with load_direct_reader_audit using the pins in tools/sh705x_layout_audit.py
```

The committed bytes are used because this checkout has `core.autocrlf=true` and the working-tree CRLF copies fail the Git blob pin. The output of the run in this delivery is in `canary_load.stdout.txt`.
