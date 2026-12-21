import unittest

from lib.romtool.axis_clusters import (
    AFFINE_NORMALIZED_CORRESPONDENCE,
    CONFLICTING_INTERPRETATION,
    EXACT_PAYLOAD_IDENTITY,
    SCHEMA_VERSION,
    SHAPE_ONLY_CORRESPONDENCE,
    UNAVAILABLE_OBSERVATION,
    build_axis_cluster_registry,
    build_unavailable_axis_cluster_registry,
)


def _vec(rom, address, sha, count=16, element_type="uint16", monotonicity="strictly_increasing"):
    return {
        "vector_id": f"{rom}:{address}",
        "target_rom_sha256": rom,
        "address": address,
        "address_hex": f"0x{address:05X}",
        "address_space": "file_offset",
        "payload_sha256": sha,
        "count": count,
        "element_type": element_type,
        "element_width_bytes": 2 if element_type == "uint16" else 4,
        "byte_order": "big_endian",
        "monotonicity": monotonicity,
        "input_path": f"{rom}.bin",
        "source_family": "pattern",
    }


def _pair(cls, a, b, transform=None):
    def source(vec):
        return {
            "vector_id": vec["vector_id"],
            "image_sha256": vec["target_rom_sha256"],
            "address_hex": vec["address_hex"],
            "payload_sha256": vec["payload_sha256"],
        }
    return {
        "correspondence_class": cls,
        "source_a": source(a),
        "source_b": source(b),
        "transform": transform or {},
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
    }


def _result(*pairs):
    return {"pairs": list(pairs)}


class AxisClusterRegistryTests(unittest.TestCase):
    def test_clusters_across_roms_counts_distinct_roms_and_preserves_conflicts(self):
        vectors_by_rom = {
            "rom_a": [
                {"payload_sha256": "aaaa1111bbbb2222", "count": 16, "element_type": "uint16", "monotonicity": "strictly_increasing"},
            ],
            "rom_b": [
                {"payload_sha256": "aaaa1111bbbb2222", "count": 16, "element_type": "uint16", "monotonicity": "strictly_increasing"},
                {"payload_sha256": "aaaa1111bbbb2222", "count": 16, "element_type": "uint16", "monotonicity": "strictly_increasing"},
            ],
            "rom_c": [
                {"payload_sha256": "aaaa1111bbbb2222", "count": 8, "element_type": "uint32", "monotonicity": "strictly_increasing"},
            ],
        }
        reg = build_axis_cluster_registry(vectors_by_rom)
        self.assertEqual(reg["schema_version"], SCHEMA_VERSION)
        self.assertEqual(reg["cluster_count"], 1)
        c = reg["clusters"][0]
        self.assertEqual(c["cluster_id"], "cluster:exact:aaaa1111bbbb")
        self.assertEqual(c["distinct_rom_count"], 3)
        self.assertEqual(c["member_count"], 4)
        self.assertIn("mixed_point_counts", c["conflicts"])
        self.assertIn("mixed_element_types", c["conflicts"])
        self.assertFalse(c["is_target_proof"])
        self.assertFalse(c["semantic_equivalence_asserted"])
        self.assertFalse(c["table_binding_established"])
        self.assertEqual(c["identity_class"], EXACT_PAYLOAD_IDENTITY)
        self.assertIn("conflicting_interpretation_reported", c["cluster_basis"])

    def test_membership_is_explicit_per_rom_and_representation_identity_is_distinguished(self):
        a = _vec("rom_a", 0x10000, "aaaa1111bbbb2222")
        b = _vec("rom_b", 0x20000, "aaaa1111bbbb2222")
        c = _vec("rom_c", 0x30000, "cccc3333dddd4444", element_type="int16")
        reg = build_axis_cluster_registry(
            {"rom_a": [a], "rom_b": [b], "rom_c": [c]},
            correspondence_results=[
                _result(_pair("EXACT_RAW_TYPED", a, b)),
                _result(_pair("EXACT_RAW_COMPATIBLE_ALTERNATE_DECL", b, c)),
            ],
            status="available",
            target_rom_sha256="rom_a",
            rom_labels={"rom_b": "EM43A.OsirisROM"},
        )
        self.assertEqual(reg["status"], "available")
        identities = {cluster["identity_class"] for cluster in reg["clusters"]}
        self.assertIn(EXACT_PAYLOAD_IDENTITY, identities)
        self.assertNotIn(CONFLICTING_INTERPRETATION, identities)

        exact = next(cluster for cluster in reg["clusters"] if cluster["identity_class"] == EXACT_PAYLOAD_IDENTITY)
        self.assertEqual(len(exact["members"]), 2)
        self.assertEqual({m["rom_sha256"] for m in exact["members"]}, {"rom_a", "rom_b"})
        self.assertIn("EM43A.OsirisROM", {m["rom_label"] for m in exact["members"]})
        self.assertTrue(all(m["width_bits"] == 16 for m in exact["members"]))
        self.assertTrue(all(m["source_family"] == "pattern" for m in exact["members"]))
        self.assertTrue(all(m["input_path"] for m in exact["members"]))

        compatible = next(
            cluster for cluster in reg["clusters"]
            if cluster["cluster_basis"].startswith("compatible_raw_representation")
        )
        self.assertEqual(len(compatible["members"]), 2)
        self.assertEqual({m["rom_sha256"] for m in compatible["members"]}, {"rom_b", "rom_c"})
        self.assertNotEqual(compatible["cluster_id"], exact["cluster_id"])

    def test_affine_shape_and_conflict_classes_are_not_promoted(self):
        a = _vec("rom_a", 0x10000, "aaaa1111bbbb2222")
        b = _vec("rom_b", 0x20000, "bbbb2222cccc3333")
        c = _vec("rom_c", 0x30000, "cccc3333dddd4444")
        d = _vec("rom_d", 0x40000, "dddd4444eeee5555", element_type="uint32")
        reg = build_axis_cluster_registry(
            {"rom_a": [a], "rom_b": [b], "rom_c": [c], "rom_d": [d]},
            correspondence_results=[
                _result(_pair("AFFINE_NORMALIZED_MATCH", a, b, {"alpha": 2.0, "beta": 1.0})),
                _result(_pair("NORMALIZED_SHAPE_OR_NONLINEAR_ONLY", a, b)),
                _result(_pair("NORMALIZED_SHAPE_OR_NONLINEAR_ONLY", b, c)),
                _result(_pair("EXACT_RAW_TYPED", c, d)),
            ],
        )
        identities = {cluster["identity_class"] for cluster in reg["clusters"]}
        self.assertIn(AFFINE_NORMALIZED_CORRESPONDENCE, identities)
        self.assertIn(SHAPE_ONLY_CORRESPONDENCE, identities)
        self.assertIn(CONFLICTING_INTERPRETATION, identities)
        for cluster in reg["clusters"]:
            self.assertFalse(cluster["is_target_proof"])
            self.assertFalse(cluster["semantic_equivalence_asserted"])
            self.assertFalse(cluster["table_binding_established"])
            self.assertTrue(cluster["members"])
            self.assertTrue({m["rom_sha256"] for m in cluster["members"]})

    def test_conflicting_cluster_members_keep_both_interpretations(self):
        a = _vec("rom_a", 0x10000, "aaaa1111bbbb2222", element_type="uint16")
        b = _vec("rom_b", 0x20000, "aaaa1111bbbb2222", element_type="uint32")
        reg = build_axis_cluster_registry(
            {"rom_a": [a], "rom_b": [b]},
            correspondence_results=[_result(_pair("EXACT_RAW_TYPED", a, b))],
        )
        cluster = next(c for c in reg["clusters"] if c["payload_sha256"] == "aaaa1111bbbb2222")
        self.assertEqual(cluster["identity_class"], EXACT_PAYLOAD_IDENTITY)
        self.assertIn("conflicting_interpretation_reported", cluster["cluster_basis"])
        self.assertIn("mixed_element_types", cluster["conflicts"])
        self.assertIn("mixed_widths", cluster["conflicts"])
        self.assertEqual({m["element_type"] for m in cluster["members"]}, {"uint16", "uint32"})
        self.assertEqual({m["width_bits"] for m in cluster["members"]}, {16, 32})

    def test_unavailable_comparison_emits_explicit_empty_registry(self):
        reg = build_unavailable_axis_cluster_registry(
            status="not_requested",
            reason="No explicit --compare-rom inputs supplied",
            target_rom_sha256="rom_a",
        )
        self.assertEqual(reg["schema_version"], SCHEMA_VERSION)
        self.assertEqual(reg["status"], "not_requested")
        self.assertEqual(reg["cluster_count"], 0)
        self.assertEqual(reg["clusters"], [])
        self.assertEqual(reg["unavailable_observations"], [])
        self.assertEqual(reg["target_rom_sha256"], "rom_a")
        self.assertFalse(reg["is_target_proof"])
        self.assertFalse(reg["semantic_equivalence_asserted"])
        self.assertFalse(reg["table_binding_established"])

    def test_unavailable_observation_is_recorded_without_cluster_promotion(self):
        a = _vec("rom_a", 0x10000, "aaaa1111bbbb2222")
        b = _vec("rom_b", 0x20000, "")
        reg = build_axis_cluster_registry(
            {"rom_a": [a], "rom_b": [b]},
            correspondence_results=[
                _result(_pair("NO_MATCH_OR_UNAVAILABLE", a, b, {"reason": "raw_vector_unavailable"})),
            ],
        )
        self.assertEqual(len(reg["unavailable_observations"]), 1)
        obs = reg["unavailable_observations"][0]
        self.assertEqual(obs["correspondence_class"], "NO_MATCH_OR_UNAVAILABLE")
        self.assertFalse(obs["is_target_proof"])
        for cluster in reg["clusters"]:
            self.assertNotEqual(cluster["identity_class"], UNAVAILABLE_OBSERVATION)

    def test_registry_ids_are_deterministic_across_runs(self):
        a = _vec("rom_a", 0x10000, "aaaa1111bbbb2222")
        b = _vec("rom_b", 0x20000, "bbbb2222cccc3333")
        kwargs = {
            "vectors_by_rom": {"rom_a": [a], "rom_b": [b]},
            "correspondence_results": [_result(_pair("NORMALIZED_SHAPE_OR_NONLINEAR_ONLY", a, b))],
            "status": "available",
        }
        first = build_axis_cluster_registry(**kwargs)
        second = build_axis_cluster_registry(**kwargs)
        self.assertEqual(
            [cluster["cluster_id"] for cluster in first["clusters"]],
            [cluster["cluster_id"] for cluster in second["clusters"]],
        )


if __name__ == "__main__":
    unittest.main()
