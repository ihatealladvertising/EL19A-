# WO90271 Priority 2 — evidence gaps and objective priority

**Disposition:** READ_ONLY / RECORD_ONLY. Staging only. No class label, no
physical meaning, no calibration promotion.

## 1. What the evidence supports today

| Statement | Support |
|---|---|
| 99 eligible axes carry a payload hash and parent roots | V22 XML + pinned images |
| 84 axes match at least one of the six MR20 images exactly | census rerun |
| 3 axes match at the same address in at least one MR20 image | census rerun |
| 87 axes have a recorded EL19A reader callsite | WO90258 / WO90282 records |
| 15 axes have a target-proven query record | WO90232 / WO90258 records |
| 0 axes sit inside an audited direct-reader object of exact extent | WO70090 register |
| 9 axes have no recorded reader callsite and no substantive query record | WO70090 register, query records |

## 2. Gaps, by kind

### 2.1 Missing inputs (not inferred)

* No scanner export exists for BB13D, 9AH3E, 4ME6B, 9SA1A, 3HN8A or the two
  14ME6B revisions. Their reader and query evidence is therefore absent, not
  empty.
* The audited direct-reader register holds 12 objects, and none of them covers
  an eligible axis address. No axis can therefore carry a reader-object
  relation, and a reader path for the axis population is not recorded anywhere
  in the selected sources.
* The Qashqai pilot JSON publishes counts only. Per-object donor reader rows are
  not present in it, so no donor reader candidate is claimed for any axis.

### 2.2 Unresolved evidence

* Every recorded query row keeps `physical_domain = UNRESOLVED`.
* `branch_or_gate` is recorded for some axes only; the others keep an explicit
  `NONE` in `selector_or_branch_gate`.
* `first_consumer` is recorded for some axes only; the rest keep `NONE`.
* Every axis has at least one query-source row. For the axes below the row is a
  placeholder with status `UNRESOLVED` and no register, gate or consumer:
  `0x0DF2D`, `0x0F7D2`, `0x0FDF0`, `0x1005E`, `0x104BC`, `0x1293E`, `0x129DE`.
* Axes with a `STRUCTURAL_CANDIDATE` query record only have a reader/table
  association. No query source, gate or consumer is established for them.

### 2.3 Structural-only axes

Axes in tier D have bytes and a query placeholder only. They cannot enter any
equivalence test yet. Their count is stated below, not ranked by guesswork.

## 3. Order of work this evidence supports

The order below follows evidence coverage, not guessed physical importance.

1. Tier B axes: bytes plus a recorded reader or query artefact. Tier A is
   empty today, so the first query-equivalence test starts at tier B.
2. Axes whose parent root is in the 14-root differing set: they carry a known
   EL19A/EL13A difference and can be checked against the differing payload, but
   a differing parent does not imply a differing child axis.
3. Tier C and D axes: bytes only. They need a scanner export or a reader trace
   before any equivalence test.

## 4. Tier and gap counts

| Tier | Axes | With query record | With EL19A callsite | With reader object |
|---|---:|---:|---:|---:|
| A | 0 | 0 | 0 | 0 |
| B | 18 | 18 | 16 | 0 |
| C | 55 | 55 | 53 | 0 |
| D | 26 | 26 | 18 | 0 |

Axes in the 14-root differing set: 10.

## 5. Boundary

* A payload match is not a function match.
* A reader object is not a proven query path.
* No EL19A RAM address is transferred into an MR20 image.
* The 108-root, 99-axis, 14-root, `0x0AFF2`-control and 15-table populations
  stay separate in every output.
* Both 14ME6B revisions are separate image identities and stay outside the
  six-image denominator.
* The earlier WO90232 transient-axis correction stays in force: a transient
  axis reading is not a stored calibration object.

