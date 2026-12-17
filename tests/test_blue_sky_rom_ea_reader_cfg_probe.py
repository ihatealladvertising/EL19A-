import hashlib, unittest
from tools.blue_sky_rom_ea_reader_cfg_probe import build_report
class RomEaReaderCfgProbeTests(unittest.TestCase):
    def test_requires_rom_ea_candidate_domain(self):
        rom=bytes(0x1000); h=hashlib.sha256(rom).hexdigest()
        with self.assertRaises(ValueError): build_report(rom,{"target":{"decoded_rom_sha256":h},"reader_candidate":{"address_space":"file_offset"}})
    def test_rejects_wrong_target_identity(self):
        rom=bytes(0x1000)
        with self.assertRaises(ValueError): build_report(rom,{"target":{"decoded_rom_sha256":"0"*64},"reader_candidate":{"address_space":"rom_ea_candidate"}})
if __name__=="__main__": unittest.main()
