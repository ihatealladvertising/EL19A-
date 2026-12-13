import hashlib
from pathlib import Path
import unittest

from lib.romtool.evidence.direct_reader_audit_provider import (
    _read_pinned_tsv,
    git_blob_sha1,
    load_direct_reader_audit,
)


class DirectReaderAuditProviderTests(unittest.TestCase):
    def test_git_blob_sha1_uses_git_object_header_and_nul_separator(self):
        data = b"hello\n"
        expected = hashlib.sha1(b"blob 6\0" + data).hexdigest()
        self.assertEqual(git_blob_sha1(data), expected)

    def test_crlf_worktree_is_accepted_only_when_lf_normalization_matches_exact_git_blob(self):
        import tempfile

        original = b"address\\trole\\n0x9000\\troot\\n0x9010\\taxis\\n"
        crlf = original.replace(b"\\n", b"\\r\\n")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pinned.tsv"
            path.write_bytes(crlf)
            expected = git_blob_sha1(original)
            self.assertNotEqual(git_blob_sha1(crlf), expected)

            loaded = _read_pinned_tsv(path, expected, {"address", "role"})
            self.assertEqual(loaded["git_blob_sha1"], expected)
            self.assertEqual(loaded["working_tree_git_blob_sha1"], git_blob_sha1(crlf))
            self.assertTrue(loaded["line_ending_normalization_applied"])
            self.assertEqual(loaded["git_blob_payload_size_bytes"], len(original))
            self.assertEqual(loaded["rows"], [
                {"address": "0x9000", "role": "root"},
                {"address": "0x9010", "role": "axis"},
            ])

            path.write_bytes(crlf.replace(b"0x9010", b"0x9020"))
            with self.assertRaisesRegex(ValueError, "Git blob SHA-1 mismatch"):
                _read_pinned_tsv(path, expected, {"address", "role"})

    def test_wo70090_registers_validate_against_exact_blob_pins(self):
        root = Path(__file__).resolve().parents[1]
        result = load_direct_reader_audit(
            root / "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_object_register_v1.tsv",
            root / "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_access_paths_v1.tsv",
            expected_object_blob_sha1="1b14867232f4479c3318b7f923ed117eed1513de",
            expected_paths_blob_sha1="b1ccf6e2cb6b2f2fe0ac746bae00678474777cd8",
            expected_target_decoded_rom_sha256="bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        )
        self.assertEqual(result["object_count"], 12)
        self.assertEqual(result["reader_path_count"], 11)
        self.assertEqual(result["target_identity"]["decoded_rom_sha256"], "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a")
        self.assertTrue(all(row["is_target_proof"] is False for row in result["objects"]))
        self.assertTrue(all(
            row["raw_rom_bytes_independently_redecoded"] is False
            for row in result["objects"]
        ))
        overlap = next(row for row in result["regression_examples"] if row["start"] == 0x10BAE)
        self.assertEqual(overlap["overlap"]["overlap_bytes"], 6)
        packed = next(row for row in result["regression_examples"] if row["start"] == 0x0F316)
        self.assertEqual(len(packed["subvectors"]), 2)
        self.assertEqual(
            [(row["start"], row["end_exclusive"]) for row in packed["subvectors"]],
            [(0x0F316, 0x0F31A), (0x0F31A, 0x0F31E)],
        )


if __name__ == "__main__":
    unittest.main()
