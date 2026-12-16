# Axis-family gate validation

## Rule

A provisional target axis name is eligible only when all of the following hold:

1. The target axis bytes exactly match a numeric donor axis vector.
2. The donor and target axis roles agree.
3. The target axis is linked through the target catalogue to a table candidate.
4. That target table independently matches a unique donor table-name family by exact payload hash and exact geometry.
5. The donor axis occurrence belongs to that same exact table-name family.

An axis-vector match from an unrelated donor table family is retained as an abstention, not a name proposal. A table payload match with conflicting donor names does not establish table-family context and therefore cannot authorize an axis name. No scaling, units, donor breakpoints, or semantic equivalence are transferred.

## Regression coverage

- An exact vector/role match linked to a different donor table family must produce no axis match.
- An exact vector/role match without an exact target table payload/geometry match must produce no axis match.
- A unique table-family match with a unique axis name may add a tagged name-only provisional axis label.
- A conflicting table-family name blocks both its table lead and dependent axis name.
- Conflicting axis names under a unique table-family match remain an abstention.

## Reproduction

From the repository root:

```bash
python tests/test_nissan_template_library.py
python EVIDENCE/NISSAN_TEMPLATE_LIBRARY_V0_1/tests/test_build_nissan_template_library.py
python tests/test_auto_define_rom.py

python tools/auto_define_rom.py "VERSA f501.bin" \
  --out-dir out/el19a_template_library_axis_family_gate \
  --stem EL19A_library \
  --mode full \
  --rebuild-kb \
  --flow-mode cfg
```

The dedicated GitHub Actions workflow runs these suites, regenerates the full-mode preview, checks XML validity and family provenance, and preserves the generated output bundle as a workflow artifact.
