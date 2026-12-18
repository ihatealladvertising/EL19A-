"""WO90351 NCFC (Nissan Calibration Fingerprint Corpus) bridge for Axis Isolation.

Provides a unified, non-promoting fingerprint matcher over existing
`nissan_template_library` / `nissan_kb` static-axis templates and
`axis_isolation_record/v1` records.

Donor/corpus matches enrich `cross_rom_identity.ncfc_matches` and
`confidence.semantic_meaning`, but never set `is_target_proof=True` or
overwrite target structural facts.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Mapping, Sequence


def match_axis_isolation_to_ncfc(
    records: Sequence[Mapping[str, Any]],
    *,
    static_axis_templates: Sequence[Mapping[str, Any]] = (),
) -> List[dict[str, Any]]:
    """Enrich Axis Isolation Records with non-promoting NCFC static-axis matches."""
    by_sha: Dict[str, List[Mapping[str, Any]]] = defaultdict(list)
    by_count: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)

    for tpl in static_axis_templates or ():
        sha = str(tpl.get("payload_sha256") or "").lower()
        if sha:
            by_sha[sha].append(tpl)
        cnt = tpl.get("count")
        if cnt is not None:
            by_count[int(cnt)].append(tpl)

    enriched: List[dict[str, Any]] = []
    for rec in records:
        out = dict(rec)
        raw_vec = rec.get("raw_vector") or {}
        sha = str(raw_vec.get("payload_sha256") or "").lower()
        cnt = raw_vec.get("count")

        matches: List[dict[str, Any]] = []
        if sha and sha in by_sha:
            for tpl in by_sha[sha]:
                matches.append({
                    "template_id": tpl.get("template_id") or tpl.get("axis_name"),
                    "match_layer": "exact_payload",
                    "distinct_image_count": int(tpl.get("distinct_image_count") or 1),
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })
        elif cnt is not None and int(cnt) in by_count:
            for tpl in by_count[int(cnt)][:5]:
                matches.append({
                    "template_id": tpl.get("template_id") or tpl.get("axis_name"),
                    "match_layer": "geometry_count_only",
                    "distinct_image_count": int(tpl.get("distinct_image_count") or 1),
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })

        xrom = dict(rec.get("cross_rom_identity") or {})
        xrom["ncfc_matches"] = matches
        out["cross_rom_identity"] = xrom

        if matches:
            conf = dict(rec.get("confidence") or {})
            base_sem = float(conf.get("semantic_meaning") or 0.0)
            bonus = 0.25 if matches[0]["match_layer"] == "exact_payload" else 0.10
            conf["semantic_meaning"] = round(min(1.0, base_sem + bonus), 4)
            out["confidence"] = conf

        enriched.append(out)

    return enriched


def load_ncfc_index(index_path: Any) -> List[dict[str, Any]]:
    """Load a pinned NCFC static-axis JSON index if present."""
    import json
    from pathlib import Path

    path = Path(index_path)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    return list(data.get("static_axis_templates") or data.get("templates") or [])
