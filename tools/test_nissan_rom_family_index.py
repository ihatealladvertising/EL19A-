"""Synthetic tests for the Nissan ROM identity/family index; no real ROMs. Full-geometry profile counts are data-derived, not fixed at the historical 541 baseline."""
import contextlib
import csv
import gzip
import io
import json
import tempfile
import unittest
from pathlib import Path
from argparse import Namespace
import nissan_rom_family_index as idx

def write_tsv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(fields)
        w.writerows(rows)

class NissanRomFamilyIndexTests(unittest.TestCase):

    def test_master_ids_are_expanded_rows_and_master_marker_is_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            fields = ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine']
            write_tsv(cross, fields, [['CD100', 'CD100', 'NO', 'CD102', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2'], ['CD102', 'CD102', 'YES', 'CD102', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2']])
            inv = root / 'scan.tsv'
            scan_fields = ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error']
            write_tsv(inv, scan_fields, [['EVIDENCE/rr roms/CD100.bin', 'CD100.bin', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', '']])
            fid = root / 'fid.tsv'
            write_tsv(fid, ['SourceLine', 'Model', 'YearText', 'EngineText', 'ECUID', 'FID', 'SourcePath', 'SourceURL'], [['1', '350Z', '03', 'VQ35DE', 'CD100', 'FID00001', 'src', 'url']])
            base = root / 'objects.tsv.gz'
            rows = []
            for address, payload in [('0x1000', 'a' * 64), ('0x1100', 'b' * 64)]:
                rows.append(['DAT:' + 'a' * 16, 'FULL_SCAN_DIRECT_DAT', 'CD100.bin', 'FID00001', 'SH7058', '100', 'a' * 64, address, '0x1010', '0x1010', '16', '3D_AXIS', 'uint8', '1', 'unsigned_as_detected', 'byte', '4', '4', 'uint8', 'uint8', '', '', '', '', '1', payload, ''])
            write_tsv_tmp = root / 'obj.tmp.tsv'
            write_tsv(write_tsv_tmp, ['image_id', 'evidence_tier', 'source_file', 'primary_fid', 'cpu', 'rom_size_bytes', 'rom_sha256', 'address', 'end_inclusive', 'end_exclusive', 'extent_bytes', 'table_kind', 'element_type', 'element_width_bytes', 'signedness_from_type', 'byte_order', 'dim1', 'dim2', 'axis1_storage_type', 'axis2_storage_type', 'axis1_addresses', 'axis2_addresses', 'call_pcs', 'helper_addresses', 'nontrivial', 'payload_sha256', 'resolution_or_caveat'], rows)
            with gzip.open(base, 'wt', encoding='utf-8', newline='') as out:
                out.write(write_tsv_tmp.read_text(encoding='utf-8'))
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=str(fid), scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None, base_table_objects=str(base), reference_index=None, out_dir=str(root / 'out'))
            summary = idx.build_index(args)
            self.assertEqual(summary['master_rom_code_rows'], 2)
            self.assertEqual(summary['master_rom_ids'], 2)
            self.assertEqual(summary['master_flagged_rows'], 1)
            images = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_image_index.tsv')
            self.assertEqual(len(images), 1)
            code_rows = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_identifier_links.tsv')
            master = [r for r in code_rows if r['identifier_namespace'] == 'UPREV_ROM_CODE']
            self.assertEqual(len(master), 2)
            self.assertEqual({r['identifier'] for r in master}, {'CD100'})
            self.assertEqual({r['link_status'] for r in master}, {'EXACT_CATALOGUE_CODE_MATCH', 'EXACT_CATALOGUE_CODE_VIA_ECUID'})
            self.assertTrue(all(r['master_rom_id'] == 'CD102' for r in master))
            self.assertTrue(all(r['is_master_rom'] == 'NO' for r in master))
            fid_links = [r for r in code_rows if r['identifier_namespace'] == 'NISSAN_FID']
            self.assertEqual(len(fid_links), 1)
            self.assertEqual(fid_links[0]['link_status'], 'EXACT_IN_ECU_FID_INVENTORY')

    def test_exact_decoded_hash_deduplicates_sources_not_rom_code_links(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            fields = ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine']
            write_tsv(cross, fields, [['CD100', 'CD100', 'NO', 'CD102', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2'], ['CD102', 'CD102', 'YES', 'CD102', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2']])
            inv = root / 'scan.tsv'
            scan_fields = ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error']
            write_tsv(inv, scan_fields, [['folder/CD100.bin', 'CD100.bin', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', ''], ['folder/CD102.bin', 'CD102.bin', '100', 'c2', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'DECODED_IMAGE_DUPLICATE', '', '']])
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None, scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None, base_table_objects=None, reference_index=None, out_dir=str(root / 'out'))
            summary = idx.build_index(args)
            self.assertEqual(summary['unique_decoded_images'], 1)
            image_rows = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_image_index.tsv')
            self.assertEqual(image_rows[0]['source_count'], '2')
            ids = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_identifier_links.tsv')
            linked = {r['identifier'] for r in ids if r['identifier_namespace'] == 'UPREV_ROM_CODE'}
            self.assertEqual(linked, {'CD100', 'CD102'})

    def test_multiset_jaccard_and_relationship_evidence_are_separate(self):
        a = idx.collections.Counter({('3D_AXIS', 'uint8', 1, 16, 16, 'uint8', 'uint8'): 10})
        b = idx.collections.Counter({('3D_AXIS', 'uint8', 1, 16, 16, 'uint8', 'uint8'): 5, ('2D_IMPL', 'uint8', 1, 16, 1, 'implicit_u8', ''): 5})
        self.assertAlmostEqual(idx.multiset_jaccard(a, b), 1.0 / 3.0)

    def test_catalogue_master_group_is_not_promoted_to_structural_component(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            fields = ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine']
            write_tsv(cross, fields, [['CD100', 'CD100', 'NO', 'CD102', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2'], ['CD102', 'CD102', 'YES', 'CD102', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2']])
            inv = root / 'scan.tsv'
            scan_fields = ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error']
            write_tsv(inv, scan_fields, [['folder/CD100.bin', 'CD100.bin', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', ''], ['folder/CD102.bin', 'CD102.bin', '100', 'c2', 'b' * 64, '100', 'SH7058', 'FID00002', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', '']])
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None, scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None, base_table_objects=None, reference_index=None, out_dir=str(root / 'out'))
            summary = idx.build_index(args)
            rel = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_family_relationships.tsv')
            group_edges = [r for r in rel if 'CATALOGUE_MASTER_ROM_GROUP' in r['relationship_types']]
            self.assertEqual(len(group_edges), 1)
            self.assertIn('CATALOGUE_MASTER_ROM_GROUP_ONLY_NOT_STRUCTURAL_FAMILY_PROOF', group_edges[0]['evidence_boundary'])
            self.assertEqual(summary['candidate_components'], 0)

    def test_fid_prefix_is_only_a_candidate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            write_tsv(cross, ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine'], [])
            inv = root / 'scan.tsv'
            write_tsv(inv, ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error'], [['folder/sample.bin', 'sample.bin', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', '']])
            fid = root / 'fid.tsv'
            write_tsv(fid, ['SourceLine', 'Model', 'YearText', 'EngineText', 'ECUID', 'FID', 'SourcePath', 'SourceURL'], [['1', 'Sample', '03', 'VQ35DE', 'ECU0001', 'FID000012', 'src', 'url']])
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=str(fid), scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None, base_table_objects=None, reference_index=None, out_dir=str(root / 'out'))
            idx.build_index(args)
            links = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_identifier_links.tsv')
            prefix = [r for r in links if r['link_status'] == 'PREFIX_CANDIDATE']
            exact = [r for r in links if r['link_status'] == 'EXACT_IN_ECU_FID_INVENTORY']
            self.assertEqual(len(prefix), 1)
            self.assertEqual(exact, [])

    def test_json_query_returns_structured_image_and_family_links(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            write_tsv(cross, ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine'], [['CD100', 'CD100', 'YES', 'CD100', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2']])
            inv = root / 'scan.tsv'
            write_tsv(inv, ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error'], [['folder/CD100.bin', 'CD100.bin', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', '']])
            out = root / 'out'
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None, scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None, base_table_objects=None, reference_index=None, out_dir=str(out))
            idx.build_index(args)
            index_json = out / 'nissan_rom_family_index.json'
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                idx.cmd_query(Namespace(index=str(index_json), rom_code='CD100', fid=None, sha256=None))
            result = json.loads(stream.getvalue())
            self.assertEqual(len(result['rom_code_matches']), 1)
            self.assertEqual(len(result['images']), 1)
            self.assertEqual(result['images'][0]['decoded_rom_sha256'], 'a' * 64)
    def test_strict_layout_overlap_forms_candidate_component(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            write_tsv(cross, ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine'], [])
            base = root / 'objects.tsv.gz'
            fields = ['image_id', 'evidence_tier', 'source_file', 'primary_fid', 'cpu', 'rom_size_bytes', 'rom_sha256', 'address', 'end_inclusive', 'end_exclusive', 'extent_bytes', 'table_kind', 'element_type', 'element_width_bytes', 'signedness_from_type', 'byte_order', 'dim1', 'dim2', 'axis1_storage_type', 'axis2_storage_type', 'axis1_addresses', 'axis2_addresses', 'call_pcs', 'helper_addresses', 'nontrivial', 'payload_sha256', 'resolution_or_caveat']
            rows = []
            for imgno, sha in ((1, 'a' * 64), (2, 'b' * 64)):
                for k in range(12):
                    start = 0x1000 + k * 0x100
                    rows.append([f'DAT:{imgno}', 'FULL_SCAN_DIRECT_DAT', f'rom{imgno}.dat', f'FID0000{imgno}', 'SH7058', '524288', sha, f'0x{start:05X}', f'0x{start+15:05X}', f'0x{start+16:05X}', '16', '2D_AXIS', 'uint8', '1', 'unsigned_as_detected', 'byte', '16', '1', 'uint8', '', '', '', '', '', '1', f'{k+1:064x}', 'synthetic'])
            tmp = root / 'objects.tsv'
            write_tsv(tmp, fields, rows)
            with gzip.open(base, 'wt', encoding='utf-8', newline='') as out:
                out.write(tmp.read_text(encoding='utf-8'))
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None, scan_inventory=None, catalogue_dir=None, dat_scan_index=None, base_table_objects=str(base), reference_index=None, out_dir=str(root / 'out'))
            summary = idx.build_index(args)
            relationships = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_family_relationships.tsv')
            self.assertEqual(len(relationships), 1)
            self.assertIn('HIGH_STRICT_LAYOUT_OVERLAP', relationships[0]['relationship_types'])
            components = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_candidate_components.tsv')
            self.assertEqual(len(components), 1)
            self.assertEqual(components[0]['image_count'], '2')
            self.assertEqual(summary['candidate_components'], 1)

    def test_fid_inventory_ecuid_bridges_scan_without_filename_rom_code(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            fields = ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine']
            write_tsv(cross, fields, [['CD100', 'CD100', 'YES', 'CD100', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2']])
            inv = root / 'scan.tsv'
            scan_fields = ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error']
            write_tsv(inv, scan_fields, [['folder/unknown-stock.bin', 'unknown-stock.bin', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', '']])
            fid = root / 'fid.tsv'
            write_tsv(fid, ['SourceLine', 'Model', 'YearText', 'EngineText', 'ECUID', 'FID', 'SourcePath', 'SourceURL'], [['1', '350Z', '03', 'VQ35DE', 'CD100', 'FID00001', 'src', 'url']])
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=str(fid), scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None, base_table_objects=None, reference_index=None, out_dir=str(root / 'out'))
            idx.build_index(args)
            links = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_identifier_links.tsv')
            code = [r for r in links if r['identifier_namespace'] == 'UPREV_ROM_CODE']
            self.assertEqual(len(code), 1)
            self.assertEqual(code[0]['identifier'], 'CD100')
            self.assertEqual(code[0]['link_status'], 'EXACT_CATALOGUE_CODE_VIA_ECUID')
            self.assertEqual(code[0]['link_basis'], 'exact_ecuid_to_catalogue_code_via_fid_inventory')
            images = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_image_index.tsv')
            self.assertEqual(images[0]['observed_rom_codes'], 'CD100')


    def test_full_historical_mass_scan_and_original_file_inventory_join(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            write_tsv(cross,
                      ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine'],
                      [['CD100', 'CD100', 'YES', 'CD100', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2']])
            dat = root / 'detailed.tsv'
            write_tsv(dat,
                      ['PayloadSHA256', 'SourceFile', 'ROMSizeBytes', 'CPU', 'PrimaryNissanMetadataFID', 'HelperCount', 'CallSiteAssociations', 'UniqueCallPCs', 'TableCount', 'NontrivialTableCount'],
                      [['a' * 64, 'a.dat', '256', 'SH7058', 'FID00001', '2', '4', '4', '3', '2']])
            mass = root / 'mass_scan.tsv'
            mass_fields = ['input_key', 'codec', 'input_sha256', 'source', 'source_count', 'status', 'decoded_rom_sha256', 'rom_size_bytes', 'cpu_tags', 'fid_tags', 'loader', 'helpers', 'helper_kinds', 'call_sites', 'resolved_calls', 'unique_tables', 'error']
            write_tsv(mass, mass_fields, [
                ['dat:' + 'b' * 64, 'dat', 'b' * 64, 'a.dat', '1', 'SCANNED', 'a' * 64, '256', '["SH7058"]', '[]', 'LDR', '2', '{}', '4', '4', '3', ''],
                ['dat:' + 'b' * 64, 'dat', 'b' * 64, 'b.dat', '1', 'SCANNED', 'a' * 64, '256', '["SH7058"]', '[]', 'LDR', '3', '{}', '5', '5', '4', ''],
                ['dat:' + 'c' * 64, 'dat', 'c' * 64, 'c.dat', '1', 'LOAD_REJECTED', '', '0', '[]', '[]', '', '0', '{}', '0', '0', '0', 'unrecognized container'],
                ['raw:' + 'd' * 64, 'raw', 'd' * 64, 'archive_member.bin', '1', 'SCANNED', 'e' * 64, '512', '["SH7058"]', '[]', '', '0', '{}', '0', '0', '0', '']
            ])
            inventory = root / 'file_inventory.tsv'
            write_tsv(inventory,
                      ['relative', 'extension', 'size_bytes', 'sha256', 'classification'],
                      [
                          ['a.dat', '.dat', '256', 'b' * 64, 'DIRECT_WORKBENCH_INPUT'],
                          ['b.dat', '.dat', '256', 'b' * 64, 'DIRECT_WORKBENCH_INPUT'],
                          ['c.dat', '.dat', '0', 'c' * 64, 'DIRECT_WORKBENCH_INPUT'],
                          ['archive.zip', '.zip', '1024', 'f' * 64, 'ZIP_PACKAGE'],
                          ['notes.txt', '.txt', '12', '', 'ANCILLARY_OR_UNSUPPORTED']
                      ])
            args = Namespace(
                rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None,
                scan_inventory=None, catalogue_dir=None, dat_scan_index=str(dat),
                base_table_objects=None, reference_index=None,
                mass_scan_results=str(mass), mass_file_inventory=str(inventory),
                out_dir=str(root / 'out'))
            summary = idx.build_index(args)
            self.assertEqual(summary['historical_mass_scan_result_rows'], 4)
            self.assertEqual(summary['historical_mass_scan_scanned_rows'], 3)
            self.assertEqual(summary['historical_mass_scan_load_rejected_rows'], 1)
            self.assertEqual(summary['historical_mass_scan_unique_input_hashes'], 3)
            self.assertEqual(summary['historical_mass_scan_unique_decoded_images'], 2)
            self.assertEqual(summary['historical_mass_scan_exact_file_sha_match_result_rows'], 3)
            self.assertEqual(summary['historical_mass_scan_unmatched_file_sha_result_rows'], 1)
            self.assertEqual(summary['original_file_inventory_rows'], 5)
            self.assertEqual(summary['mass_scan_exact_sha256_link_groups'], 2)
            self.assertEqual(summary['mass_scan_exact_sha256_pair_relations'], 5)
            self.assertEqual(summary['mass_scan_inventory_only_sha256_rows'], 1)
            mass_out = idx.read_tsv(Path(args.out_dir) / 'nissan_historical_mass_scan_results.tsv')
            self.assertEqual(len(mass_out), 4)
            self.assertEqual(sum(1 for row in mass_out if row['detailed_positive_431_match'] == 'YES'), 2)
            self.assertTrue(all(row['image_id'] for row in mass_out if row['status'] == 'SCANNED'))
            self.assertEqual(next(row for row in mass_out if row['status'] == 'LOAD_REJECTED')['image_id'], '')
            inventory_out = idx.read_tsv(Path(args.out_dir) / 'nissan_original_file_inventory.tsv')
            self.assertEqual(len(inventory_out), 5)
            links = idx.read_tsv(Path(args.out_dir) / 'nissan_mass_scan_input_hash_links.tsv')
            b_link = next(row for row in links if row['input_sha256'] == 'b' * 64)
            self.assertEqual(b_link['join_status'], 'EXACT_SHA256_MATCH')
            self.assertEqual(b_link['scan_result_row_count'], '2')
            self.assertEqual(b_link['file_inventory_row_count'], '2')
            self.assertEqual(b_link['sha256_pair_count'], '4')
            d_link = next(row for row in links if row['input_sha256'] == 'd' * 64)
            self.assertEqual(d_link['join_status'], 'MASS_SCAN_ONLY')
            f_link = next(row for row in links if row['input_sha256'] == 'f' * 64)
            self.assertEqual(f_link['join_status'], 'INVENTORY_ONLY')
            scan_sources = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_scan_sources.tsv')
            self.assertEqual(sum(1 for row in scan_sources if row['dataset'] == 'historical_mass_scan'), 4)
            images = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_image_index.tsv')
            a_image = next(row for row in images if row['decoded_rom_sha256'] == 'a' * 64)
            self.assertEqual(a_image['cpu_tags'], 'SH7058')
            self.assertIn('a.dat', a_image['source_paths'])
            self.assertIn('b.dat', a_image['source_paths'])


class XmlPayloadCrosswalkTests(unittest.TestCase):
    """WO70049: exact payload hash + byte length is the only exact join key."""

    def _payload(self, **overrides):
        payload = {
            'doc_id': 'DOC:XML', 'source_path': 'EVIDENCE/defs.xml', 'archive_member': '',
            'source_sha256': 'f' * 64, 'rom_base': '', 'inherited_from': [],
            'xml_ecuid': 'FID00001', 'xmlid': 'XML_ONE', 'table_index': 0,
            'identity_link_status': 'LINKED_EXACT_FID',
            'identity_match_basis': 'EXACT_XML_CASEID_EQUALS_DECODED_ROM_FID',
            'table_name': 'Crosswalk Table', 'table_category': 'TEST', 'table_type': '2D',
            'storageaddress_raw': '0x01000', 'storageaddress': 0x1000,
            'storageaddress_hex': '0x01000', 'storagetype_raw': 'uint8',
            'storagetype_normalized': 'uint8', 'element_type': 'uint8',
            'element_width_bytes': 1, 'byte_order': 'byte', 'sizex': 4, 'sizey': 1,
            'scaling': '', 'scaling_units': '', 'scaling_expression': '',
            'axis_storage_signature': 'uint8;', 'axis_details_json': '[]',
            'linked_fid': 'FID00001', 'linked_rom_id': 'ROMIMG:source',
            'linked_decoded_rom_sha256': '1' * 64, 'linked_container_sha256': 'c' * 64,
            'linked_source_path': 'EVIDENCE/donor.bin', 'extraction_disposition': 'EXTRACTED',
            'payload_sha256': 'a' * 64, 'byte_length': 4,
            'payload_match_key': 'a' * 64 + ':4', 'error': '',
        }
        payload.update(overrides)
        return payload

    def _observation(self, image_id, sha, address, payload_sha, *, dim1=4, dim2=1,
                     element_type='uint8', width=1, byte_order='byte', axis1='uint8', axis2=''):
        profile = {'decoded_rom_sha256': sha, 'fid_values': ['FID00001'], 'source_paths': ['EVIDENCE/' + image_id]}
        row = {
            'address': address, 'source_path': 'EVIDENCE/' + image_id,
            'primary_fid': 'FID00001', 'dim1': dim1, 'dim2': dim2,
            'element_type': element_type, 'element_width_bytes': width,
            'byte_order': byte_order, 'axis1_storage_type': axis1,
            'axis2_storage_type': axis2, 'payload_sha256': payload_sha,
            'byte_length': 4,
        }
        return (image_id, profile, row)

    def test_exact_payload_geometry_conflict_weak_and_placements_are_distinct(self):
        payload = self._payload()
        observations = [
            self._observation('img_a', 'b' * 64, 0x1000, 'a' * 64),
            self._observation('img_b', 'c' * 64, 0x2000, 'a' * 64,
                              dim1=2, dim2=2, element_type='uint16', width=2, byte_order='big_endian'),
            self._observation('img_c', 'd' * 64, 0x1000, 'e' * 64),
        ]
        rows, summary = idx.build_xml_payload_crosswalk(
            [payload], observations, component_by_image={'img_a': 'CANDIDATE_FAMILY:A'},
            target_sha256='b' * 64,
        )
        self.assertEqual(summary['exact_payload_placement_rows'], 3)
        self.assertEqual(summary['rows_by_classification']['EXACT_PAYLOAD_AND_GEOMETRY_MATCH'], 1)
        self.assertEqual(summary['rows_by_classification']['EXACT_PAYLOAD_GEOMETRY_OR_REPRESENTATION_CONFLICT'], 1)
        self.assertEqual(summary['rows_by_classification']['SAME_ADDRESS_ONLY_WEAK'], 1)
        self.assertEqual(summary['pinned_target_counterpart_rows'], 1)
        exact = next(r for r in rows if r['classification'] == 'EXACT_PAYLOAD_AND_GEOMETRY_MATCH')
        self.assertEqual(exact['counterpart_address_hex'], '0x01000')
        self.assertEqual(exact['counterpart_decoded_rom_sha256'], 'b' * 64)
        self.assertEqual(exact['counterpart_target_role'], 'EL19A_TARGET_COUNTERPART_PINNED')
        self.assertEqual(exact['target_identity_basis'], 'pinned_decoded_rom_sha256')
        self.assertEqual(exact['counterpart_candidate_component_id'], 'CANDIDATE_FAMILY:A')
        conflict = next(r for r in rows if r['classification'] == 'EXACT_PAYLOAD_GEOMETRY_OR_REPRESENTATION_CONFLICT')
        self.assertEqual(conflict['counterpart_address_hex'], '0x02000')
        self.assertIn('CONFLICT:', conflict['geometry_compatibility'])
        weak = next(r for r in rows if r['classification'] == 'SAME_ADDRESS_ONLY_WEAK')
        self.assertEqual(weak['counterpart_payload_sha256'], 'e' * 64)
        self.assertNotEqual(weak['counterpart_payload_sha256'], payload['payload_sha256'])

    def test_full_document_identity_denominator_survives_zero_table_docs(self):
        payload = self._payload()
        rows, summary = idx.build_xml_payload_crosswalk(
            [payload],
            [self._observation('img_a', 'b' * 64, 0x1000, 'a' * 64)],
            component_by_image={'img_a': 'CANDIDATE_FAMILY:A'},
            target_sha256='b' * 64,
            identity_binding_summary={
                'docs_total': 319,
                'docs_linked_exact_fid': 234,
                'docs_unlinked_xml_identity': 85,
                'linked_candidate_images': 428,
                'decoded_roms_with_fid': 140,
                'docs_by_match_basis': {
                    'EXACT_XML_CASEID_EQUALS_DECODED_ROM_FID': 135,
                    'EXACT_XML_HWID_EQUALS_DECODED_ROM_FID': 99,
                    'NO_EXACT_DECODED_ROM_FID': 81,
                    'ABSENT_XML_ECUID': 4,
                },
            },
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(summary['docs_total'], 319)
        self.assertEqual(summary['docs_linked_exact_fid'], 234)
        self.assertEqual(summary['docs_unlinked_xml_identity'], 85)
        self.assertEqual(summary['linked_candidate_images'], 428)
        self.assertEqual(summary['table_bearing_docs'], 1)
        self.assertEqual(summary['table_bearing_exact_fid_docs'], 1)

    def test_no_exact_match_unlinked_and_unsupported_keep_explicit_dispositions(self):
        records = [
            self._payload(payload_sha256='z' * 64, payload_match_key='z' * 64 + ':4'),
            self._payload(extraction_disposition='UNLINKED_XML_IDENTITY', payload_sha256='', byte_length=None,
                          payload_match_key='', identity_link_status='UNLINKED_XML_IDENTITY'),
            self._payload(extraction_disposition='UNSUPPORTED_STORAGE_TYPE', storagetype_raw='bloblist',
                          payload_sha256='', byte_length=None, payload_match_key=''),
        ]
        rows, summary = idx.build_xml_payload_crosswalk(records, [])
        classes = summary['rows_by_classification']
        self.assertEqual(classes['NO_EXACT_SCAN_PAYLOAD_MATCH'], 1)
        self.assertEqual(classes['UNLINKED_XML_IDENTITY'], 1)
        self.assertEqual(classes['UNSUPPORTED_OR_INCOMPLETE_XML_TABLE'], 1)
        self.assertTrue(all(r['counterpart_decoded_rom_sha256'] == '' for r in rows))
        self.assertTrue(all(r['is_target_proof'] is False for r in rows))

    def test_build_index_writes_additive_crosswalk_tsv_from_reference_index(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            write_tsv(cross, ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine'], [])
            ref = root / 'ref.json'
            ref.write_text(json.dumps({
                'schema': 'sh705x-ref-index-v1',
                'xml_table_payload': {'records': [self._payload()]},
                'lookups': {},
            }), encoding='utf-8')
            args = Namespace(
                rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None,
                scan_inventory=None, catalogue_dir=None, dat_scan_index=None,
                base_table_objects=None, reference_index=str(ref),
                target_decoded_sha256='b' * 64, out_dir=str(root / 'out'))
            summary = idx.build_index(args)
            self.assertEqual(summary['xml_crosswalk_schema'], idx.XML_CROSSWALK_SCHEMA)
            self.assertEqual(summary['xml_table_payload_crosswalk_rows'], 1)
            xw_summary = summary['xml_table_payload_crosswalk_summary']
            self.assertEqual(xw_summary['docs_total'], 1)
            self.assertEqual(xw_summary['docs_linked_exact_fid'], 1)
            self.assertEqual(xw_summary['linked_candidate_images'], 1)
            tsv_path = Path(args.out_dir) / 'nissan_xml_table_payload_crosswalk.tsv.gz'
            self.assertTrue(tsv_path.is_file())
            self.assertEqual(summary['xml_table_payload_crosswalk_export']['sha256'], idx.sha256_file(tsv_path))
            with gzip.open(tsv_path, 'rt', encoding='utf-8-sig', newline='') as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual(len(rows), 1)
            self.assertEqual(list(rows[0].keys()), idx.XML_CROSSWALK_FIELDS)
            self.assertEqual(rows[0]['classification'], 'NO_EXACT_SCAN_PAYLOAD_MATCH')
            self.assertEqual(rows[0]['target_identity_basis'], 'not_pinned_to_el19a')
            index_doc = json.loads((Path(args.out_dir) / 'nissan_rom_family_index.json').read_text(encoding='utf-8'))
            pointer = index_doc['xml_table_payload_crosswalk']
            self.assertNotIsInstance(pointer, list)
            self.assertEqual(pointer['path'], 'nissan_xml_table_payload_crosswalk.tsv.gz')
            self.assertEqual(pointer['row_count'], 1)
            self.assertEqual(pointer['sha256'], summary['xml_table_payload_crosswalk_export']['sha256'])


class DeterministicCrosswalkGzipTests(unittest.TestCase):
    def test_tsv_gzip_output_is_reproducible(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rows = [["XW:1", "EXACT_PAYLOAD_AND_GEOMETRY_MATCH", "FALSE"],
                    ["XW:2", "UNLINKED_XML_IDENTITY", "FALSE"]]
            first = root / "one.tsv.gz"
            second = root / "two.tsv.gz"
            a = idx.write_tsv_gzip(first, ["crosswalk_id", "classification", "is_target_proof"], rows)
            b = idx.write_tsv_gzip(second, ["crosswalk_id", "classification", "is_target_proof"], rows)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(a["sha256"], b["sha256"])
            self.assertEqual(a["compression"], "gzip_mtime_0_fixed_filename_level_1")
            with gzip.open(first, "rt", encoding="utf-8", newline="") as stream:
                decoded = list(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual(len(decoded), 2)
            self.assertEqual(decoded[0]["crosswalk_id"], "XW:1")

class RunnerLooseM4rInputTests(unittest.TestCase):
    """WO70049 additions must register the loose M4R packages by exact path."""

    def test_runner_defaults_include_loose_m4r_a2ls_and_states(self):
        import run_nissan_rom_family_index as runner

        self.assertIn('EVIDENCE/renault new/m4r/RD9A0200_INV.A2L', runner.DEFAULT_A2L)
        self.assertIn('EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L', runner.DEFAULT_A2L)
        expected_pairs = {
            'EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L:EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP',
            'EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L:EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19',
            'EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L:EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS_carti_RR.s19',
            'EVIDENCE/renault new/m4r/RD9A0200_INV.A2L:EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19',
        }
        self.assertTrue(expected_pairs.issubset(set(runner.DEFAULT_EMS3110_PAIRS)))
        self.assertEqual(runner.M4R_PACKAGE_DIR.as_posix(), 'EVIDENCE/renault new/m4r')

    def test_scan_directory_supports_winols_sh705x_ols(self):
        import struct
        import run_nissan_rom_family_index as runner

        self.assertIn('.ols', runner.SUPPORTED)
        img = bytearray([0xFF] * 0x80000)
        struct.pack_into('>2I', img, 0, 0x00000400, 0xFFFFB000)
        loader_tag = b'LOADER80\x00\x00DATABASE\x00SH7058'
        img[0x00100:0x00100 + len(loader_tag)] = loader_tag
        fid_hdr = b'1SYNTH00\x00\x00DATABASE\x00SH705822N'
        img[0x08300:0x08300 + len(fid_hdr)] = fid_hdr
        winols_hdr = b'\x0b\x00\x00\x00WinOLS File\x00\x2f\x01\x00\x00' + b'Nissan\x00SH705822N\x00' + (b'\x00' * 64)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            scan_dir = root / 'roms'
            out_dir = root / 'out'
            scan_dir.mkdir()
            (scan_dir / 'gtr_synth.ols').write_bytes(winols_hdr + bytes(img))
            inv_path = runner.scan_directory(scan_dir, out_dir)
            with inv_path.open('r', encoding='utf-8', newline='') as f:
                rows = list(csv.DictReader(f, delimiter='\t'))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['status'], 'SCAN_OK')
            self.assertEqual(rows[0]['fid'], '1SYNTH00')
            self.assertEqual(rows[0]['loader'], 'LOADER80')


class PublishableJsonProjectionTests(unittest.TestCase):
    def test_query_uses_query_level_relationships_and_tsv_pointer(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            index_path = root / 'index.json'
            doc = {
                'schema': idx.SCHEMA,
                'summary': {},
                'master_rom_codes': [],
                'identifiers': [{'image_id': 'IMG1', 'normalized_identifier': 'CODE1'}],
                'images': [{'image_id': 'IMG1', 'decoded_rom_sha256': 'abc'}],
                'relationships': [{
                    'image_a': 'IMG1',
                    'image_b': 'IMG2',
                    'relationship_types': ['IDENTICAL_CODE_REGION_HASH'],
                    'relationship_score': 1.0,
                    'evidence_boundary': 'DONOR_EVIDENCE_ONLY',
                }],
                'relationships_detail': {
                    'path': 'nissan_rom_family_relationships.tsv',
                    'row_count': 1,
                    'note': 'Full evidence fields live in the companion TSV.',
                },
            }
            index_path.write_text(json.dumps(doc), encoding='utf-8')
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = idx.cmd_query(Namespace(index=str(index_path), rom_code='CODE1', fid='', sha256=''))
            self.assertEqual(rc, 0)
            result = json.loads(stdout.getvalue())
            self.assertEqual(result['family_relationships'][0]['image_a'], 'IMG1')
            self.assertEqual(result['family_relationships'][0]['evidence_boundary'], 'DONOR_EVIDENCE_ONLY')
            self.assertEqual(doc['relationships_detail']['path'], 'nissan_rom_family_relationships.tsv')


class FullGeometryObjectExportTests(unittest.TestCase):
    def test_export_is_deterministic_and_preserves_distinct_placements(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = "a" * 64
            donor = "b" * 64
            profile_target = {
                "decoded_rom_sha256": target,
                "fid_values": ["8CMCKRN5"],
                "cpu_tags": ["SH7058"],
                "rom_size_bytes": 1048576,
                "source_paths": ["EVIDENCE/VERSA f501.bin"],
            }
            profile_donor = {
                "decoded_rom_sha256": donor,
                "fid_values": ["DONOR01"],
                "cpu_tags": ["SH7058"],
                "rom_size_bytes": 1048576,
                "source_paths": ["EVIDENCE/donor.bin"],
            }
            row_a = {
                "address": 0x1000, "end_exclusive": 0x1004, "byte_length": 4,
                "kind": "3D_AXIS", "element_type": "uint8",
                "element_width_bytes": 1, "byte_order": "byte",
                "dim1": 4, "dim2": 1, "payload_sha256": "c" * 64,
                "source": "target_register", "source_path": "target.bin",
            }
            row_b = dict(row_a)
            row_b.update({"address": 0x1100, "end_exclusive": 0x1104, "source_path": "target.bin"})
            # Same address, different geometry variant: preserve it as another observation.
            row_c = dict(row_a)
            row_c.update({"dim1": 2, "dim2": 2, "payload_sha256": "d" * 64})
            observations = [
                ("ROMIMG:" + target[:16], profile_target, row_a),
                ("ROMIMG:" + target[:16], profile_target, row_b),
                ("ROMIMG:" + target[:16], profile_target, row_c),
                ("ROMIMG:" + donor[:16], profile_donor, row_a),
            ]
            components = {"ROMIMG:" + target[:16]: "CANDIDATE_FAMILY:T", "ROMIMG:" + donor[:16]: "CANDIDATE_FAMILY:D"}
            first = root / "first.tsv.gz"
            second = root / "second.tsv.gz"
            s1 = idx.write_full_geometry_objects(first, observations, components)
            s2 = idx.write_full_geometry_objects(second, observations, components)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(s1["sha256"], s2["sha256"])
            self.assertEqual(s1["schema"], "nissan-rom-full-geometry-table-objects-v1")
            self.assertEqual(s1["rows"], 4)
            self.assertEqual(s1["unique_images"], 2)
            with gzip.open(first, "rt", encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual(len(rows), 4)
            self.assertEqual({r["image_id"] for r in rows}, {"ROMIMG:" + target[:16], "ROMIMG:" + donor[:16]})
            self.assertEqual(sum(1 for r in rows if r["address"] == "4096"), 3)
            self.assertEqual(rows[0]["candidate_component_id"], "CANDIDATE_FAMILY:T")
            self.assertEqual(rows[0]["rom_sha256"], target)
            self.assertEqual(rows[0]["primary_fid"], "8CMCKRN5")
            self.assertIn("payload_sha256", rows[0])


    def test_full_geometry_export_normalizes_image_id_whitespace(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sha = "a" * 64
            profile = {
                "decoded_rom_sha256": sha,
                "fid_values": ["8CMCKRN5"],
                "cpu_tags": ["SH7058"],
                "rom_size_bytes": 1048576,
                "source_paths": ["target.bin"],
            }
            row = {
                "address": 0x1000, "end_exclusive": 0x1004, "byte_length": 4,
                "kind": "3D_AXIS", "element_type": "uint8",
                "element_width_bytes": 1, "byte_order": "byte",
                "dim1": 4, "dim2": 1, "payload_sha256": "c" * 64,
                "source": "target_register", "source_path": "target.bin",
            }
            observations = [
                ("ROMIMG:" + sha[:16], profile, row),
                (" ROMIMG:" + sha[:16] + " ", profile, dict(row, address=0x1100)),
            ]
            out = root / "normalized.tsv.gz"
            summary = idx.write_full_geometry_objects(
                out, observations, {" ROMIMG:" + sha[:16] + " ": "CANDIDATE_FAMILY:T"}
            )
            self.assertEqual(summary["unique_images"], 1)
            with gzip.open(out, "rt", encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual({r["image_id"] for r in rows}, {"ROMIMG:" + sha[:16]})
            self.assertTrue(all(r["candidate_component_id"] == "CANDIDATE_FAMILY:T" for r in rows))



def _lineage_profile(role="lineage_candidate", cohort="SYNTH", functions=None,
                     helper_sigs=None, opcode=None, branch=None, call_degree=None):
    functions = functions or []
    helper_sigs = helper_sigs or {}
    opcode = opcode or {}
    branch = branch or {}
    call_degree = call_degree or {}
    return {
        "source_path": "synthetic.bin",
        "role": role,
        "cohort_label": cohort,
        "decoded_rom_sha256": "0" * 64,
        "sha_pin_verified": True,
        "rom_size_bytes": 1048576,
        "fid": "",
        "fid_cpu": "",
        "loader_tag": "",
        "helper_count": sum(helper_sigs.values()),
        "helper_signatures": helper_sigs,
        "function_count": len(functions),
        "aggregated_opcode_histogram": opcode,
        "aggregated_branch_counts": branch,
        "call_degree_histogram": call_degree,
        "referenced_constant_count": 0,
        "referenced_constants": [],
        "functions": functions,
    }


class FunctionLineageTests(unittest.TestCase):
    """WO70100 mr18-function-lineage-v1: threshold and false-positive policy."""

    @staticmethod
    def _func(shape, insn_count=200, call_degree=2):
        return {
            "func_hex": "0x00000", "end_pc_hex": "0x00000",
            "byte_length": insn_count * 2, "insn_count": insn_count,
            "code_shape_sha256": shape, "opcode_histogram": {"6": insn_count // 2, "E": insn_count // 2},
            "branch_counts": {"bra": 2, "bsr": call_degree, "jsr": 0, "cond": 4, "rts": 1},
            "call_degree": call_degree, "gbr_base_count": 0, "cal_ref_count": 0,
        }

    def test_identical_bodies_classify_strong(self):
        shapes = [f"sha{i:064x}" for i in range(60)]
        a = _lineage_profile(cohort="A", functions=[self._func(s) for s in shapes],
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100},
                             call_degree={"2": 60})
        b = _lineage_profile(cohort="B", functions=[self._func(s) for s in shapes],
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100},
                             call_degree={"2": 60})
        pair = idx._compare_lineage_images(a, b)
        self.assertEqual(pair["classification"], "STRONG_FUNCTION_LINEAGE_LEAD")
        self.assertEqual(pair["shared_function_body_hashes"], 60)
        # Uncertainty reflects coverage: 60 synthetic functions is the HIGH band.
        self.assertEqual(pair["uncertainty"], "HIGH")

    def test_common_prologue_only_is_not_a_lineage_lead(self):
        # Two unrelated images sharing only one tiny (<12 insn) prologue-like function.
        prologue = "sha" + "0" * 61 + "1"
        a = _lineage_profile(cohort="A",
                             functions=[self._func(prologue, insn_count=8)] + [self._func(f"sha{i:063x}a" + "a") for i in range(40)],
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100}, call_degree={"2": 40})
        b = _lineage_profile(cohort="B",
                             functions=[self._func(prologue, insn_count=8)] + [self._func(f"sha{i:063x}b" + "b") for i in range(40)],
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100}, call_degree={"2": 40})
        pair = idx._compare_lineage_images(a, b)
        self.assertEqual(pair["shared_function_body_hashes"], 1)
        self.assertEqual(pair["shared_small_function_hashes"], 1)
        self.assertNotIn(pair["classification"],
                         ("STRONG_FUNCTION_LINEAGE_LEAD", "MODERATE_FUNCTION_LINEAGE_LEAD"))

    def test_single_copied_helper_signature_is_not_a_lineage_lead(self):
        a = _lineage_profile(cohort="A", functions=[self._func(f"sha{i:063x}a" + "a") for i in range(40)],
                             helper_sigs={"3D_AXIS|uint8|16x16": 1},
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100}, call_degree={"2": 40})
        b = _lineage_profile(cohort="B", functions=[self._func(f"sha{i:063x}b" + "b") for i in range(40)],
                             helper_sigs={"3D_AXIS|uint8|16x16": 1},
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100}, call_degree={"2": 40})
        pair = idx._compare_lineage_images(a, b)
        self.assertEqual(pair["helper_signature_jaccard"], 1.0)
        self.assertEqual(pair["shared_function_body_hashes"], 0)
        self.assertNotIn(pair["classification"],
                         ("STRONG_FUNCTION_LINEAGE_LEAD", "MODERATE_FUNCTION_LINEAGE_LEAD"))

    def test_opcode_mix_alone_is_not_a_lineage_lead(self):
        # Same-architecture opcode mixes are near-identical; body sets must not be.
        a = _lineage_profile(cohort="A", functions=[self._func(f"sha{i:063x}a" + "a") for i in range(40)],
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100}, call_degree={"2": 40})
        b = _lineage_profile(cohort="B", functions=[self._func(f"sha{i:063x}b" + "b") for i in range(40)],
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100}, call_degree={"2": 40})
        pair = idx._compare_lineage_images(a, b)
        self.assertGreater(pair["opcode_profile_cosine"], 0.99)
        self.assertEqual(pair["shared_function_body_hashes"], 0)
        self.assertEqual(pair["classification"], "NO_SUPPORTED_FUNCTION_RELATIONSHIP")

    def test_noise_floor_downgrade_keeps_strong_and_drops_background(self):
        # A lineage pair above the negative-control noise floor keeps its lead; a
        # pair whose shared-hash count does not exceed the floor is downgraded.
        shapes = [f"sha{i:064x}" for i in range(60)]
        strong = idx._compare_lineage_images(
            _lineage_profile(role="reference_target", cohort="A",
                             functions=[self._func(s) for s in shapes],
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100}, call_degree={"2": 60}),
            _lineage_profile(cohort="B", functions=[self._func(s) for s in shapes],
                             opcode={"6": 5000, "E": 5000}, branch={"bsr": 100}, call_degree={"2": 60}))
        self.assertEqual(strong["classification"], "STRONG_FUNCTION_LINEAGE_LEAD")
        control_pair = dict(strong)
        control_pair["role_a"] = "negative_control"
        control_pair["shared_function_body_hashes"] = 39
        lineage_pair = dict(strong)
        lineage_pair["shared_function_body_hashes"] = 31
        lineage_pair["classification"] = "MODERATE_FUNCTION_LINEAGE_LEAD"
        background_pair = dict(strong)
        background_pair["role_a"] = "lineage_candidate"
        background_pair["role_b"] = "lineage_candidate"
        background_pair["shared_function_body_hashes"] = 20
        background_pair["classification"] = "MODERATE_FUNCTION_LINEAGE_LEAD"
        pairs = [control_pair, lineage_pair, background_pair]
        floor = idx._apply_noise_floor_baseline(pairs)
        self.assertEqual(floor, 39)
        # Control pair itself is never reclassified by the baseline.
        self.assertEqual(control_pair["classification"], "STRONG_FUNCTION_LINEAGE_LEAD")
        self.assertEqual(control_pair["baseline_downgrade_applied"], "false")
        # Lineage pair below the floor is downgraded with its prior class retained.
        self.assertEqual(lineage_pair["classification"], "NO_SUPPORTED_FUNCTION_RELATIONSHIP")
        self.assertEqual(lineage_pair["pre_baseline_classification"], "MODERATE_FUNCTION_LINEAGE_LEAD")
        self.assertEqual(lineage_pair["baseline_downgrade_applied"], "true")
        self.assertEqual(background_pair["classification"], "NO_SUPPORTED_FUNCTION_RELATIONSHIP")
        self.assertEqual(background_pair["baseline_downgrade_applied"], "true")

class NissanRomEcuPartNumberJoinTests(unittest.TestCase):
    """WO70120: exact ECU part-number (23710 + ROM code) join coverage."""

    def _cross(self, root):
        cross = root / 'cross.tsv'
        write_tsv(cross, ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine'],
                  [['CD100', 'CD100', 'NO', 'CD102', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2'],
                   ['CD102', 'CD102', 'YES', 'CD102', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2']])
        return cross

    def test_ecu_part_number_exact_join_is_not_filename_token(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = self._cross(root)
            inv = root / 'scan.tsv'
            write_tsv(inv, ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error'],
                      [['folder/23710CD100.dat', '23710CD100.dat', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', '']])
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None,
                             scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None,
                             base_table_objects=None, reference_index=None, out_dir=str(root / 'out'))
            idx.build_index(args)
            links = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_identifier_links.tsv')
            code = [r for r in links if r['identifier_namespace'] == 'UPREV_ROM_CODE']
            self.assertEqual(len(code), 1)
            self.assertEqual(code[0]['identifier'], 'CD100')
            self.assertEqual(code[0]['link_status'], 'EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER')
            self.assertEqual(code[0]['link_basis'], 'ecu_part_number_23710_prefix')
            self.assertEqual(code[0]['vehicle_year'], '2003')
            # year comes from catalogue row, never from filename/ROM suffix
            images = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_image_index.tsv')
            self.assertEqual(images[0]['catalogue_vehicle_years'], '2003')
            self.assertEqual(images[0]['observed_rom_codes'], 'CD100')

    def test_ecu_part_number_does_not_join_unknown_suffix(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = self._cross(root)
            inv = root / 'scan.tsv'
            write_tsv(inv, ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error'],
                      [['folder/23710ZZZZZ.dat', '23710ZZZZZ.dat', '100', 'c1', 'a' * 64, '100', 'SH7058', '', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', '']])
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None,
                             scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None,
                             base_table_objects=None, reference_index=None, out_dir=str(root / 'out'))
            idx.build_index(args)
            links = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_identifier_links.tsv')
            code = [r for r in links if r['identifier_namespace'] == 'UPREV_ROM_CODE']
            self.assertEqual(code, [])

    def test_ecu_part_number_multi_match_preserves_all_aliases(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = self._cross(root)
            inv = root / 'scan.tsv'
            write_tsv(inv, ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error'],
                      [['folder/23710CD100.dat', '23710CD100.dat', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', ''],
                       ['folder/23710CD102.dat', '23710CD102.dat', '100', 'c2', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'DECODED_IMAGE_DUPLICATE', '', '']])
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None,
                             scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None,
                             base_table_objects=None, reference_index=None, out_dir=str(root / 'out'))
            idx.build_index(args)
            links = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_identifier_links.tsv')
            code_ids = sorted({r['identifier'] for r in links if r['identifier_namespace'] == 'UPREV_ROM_CODE'})
            self.assertEqual(code_ids, ['CD100', 'CD102'])
            # neither alias selected by row order; both survive
            self.assertEqual(len([r for r in links if r['identifier_namespace'] == 'UPREV_ROM_CODE']), 2)

    def test_combined_filename_and_part_number_keeps_direct_status(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cross = root / 'cross.tsv'
            # code embedded both as bare token and as 23710-prefixed part number
            write_tsv(cross, ['ROM_ID_Normalized', 'ROM_ID_AsListed', 'IsMasterROM', 'MasterROM_ID', 'Model', 'Make', 'VehicleYear', 'EngineCode', 'Transmission', 'SourceLine'],
                      [['CD100', 'CD100', 'YES', 'CD100', '350Z', 'Nissan', '2003', 'VQ35DE', 'AT', '2']])
            inv = root / 'scan.tsv'
            write_tsv(inv, ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error'],
                      [['folder/CD100_23710CD100.bin', 'CD100_23710CD100.bin', '100', 'c1', 'a' * 64, '100', 'SH7058', 'FID00001', 'LOADER80', '1', '4', '4', '2', 'SCAN_OK', '', '']])
            args = Namespace(rom_id_crosswalk=str(cross), vehicle_catalog=None, ecu_fid_catalog=None,
                             scan_inventory=str(inv), catalogue_dir=None, dat_scan_index=None,
                             base_table_objects=None, reference_index=None, out_dir=str(root / 'out'))
            idx.build_index(args)
            links = idx.read_tsv(Path(args.out_dir) / 'nissan_rom_identifier_links.tsv')
            code = [r for r in links if r['identifier_namespace'] == 'UPREV_ROM_CODE']
            self.assertEqual(len(code), 1)
            self.assertEqual(code[0]['link_status'], 'EXACT_CATALOGUE_CODE_MATCH')
            self.assertIn('ecu_part_number_23710_prefix', code[0]['link_basis'])

if __name__ == '__main__':
    unittest.main()
