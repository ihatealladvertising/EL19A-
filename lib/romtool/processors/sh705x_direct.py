"""Path-aware direct ROM-reader discovery for SH705x targets.

This is a separate discovery class from interpolation-helper calls. It identifies
bounded direct/indexed reads whose register base is supported by a PC-relative
ROM pointer, but it does not infer calibration dimensions or physical semantics.
"""
from __future__ import annotations

from collections import Counter
import hashlib
from typing import Iterable, Optional, Tuple

from .sh705x import build_bounded_cfg, resolve_pc_relative_pool, u16


DEFAULT_MAX_BLOCKS_PER_ROUTINE = 96
MAX_BLOCKS_PER_ROUTINE_CAP = 384
DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK = 64


def _inside(value: Optional[int], low: int, high: int) -> bool:
    return isinstance(value, int) and low <= value < high


def _ram_alias_resolution(address: Optional[int], aliases: Iterable[dict]) -> Optional[dict]:
    """Translate a RAM EA through declared alias metadata only.

    A ROM-EA backing becomes a file offset only when the delta was explicitly
    present in the source alias map. Otherwise the result remains ROM-EA-domain.
    """
    if not isinstance(address, int) or isinstance(address, bool):
        return None
    for alias in aliases:
        try:
            source_start = int(alias["source_start"])
            source_end = int(alias["source_end_exclusive"])
            backing_start = int(alias["backing_start"])
            source_space = str(alias.get("source_space") or "RAM_EA")
            backing_space = str(alias["backing_space"])
            alias_id = str(alias["id"])
        except (KeyError, TypeError, ValueError):
            continue
        if source_space.casefold() != "ram_ea" or not source_start <= address < source_end:
            continue
        offset = address - source_start
        backing_address = backing_start + offset
        if backing_space.casefold() in ("file_offset", "decoded_rom_file_offset"):
            return {
                "alias_id": alias_id,
                "source_ram_ea": address,
                "alias_offset": offset,
                "backing_address": backing_address,
                "backing_rom_ea": None,
                "file_offset": backing_address,
                "address_space": "file_offset",
                "translation_basis": "explicit_file_offset_backing",
            }
        if backing_space.casefold() == "rom_ea":
            explicit_delta = bool(alias.get("rom_ea_to_file_offset_delta_explicit"))
            delta = alias.get("rom_ea_to_file_offset_delta")
            file_offset = backing_address + int(delta or 0) if explicit_delta else None
            return {
                "alias_id": alias_id,
                "source_ram_ea": address,
                "alias_offset": offset,
                "backing_address": backing_address,
                "backing_rom_ea": backing_address,
                "file_offset": file_offset,
                "address_space": "file_offset" if file_offset is not None else "rom_ea_candidate",
                "translation_basis": (
                    "explicit_rom_ea_to_file_offset_delta"
                    if explicit_delta else "ram_ea_to_rom_ea_only_no_file_offset_delta"
                ),
            }
        return None
    return None


def _function_entry_for_seed(
    rom: bytes,
    seed_pc: int,
    code_start: int,
    lookback_bytes: int,
) -> Tuple[int, str]:
    """Prefer a bounded SH-2 prologue; otherwise use a post-return boundary."""
    floor = max(code_start, seed_pc - lookback_bytes)
    prologue = None
    last_return = None
    for pc in range(seed_pc - 2, floor - 2, -2):
        word = u16(rom, pc)
        if word in (0x000B, 0x002B) and last_return is None:
            last_return = pc
        if word == 0x4F22:
            prologue = pc
            break
    if prologue is not None and (last_return is None or prologue > last_return):
        return prologue, "nearest_0x4F22_prologue_within_bounded_lookback"
    if last_return is not None:
        return min(last_return + 4, seed_pc), "nearest_preceding_RTS_RTE_plus_delay_slot"
    return seed_pc, "literal_pointer_load_seed_fallback_function_boundary_unproven"


def discover_direct_rom_reads(
    rom: bytes,
    *,
    code_start: int,
    data_low: int,
    data_high: int,
    helper_addresses: Optional[Iterable[int]] = None,
    ram_aliases: Optional[Iterable[dict]] = None,
    max_function_lookback: int = 0x1000,
    max_routines: int = 4096,
    max_blocks_per_routine: int = DEFAULT_MAX_BLOCKS_PER_ROUTINE,
    max_blocks_per_routine_cap: int = MAX_BLOCKS_PER_ROUTINE_CAP,
    max_instructions_per_block: int = DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK,
    continue_after_unknown_callee: bool = True,
    evidence_ref: str = "ev:sh705x-direct-reader-scan",
    data_window_basis: str = "explicit per-run candidate window; provenance not supplied",
) -> dict:
    """Discover direct ROM read candidates using path-specific CFG memory events.

    data_low/data_high are explicit per-run candidate bounds, not a universal
    SH7058 calibration layout. Object extents and physical semantics remain
    unproven unless supplied by separate target evidence.
    """
    if not isinstance(rom, bytes):
        rom = bytes(rom)
    if not (0 <= code_start < len(rom)):
        raise ValueError("code_start must lie inside decoded ROM")
    if not (0 <= data_low < data_high <= len(rom)):
        raise ValueError("data candidate window must be a nonempty in-image range")
    if max_function_lookback < 0 or max_routines <= 0:
        raise ValueError("function lookback and routine budget are invalid")
    if max_blocks_per_routine <= 0 or max_blocks_per_routine_cap < max_blocks_per_routine:
        raise ValueError("per-routine block budget cap must be >= a positive initial block budget")
    if max_blocks_per_routine <= 0 or max_instructions_per_block <= 0:
        raise ValueError("CFG budgets must be positive")

    helper_set = set(int(x) for x in (helper_addresses or ()))
    helper_padding = 0x200
    alias_rows = [dict(row) for row in (ram_aliases or ()) if isinstance(row, dict)]

    seed_rows = {}
    skipped_helper_literals = 0
    for pc in range(code_start, len(rom) - 1, 2):
        word = u16(rom, pc)
        if (word >> 12) not in (0xD, 0x9):
            continue
        value = resolve_pc_relative_pool(rom, pc, word)
        ram_alias_seed = _ram_alias_resolution(value, alias_rows)
        direct_rom_seed = _inside(value, data_low, data_high)
        if not direct_rom_seed and ram_alias_seed is None:
            continue
        if direct_rom_seed and any(abs(value - helper) <= helper_padding for helper in helper_set):
            skipped_helper_literals += 1
            continue
        entry_pc, boundary_method = _function_entry_for_seed(
            rom, pc, code_start, max_function_lookback
        )
        row = seed_rows.setdefault(entry_pc, {
            "function_entry_pc": entry_pc,
            "function_entry_hex": f"0x{entry_pc:05X}",
            "function_entry_method": boundary_method,
            "seed_literal_load_pcs": [],
            "seed_pointer_values": [],
            "seed_ram_aliases": [],
        })
        row["seed_literal_load_pcs"].append(pc)
        row["seed_pointer_values"].append(value)
        if ram_alias_seed is not None:
            row["seed_ram_aliases"].append({
                "alias_id": ram_alias_seed["alias_id"],
                "source_ram_ea": f"0x{value:08X}",
                "backing_address": f"0x{ram_alias_seed['backing_address']:X}",
                "address_space": ram_alias_seed["address_space"],
                "translation_basis": ram_alias_seed["translation_basis"],
            })

    ordered_seeds = [seed_rows[key] for key in sorted(seed_rows)]
    omitted_routines = max(0, len(ordered_seeds) - max_routines)
    selected_seeds = ordered_seeds[:max_routines]

    observations = {}
    candidates = {}
    routine_rows = []
    routine_failures = []
    total_cfg_blocks = 0
    total_memory_events = 0
    unsupported_total = 0
    unknown_total = 0
    boundary_total = 0
    routine_block_budget_exhausted_total = 0
    routine_block_budget_retry_total = 0
    merge_total = 0
    unresolved_base_events = 0
    unresolved_index_events = 0
    nonread_events = 0
    non_rom_memory_events = 0
    outside_candidate_window_pointer_events = 0
    ram_alias_mapped_read_event_keys = set()
    ram_alias_mapped_read_path_observations = 0
    ram_alias_unmapped_read_events = 0
    non_rom_memory_samples = []
    ram_alias_memory_samples = []
    outside_window_pointer_samples = []

    for seed in selected_seeds:
        entry_pc = seed["function_entry_pc"]
        current_block_budget = max_blocks_per_routine
        block_budget_retry_count = 0
        try:
            cfg = build_bounded_cfg(
                rom,
                entry_pc,
                max_blocks=current_block_budget,
                max_instructions_per_block=max_instructions_per_block,
                default_evidence_ref=evidence_ref,
                continue_after_unknown_callee=continue_after_unknown_callee,
            )
            while (
                any(
                    row.get("boundary_type") == "cfg_block_budget_exhausted"
                    for row in cfg.get("boundaries", [])
                )
                and current_block_budget < max_blocks_per_routine_cap
            ):
                current_block_budget = min(
                    max_blocks_per_routine_cap,
                    current_block_budget * 2,
                )
                block_budget_retry_count += 1
                cfg = build_bounded_cfg(
                    rom,
                    entry_pc,
                    max_blocks=current_block_budget,
                    max_instructions_per_block=max_instructions_per_block,
                    default_evidence_ref=evidence_ref,
                    continue_after_unknown_callee=continue_after_unknown_callee,
                )
        except Exception as exc:
            routine_failures.append({
                "function_entry_pc": entry_pc,
                "function_entry_hex": f"0x{entry_pc:05X}",
                "error": f"{type(exc).__name__}: {exc}",
            })
            continue

        blocks = cfg.get("blocks", [])
        events = cfg.get("memory_access_events", [])
        boundaries = cfg.get("boundaries", [])
        unsupported = cfg.get("unsupported_transitions", [])
        unknown = cfg.get("unknown_transitions", [])
        merges = cfg.get("merges", [])
        total_cfg_blocks += len(blocks)
        total_memory_events += len(events)
        unsupported_total += len(unsupported)
        unknown_total += len(unknown)
        boundary_total += len(boundaries)
        routine_block_budget_retry_total += block_budget_retry_count
        merge_total += len(merges)
        block_budget_exhausted = any(
            row.get("boundary_type") == "cfg_block_budget_exhausted"
            for row in boundaries
        )
        if block_budget_exhausted:
            routine_block_budget_exhausted_total += 1
        budget_boundaries = [
            row for row in boundaries
            if row.get("boundary_type") == "cfg_block_budget_exhausted"
        ]
        retained_boundaries = list(boundaries[:24])
        retained_ids = {row.get("boundary_id") for row in retained_boundaries}
        retained_boundaries.extend(
            row for row in budget_boundaries
            if row.get("boundary_id") not in retained_ids
        )

        routine_rows.append({
            **seed,
            "block_count": len(blocks),
            "memory_access_event_count": len(events),
            "merge_count": len(merges),
            "unsupported_transition_count": len(unsupported),
            "unknown_transition_count": len(unknown),
            "boundary_count": len(boundaries),
            "block_budget_exhausted": block_budget_exhausted,
            "block_budget_retry_count": block_budget_retry_count,
            "max_blocks_used": current_block_budget,
            "exit_kinds": dict(sorted(Counter(
                str(row.get("exit_kind") or "unknown") for row in blocks
            ).items())),
            "coverage_status": (
                "PARTIAL_BLOCK_BUDGET_EXHAUSTED" if block_budget_exhausted
                else "PARTIAL_UNSUPPORTED" if (unsupported or unknown or boundaries)
                else "BOUNDED_OBSERVED"
            ),
            "boundaries": retained_boundaries,
        })

        for event in events:
            if event.get("access") != "read":
                nonread_events += 1
                continue
            source_base_value = event.get("base_register_value_before_access")
            source_effective_ea = event.get("effective_data_ea")
            base_origin = str(event.get("base_register_origin_before_access") or "unknown")
            index_value = event.get("index_register_value_before_access")
            mode = str(event.get("addressing_mode") or "unknown")
            base_alias = _ram_alias_resolution(source_base_value, alias_rows)
            effective_alias = _ram_alias_resolution(source_effective_ea, alias_rows)
            ram_alias_used = bool(
                base_alias and (
                    source_effective_ea is None
                    or (
                        effective_alias
                        and effective_alias["alias_id"] == base_alias["alias_id"]
                        and effective_alias["address_space"] == base_alias["address_space"]
                    )
                )
            )
            base_value = (
                base_alias["file_offset"] if ram_alias_used and base_alias["file_offset"] is not None
                else base_alias["backing_address"] if ram_alias_used
                else source_base_value
            )
            effective_ea = (
                effective_alias["file_offset"] if ram_alias_used and effective_alias and effective_alias["file_offset"] is not None
                else effective_alias["backing_address"] if ram_alias_used and effective_alias
                else source_effective_ea
            )
            mapped_space = base_alias["address_space"] if ram_alias_used else "rom_ea_candidate"
            if ram_alias_used:
                base_is_rom = (
                    isinstance(base_value, int) and (
                        _inside(base_value, data_low, data_high)
                        if mapped_space == "file_offset" else mapped_space == "rom_ea_candidate"
                    )
                )
                effective_is_rom = (
                    isinstance(effective_ea, int) and (
                        _inside(effective_ea, data_low, data_high)
                        if mapped_space == "file_offset" else mapped_space == "rom_ea_candidate"
                    )
                )
            else:
                base_is_rom = _inside(source_base_value, data_low, data_high)
                effective_is_rom = _inside(source_effective_ea, data_low, data_high)
            pointer_origin = (
                "pool_" in base_origin
                or base_origin.startswith("add@")
                or base_origin.startswith("sub@")
                or base_origin.startswith("mov")
            )
            if ram_alias_used and base_is_rom and (effective_ea is None or effective_is_rom):
                ram_alias_mapped_read_path_observations += 1
                # A seed may rediscover the same machine instruction from
                # multiple literal-load roots. Count the static read site once
                # per mapping tuple; retain each CFG path observation separately.
                ram_alias_mapped_read_event_keys.add((
                    event.get("instruction_pc"),
                    base_alias.get("alias_id"),
                    source_base_value,
                    source_effective_ea,
                    mapped_space,
                    event.get("width_bytes"),
                ))
                if len(ram_alias_memory_samples) < 64:
                    ram_alias_memory_samples.append({
                        "reader_pc": event.get("instruction_pc"),
                        "source_ram_base": source_base_value,
                        "source_ram_effective_ea": source_effective_ea,
                        "mapped_base": base_value,
                        "mapped_effective_ea": effective_ea,
                        "address_space": mapped_space,
                        "alias_id": base_alias["alias_id"],
                        "translation_basis": base_alias["translation_basis"],
                        "width_bytes": event.get("width_bytes"),
                    })
            elif isinstance(source_base_value, int) and 0xFFFF0000 <= source_base_value <= 0xFFFFFFFF:
                non_rom_memory_events += 1
                if base_alias is not None:
                    ram_alias_unmapped_read_events += 1
                if len(non_rom_memory_samples) < 64:
                    non_rom_memory_samples.append({
                        "reader_pc": event.get("instruction_pc"),
                        "base_value": source_base_value,
                        "addressing_mode": mode,
                        "effective_ea": source_effective_ea,
                        "width_bytes": event.get("width_bytes"),
                        "path_state_id": event.get("path_state_id"),
                        "alias_mapping_attempted": base_alias is not None,
                        "alias_mapping_failure": (
                            "effective_ea_not_translatable_through_same_alias"
                            if base_alias is not None else "base_not_in_declared_alias"
                        ),
                    })
                continue
            elif base_alias is not None and not ram_alias_used:
                ram_alias_unmapped_read_events += 1
                if len(ram_alias_memory_samples) < 64:
                    ram_alias_memory_samples.append({
                        "reader_pc": event.get("instruction_pc"),
                        "source_ram_base": source_base_value,
                        "source_ram_effective_ea": source_effective_ea,
                        "alias_id": base_alias["alias_id"],
                        "mapping_status": "effective_address_not_translatable_through_same_alias",
                        "width_bytes": event.get("width_bytes"),
                    })
                continue

            # A ROM-derived pointer outside this run's candidate window is a
            # known out-of-window reference, not an unresolved candidate.
            if (
                isinstance(base_value, int)
                and 0 <= base_value < len(rom)
                and not base_is_rom
                and pointer_origin
            ):
                outside_candidate_window_pointer_events += 1
                if len(outside_window_pointer_samples) < 64:
                    outside_window_pointer_samples.append({
                        "reader_pc": event.get("instruction_pc"),
                        "base_value": base_value,
                        "addressing_mode": mode,
                        "effective_ea": effective_ea,
                        "width_bytes": event.get("width_bytes"),
                        "path_state_id": event.get("path_state_id"),
                    })
                continue

            if not base_is_rom or not (pointer_origin or ram_alias_used):
                unresolved_base_events += 1
                obs_key = (
                    f"unresolved:{entry_pc:05X}:{event.get('instruction_pc', 0):05X}:"
                    f"{event.get('path_state_id', 'na')}:{event.get('memory_event_id', 'na')}"
                )
                observations[obs_key] = {
                    "observation_id": obs_key,
                    "discovery_class": "DIRECT_ROM_READ_UNRESOLVED",
                    "event": dict(event),
                    "candidate_base": None,
                    "effective_ea_in_candidate_window": effective_is_rom,
                    "candidate_window": [data_low, data_high],
                    "resolution_status": "UNRESOLVED_ROM_BASE_OR_POINTER_PROVENANCE",
                    "physical_semantics": "UNRESOLVED",
                }
                continue

            width = int(event.get("width_bytes") or 0)
            if width not in (1, 2, 4):
                unresolved_base_events += 1
                continue
            base = int(base_value)
            if index_value is None and event.get("index_register") is not None:
                unresolved_index_events += 1
            if mode == "indexed":
                discovery_class = "DIRECT_INDEXED_READ"
            elif mode == "register_indirect":
                discovery_class = "DIRECT_POINTER_READ"
            elif mode == "displaced":
                discovery_class = "DIRECT_DISPLACED_READ"
            elif mode == "gbr_relative":
                discovery_class = "DIRECT_GBR_READ"
            else:
                discovery_class = "DIRECT_ROM_READ_CANDIDATE"

            event_id = str(event.get("memory_event_id") or "")
            obs_id = hashlib.sha256(
                f"{hashlib.sha256(rom).hexdigest()}|{event_id}|{base:08X}|{width}".encode("ascii")
            ).hexdigest()[:24]
            offset = effective_ea - base if isinstance(effective_ea, int) else None
            obs = {
                "observation_id": f"direct-read:{obs_id}",
                "discovery_class": discovery_class,
                "function_entry_pc": entry_pc,
                "function_entry_method": seed["function_entry_method"],
                "object_base": base,
                "object_base_hex": f"0x{base:05X}",
                "effective_ea": effective_ea,
                "effective_ea_hex": (
                    f"0x{effective_ea:05X}" if isinstance(effective_ea, int) else None
                ),
                "source_ram_base_value": source_base_value if ram_alias_used else None,
                "source_ram_effective_ea": source_effective_ea if ram_alias_used else None,
                "ram_alias_id": base_alias["alias_id"] if ram_alias_used else None,
                "ram_alias_translation_basis": base_alias["translation_basis"] if ram_alias_used else None,
                "byte_offset_from_base": offset,
                "element_width_bytes": width,
                "index_register": event.get("index_register"),
                "index_value": index_value,
                "address_expression": event.get("address_expression"),
                "addressing_mode": mode,
                "reader_pc": event.get("instruction_pc"),
                "reader_pc_hex": event.get("pc_hex"),
                "path_state_id": event.get("path_state_id"),
                "incoming_edge_id": event.get("incoming_edge_id"),
                "incoming_edge_kind": event.get("incoming_edge_kind"),
                "branch_condition_node": event.get("branch_condition_node"),
                "delay_slot_of_pc": event.get("delay_slot_of_pc"),
                "base_register": event.get("base_register"),
                "base_register_origin": base_origin,
                "element_signedness": event.get("signedness"),
                "load_extension": event.get("load_extension"),
                "pointer_provenance_status": (
                    "VERIFIED_RAM_ALIAS_TRANSLATION"
                    if ram_alias_used else "ROM_POINTER_REGISTER_ORIGIN_PRESENT"
                ),
                "address_space": mapped_space,
                "candidate_window": [data_low, data_high],
                "candidate_window_applies": mapped_space == "file_offset",
                "candidate_window_is_universal": False,
                "extent_bytes": None,
                "dimensions": None,
                "extent_status": "NOT_PROVEN_BY_SINGLE_OR_BOUNDED_READ_EVENT",
                "physical_semantics": "UNRESOLVED",
                "target_read_instruction_observed": True,
                "is_target_proof": False,
                "evidence_ref": evidence_ref,
                "source_memory_event": dict(event),
            }
            observations[obs["observation_id"]] = obs

            ckey = (base, width, mapped_space)
            candidate = candidates.setdefault(ckey, {
                "candidate_id": (
                    f"direct:{hashlib.sha256(rom).hexdigest()[:12]}:"
                    f"{mapped_space}:{base:05X}:{width}"
                ),
                "discovery_class": discovery_class,
                "object_base": base,
                "object_base_hex": f"0x{base:05X}",
                "element_width_bytes": width,
                "candidate_window": [data_low, data_high],
                "candidate_window_applies": mapped_space == "file_offset",
                "address_space": mapped_space,
                "ram_alias_ids": [],
                "reader_sites": [],
                "observations": [],
                "observed_offsets": [],
                "minimum_observed_span_bytes": None,
                "extent_bytes": None,
                "dimensions": None,
                "extent_status": "NOT_PROVEN",
                "physical_semantics": "UNRESOLVED",
                "target_read_instruction_observed": True,
                "is_target_proof": False,
            })
            candidate["reader_sites"].append(event.get("instruction_pc"))
            candidate["observations"].append(obs["observation_id"])
            if ram_alias_used:
                candidate["ram_alias_ids"].append(base_alias["alias_id"])
            if offset is not None and offset >= 0:
                candidate["observed_offsets"].append(offset)
                candidate["minimum_observed_span_bytes"] = max(
                    candidate["minimum_observed_span_bytes"] or 0,
                    offset + width,
                )

    normalized_candidates = []
    for candidate in candidates.values():
        candidate["reader_sites"] = sorted(set(candidate["reader_sites"]))
        candidate["observations"] = sorted(set(candidate["observations"]))
        candidate["observed_offsets"] = sorted(set(candidate["observed_offsets"]))
        normalized_candidates.append(candidate)
    normalized_candidates.sort(key=lambda row: (
        row["address_space"], row["object_base"], row["element_width_bytes"], row["discovery_class"]
    ))
    for candidate in normalized_candidates:
        candidate["ram_alias_ids"] = sorted(set(candidate.get("ram_alias_ids") or []))

    observation_rows = sorted(observations.values(), key=lambda row: (
        row.get("function_entry_pc") or 0,
        (row.get("event") or {}).get("instruction_pc", row.get("reader_pc") or 0),
        row.get("path_state_id") or "",
        row.get("observation_id") or "",
    ))
    direct_count = sum(
        1 for row in observation_rows
        if row.get("discovery_class") != "DIRECT_ROM_READ_UNRESOLVED"
    )
    return {
        "schema": "sh705x-direct-rom-read-discovery-v1",
        "decoded_rom_sha256": hashlib.sha256(rom).hexdigest(),
        "decoded_rom_size_bytes": len(rom),
        "code_start": code_start,
        "candidate_data_window": {
            "start": data_low,
            "end_exclusive": data_high,
            "basis": data_window_basis,
        },
        "tool": {
            "name": "lib.romtool.processors.sh705x_direct.discover_direct_rom_reads",
            "evidence_ref": evidence_ref,
        },
        "coverage": {
            "literal_pointer_seed_count": sum(len(row["seed_literal_load_pcs"]) for row in ordered_seeds),
            "routine_candidate_count": len(ordered_seeds),
            "routine_scanned_count": len(routine_rows),
            "routine_omitted_by_budget": omitted_routines,
            "max_routines": max_routines,
            "max_blocks_per_routine": max_blocks_per_routine,
            "max_blocks_per_routine_cap": max_blocks_per_routine_cap,
            "max_instructions_per_block": max_instructions_per_block,
            "routine_failure_count": len(routine_failures),
            "cfg_block_count": total_cfg_blocks,
            "memory_access_event_count": total_memory_events,
            "direct_rom_read_observation_count": direct_count,
            "direct_rom_read_candidate_count": len(normalized_candidates),
            "ram_alias_seed_count": sum(len(row.get("seed_ram_aliases") or []) for row in ordered_seeds),
            "ram_alias_mapped_read_event_count": len(ram_alias_mapped_read_event_keys),
            "ram_alias_mapped_read_path_observation_count": ram_alias_mapped_read_path_observations,
            "ram_alias_unmapped_read_event_count": ram_alias_unmapped_read_events,
            "ram_alias_mapped_candidate_count": sum(
                bool(row.get("ram_alias_ids")) for row in normalized_candidates
            ),
            "ram_alias_memory_samples": ram_alias_memory_samples,
            "unresolved_base_or_provenance_count": unresolved_base_events,
            "non_rom_memory_event_count": non_rom_memory_events,
            "outside_candidate_window_pointer_event_count": outside_candidate_window_pointer_events,
            "non_rom_memory_samples": non_rom_memory_samples,
            "outside_candidate_window_pointer_samples": outside_window_pointer_samples,
            "unresolved_index_count": unresolved_index_events,
            "nonread_access_event_count": nonread_events,
            "unsupported_transition_count": unsupported_total,
            "unknown_transition_count": unknown_total,
            "boundary_count": boundary_total,
            "routine_block_budget_exhausted_count": routine_block_budget_exhausted_total,
            "routine_block_budget_retry_count": routine_block_budget_retry_total,
            "merge_count": merge_total,
            "skipped_helper_literal_seed_count": skipped_helper_literals,
        },
        "routines": routine_rows,
        "routine_failures": routine_failures,
        "candidates": normalized_candidates,
        "observations": observation_rows,
        "helper_candidates_are_separate": True,
        "ram_alias_mapping": {
            "alias_count": len(alias_rows),
            "alias_ids": sorted(str(row.get("id") or "") for row in alias_rows),
            "translation_requires_explicit_delta_for_rom_ea_to_file_offset": True,
            "object_crosswalk_consumed": False,
        },
        "physical_semantics_promoted": False,
    }
