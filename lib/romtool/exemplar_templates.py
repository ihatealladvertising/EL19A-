"""Conservative cross-ROM function-role exemplar matching."""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Optional


EXEMPLAR_INDEX_SCHEMA = "nissan-exemplar-function-index-v1"
EXEMPLAR_MATCH_SCHEMA = "nissan-exemplar-match-v1"


def _read_json(path: Path) -> dict:
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def _open_text_table(path: Path):
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    return opener(path, "rt", encoding="utf-8", errors="replace", newline="")


def _int_value(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text, 16 if text.lower().startswith("0x") else 10)
    except ValueError:
        return None


def _normalized_text(value: Any) -> str:
    return str(value or "").strip().lower()


def _processor_family(value: Any) -> str:
    profile = str(value or "").strip().upper()
    if profile.startswith("SH7058"):
        return "SH7058"
    if profile.startswith("SH7055"):
        return "SH7055"
    return profile if profile and profile != "UNKNOWN" else ""


def _feature(observation: dict) -> list[str]:
    return [
        _normalized_text(observation.get("helper_kind")),
        _normalized_text(observation.get("element_type")),
        _normalized_text(observation.get("axis1_type")),
        _normalized_text(observation.get("axis2_type")),
    ]


def _signature_hash(features: list[list[str]]) -> str:
    payload = json.dumps(features, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _definition_geometry_matches(definition: dict, call: dict) -> bool:
    return (
        _normalized_text(definition.get("element_type"))
        == _normalized_text(call.get("element_type"))
        and _int_value(definition.get("dim1")) == _int_value(call.get("dim1"))
        and _int_value(definition.get("dim2")) == _int_value(call.get("dim2"))
    )


def _definition_row(row: dict) -> Optional[dict]:
    if (
        row.get("identity_link_status") != "LINKED_EXACT_FID"
        or row.get("extraction_disposition") != "EXTRACTED"
    ):
        return None
    name = str(row.get("table_name") or "").strip()
    if not name:
        return None
    try:
        axes = json.loads(row.get("axis_details_json") or "[]")
        axes_error = None
    except (TypeError, ValueError) as exc:
        axes = []
        axes_error = str(exc)
    return {
        "name": name,
        "category": str(row.get("table_category") or ""),
        "table_type": str(row.get("table_type") or ""),
        "element_type": str(row.get("element_type") or row.get("storagetype_normalized") or ""),
        "dim1": _int_value(row.get("sizex")),
        "dim2": _int_value(row.get("sizey")) or 1,
        "scaling": str(row.get("scaling") or ""),
        "scaling_units": str(row.get("scaling_units") or ""),
        "scaling_expression": str(row.get("scaling_expression") or ""),
        "axis_hints": axes if isinstance(axes, list) else [],
        "axis_hints_error": axes_error,
        "source": {
            "xml_doc_id": str(row.get("xml_doc_id") or ""),
            "xml_source_path": str(row.get("xml_source_path") or ""),
            "xml_source_sha256": str(row.get("xml_source_sha256") or ""),
            "xmlid": str(row.get("xmlid") or ""),
            "crosswalk_id": str(row.get("crosswalk_id") or ""),
            "linked_fid": str(row.get("linked_fid") or ""),
            "linked_decoded_rom_sha256": str(row.get("linked_decoded_rom_sha256") or "").lower(),
            "storageaddress_hex": str(row.get("storageaddress_hex") or ""),
            "identity_link_status": "LINKED_EXACT_FID",
            "extraction_disposition": "EXTRACTED",
        },
    }


def _catalogue_profiles(catalogue: dict, *, source_path: str = "") -> list[dict]:
    manifest = catalogue.get("manifest") or {}
    image = manifest.get("input") or {}
    rom_sha = str(image.get("decoded_rom_sha256") or "").lower()
    if len(rom_sha) != 64:
        return []
    processor = _processor_family(manifest.get("processor_profile"))
    if not processor:
        processor = _processor_family((catalogue.get("target_identity") or {}).get("fid_cpu"))
    candidates = {}
    for candidate in catalogue.get("candidates") or []:
        base = _int_value(candidate.get("base"))
        if base is not None:
            candidates[base] = candidate

    groups: dict[tuple[str, int], list[dict]] = {}
    for observation in catalogue.get("observations") or []:
        cfg_start = _int_value(observation.get("cfg_function_start"))
        caller_start = _int_value(observation.get("caller_start_candidate"))
        if cfg_start is not None:
            boundary_kind, start = "cfg_function_start", cfg_start
        elif caller_start is not None:
            boundary_kind, start = "caller_start_candidate", caller_start
        else:
            continue
        groups.setdefault((boundary_kind, start), []).append(observation)

    profiles = []
    for (boundary_kind, start), observations in sorted(groups.items()):
        observations = sorted(
            observations,
            key=lambda row: (
                _int_value(row.get("call_pc")) is None,
                _int_value(row.get("call_pc")) or 0,
                str(row.get("call_id") or ""),
            ),
        )
        slots = []
        seen_calls = set()
        for observation in observations:
            call_pc = _int_value(observation.get("call_pc"))
            base = _int_value(observation.get("base"))
            call_key = (call_pc, base, tuple(_feature(observation)))
            if call_key in seen_calls:
                continue
            seen_calls.add(call_key)
            candidate = candidates.get(base) if base is not None else None
            slots.append({
                "slot": len(slots),
                "feature": _feature(observation),
                "call_pc": call_pc,
                "base": base,
                "address_hex": "0x{:05X}".format(base) if base is not None else None,
                "candidate_id": (candidate or {}).get("candidate_id"),
                "dim1": _int_value(observation.get("dim1")),
                "dim2": _int_value(observation.get("dim2")) or 1,
                "element_type": str(observation.get("element_type") or ""),
                "axis1_type": str(observation.get("axis1_type") or ""),
                "axis2_type": str(observation.get("axis2_type") or ""),
                "geometry_conflict": bool((candidate or {}).get("geometry_conflict")),
                "axis_conflict": bool(
                    (candidate or {}).get("axis1_conflict")
                    or (candidate or {}).get("axis2_conflict")
                ),
            })
        if not slots:
            continue
        features = [slot["feature"] for slot in slots]
        boundary_methods = sorted({
            str(
                ((row.get("instruction_context") or {}).get("caller_boundary_method"))
                or ("cfg_function_start" if row.get("cfg_function_start") is not None else "")
            )
            for row in observations
            if row.get("instruction_context") or row.get("cfg_function_start") is not None
        })
        profiles.append({
            "function_id": hashlib.sha256(
                "{}:{}:{}:{}".format(rom_sha, boundary_kind, start, _signature_hash(features)).encode("utf-8")
            ).hexdigest()[:20],
            "rom_sha256": rom_sha,
            "processor_profile": processor,
            "source_path": source_path or str(image.get("path") or ""),
            "function_start": start,
            "boundary_kind": boundary_kind,
            "boundary_methods": boundary_methods,
            "signature": features,
            "signature_sha256": _signature_hash(features),
            "slots": slots,
        })
    return profiles


def build_exemplar_index(
    catalogue_paths: Iterable[Path],
    crosswalk_path: Path,
    family_index_path: Optional[Path] = None,
) -> dict:
    """Build a compact index from saved scan catalogues and exact-FID XML rows."""
    definitions: dict[tuple[str, int], list[dict]] = {}
    unique_definitions = set()
    with _open_text_table(Path(crosswalk_path)) as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            definition = _definition_row(row)
            if definition is None:
                continue
            rom_sha = definition["source"]["linked_decoded_rom_sha256"]
            address = _int_value(row.get("storageaddress_hex") or row.get("storageaddress_raw"))
            if rom_sha and address is not None:
                definitions.setdefault((rom_sha, address), []).append(definition)
                unique_definitions.add((
                    rom_sha,
                    address,
                    definition["source"]["crosswalk_id"],
                    definition["source"]["xml_doc_id"],
                ))

    family_components = {}
    if family_index_path is not None:
        family_index = _read_json(Path(family_index_path))
        for image in family_index.get("images") or []:
            rom_sha = str(image.get("decoded_rom_sha256") or "").lower()
            component_id = str(image.get("candidate_component_id") or "")
            if rom_sha and component_id:
                family_components[rom_sha] = component_id

    profiles = []
    seen_images = set()
    catalogue_inputs = []
    ordered_catalogues = sorted((Path(p) for p in catalogue_paths), key=lambda p: str(p).lower())
    for catalogue_path in ordered_catalogues:
        catalogue = _read_json(catalogue_path)
        input_sha = str(
            ((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256") or ""
        ).lower()
        catalogue_inputs.append({
            "path": catalogue_path.name,
            "sha256": _sha256_file(catalogue_path),
            "decoded_rom_sha256": input_sha,
        })
        if not input_sha or input_sha in seen_images:
            continue
        seen_images.add(input_sha)
        image_profiles = _catalogue_profiles(catalogue, source_path=catalogue_path.name)
        for profile in image_profiles:
            profile["candidate_component_id"] = family_components.get(input_sha)
            for slot in profile["slots"]:
                if slot["base"] is None:
                    continue
                rows = definitions.get((input_sha, slot["base"]), [])
                for definition in rows:
                    definition = dict(definition)
                    definition["geometry_matches_scan"] = _definition_geometry_matches(definition, slot)
                    slot.setdefault("definitions", []).append(definition)
            profiles.append(profile)

    profiles.sort(key=lambda p: (p["rom_sha256"], p["function_start"], p["function_id"]))
    return {
        "schema": EXEMPLAR_INDEX_SCHEMA,
        "source_corpus": {
            "catalogue_count": len(seen_images),
            "catalogue_file_count": len(ordered_catalogues),
            "function_profile_count": len(profiles),
            "unique_exact_fid_definition_count": len(unique_definitions),
            "definition_attachment_count": sum(
                len(slot.get("definitions") or [])
                for profile in profiles for slot in profile["slots"]
            ),
            "crosswalk_path": Path(crosswalk_path).name,
            "crosswalk_sha256": _sha256_file(crosswalk_path),
            "family_index_path": Path(family_index_path).name if family_index_path else None,
            "family_index_sha256": _sha256_file(family_index_path) if family_index_path else None,
            "family_image_count": len(family_components),
        },
        "source_catalogues": catalogue_inputs,
        "family_component_by_rom_sha256": family_components,
        "functions": profiles,
        "evidence_limits": [
            "caller_start_candidate is a nearest-prologue heuristic, not a proven function boundary",
            "exact-FID XML linkage identifies an exemplar source ROM but does not prove target semantic equivalence",
            "function fingerprints use ordered helper, element, and axis-type structure; addresses, names, and values are excluded",
            "donor axis values, scaling, and addresses are never copied to the target",
        ],
    }


def match_exemplars(catalogue: dict, index: dict) -> dict:
    """Match target helper-function fingerprints and emit conservative proposals."""
    if index.get("schema") != EXEMPLAR_INDEX_SCHEMA:
        raise ValueError("Unsupported exemplar index schema")
    target_sha = str(
        ((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256") or ""
    ).lower()
    target_component = (index.get("family_component_by_rom_sha256") or {}).get(target_sha)
    target_profiles = _catalogue_profiles(catalogue)
    by_signature: dict[str, list[dict]] = {}
    for profile in index.get("functions") or []:
        by_signature.setdefault(profile.get("signature_sha256", ""), []).append(profile)

    candidate_by_base = {
        _int_value(row.get("base")): row
        for row in catalogue.get("candidates") or []
        if _int_value(row.get("base")) is not None
    }
    matches_by_address: dict[str, dict] = {}
    function_match_count = 0
    for target_profile in target_profiles:
        processor = _processor_family(target_profile.get("processor_profile"))
        source_profiles = [
            profile
            for profile in by_signature.get(target_profile["signature_sha256"], [])
            if profile.get("rom_sha256") != target_sha
            and processor
            and _processor_family(profile.get("processor_profile")) == processor
        ]
        if not source_profiles:
            continue
        function_match_count += len(source_profiles)
        same_component_profiles = [
            profile for profile in source_profiles
            if target_component
            and profile.get("candidate_component_id") == target_component
        ]
        proposal_profiles = same_component_profiles or source_profiles
        family_context_basis = (
            "same_candidate_component"
            if same_component_profiles
            else "no_same_candidate_component_exemplar"
            if target_component
            else "target_component_unknown"
        )
        per_rom: dict[str, list[dict]] = {}
        for profile in proposal_profiles:
            per_rom.setdefault(profile["rom_sha256"], []).append(profile)

        for target_slot in target_profile["slots"]:
            base = target_slot.get("base")
            if base is None or base not in candidate_by_base:
                continue
            target_candidate = candidate_by_base[base]
            addr_hex = "0x{:05X}".format(base)
            slot_sources = []
            ambiguous_roms = []
            for rom_sha, donor_functions in sorted(per_rom.items()):
                if len(donor_functions) != 1:
                    ambiguous_roms.append(rom_sha)
                    continue
                donor_slots = donor_functions[0].get("slots") or []
                if target_slot["slot"] >= len(donor_slots):
                    continue
                donor_slot = donor_slots[target_slot["slot"]]
                if donor_slot.get("geometry_conflict") or donor_slot.get("axis_conflict"):
                    continue
                same_shape = (
                    target_slot.get("dim1") == donor_slot.get("dim1")
                    and target_slot.get("dim2") == donor_slot.get("dim2")
                    and _normalized_text(target_slot.get("element_type"))
                    == _normalized_text(donor_slot.get("element_type"))
                    and _normalized_text(target_slot.get("axis1_type"))
                    == _normalized_text(donor_slot.get("axis1_type"))
                    and _normalized_text(target_slot.get("axis2_type"))
                    == _normalized_text(donor_slot.get("axis2_type"))
                    and target_slot["feature"] == donor_slot["feature"]
                )
                if not same_shape:
                    continue
                for definition in donor_slot.get("definitions") or []:
                    if not definition.get("geometry_matches_scan"):
                        continue
                    slot_sources.append({
                        "name": definition["name"],
                        "category": definition.get("category") or "",
                        "element_type": definition.get("element_type") or "",
                        "dim1": definition.get("dim1"),
                        "dim2": definition.get("dim2"),
                        "axis_hints": definition.get("axis_hints") or [],
                        "axis_hints_error": definition.get("axis_hints_error"),
                        "source_rom_sha256": rom_sha,
                        "source_candidate_component_id": donor_functions[0].get("candidate_component_id"),
                        "source_function_id": donor_functions[0]["function_id"],
                        "source_function_start": donor_functions[0]["function_start"],
                        "source_address_hex": donor_slot.get("address_hex"),
                        "source": definition["source"],
                    })

            names_by_rom: dict[str, set[str]] = {}
            for row in slot_sources:
                names_by_rom.setdefault(row["source_rom_sha256"], set()).add(row["name"])
            unambiguous_names = {
                next(iter(names))
                for names in names_by_rom.values()
                if len(names) == 1
            }
            all_names = {row["name"] for row in slot_sources}
            consensus_name = None
            if (
                len(names_by_rom) >= 2
                and len(unambiguous_names) == 1
                and all(len(names) == 1 for names in names_by_rom.values())
                and all_names == unambiguous_names
                and (not target_component or same_component_profiles)
            ):
                consensus_name = next(iter(unambiguous_names))
            name_lead = next(iter(all_names)) if len(all_names) == 1 else None

            if target_candidate.get("geometry_conflict") or target_candidate.get("axis1_conflict") or target_candidate.get("axis2_conflict"):
                geometry_status = "target_geometry_conflict"
            elif slot_sources:
                geometry_status = "exact_slot_geometry"
            else:
                geometry_status = "no_exact_definition_geometry"
            match = {
                "function_signature_sha256": target_profile["signature_sha256"],
                "target_function_id": target_profile["function_id"],
                "target_function_start": target_profile["function_start"],
                "target_boundary_kind": target_profile["boundary_kind"],
                "target_boundary_methods": target_profile["boundary_methods"],
                "target_candidate_component_id": target_component,
                "family_context_basis": family_context_basis,
                "target_slot": target_slot["slot"],
                "geometry_status": geometry_status,
                "source_function_count": len(proposal_profiles),
                "source_rom_count": len(per_rom),
                "ambiguous_source_roms": ambiguous_roms,
                "source_definitions": slot_sources,
                "name_consensus": consensus_name,
                "name_lead": name_lead,
                "transfer_applied": False,
                "target_proof": False,
                "semantic_equivalence_asserted": False,
                "axis_hints_applied": False,
            }
            candidate_entry = matches_by_address.setdefault(addr_hex, {
                "candidate_id": target_candidate.get("candidate_id"),
                "address": base,
                "address_hex": addr_hex,
                "function_matches": [],
            })
            candidate_entry["function_matches"].append(match)

    for candidate in matches_by_address.values():
        candidate["function_matches"].sort(
            key=lambda row: (row["target_function_start"], row["target_slot"])
        )
        exact = [
            row for row in candidate["function_matches"]
            if row["geometry_status"] == "exact_slot_geometry"
        ]
        candidate["name_consensus"] = next(
            (row["name_consensus"] for row in exact if row.get("name_consensus")),
            None,
        )
        leads = {
            row["name_lead"]
            for row in exact
            if row.get("name_lead")
        }
        candidate["name_lead"] = next(iter(leads)) if len(leads) == 1 else None
        candidate["name_conflict"] = len(leads) > 1
        candidate["axis_hints"] = [
            {
                "source_rom_sha256": source["source_rom_sha256"],
                "source_name": source["name"],
                "hints": source["axis_hints"],
                "applied_to_target": False,
            }
            for row in exact
            for source in row["source_definitions"]
        ]
        candidate["transfer_applied"] = False
        candidate["target_proof"] = False
        candidate["semantic_equivalence_asserted"] = False

    return {
        "schema": EXEMPLAR_MATCH_SCHEMA,
        "target_rom_sha256": target_sha,
        "index_schema": index.get("schema"),
        "summary": {
            "target_function_count": len(target_profiles),
            "matched_function_profile_count": function_match_count,
            "target_candidate_component_id": target_component,
            "matched_candidate_count": len(matches_by_address),
            "exact_slot_geometry_count": sum(
                any(match["geometry_status"] == "exact_slot_geometry" for match in row["function_matches"])
                for row in matches_by_address.values()
            ),
            "name_consensus_count": sum(bool(row.get("name_consensus")) for row in matches_by_address.values()),
            "name_conflict_count": sum(bool(row.get("name_conflict")) for row in matches_by_address.values()),
        },
        "candidates": matches_by_address,
        "evidence_limits": list(index.get("evidence_limits") or []),
    }


def load_exemplar_index(path: Path) -> dict:
    return _read_json(Path(path))


def _lcs_pairs(a: list[tuple], b: list[tuple]) -> list[tuple[int, int]]:
    m, n = len(a), len(b)
    if m == 0 or n == 0 or m * n > 2500:
        return []
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if a[i] == b[j]:
                dp[i][j] = 1 + dp[i + 1][j + 1]
            else:
                dp[i][j] = dp[i + 1][j] if dp[i + 1][j] >= dp[i][j + 1] else dp[i][j + 1]
    out: list[tuple[int, int]] = []
    i = j = 0
    while i < m and j < n:
        if a[i] == b[j]:
            out.append((i, j))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    return out


def match_exemplars_tolerant(catalogue: dict, index: dict, *, min_similarity: float = 0.80) -> dict:
    """Run exact exemplar matching plus tolerant LCS slot alignment for multi-slot functions."""
    exact_result = match_exemplars(catalogue, index)
    matches_by_address = dict(exact_result.get("candidates") or {})
    target_sha = str(((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256") or "").lower()
    target_profiles = _catalogue_profiles(catalogue)
    candidate_by_base = {
        _int_value(row.get("base")): row
        for row in catalogue.get("candidates") or []
        if _int_value(row.get("base")) is not None
    }
    index_funcs = [
        p for p in (index.get("functions") or [])
        if p.get("rom_sha256") != target_sha
    ]

    for tp in target_profiles:
        t_slots = tp.get("slots") or []
        if len(t_slots) < 3:
            continue
        proc = _processor_family(tp.get("processor_profile"))
        t_sig = [tuple(s["feature"]) for s in t_slots]
        best_sim = 0.0
        best_matches: list[tuple[dict, list[tuple[int, int]]]] = []
        for dp in index_funcs:
            if proc and _processor_family(dp.get("processor_profile")) != proc:
                continue
            if dp.get("signature_sha256") == tp.get("signature_sha256"):
                continue  # already handled by exact match
            d_slots = dp.get("slots") or []
            if abs(len(d_slots) - len(t_slots)) > max(2, len(t_slots) // 4):
                continue
            pairs = _lcs_pairs(t_sig, [tuple(s["feature"]) for s in d_slots])
            if len(pairs) < 2:
                continue
            sim = (2.0 * len(pairs)) / float(len(t_slots) + len(d_slots))
            if sim < min_similarity:
                continue
            if sim > best_sim + 1e-6:
                best_sim = sim
                best_matches = [(dp, pairs)]
            elif abs(sim - best_sim) <= 1e-6:
                best_matches.append((dp, pairs))

        if not best_matches:
            continue
        for ti, _t_feat in enumerate(t_sig):
            tslot = t_slots[ti]
            base = tslot.get("base")
            if base is None or base not in candidate_by_base:
                continue
            addr_hex = "0x{:05X}".format(base)
            if addr_hex in matches_by_address:
                continue
            tc = candidate_by_base[base]
            if tc.get("geometry_conflict") or tc.get("axis1_conflict") or tc.get("axis2_conflict"):
                continue
            slot_sources = []
            for dp, pairs in best_matches:
                di = next((dj for tj, dj in pairs if tj == ti), None)
                if di is None:
                    continue
                dslot = (dp.get("slots") or [])[di]
                if dslot.get("dim1") != tslot.get("dim1") or dslot.get("dim2") != tslot.get("dim2"):
                    continue
                if _normalized_text(dslot.get("element_type")) != _normalized_text(tslot.get("element_type")):
                    continue
                for defn in dslot.get("definitions") or []:
                    if not defn.get("geometry_matches_scan"):
                        continue
                    slot_sources.append({
                        "name": defn["name"],
                        "category": defn.get("category") or "",
                        "element_type": defn.get("element_type") or "",
                        "dim1": defn.get("dim1"),
                        "dim2": defn.get("dim2"),
                        "axis_hints": defn.get("axis_hints") or [],
                        "axis_hints_error": defn.get("axis_hints_error"),
                        "source_rom_sha256": dp["rom_sha256"],
                        "source_candidate_component_id": dp.get("candidate_component_id"),
                        "source_function_id": dp["function_id"],
                        "source_function_start": dp["function_start"],
                        "source_address_hex": dslot.get("address_hex"),
                        "source": defn["source"],
                    })
            if not slot_sources:
                continue
            all_names = {s["name"] for s in slot_sources}
            matches_by_address[addr_hex] = {
                "candidate_id": tc.get("candidate_id"),
                "address": base,
                "address_hex": addr_hex,
                "name_consensus": next(iter(all_names)) if (len(all_names) == 1 and len({s["source_rom_sha256"] for s in slot_sources}) >= 2) else None,
                "name_lead": next(iter(all_names)) if len(all_names) == 1 else None,
                "name_conflict": len(all_names) > 1,
                "function_matches": [{
                    "match_method": "lcs_tolerant",
                    "lcs_similarity": round(best_sim, 4),
                    "target_function_start": tp["function_start"],
                    "target_slot": tslot["slot"],
                    "geometry_status": "exact_slot_geometry",
                    "source_rom_count": len({s["source_rom_sha256"] for s in slot_sources}),
                    "source_definitions": slot_sources,
                    "name_consensus": next(iter(all_names)) if (len(all_names) == 1 and len({s["source_rom_sha256"] for s in slot_sources}) >= 2) else None,
                    "name_lead": next(iter(all_names)) if len(all_names) == 1 else None,
                    "transfer_applied": False,
                    "target_proof": False,
                    "semantic_equivalence_asserted": False,
                    "axis_hints_applied": False,
                }],
                "axis_hints": [],
                "transfer_applied": False,
                "target_proof": False,
                "semantic_equivalence_asserted": False,
            }

    exact_result["candidates"] = matches_by_address
    exact_result["summary"]["matched_candidate_count"] = len(matches_by_address)
    exact_result["summary"]["name_consensus_count"] = sum(
        bool(row.get("name_consensus")) for row in matches_by_address.values()
    )
    return exact_result


