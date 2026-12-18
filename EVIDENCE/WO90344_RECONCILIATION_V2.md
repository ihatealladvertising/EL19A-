# WO90344 Reconciliation V2

Input benchmark JSON SHA-256: `1457b975f4c16f0cb9d9c9fdec41f392c28d64f5de815354cd3007ac74fea5f9`

- Runs: 11
- All runs success: True
- All scan-time pins match report pins: True

## Binding dispositions (all vectors)

- abstained: 1769
- accepted: 0
- ambiguous: 41076
- provisional: 275
- rejected: 2169

## Binding recall (EL19A pattern-first)
```
{
  "note": "Association edges are proposals, not completed bindings. Pattern decisions are read from table_binding_decisions.json; final dispositions are separate from edge presence. Helper consumer evidence remains a separate measurement.",
  "helper_consumer_bound_count": 0,
  "pattern_association_edge_vector_count": 59,
  "pattern_exact_structural_edge_vector_count": 59,
  "pattern_accepted_decision_vector_count": 0,
  "pattern_provisional_decision_vector_count": 10,
  "pattern_ambiguous_decision_vector_count": 59,
  "pattern_rejected_decision_vector_count": 21,
  "pattern_abstained_decision_vector_count": 18,
  "pattern_no_decision_vector_count": 0,
  "pattern_decision_row_count": 221,
  "combined_helper_or_pattern_edge_count": 59,
  "combined_helper_or_accepted_decision_count": 0,
  "combined_helper_or_accepted_decision_rate": 0.0
}
```

Held-out SH705x portability: UNVERIFIED.
