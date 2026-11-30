#!/usr/bin/env python3
"""WO70068 equivalence and boundary tests for A2L parsers and ROM loaders."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import a2l_address_order_audit as audit
import a2l_structural_matcher as matcher
import nissan_sh705x_workbench as workbench
import romraider_ref_index as ref_index
import sh705x_rom_loader as rom_loader


SYNTHETIC_STANDARD_A2L = "\n".join([
    '/begin COMPU_METHOD COMP_HALF "Half scaling" RAT_FUNC "%6.2f" "deg"',
    '  COEFFS 0 2 -10 0 0 1',
    '/end COMPU_METHOD',
    '/begin COMPU_METHOD _CNV_AFR "Non-COMP prefix scaling" RAT_FUNC "%6.2f" "AFR"',
    '  COEFFS 0 100 0 0 0 1',
    '/end COMPU_METHOD',
    '/begin CHARACTERISTIC mT_IGN_MAIN "Main ignition"',
    '  CURVE 0x09000 REC_U16 0 COMP_HALF -20 60',
    '  /begin AXIS_DESCR STD_AXIS r_RPM COMP_HALF 4 0 8000',
    '    AXIS_PTS_REF aX_RPM',
    '  /end AXIS_DESCR',
    '/end CHARACTERISTIC',
    '/begin CHARACTERISTIC mT_IGN_ALIAS "Duplicate addr decl"',
    '  CURVE 0x09000 REC_U16 0 _CNV_AFR 0 20',
    '/end CHARACTERISTIC',
    '/begin AXIS_PTS aX_RPM "Engine speed axis" 0x09100 r_RPM REC_U8 0 COMP_HALF 4 0 8000',
    '/end AXIS_PTS',
    '/begin MEASUREMENT r_RPM "Engine RPM" UWORD COMP_HALF 1 100 0 8000',
    '  ECU_ADDRESS 0xFFFF1234',
    '/end MEASUREMENT',
])


class A2lParserAndLoaderEquivalenceTests(unittest.TestCase):
    def test_canonical_and_delegates_on_standard_a2l_and_duplicates(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "standard.a2l"
            p.write_bytes(SYNTHETIC_STANDARD_A2L.encode("cp932"))

            canon = ref_index.parse_a2l_relational(p)
            m_syms, m_meas = matcher.parse_a2l(p)
            w_parsed = workbench.parse_a2l_rich(p)
            a_rows, a_kinds = audit.parse_a2l(p)

        # Canonical preserves duplicate CHARACTERISTIC records at 0x09000 separately.
        at_9000 = [s for s in canon["symbols"] if s["address"] == 0x09000]
        self.assertEqual([s["name"] for s in at_9000], ["mT_IGN_MAIN", "mT_IGN_ALIAS"])
        self.assertEqual(at_9000[0]["unit"], "deg")
        self.assertEqual(at_9000[0]["linear_formula"], "x*0.5+5")
        self.assertEqual(at_9000[0]["axes"][0]["axis_pts_ref"], "aX_RPM")
        self.assertEqual(at_9000[1]["unit"], "AFR")
        self.assertEqual(at_9000[1]["linear_formula"], "x*0.01")
        self.assertIn("0x09000", canon["duplicate_addresses"])

        # Thin delegates return documented address-indexed projections of canonical records.
        self.assertEqual(m_syms[0x09000], ("mT_IGN_ALIAS", "Duplicate addr decl", "CHARACTERISTIC"))
        self.assertEqual(m_syms[0x09100], ("aX_RPM", "Engine speed axis", "AXIS_PTS"))
        self.assertEqual(m_meas[0xFFFF1234], ("r_RPM", "Engine RPM"))

        self.assertEqual(w_parsed["compu"]["COMP_HALF"]["unit"], "deg")
        self.assertEqual(w_parsed["compu"]["_CNV_AFR"]["scale"], "x*0.01")
        self.assertEqual(w_parsed["syms"][0x09000]["name"], "mT_IGN_ALIAS")
        self.assertEqual(w_parsed["syms"][0x09000]["unit"], "AFR")
        self.assertEqual(w_parsed["syms"][0x09100]["unit"], "deg")
        self.assertEqual(w_parsed["syms"][0x09100]["scale"], "x*0.5+5")
        self.assertEqual(w_parsed["meas"][0xFFFF1234], {"name": "r_RPM", "desc": "Engine RPM", "unit": "deg"})

        # Audit retains both CHARACTERISTICs with exact 1-based line numbers.
        self.assertEqual(a_kinds, {"CURVE": 2})
        self.assertEqual([(r["name"], r["line"]) for r in a_rows], [("mT_IGN_MAIN", 7), ("mT_IGN_ALIAS", 13)])

    def test_documented_escaped_quote_and_audit_isolation_boundaries(self):
        edge_a2l = "\n".join([
            '/begin COMPU_METHOD COMP_FLAG "Flag" RAT_FUNC "%d" "flag"',
            '  COEFFS 0 1 0 0 0 1',
            '/end COMPU_METHOD',
            '/begin CHARACTERISTIC c_LATIN "caf\xe9"',
            '  VALUE 0x08000 REC_U8 0 COMP_FLAG 0 1',
            '/end CHARACTERISTIC',
            '/begin CHARACTERISTIC c_INLINE "inline" VALUE 0x08004 REC_U8 0 COMP_FLAG 0 1',
            '/end CHARACTERISTIC',
            '/begin MEASUREMENT m_ESC "Mode \\"fast\\" check" UBYTE COMP_FLAG 1 1 0 1',
            '  ECU_ADDRESS 0xFFFF2000',
            '/end MEASUREMENT',
        ])
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "edge.a2l"
            p.write_bytes(edge_a2l.encode("latin-1"))

            canon = ref_index.parse_a2l_relational(p)
            m_syms, m_meas = matcher.parse_a2l(p)
            a_rows, _ = audit.parse_a2l(p)

        # Canonical parser skips MEASUREMENT with escaped quote inside string literal.
        self.assertEqual([s for s in canon["symbols"] if s["record_kind"] == "MEASUREMENT"], [])
        self.assertEqual(m_meas, {})
        self.assertEqual(m_syms[0x08000][0], "c_LATIN")
        self.assertEqual(m_syms[0x08004][0], "c_INLINE")
        # Isolated audit preserves exact latin-1 decode + 1-based line tracking + strict multiline DECL filter.
        self.assertEqual([(r["name"], r["line"], r["addr"]) for r in a_rows], [("c_LATIN", 4, 0x08000)])

    def test_matcher_s19_and_hex_delegates_match_canonical_rom_loader(self):
        fix_dir = REPO_ROOT / "tests" / "fixtures" / "romtool"
        s19_path = fix_dir / "synthetic_s19.s19"
        hex_path = fix_dir / "synthetic_hex.hex"

        self.assertEqual(
            matcher.load_s19(s19_path),
            rom_loader.load_s19_bytes(s19_path.read_bytes()),
        )
        self.assertEqual(
            matcher.load_hex(hex_path),
            rom_loader.load_hex_bytes(hex_path.read_bytes()),
        )


if __name__ == "__main__":
    unittest.main()
