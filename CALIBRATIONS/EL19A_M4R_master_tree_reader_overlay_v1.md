# EL19A M4R master-tree reader-axis overlay — generation stage

This overlay is a deterministic post-generation stage for the EL19A + M4R master-tree XML. The repository commit that introduced the 441-object master tree (907b881ee2d47fa922d7d07a0f5a38953d16fff5) published the XML, coverage TSV, symbol index and manifest, but did not publish the one-off builder that assembled them. This overlay therefore provides the reusable generation step without changing the unrelated generic RomRaider preview exporter.

## Invocation

Run from the repository root after the master-tree XML builder has produced a fresh XML:

    python tools/apply_el19a_master_tree_reader_overlay.py \
      --input path/to/fresh_master_tree.xml \
      --target-rom "EVIDENCE/VERSA f501.bin" \
      --output path/to/EL19A_M4R_master_tree_v1.reader_axes.xml \
      --report path/to/EL19A_M4R_master_tree_v1.reader_axes_report.json

The applier verifies the target ROM SHA-256 against the overlay, requires the expected table count, checks each table's exact recorded pre-state, applies the stored child-axis records and description annotations, and verifies the after-state. It is idempotent when run twice. It refuses stale or conflicting input rather than guessing.

The new output should then be passed through the usual XML audit. The 295 tables without reader-orientation support remain unchanged.

## Replay source and current reference

- Overlay: CALIBRATIONS/EL19A_M4R_master_tree_reader_axis_overlay_v1.json
- Target ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Pre-overlay XML: blob 83e206c31e43a00b9aad30007f416ea01c50d98a at commit 907b881ee2d47fa922d7d07a0f5a38953d16fff5
- Gemini reference XML: blob e109d5cb304145e63f9c45fd6efd06cca144762f at commit 7110bc7303fac81a2a93908bd64d87aafae83c2f
- Reader source: blob 65fb811200ae6b1c66f2c939dd7aa6e3be3f61a1

The overlay preserves 8 ROM-axis additions, 19 X/Y corrections and one 2D curve Y-address correction. The reader source has 146 callsite observations. These artifacts originated in the same Gemini pass, so their agreement is reproducibility evidence, not wholly independent validation. The 295-table unverified remainder is explicit and is not silently upgraded.
