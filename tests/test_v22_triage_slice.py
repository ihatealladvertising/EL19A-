from __future__ import annotations

import unittest

from tools.v22_triage_slice import merge_rows


class V22TriageSliceTests(unittest.TestCase):
    def test_preserves_order_and_source_evidence_while_updating_membership(self):
        source = [
            {"address_hex": "0x01000", "ref_count": "17", "v22_status": "not_represented", "v22_note": ""},
            {"address_hex": "0x02000", "ref_count": "7", "v22_status": "not_represented", "v22_note": ""},
        ]
        membership = [
            {"address_hex": "0x02000", "in_v22_root": "False", "in_v22_axis": "True", "alias_overlap": "False"},
            {"address_hex": "0x01000", "in_v22_root": "False", "in_v22_axis": "False", "alias_overlap": "False"},
        ]
        result = merge_rows(source, membership)
        self.assertEqual([r["address_hex"] for r in result], ["0x01000", "0x02000"])
        self.assertEqual([r["ref_count"] for r in result], ["17", "7"])
        self.assertEqual([r["v22_status"] for r in result], ["NOT_REPRESENTED", "AXIS_MATCH"])
        self.assertIn("calibration relevance remains unresolved", result[0]["v22_note"])

    def test_rejects_address_set_mismatch(self):
        source = [{"address_hex": "0x01000", "ref_count": "1"}]
        membership = [{"address_hex": "0x02000", "in_v22_root": "False", "in_v22_axis": "False", "alias_overlap": "False"}]
        with self.assertRaises(ValueError):
            merge_rows(source, membership)

    def test_rejects_duplicate_membership_address(self):
        source = [{"address_hex": "0x01000", "ref_count": "1"}]
        member = {"address_hex": "0x01000", "in_v22_root": "False", "in_v22_axis": "False", "alias_overlap": "False"}
        with self.assertRaises(ValueError):
            merge_rows(source, [member, member])


if __name__ == "__main__":
    unittest.main()
