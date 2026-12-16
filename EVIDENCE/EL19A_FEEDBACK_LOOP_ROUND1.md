# EL19A feedback loop — round 1

## Result

The generated XML was checked against the existing target-side trace evidence, and six definitions were fed back into the KB. The regenerated EL19A preview corrects those roles while retaining raw scaling; the updated KB then transferred useful labels to a separate SH7058 holdout ROM.

The feedback input is `EVIDENCE/EL19A_TARGET_FEEDBACK_V1.json`, pinned to decoded ROM SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` and V22 XML SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`. It promotes `0x128FE`/`0x12D58` as reciprocal lookup curves and `0x10EAA`/`0x10ECA`/`0x12B3E`/`0x12B5E` as paired envelope curves. The target query vectors remain raw because their physical meaning and engineering units are not established.

## Measured output

| Run | Tables / axes | Target verified | SH7058 consensus | Provisional | Resolved axes |
|---|---:|---:|---:|---:|---:|
| Previous weighted EL19A preview | 2,487 / 430 | 27 | 62 | 60 | 48 |
| Feedback EL19A round 2 | 2,487 / 430 | 33 | 59 | 60 | 54 |
| Qashqai MR20/SH7058 holdout | 2,865 / 759 | 0 | 28 | 93 | 39 |

Semantic and resolved-axis figures are the auto-definer match summary; tables and axes are the exported preview totals.

The EL19A preview gained six target-verified rows and six resolved axes without changing table coverage. It also removes the `Temperature Compensation Table` false label at `0x128FE`, corrects the `0x10EAA` twin relationship, and prevents unverified scaling from being carried onto the reciprocal lookup coordinates.

On the Qashqai holdout, address-free role names allowed four paired-curve surfaces (`0x1270A`, `0x1272A`, `0x140F4`, `0x14114`) to enter the SH7058-consensus set; three reciprocal-lookup slots (`0x10604`, `0x1293A`, `0x13E04`) remained provisional exemplar matches. Compared with the first-draft feedback-name run, consensus matches increased from 24 to 28 while provisional matches stayed at 93. This measures the effect of normalizing the feedback names, not a controlled comparison against a KB with no feedback. It is a useful transfer signal, not target confirmation. The first draft exposed that source RAM addresses in a definition name leak into holdout XML; the final names contain no EL19A addresses or RAM variables.

Outputs are preview-only:

- `out/el19a_feedback_loop_02/EL19A_feedback_round2.preview.xml`
- `out/el19a_feedback_holdout_qashqai_02/Qashqai_feedback_holdout_round2.preview.xml`

Both bundles validate. The holdout is `FID 1TRKH1HN6`, `SH705828N`, decoded ROM SHA-256 `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2`. No matching Qashqai listing was found in the repository or its archive, so its transferred labels still need a target-side trace before promotion.

## Next loop: trace only unresolved bridge edges

The existing target evidence already closes much of the proposed bridge work. Reuse it rather than repeating reader discovery or table-to-clamp tracing:

- The reciprocal readers are established: `0x68D58` queries `0x128FE` with `FFFF2C92` and writes `FFFF1784`; `0x6810A` queries `0x12D58` with `FFFF1784` and writes `FFFF1756`. `WO64832` also traces the `FFFF2C92` producer through the F3DE limiter and its downstream difference/event path. Do not retrace those edges.
- The envelope curves, axes, normalization, and clamp are established: `sub_7004E` writes the main result through `FFFF2B66/2B68/2B6A` to `FFFF345E`, and `sub_70168` produces mirror state `FFFF2C7A`. `sub_6FF48` is the known main clamp. The query inputs are snapshot-related (`FFFF84EA` mirrors `FFFF854A`), but their physical meaning remains unproven.

Prioritize these remaining questions:

1. **Reciprocal bridge:** trace only the first meaningful consumer of `FFFF1756`, including any immediate branch or transform. Compare it with the already documented main path and stop at its consequential demand, limit, or supervision boundary. This determines what the second lookup contributes without reopening either table reader or assuming units.
2. **Envelope decision:** trace the unresolved producer path for `FFFF854A` and the guarded update path for its `FFFF84EA` mirror, then the selection gates and first consequential consumers of `FFFF345E` and `FFFF2C7A`. Establish whether the paired results affect command staging or only supervision. Stop at the source/state boundary; do not repeat the known snapshot/mirror copy or scan unrelated writers.
3. **Command boundary, if reached:** continue from a newly joined demand/limit state only as far as a directly supported software command or hardware register. The ETC physical endpoint remains unresolved; use the existing actuator-boundary evidence and avoid a broad peripheral sweep.

For each pass, record one falsifiable chain: input/state producer → query RAM and transform → table/axis pair → first meaningful consumer → branch or command boundary. Rank by how many competing role hypotheses it can eliminate and how many neighboring tables share the signal. Keep `0x1031C` as a negative semantic control: its donor label remains provisional unless new target query/consumer evidence supports it. Stop at the strongest supported boundary; actuator closure is not required for every table.

## Reproduction

Rebuild the pinned KB and regenerate the EL19A preview with:

```powershell
python tools/auto_define_rom.py "VERSA f501.bin" --out-dir out\el19a_feedback_loop_02 --stem EL19A_feedback_round2 --mode full --flow-mode cfg --rebuild-kb
```

The next feedback batch should target the Qashqai consensus/provisional addresses only after a listing or equivalent target-side disassembly is available. Keep those labels provisional until that evidence is recorded.
