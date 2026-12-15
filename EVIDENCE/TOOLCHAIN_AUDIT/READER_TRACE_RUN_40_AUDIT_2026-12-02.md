# Reader-trace production run #40 — actual execution audit

**Run:** [46788215826](https://github.com/ihatealladvertising/EL19A-/actions/runs/46788215826) · **Artifact:** `el19a-production-static-flow-0f10e-10f8a` · **Result:** successful

## Exact execution

- Run #40 was triggered by a push and executed on `ubuntu-latest` with Python 3.11.
- GitHub run `head_sha`: `376b981da617c825435ddfdf35b9a18ff789775e`; job log records its actual checkout as `b8a594ea514ff44cadb5342986c68b1eac6e22ed`.
- ROM: `VERSA f501.bin`, 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Listing archive SHA-256: `8f88f711a585afd56d0541f56c4bc6bb0a4c57a0d58016258fde5c2f1916cc42`; extracted LST member size 27,045,080 bytes, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Catalogue SHA-256: `022042cf53d014a1dc71cf08632fa46d2161ac37574ede2f5f63f497a8327c70`.
- Tool chain: `tools/export_reader_trace_static_flow.py`, `tools/build_static_indices.py`, `tools/reader_trace_static_flow_adapter.py`.

## Target results

| Target | Payload/shape | Per-call rows | Helper/call PC | Warnings | Graph |
|---|---|---:|---|---:|---|
| 0x0F10E | 16x1 UBYTE; 16 bytes | 1 | sub_22E10 / 0x85B2E | 1 | 30 nodes, 31 edges |
| 0x10F8A | 32x1 UWORD; 64 bytes | 5 | sub_22FAC / 0x648D8 | 0 | 20 nodes, 19 edges |

### 0x0F10E — pass with unresolved discrepancy

The selected call records query source `R5 <- FFFF84B8` and two tainted byte stores to `FFFF29F6` and `FFFF37AE`. The target is not present in `discovered_tables_catalog.csv`; the run uses an explicit address seed only. The manifest retains a warning that the reported implicit grid `0,16,...,224` conflicts with index-15 arithmetic at 240. The graph preserves this as unresolved. The prior provisional name “Cranking Fuel Value vs Coolant” and donor hypothesis `mTSTNGTM` are not promoted; physical identity stays unresolved.

### 0x10F8A — call-site corroborated, semantics still incomplete

The target is a 32-point UWORD value curve with an explicit 32-point UWORD axis at 0x0F712. The catalogue row is present. Required call PC 0x648D8 is verified as `jsr @r2`, instruction bytes `42 0B`, with ROM-byte-concordance. The selected call writes a tainted UWORD to RAM `FFFF170C`; its `q_inputs` array is empty. The five per-call records include other query-input observations, so retain per-call identity rather than flattening them. The graph resolves the listing-provenance boundary but retains two unresolved boundaries around forward query operands and physical input/output domain.

## Important limits

- Both manifests explicitly say the existing static tracker was reused; no independent instruction re-decode was claimed.
- Both enriched graph extensions set `semantics_promoted=false`; physical identity remains unresolved.
- 0x0F10E was transcribed from prior WO70013/FND-000026 evidence with no independent LST decode in the graph.
- This is one VERSA ROM, two target addresses, not a multi-ROM run or full corpus scan.
- The upload artifact is 15,786 bytes, SHA-256 `57e9bcb0f99c031475916429fe3e85cd626acfe7439a4a1754270c7cdabe40db`. All six artifact members exist at their expected repository paths. Job log reported the outputs unchanged, so no new publication commit was created by run #40.

## Published output paths

- `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E_static_flow_calls.json` (1045 characters; Git blob SHA-1 `d430f1002f6748647920549d6fe940112ca46ffa`)
- `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E_static_flow_manifest.json` (3355 characters; Git blob SHA-1 `6716495cf744d2de7cd014d97177db3ab11063ea`)
- `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E.reader_trace.production_enriched.json` (31505 characters; Git blob SHA-1 `8a9e7c1683d61ca0ab2559578631d9d71ecb8f8a`)
- `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_10F8A_static_flow_calls.json` (2242 characters; Git blob SHA-1 `d5377d1610a3b2e3453cc306f68f766c180d1917`)
- `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_10F8A_static_flow_manifest.json` (3085 characters; Git blob SHA-1 `c9d4f66f8fe8cf0868f5107fd4601322fe80d8fa`)
- `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_10F8A.reader_trace.production_enriched.json` (24575 characters; Git blob SHA-1 `16cff444bc3bace3b2bfc478e6bf0e0ed965ebf3`)