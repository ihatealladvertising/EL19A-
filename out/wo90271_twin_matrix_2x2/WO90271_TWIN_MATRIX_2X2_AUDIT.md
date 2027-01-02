# WO90271 2x2 twin-matrix structural reconstruction

**Disposition:** READ_ONLY / RECORD_ONLY. Correction pass 2. The repository is
unchanged. No physical sensor, actuator, RPM, load, temperature, torque or
transmission meaning is assigned. No work-order class label is assigned.
`wo_class_label` is `RESERVED_NOT_ASSIGNED` in every row.

## 0. What this pass corrects

* The old class names `1_..` to `4_..` were byte-pattern names that sounded like
  work-order classes. They are now explicit equality signatures `SIG_01` to
  `SIG_15`, one per partition of the four images.
* The earlier test `EL19A = BB13D` and `EL13A = 9AH3E` was a strict cross-engine
  mirror test. It is kept as a separate flag. It is not the work-order class-3
  definition and its zero result does not close that class.
* The 46 within-pair-conserved roots are now `SIG_02`, a structural signature.
  They are not displacement candidates: no common function, unit or arithmetic
  term is shown here.
* The four roots with an equal MR20 pair and a differing MR18 pair now carry the
  explicit tag `MR20_PAIR_EQUAL_MR18_PAIR_DIFFERS` and stay residuals.
* A six-pair equality truth table for all 109 roots and 99 axes is a new output.
* The 108 / 99 / 14-plus-control populations are reconciled in section 6.

## 1. Work-order definitions and what this matrix can test

| Work-order class | Definition (WO90271 section A) | What this matrix supplies | Status |
|---|---|---|---|
| 1 Hardware invariant | conserved across both engines and both transmissions | four-way same-address byte equality (`SIG_01`) | candidate only, not proven |
| 2 Displacement candidate | within-engine pair differs across engines, plus common function, compatible units and arithmetic or a displacement term | structural signature `SIG_02` | functional contract absent, not a candidate |
| 3 MT/CVT driveability candidate | both within-engine pairs differ, plus matching functional behavior and transmission or mode-gate evidence | structural precondition and two mirror flags | functional contract absent, not evaluated |
| 4 Other residual | any other byte pattern | split into the remaining signatures | retained residual |

The matrix tests bytes only. It has no reader, selector, mode gate, unit or
arithmetic evidence. So it can list structural preconditions. It cannot promote an
object to a work-order class.

## 2. Structural signatures

Letters: A = EL19A, B = EL13A, C = BB13D, D = 9AH3E. A bar separates unequal
groups. The list has all 15 possible partitions, so zero counts are visible.

| ID | Signature | Meaning | Roots | Axes |
|---|---|---|---:|---:|
| SIG_01 | `ABCD` | ALL_FOUR_EQUAL | 2 | 1 |
| SIG_02 | `AB|CD` | WITHIN_ENGINE_PAIRS_EQUAL_CROSS_ENGINE_DIFFERENT | 46 | 51 |
| SIG_03 | `AC|BD` | CROSS_ENGINE_EQUAL_WITHIN_ENGINE_DIFFERENT | 0 | 0 |
| SIG_04 | `AD|BC` | SWAPPED_CROSS_ENGINE_EQUAL | 0 | 0 |
| SIG_05 | `ABC|D` | EL19A_EL13A_BB13D_EQUAL_9AH3E_DIFFERS | 0 | 2 |
| SIG_06 | `ABD|C` | EL19A_EL13A_9AH3E_EQUAL_BB13D_DIFFERS | 0 | 0 |
| SIG_07 | `ACD|B` | EL19A_BB13D_9AH3E_EQUAL_EL13A_DIFFERS | 1 | 0 |
| SIG_08 | `A|BCD` | EL13A_BB13D_9AH3E_EQUAL_EL19A_DIFFERS | 1 | 0 |
| SIG_09 | `AB|C|D` | EL19A_EQUAL_EL13A_ONLY | 46 | 41 |
| SIG_10 | `AC|B|D` | EL19A_EQUAL_BB13D_ONLY | 0 | 0 |
| SIG_11 | `AD|B|C` | EL19A_EQUAL_9AH3E_ONLY | 0 | 0 |
| SIG_12 | `A|BC|D` | EL13A_EQUAL_BB13D_ONLY | 0 | 0 |
| SIG_13 | `A|BD|C` | EL13A_EQUAL_9AH3E_ONLY | 0 | 1 |
| SIG_14 | `A|B|CD` | BB13D_EQUAL_9AH3E_ONLY | 2 | 2 |
| SIG_15 | `A|B|C|D` | ALL_FOUR_DIFFERENT | 11 | 1 |

Totals: 109 root objects and 99 axis objects. `SIG_03` is the strict cross-engine mirror pattern (A = C and B = D, A not equal to B). It has a root count of 0 and an axis count of 0. The two root mirrors that do hold belong to `SIG_01`, where all four images are equal.

## 3. Equality truth table

The truth table reports six pairwise comparisons for every object. Four of them
are the 2x2 cells. The other two are swap checks. They are needed because a
swapped pattern would hide in the four cells.

`WO90271_TWIN_MATRIX_2X2_EQUALITY_TRUTH_TABLE.tsv` holds every row: object kind,
object id, address, extent, six equality flags, six byte-difference counts, the
signature id, the signature name, the four work-order preconditions, the
asymmetric tag and the reserved class label.

### 3.1 The four 2x2 cells plus two swap checks

| Cell | Comparison | Description | Roots equal / differ | Axes equal / differ |
|---|---|---|---:|---:|
| C1_MR18_WITHIN_ENGINE | EL19A vs EL13A | MR18 MT versus MR18 CVT at the same address | 94 / 15 | 95 / 4 |
| C2_MR20_WITHIN_ENGINE | BB13D vs 9AH3E | MR20 MT versus MR20 CVT at the same address | 52 / 57 | 54 / 45 |
| C3_MT_CROSS_ENGINE | EL19A vs BB13D | MR18 MT versus MR20 MT at the same address | 3 / 106 | 3 / 96 |
| C4_CVT_CROSS_ENGINE | EL13A vs 9AH3E | MR18 CVT versus MR20 CVT at the same address | 3 / 106 | 2 / 97 |
| X1_MR18_MT_MR20_CVT | EL19A vs 9AH3E | MR18 MT versus MR20 CVT (swap check) | 3 / 106 | 1 / 98 |
| X2_MR18_CVT_MR20_MT | EL13A vs BB13D | MR18 CVT versus MR20 MT (swap check) | 3 / 106 | 3 / 96 |

The two `C3` and `C4` cells are cross-engine comparisons. Their counts are
payload bytes equal at the same address. They are not a functional match.

### 3.2 Work-order preconditions

| Precondition | Roots | Axes |
|---|---:|---:|
| four-way equal (`SIG_01`) | 2 | 1 |
| within-pair equal, cross-engine differ (`SIG_02`) | 46 | 51 |
| both within-engine pairs differ (class-3 precondition only) | 11 | 2 |
| both cross-engine mirrors equal (old strict test) | 2 | 1 |

The class-3 precondition is necessary but not sufficient. The work order also
needs matching functional behavior and transmission or mode-gate evidence.
Neither exists in this matrix.

The mirror count of 2 root objects and 1 axis object is not a
class-3 result by itself. Those objects are four-way equal, so both mirrors hold
trivially.
The strict test is the mirror among objects that meet the precondition. Its count is 0 roots and 0 axes.
That only shows the strict mirror test fails. It does not show that the class-3
population is empty.

## 4. Residual split

Residuals are every signature other than `SIG_01` and `SIG_02`. Counts above show
the exact pattern of each one. The old single `4_OTHER_RESIDUAL` bucket no longer
exists as a label.

| Asymmetric tag | Roots | Axes |
|---|---:|---:|
| `MR20_PAIR_EQUAL_MR18_PAIR_DIFFERS` | 4 | 2 |
| `MR18_PAIR_EQUAL_MR20_PAIR_DIFFERS` | 46 | 43 |
| `MT_CROSS_ENGINE_EQUAL_CVT_CROSS_ENGINE_DIFFERS` | 1 | 2 |
| `CVT_CROSS_ENGINE_EQUAL_MT_CROSS_ENGINE_DIFFERS` | 1 | 1 |

An object can carry more than one tag, so the counts cannot be added into a total.

Roots with an equal MR20 pair and a differing MR18 pair: 4.

| Root | Signature | EL19A/EL13A diff | BB13D/9AH3E diff |
|---|---|---:|---:|
| `0x0F276` | `A|B|CD` | 8 | 0 |
| `0x0F326` | `ACD|B` | 4 | 0 |
| `0x10286` | `A|BCD` | 26 | 0 |
| `0x10BC8` | `A|B|CD` | 9 | 0 |

These stay residuals. An equal MR20 pair with a differing MR18 pair is not
evidence of an MR20-only residual class. These roots split into 3 different equality
patterns, so they are not one group either.

## 5. Population reconciliation

| Population | Count | Derivation | Check |
|---|---:|---|---|
| V22_TOP_LEVEL_TABLES | 374 | XML rom children with tag table | OBSERVED |
| ELIGIBLE_ROOTS | 108 | top-level table owning at least one eligible child raw axis | ASSERT_EQ_108 |
| CONTROL_TABLE_NO_CHILD_AXIS | 1 | raw 3D top-level table 0x0AFF2 with no eligible child axis | ASSERT_PRESENT |
| ROOT_OBJECTS_COMPARED | 109 | 108 eligible roots + 1 control table | ASSERT_EQ_109 |
| CHILD_AXES | 99 | eligible child axis deduplicated by storageaddress | ASSERT_EQ_99 |
| EL19A_EL13A_DIFFERING_ROOTS | 14 | eligible roots with byte difference at the same address | ASSERT_EQ_14 |
| LEGACY_NON_AXIS_TABLES | 15 | 14 differing eligible roots + control 0x0AFF2 | ASSERT_EQ_15 |
| LEGACY_ARTIFACT_ROWS | 114 | 99 axis rows + 15 non-axis tables | ASSERT_EQ_114 |
| AXES_UNDER_DIFFERING_ROOT | 10 | axis whose parent root is in the 14-root differing set | OBSERVED |
| AXES_DIFFERING_SAME_ADDRESS | 4 | axis with byte difference at the same address EL19A vs EL13A | OBSERVED |

Main points:

* 108 is the eligible root count. It is not an axis count.
* 109 is 108 plus the control table `0x0AFF2`.
* 99 is the deduplicated child-axis count. Axes are not roots.
* 14 is the EL19A/EL13A differing eligible-root count. It excludes the control.
* 15 is 14 plus the control. It reproduces the old non-axis set.
* 114 is 99 plus 15. It reproduces the old artifact row count.

## 6. EL19A versus EL13A differing roots

| Root | Extent | Child axis? | EL19A/EL13A diff | BB13D/9AH3E diff | Signature |
|---|---:|---|---:|---:|---|
| `0x0AFF2` | 16 | NO | 16 | 11 | `A|B|C|D` |
| `0x0B012` | 256 | YES | 204 | 213 | `A|B|C|D` |
| `0x0B112` | 256 | YES | 249 | 256 | `A|B|C|D` |
| `0x0B212` | 256 | YES | 254 | 188 | `A|B|C|D` |
| `0x0B756` | 128 | YES | 56 | 124 | `A|B|C|D` |
| `0x0C0D6` | 512 | YES | 150 | 452 | `A|B|C|D` |
| `0x0D456` | 512 | YES | 403 | 314 | `A|B|C|D` |
| `0x0D656` | 512 | YES | 399 | 362 | `A|B|C|D` |
| `0x0F0C2` | 8 | YES | 8 | 2 | `A|B|C|D` |
| `0x0F276` | 8 | YES | 8 | 0 | `A|B|CD` |
| `0x0F326` | 8 | YES | 4 | 0 | `ACD|B` |
| `0x10286` | 32 | YES | 26 | 0 | `A|BCD` |
| `0x10BC8` | 16 | YES | 9 | 0 | `A|B|CD` |
| `0x121C4` | 512 | YES | 403 | 66 | `A|B|C|D` |
| `0x123C4` | 512 | YES | 399 | 208 | `A|B|C|D` |

The control table `0x0AFF2` has signature `A|B|C|D` and has no eligible child
axis. It shows that differing table payloads and differing axis payloads are
separate populations.

Child axes under a differing root: 10 of 99.
Axes that differ at the same address: 4 (`0x1072C`, `0x10BD8`, `0x1133A`, `0x12E18`).

| Axis | Extent | Parent roots | In differing set | Signature |
|---|---:|---|---|---|
| `0x0E0E2` | 16 | 0x0B012|0x0B112|0x0B212 | 0x0B012|0x0B112|0x0B212 | `AB|C|D` |
| `0x0E2C1` | 8 | 0x0F276|0x0F326 | 0x0F276|0x0F326 | `AB|C|D` |
| `0x0E3B3` | 8 | 0x0F0C2 | 0x0F0C2 | `AB|C|D` |
| `0x0FB02` | 32 | 0x0C0D6 | 0x0C0D6 | `AB|C|D` |
| `0x0FBF0` | 32 | 0x0C0D6 | 0x0C0D6 | `AB|CD` |
| `0x0FD3C` | 16 | 0x0B756 | 0x0B756 | `AB|CD` |
| `0x1072C` | 32 | 0x10286 | 0x10286 | `A|BD|C` |
| `0x10BD8` | 16 | 0x10BC8 | 0x10BC8 | `A|B|CD` |
| `0x1133A` | 32 | 0x0D456|0x0D656 | 0x0D456|0x0D656 | `A|B|C|D` |
| `0x12E18` | 32 | 0x121C4|0x123C4 | 0x121C4|0x123C4 | `A|B|CD` |

A differing parent payload does not imply a differing child axis payload.

## 7. Whole-image pairwise context

| Pair | Different bytes | Runs | First difference |
|---|---:|---:|---|
| EL19A_EL13A | 3708 | 952 | 0x08200 |
| BB13D_9AH3E | 19028 | 4069 | 0x08200 |
| EL19A_BB13D | 913177 | 19529 | 0x00000 |
| EL19A_9AH3E | 915153 | 19589 | 0x00000 |
| EL13A_BB13D | 913266 | 19482 | 0x00000 |
| EL13A_9AH3E | 915236 | 19519 | 0x00000 |

These counts cover the full common extent. The FF placeholder prefix and the
different image layouts dominate them. They are not evidence of a calibration
relationship on their own.

## 8. Relocated payloads and containment

A relocated match means the exact payload bytes appear elsewhere in that image.
It does not mean the same object, address, reader or consumer. Same-address
equality and relocated equality are never merged.

| Population | Containment pattern | Objects |
|---|---|---:|
| roots | MR18_ONLY_NO_DONOR_MATCH | 11 |
| roots | PARTIAL_DONOR_PRESENCE | 48 |
| roots | PRESENT_IN_ALL_FOUR | 50 |
| axes | MR18_ONLY_NO_DONOR_MATCH | 1 |
| axes | PARTIAL_DONOR_PRESENCE | 35 |
| axes | PRESENT_IN_ALL_FOUR | 63 |

Partial matches keep the leading equal byte count and the longest payload prefix
found anywhere. A prefix of 8 or more bytes is noted, never promoted. Degenerate
repeated payloads keep their exact occurrence total.

## 9. Limitations

* Equal bytes at the same address do not prove the same query, geometry meaning
  or consumer.
* The two DAT images are application transfers. Their `0x00000-0x081FF` prefix is
  an FF placeholder, so matches there are not firmware evidence.
* Short and repeated payloads can match at many offsets. Repeat counts are kept.
* No reader, interpolation, producer, selector, mode gate or actuator path is
  traced here.
* Work-order classes 1 to 4 need functional-contract evidence. This matrix has
  none, so all class labels stay reserved.

## 10. Reproduction

```
python wo90271_twin_matrix_2x2.py --repo-root <repo> --out-dir <scratch>
```

The script is deterministic. Two runs produce byte-identical files.
