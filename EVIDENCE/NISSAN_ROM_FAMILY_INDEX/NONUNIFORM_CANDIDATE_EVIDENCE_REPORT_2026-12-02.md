# WO90015 — Non-uniform candidate evidence audit (bounded checkpoint)

**Date:** 2026-12-02  
**Disposition:** PARTIAL / NO PROMOTION  
**Source:** WO90014 G35 and MR18 artifacts; full-geometry source SHA-256 `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623`.

## Candidate population

| Cohort | Both-endpoint-nonuniform pair rows | Distinct endpoint observations | Exact-payload + compatible geometry | Changed payload, same address/geometry |
|---|---:|---:|---:|---:|
| G35/VQ35DE | 715 | 465 | 711 | 4 |
| MR18 | 756 | 626 | 727 | 29 |

All 1,471 rows remain hypotheses. The row-level checkpoint retains original pair IDs, both endpoint observation IDs, image IDs, decoded SHA-256, addresses, extents, storage/geometry fields, payload hashes and constant-fill flags.

## Axis evidence

- Candidate artifact includes axis storage-type descriptors for 157 distinct G35 endpoints and 420 distinct MR18 endpoints.
- Raw axis payload bytes and decoded axis values are not present in the candidate artifact. No axis-value or conversion claims are made.
- Selected rows have no geometry/axis conflict flags, but this is not independent axis validation.

## Reader/query/RAM/consumer evidence

Six MR18 pair rows (two distinct EL19A observations) have exact reader-trace matches after matching decoded ROM SHA-256 + address + extent + payload SHA-256:

- `0x10F8A`, 64 bytes, payload `55319d90…1dfed1b`: reader call `0x648D8`, explicit axis pointer `0x0F712`, query assembled from `FFFF1064/FFFF1066` plus `FFFF10A0`, result staging `FFFF10E2`, downstream `sub_648A6`. Query operand provenance remains partial/unresolved and physical meaning is unresolved.
- `0x0F10E`, 16 bytes, payload `366fa16a…3003605`: reader call `0x85B2E`, query source `UBYTE[FFFF84B8]`, result staging `FFFF29F6` / `FFFF37AE`, first meaningful consumer `sub_85AF4` zero/nonzero qualification. No table physical role is inferred.

These traces apply only to the exact EL19A image. They are not borrowed for EL13A or 8W83B. No matching exact-ROM reader trace was found for G35.

## XML/A2L source independence

- G35 image-linked document provenance exists for three of the four decoded images; AM607 has no exact decoded-image document link in the audited document index. CM37A links to one `independent` document (`CF42C.xml`) plus several `near_duplicate` documents. AM905 and AM91A links are near-duplicate class.
- MR18: no audited XML document is linked to the three selected decoded image hashes.
- These are document-to-image associations, not candidate-level XML declaration joins. The authoritative 431,940-row payload crosswalk was not read in this bounded checkpoint, so no XML declaration is counted as a candidate match or vote.

## Source-row reconciliation and stop reason

The full-geometry export SHA-256 is pinned and the candidate artifact preserves endpoint observation IDs, but this checkpoint did not independently rejoin all 1,471 pair rows to the full export. The row-level TSV therefore marks this limitation explicitly rather than claiming a completed full-row reconciliation.

**No-go:** no candidate is promoted to a calibration concept or evolution event. Complete WO90015 by independently joining every observation ID to the pinned full-geometry rows and looking up candidate payload hashes in the authoritative XML crosswalk, then inspect raw axis payload/value evidence where available.
