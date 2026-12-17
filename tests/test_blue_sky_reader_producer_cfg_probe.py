import hashlib
import unittest

from tools.blue_sky_reader_producer_cfg_probe import build_producer_cfg_report


class ProducerCfgProbeTests(unittest.TestCase):
    def test_rejects_out_of_image_entry(self):
        with self.assertRaises(ValueError):
            build_producer_cfg_report(bytes(64), entry_pc=0x100)

    def test_report_is_explicitly_non_promoting(self):
        # Entry is inside a tiny synthetic image; an unsupported first branch
        # remains an explicit boundary rather than becoming guessed behavior.
        rom = bytes([0xFF]) * 0x200
        report = build_producer_cfg_report(rom, entry_pc=0x100, max_blocks=4)
        self.assertEqual(report["target_rom_sha256"], hashlib.sha256(rom).hexdigest())
        self.assertFalse(report["input_contract"]["known_positive_anchor_input"])
        self.assertEqual(report["summary"]["candidate_count_added"], 0)
        self.assertEqual(report["summary"]["xml_declarations_added"], 0)
        self.assertFalse(report["interpretation_limits"]["producer_return_r0_value_proven"])


if __name__ == "__main__":
    unittest.main()
