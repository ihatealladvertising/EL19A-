import csv
import json
import tempfile
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_nissan_template_library as lib


class TemplateLibraryTests(unittest.TestCase):
    def write_tsv(self, path, rows):
        fields = list(rows[0]) if rows else []
        with path.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, delimiter='\t', lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)

    def fixture(self, root):
        defs = [
            {
                'doc_id': 'docA', 'xml_source_sha256': 'xmlshaA', 'table_index': '1',
                'table_name': 'Fuel Map', 'table_category': 'Fuel', 'table_type': '3D',
                'storagetype': 'uint8', 'element_width_bytes': '1', 'byte_order': 'big',
                'sizex': '2', 'sizey': '2', 'byte_length': '4',
                'scaling_units': '', 'scaling_expression': '', 'payload_sha256': 'declA',
                'axes_json': json.dumps([
                    {'type':'X Axis','name':'RPM','static_values':['400','800','1200']},
                    {'type':'Y Axis','name':'Load','static_values':['0.0','.50','1.000']},
                ]), 'table_evidence_class':'donor'
            },
            {
                'doc_id': 'docB', 'xml_source_sha256': 'xmlshaB', 'table_index': '1',
                'table_name': 'Fuel Map', 'table_category': 'Fuel', 'table_type': '3D',
                'storagetype': 'uint8', 'element_width_bytes': '1', 'byte_order': 'big',
                'sizex': '2', 'sizey': '2', 'byte_length': '4',
                'scaling_units': '', 'scaling_expression': '', 'payload_sha256': 'declB',
                'axes_json': json.dumps([
                    {'type':'X Axis','name':'Engine Speed','static_values':['400.0','800.00','1200']},
                    {'type':'Y Axis','name':'Load','static_values':['0','0.5','1']},
                ]), 'table_evidence_class':'donor'
            },
            {
                'doc_id': 'docC', 'xml_source_sha256': 'xmlshaC', 'table_index': '2',
                'table_name': 'Fuel Map', 'table_category': 'Fuel', 'table_type': '2D',
                'storagetype': 'uint16', 'element_width_bytes': '2', 'byte_order': 'big',
                'sizex': '4', 'sizey': '1', 'byte_length': '8',
                'scaling_units': 'raw', 'scaling_expression': 'x', 'payload_sha256': 'declC',
                'axes_json': json.dumps([{'type':'Static Y Axis','name':'Index','static_values':[]}]), 'table_evidence_class':'donor'
            },
        ]
        assigns = [
            {'doc_id':'docA','table_index':'1','rom_sha256':'romA','assignment_tier':'EXACT_FID_IDENTITY_ONLY'},
            {'doc_id':'docB','table_index':'1','rom_sha256':'romB','assignment_tier':'EXACT_FID_PLUS_BYTE_AND_GEOMETRY'},
        ]
        labels = [
            {'xml_doc_id':'docB','table_index':'1','table_name':'Fuel Map','rom_sha256':'romB','rom_fid':'FIDA','rom_source_path':'romB.bin','cohort':'TEST','address':'0x100','byte_length':'4','payload_sha256':'strictB','evidence_tier':'EXACT_FID_PLUS_SAME_ADDRESS_PAYLOAD_AND_GEOMETRY','identity_match_basis':'EXACT_XML_HWID_EQUALS_DECODED_ROM_FID'},
        ]
        self.write_tsv(root / lib.INPUTS['table_definitions'], defs)
        self.write_tsv(root / lib.INPUTS['table_rom_assignments'], assigns)
        self.write_tsv(root / lib.INPUTS['verified_labels'], labels)

    def test_numeric_axis_formatting_collapses_exact_vectors(self):
        self.assertEqual(lib.norm_number_or_text('0.0'), '0')
        self.assertEqual(lib.norm_number_or_text('.50'), '0.5')
        self.assertEqual(lib.norm_number_or_text('1.000'), '1')
        a = lib.axis_signature('X AXIS', ['400', '800', '1200'])[0]
        b = lib.axis_signature('X AXIS', ['400.0', '800.00', '1200'])[0]
        self.assertEqual(a, b)

    def test_geometry_variants_are_not_collapsed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'in'; out = Path(tmp) / 'out'; root.mkdir()
            self.fixture(root)
            summary = lib.build_library(root, out)
            with (out / lib.OUTPUTS['geometry_variants']).open(newline='', encoding='utf-8') as f:
                rows = list(csv.DictReader(f, delimiter='\t'))
            self.assertEqual(len(rows), 2)
            self.assertEqual(summary['counts']['geometry_variants'], 2)

    def test_only_strict_labels_become_payload_exemplars(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'in'; out = Path(tmp) / 'out'; root.mkdir()
            self.fixture(root)
            lib.build_library(root, out)
            with (out / lib.OUTPUTS['payload_exemplars']).open(newline='', encoding='utf-8') as f:
                rows = list(csv.DictReader(f, delimiter='\t'))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['rom_sha256'], 'romB')
            self.assertEqual(rows[0]['payload_sha256'], 'strictB')

    def test_axis_vectors_are_deduplicated_but_occurrences_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'in'; out = Path(tmp) / 'out'; root.mkdir()
            self.fixture(root)
            lib.build_library(root, out)
            with (out / lib.OUTPUTS['axis_templates']).open(newline='', encoding='utf-8') as f:
                templates = list(csv.DictReader(f, delimiter='\t'))
            with (out / lib.OUTPUTS['axis_occurrences']).open(newline='', encoding='utf-8') as f:
                occurrences = list(csv.DictReader(f, delimiter='\t'))
            self.assertEqual(len(templates), 2)
            self.assertEqual(len(occurrences), 4)
            self.assertTrue(all(r['is_target_proof'] == 'FALSE' for r in occurrences))

    def test_repeated_build_is_byte_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'in'; out1 = Path(tmp) / 'out1'; out2 = Path(tmp) / 'out2'; root.mkdir()
            self.fixture(root)
            lib.build_library(root, out1)
            lib.build_library(root, out2)
            for filename in list(lib.OUTPUTS.values()) + ['nissan_template_library_manifest_v0_1.json']:
                self.assertEqual((out1 / filename).read_bytes(), (out2 / filename).read_bytes(), filename)

    def test_donor_metadata_never_promotes_target_proof(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'in'; out = Path(tmp) / 'out'; root.mkdir()
            self.fixture(root)
            lib.build_library(root, out)
            for filename in lib.OUTPUTS.values():
                with (out / filename).open(newline='', encoding='utf-8') as f:
                    text = f.read()
                self.assertNotIn('\tTRUE\n', text, filename)


if __name__ == '__main__':
    unittest.main(verbosity=2)
