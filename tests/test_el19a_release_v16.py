import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tools.validate_el19a_release import (
    BASELINE_GIT_BLOB_SHA1,
    EXPECTED_XMLID,
    validate_release_pair,
)


class EL19AReleaseV16Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.baseline = cls.root / "CALIBRATIONS/EL19A_release1_conservative_v15.xml"
        cls.candidate = cls.root / "CALIBRATIONS/EL19A_release1_conservative_v16.xml"

    def test_committed_v16_is_well_formed_and_table_identical_to_v15(self):
        result = validate_release_pair(self.baseline, self.candidate)
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["baseline_git_blob_sha1"], BASELINE_GIT_BLOB_SHA1)
        self.assertEqual(result["candidate_xmlid"], EXPECTED_XMLID)
        self.assertEqual(result["top_level_table_count"], 273)
        self.assertEqual(result["all_table_element_count"], 585)
        self.assertEqual(result["unique_storage_address_count"], 273)
        self.assertEqual(result["table_type_counts"], {"3D": 61, "2D": 190, "1D": 22})
        self.assertTrue(result["table_structures_identical_to_baseline"])

    def test_wrong_xmlid_is_rejected(self):
        payload = self.candidate.read_text(encoding="utf-8")
        payload = payload.replace(
            "<xmlid>EL19A_Release1_Conservative_v16</xmlid>",
            "<xmlid>EL19A_Release1_Conservative_v15</xmlid>",
        )
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / "wrong-xmlid.xml"
            candidate.write_text(payload, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "XMLID mismatch"):
                validate_release_pair(self.baseline, candidate)

    def test_changed_table_geometry_is_rejected(self):
        tree = ET.parse(self.candidate)
        rom = tree.getroot().find("rom")
        target = next(t for t in rom.findall("table") if t.get("storageaddress") == "0x0AB72")
        target.set("sizex", "5")
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / "changed-geometry.xml"
            tree.write(candidate, encoding="utf-8", xml_declaration=True)
            with self.assertRaisesRegex(ValueError, "table structure changed at 0x0AB72"):
                validate_release_pair(self.baseline, candidate)


if __name__ == "__main__":
    unittest.main()
