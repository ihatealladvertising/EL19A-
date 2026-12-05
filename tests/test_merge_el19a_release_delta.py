import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tools.merge_el19a_release_delta import (
    ADDITIONS,
    HOLDS,
    git_blob_sha1,
    merge,
    V16_PATH,
    V17_PATH,
    VALIDATION_JSON,
)


class MergeEL19AReleaseDeltaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.result = merge()

    def test_exact_addition_count(self):
        self.assertEqual(len(ADDITIONS), 102)
        self.assertEqual(len(set(a.lower() for a in ADDITIONS)), 102)

    def test_v17_top_level_count(self):
        self.assertEqual(self.result["v17_top_level_count"], 375)

    def test_v17_unique_addresses(self):
        self.assertEqual(self.result["v17_unique_storage_address_count"], 375)

    def test_v16_objects_unchanged(self):
        self.assertTrue(self.result["v16_objects_unchanged"])

    def test_holds_absent(self):
        self.assertEqual(self.result["holds_present"], [])

    def test_validation_json_exists(self):
        self.assertTrue(VALIDATION_JSON.exists())
        data = json.loads(VALIDATION_JSON.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "success")

    def test_v17_xml_well_formed(self):
        tree = ET.parse(V17_PATH)
        rom = tree.getroot().find("rom")
        self.assertEqual(tree.getroot().tag, "roms")
        self.assertEqual(len(rom.findall("table")), 375)

    def test_v16_git_blob_unchanged(self):
        self.assertEqual(self.result["v16_git_blob_sha1"], "4af3438b98de20148c5d3df326a815ab98d593ab")


if __name__ == "__main__":
    unittest.main()
