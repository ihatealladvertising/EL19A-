"""Cross-architecture exploratory donor-boundary and cohort membership regressions."""
import unittest
from pathlib import Path
from tools.run_exploratory_rom_cohort import (
    EXCLUDED_NON_MR_COHORT,
    NISSAN,
    merge_m4r_axes,
    tag_m4r,
)
from tools.sh705x_rom_loader import read_container_bytes


class CohortTests(unittest.TestCase):
    def test_m4r_is_never_target_proof(self):
        r = tag_m4r({"source_id": "m4r_ems3110_extra"})
        self.assertEqual(r["evidence_class"], "cross_arch_donor")
        self.assertEqual(r["processor_profile"], "EMS3110")
        self.assertFalse(r["sh705x_compatible"])
        self.assertFalse(r["is_target_proof"])
        self.assertFalse(r["quarantined_m4r"])
        self.assertFalse(r["architecture_transfer_allowed"])
        self.assertTrue(r["semantic_hypotheses_usable"])
        self.assertFalse(r["semantic_equivalence_asserted"])

    def test_axis_name_and_conversion_conflicts_survive(self):
        kb = {"axis_vectors": {}}
        def t(name, unit, expr):
            return {"axes": [{"axis_sha256": "abc123", "storagetype": "uint16", "count": 3,
                "raw_values": [1, 2, 3], "name": name, "scaling": {"units": unit, "expression": expr}}]}
        merge_m4r_axes(kb, [t("Engine speed", "RPM", "x*50")], "m4r_a")
        merge_m4r_axes(kb, [t("Coolant temperature", "degC", "x-50")], "m4r_b")
        v = kb["axis_vectors"]["abc123:uint16:3"]
        self.assertTrue(v["conflict"])
        self.assertEqual(v["name_variants"], ["Coolant temperature", "Engine speed"])
        self.assertEqual(len(v["scaling_variants"]), 2)
        self.assertEqual(v["sources"], ["m4r_a", "m4r_b"])
        self.assertFalse(v["is_target_proof"])
        self.assertFalse(v["sh705x_compatible"])

    def test_mr18_mr20_cohort_excludes_hr12de_3hn8a_and_em43a(self):
        labels = {lbl for _, lbl, _ in NISSAN}
        paths = " ".join(p for _, _, p in NISSAN)
        self.assertEqual(len(NISSAN), 9)
        self.assertNotIn("23710_3HN8A", labels)
        self.assertNotIn("3HN8A", paths)
        self.assertNotIn("EM43A", paths)
        excluded_labels = {row["label"] for row in EXCLUDED_NON_MR_COHORT}
        self.assertEqual(excluded_labels, {"23710_3HN8A", "EM43A"})
        root = Path(__file__).resolve().parents[1]
        for _, _, rel in NISSAN:
            raw, _ = read_container_bytes(str((root / rel).resolve()))
            self.assertGreater(len(raw), 0)


if __name__ == "__main__":
    unittest.main()
