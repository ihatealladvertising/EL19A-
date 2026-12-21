import hashlib
import io
import json
import struct
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from lib.romtool.pattern_axis_discovery import (
    CORRESPONDENCE_CLASSES,
    associate_vectors_to_tables,
    classify_cross_rom_vector_correspondence,
    classify_rom_regions,
    discover_pattern_vectors,
)
from tools import context_aware_scantool as cli


def _pack_u16(vals):
    return b"".join(struct.pack(">H", v) for v in vals)


def _pack_i16(vals):
    return b"".join(struct.pack(">h", v) for v in vals)


def _pack_u8(vals):
    return bytes(vals)


def _pack_i8(vals):
    return b"".join(struct.pack(">b", v) for v in vals)


class PatternAxisDiscoveryUnitTests(unittest.TestCase):
    def test_region_coverage_is_gap_free_protects_fill_boundaries_and_preserves_unmapped_domains(self):
        # Construct 0x4400-byte synthetic image with IVT [0, 0x400), u16 vector ending in 0x00,
        # 160-byte 0x00 fill, then u16 vector starting with 0x000A, plus explicit region overrides.
        buf = bytearray(b"\xA5" * 0x4400)
        # Put 8-element u16 vector at 0x1000..0x1010 ending in 0x8200 (low byte 0x00 touches fill)
        vec_before = [400, 800, 1200, 1600, 2000, 2400, 2800, 0x8200]
        buf[0x1000:0x1010] = _pack_u16(vec_before)
        # 160 bytes of 0x00 fill right after 0x1010 -> [0x1010, 0x10B0), where [0x100F] is already 0x00!
        buf[0x1010:0x10B0] = b"\x00" * 160
        # 8-element u16 vector starting at 0x10B0 with leading 0x000A
        vec_after = [10, 20, 40, 80, 160, 320, 640, 1280]
        buf[0x10B0:0x10C0] = _pack_u16(vec_after)

        rom = bytes(buf)
        cov = classify_rom_regions(
            rom,
            explicit_regions=[
                (0x3000, 0x3100, "unknown", "unclassified_padding_block"),
                (0x3200, 0x3300, "unsupported", "encrypted_blob"),
            ],
        )
        # Gap-free contiguous partition check across full ROM length
        regions = cov["regions"]
        self.assertEqual(regions[0]["start"], 0)
        self.assertEqual(regions[-1]["end_exclusive"], len(rom))
        for prev, nxt in zip(regions, regions[1:]):
            self.assertEqual(prev["end_exclusive"], nxt["start"])
        self.assertEqual(
            cov["scanned_bytes"] + cov["excluded_bytes"] + cov["unknown_bytes"] + cov["unsupported_bytes"],
            len(rom),
        )
        self.assertEqual(regions[0]["classification"], "excluded")
        self.assertEqual(regions[0]["start"], 0)
        self.assertEqual(regions[0]["end_exclusive"], 0x400)
        self.assertFalse(cov["alias_map_provenance"]["available"])
        self.assertFalse(cov["alias_map_provenance"]["unmapped_domains_coerced"])
        self.assertGreaterEqual(len(cov["external_or_unmapped_domains"]), 2)

        # Boundary safety check: both vectors touching the 0x00 fill must remain intact
        res = discover_pattern_vectors(rom, region_coverage=cov, min_points=6, min_distinct=4)
        hits = {(v["address"], v["element_type"], v["count"]) for v in res["vectors"]}
        self.assertIn((0x1000, "uint16", 8), hits)
        self.assertIn((0x10B0, "uint16", 8), hits)

    def test_pattern_discovery_covers_all_classes_overlapping_types_splits_and_filtering(self):
        buf = bytearray(b"\x5A" * 0x2000)
        # 1) Strictly increasing u16[8] at 0x0400
        buf[0x0400:0x0410] = _pack_u16([400, 800, 1200, 1600, 2000, 2400, 2800, 3200])
        # 2) Strictly decreasing u16[8] at 0x0500 (must keep stored descending order, never sorted)
        buf[0x0500:0x0510] = _pack_u16([6400, 5600, 4800, 4000, 3200, 2400, 1600, 800])
        # 3) Non-strict monotonic with repeats u16[8] at 0x0600
        buf[0x0600:0x0610] = _pack_u16([100, 100, 200, 300, 400, 500, 600, 600])
        # 4) Piecewise / irregular monotonic u16[8] at 0x0700 (non-uniform breakpoint steps)
        buf[0x0700:0x0710] = _pack_u16([0, 10, 25, 60, 140, 400, 1200, 4000])
        # 5) Signed int16 crossing zero at 0x0800 (overlaps uint16 if looked at raw, must keep both!)
        buf[0x0800:0x0810] = _pack_i16([-400, -300, -200, -100, 0, 100, 200, 300])
        # 6) Adjacent standard boundary split: 16 consecutive increasing u16 values = two 8-pt axes back-to-back
        buf[0x0900:0x0920] = _pack_u16([100 * i for i in range(1, 17)])
        buf[0x0920:0x0922] = _pack_u16([0])  # boundary breaker after 16-pt run
        # 7) Low-diversity plateau (only 2 distinct values over 8 pts) -> filtered with recorded reason
        buf[0x0A00:0x0A10] = _pack_u16([500, 500, 500, 500, 500, 500, 500, 900])
        # 8) Constant flat run u16[8] at 0x0B00
        buf[0x0B00:0x0B10] = _pack_u16([777] * 8)
        # 9) Non-monotonic control u16[8] at 0x0C00
        buf[0x0C00:0x0C10] = _pack_u16([100, 900, 200, 800, 300, 700, 400, 600])
        # 10) Signed int8 negative-to-positive vector at 0x0D00
        buf[0x0D00:0x0D08] = _pack_i8([-40, -30, -20, -10, 0, 10, 20, 30])
        # 11) Sentinel-flanked uint8[8] vector where byte before (0x00) <= first and byte after (0xFF) >= last
        buf[0x0DFF] = 0x00
        buf[0x0E00:0x0E08] = _pack_u8([10, 20, 30, 40, 50, 60, 70, 80])
        buf[0x0E08] = 0xFF

        rom = bytes(buf)
        res = discover_pattern_vectors(rom, exclude_ivt=False, min_points=6, min_distinct=4, max_controls=64)
        self.assertFalse(res["evidence_policy"]["helper_calls_used_as_seeds"])
        self.assertFalse(res["evidence_policy"]["anchors_or_a2l_used_as_seeds"])
        self.assertFalse(res["evidence_policy"]["is_target_proof"])
        self.assertFalse(res["evidence_policy"]["physical_semantics_assigned"])

        by_key = {(v["address"], v["element_type"], v["count"]): v for v in res["vectors"]}

        # Check all monotonic / signed / descending / piecewise classes
        self.assertEqual(by_key[(0x0400, "uint16", 8)]["pattern_class"], "strictly_increasing")
        self.assertEqual(by_key[(0x0500, "uint16", 8)]["pattern_class"], "strictly_decreasing")
        self.assertEqual(by_key[(0x0500, "uint16", 8)]["stored_order"], "descending")
        self.assertEqual(by_key[(0x0500, "uint16", 8)]["raw_values"], [6400, 5600, 4800, 4000, 3200, 2400, 1600, 800])
        self.assertEqual(by_key[(0x0600, "uint16", 8)]["pattern_class"], "non_strict_monotonic_with_repeats")
        self.assertEqual(by_key[(0x0700, "uint16", 8)]["pattern_class"], "piecewise_irregular_monotonic")
        self.assertEqual(by_key[(0x0800, "int16", 8)]["pattern_class"], "strictly_increasing")
        self.assertEqual(by_key[(0x0800, "int16", 8)]["raw_values"][0], -400)
        self.assertEqual(by_key[(0x0D00, "int8", 8)]["pattern_class"], "strictly_increasing")
        self.assertEqual(by_key[(0x0D00, "int8", 8)]["raw_values"][0], -40)
        self.assertIn((0x0E00, "uint8", 8), by_key)
        self.assertEqual(by_key[(0x0E00, "uint8", 8)]["raw_values"], [10, 20, 30, 40, 50, 60, 70, 80])

        # Boundary split retains 16-pt maximal AND 8-pt prefix + suffix/post-prefix
        self.assertIn((0x0900, "uint16", 16), by_key)
        self.assertIn((0x0900, "uint16", 8), by_key)
        self.assertIn((0x0910, "uint16", 8), by_key)

        # Low-diversity plateau filtered with reason count; constant + non-monotonic controls present
        self.assertNotIn((0x0A00, "uint16", 8), by_key)
        self.assertGreater(res["summary"]["filtered_or_rejected_counts"].get("low_diversity_plateau_below_threshold", 0), 0)
        emitted_classes = set(res["summary"]["counts_by_pattern_class"].keys())
        self.assertTrue({
            "strictly_increasing",
            "strictly_decreasing",
            "non_strict_monotonic_with_repeats",
            "piecewise_irregular_monotonic",
            "constant_flat",
            "non_monotonic_control",
        }.issubset(emitted_classes))

    def test_association_preserves_xy_split_reuse_conflicts_weak_proximity_and_unbound_vectors(self):
        rom = bytearray(b"\x5A" * 0x2000)
        vec_x_vals = [500, 1000, 1500, 2000, 2500, 3000, 3500, 4000]
        vec_y_vals = [8000, 7000, 6000, 5000, 4000, 3000, 2000, 1000]
        vec_alt_x_vals = [100, 200, 300, 400, 500, 600, 700, 800]
        vec_unbound_vals = [11, 22, 33, 44, 55, 66, 77, 88]

        rom[0x0400:0x0410] = _pack_u16(vec_x_vals)      # exact link shared by Table A & Table B
        rom[0x041E:0x0420] = _pack_u16([0])               # boundary breaker before descending vector
        rom[0x0420:0x0430] = _pack_u16(vec_y_vals)      # descending axis2 exact link to Table A
        rom[0x0430:0x0432] = _pack_u16([9999])            # boundary breaker after descending vector
        rom[0x0434:0x0444] = _pack_u16(vec_alt_x_vals)  # nearby 8-pt competing vector for Table A axis1 (proximity only)
        rom[0x1500:0x1510] = _pack_u16(vec_unbound_vals)  # far from any table -> remains unbound

        res = discover_pattern_vectors(bytes(rom), exclude_ivt=False)
        candidates = [
            {
                "candidate_id": "cand:tableA:0x0450",
                "base": 0x0450,
                "base_hex": "0x00450",
                "address_space": "file_offset",
                "file_offset": 0x0450,
                "geometry_variants": [{"dim1": 8, "dim2": 8, "byte_length": 128, "element_width_bytes": 2}],
                "axis1_variants": [{"address": 0x0400, "count": 8, "type": "uint16"}],
                "axis2_variants": [{"address": 0x0420, "count": 8, "type": "uint16"}],
                "spans": [{"start": 0x0450, "end_exclusive": 0x04D0}],
            },
            {
                "candidate_id": "cand:tableB:0x0800",
                "base": 0x0800,
                "base_hex": "0x00800",
                "address_space": "file_offset",
                "file_offset": 0x0800,
                "geometry_variants": [{"dim1": 8, "dim2": 8, "byte_length": 128, "element_width_bytes": 2}],
                # Intentional count/type mismatch at 0x0400 triggers edge_conflict without suppressing edge
                "axis1_variants": [{"address": 0x0400, "count": 16, "type": "uint32"}],
                "axis2_variants": [],
                "spans": [{"start": 0x0800, "end_exclusive": 0x0880}],
            },
            {
                # Unmapped EA space candidate must never be coerced into file_offset
                "candidate_id": "cand:unmapped:0xFFFF4000",
                "base": 0xFFFF4000,
                "base_hex": "0xFFFF4000",
                "address_space": "rom_ea_candidate",
                "file_offset": None,
                "geometry_variants": [{"dim1": 8, "dim2": 8, "byte_length": 128}],
                "spans": [],
            },
        ]
        assoc = associate_vectors_to_tables(res["vectors"], candidates=candidates, observations=[])
        self.assertEqual(assoc["summary"]["table_candidate_count"], 2)
        self.assertFalse(assoc["evidence_policy"]["single_axis_winner_forced"])
        self.assertFalse(assoc["evidence_policy"]["proximity_sufficient_by_itself"])

        edges = assoc["edges"]
        # Vector at 0x0400 binds to BOTH tableA (exact) and tableB (conflict) -> vector_reuse_count == 2
        x_edges = [e for e in edges if e["vector_address"] == 0x0400 and e["vector_element_type"] == "uint16" and e["vector_count"] == 8]
        self.assertEqual({e["table_candidate_id"] for e in x_edges}, {"cand:tableA:0x0450", "cand:tableB:0x0800"})
        for e in x_edges:
            self.assertEqual(e["vector_reuse_count"], 2)

        # Y / axis2 edge has reverse order detected
        y_edges = [e for e in edges if e["vector_address"] == 0x0420 and e["dimension_role"] == "axis2" and e["vector_element_type"] == "uint16"]
        self.assertTrue(any(e["reverse_order_detected"] and e["dimension_label"] == "Y" for e in y_edges))

        # Proximity-only edge (0x0434 -> tableA axis1) flagged weak_proximity_only & competes with 0x0400 -> dimension_ambiguity
        prox_edges = [e for e in edges if e["vector_address"] == 0x0434 and e["table_candidate_id"] == "cand:tableA:0x0450" and e["dimension_role"] == "axis1"]
        self.assertTrue(any(e["proximity_weak_only"] for e in prox_edges))
        self.assertGreaterEqual(assoc["summary"]["dimension_ambiguity_count"], 1)
        self.assertTrue(all(not a["single_winner_forced"] for a in assoc["dimension_ambiguities"]))
        self.assertGreaterEqual(assoc["summary"]["edge_conflict_count"], 1)

        # Unbound vector at 0x1500 remains first-class
        unbound_set = set(assoc["unbound_vector_ids"])
        vec_unbound = next(v for v in res["vectors"] if v["address"] == 0x1500 and v["element_type"] == "uint16")
        self.assertIn(vec_unbound["vector_id"], unbound_set)

    def test_cross_rom_vector_correspondence_covers_all_seven_classes_without_address_joins(self):
        def _vec(vid, addr_hex, etype, vals, bo="big_endian"):
            fmt = {"uint8": ">B", "int8": ">b", "uint16": ">H", "int16": ">h"}[etype]
            raw = b"".join(struct.pack(fmt, v) for v in vals)
            return {
                "vector_id": vid,
                "address_hex": addr_hex,
                "element_type": etype,
                "byte_order": bo,
                "count": len(vals),
                "raw_values": list(vals),
                "payload_sha256": hashlib.sha256(raw).hexdigest(),
            }

        base_vals = [100, 200, 300, 400, 500, 600, 700, 800]
        va = [
            _vec("a_exact", "0x01000", "uint16", base_vals),
            _vec("a_alt_decl", "0x02000", "uint16", base_vals),
            _vec("a_affine", "0x03000", "uint16", base_vals),
            _vec("a_nonlin", "0x04000", "uint16", base_vals),
            _vec("a_subseq", "0x05000", "uint16", [200, 300, 400, 500, 600, 700]),
            _vec("a_morph", "0x06000", "uint16", [0, 1, 2, 3, 4, 5, 6, 7]),
            _vec("a_unavail", "0x07000", "uint16", []),
        ]
        # Different source addresses (`0x8xxxx`) across ROM B to ensure address-independence
        vb = [
            _vec("b_exact", "0x81000", "uint16", base_vals),
            _vec("b_alt_decl", "0x82000", "int16", base_vals),  # same raw bytes & values, int16 vs uint16 decl
            _vec("b_affine", "0x83000", "uint16", [2 * x + 150 for x in base_vals]),
            _vec("b_nonlin", "0x84000", "uint16", [100, 140, 200, 270, 350, 440, 540, 650]),  # r~0.992 -> NORMALIZED_SHAPE_OR_NONLINEAR_ONLY
            _vec("b_subseq", "0x85000", "uint16", [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]),
            _vec("b_morph", "0x86000", "uint16", [0, 2, 4, 6, 8, 10, 12, 22]),  # r~0.943 -> MORPHOLOGY_ONLY_CANDIDATE
            {"vector_id": "b_unavail", "address_hex": "0x87000", "element_type": "uint16", "raw_values": None},
        ]
        # Pairwise controlled checks on matching slots
        expectations = [
            (va[0], vb[0], "EXACT_RAW_TYPED"),
            (va[1], vb[1], "EXACT_RAW_COMPATIBLE_ALTERNATE_DECL"),
            (va[2], vb[2], "AFFINE_NORMALIZED_MATCH"),
            (va[3], vb[3], "NORMALIZED_SHAPE_OR_NONLINEAR_ONLY"),
            (va[4], vb[4], "PARTIAL_SUBSEQUENCE_MATCH"),
            (va[5], vb[5], "MORPHOLOGY_ONLY_CANDIDATE"),
            (va[6], vb[6], "NO_MATCH_OR_UNAVAILABLE"),
        ]
        for a, b, want_cls in expectations:
            res = classify_cross_rom_vector_correspondence(
                [a],
                [b],
                image_a_sha256="1" * 64,
                image_b_sha256="2" * 64,
                cross_architecture=True,
                related_family_non_independent=True,
                include_non_matches=True,
            )
            self.assertEqual(res["summary"]["counts_by_class"][want_cls], 1, f"Expected {want_cls} for {a['vector_id']}")
            pair = res["pairs"][0]
            self.assertFalse(pair["raw_numeric_address_join_used"])
            self.assertTrue(pair["cross_architecture"])
            self.assertFalse(pair["same_architecture_sh705x"])
            self.assertTrue(pair["related_family_non_independent"])
            self.assertFalse(pair["is_target_proof"])
            self.assertFalse(pair["semantic_equivalence_asserted"])
        self.assertEqual(len(CORRESPONDENCE_CLASSES), 7)

    def test_cross_rom_correspondence_fast_batch_matches_phase1_exact(self):
        def _mk(vid, etype, vals):
            fmt = {"uint8": ">B", "int8": ">b", "uint16": ">H", "int16": ">h"}[etype]
            raw = b"".join(struct.pack(fmt, v) for v in vals)
            return {
                "vector_id": vid,
                "address_hex": "0x01000",
                "element_type": etype,
                "byte_order": "big_endian",
                "count": len(vals),
                "raw_values": list(vals),
                "payload_sha256": hashlib.sha256(raw).hexdigest(),
            }

        patterns = [
            ("uint16", [100, 200, 300, 400, 500, 600, 700, 800]),
            ("int16", [100, 200, 300, 400, 500, 600, 700, 800]),
            ("uint16", [800, 700, 600, 500, 400, 300, 200, 100]),
            ("uint16", [100, 140, 200, 270, 350, 440, 540, 650]),
            ("uint16", [0, 2, 4, 6, 8, 10, 12, 22]),
            ("uint16", [10, 10, 10, 10, 10, 10, 10, 10]),
            ("int16", [10, 20, 30, 40, 50, 60, -5, -10]),
            ("uint16", [10, 20, 30, 40, 50, 60, 65531, 65526]),  # shares raw SHA with previous int16
        ]
        vecs_a = [_mk(f"a_{i}", *patterns[i % len(patterns)]) for i in range(420)]
        vecs_a.append({"vector_id": "a_unavail", "address_hex": "0x02000", "element_type": "uint16", "raw_values": None})
        vecs_b = [_mk(f"b_{i}", *patterns[(i * 3) % len(patterns)]) for i in range(420)]
        vecs_b.append({"vector_id": "b_unavail", "address_hex": "0x82000", "element_type": "uint16", "raw_values": None})

        exact = classify_cross_rom_vector_correspondence(
            vecs_a, vecs_b, include_non_matches=True, max_pairs=500_000,
        )
        fast = classify_cross_rom_vector_correspondence(
            vecs_a, vecs_b, include_non_matches=True, max_pairs=5,
        )
        self.assertTrue(fast["summary"]["truncated_at_max_pairs"])
        self.assertEqual(fast["summary"]["counts_by_class"], exact["summary"]["counts_by_class"])


class PatternAxisCliIntegrationTests(unittest.TestCase):
    def _synthetic_rom(self):
        buf = bytearray(b"\x5A" * 0x4800)
        buf[0x1200:0x1210] = _pack_u16([500, 1000, 1500, 2000, 2500, 3000, 3500, 4000])
        buf[0x1400:0x1420] = _pack_u16([i * 100 for i in range(1, 17)])
        return bytes(buf)

    def _mock_catalogue(self, decoded_sha, helper_axes):
        return {
            "schema": "sh705x-per-address-catalogue-v1",
            "manifest": {"address_space": "file_offset", "processor_profile": "SH7058"},
            "candidates": [{
                "candidate_id": "cand:synthetic#file_offset:0x02000",
                "identity_key": {"decoded_rom_sha256": decoded_sha},
                "base": 0x2000,
                "base_hex": "0x02000",
                "address_space": "file_offset",
                "ea": None,
                "file_offset": 0x2000,
                "evidence_class": "target",
                "geometry_variants": [{"dim1": 8, "byte_length": 16, "element_width_bytes": 2}],
                "geometry_conflict": False,
                "axis1_variants": [{"address": 0x1200, "count": 8, "type": "uint16"}] if helper_axes else [],
                "axis2_variants": [],
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [{"role": "axis1", "axis_id": ax["axis_id"]} for ax in helper_axes],
                "spans": [{"start": 0x2000, "end_exclusive": 0x2010}],
            }] if helper_axes else [],
            "observations": [{"base": 0x2000, "base_hex": "0x02000", "call_pc": 0x22000, "resolution_status": "candidate_resolved"}] if helper_axes else [],
            "axes": helper_axes,
        }

    def test_helper_first_mode_is_completely_invariant_and_writes_no_pattern_artifact(self):
        decoded = self._synthetic_rom()
        decoded_sha = hashlib.sha256(decoded).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(decoded)
            out_default = root / "default"
            out_explicit = root / "explicit-helper-first"

            helper_axes = [{
                "axis_id": "axis:0x01200:uint16:8",
                "address": 0x1200,
                "address_hex": "0x01200",
                "axis_type": "uint16",
                "count": 8,
                "sha256": hashlib.sha256(decoded[0x1200:0x1210]).hexdigest(),
            }]
            scan_doc = {
                "schema": "sh7058-cross-rom-scan-v1",
                "input": {"decoded_rom_sha256": decoded_sha},
                "tool": {"name": "synthetic", "source_sha256": "a" * 64},
                "layout": {"inference_method": "synthetic"},
                "summary": {"helper_count": 1, "call_count": 1, "resolved_call_count": 1, "unresolved_call_count": 0, "unique_resolved_table_bases": 1},
                "helpers": [{"address": 0x20000}],
                "calls": [{"call_pc": 0x22000, "table": 0x2000}],
                "tables": [],
            }
            catalogue = self._mock_catalogue(decoded_sha, helper_axes)

            for args_extra, out_dir in (([], out_default), (["--scan-strategy", "helper-first"], out_explicit)):
                output = io.StringIO()
                with (
                    mock.patch.object(cli, "load_any_rom", return_value=decoded),
                    mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                    mock.patch.object(cli, "discover_helpers", return_value={0x20000: object()}),
                    mock.patch.object(cli, "extract_calls", return_value=[{"call_pc": 0x22000}]),
                    mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                    mock.patch.object(cli, "to_per_address_catalogue", return_value=json.loads(json.dumps(catalogue))),
                    mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                    redirect_stdout(output),
                ):
                    rc = cli.main(["--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root), *args_extra])
                self.assertEqual(rc, 0, output.getvalue())
                self.assertFalse((out_dir / "pattern_axis_discovery.json").exists())

            for name in ("catalogue.json", "scan_export.json", "evidence_dossier.json"):
                self.assertEqual((out_default / name).read_bytes(), (out_explicit / name).read_bytes())

    def test_pattern_first_disables_helpers_keeps_alias_map_and_compares_cross_rom_and_diff(self):
        decoded = self._synthetic_rom()
        decoded_sha = hashlib.sha256(decoded).hexdigest()
        sibling = bytearray(self._synthetic_rom())
        # Relocate exact same 8-pt vector to a totally different offset in sibling ROM
        sibling[0x1200:0x1210] = b"\x5A" * 16
        sibling[0x3100:0x3110] = _pack_u16([500, 1000, 1500, 2000, 2500, 3000, 3500, 4000])
        sibling_bytes = bytes(sibling)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            sibling_path = root / "sibling.bin"
            alias_path = root / "alias.json"
            rom_path.write_bytes(decoded)
            sibling_path.write_bytes(sibling_bytes)
            alias_path.write_text(json.dumps({
                "schema": "sh705x-address-alias-map-v1",
                "alias_id": "synthetic-alias",
                "target_rom_sha256": decoded_sha,
                "aliases": [{
                    "id": "alias-1",
                    "source_space": "RAM_EA",
                    "source_start": "0xFFFF8000",
                    "source_end_exclusive": "0xFFFF8010",
                    "backing_space": "ROM_EA",
                    "backing_start": "0x01200",
                    "length": "0x10",
                    "rom_ea_to_file_offset_delta": "0x0",
                }],
            }), encoding="utf-8")

            def _load(path):
                return decoded if Path(path).name == "target.bin" else sibling_bytes

            def _empty_scan_export(_path, _rom, helpers, calls, cfg_coverage=None):
                return {
                    "schema": "sh7058-cross-rom-scan-v1",
                    "input": {"decoded_rom_sha256": decoded_sha},
                    "tool": {"name": "synthetic", "source_sha256": "a" * 64},
                    "layout": {"inference_method": "synthetic"},
                    "summary": {"helper_count": len(helpers), "call_count": len(calls), "resolved_call_count": 0, "unresolved_call_count": 0, "unique_resolved_table_bases": 0},
                    "helpers": [],
                    "calls": list(calls),
                    "tables": [],
                }

            baseline_dir = root / "helper-baseline"
            pattern_dir = root / "pattern-first"
            hybrid_dir = root / "hybrid"

            # 1) Helper-first baseline
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", side_effect=_load),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={0x20000: object()}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", side_effect=_empty_scan_export),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=self._mock_catalogue(decoded_sha, [])),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main(["--rom", str(rom_path), "--out-dir", str(baseline_dir), "--root", str(root)])
            self.assertEqual(rc, 0, output.getvalue())

            # 2) Pattern-first: helpers MUST NOT be called, alias map preserved, compare-rom emits vector correspondence, diff emitted
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", side_effect=_load),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", side_effect=AssertionError("discover_helpers must not run in pattern-first")),
                mock.patch.object(cli, "extract_calls", side_effect=AssertionError("extract_calls must not run in pattern-first")),
                mock.patch.object(cli, "build_scan_export", side_effect=_empty_scan_export),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=self._mock_catalogue(decoded_sha, [])),
                mock.patch.object(cli, "extract_implicit_grids", side_effect=AssertionError("extract_implicit_grids must not run in pattern-first")),
                mock.patch.object(cli, "profile_rom_tables_and_readers", return_value={"tables": [], "scalars": [], "rom_sha256": decoded_sha}),
                mock.patch.object(cli, "compare_rom_profiles", return_value={"pairwise_comparisons": [], "semantic_equivalence_asserted": False, "is_target_proof": False}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path),
                    "--out-dir", str(pattern_dir),
                    "--root", str(root),
                    "--scan-strategy", "pattern-first",
                    "--address-map", str(alias_path),
                    "--compare-rom", str(sibling_path),
                    "--compare-run-dir", str(baseline_dir),
                ])
            self.assertEqual(rc, 0, output.getvalue())
            pat_doc = json.loads((pattern_dir / "pattern_axis_discovery.json").read_text(encoding="utf-8"))
            self.assertEqual(pat_doc["scan_strategy"], "pattern-first")
            self.assertTrue(pat_doc["alias_map_provenance"]["available"])
            pat_hits = {(v["address"], v["element_type"], v["count"]) for v in pat_doc["vectors"]}
            self.assertIn((0x1200, "uint16", 8), pat_hits)
            self.assertIn((0x1400, "uint16", 16), pat_hits)
            self.assertTrue((pattern_dir / "cross_rom_vector_correspondence.json").is_file())
            corr_doc = json.loads((pattern_dir / "cross_rom_vector_correspondence.json").read_text(encoding="utf-8"))
            self.assertGreater(corr_doc["comparisons"][0]["summary"]["counts_by_class"]["EXACT_RAW_TYPED"], 0)
            diff_doc = json.loads((pattern_dir / "scan_diff.json").read_text(encoding="utf-8"))
            self.assertTrue(diff_doc["pattern_axis_discovery_comparison"]["after_enabled"])
            self.assertFalse(diff_doc["pattern_axis_discovery_comparison"]["before_enabled"])
            self.assertEqual(diff_doc["scanner_configuration"]["after"]["scan_strategy"], "pattern-first")
            self.assertTrue((pattern_dir / "table_binding_decisions.json").is_file())
            self.assertIn("table_binding_decisions_summary", pat_doc)
            decisions_doc = json.loads((pattern_dir / "table_binding_decisions.json").read_text(encoding="utf-8"))
            self.assertEqual(decisions_doc["schema"], "sh705x-table-binding-decisions-v1")
            self.assertFalse(decisions_doc["evidence_policy"]["is_target_proof"])

            # 3) Hybrid combines both helper + pattern and records provider overlap
            helper_axes = [{
                "axis_id": "axis:0x01200:uint16:8",
                "address": 0x1200,
                "axis_type": "uint16",
                "count": 8,
                "sha256": hashlib.sha256(decoded[0x1200:0x1210]).hexdigest(),
            }]
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", side_effect=_load),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={0x20000: object()}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", side_effect=_empty_scan_export),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=self._mock_catalogue(decoded_sha, helper_axes)),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path),
                    "--out-dir", str(hybrid_dir),
                    "--root", str(root),
                    "--scan-strategy", "hybrid",
                ])
            self.assertEqual(rc, 0, output.getvalue())
            hyb_pat = json.loads((hybrid_dir / "pattern_axis_discovery.json").read_text(encoding="utf-8"))
            self.assertEqual(hyb_pat["provider_comparison"]["exact_tuple_overlap_count"], 1)
            self.assertGreaterEqual(hyb_pat["associations"]["summary"]["edge_count"], 1)


if __name__ == "__main__":
    unittest.main()
