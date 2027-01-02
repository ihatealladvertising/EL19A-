"""Offline tests for the EL19A flash foundation modules.

Run from the worktree root:
    python -m unittest tests.test_el19a_flash_modules -v
"""

import tempfile
import unittest
from pathlib import Path

from tools.el19a_flash import ncs_codec, reader_adapter, rom_image, transfer_block, workflow

ROOT = Path(__file__).resolve().parents[1]
F501 = ROOT / "VERSA f501.bin"

# RomRaider NcsCoDec.main vector (NcsCoDec.java, test data with scode 0xC2C0823F).
JAVA_TEXT = ("FFFF22E4000115F8000116A000011724000117C80002B9C4E00180F884F820088B1B62F0E7EC"
             "9625D91426209623656062637205645C60430274901D7501655C029C760560530624D20D42"
             "0B75019013D60C029C9011A0040624E4AC644CB18BE5127F204F266EF66DF66CF66BF66AF6"
             "000B69F697B481050848035EFFFF22E4")
JAVA_ENCODED = ("118283C9B4953B9B63A23EE3EE224177089344AB4C466E96F606B2997EDEE9129E7B3774989"
                "05B95D0C75576E88B5EBCBB0065BB03DFCB5279839C252FADBD8A8C1119449FBD8C25107BC"
                "5FB5961EB1E7FA50CC2A0BF7DC5B2414339FD0B213B321AAC721891B7AB6F0A837B0D088F7"
                "B185ADF86263BC56DBAB2D6D0118283C9")
JAVA_SCODE = 0xC2C0823F


class NcsCodecTests(unittest.TestCase):
    def test_romraider_encode_vector(self):
        data = bytes.fromhex(JAVA_TEXT)
        out = ncs_codec.nis_encode(data, JAVA_SCODE)
        self.assertEqual(out.hex().upper(), JAVA_ENCODED)

    def test_romraider_crc_vector(self):
        enc = bytes.fromhex(JAVA_ENCODED)
        crc = ncs_codec.calc_crc(enc)
        self.assertEqual(crc, 0xD10D)
        self.assertEqual((~crc) & 0xFFFF, 0x2EF2)
        full = ncs_codec.with_crc_footer(enc)
        self.assertEqual(ncs_codec.calc_crc(full), 0xF0B8)
        self.assertEqual(full[-2:], bytes.fromhex("F22E"))

    def test_decode_roundtrip(self):
        data = bytes.fromhex(JAVA_TEXT)
        enc = ncs_codec.nis_encode(data, JAVA_SCODE)
        self.assertEqual(ncs_codec.nis_decode(enc, JAVA_SCODE), data)

    def test_word_order_big_endian(self):
        # Distinct bytes prove big-endian word grouping and independent words.
        data = bytes.fromhex("0102030405060708")
        code = 0x11223344
        out = ncs_codec.nis_encode(data, code)
        w0 = ncs_codec.encode_word(0x01020304, code)
        w1 = ncs_codec.encode_word(0x05060708, code)
        self.assertEqual(out, w0.to_bytes(4, "big") + w1.to_bytes(4, "big"))
        # Swapping word order changes the output.
        self.assertNotEqual(out, ncs_codec.nis_encode(data[4:] + data[:4], code))

    def test_alignment_and_explicit_scode(self):
        with self.assertRaises(ValueError):
            ncs_codec.nis_encode(b"\x01\x02\x03", 0)
        with self.assertRaises(ValueError):
            ncs_codec.nis_decode(b"\x01\x02\x03\x04\x05", 0)
        with self.assertRaises(TypeError):
            ncs_codec.nis_encode(b"\x01\x02\x03\x04", None)
        with self.assertRaises(TypeError):
            ncs_codec.encode_word(0, True)

    def test_boundary_words_and_keys(self):
        for word in (0x00000000, 0xFFFFFFFF, 0x0000FFFF, 0xFFFF0000):
            for code in (0x00000000, 0xFFFFFFFF, 0xC6E19CF0, 0x124DCA1B):
                enc = ncs_codec.encode_word(word, code)
                self.assertEqual(ncs_codec.decode_word(enc, code), word)
        for code in (0, 0xFFFFFFFF, 0x01234567):
            block = bytes(range(256))
            self.assertEqual(ncs_codec.nis_decode(ncs_codec.nis_encode(block, code), code), block)

    def test_crc_boundaries(self):
        self.assertEqual(ncs_codec.calc_crc(b""), 0xFFFF)
        self.assertEqual(ncs_codec.calc_crc(b"\x00"), 0x0F87)


class TransferBlockTests(unittest.TestCase):
    def test_reference_block_layout(self):
        block = bytes(range(128))
        frame = transfer_block.build_transfer_block(0x00008200, block, 0x124DCA1B)
        self.assertEqual(len(frame), 136)
        self.assertEqual(frame[0], 0x34)
        self.assertEqual(frame[1:5], (0x00008200).to_bytes(4, "big"))
        self.assertEqual(frame[5], 0x80)
        self.assertEqual(frame[6:134], ncs_codec.nis_encode(block, 0x124DCA1B))
        self.assertEqual(ncs_codec.calc_crc(frame), 0xF0B8)

    def test_address_encoding_high_byte(self):
        frame = transfer_block.build_transfer_block(0x12345678, b"\x00" * 128, 1)
        self.assertEqual(frame[1:5], bytes.fromhex("12345678"))

    def test_partial_block_rejected(self):
        with self.assertRaises(transfer_block.TransferFormatError):
            transfer_block.build_transfer_block(0x8200, b"\x00" * 127, 1)
        with self.assertRaises(transfer_block.TransferFormatError):
            transfer_block.build_transfer_sequence(b"\x00" * 0x8200 + b"\x01" * 128 + b"\x02" * 4)

    def test_sequence_progression_and_scode(self):
        image = bytearray(0x10000 + 0x100)  # 0x10100 is a multiple of 0x80
        image[0x5FE0:0x5FE4] = (0x124DCA1B).to_bytes(4, "big")
        seq = transfer_block.build_transfer_sequence(bytes(image))
        self.assertEqual(seq[0][0], 0x8200)
        self.assertEqual([a for a, _ in seq], list(range(0x8200, len(image), 0x80)))
        self.assertEqual(seq[-1][0], 0x10080)
        self.assertEqual(transfer_block.scode_from_image(bytes(image)), 0x124DCA1B)
        # First block is plaintext[0x8200:0x8280] encoded with that SCode.
        self.assertEqual(seq[0][1][6:134], ncs_codec.nis_encode(
            bytes(image[0x8200:0x8280]), 0x124DCA1B))

    def test_finalize_block_matches_romraider_comment(self):
        frame = transfer_block.build_finalize_block()
        self.assertEqual(len(frame), 56)
        self.assertEqual(frame[:6], bytes.fromhex("348300000030"))
        self.assertEqual(frame[6:54], b"\xFF" * 48)
        self.assertEqual(frame[-2:], bytes.fromhex("B9BC"))  # Java comment: !~CRC = B9BC
        self.assertEqual(ncs_codec.calc_crc(frame), 0xF0B8)


class RomImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stock = F501.read_bytes()

    def test_stock_identity_and_integrity(self):
        rep = rom_image.validate_image(self.stock)
        self.assertTrue(rep["size_1mib_ok"])
        self.assertTrue(rep["complete"])
        self.assertTrue(rep["target_match"])
        self.assertEqual(rep["identity"]["fid"], "8CMCKRN5")
        self.assertEqual(rep["identity"]["part_number"], "1EL19A00000")
        self.assertEqual(rep["identity"]["chip_marker"], "SH705822N")
        self.assertTrue(rep["checksums"]["cal16"]["ok"])
        self.assertTrue(rep["checksums"]["main16"]["ok"])
        self.assertTrue(rep["checksums"]["el19a_xor_add"]["xor_ok"])
        self.assertTrue(rep["checksums"]["el19a_xor_add"]["add_ok"])
        self.assertTrue(rep["integrity_ok"])

    def test_tuned_image_hash_does_not_reject_identity(self):
        tuned = bytearray(self.stock)
        tuned[0x9000:0x9004] = b"\xDE\xAD\xBE\xEF"
        rep = rom_image.validate_image(bytes(tuned))
        # Whole-file hash changes, but identity still matches.
        self.assertNotEqual(rep["hashes"]["sha256"],
                            rom_image.validate_image(self.stock)["hashes"]["sha256"])
        self.assertTrue(rep["target_match"])
        self.assertEqual(rep["size"], rom_image.F501_SIZE)
        # Checksum fields were not updated, so integrity is reported separately.
        self.assertFalse(rep["checksums_ok"])
        self.assertFalse(rep["integrity_ok"])

    def test_compare_and_readback(self):
        same = rom_image.compare_images(self.stock, self.stock)
        self.assertTrue(same["identical"])
        self.assertEqual(same["changed_byte_count"], 0)

        cand = bytearray(self.stock)
        cand[0x100:0x104] = b"\x01\x02\x03\x04"
        cand[0x20000:0x20002] = b"\xAA\xBB"
        cmp_rep = rom_image.compare_images(self.stock, bytes(cand))
        self.assertFalse(cmp_rep["identical"])
        self.assertEqual(cmp_rep["changed_byte_count"], 6)
        self.assertEqual([(r["start"], r["end"]) for r in cmp_rep["changed_ranges"]],
                         [("0x000100", "0x000103"), ("0x020000", "0x020001")])

        rb = rom_image.verify_readback(bytes(cand), bytes(cand))
        self.assertTrue(rb["verified"])
        rb_bad = rom_image.verify_readback(bytes(cand), bytes(self.stock))
        self.assertFalse(rb_bad["verified"])
        self.assertEqual(rb_bad["changed_byte_count"], 6)

    def test_incomplete_images(self):
        short = self.stock[:0x10000]
        rep = rom_image.validate_image(short)
        self.assertFalse(rep["complete"])
        self.assertFalse(rep["integrity_ok"])
        cmp_rep = rom_image.compare_images(self.stock, short)
        self.assertFalse(cmp_rep["same_size"])
        self.assertTrue(cmp_rep["incomplete"])
        rb = rom_image.verify_readback(self.stock, short)
        self.assertFalse(rb["verified"])
        self.assertIn("incomplete", rb["mismatch"])


class ScriptedTransport:
    """Returns scripted responses keyed by request prefix; records requests."""

    def __init__(self, responses, default=None):
        self.responses = list(responses)
        self.requests = []
        self.default = default

    def exchange(self, request, timeout_ms=1000):
        self.requests.append(bytes(request))
        if self.responses:
            return self.responses.pop(0)
        return self.default


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stock = F501.read_bytes()

    def _sim_workflow(self, transport):
        wf = workflow.Workflow(transport, simulation=True,
                               simulation_override_unverified=True)
        wf.validate_image(self.stock)
        wf.identify_target()
        return wf

    def test_f501_capability_table(self):
        caps = workflow.F501_CAPABILITIES
        expected = {
            "rom_read_0x23": workflow.ESTABLISHED,
            "iso_tp_diagnostic": workflow.ESTABLISHED,
            "session_10_fb": workflow.ESTABLISHED,
            "session_10_85": workflow.NOT_ESTABLISHED,
            "security_27_81_82": workflow.NOT_ESTABLISHED,
            "security_key_algorithm": workflow.UNKNOWN,
            "erase_31_81": workflow.NOT_ESTABLISHED,
            "transfer_34_82": workflow.NOT_ESTABLISHED,
            "ncs_scode": workflow.NOT_ESTABLISHED,
            "verify_31_82": workflow.NOT_ESTABLISHED,
            "finalize_34_83": workflow.NOT_ESTABLISHED,
            "ram_flash_kernel": workflow.UNRESOLVED,
        }
        for key, status in expected.items():
            self.assertEqual(caps[key]["status"], status, key)
        self.assertIn("0x165F0", workflow.SERVICE_TABLE_NOTE)
        self.assertIn("0x163A4", workflow.SERVICE_TABLE_NOTE)

    def test_unverified_stages_fail_closed_by_default(self):
        # Even with a transport that would answer positively, f501 unverified
        # stages must fail closed.
        class AlwaysOk:
            def exchange(self, request, timeout_ms=1000):
                return b"\x50\x85"
        wf = workflow.Workflow(AlwaysOk())
        self.assertIsNone(wf.last_completed_stage)
        with self.assertRaises(workflow.StageOrderError):
            wf.programming_session()
        wf = workflow.Workflow(AlwaysOk())
        wf.validate_image(self.stock)
        wf.identify_target()
        self.assertEqual(wf.last_completed_stage, workflow.Stage.TARGET_IDENTIFICATION)
        with self.assertRaises(workflow.StageNotAvailableError):
            wf.programming_session()
        self.assertTrue(wf.aborted)
        self.assertEqual(wf.failed_stage, workflow.Stage.PROGRAMMING_SESSION)
        self.assertEqual(wf.last_completed_stage, workflow.Stage.TARGET_IDENTIFICATION)

        # Each later unverified stage fails closed when reached in order.
        cases = [
            (workflow.Stage.PROGRAMMING_SESSION, workflow.Stage.SECURITY_AUTHORIZATION,
             lambda wf: wf.security_authorization(key=b"\x00" * 4)),
            (workflow.Stage.SECURITY_AUTHORIZATION, workflow.Stage.ERASE,
             lambda wf: wf.erase()),
            (workflow.Stage.ERASE, workflow.Stage.TRANSFER,
             lambda wf: wf.transfer()),
            (workflow.Stage.TRANSFER, workflow.Stage.ECU_VERIFICATION,
             lambda wf: wf.ecu_verification()),
            (workflow.Stage.ECU_VERIFICATION, workflow.Stage.FINALIZATION,
             lambda wf: wf.finalization()),
        ]
        for prev, stage, call in cases:
            wfx = workflow.Workflow(AlwaysOk())
            wfx.last_completed_stage = prev
            with self.assertRaises(workflow.StageNotAvailableError):
                call(wfx)
            self.assertTrue(wfx.aborted)
            self.assertEqual(wfx.failed_stage, stage)
            self.assertEqual(wfx.last_completed_stage, prev)

    def test_override_requires_simulation(self):
        with self.assertRaises(ValueError):
            workflow.Workflow(object(), simulation=False,
                              simulation_override_unverified=True)

    def test_plan_is_non_destructive(self):
        wf = workflow.Workflow()
        plan = wf.plan()
        self.assertEqual(len(plan), 9)
        avail = {row["name"]: row["available"] for row in plan}
        self.assertTrue(avail["image_validation"])
        self.assertTrue(avail["target_identification"])
        self.assertTrue(avail["readback_comparison"])
        for blocked in ("programming_session", "security_authorization", "erase",
                        "transfer", "ecu_verification", "finalization"):
            self.assertFalse(avail[blocked], blocked)
        self.assertIsNone(wf.last_completed_stage)

    def test_validation_and_identification_failures(self):
        wf = workflow.Workflow()
        with self.assertRaises(workflow.VerificationFailedError):
            wf.validate_image(self.stock[:0x100])
        self.assertTrue(wf.aborted)
        self.assertEqual(wf.failed_stage, workflow.Stage.IMAGE_VALIDATION)

        wrong = bytearray(self.stock)
        wrong[0x13A98:0x13AA0] = b"BADFID00"
        ident = rom_image.identify(bytes(wrong))
        self.assertFalse(ident["target_match"])
        self.assertFalse(ident["checks"]["fid_matches"])
        wf2 = workflow.Workflow()
        wf2.state["image"] = bytes(wrong)
        wf2.last_completed_stage = workflow.Stage.IMAGE_VALIDATION
        with self.assertRaises(workflow.VerificationFailedError):
            wf2.identify_target()
        self.assertTrue(wf2.aborted)

    def test_full_reference_simulation_reaches_stage_9(self):
        responses = [
            b"\x50\x85",
            b"\x67\x81\x11\x22\x33\x44",
            b"\x67\x82",
            b"\x71\x81\x00\x01",      # erase busy
            b"\x71\x81\x00\x02",      # erase ready
            *([b"\x74\x82\x00\x02"] * ((len(self.stock) - 0x8200) // 0x80)),
            b"\x71\x82\x00\x01",      # verify busy
            b"\x71\x82\x00\x02",      # verify done
            b"\x74\x83\x00\x02",      # finalize
        ]
        transport = ScriptedTransport(responses)
        wf = self._sim_workflow(transport)
        wf.programming_session()
        wf.security_authorization(key=b"\x11\x22\x33\x44")
        wf.erase()
        res = wf.transfer()
        self.assertEqual(res["blocks"], (len(self.stock) - 0x8200) // 0x80)
        self.assertEqual(res["last_address"], len(self.stock) - 0x80)
        wf.ecu_verification()
        wf.finalization()
        wf.readback_comparison(self.stock)
        self.assertFalse(wf.aborted)
        self.assertEqual(wf.last_completed_stage, workflow.Stage.READBACK_COMPARISON)
        self.assertEqual(len(wf.history), 9)
        # Check the first transfer frame is the reference 0x34 block for 0x8200.
        transfer_req = transport.requests[5]
        self.assertEqual(transfer_req[0], 0x34)
        self.assertEqual(transfer_req[1:5], (0x8200).to_bytes(4, "big"))
        self.assertEqual(len(transfer_req), 136)

    def test_negative_response_aborts_and_keeps_last_stage(self):
        transport = ScriptedTransport([b"\x7F\x10\x12"])
        wf = workflow.Workflow(transport, simulation=True,
                               simulation_override_unverified=True)
        wf.validate_image(self.stock)
        wf.identify_target()
        with self.assertRaises(workflow.NegativeResponseError) as ctx:
            wf.programming_session()
        self.assertEqual(ctx.exception.nrc, 0x12)
        self.assertTrue(wf.aborted)
        self.assertEqual(wf.failed_stage, workflow.Stage.PROGRAMMING_SESSION)
        self.assertEqual(wf.last_completed_stage, workflow.Stage.TARGET_IDENTIFICATION)
        with self.assertRaises(workflow.WorkflowError):
            wf.security_authorization(key=b"\x00" * 4)

    def test_timeout_and_unexpected_response_abort(self):
        wf = workflow.Workflow(ScriptedTransport([None]), simulation=True,
                               simulation_override_unverified=True)
        wf.validate_image(self.stock)
        wf.identify_target()
        with self.assertRaises(workflow.TransportTimeoutError):
            wf.programming_session()
        self.assertTrue(wf.aborted)

        wf2 = workflow.Workflow(ScriptedTransport([b"\x51\x85"]), simulation=True,
                                simulation_override_unverified=True)
        wf2.validate_image(self.stock)
        wf2.identify_target()
        with self.assertRaises(workflow.UnexpectedResponseError):
            wf2.programming_session()
        self.assertTrue(wf2.aborted)

    def test_transfer_nak_aborts(self):
        responses = [
            b"\x50\x85", b"\x67\x81\x11\x22\x33\x44", b"\x67\x82",
            b"\x71\x81\x00\x02",
            b"\x74\x82\x00\x01",  # first transfer block NAK (last byte != 2)
        ]
        transport = ScriptedTransport(responses)
        wf = self._sim_workflow(transport)
        wf.programming_session()
        wf.security_authorization(key=b"\x11\x22\x33\x44")
        wf.erase()
        with self.assertRaises(workflow.UnexpectedResponseError):
            wf.transfer()
        self.assertTrue(wf.aborted)
        self.assertEqual(wf.failed_stage, workflow.Stage.TRANSFER)
        self.assertEqual(wf.last_completed_stage, workflow.Stage.ERASE)

    def test_readback_mismatch_on_full_path(self):
        n_blocks = (len(self.stock) - 0x8200) // 0x80
        responses = [
            b"\x50\x85", b"\x67\x81\x11\x22\x33\x44", b"\x67\x82",
            b"\x71\x81\x00\x02",
            *([b"\x74\x82\x00\x02"] * n_blocks),
            b"\x71\x82\x00\x02", b"\x74\x83\x00\x02",
        ]
        wf2 = workflow.Workflow(ScriptedTransport(responses), simulation=True,
                                simulation_override_unverified=True)
        wf2.validate_image(self.stock)
        wf2.identify_target()
        wf2.programming_session()
        wf2.security_authorization(key=b"\x00\x00\x00\x00")
        wf2.erase()
        wf2.transfer()
        wf2.ecu_verification()
        wf2.finalization()
        bad_readback = bytearray(self.stock)
        bad_readback[0x8200] ^= 0xFF
        with self.assertRaises(workflow.VerificationFailedError):
            wf2.readback_comparison(bytes(bad_readback))
        self.assertTrue(wf2.aborted)
        self.assertEqual(wf2.last_completed_stage, workflow.Stage.FINALIZATION)

    def test_ecu_verification_failure(self):
        responses = [
            b"\x50\x85", b"\x67\x81\x11\x22\x33\x44", b"\x67\x82",
            b"\x71\x81\x00\x02",
            *([b"\x74\x82\x00\x02"] * ((len(self.stock) - 0x8200) // 0x80)),
            b"\x71\x82\x00\x03",  # verify failed (last byte != 2 and != 1)
        ]
        wf = self._sim_workflow(ScriptedTransport(responses))
        wf.programming_session()
        wf.security_authorization(key=b"\x11\x22\x33\x44")
        wf.erase()
        wf.transfer()
        with self.assertRaises(workflow.VerificationFailedError):
            wf.ecu_verification()
        self.assertTrue(wf.aborted)
        self.assertEqual(wf.last_completed_stage, workflow.Stage.TRANSFER)


class ReaderAdapterTests(unittest.TestCase):
    def test_exchange_wrapper(self):
        class FakeTp:
            def __init__(self):
                self.calls = []
            def request(self, payload, timeout_ms=1000):
                self.calls.append((payload, timeout_ms))
                return [0x67, 0x82]
        tp = FakeTp()
        tr = reader_adapter.ReaderTransport(tp)
        self.assertEqual(tr.exchange(b"\x27\x82\x00\x00\x00\x00", 1500),
                         b"\x67\x82")
        self.assertEqual(tp.calls, [([0x27, 0x82, 0, 0, 0, 0], 1500)])
        self.assertTrue(reader_adapter.require_reader_integration(tr) is tr)

    def test_reader_artifact_if_present(self):
        try:
            path = reader_adapter.find_reader_artifact()
        except FileNotFoundError:
            self.skipTest("WO90386 reader artifact not present")
        module = reader_adapter.load_reader_module(path)
        self.assertTrue(hasattr(module, "J2534Transport"))
        self.assertTrue(hasattr(module, "read_memory"))
        self.assertTrue(str(module.DLL_PATH).endswith("j2534.dll"))


if __name__ == "__main__":
    unittest.main()
