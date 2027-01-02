# WO90271 Worker 2 — independent equality-signature audit

**Disposition:** READ_ONLY / RECORD_ONLY. Scratch outputs only. No repository
file, ROM, LST, A2L, XML, reader source, manifest, CONTROL/ record, EVIDENCE/
file or work-order state was changed. No work-order class label is assigned;
every row keeps `RESERVED_NOT_ASSIGNED`. No physical sensor, actuator, engine,
front/back, left/right or transmission meaning is assigned here.

## 1. What was recomputed and how

The audit does not read a signature id from the corrected outputs as an input.
For every compared object it reloads the four decoded images, slices the
`EL19A` extent at the object address, and builds the equality partition itself.

| Step | Source of truth used here |
|---|---|
| Object identity and extent | V22 XML parsed fresh (rule in section 2) |
| Byte payloads | four decoded images, SHA-256 checked against the pinned values |
| Six pairwise flags | direct `bytes` comparison of the slices |
| Signature | canonical partition of the four slices, joined by `\|` |
| Recorded comparison | the 2x2 correction outputs, read only to compare |

Image identities actually used: EL19A `VERSA f501.bin`
(`bfe037e8...f64fd6a`), EL13A `23710-EL13A-08-C11-MR18DE-CVT.bin`
(`50acb08f...d1af54a`), BB13D `23710BB13D.dat` (`bdddc14b...a1f1c16`) and
9AH3E `237109AH3E.dat` (`c10df3d2...296aa7`). The two DAT members are
application transfers; their `0x00000-0x081FF` prefix is an FF placeholder.

## 2. Eligibility rule rebuilt from the XML

An eligible axis is a `<table>` child of a top-level table whose `type`
contains `Axis`, whose `scaling` contains `Raw`, whose stored extent
`width x sizex x sizey` is at least 8 bytes, and which has a
`storageaddress`; duplicates collapse on the address. A root is eligible if it
owns at least one such child.

## 3. Part A results

* Objects recomputed: **208** (109 root objects, 99 axis objects).
* Objects with any field disagreement: **0**.
* Fields cross-checked per object: 27 (six equality flags, six byte-difference counts, extent, signature id and
  name, four preconditions, asymmetric tag, reserved class label).

| Check | Result |
|---|---|
| 1. Six pairwise flags vs direct byte comparison | 208 agree, 0 disagree |
| 2. Signature matches the recomputed partition | 208 agree, 0 disagree |
| 3. All 15 partitions listed, zero counts kept | 15 of 15 rows agree, 6 zero-count rows present |
| 4. Root and axis totals by signature | 109 roots, 99 axes |
| 5. Preconditions and asymmetric tags | 208 condition sets agree, 208 tag sets agree |
| 6. Population reconciliation | 10 of 10 rows agree |

### 3.1 Signature distribution, recomputed

| Signature | ID | Name | Roots | Axes |
|---|---|---|---:|---:|
| `ABCD` | SIG_01 | ALL_FOUR_EQUAL | 2 | 1 |
| `AB|CD` | SIG_02 | WITHIN_ENGINE_PAIRS_EQUAL_CROSS_ENGINE_DIFFERENT | 46 | 51 |
| `AC|BD` | SIG_03 | CROSS_ENGINE_EQUAL_WITHIN_ENGINE_DIFFERENT | 0 | 0 |
| `AD|BC` | SIG_04 | SWAPPED_CROSS_ENGINE_EQUAL | 0 | 0 |
| `ABC|D` | SIG_05 | EL19A_EL13A_BB13D_EQUAL_9AH3E_DIFFERS | 0 | 2 |
| `ABD|C` | SIG_06 | EL19A_EL13A_9AH3E_EQUAL_BB13D_DIFFERS | 0 | 0 |
| `ACD|B` | SIG_07 | EL19A_BB13D_9AH3E_EQUAL_EL13A_DIFFERS | 1 | 0 |
| `A|BCD` | SIG_08 | EL13A_BB13D_9AH3E_EQUAL_EL19A_DIFFERS | 1 | 0 |
| `AB|C|D` | SIG_09 | EL19A_EQUAL_EL13A_ONLY | 46 | 41 |
| `AC|B|D` | SIG_10 | EL19A_EQUAL_BB13D_ONLY | 0 | 0 |
| `AD|B|C` | SIG_11 | EL19A_EQUAL_9AH3E_ONLY | 0 | 0 |
| `A|BC|D` | SIG_12 | EL13A_EQUAL_BB13D_ONLY | 0 | 0 |
| `A|BD|C` | SIG_13 | EL13A_EQUAL_9AH3E_ONLY | 0 | 1 |
| `A|B|CD` | SIG_14 | BB13D_EQUAL_9AH3E_ONLY | 2 | 2 |
| `A|B|C|D` | SIG_15 | ALL_FOUR_DIFFERENT | 11 | 1 |

The recorded summary holds all 15 partitions, so the zero-count signatures
(`SIG_03`, `SIG_04`, `SIG_06`, `SIG_10`, `SIG_11`, `SIG_12`) stay visible. The
independent rebuild reproduces each count and each name.

### 3.2 Population reconciliation, recomputed

| Population | Recomputed | Recorded | Derivation | Verdict |
|---|---:|---:|---|---|
| V22_TOP_LEVEL_TABLES | 374 | 374 | XML rom children with tag table | AGREE |
| ELIGIBLE_ROOTS | 108 | 108 | 108 expected: top-level table owning an eligible raw child axis | AGREE |
| CONTROL_TABLE_NO_CHILD_AXIS | 1 | 1 | 0x0AFF2 is a top-level table with no eligible child axis | AGREE |
| ROOT_OBJECTS_COMPARED | 109 | 109 | 108 eligible roots + control | AGREE |
| CHILD_AXES | 99 | 99 | 99 expected: eligible child axis deduplicated by address | AGREE |
| EL19A_EL13A_DIFFERING_ROOTS | 14 | 14 | 14 expected: eligible roots with a same-address byte difference | AGREE |
| LEGACY_NON_AXIS_TABLES | 15 | 15 | 15 expected: 14 differing roots + control table, recomputed from the legacy TSV | AGREE |
| LEGACY_ARTIFACT_ROWS | 114 | 114 | 114 expected: 99 axes + 15 non-axis rows | AGREE |
| AXES_UNDER_DIFFERING_ROOT | 10 | 10 | axis whose parent root is in the 14-root set | AGREE |
| AXES_DIFFERING_SAME_ADDRESS | 4 | 4 | axis with EL19A/EL13A same-address difference | AGREE |

The six asserted populations hold: 108 eligible roots, 99 unique eligible
child axes, 14 eligible roots differing EL19A vs EL13A, one separate
`0x0AFF2` control with no eligible child axis, 15 non-axis comparison rows and
99 + 15 = 114 legacy mixed rows.

### 3.3 Earlier raw-axis census rerun

The pinned audit script `out/wo90271_raw_axis_audit/wo90271_raw_axis_census_audit.py` was rerun from its pinned
inputs into `raw_axis_rerun/`.

| Quantity | Recorded | Reproduced |
|---|---:|---:|
| Eligible roots | 108 | 108 |
| Unique eligible child axes | 99 | 99 |
| Match in at least one of six MR20 images | 84 | 84 |
| Match in all six MR20 images | 45 | 45 |
| EL19A/EL13A differing eligible roots | 14 | 14 |
| EL19A/EL13A differing rows in the wider 15-row table set | 15 | 14 + 1 control table |

Verdict: **REPRODUCES_108_99_84_45**. The 108 / 99 / 84 / 45 set
reproduces from the pinned inputs. The census's 15 is the wider 15-row table
population (14 differing eligible roots plus the `0x0AFF2` control), not the
14-root eligible set; both numbers are recorded and stay separate.

## 4. Part B — linkage inventory

`WO90271_PRIORITY2_AXIS_QUERY_LINKAGE.tsv` holds one row per eligible axis
(99 rows). Evidence classes stay separate in their own columns:

* exact byte match (`*_match_count`, `*_offsets`) - the full payload appears in
  that image, at any offset;
* same-address match (`*_same_address`) - the payload sits at the same address;
* reader object relation (`direct_reader_object_*`) - exact extent, contains,
  inside, or partial overlap against an audited direct-reader object;
* recorded query evidence (`query_*`, `selector_or_branch_gate`,
  `first_consumer_recorded`, `citation_pcs`) - what the source records say;
* reader/query lineage (`reader_query_linkage_status`) - the highest class that
  the available records support.

A payload match never implies a shared reader. A reader object overlap never
implies a query path. `RECORDED_QUERY_PATH_TARGET_SIDE` means the target-side
records name a query path; it is not a donor-path proof.

### 4.1 Objective coverage score

The score uses only whether evidence exists, never guessed importance. Maximum
7 points:

| Weight | Condition |
|---:|---|
| 3 | a target-side query record with status `TARGET_PROVEN` exists for the axis |
| 2 | otherwise, a `SH7058_CONSENSUS` query record exists |
| 1 | an EL19A reader callsite is recorded for the axis |
| 1 | an audited direct-reader object contains the axis exactly (or overlaps it) |
| 1 | the axis is four-way equal and its MR20 pair also matches at the same address |
| 1 | at least one matching donor image has a scanner export |

Tiers: A = 6 or more, B = 4 to 5, C = 2 to 3, D = 1 or less.

The scale has 7 points, but the reader-object point does not fire for any of the
99 axes: no audited direct-reader object covers an eligible axis address. The
reachable maximum today is therefore 6, and tier A needs a target-proven query
record, an EL19A reader callsite and a matching donor export at the same time.

| Tier | Axes |
|---|---:|
| A | 0 |
| B | 18 |
| C | 55 |
| D | 26 |

| Linkage status | Axes |
|---|---:|
| `NO_READER_EVIDENCE` | 9 |
| `RECORDED_QUERY_PATH_TARGET_SIDE` | 15 |
| `RECORDED_READER_PATH_TARGET_SIDE` | 74 |
| `STRUCTURAL_QUERY_CANDIDATE_ONLY` | 1 |

Axes with no recorded query-source row: 0. Axes absent
from the census rerun output: 0.

Every one of the 99 axes has at least one recorded query-source row. 7 of those rows are placeholders with the status
`UNRESOLVED` and no query register, gate or consumer text:

`0x0DF2D`, `0x0F7D2`, `0x0FDF0`, `0x1005E`, `0x104BC`, `0x1293E`, `0x129DE`

No audited direct-reader object covers an eligible axis address. The 12
objects in `direct_index_object_register_v1.tsv` sit at non-axis addresses,
so `direct_reader_object_*` is `NONE` in every row. That is a coverage gap in
the audit, not evidence that no reader exists.

## 5. Limitations

* Equal bytes at the same address do not prove the same query, geometry, unit
  or consumer.
* The 2x2 set is four images. The six-image MR20 census is a wider but separate
  population and is never merged into the four-image signature.
* Reader coverage is limited to the 12 audited objects in
  `direct_index_object_register_v1.tsv`; most axes lie in no audited object.
* Scanner exports exist for VERSA, Qashqai, EL13A, 8W83B, EE310, CF48D, Tiida
  and EM62B only. BB13D, 9AH3E, 4ME6B, 9SA1A, 3HN8A and both 14ME6B revisions
  have no callsite census, so donor reader evidence for them is absent, not
  negative.
* `physical_domain` is `UNRESOLVED` in every recorded query row.

## 6. Reproduction

```
python wo90271_worker2_signature_and_linkage.py --repo-root <repo> --out-dir <scratch>
```

The script is deterministic: two runs give byte-identical outputs. It needs no
network access and writes only inside `--out-dir`.

