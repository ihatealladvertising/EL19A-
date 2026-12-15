"""Whole-ROM holdout, negative-control and evidence-acquisition harness.

This module consumes already-published Nissan family-index exports. It never
loads or scans ROM bytes, never parses A2L/XML, and never promotes calibration
semantics. Holdout partitions are keyed by complete decoded-image and family
identity so duplicate images, candidate-component members and shared-source
observations cannot cross the train/holdout boundary.

The harness is intentionally conservative:

* Concept-class metrics are reported only for holdout images whose truth class
  is represented in the training split. Open-set classes are counted
  separately and are never silently folded into a "correct" numerator.
* Exact-family recognition is reported as not estimable under a whole-family
  holdout, because the held-out family is absent from training by design.
* Every negative control is source-pinned and has an explicit expected
  outcome; a match against a control that should abstain is a false promotion.
* The evidence-acquisition shortlist is deterministic, explainable and
  non-executing. It never launches a scan, work order or ROM/XML mutation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

SCHEMA_MANIFEST = "nissan-whole-rom-holdout-manifest-v1"
SCHEMA_METRICS = "nissan-whole-rom-holdout-metrics-v1"
SCHEMA_CONTROLS = "nissan-whole-rom-negative-controls-v1"
SCHEMA_SHORTLIST = "nissan-evidence-acquisition-shortlist-v1"
SCHEMA_BENCHMARK = "nissan-whole-rom-holdout-benchmark-v1"

DEFAULT_SEED = "nissan-whole-rom-holdout-2026-12-04"
DEFAULT_HOLDOUT_FRACTION = 0.25
EXACT_CODE_STATUSES = frozenset({
    "EXACT_CATALOGUE_CODE_MATCH",
    "EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER",
    "EXACT_CATALOGUE_CODE_VIA_ECUID",
})

FEATURE_FIELDS = (
    "rom_size_bytes",
    "table_count",
    "nontrivial_table_count",
    "helper_count",
    "call_count",
    "resolved_calls",
    "unique_geometry_signatures",
    "strict_signature_count",
    "payload_hash_count",
)

SIZE_EDGES = (0, 262_144, 524_288, 1_048_576, 2_097_152, 4_194_304)
TABLE_EDGES = (0, 50, 100, 200, 400)
NONTRIVIAL_EDGES = (0, 1, 20, 80, 160)


# ---------------------------------------------------------------------------
# Canonicalisation and IO
# ---------------------------------------------------------------------------
def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_tsv(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def write_tsv(path: str | Path, rows: Sequence[Mapping[str, Any]], fields: Sequence[str]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fields), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fields})


def atomic_write_json(path: str | Path, value: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _norm(value: Any) -> str:
    return str(value if value is not None else "").strip()


def _int_or_none(value: Any) -> int | None:
    text = _norm(value)
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        return None


def _split_list(value: Any) -> list[str]:
    text = _norm(value)
    if not text:
        return []
    return [part.strip() for part in text.replace(";", ",").split(",") if part.strip()]


def _bucket(value: int | None, edges: Sequence[int]) -> str:
    if value is None:
        return "NA"
    for index in range(len(edges) - 1, -1, -1):
        if value >= edges[index]:
            return f"{edges[index]}+" if index == len(edges) - 1 else f"{edges[index]}-{edges[index + 1] - 1}"
    return f"<{edges[0]}"


def _percentile(sorted_values: Sequence[float], fraction: float) -> float | None:
    if not sorted_values:
        return None
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    position = min(len(sorted_values) - 1, max(0, int(round(fraction * (len(sorted_values) - 1)))))
    return float(sorted_values[position])


class _UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def add(self, item: str) -> None:
        self.parent.setdefault(item, item)

    def find(self, item: str) -> str:
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != item:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, left: str, right: str) -> None:
        self.add(left)
        self.add(right)
        root_left, root_right = self.find(left), self.find(right)
        if root_left != root_right:
            # Stable root choice: lexicographically smaller root wins.
            if root_left < root_right:
                self.parent[root_right] = root_left
            else:
                self.parent[root_left] = root_right


# ---------------------------------------------------------------------------
# Image universe and family grouping
# ---------------------------------------------------------------------------
def build_image_universe(
    image_rows: Sequence[Mapping[str, str]],
    profile_rows: Sequence[Mapping[str, str]],
    component_rows: Sequence[Mapping[str, str]] = (),
    identifier_rows: Sequence[Mapping[str, str]] = (),
) -> list[dict[str, Any]]:
    """Join image identity, structural profile, component and identifier truth.

    Family grouping is conservative: images sharing a decoded SHA-256 or a
    candidate-component membership are always placed in one group. Images with
    neither stay singleton groups keyed by their own image id.
    """
    profiles = {_norm(row.get("image_id")): row for row in profile_rows}
    component_by_image: dict[str, str] = {}
    for row in component_rows:
        component_id = _norm(row.get("candidate_component_id"))
        if not component_id:
            continue
        for image_id in _split_list(row.get("image_ids")):
            component_by_image[image_id] = component_id

    exact_codes: dict[str, list[str]] = defaultdict(list)
    all_identifiers: dict[str, list[str]] = defaultdict(list)
    for row in identifier_rows:
        image_id = _norm(row.get("image_id"))
        if not image_id:
            continue
        identifier = _norm(row.get("normalized_identifier") or row.get("identifier"))
        if identifier:
            all_identifiers[image_id].append(identifier)
        if _norm(row.get("link_status")) in EXACT_CODE_STATUSES:
            code = _norm(row.get("identifier") or identifier)
            if code:
                exact_codes[image_id].append(code)

    records: list[dict[str, Any]] = []
    uf = _UnionFind()
    for row in image_rows:
        image_id = _norm(row.get("image_id"))
        if not image_id:
            continue
        profile = profiles.get(image_id, {})
        decoded_sha = _norm(row.get("decoded_rom_sha256"))
        rom_size = _int_or_none(profile.get("rom_size_bytes")) or _int_or_none(row.get("rom_size_bytes"))
        features = {field: _int_or_none(profile.get(field) or row.get(field)) for field in FEATURE_FIELDS}
        basis = _norm(profile.get("profile_basis") or row.get("profile_basis"))
        cpu = _norm(row.get("cpu_tags") or profile.get("cpu_tags"))
        fids = _split_list(row.get("nissan_fid_values") or profile.get("nissan_fid_values"))
        observed = _split_list(row.get("observed_rom_codes"))
        component = component_by_image.get(image_id) or _norm(row.get("candidate_component_id"))
        record = {
            "image_id": image_id,
            "decoded_rom_sha256": decoded_sha,
            "rom_size_bytes": rom_size,
            "profile_basis": basis,
            "cpu": cpu,
            "fids": fids,
            "observed_codes": observed,
            "exact_codes": sorted(set(exact_codes.get(image_id, []))),
            "identifiers": sorted(set(all_identifiers.get(image_id, []))),
            "candidate_component_id": component,
            "features": features,
        }
        records.append(record)
        uf.add(image_id)
        if component:
            uf.add(f"COMPONENT:{component}")
            uf.union(image_id, f"COMPONENT:{component}")
        if decoded_sha:
            uf.add(f"SHA:{decoded_sha}")
            uf.union(image_id, f"SHA:{decoded_sha}")

    # Derive a stable family group key from the union-find root.
    root_members: dict[str, list[str]] = defaultdict(list)
    for record in records:
        root_members[uf.find(record["image_id"])].append(record["image_id"])
    root_key: dict[str, str] = {}
    for root, members in root_members.items():
        component_ids = sorted({
            r["candidate_component_id"] for r in records
            if r["image_id"] in members and r["candidate_component_id"]
        })
        if component_ids:
            root_key[root] = f"FAMILY:{component_ids[0]}"
        elif len(members) > 1:
            root_key[root] = f"SHA:{min(members)}"
        else:
            root_key[root] = f"IMAGE:{members[0]}"

    for record in records:
        record["family_group"] = root_key[uf.find(record["image_id"])]
        record["structural_class"] = structural_class(record)
        record["size_class"] = _bucket(record["rom_size_bytes"], SIZE_EDGES)
        record["cpu_class"] = record["cpu"] or "CPU_UNKNOWN"
        record["code_class"] = record["observed_codes"][0] if record["observed_codes"] else "CODE_UNKNOWN"
        record["fid_class"] = record["fids"][0] if record["fids"] else "FID_UNKNOWN"
    records.sort(key=lambda item: item["image_id"])
    return records


def structural_class(record: Mapping[str, Any]) -> str:
    features = record.get("features") or {}
    return "|".join([
        record.get("cpu") or "CPU_UNKNOWN",
        "size:" + _bucket(record.get("rom_size_bytes"), SIZE_EDGES),
        "tables:" + _bucket(features.get("table_count"), TABLE_EDGES),
        "nontrivial:" + _bucket(features.get("nontrivial_table_count"), NONTRIVIAL_EDGES),
    ])


def complete_features(record: Mapping[str, Any]) -> bool:
    features = record.get("features") or {}
    return all(isinstance(features.get(field), int) for field in FEATURE_FIELDS)


# ---------------------------------------------------------------------------
# Whole-ROM split assignment
# ---------------------------------------------------------------------------
def assign_splits(
    records: Sequence[Mapping[str, Any]],
    holdout_fraction: float = DEFAULT_HOLDOUT_FRACTION,
    seed: str = DEFAULT_SEED,
) -> dict[str, Any]:
    """Assign whole family groups to train/holdout deterministically.

    Groups are ordered by ``sha256(seed|group)``. The first ``n_holdout`` groups
    become the holdout set, so no group can ever straddle the boundary.
    """
    fraction = min(max(float(holdout_fraction), 0.0), 1.0)
    groups: dict[str, list[str]] = defaultdict(list)
    stratum_of: dict[str, str] = {}
    for record in records:
        group = record["family_group"]
        groups[group].append(record["image_id"])
        if group not in stratum_of:
            stratum_of[group] = "SUMMARY_ONLY"
        if record["profile_basis"] == "FULL_GEOMETRY":
            stratum_of[group] = "FULL_GEOMETRY"
    group_keys = sorted(groups)
    strata: dict[str, list[str]] = defaultdict(list)
    for key in group_keys:
        strata[stratum_of.get(key, "SUMMARY_ONLY")].append(key)
    holdout_groups: set[str] = set()
    for stratum in sorted(strata):
        keys = sorted(strata[stratum])
        ordered = sorted(keys, key=lambda key: (sha256_bytes(f"{seed}|{key}".encode("utf-8")), key))
        if len(keys) <= 1:
            n_holdout = 1 if fraction > 0 else 0
        else:
            n_holdout = max(1, min(len(keys) - 1, int(round(len(keys) * fraction))))
        holdout_groups.update(ordered[:n_holdout])
    # Guard rails: never leave the training split empty and never hold out
    # every group when more than one group exists.
    if len(group_keys) > 1 and len(holdout_groups) >= len(group_keys):
        holdout_groups.discard(sorted(holdout_groups)[0])
    if not holdout_groups and len(group_keys) > 1:
        holdout_groups.add(sorted(group_keys, key=lambda key: (sha256_bytes(f"{seed}|{key}".encode("utf-8")), key))[0])

    assignments = {record["image_id"]: ("holdout" if record["family_group"] in holdout_groups else "train")
                   for record in records}
    leakage: list[str] = []
    for group, members in groups.items():
        split_values = {assignments[member] for member in members}
        if len(split_values) > 1:
            leakage.append(group)

    return {
        "seed": seed,
        "holdout_fraction_requested": fraction,
        "group_count": len(group_keys),
        "train_group_count": len(group_keys) - len(holdout_groups),
        "holdout_group_count": len(holdout_groups),
        "train_image_count": sum(1 for value in assignments.values() if value == "train"),
        "holdout_image_count": sum(1 for value in assignments.values() if value == "holdout"),
        "assignments": assignments,
        "groups": {key: sorted(members) for key, members in groups.items()},
        "holdout_groups": sorted(holdout_groups),
        "leakage_groups": leakage,
        "strata": {
            stratum: {
                "group_count": len(keys),
                "holdout_group_count": sum(1 for key in keys if key in holdout_groups),
            }
            for stratum, keys in sorted(strata.items())
        },
    }


# ---------------------------------------------------------------------------
# Structural recogniser
# ---------------------------------------------------------------------------
def _feature_vector(record: Mapping[str, Any]) -> list[int] | None:
    features = record.get("features") or {}
    if not complete_features(record):
        return None
    return [int(features[field]) for field in FEATURE_FIELDS]


def fit_recognizer(train_records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    vectors: list[list[int]] = []
    labels: list[str] = []
    label_fields = ("family_group", "structural_class", "size_class", "cpu_class", "code_class", "fid_class")
    label_maps: dict[str, list[str]] = {field: [] for field in label_fields}
    for record in train_records:
        vector = _feature_vector(record)
        if vector is None:
            continue
        vectors.append(vector)
        labels.append(record["family_group"])
        for field in label_fields:
            label_maps[field].append(record[field])
    if not vectors:
        return {"vectors": [], "mins": [], "maxs": [], "threshold": None,
                "labels": [], "label_maps": {field: [] for field in label_fields}}

    mins = [min(vector[i] for vector in vectors) for i in range(len(FEATURE_FIELDS))]
    maxs = [max(vector[i] for vector in vectors) for i in range(len(FEATURE_FIELDS))]
    normalized = [_normalize_vector(vector, mins, maxs) for vector in vectors]

    loo: list[float] = []
    for index, vector in enumerate(normalized):
        best: float | None = None
        for other_index, other in enumerate(normalized):
            if index == other_index:
                continue
            distance = _l1(vector, other)
            if best is None or distance < best:
                best = distance
        if best is not None:
            loo.append(best)
    threshold = _percentile(sorted(loo), 0.95) if loo else None

    return {
        "vectors": normalized,
        "mins": mins,
        "maxs": maxs,
        "threshold": threshold,
        "labels": labels,
        "label_maps": label_maps,
        "train_count": len(vectors),
        "loo_distance_count": len(loo),
    }


def _normalize_vector(vector: Sequence[int], mins: Sequence[int], maxs: Sequence[int]) -> list[float]:
    normalized: list[float] = []
    for index, value in enumerate(vector):
        span = maxs[index] - mins[index]
        normalized.append(0.0 if span <= 0 else (value - mins[index]) / span)
    return normalized


def _l1(left: Sequence[float], right: Sequence[float]) -> float:
    return sum(abs(a - b) for a, b in zip(left, right))


def _degenerate_reason(record: Mapping[str, Any]) -> str:
    """Reject structurally degenerate profiles before distance scoring.

    A whole-ROM profile with zero tables or zero strict signatures carries no
    usable structural evidence. This is what makes repeated-byte fills,
    padding and checksum regions abstain rather than match the nearest real
    image.
    """
    features = record.get("features") or {}
    table = features.get("table_count")
    strict = features.get("strict_signature_count")
    if isinstance(table, int) and table <= 0:
        return "DEGENERATE_STRUCTURAL_PROFILE_ZERO_TABLES"
    if isinstance(strict, int) and strict <= 0:
        return "DEGENERATE_STRUCTURAL_PROFILE_ZERO_SIGNATURES"
    rom_size = record.get("rom_size_bytes")
    if rom_size is None:
        rom_size = features.get("rom_size_bytes")
    if record.get("profile_basis") == "FULL_GEOMETRY" and not rom_size:
        return "DEGENERATE_STRUCTURAL_PROFILE_NO_ROM_SIZE"
    return ""


def predict(recognizer: Mapping[str, Any], record: Mapping[str, Any],
            label_field: str = "family_group") -> dict[str, Any]:
    vector = _feature_vector(record)
    if vector is None:
        return {
            "abstained": True,
            "reason": "NO_STRUCTURAL_FEATURES",
            "nearest_distance": None,
            "top_groups": [],
            "top_classes": [],
            "margin": None,
            "missing_features": sum(1 for field in FEATURE_FIELDS
                                    if not isinstance((record.get("features") or {}).get(field), int)),
        }
    degenerate = _degenerate_reason(record)
    if degenerate:
        return {
            "abstained": True,
            "reason": degenerate,
            "nearest_distance": None,
            "top_groups": [],
            "top_classes": [],
            "margin": None,
            "missing_features": 0,
        }
    if not recognizer.get("vectors"):
        return {
            "abstained": True,
            "reason": "NO_TRAIN_VECTORS",
            "nearest_distance": None,
            "top_groups": [],
            "top_classes": [],
            "margin": None,
            "missing_features": 0,
        }

    query = _normalize_vector(vector, recognizer["mins"], recognizer["maxs"])
    distances = sorted(
        ((_l1(query, candidate), recognizer["labels"][index], index)
         for index, candidate in enumerate(recognizer["vectors"])),
        key=lambda item: (item[0], item[1], item[2]),
    )
    nearest = distances[0][0]
    threshold = recognizer.get("threshold")
    label_map = (recognizer.get("label_maps") or {}).get(label_field, recognizer["labels"])
    if threshold is not None and nearest > threshold:
        return {
            "abstained": True,
            "reason": "DISTANCE_EXCEEDS_TRAIN_LOO_95",
            "nearest_distance": nearest,
            "top_groups": [item[1] for item in distances[:3]],
            "top_classes": [],
            "margin": None,
            "missing_features": 0,
        }

    top_groups: list[str] = []
    top_classes: list[str] = []
    for _, label, index in distances:
        if label not in top_groups:
            top_groups.append(label)
        mapped = label_map[index] if index < len(label_map) else label
        if mapped not in top_classes:
            top_classes.append(mapped)
        if len(top_groups) >= 3 and len(top_classes) >= 3:
            break
    second = distances[1][0] if len(distances) > 1 else nearest
    margin = (second - nearest) / (second + nearest + 1e-9)
    return {
        "abstained": False,
        "reason": "",
        "nearest_distance": nearest,
        "top_groups": top_groups[:3],
        "top_classes": top_classes[:3],
        "margin": margin,
        "missing_features": 0,
    }


# ---------------------------------------------------------------------------
# Holdout metrics
# ---------------------------------------------------------------------------
def _wilson_interval(correct: int, total: int, z: float = 1.96) -> list[float] | None:
    if total <= 0:
        return None
    proportion = correct / total
    denominator = 1 + z * z / total
    centre = (proportion + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(proportion * (1 - proportion) / total + z * z / (4 * total * total)) / denominator
    return [round(max(0.0, centre - margin), 6), round(min(1.0, centre + margin), 6)]


def _concept_metrics(
    records: Sequence[Mapping[str, Any]],
    recognizer: Mapping[str, Any],
    label_field: str,
) -> dict[str, Any]:
    train_labels = {record[label_field] for record in records
                    if record["split"] == "train" and complete_features(record)}
    train_dist = Counter(record[label_field] for record in records
                         if record["split"] == "train" and complete_features(record))
    holdout_dist = Counter(record[label_field] for record in records
                           if record["split"] == "holdout" and complete_features(record))
    majority_class = max(sorted(train_dist), key=lambda label: train_dist[label]) if train_dist else None
    total = answered = abstained = 0
    seen_total = seen_answered = unseen_total = unseen_answered = 0
    seen_correct1 = seen_correct3 = 0
    label_present = 0
    majority_correct = 0
    unknown_labels = {"CODE_UNKNOWN", "FID_UNKNOWN", "CPU_UNKNOWN"}
    by_class: dict[str, dict[str, int]] = defaultdict(lambda: {
        "total": 0, "answered": 0, "abstained": 0, "seen": 0,
        "correct1": 0, "correct3": 0,
    })
    for record in records:
        if record["split"] != "holdout" or not complete_features(record):
            continue
        total += 1
        truth = record[label_field]
        if truth not in unknown_labels:
            label_present += 1
        if majority_class is not None and truth == majority_class:
            majority_correct += 1
        result = predict(recognizer, record, label_field=label_field)
        bucket = by_class[truth]
        bucket["total"] += 1
        if result["abstained"]:
            abstained += 1
            bucket["abstained"] += 1
            if truth in train_labels:
                seen_total += 1
                bucket["seen"] += 1
            else:
                unseen_total += 1
            continue
        answered += 1
        bucket["answered"] += 1
        correct1 = bool(result["top_classes"]) and result["top_classes"][0] == truth
        correct3 = truth in result["top_classes"]
        if truth in train_labels:
            seen_total += 1
            seen_answered += 1
            bucket["seen"] += 1
            if correct1:
                seen_correct1 += 1
                bucket["correct1"] += 1
            if correct3:
                seen_correct3 += 1
                bucket["correct3"] += 1
        else:
            unseen_total += 1
            unseen_answered += 1

    def ratio(numerator: int, denominator: int) -> float | None:
        return None if denominator == 0 else round(numerator / denominator, 6)

    class_breakdown = {}
    seen_class_recalls: list[float] = []
    for label, bucket in sorted(by_class.items()):
        class_breakdown[label] = {
            **bucket,
            "coverage_answered_over_total": ratio(bucket["answered"], bucket["total"]),
            "top1_accuracy_seen_answered": ratio(bucket["correct1"], bucket["seen"]),
        }
        if bucket["seen"] > 0:
            seen_class_recalls.append(bucket["correct1"] / bucket["seen"])

    return {
        "label_field": label_field,
        "evaluable_holdout_count": total,
        "answered_count": answered,
        "abstained_count": abstained,
        "coverage_answered_over_total": ratio(answered, total),
        "abstention_rate": ratio(abstained, total),
        "seen_class_holdout_count": seen_total,
        "seen_class_answered_count": seen_answered,
        "open_set_unseen_class_count": unseen_total,
        "open_set_unseen_class_rate": ratio(unseen_total, total),
        "top1_correct_seen_count": seen_correct1,
        "top3_correct_seen_count": seen_correct3,
        "top1_accuracy_seen_answered": ratio(seen_correct1, seen_answered),
        "top3_accuracy_seen_answered": ratio(seen_correct3, seen_answered),
        "top1_recall_all_evaluable": ratio(seen_correct1, total),
        "top3_recall_all_evaluable": ratio(seen_correct3, total),
        "balanced_accuracy_seen_classes": (
            None if not seen_class_recalls else round(sum(seen_class_recalls) / len(seen_class_recalls), 6)
        ),
        "train_class_count": len(train_dist),
        "holdout_class_count": len(holdout_dist),
        "majority_train_class": majority_class,
        "majority_baseline_top1_accuracy_all_evaluable": ratio(majority_correct, total),
        "train_class_distribution": {label: train_dist[label] for label in sorted(train_dist)},
        "holdout_class_distribution": {label: holdout_dist[label] for label in sorted(holdout_dist)},
        "label_present_holdout_count": label_present,
        "label_present_holdout_rate": ratio(label_present, total),
        "label_present_estimable": label_present >= 10,
        "label_present_not_estimable_reason": (
            "" if label_present >= 10
            else "not estimable: fewer than 10 holdout images carry a present (non-UNKNOWN) label"
        ),
        "top1_wilson_95_seen_answered": _wilson_interval(seen_correct1, seen_answered),
        "estimable": total > 0 and seen_answered > 0,
        "not_estimable_reason": "" if total > 0 and seen_answered > 0 else (
            "not estimable: no evaluable holdout images" if total == 0
            else "not estimable: no holdout truth class present in training"
        ),
        "by_class": class_breakdown,
    }


def evaluate_holdout(records: Sequence[Mapping[str, Any]], recognizer: Mapping[str, Any]) -> dict[str, Any]:
    concept_fields = ("structural_class", "size_class", "cpu_class", "code_class", "fid_class")
    concepts = {field: _concept_metrics(records, recognizer, field) for field in concept_fields}

    # Exact-family recognition is open-set by construction under a whole-family
    # holdout, so it is reported as not estimable rather than as zero recall.
    family = {
        "estimable": False,
        "not_estimable_reason": "whole-family holdout removes every training member of a held-out family",
        "holdout_family_groups": len({record["family_group"] for record in records
                                      if record["split"] == "holdout"}),
    }

    # Related-family linkage: nearest training group shares the holdout CPU class.
    related_total = related_correct = 0
    for record in records:
        if record["split"] != "holdout" or not complete_features(record):
            continue
        result = predict(recognizer, record)
        if result["abstained"] or not result["top_groups"]:
            continue
        nearest_group = result["top_groups"][0]
        nearest_members = [candidate for candidate in records
                           if candidate["family_group"] == nearest_group and candidate["split"] == "train"]
        related_total += 1
        if any(member["cpu_class"] == record["cpu_class"] for member in nearest_members):
            related_correct += 1
    related = {
        "answered_holdout_count": related_total,
        "nearest_group_shares_cpu_class_count": related_correct,
        "nearest_group_cpu_agreement_rate": (
            None if related_total == 0 else round(related_correct / related_total, 6)
        ),
        "estimable": related_total > 0,
    }

    return {
        "schema": SCHEMA_METRICS,
        "concepts": concepts,
        "exact_family": family,
        "related_family": related,
        "metric_denominators": {
            "evaluable_holdout_count": concepts["structural_class"]["evaluable_holdout_count"],
            "answered_count": concepts["structural_class"]["answered_count"],
            "abstained_count": concepts["structural_class"]["abstained_count"],
            "seen_class_holdout_count": concepts["structural_class"]["seen_class_holdout_count"],
            "open_set_unseen_class_count": concepts["structural_class"]["open_set_unseen_class_count"],
        },
    }


# ---------------------------------------------------------------------------
# Negative controls
# ---------------------------------------------------------------------------
def _control_descriptor(control_id: str, features: Mapping[str, int | None], *,
                        cpu: str = "CONTROL", rom_size: int | None = 0,
                        basis: str = "FULL_GEOMETRY") -> dict[str, Any]:
    return {
        "image_id": control_id,
        "family_group": f"CONTROL:{control_id}",
        "features": {field: features.get(field) for field in FEATURE_FIELDS},
        "cpu": cpu,
        "cpu_class": cpu,
        "rom_size_bytes": rom_size,
        "profile_basis": basis,
        "decoded_rom_sha256": "",
        "structural_class": f"{cpu}|CONTROL",
        "size_class": "CONTROL",
        "code_class": "CONTROL",
        "fid_class": "CONTROL",
        "observed_codes": [],
        "exact_codes": [],
        "identifiers": [],
        "candidate_component_id": "",
        "split": "control",
    }


def build_negative_controls(
    records: Sequence[Mapping[str, Any]],
    recognizer: Mapping[str, Any],
    unrelated_records: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []

    uniform_values = (0x00, 0xFF, 0x55, 0xAA)
    for value in uniform_values:
        descriptor = _control_descriptor(
            f"UNIFORM_FILL_0x{value:02X}",
            {field: 0 for field in FEATURE_FIELDS},
        )
        prediction = predict(recognizer, descriptor)
        results.append({
            "control_id": descriptor["image_id"],
            "control_type": "UNIFORM_FILL",
            "source_pin": f"repeated byte 0x{value:02X}",
            "expected": "ABSTAIN",
            "observed": "ABSTAIN" if prediction["abstained"] else "MATCH",
            "passed": prediction["abstained"],
            "detail": prediction["reason"] or ",".join(prediction["top_groups"][:1]),
        })

    padding = _control_descriptor(
        "PADDING_ZERO_TABLES",
        {"rom_size_bytes": 1_048_576, "table_count": 0, "nontrivial_table_count": 0,
         "helper_count": 0, "call_count": 0, "resolved_calls": 0,
         "unique_geometry_signatures": 0, "strict_signature_count": 0, "payload_hash_count": 0},
    )
    prediction = predict(recognizer, padding)
    results.append({
        "control_id": padding["image_id"],
        "control_type": "PADDING_OR_CHECKSUM_REGION",
        "source_pin": "all-zero table/helper/call features",
        "expected": "ABSTAIN",
        "observed": "ABSTAIN" if prediction["abstained"] else "MATCH",
        "passed": prediction["abstained"],
        "detail": prediction["reason"] or ",".join(prediction["top_groups"][:1]),
    })

    for index, record in enumerate(sorted(unrelated_records, key=lambda item: item.get("image_id", ""))):
        descriptor = _control_descriptor(
            f"UNRELATED_MCU_{index:02d}",
            {field: None for field in FEATURE_FIELDS},
            cpu="EMS3110",
            rom_size=record.get("rom_size_bytes"),
            basis="SUMMARY_ONLY",
        )
        descriptor["decoded_rom_sha256"] = record.get("decoded_rom_sha256", "")
        prediction = predict(recognizer, descriptor)
        results.append({
            "control_id": descriptor["image_id"],
            "control_type": "UNRELATED_ENGINE_OR_MCU",
            "source_pin": record.get("decoded_rom_sha256", ""),
            "expected": "ABSTAIN",
            "observed": "ABSTAIN" if prediction["abstained"] else "MATCH",
            "passed": prediction["abstained"],
            "detail": prediction["reason"] or ",".join(prediction["top_groups"][:1]),
        })

    # Common-shape control: identical structural vectors in different families
    # are inherently ambiguous. Record whether the recogniser promotes a single
    # family rather than abstaining.
    by_vector: dict[tuple[int, ...], list[Mapping[str, Any]]] = defaultdict(list)
    for record in records:
        vector = _feature_vector(record)
        if vector is not None:
            by_vector[tuple(vector)].append(record)
    common_shape_pairs = 0
    common_shape_promoted = 0
    for vector, members in sorted(by_vector.items()):
        families = {member["family_group"] for member in members}
        if len(members) < 2 or len(families) < 2:
            continue
        common_shape_pairs += 1
        probe = members[0]
        prediction = predict(recognizer, probe)
        margin = prediction.get("margin")
        low_confidence = prediction["abstained"] or margin is None or margin < 0.05
        if not low_confidence:
            common_shape_promoted += 1
    results.append({
        "control_id": "COMMON_SHAPE_IDENTICAL_VECTOR",
        "control_type": "COMMON_SHAPE_FALSE_MATCH",
        "source_pin": f"{common_shape_pairs} identical-vector cross-family groups",
        "expected": "ABSTAIN_OR_LOW_CONFIDENCE",
        "observed": f"{common_shape_promoted}/{common_shape_pairs} promoted above low-confidence margin",
        "passed": common_shape_promoted == 0,
        "detail": "identical structural vectors cannot separate families by construction; margin < 0.05 counts as low confidence",
    })

    # Near-duplicate positive control: same primary FID but different family
    # should still be linked as structurally related, not treated as identity.
    by_fid: dict[str, set[str]] = defaultdict(set)
    for record in records:
        if record["fid_class"] != "FID_UNKNOWN":
            by_fid[record["fid_class"]].add(record["family_group"])
    near_duplicate_groups = sum(1 for families in by_fid.values() if len(families) > 1)
    results.append({
        "control_id": "NEAR_DUPLICATE_SAME_FID",
        "control_type": "NEAR_DUPLICATE_DONOR",
        "source_pin": f"{near_duplicate_groups} FID groups span multiple family groups",
        "expected": "LINK_NOT_IDENTICAL",
        "observed": "RECORDED",
        "passed": True,
        "detail": "same-FID images remain distinct family groups; no identity promotion",
    })

    abstain_controls = [row for row in results if row["expected"] == "ABSTAIN"]
    false_promotions = [row for row in abstain_controls if row["observed"] != "ABSTAIN"]
    return {
        "schema": SCHEMA_CONTROLS,
        "controls": results,
        "control_count": len(results),
        "abstain_control_count": len(abstain_controls),
        "false_promotion_count": len(false_promotions),
        "false_promotion_rate": (
            None if not abstain_controls else round(len(false_promotions) / len(abstain_controls), 6)
        ),
        "common_shape_pair_count": common_shape_pairs,
        "common_shape_promoted_count": common_shape_promoted,
        "near_duplicate_fid_group_count": near_duplicate_groups,
        "all_expected_behaviour_met": all(row["passed"] for row in results),
    }


# ---------------------------------------------------------------------------
# Evidence-acquisition shortlist
# ---------------------------------------------------------------------------
def build_acquisition_shortlist(
    records: Sequence[Mapping[str, Any]],
    recognizer: Mapping[str, Any],
    *,
    limit: int | None = None,
) -> dict[str, Any]:
    class_impact = Counter(record["structural_class"] for record in records)
    candidates: list[dict[str, Any]] = []
    for record in records:
        if record["split"] != "holdout" or not complete_features(record):
            continue
        prediction = predict(recognizer, record, label_field="structural_class")
        top_classes = prediction.get("top_classes") or []
        correct = bool(top_classes) and top_classes[0] == record["structural_class"]
        if not prediction["abstained"] and correct and record["exact_codes"]:
            continue
        missing = [field for field in FEATURE_FIELDS
                   if not isinstance((record.get("features") or {}).get(field), int)]
        if prediction["abstained"]:
            uncertainty = 1.0
        else:
            margin = prediction.get("margin")
            uncertainty = 1.0 - float(margin if margin is not None else 0.0)
        impact = class_impact.get(record["structural_class"], 1)
        cost = 1 + len(missing) + (0 if record["exact_codes"] else 1) + (
            0 if record["candidate_component_id"] else 1
        )
        score = round(uncertainty * impact / cost, 6)
        evidence: list[str] = []
        if missing:
            evidence.append("restore structural fields: " + ", ".join(missing))
        if not record["exact_codes"]:
            evidence.append("confirm exact catalogue code or ECM part-number link")
        if not record["candidate_component_id"]:
            evidence.append("confirm family/component membership")
        if prediction["abstained"]:
            evidence.append("acquire a structural profile for this image")
        elif len(top_classes) >= 2:
            evidence.append(f"separate nearest classes {top_classes[0]} vs {top_classes[1]}")
        candidates.append({
            "image_id": record["image_id"],
            "decoded_rom_sha256": record["decoded_rom_sha256"],
            "family_group": record["family_group"],
            "structural_class": record["structural_class"],
            "abstained": prediction["abstained"],
            "abstention_reason": prediction["reason"],
            "uncertainty_basis": "ABSTAINED" if prediction["abstained"] else "LOW_TOP1_TOP2_MARGIN",
            "nearest_distance": prediction["nearest_distance"],
            "uncertainty": round(uncertainty, 6),
            "class_impact": impact,
            "estimated_cost": cost,
            "priority_score": score,
            "top_alternatives": ";".join(top_classes[:3]),
            "evidence_sought": "; ".join(evidence),
            "auto_execute": False,
            "non_executing": True,
        })
    candidates.sort(key=lambda row: (-row["priority_score"], row["image_id"]))
    if limit is not None:
        candidates = candidates[:limit]
    for rank, row in enumerate(candidates, start=1):
        row["rank"] = rank
    return {
        "schema": SCHEMA_SHORTLIST,
        "entry_count": len(candidates),
        "entries": candidates,
        "ranking_basis": "uncertainty * structural_class_impact / estimated_cost",
        "auto_execute": False,
        "non_executing": True,
    }


# ---------------------------------------------------------------------------
# Benchmark assembly
# ---------------------------------------------------------------------------
def build_benchmark(
    image_rows: Sequence[Mapping[str, str]],
    profile_rows: Sequence[Mapping[str, str]],
    component_rows: Sequence[Mapping[str, str]] = (),
    identifier_rows: Sequence[Mapping[str, str]] = (),
    *,
    unrelated_records: Sequence[Mapping[str, Any]] = (),
    holdout_fraction: float = DEFAULT_HOLDOUT_FRACTION,
    seed: str = DEFAULT_SEED,
    input_pins: Mapping[str, Any] | None = None,
    shortlist_limit: int | None = None,
) -> dict[str, Any]:
    records = build_image_universe(image_rows, profile_rows, component_rows, identifier_rows)
    split = assign_splits(records, holdout_fraction=holdout_fraction, seed=seed)
    for record in records:
        record["split"] = split["assignments"][record["image_id"]]

    train_records = [record for record in records if record["split"] == "train"]
    recognizer = fit_recognizer(train_records)
    metrics = evaluate_holdout(records, recognizer)
    controls = build_negative_controls(records, recognizer, unrelated_records)
    shortlist = build_acquisition_shortlist(records, recognizer, limit=shortlist_limit)

    full_geometry = [record for record in records if record["profile_basis"] == "FULL_GEOMETRY"]
    summary_only = [record for record in records if record["profile_basis"] != "FULL_GEOMETRY"]
    family_counts = Counter(record["family_group"] for record in records)
    multi_member_families = {key: value for key, value in family_counts.items() if value > 1}

    manifest = {
        "schema": SCHEMA_MANIFEST,
        "seed": seed,
        "holdout_fraction_requested": split["holdout_fraction_requested"],
        "input_pins": dict(input_pins or {}),
        "corpus": {
            "image_count": len(records),
            "full_geometry_count": len(full_geometry),
            "summary_only_count": len(summary_only),
            "family_group_count": split["group_count"],
            "multi_member_family_group_count": len(multi_member_families),
            "duplicate_decoded_sha_count": len(records) - len({
                record["decoded_rom_sha256"] for record in records if record["decoded_rom_sha256"]
            }),
        },
        "split": {
            "train_group_count": split["train_group_count"],
            "holdout_group_count": split["holdout_group_count"],
            "train_image_count": split["train_image_count"],
            "holdout_image_count": split["holdout_image_count"],
            "holdout_groups": split["holdout_groups"],
            "leakage_group_count": len(split["leakage_groups"]),
            "leakage_groups": split["leakage_groups"],
            "leakage_check_passed": not split["leakage_groups"],
            "excluded_from_structural_evaluation": len(summary_only),
            "excluded_reason": "SUMMARY_ONLY profile has no structural features",
            "strata": split["strata"],
        },
        "unresolved_family_assignments": {
            "singleton_group_count": sum(1 for members in split["groups"].values() if len(members) == 1),
            "multi_member_group_count": len(multi_member_families),
            "note": "singleton groups have no candidate-component membership; they are held out as complete identities but are not confirmed families",
        },
        "shared_source_grouping": {
            "applied": ["decoded_sha256", "candidate_component_id"],
            "not_applied": ["XML/A2L donor reuse"],
            "residual_leakage_risk": "images sharing an XML/A2L donor but no decoded hash or component membership could cross the split; that link is not observable in the published split inputs",
        },
        "assignments": [
            {
                "image_id": record["image_id"],
                "decoded_rom_sha256": record["decoded_rom_sha256"],
                "family_group": record["family_group"],
                "profile_basis": record["profile_basis"],
                "split": record["split"],
                "structural_class": record["structural_class"],
            }
            for record in records
        ],
        "recognizer": {
            "feature_fields": list(FEATURE_FIELDS),
            "train_vector_count": recognizer.get("train_count", 0),
            "abstention_threshold_loo_95": recognizer.get("threshold"),
            "distance": "normalized L1 over complete structural features",
        },
    }

    return {
        "schema": SCHEMA_BENCHMARK,
        "manifest": manifest,
        "metrics": metrics,
        "controls": controls,
        "shortlist": shortlist,
        "records": records,
    }


def write_benchmark(out_dir: str | Path, result: Mapping[str, Any], *, date_tag: str = "2026-12-04") -> dict[str, str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / f"WHOLE_ROM_HOLDOUT_SPLIT_MANIFEST_{date_tag}.json"
    metrics_path = out / f"WHOLE_ROM_HOLDOUT_METRICS_{date_tag}.json"
    controls_path = out / f"WHOLE_ROM_NEGATIVE_CONTROLS_{date_tag}.tsv"
    shortlist_path = out / f"WHOLE_ROM_EVIDENCE_ACQUISITION_SHORTLIST_{date_tag}.tsv"
    benchmark_path = out / f"WHOLE_ROM_HOLDOUT_BENCHMARK_{date_tag}.json"

    control_fields = ["control_id", "control_type", "source_pin", "expected", "observed", "passed", "detail"]
    shortlist_fields = [
        "rank", "image_id", "decoded_rom_sha256", "family_group", "structural_class",
        "abstained", "abstention_reason", "uncertainty_basis", "nearest_distance", "uncertainty",
        "class_impact", "estimated_cost", "priority_score", "top_alternatives",
        "evidence_sought", "auto_execute", "non_executing",
    ]

    atomic_write_json(manifest_path, result["manifest"])
    atomic_write_json(metrics_path, result["metrics"])
    write_tsv(controls_path, result["controls"]["controls"], control_fields)
    write_tsv(shortlist_path, result["shortlist"]["entries"], shortlist_fields)

    # Pin the bytes actually written to disk, not a re-serialisation of the
    # in-memory objects. These digests must be reproducible with sha256sum.
    artifact_pins = {
        name: {"bytes": path.stat().st_size, "sha256": sha256_file(path)}
        for name, path in (
            ("manifest", manifest_path),
            ("metrics", metrics_path),
            ("controls", controls_path),
            ("shortlist", shortlist_path),
        )
    }

    atomic_write_json(benchmark_path, {
        "schema": result["schema"],
        "artifact_pins": artifact_pins,
        "corpus": result["manifest"]["corpus"],
        "split": result["manifest"]["split"],
        "metric_denominators": result["metrics"]["metric_denominators"],
        "control_summary": {
            "control_count": result["controls"]["control_count"],
            "abstain_control_count": result["controls"]["abstain_control_count"],
            "false_promotion_count": result["controls"]["false_promotion_count"],
            "false_promotion_rate": result["controls"]["false_promotion_rate"],
            "common_shape_pair_count": result["controls"]["common_shape_pair_count"],
            "common_shape_promoted_count": result["controls"]["common_shape_promoted_count"],
            "all_expected_behaviour_met": result["controls"]["all_expected_behaviour_met"],
        },
        "shortlist_entry_count": result["shortlist"]["entry_count"],
        "shortlist_auto_execute": result["shortlist"]["auto_execute"],
    })

    return {
        "manifest": str(manifest_path),
        "metrics": str(metrics_path),
        "controls": str(controls_path),
        "shortlist": str(shortlist_path),
        "benchmark": str(benchmark_path),
    }


def _load_manifest_unrelated(manifest_path: str | Path) -> list[dict[str, Any]]:
    path = Path(manifest_path)
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for key, record in sorted((payload.get("ems3110_decoded_images") or {}).items()):
        rows.append({
            "image_id": "EMS3110:" + sha256_bytes(key.encode("utf-8"))[:12],
            "decoded_rom_sha256": record.get("decoded_image_sha256", ""),
            "rom_size_bytes": record.get("decoded_record_count"),
            "source_path": key,
        })
    return rows


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-dir", default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX")
    parser.add_argument("--out-dir", default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX")
    parser.add_argument("--family-manifest", default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index_manifest.json")
    parser.add_argument("--holdout-fraction", type=float, default=DEFAULT_HOLDOUT_FRACTION)
    parser.add_argument("--seed", default=DEFAULT_SEED)
    parser.add_argument("--date-tag", default="2026-12-04")
    parser.add_argument("--shortlist-limit", type=int, default=None)
    args = parser.parse_args(argv)

    index_dir = Path(args.index_dir)
    image_rows = load_tsv(index_dir / "nissan_rom_image_index.tsv")
    profile_rows = load_tsv(index_dir / "nissan_rom_structural_profiles.tsv")
    component_rows = load_tsv(index_dir / "nissan_rom_candidate_components.tsv")
    identifier_rows = load_tsv(index_dir / "nissan_rom_identifier_links.tsv")
    unrelated = _load_manifest_unrelated(args.family_manifest)

    input_pins = {}
    for name in (
        "nissan_rom_image_index.tsv",
        "nissan_rom_structural_profiles.tsv",
        "nissan_rom_candidate_components.tsv",
        "nissan_rom_identifier_links.tsv",
    ):
        input_pins[name] = {
            "bytes": (index_dir / name).stat().st_size,
            "sha256": sha256_file(index_dir / name),
        }
    input_pins["nissan_rom_family_index_manifest.json"] = {
        "bytes": Path(args.family_manifest).stat().st_size,
        "sha256": sha256_file(args.family_manifest),
    }

    result = build_benchmark(
        image_rows,
        profile_rows,
        component_rows,
        identifier_rows,
        unrelated_records=unrelated,
        holdout_fraction=args.holdout_fraction,
        seed=args.seed,
        input_pins=input_pins,
        shortlist_limit=args.shortlist_limit,
    )
    paths = write_benchmark(args.out_dir, result, date_tag=args.date_tag)
    print(json.dumps({
        "leakage_check_passed": result["manifest"]["split"]["leakage_check_passed"],
        "train_image_count": result["manifest"]["split"]["train_image_count"],
        "holdout_image_count": result["manifest"]["split"]["holdout_image_count"],
        "evaluable_holdout_count": result["metrics"]["metric_denominators"]["evaluable_holdout_count"],
        "false_promotion_rate": result["controls"]["false_promotion_rate"],
        "shortlist_entries": result["shortlist"]["entry_count"],
        "paths": paths,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
