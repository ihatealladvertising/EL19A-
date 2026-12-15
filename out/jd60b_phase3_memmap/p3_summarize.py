#!/usr/bin/env python3
"""Phase 3: merge the raw results into raw/summary.json and print the key numbers."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p3_lib as P

raw = P.RAW
blocks = json.loads((raw / "blocks.json").read_text(encoding="utf-8"))
refs = json.loads((raw / "refs.json").read_text(encoding="utf-8"))
branches = json.loads((raw / "branches.json").read_text(encoding="utf-8"))

# cross-check against the Phase 2 baseline numbers
p2_image = json.loads((P.P2 / "raw" / "image24.json").read_text(encoding="utf-8"))
p2_refs = json.loads((P.P2 / "raw" / "absolute_refs.json").read_text(encoding="utf-8"))
checks = {
    "blocks_match_phase2": blocks["blocks"] == p2_image["blocks"]["total"] == 21302,
    "refs_match_phase2": refs["references"] == p2_refs["references"] == 2341,
    "branches_match_phase2": branches["branches_total"] == p2_image["branches_in_image_space"]["total"] == 40248,
    "outside_match_phase2": branches["status"]["outside"] == p2_image["branches_in_image_space"]["outside_span"] == 535,
    "gap_match_phase2": branches["status"]["gap"] == p2_image["branches_in_image_space"]["in_gap"] == 49,
    "in_block_match_phase2": (branches["status"]["in_block"] ==
                              p2_image["branches_in_image_space"]["in_block"] == 39664),
}

summary = dict(
    baseline_checks=checks,
    blocks=dict(blocks=blocks["blocks"], min_A=blocks["min_A_hex"], max_end=blocks["max_end_hex"],
                span_bytes=blocks["span_bytes"], segments=blocks["segment_count"],
                inside_internal_block=blocks["blocks_inside_internal_block"],
                outside_internal_block=blocks["blocks_outside_internal_block"],
                first_block_offset_from_base=blocks["first_block_offset_from_internal_base_hex"]),
    refs=dict(references=refs["references"], unique=refs["unique_targets"],
              from_valid_sources=refs["refs_from_valid_source_blocks"],
              categories=refs["categories"],
              internal_block_refs=refs["internal_block_refs"],
              internal_block_refs_valid=refs["internal_block_refs_from_valid_sources"],
              internal_not_covered=refs["internal_block_refs_outside_covered"],
              internal_not_covered_valid=refs["internal_block_refs_outside_covered_valid"],
              variant_diff_targets=refs["map_variant_differing_unique_targets"],
              impl_diff=refs["implementation_difference_refs"]),
    branches=dict(total=branches["branches_total"], status=branches["status"],
                  by_source_class=branches["by_source_class"],
                  valid_unresolved=branches["valid_source_unresolved_count"],
                  valid_unresolved_list=branches["valid_source_unresolved"]),
)
P.dump("summary.json", summary)
print(json.dumps(summary, indent=1))
assert all(checks.values()), checks
