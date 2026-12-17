from __future__ import annotations

import hashlib
import unittest

from lib.romtool.direct_reader_candidate_discovery import discover_alias_reader_candidates


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_reader_candidate(
    base: int,
    width: int,
    offsets: list[int],
    reader_pcs: list[int],
    *,
    candidate_id: str,
    discovery_class: str = "DIRECT_INDEXED_READ",
    address_space: str = "file_offset",
    alias_ids: list[str] | None = None,
    signedness: str = "unsigned",
    unresolved: bool = False,
) -> tuple[dict, list[dict]]:
    if alias_ids is None:
        alias_ids = ["TEST_RAM_ALIAS"] if address_space == "file_offset" else []
    effective_alias_ids = list(alias_ids) if alias_ids is not None else ["TEST_RAM_ALIAS"]
    obs = []
    obs_ids = []
    for index, offset in enumerate(offsets):
        reader_pc = reader_pcs[index % len(reader_pcs)]
        obs_id = f"{candidate_id}-obs-{index}"
        obs_ids.append(obs_id)
        obs.append({
            "observation_id": obs_id,
            "object_base": base,
            "effective_ea": None if unresolved else base + offset,
            "byte_offset_from_base": None if unresolved else offset,
            "element_width_bytes": width,
            "addressing_mode": "register_indirect" if discovery_class == "DIRECT_POINTER_READ" else "indexed",
            "discovery_class": discovery_class,
            "reader_pc": reader_pc,
            "element_signedness": signedness,
            "load_extension": "zero_extend" if signedness == "unsigned" else "sign_extend",
            "address_space": address_space,
            "ram_alias_id": effective_alias_ids[0] if effective_alias_ids else None,
            "ram_alias_translation_basis": "explicit_rom_ea_to_file_offset_delta" if effective_alias_ids else None,
            "is_target_proof": False,
        })
    candidate = {
        "candidate_id": candidate_id,
        "object_base": base,
        "object_base_hex": f"0x{base:06X}",
        "element_width_bytes": width,
        "address_space": address_space,
        "ram_alias_ids": effective_alias_ids,
        "discovery_class": discovery_class,
        "reader_sites": reader_pcs,
        "observations": obs_ids,
        "extent_bytes": None,
        "extent_status": "NOT_PROVEN",
        "is_target_proof": False,
    }
    return candidate, obs


class AliasReaderCandidateDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.rom = bytes((i * 17 + 3) & 0xFF for i in range(0x4000))

    def test_forms_minimum_span_vector_from_zero_based_aligned_accesses(self):
        base = 0x1000
        candidate, observations = make_reader_candidate(
            base, 2, [0, 6, 8, 14], [0x200, 0x240],
            candidate_id="vector-1",
        )
        report = discover_alias_reader_candidates({
            "candidates": [],
            "direct_reader_candidates": [candidate],
            "direct_reader_observations": observations,
        }, self.rom)

        self.assertEqual(report["summary"]["formed_candidate_count"], 0)
        self.assertEqual(report["summary"]["formed_scalar_candidate_count"], 0)
        self.assertEqual(report["summary"]["formed_vector_root_count"], 1)
        self.assertEqual(report["candidates"], [])
        root = report["roots"][0]
        self.assertEqual(root["base"], base)
        self.assertEqual(root["address_space"], "file_offset")
        self.assertEqual(root["observed_offsets"], [0, 6, 8, 14])
        self.assertEqual(root["minimum_observed_span_bytes"], 16)
        self.assertEqual(root["root_status"], "sparse_reader_root_lower_bound_only")
        self.assertFalse(root["complete_object_extent_proven"])
        self.assertFalse(root["geometry_synthesized"])
        self.assertFalse(root["is_target_proof"])
        self.assertFalse(report["configuration"]["known_good_anchor_input"])

    def test_forms_raw_scalar_only_from_resolved_base_pointer_reads(self):
        base = 0x1200
        candidate, observations = make_reader_candidate(
            base, 2, [0, 0], [0x310],
            candidate_id="scalar-1",
            discovery_class="DIRECT_POINTER_READ",
        )
        report = discover_alias_reader_candidates({
            "candidates": [],
            "direct_reader_candidates": [candidate],
            "direct_reader_observations": observations,
        }, self.rom)

        self.assertEqual(report["summary"]["formed_scalar_candidate_count"], 1)
        row = report["candidates"][0]
        self.assertEqual(row["discovery_class"], "DIRECT_READER_SCALAR")
        self.assertEqual(row["geometry_variants"][0]["dim1"], 1)
        self.assertEqual(row["geometry_variants"][0]["dim2"], 1)
        self.assertEqual(row["spans"][0]["byte_length"], 2)
        self.assertEqual(row["extent_status"], "observed_single_access_width_only")

    def test_rejects_single_observation_scalar_even_when_one_reader_site_is_present(self):
        candidate, observations = make_reader_candidate(
            0x1250, 2, [0], [0x350],
            candidate_id="one-observation-scalar",
            discovery_class="DIRECT_POINTER_READ",
        )
        report = discover_alias_reader_candidates({
            "candidates": [],
            "direct_reader_candidates": [candidate],
            "direct_reader_observations": observations,
        }, self.rom, min_scalar_observations=2)

        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["roots"], [])
        self.assertEqual(
            report["rejected"][0]["reason_code"],
            "insufficient_scalar_observation_count",
        )

    def test_rejects_short_or_single_site_noise_and_unresolved_index_seed(self):
        cases = [
            make_reader_candidate(0x1300, 2, [0, 2, 4], [0x410], candidate_id="short-noise"),
            make_reader_candidate(0x1400, 2, [0], [0x420], candidate_id="unresolved-seed", unresolved=True),
        ]
        candidates = [row[0] for row in cases]
        observations = [obs for _, rows in cases for obs in rows]
        report = discover_alias_reader_candidates({
            "candidates": [],
            "direct_reader_candidates": candidates,
            "direct_reader_observations": observations,
        }, self.rom)

        self.assertEqual(report["candidates"], [])
        reasons = {row["source_candidate_id"]: row["reason_code"] for row in report["rejected"]}
        self.assertEqual(reasons["short-noise"], "insufficient_distinct_vector_offsets")
        self.assertEqual(reasons["unresolved-seed"], "no_resolved_effective_address_in_explicit_alias_domain")

    def test_never_promotes_rom_ea_numeric_coincidences_or_unmapped_file_offsets(self):
        romea, romea_obs = make_reader_candidate(
            0x1500, 2, [0], [0x510],
            candidate_id="romea-only",
            discovery_class="DIRECT_POINTER_READ",
            address_space="rom_ea_candidate",
            alias_ids=[],
        )
        file_no_alias, file_obs = make_reader_candidate(
            0x1600, 2, [0], [0x520],
            candidate_id="file-without-alias",
            discovery_class="DIRECT_POINTER_READ",
            address_space="file_offset",
            alias_ids=[],
        )
        report = discover_alias_reader_candidates({
            "candidates": [],
            "direct_reader_candidates": [romea, file_no_alias],
            "direct_reader_observations": romea_obs + file_obs,
        }, self.rom)

        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["summary"]["ignored_non_file_offset_candidate_count"], 1)
        self.assertEqual(
            report["rejected"][0]["reason_code"],
            "missing_explicit_ram_alias_identity",
        )

    def test_does_not_duplicate_helper_roots(self):
        base = 0x1700
        candidate, observations = make_reader_candidate(
            base, 2, [0, 0], [0x610],
            candidate_id="already-helper",
            discovery_class="DIRECT_POINTER_READ",
        )
        report = discover_alias_reader_candidates({
            "candidates": [{"candidate_id": "helper-1", "base": base}],
            "direct_reader_candidates": [candidate],
            "direct_reader_observations": observations,
        }, self.rom)

        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["rejected"][0]["reason_code"], "already_discovered_by_helper_scan")

    def test_rejects_inconsistent_signedness_and_out_of_bounds_spans(self):
        base = 0x1800
        candidate, observations = make_reader_candidate(
            base, 2, [0, 2, 4, 6], [0x710, 0x720],
            candidate_id="signedness-conflict",
        )
        observations[-1]["element_signedness"] = "signed"
        edge_candidate, edge_observations = make_reader_candidate(
            len(self.rom) - 2, 2, [0, 2, 4, 6], [0x730, 0x740],
            candidate_id="edge-vector",
        )
        report = discover_alias_reader_candidates({
            "candidates": [],
            "direct_reader_candidates": [candidate, edge_candidate],
            "direct_reader_observations": observations + edge_observations,
        }, self.rom)

        reasons = {row["source_candidate_id"]: row["reason_code"] for row in report["rejected"]}
        self.assertEqual(reasons["signedness-conflict"], "reader_signedness_not_consistent")
        # The access base is in-bounds, but its evidence-derived minimum span is not.
        self.assertEqual(reasons["edge-vector"], "vector_minimum_observed_span_out_of_bounds")

    def test_disabled_path_is_empty_and_anchor_independent(self):
        base = 0x1900
        candidate, observations = make_reader_candidate(
            base, 2, [0, 2, 4, 6], [0x810, 0x820], candidate_id="disabled-case"
        )
        report = discover_alias_reader_candidates({
            "candidates": [],
            "direct_reader_candidates": [candidate],
            "direct_reader_observations": observations,
        }, self.rom, enabled=False)
        self.assertEqual(report["candidates"], [])
        self.assertFalse(report["configuration"]["known_good_anchor_input"])
        self.assertFalse(report["configuration"]["uprev_crosswalk_input"])


if __name__ == "__main__":
    unittest.main()
