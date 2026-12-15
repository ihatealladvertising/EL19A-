#!/usr/bin/env python3
"""Synthetic tests for the pinned Stage-16 listing text extractor."""
from __future__ import annotations

import hashlib
import pathlib
import sys
import tempfile
import unittest
import zipfile

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from reader_trace_listing_source import (
    ListingSourceError,
    extract_verified_member,
    parse_listing_records,
    extract_helper_and_call_windows,
)


MEMBER = "synthetic_stage16.lst"


SYNTHETIC_HELPERS = ("sub_22E10", "sub_22FAC", "sub_22B44", "sub_22DF8", "sub_233CC", "sub_2340C", "sub_231C8", "sub_21AC0", "sub_21BE4", "sub_22EFC", "sub_23700", "sub_22E60", "sub_22E7C", "sub_22F28", "sub_22F54", "sub_22F80", "sub_223FC", "sub_223FE", "sub_228F0", "sub_224EC", "sub_22C00", "sub_22E28", "sub_2319C", "sub_23798", "sub_22494", "sub_22448", "sub_22D68", "sub_23494", "sub_22DE0", "sub_64522", "sub_76736")
SYNTHETIC_CALL_SITES = (0x85B2E, 0x648D8, 0x5B3C0)


def make_listing():
    lines = []
    helpers = SYNTHETIC_HELPERS
    for index, helper in enumerate(helpers):
        # Keep synthetic helper code outside the real helper-entry window region.
        start = 0x26000 + (index * 0x100)
        lines.append(f"{helper}:")
        lines.append(f"{start:08X}  2F 26  CODE  mov.l @r2,r15 ; synthetic helper")
        lines.append(f"{start + 2:08X}  65 2F  CODE  mov.l @r2,r5 ; synthetic helper")
    # End the synthetic helper-function scopes before independent entry-point labels.
    lines.append("sub_entrypoint_fixture:")
    lines.append("loc_23580:")
    lines.append("00023580  32 02  CODE  cmp/hs r0,r2 ; synthetic interpolation target")
    lines.append("00023582  00 0B  CODE  rts")
    lines.append("loc_224A2:")
    lines.append("000224A2  27 78  CODE  tst r7,r7 ; synthetic separate predicate entry")
    lines.append("000224A4  00 0B  CODE  rts")
    lines.append("loc_232D0:")
    lines.append("000232D0  60 53  CODE  mov r5,r0 ; synthetic wrapper tail-jump target")
    lines.append("000232D2  00 0B  CODE  rts")
    # The loc_232D0 body ends after its RTS delay slot. The following
    # sub_233CC CODE record must not leak into this bounded entry window.
    lines.append("00023326  68 F6  CODE  mov.l @r15+,r8 ; synthetic final delay slot")
    lines.append("loc_2332C:")
    lines.append("0002332C  2F 86  CODE  mov.l r8,@-r15 ; synthetic sibling entry")
    lines.append("loc_233CC:")
    lines.append("000233CC  63 43  CODE  mov r4,r3 ; synthetic later helper")
    lines.append("loc_23504:")
    lines.append("00023504  60 53  CODE  mov r5,r0 ; synthetic sub_22DE0 tail target")
    lines.append("00023506  00 0B  CODE  rts")
    lines.append("loc_23508:")
    lines.append("00023508  90 07  CODE  mov.w word_23550,r0 ; h'E0")
    lines.append("0002350A  65 5C  CODE  extu.b r5,r5")
    lines.append("loc_2350C:")
    lines.append("0002350C  90 0F  CODE  mov.w word_23550,r0 ; h'F0")
    lines.append("0002350E  65 5C  CODE  extu.b r5,r5")
    lines.append("loc_234E8:")
    lines.append("000234E8  90 07  CODE  mov.w word_234F0,r0 ; synthetic interpolation entry")
    lines.append("000234EA  65 5C  CODE  extu.b r5,r5")
    lines.append("loc_234EC:")
    lines.append("000234EC  90 0F  CODE  mov.w word_234F4,r0 ; synthetic interpolation entry")
    lines.append("000234EE  65 5C  CODE  extu.b r5,r5")
    lines.append("loc_23510:")
    lines.append("00023510  90 08  CODE  mov.w word_2352C,r0 ; synthetic indirect tail-jump target")
    lines.append("00023512  00 0B  CODE  rts")
    lines.append("loc_2360C:")
    lines.append("0002360C  60 53  CODE  mov r5,r0 ; synthetic indirect call target")
    lines.append("0002360E  00 0B  CODE  rts")
    lines.append("loc_2364C:")
    lines.append("0002364C  60 53  CODE  mov r5,r0 ; synthetic byte-search entry")
    lines.append("0002364E  00 0B  CODE  rts")
    lines.append("loc_2369C:")
    lines.append("0002369C  60 53  CODE  mov r5,r0 ; synthetic bit-unpack entry")
    lines.append("0002369E  00 0B  CODE  rts")
    for pc in SYNTHETIC_CALL_SITES:
        lines.append("sub_90000:")
        lines.append(f"{pc - 2:08X}  60 53  CODE  mov r5,r0")
        lines.append(f"{pc:08X}  42 0B  CODE  jsr @r2")
        lines.append(f"{pc + 2:08X}  65 5C  CODE  extu.b r5,r5")
        lines.append(f"{pc + 4:08X}  00 09  CODE  nop")
    return ("\n".join(lines) + "\n").encode("utf-8")


class ListingSourceTests(unittest.TestCase):
    def make_archive(self, temp_dir, payload=None):
        data = payload if payload is not None else make_listing()
        path = pathlib.Path(temp_dir) / "source.zip"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(MEMBER, data)
        return path, data

    def test_extract_verifies_archive_and_member_hash(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path, data = self.make_archive(temp_dir)
            archive_bytes = path.read_bytes()
            member, metadata = extract_verified_member(
                path,
                member_name=MEMBER,
                expected_archive_sha256=hashlib.sha256(archive_bytes).hexdigest(),
                expected_member_sha256=hashlib.sha256(data).hexdigest(),
            )
            self.assertEqual(member, data)
            self.assertEqual(metadata["member_name"], MEMBER)
            self.assertEqual(metadata["member_sha256"], hashlib.sha256(data).hexdigest())

    def test_archive_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path, data = self.make_archive(temp_dir)
            with self.assertRaises(ListingSourceError):
                extract_verified_member(
                    path, member_name=MEMBER,
                    expected_archive_sha256="0" * 64,
                    expected_member_sha256=hashlib.sha256(data).hexdigest(),
                )

    def test_member_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path, data = self.make_archive(temp_dir)
            with self.assertRaises(ListingSourceError):
                extract_verified_member(
                    path, member_name=MEMBER,
                    expected_archive_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    expected_member_sha256="0" * 64,
                )

    def test_missing_member_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path, data = self.make_archive(temp_dir)
            with self.assertRaises(ListingSourceError):
                extract_verified_member(
                    path, member_name="not_present.lst",
                    expected_archive_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    expected_member_sha256=hashlib.sha256(data).hexdigest(),
                )

    def test_helper_functions_and_callsite_windows_are_selected(self):
        records = parse_listing_records(make_listing())
        windows = extract_helper_and_call_windows(records, helper_functions=SYNTHETIC_HELPERS, call_sites=SYNTHETIC_CALL_SITES)
        self.assertEqual(set(windows["helper_functions"]), {
            "sub_22E10", "sub_22FAC", "sub_22B44", "sub_22DF8",
            "sub_233CC", "sub_2340C", "sub_231C8", "sub_21AC0",
            "sub_21BE4", "sub_22EFC", "sub_23700",
            "sub_22E60", "sub_22E7C", "sub_22F28", "sub_22F54", "sub_22F80",
            "sub_223FC", "sub_223FE", "sub_228F0", "sub_224EC",
            "sub_22C00", "sub_22E28", "sub_2319C", "sub_23798", "sub_22494", "sub_22448", "sub_22D68", "sub_23494", "sub_22DE0", "sub_64522", "sub_76736",
        })
        self.assertEqual(
            set(windows["helper_entry_points"]),
            {"loc_23508", "loc_2350C", "loc_234E8", "loc_234EC", "loc_23510", "loc_23580", "loc_2360C", "loc_2364C", "loc_2369C", "loc_224A2", "loc_232D0", "loc_23504"},
        )
        self.assertEqual(windows["helper_entry_points"]["loc_23504"]["instructions"][0]["pc"], 0x23504)
        self.assertEqual(windows["helper_entry_points"]["loc_23508"]["instructions"][0]["pc"], 0x23508)
        self.assertEqual(windows["helper_entry_points"]["loc_2350C"]["instructions"][0]["pc"], 0x2350C)
        self.assertEqual(windows["helper_entry_points"]["loc_234E8"]["instructions"][0]["pc"], 0x234E8)
        self.assertEqual(windows["helper_entry_points"]["loc_234EC"]["instructions"][0]["pc"], 0x234EC)
        self.assertEqual(windows["helper_entry_points"]["loc_23510"]["instructions"][0]["pc"], 0x23510)
        self.assertEqual(windows["helper_entry_points"]["loc_23580"]["instructions"][0]["pc"], 0x23580)
        self.assertEqual(windows["helper_entry_points"]["loc_224A2"]["instructions"][0]["pc"], 0x224A2)
        loc_232d0 = windows["helper_entry_points"]["loc_232D0"]
        self.assertEqual(loc_232d0["instructions"][0]["pc"], 0x232D0)
        self.assertEqual(loc_232d0["window_end"], 0x23328)
        self.assertEqual(loc_232d0["instructions"][-1]["pc"], 0x23326)
        self.assertNotIn(0x2332C, {row["pc"] for row in loc_232d0["instructions"]})
        self.assertNotIn(0x233CC, {row["pc"] for row in loc_232d0["instructions"]})
        self.assertEqual(windows["helper_entry_points"]["loc_2360C"]["instructions"][0]["pc"], 0x2360C)
        self.assertEqual(windows["helper_entry_points"]["loc_2364C"]["instructions"][0]["pc"], 0x2364C)
        self.assertEqual(windows["helper_entry_points"]["loc_2369C"]["instructions"][0]["pc"], 0x2369C)
        self.assertEqual(set(windows["call_sites"]), {"0x85B2E", "0x648D8", "0x5B3C0"})
        self.assertEqual(windows["helper_functions"]["sub_22B44"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_22E28"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_2319C"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_23798"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_22494"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_22448"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_22D68"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_23494"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_22DE0"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_64522"]["instruction_count"], 2)
        self.assertEqual(windows["helper_functions"]["sub_76736"]["instruction_count"], 2)
        self.assertEqual(
            windows["helper_functions"]["sub_22E28"]["instructions"][0]["pc"],
            0x27500,
        )
        call = windows["call_sites"]["0x5B3C0"]
        self.assertEqual(call["call_instruction"]["assembly"], "jsr @r2")
        self.assertTrue(any(item["assembly"] == "extu.b r5,r5" for item in call["instructions"]))

    def test_missing_helper_function_is_rejected(self):
        lines = make_listing().decode("utf-8").replace("sub_22DF8:", "sub_missing:").encode("utf-8")
        records = parse_listing_records(lines)
        with self.assertRaises(ListingSourceError):
            extract_helper_and_call_windows(records)

    def test_missing_callsite_is_rejected(self):
        lines = make_listing().decode("utf-8").replace("0005B3C0  42 0B  CODE  jsr @r2\n", "").encode("utf-8")
        records = parse_listing_records(lines)
        with self.assertRaises(ListingSourceError):
            extract_helper_and_call_windows(records)

    def test_duplicate_code_pc_is_rejected(self):
        payload = make_listing() + b"00026000  2F 26  CODE  mov.l @r2,r15\n"
        records = parse_listing_records(payload)
        with self.assertRaises(ListingSourceError):
            extract_helper_and_call_windows(records)


if __name__ == "__main__":
    unittest.main()
