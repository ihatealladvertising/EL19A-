"""Run one reproducible ROM-folder scan batch, then build the master family index."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path
TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import nissan_sh705x_workbench as wb
import nissan_rom_family_index as family
from romraider_ref_index import main as ref_index_main
from sh705x_rom_loader import container_spec_exists, load_ems3110_cal_bytes, read_container_bytes
SUPPORTED = {'.bin', '.zip', '.s19', '.hex', '.dat', '.ols'}

DEFAULT_EXTRA_XML = [
    'EVIDENCE/CF48D.xml',
    'EVIDENCE/NissanDefinitions-master.zip',
    'EVIDENCE/NissanDefs-master(1).zip',
    'EVIDENCE/NissanDefs-master.zip',
]
DEFAULT_EXTRA_ROMS = [
    'EVIDENCE/Nissan GT-R R35 3.81  V6 BiTurbo DOHC Hitachi  1JF51A SH705822N 7KMOQSUW Original.ols',
    'EVIDENCE/renault new/ren.zip!DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.ols',
]
PINNED_EL19A_DECODED_SHA256 = 'bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a'
PINNED_EL19A_FID = '8CMCKRN5'
DEFAULT_TARGET_REGISTER = 'EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json'
PINNED_TARGET_PROVENANCE = [
    'CONTROL/WO70026.md',
    'FINDINGS/records/FND-000027.md',
]
M4R_PACKAGE_DIR = Path('EVIDENCE/renault new/m4r')
DEFAULT_A2L = [
    'EVIDENCE/side project/64811000p2_m.a2l',
    'EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/RFCC_2XHK19BDF1.a2l',
    'EVIDENCE/renault new/m4r/RD9A0200_INV.A2L',
    'EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L',
]
DEFAULT_EMS3110_PAIRS = [
    'EVIDENCE/renault new/m4r.zip!m4r712/RD96C000_INV.A2L:EVIDENCE/renault new/m4r.zip!m4r712/D96C002553_B_ED_BMS.ULP',
    'EVIDENCE/renault new/m4r.zip!m4r746/RD9A0200_INV.A2L:EVIDENCE/renault new/m4r.zip!m4r746/D9A0201653_DOSMOT.S19',
    'EVIDENCE/renault new/ren.zip!RD89C000_INV.a2l:EVIDENCE/renault new/ren.zip!Ori Renault Kangoo 1.6i 105cv    (CMD_obd_Ems3110).bin',
    'EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L:EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP',
    'EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L:EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19',
    'EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L:EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS_carti_RR.s19',
    'EVIDENCE/renault new/m4r/RD9A0200_INV.A2L:EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19',
]

EMS3110_EQUIVALENCE_GROUPS = {
    'm4r_2_baseline': {
        'canonical': 'EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP',
        'canonical_a2l': 'EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L',
        'equivalent': ['EVIDENCE/renault new/m4r.zip!m4r712/D96C002553_B_ED_BMS.ULP'],
        'subset': ['EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.s19'],
        'a2l_equivalent': ['EVIDENCE/renault new/m4r.zip!m4r712/RD96C000_INV.A2L'],
    },
    'm4r_2_ed_2': {
        'canonical': 'EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19',
        'equivalent': ['EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.hex'],
        'subset': [],
        'a2l_equivalent': [],
    },
    'm4r_2_carti_rr': {
        'canonical': 'EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS_carti_RR.s19',
        'equivalent': ['EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS_carti_RR.hex'],
        'subset': [],
        'a2l_equivalent': [],
    },
    'm4r_root_dosmot': {
        'canonical': 'EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19',
        'canonical_a2l': 'EVIDENCE/renault new/m4r/RD9A0200_INV.A2L',
        'equivalent': [
            'EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.hex',
            'EVIDENCE/renault new/m4r.zip!m4r746/D9A0201653_DOSMOT.S19',
        ],
        'subset': [],
        'a2l_equivalent': ['EVIDENCE/renault new/m4r.zip!m4r746/RD9A0200_INV.A2L'],
    },
}

def _dedup_existing_specs(specs):
    seen = set()
    out = []
    for raw in specs:
        if not raw or raw in seen or not container_spec_exists(raw):
            continue
        seen.add(raw)
        out.append(raw)
    return out

def _dedup_existing_pairs(pairs):
    seen = set()
    out = []
    for raw in pairs:
        if not raw or raw in seen:
            continue
        if ':' in raw:
            a2l_s, cal_s = raw.split(':', 1)
            if not container_spec_exists(a2l_s) or (cal_s and not container_spec_exists(cal_s)):
                continue
        elif not container_spec_exists(raw):
            continue
        seen.add(raw)
        out.append(raw)
    return out

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

REPO_ROOT = Path(__file__).resolve().parents[1]

def git_output(*args: str) -> str:
    try:
        out = subprocess.check_output(['git', *args], cwd=REPO_ROOT, stderr=subprocess.DEVNULL)
        return out.decode('ascii', 'replace').strip()
    except Exception:
        return ''

def git_blob_sha256(path: Path) -> str:
    """Return the Git blob SHA for a consumed file, or '' when unavailable."""
    return git_output('hash-object', '--', str(path))

def file_pin(path: Path) -> dict:
    resolved = Path(path)
    pin = {'path': str(path), 'exists': resolved.exists()}
    if not resolved.exists():
        return pin
    pin.update({'sha256': sha256_file(resolved), 'bytes': resolved.stat().st_size,
                'git_blob_sha256': git_blob_sha256(resolved)})
    return pin

def container_source_path(spec: str) -> Path:
    """Resolve a workbench spec to its physical container file for pinning."""
    return Path(str(spec).split('!', 1)[0].split(':', 1)[0])

def pin_specs(specs) -> dict:
    pins = {}
    for spec in specs or []:
        if not spec:
            continue
        path = container_source_path(spec)
        key = str(path)
        if key not in pins:
            pins[key] = file_pin(path)
            pins[key]['specimens'] = []
        pins[key]['specimens'].append(str(spec))
    return pins

def m4r_package_pins() -> dict:
    """Pin every file in the explicit loose M4R EMS3110 package, including ancillary files."""
    pins = {}
    if M4R_PACKAGE_DIR.exists():
        for path in sorted(p for p in M4R_PACKAGE_DIR.rglob('*') if p.is_file()):
            pins[str(path)] = file_pin(path)
    return pins


def ems3110_image_pins(reference_index: str) -> dict:
    """Record decoded-image provenance for every isolated EMS3110 bucket."""
    path = Path(reference_index)
    if not path.exists():
        return {}
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return {}
    pins = {}
    for bucket in (doc.get('cross_arch_references', {}) or {}).get('buckets', []) or []:
        prov = bucket.get('source_provenance') or {}
        key = str(prov.get('cal_source_path') or bucket.get('cal_label') or bucket.get('source_id') or '')
        if not key:
            continue
        pins[key] = {
            'a2l_source_path': prov.get('a2l_source_path', ''),
            'a2l_source_sha256': prov.get('a2l_source_sha256', ''),
            'cal_source_path': prov.get('cal_source_path', ''),
            'cal_container_sha256': prov.get('cal_container_sha256', ''),
            'decoded_image_sha256': prov.get('decoded_image_sha256', ''),
            'decoded_format': prov.get('decoded_format', ''),
            'decoded_record_count': prov.get('decoded_record_count'),
            'duplicate_source_refs': bucket.get('duplicate_source_refs', []),
        }
    return pins


def ems3110_format_equivalences() -> dict:
    """Re-decode loose/archived M4R sources and record additive format equivalence checks."""
    raw_cache = {}
    decoded_cache = {}

    def source_pin(spec: str) -> dict:
        if spec not in raw_cache:
            raw, label = read_container_bytes(spec)
            raw_cache[spec] = (raw, label)
        raw, label = raw_cache[spec]
        return {
            'source_path': spec,
            'source_label': label,
            'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest(),
        }

    def decoded(spec: str):
        if spec not in decoded_cache:
            raw, _label = read_container_bytes(spec)
            image, meta = load_ems3110_cal_bytes(raw)
            decoded_cache[spec] = (image, {
                'decoded_image_sha256': hashlib.sha256(image).hexdigest(),
                'decoded_format': meta.get('format', ''),
                'decoded_record_count': meta.get('record_count'),
            })
        return decoded_cache[spec]

    result = {}
    for name, group in EMS3110_EQUIVALENCE_GROUPS.items():
        canonical_spec = group['canonical']
        canonical_image, canonical_meta = decoded(canonical_spec)
        equivalent_sources = []
        for spec in group['equivalent']:
            image, meta = decoded(spec)
            equal = image == canonical_image
            differing = 0 if equal else sum(1 for a, b in zip(image, canonical_image) if a != b)
            entry = source_pin(spec)
            entry.update(meta)
            entry.update({
                'relationship': 'DECODED_ADDRESS_DATA_EQUIVALENT' if equal else 'DECODED_IMAGE_DIVERGENT',
                'differing_decoded_bytes': differing,
                'added_as_independent_calibration_state': False,
            })
            equivalent_sources.append(entry)
        subset_sources = []
        for spec in group['subset']:
            image, meta = decoded(spec)
            subset = all(a == 0xFF or a == b for a, b in zip(image, canonical_image))
            differing = 0 if subset else sum(1 for a, b in zip(image, canonical_image) if a != b)
            entry = source_pin(spec)
            entry.update(meta)
            entry.update({
                'relationship': 'DECODED_REGIONAL_SUBSET_OF_CANONICAL' if subset else 'UNRESOLVED_RELATIONSHIP',
                'differing_decoded_bytes': differing,
                'added_as_independent_calibration_state': False,
            })
            subset_sources.append(entry)
        a2l_sources = []
        canonical_a2l_spec = group.get('canonical_a2l', '')
        canonical_a2l_raw = source_pin(canonical_a2l_spec) if canonical_a2l_spec else {'source_path': '', 'bytes': 0, 'sha256': ''}
        for spec in group['a2l_equivalent']:
            pin = source_pin(spec)
            pin.update({
                'relationship': 'BYTE_IDENTICAL_TO_CANONICAL_A2L' if pin['sha256'] == canonical_a2l_raw['sha256'] else 'A2L_BYTES_DIVERGENT',
                'canonical_a2l_path': canonical_a2l_spec,
                'canonical_a2l_sha256': canonical_a2l_raw['sha256'],
            })
            a2l_sources.append(pin)
        result[name] = {
            'canonical': dict(source_pin(canonical_spec), **canonical_meta),
            'canonical_a2l': canonical_a2l_raw,
            'equivalent_sources': equivalent_sources,
            'subset_sources': subset_sources,
            'a2l_equivalent_sources': a2l_sources,
            'added_as_independent_calibration_state': False,
        }
    result['non_calibration_inputs'] = {
        'EVIDENCE/renault new/m4r/1': {
            'classification': 'NON_CALIBRATION_ANCILLARY',
            'included_in_ems3110_pairs': False,
        },
        'EVIDENCE/renault new/m4r/m4r_2/1': {
            'classification': 'NON_CALIBRATION_ANCILLARY',
            'included_in_ems3110_pairs': False,
        },
    }
    return result


def extracted_rom_pins(reference_index: str) -> dict:
    """Pin every decoded ROM recorded by the generated reference index."""
    path = Path(reference_index)
    if not path.exists():
        return {}
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return {}
    pins = {}
    for rom in (doc.get('sources', {}) or {}).get('donor_roms', []) or []:
        sha = str(rom.get('decoded_rom_sha256') or '').strip().lower()
        if not sha:
            continue
        source = str(rom.get('path') or '')
        pins[sha] = {
            'decoded_rom_sha256': sha,
            'source_path': source,
            'container_sha256': str(rom.get('container_sha256') or ''),
            'fid': str(rom.get('fid') or ''),
            'container_file': file_pin(Path(source)) if source else {},
        }
    return dict(sorted(pins.items()))

def scan_directory(scan_dir: Path, out_dir: Path) -> Path:
    scan_out = out_dir / 'scans'
    scan_out.mkdir(parents=True, exist_ok=True)
    rows = []
    container_seen = {}
    decoded_seen = {}
    for path in sorted((p for p in scan_dir.rglob('*') if p.is_file())):
        rel = path.as_posix()
        if path.suffix.lower() not in SUPPORTED:
            rows.append({'path': rel, 'filename': path.name, 'bytes': path.stat().st_size, 'container_sha256': sha256_file(path), 'decoded_rom_sha256': '', 'decoded_size': '', 'cpu': '', 'fid': '', 'loader': '', 'helper_count': '', 'call_sites': '', 'resolved_calls': '', 'unique_tables': '', 'status': 'SKIPPED_UNSUPPORTED', 'catalogue_path': '', 'error': 'unsupported file extension; retained in source inventory but not passed to ROM loader'})
            continue
        try:
            container_sha = sha256_file(path)
            size = path.stat().st_size
            if container_sha in container_seen:
                prior = container_seen[container_sha]
                rows.append({'path': rel, 'filename': path.name, 'bytes': size, 'container_sha256': container_sha, 'decoded_rom_sha256': prior.get('decoded_rom_sha256', ''), 'decoded_size': prior.get('decoded_size', ''), 'cpu': prior.get('cpu', ''), 'fid': prior.get('fid', ''), 'loader': prior.get('loader', ''), 'helper_count': prior.get('helper_count', ''), 'call_sites': prior.get('call_sites', ''), 'resolved_calls': prior.get('resolved_calls', ''), 'unique_tables': prior.get('unique_tables', ''), 'status': 'EXACT_CONTAINER_DUPLICATE', 'catalogue_path': prior.get('catalogue_path', ''), 'error': ''})
                continue
            rom = wb.load_any_rom(path)
            fp = wb.rom_fingerprint(rom)
            sha = fp['sha256']
            meta = fp.get('nissan_meta') or {}
            base = {'path': rel, 'filename': path.name, 'bytes': size, 'container_sha256': container_sha, 'decoded_rom_sha256': sha, 'decoded_size': len(rom), 'cpu': ';'.join(fp.get('cpu_tags', [])), 'fid': meta.get('fid', ''), 'loader': meta.get('loader', ''), 'error': ''}
            if sha in decoded_seen:
                prior = decoded_seen[sha]
                base.update({'helper_count': prior.get('helper_count', ''), 'call_sites': prior.get('call_sites', ''), 'resolved_calls': prior.get('resolved_calls', ''), 'unique_tables': prior.get('unique_tables', ''), 'status': 'DECODED_IMAGE_DUPLICATE', 'catalogue_path': prior.get('catalogue_path', '')})
                rows.append(base)
                container_seen[container_sha] = base
                continue
            helpers = wb.discover_helpers(rom)
            calls = wb.extract_calls(rom, helpers)
            resolved = sum((1 for c in calls if c.get('table') is not None))
            tables = wb.summarize_tables(rom, calls)
            scan_doc = wb.build_scan_export(str(path), rom, helpers, calls)
            catalogue = wb.to_per_address_catalogue(scan_doc)
            catalogue['implicit_grids'] = {f'0x{k:05X}': v for k, v in wb.extract_implicit_grids(rom, helpers).items()}
            stem = sha[:16]
            cat_path = scan_out / f'{stem}.catalogue.json'
            manifest_path = scan_out / f'{stem}.manifest.json'
            cat_path.write_text(json.dumps(catalogue, indent=2, sort_keys=True) + '\n', encoding='utf-8')
            summary = (catalogue.get('manifest', {}) or {}).get('summary', {})
            manifest = {'schema': 'sh705x-run-manifest-v1', 'output_schema_version': catalogue.get('output_schema_version', ''), 'exit_status': 0, 'input': {'path': rel, 'container_sha256': container_sha, 'container_size_bytes': size, 'decoded_rom_sha256': sha, 'decoded_rom_size_bytes': len(rom)}, 'outputs': [{'path': cat_path.name, 'exists': True, 'size_bytes': cat_path.stat().st_size, 'sha256': sha256_file(cat_path)}], 'summary': summary, 'tool': {'name': 'nissan_sh705x_workbench.py', 'source_path': 'tools/nissan_sh705x_workbench.py'}}
            manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
            base.update({'helper_count': len(helpers), 'call_sites': len(calls), 'resolved_calls': resolved, 'unique_tables': len(tables), 'status': 'SCAN_OK', 'catalogue_path': str(cat_path.relative_to(out_dir)), 'error': ''})
            rows.append(base)
            container_seen[container_sha] = base
            decoded_seen[sha] = base
        except Exception as exc:
            rows.append({'path': rel, 'filename': path.name, 'bytes': path.stat().st_size, 'container_sha256': '', 'decoded_rom_sha256': '', 'decoded_size': '', 'cpu': '', 'fid': '', 'loader': '', 'helper_count': '', 'call_sites': '', 'resolved_calls': '', 'unique_tables': '', 'status': 'LOAD_REJECTED', 'catalogue_path': '', 'error': f'{type(exc).__name__}: {exc}'})
    fields = ['path', 'filename', 'bytes', 'container_sha256', 'decoded_rom_sha256', 'decoded_size', 'cpu', 'fid', 'loader', 'helper_count', 'call_sites', 'resolved_calls', 'unique_tables', 'status', 'catalogue_path', 'error']
    inventory = out_dir / 'scan_inventory.tsv'
    with inventory.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter='\t', lineterminator='\n', extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    return inventory

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Scan the Nissan reference ROM folder and rebuild its family index')
    ap.add_argument('--scan-dir', default='EVIDENCE/rr roms')
    ap.add_argument('--out-dir', default='EVIDENCE/NISSAN_ROM_FAMILY_INDEX')
    ap.add_argument('--rom-id-crosswalk', default='EVIDENCE/NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv')
    ap.add_argument('--vehicle-catalog', default='EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv')
    ap.add_argument('--ecu-fid-catalog', default='EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv')
    ap.add_argument('--dat-scan-index', default='EVIDENCE/NISSAN_DAT_DETAILED_SCAN_INDEX_2026-11-27.tsv')
    ap.add_argument('--base-table-objects', default='EVIDENCE/NISSAN_BASE_TABLE_SET_2026-11-27/NISSAN_BASE_TABLE_OBJECTS_2026-11-27.tsv.gz')
    ap.add_argument('--mass-scan-results', default='EVIDENCE/mass dat scan/scan_results.tsv')
    ap.add_argument('--mass-file-inventory', default='EVIDENCE/mass dat scan/file_inventory.tsv')
    ap.add_argument('--reference-index', default=None)
    ap.add_argument('--target-register', default=DEFAULT_TARGET_REGISTER)
    ap.add_argument('--target-decoded-sha256', default=PINNED_EL19A_DECODED_SHA256)
    ap.add_argument('--extra-xml', nargs='*', default=DEFAULT_EXTRA_XML)
    ap.add_argument('--extra-rom', nargs='*', default=DEFAULT_EXTRA_ROMS)
    ap.add_argument('--a2l', nargs='*', default=DEFAULT_A2L)
    ap.add_argument('--wo70017-tsv', default='CONTROL/WO70017_DONOR_METADATA.tsv')
    ap.add_argument('--ems3110-pair', nargs='*', default=DEFAULT_EMS3110_PAIRS)
    args = ap.parse_args(argv)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scan_dir_path = Path(args.scan_dir)
    if scan_dir_path.exists():
        inventory = scan_directory(scan_dir_path, out / 'workbench')
    else:
        wb_dir = out / 'workbench'
        wb_dir.mkdir(parents=True, exist_ok=True)
        inventory = wb_dir / 'scan_inventory.tsv'
        inventory.write_text('path\tfilename\tbytes\tcontainer_sha256\tdecoded_rom_sha256\tdecoded_size\tcpu\tfid\tloader\thelper_count\tcall_sites\tresolved_calls\tunique_tables\tstatus\tcatalogue_path\terror\n', encoding='utf-8')
    reference_index = args.reference_index
    reference_inputs = {'xml': {}, 'rom': {}, 'a2l': {}, 'ems3110': {}, 'wo70017': {}}
    if not reference_index:
        with inventory.open('r', encoding='utf-8', newline='') as stream:
            unique_roms = [r['path'] for r in csv.DictReader(stream, delimiter='\t') if r['status'] == 'SCAN_OK']
        scan_xmls = sorted((str(p) for p in scan_dir_path.rglob('*') if p.is_file() and (p.suffix.lower() == '.xml' or p.name.lower() == 'table_templates'))) if scan_dir_path.exists() else []
        xml_inputs = _dedup_existing_specs(scan_xmls + list(args.extra_xml or []))
        rom_inputs = _dedup_existing_specs(unique_roms + list(args.extra_rom or []))
        a2l_inputs = _dedup_existing_specs(list(args.a2l or []))
        ems_inputs = _dedup_existing_pairs(list(args.ems3110_pair or []))
        tsv_inputs = [args.wo70017_tsv] if (args.wo70017_tsv and Path(args.wo70017_tsv).exists()) else []
        reference_inputs = {
            'xml': pin_specs(xml_inputs),
            'rom': pin_specs(rom_inputs),
            'a2l': pin_specs(a2l_inputs),
            'ems3110': pin_specs([part for pair in ems_inputs for part in pair.split(':', 1) if part]),
            'wo70017': pin_specs(tsv_inputs),
        }
        reference_index = str(out / 'workbench' / 'rr_roms_reference_index.json')
        ref_argv = ['build', '--compact', '--out', reference_index]
        for spec in a2l_inputs:
            ref_argv.extend(['--a2l', spec])
        for spec in tsv_inputs:
            ref_argv.extend(['--wo70017-tsv', spec])
        for spec in xml_inputs:
            ref_argv.extend(['--xml', spec])
        for spec in rom_inputs:
            ref_argv.extend(['--rom', spec])
        for spec in ems_inputs:
            ref_argv.extend(['--ems3110-pair', spec])
        ref_index_main(ref_argv)
    def _opt_path(val):
        return val if (val and Path(val).exists()) else None
    crosswalk_arg = args.rom_id_crosswalk
    if not Path(crosswalk_arg).exists():
        fallback_cross = out / '_empty_crosswalk.tsv'
        fallback_cross.write_text('ROM_ID_Normalized\tROM_ID_AsListed\tIsMasterROM\tMasterROM_ID\tModel\tMake\tVehicleYear\tEngineCode\tTransmission\tSourceLine\n', encoding='utf-8')
        crosswalk_arg = str(fallback_cross)
    ns = argparse.Namespace(
        rom_id_crosswalk=crosswalk_arg,
        vehicle_catalog=_opt_path(args.vehicle_catalog),
        ecu_fid_catalog=_opt_path(args.ecu_fid_catalog),
        scan_inventory=str(inventory),
        catalogue_dir=str(out / 'workbench' / 'scans'),
        dat_scan_index=_opt_path(args.dat_scan_index),
        base_table_objects=_opt_path(args.base_table_objects),
        mass_scan_results=_opt_path(args.mass_scan_results),
        mass_file_inventory=_opt_path(args.mass_file_inventory),
        reference_index=reference_index,
        target_register=_opt_path(args.target_register),
        target_decoded_sha256=args.target_decoded_sha256,
        out_dir=str(out),
    )
    summary = family.build_index(ns)
    scan_counts = {}
    with inventory.open('r', encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            scan_counts[row['status']] = scan_counts.get(row['status'], 0) + 1
    tool_paths = {'workbench': Path(wb.__file__), 'family_index': Path(family.__file__), 'scanner': Path(wb.__file__).with_name('sh7058_cross_rom_scanner.py'), 'loader': Path(wb.__file__).with_name('sh705x_rom_loader.py'), 'romraider_ref_index': Path(wb.__file__).with_name('romraider_ref_index.py'), 'runner': Path(__file__)}
    tool_hashes = {name: file_pin(path) for name, path in tool_paths.items() if path.exists()}
    input_paths = [Path(args.rom_id_crosswalk), Path(args.vehicle_catalog), Path(args.ecu_fid_catalog), Path(args.dat_scan_index), Path(args.base_table_objects), Path(args.mass_scan_results), Path(args.mass_file_inventory), Path(args.wo70017_tsv)]
    if args.target_register:
        input_paths.append(Path(args.target_register))
    if reference_index:
        input_paths.append(Path(reference_index))
    input_hashes = {str(path): file_pin(path) for path in input_paths if path.exists()}
    pinned_target = {
        'decoded_rom_sha256': (args.target_decoded_sha256 or '').strip().lower(),
        'fid': PINNED_EL19A_FID,
        'identity_basis': 'pinned_decoded_rom_sha256_from_WO70026_FND-000027',
        'provenance_sources': {str(Path(p)): file_pin(Path(p)) for p in PINNED_TARGET_PROVENANCE},
    }
    decoded_pins = extracted_rom_pins(reference_index)
    m4r_pins = m4r_package_pins()
    ems_pins = ems3110_image_pins(reference_index)
    ems_equivalences = ems3110_format_equivalences()
    base_commit = git_output('rev-parse', 'HEAD')
    manifest_path = out / 'nissan_rom_family_index_manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    manifest['base_commit'] = base_commit
    manifest['tool_sources'] = tool_hashes
    manifest['input_hashes'] = input_hashes
    manifest['reference_index_inputs'] = reference_inputs
    manifest['m4r_package_inputs'] = m4r_pins
    manifest['ems3110_decoded_images'] = ems_pins
    manifest['ems3110_format_equivalences'] = ems_equivalences
    manifest['extracted_rom_pins'] = decoded_pins
    manifest['pinned_target'] = pinned_target
    # run_summary.json cannot contain its own final hash without a self-reference,
    # so it is excluded from its own output_hashes map. The manifest records the
    # final summary hash after the summary has been written.
    output_hashes = {name: values['sha256'] for name, values in manifest['outputs'].items()
                     if name != 'run_summary.json'}
    report = {'schema': 'nissan-rom-family-index-run-v1', 'python_version': platform.python_version(), 'base_commit': base_commit, 'arguments': list(sys.argv), 'scan_directory': str(Path(args.scan_dir)), 'scan_counts': scan_counts, 'tool_sources': tool_hashes, 'input_hashes': input_hashes, 'reference_index_inputs': reference_inputs, 'm4r_package_inputs': m4r_pins, 'ems3110_decoded_images': ems_pins, 'ems3110_format_equivalences': ems_equivalences, 'extracted_rom_pins': decoded_pins, 'output_hashes': output_hashes, 'pinned_target': pinned_target, 'index_summary': summary}
    summary_path = out / 'run_summary.json'
    summary_path.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    if 'run_summary.json' in manifest.get('outputs', {}):
        summary_pin = file_pin(summary_path)
        manifest['outputs']['run_summary.json'].update({
            'bytes': summary_pin.get('bytes'), 'sha256': summary_pin.get('sha256'),
        })
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0
if __name__ == '__main__':
    raise SystemExit(main())