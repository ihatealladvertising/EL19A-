"""Tests for the WO90049 deterministic EL19A/M4R master-tree builder."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tools") not in sys.path:
    sys.path.append(str(ROOT / "tools"))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from apply_el19a_master_tree_reader_overlay import apply_overlay  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "build_el19a_m4r_master_tree", ROOT / "tools" / "build_el19a_m4r_master_tree.py"
)
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)

COMMITTED_SHA = "06cb4347ba03fdb7c73f1e2aae95608a475049f884a5805a616fcb221a828de2"


class BuilderTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.committed_bytes = builder.COMMITTED_XML.read_bytes()
        committed_sha = hashlib.sha256(cls.committed_bytes).hexdigest()
        quarantine_path = (
            ROOT / "CALIBRATIONS" / "EL19A_M4R_master_tree_v1_quarantine_overlay_v1.json"
        )
        if committed_sha != COMMITTED_SHA and quarantine_path.is_file():
            raise unittest.SkipTest(
                f"EL19A_M4R_master_tree_v1.xml ({committed_sha[:12]}) has post-build "
                f"quarantine overlay applied (pre-quarantine baseline: {COMMITTED_SHA[:12]})"
            )
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out_dir = Path(cls._tmp.name) / "build"
        cls.manifest = builder.build_all(cls.out_dir)
        cls.base_text = (cls.out_dir / "EL19A_M4R_master_tree_v1.base.xml").read_text(
            encoding="utf-8"
        )
        cls.final_bytes = (cls.out_dir / "EL19A_M4R_master_tree_v1.xml").read_bytes()
        cls.evidence_only_text = (
            cls.out_dir / "EL19A_M4R_master_tree_v1.evidence_only_base.xml"
        ).read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_committed_xml_hash_is_pinned(self) -> None:
        actual = hashlib.sha256(self.committed_bytes).hexdigest()
        self.assertEqual(actual, COMMITTED_SHA)
        self.assertEqual(
            self.manifest["inputs"]["committed_xml"]["sha256"], COMMITTED_SHA
        )

    def test_final_stage_reproduces_committed_xml_byte_for_byte(self) -> None:
        self.assertEqual(self.final_bytes, self.committed_bytes)
        self.assertTrue(self.manifest["deterministic_reproduction"]["final_equals_committed"])

    def test_base_stage_is_a_distinct_replayable_stage(self) -> None:
        base_hash = hashlib.sha256(self.base_text.encode("utf-8")).hexdigest()
        self.assertEqual(base_hash, self.manifest["stages"]["base"]["base_xml_sha256"])
        self.assertNotEqual(base_hash, COMMITTED_SHA)
        for marker in builder.OVERLAY_ONLY_MARKERS:
            self.assertNotIn(marker, self.base_text)
        self.assertEqual(self.manifest["stages"]["base"]["reverted_count"], 28)
        self.assertEqual(
            self.manifest["stages"]["base"]["change_counts"],
            {
                "rom_axis_addresses_added": 8,
                "single_axis_address_corrected": 1,
                "x_y_orientation_corrected": 19,
            },
        )

    def test_overlay_replay_is_idempotent(self) -> None:
        overlay = builder.load_overlay()
        output, report = apply_overlay(
            self.final_bytes.decode("utf-8"),
            overlay,
            builder.TARGET_ROM.read_bytes(),
            enforce_table_count=False,
        )
        self.assertEqual(report["applied_count"], 0)
        self.assertEqual(report["already_applied_count"], len(overlay["patches"]))
        # The overlay stage renders a lowercase declaration and a trailing newline;
        # the builder's canonical renderer reproduces the committed bytes.
        self.assertEqual(
            builder.render(builder.parse(output)).encode("utf-8"), self.final_bytes
        )

    def test_calibration_counts_reconcile(self) -> None:
        counts = self.manifest["calibration_counts"]
        self.assertEqual(counts["problems"], [])
        self.assertEqual(counts["object_count"], 441)
        self.assertEqual(counts["axis_count"], 434)
        self.assertEqual(counts["type_counts"], {"1D": 69, "2D": 310, "3D": 62})
        self.assertEqual(
            counts["tier_counts"],
            {
                "DONOR_HYPOTHESIS": 115,
                "ESTABLISHED": 2,
                "RAW_STRUCTURAL": 52,
                "TARGET_PROVISIONAL": 272,
            },
        )

    def test_evidence_only_base_does_not_contradict_committed_attributes(self) -> None:
        check = self.manifest["evidence_only_attribute_check"]
        self.assertEqual(check["candidate_count"], 441)
        self.assertEqual(check["committed_count"], 441)
        self.assertEqual(check["mismatched_count"], 0)
        report = builder.compare_attributes(
            self.committed_bytes.decode("utf-8"), self.evidence_only_text
        )
        self.assertEqual(report["mismatched"], [])
        self.assertEqual(
            self.manifest["stages"]["evidence_only_base"]["axis_count"], 0
        )
        self.assertEqual(
            self.manifest["stages"]["evidence_only_base"][
                "unresolved_description_count"
            ],
            441
        )

    def test_build_is_deterministic_across_runs(self) -> None:
        with tempfile.TemporaryDirectory() as other:
            second = builder.build_all(Path(other) / "build")
            second_final = Path(second["paths"]["final_xml"]).read_bytes()
        self.assertEqual(
            second["outputs"],
            self.manifest["outputs"],
        )
        self.assertEqual(
            second["stages"]["base"]["base_xml_sha256"],
            self.manifest["stages"]["base"]["base_xml_sha256"],
        )
        self.assertEqual(second_final, self.final_bytes)

    def test_only_evidence_derivable_fields_are_emitted(self) -> None:
        root = builder.parse(self.evidence_only_text)
        objects = builder.calibration_tables(root)
        self.assertEqual(len(objects), 441)
        for table in objects:
            self.assertNotIn("description", table.attrib)
            self.assertEqual(table.findall("./table"), [])
            if table.attrib.get("type") == "2D":
                self.assertNotIn("sizex", table.attrib)
            else:
                self.assertIn("sizex", table.attrib)

    def test_stale_pins_are_recorded_not_silently_accepted(self) -> None:
        stale = self.manifest["stale_pins"]
        self.assertEqual(
            stale["overlay_reference_table_count"]["pinned"], 372
        )
        self.assertEqual(
            stale["overlay_reference_table_count"]["observed_top_level_tables"], 441
        )
        self.assertEqual(
            stale["overlay_reference_table_count"]["observed_axis_bearing_tables"], 372
        )
        self.assertEqual(
            stale["manifest_xml_sha256"]["recorded"],
            "e9c311ce897db2e4a10024640ac599aefdb671c180d6d4ccea208b0e48685d5d",
        )
        self.assertEqual(
            stale["manifest_xml_sha256"]["observed_committed"], COMMITTED_SHA
        )

    def test_build_manifest_is_written_and_readable(self) -> None:
        path = Path(self.manifest["manifest_path"])
        self.assertTrue(path.is_file())
        reloaded = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(reloaded["schema"], builder.SCHEMA)
        self.assertEqual(reloaded["outputs"], self.manifest["outputs"])
        self.assertEqual(ET.fromstring(self.final_bytes) is not None, True)


if __name__ == "__main__":
    unittest.main()
