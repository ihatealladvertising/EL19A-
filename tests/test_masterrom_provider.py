import json
import tempfile
import unittest
from pathlib import Path

from lib.romtool.evidence.masterrom_provider import MasterRomApplicationContextProvider
from lib.romtool.evidence.provider import EVIDENCE_CLASS_CATALOGUE, UNAVAILABLE


class MasterRomProviderTests(unittest.TestCase):
    def _write_inputs(self, root):
        family = root / "family.json"
        vehicle = root / "vehicle.tsv"
        ecu = root / "ecu.tsv"
        family.write_text(json.dumps({
            "images": [], "master_rom_codes": [], "master_rom_groups": [],
        }), encoding="utf-8")
        vehicle.write_text(
            "SourceLine\tModel\tMake\tVehicleYear\tEngineCode\tTransmission\tMasterROM_ID\n",
            encoding="utf-8",
        )
        ecu.write_text("SourceLine\tModel\tYearText\tEngineText\tECUID\tFID\n", encoding="utf-8")
        return family, vehicle, ecu

    def test_provider_fetches_context_as_catalogue_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self._write_inputs(Path(directory))
            result = MasterRomApplicationContextProvider(*paths).fetch()
            self.assertTrue(result.is_available())
            self.assertEqual(result.evidence_class, EVIDENCE_CLASS_CATALOGUE)
            self.assertEqual(result.payload["summary"]["image_count"], 0)
            self.assertEqual(len(result.source_hashes), 3)

    def test_missing_input_is_unavailable_not_empty_success(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self._write_inputs(Path(directory))
            paths[1].unlink()
            result = MasterRomApplicationContextProvider(*paths).fetch()
            self.assertEqual(result.availability_state, UNAVAILABLE)
            self.assertIn("missing source files", result.reason)

    def test_hash_mismatch_is_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self._write_inputs(Path(directory))
            result = MasterRomApplicationContextProvider(
                *paths, expected_hashes={"family_index": "0" * 64}
            ).fetch()
            self.assertEqual(result.availability_state, UNAVAILABLE)
            self.assertIn("hash mismatch", result.reason)


if __name__ == "__main__":
    unittest.main()
