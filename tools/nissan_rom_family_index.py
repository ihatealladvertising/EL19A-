from __future__ import annotations
import argparse
import collections
import csv
import gzip
import hashlib
import itertools
import io
import json
import math
import os
import re
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
SCHEMA = 'nissan-rom-family-index-v1'
PROFILE_SCHEMA = 'nissan-rom-structural-profile-v1'

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def read_tsv(path: Optional[Path]) -> List[Dict[str, str]]:
    if not path:
        return []
    with path.open('r', encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))

def write_tsv(path: Path, fields: Sequence[str], rows: Iterable[Sequence[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(fields)
        for row in rows:
            writer.writerow(['' if value is None else value for value in row])

def write_tsv_gzip(
    path: Path,
    fields: Sequence[str],
    rows: Iterable[Sequence[Any]],
) -> dict:
    """Write a deterministic TSV.GZ without materializing the uncompressed file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=raw, compresslevel=1, mtime=0) as compressed:
        text_stream = io.TextIOWrapper(compressed, encoding='utf-8', newline='')
        try:
            writer = csv.writer(text_stream, delimiter='\t', lineterminator='\n')
            writer.writerow(fields)
            for row in rows:
                writer.writerow(['' if value is None else value for value in row])
            text_stream.flush()
        finally:
            # Keep ownership of the gzip stream in the outer context so its
            # trailer is written exactly once before extracting the bytes.
            text_stream.detach()
    path.write_bytes(raw.getvalue())
    return {
        'path': str(path),
        'bytes': path.stat().st_size,
        'sha256': sha256_file(path),
        'compression': 'gzip_mtime_0_fixed_filename_level_1',
        'uncompressed_tsv': True,
    }

FULL_GEOMETRY_OBJECTS_SCHEMA = 'nissan-rom-full-geometry-table-objects-v1'
FULL_GEOMETRY_OBJECTS_FIELDS = [
    'image_id', 'rom_sha256', 'primary_fid', 'cpu', 'rom_size_bytes',
    'source_file', 'source_paths', 'candidate_component_id',
    'address', 'end_exclusive', 'extent_bytes', 'table_kind',
    'element_type', 'element_width_bytes', 'byte_order', 'dim1', 'dim2',
    'axis1_storage_type', 'axis2_storage_type', 'payload_sha256',
    'nontrivial', 'geometry_conflict', 'axis_conflict', 'source_class',
]

def write_full_geometry_objects(
    path: Path,
    observations: Sequence[Tuple[str, dict, dict]],
    component_by_image: Optional[Dict[str, str]] = None,
) -> dict:
    """Persist the exact FULL_GEOMETRY observations used by the family and XML joins.

    Rows are sorted by decoded image then table placement, while duplicate
    placements and geometry variants remain separate. Gzip metadata is fixed
    so identical input observations produce byte-identical output.
    """
    components = {str(k).strip(): v for k, v in (component_by_image or {}).items()}
    normalized_observations = []
    for iid, profile, row in observations:
        image_id = str(iid or "").strip()
        if not image_id:
            raise ValueError("FULL_GEOMETRY observation has an empty image_id")
        normalized_observations.append((image_id, profile, row))
    ordered = sorted(
        normalized_observations,
        key=lambda item: (
            item[0],
            parse_int(item[2].get('address')) if parse_int(item[2].get('address')) is not None else -1,
            parse_int(item[2].get('byte_length')) if parse_int(item[2].get('byte_length')) is not None else -1,
            str(item[2].get('kind') or ''),
            str(item[2].get('element_type') or ''),
            parse_int(item[2].get('dim1')) or 0,
            parse_int(item[2].get('dim2')) or 0,
            str(item[2].get('payload_sha256') or ''),
        ),
    )
    text_buffer = io.StringIO(newline='')
    writer = csv.DictWriter(
        text_buffer,
        fieldnames=FULL_GEOMETRY_OBJECTS_FIELDS,
        delimiter='\t',
        lineterminator='\n',
        extrasaction='ignore',
    )
    writer.writeheader()
    image_ids = set()
    for iid, profile, row in ordered:
        image_id = str(iid).strip()
        image_ids.add(image_id)
        paths = sorted(str(p) for p in (profile.get('source_paths') or []) if p)
        source_file = str(row.get('source_path') or (paths[0] if paths else ''))
        fids = sorted(str(x).strip().upper() for x in (profile.get('fid_values') or []) if str(x).strip())
        cpus = sorted(str(x).strip() for x in (profile.get('cpu_tags') or []) if str(x).strip())
        writer.writerow({
            'image_id': image_id,
            'rom_sha256': str(profile.get('decoded_rom_sha256') or '').lower(),
            'primary_fid': str(row.get('primary_fid') or (fids[0] if fids else '')).strip().upper(),
            'cpu': str(row.get('cpu') or ';'.join(cpus)),
            'rom_size_bytes': row.get('rom_size') or profile.get('rom_size_bytes') or '',
            'source_file': source_file,
            'source_paths': ';'.join(paths),
            'candidate_component_id': components.get(image_id, ''),
            'address': row.get('address', ''),
            'end_exclusive': row.get('end_exclusive', ''),
            'extent_bytes': row.get('byte_length', ''),
            'table_kind': row.get('kind', ''),
            'element_type': row.get('element_type', ''),
            'element_width_bytes': row.get('element_width_bytes', ''),
            'byte_order': row.get('byte_order', 'unknown'),
            'dim1': row.get('dim1', ''),
            'dim2': row.get('dim2', ''),
            'axis1_storage_type': row.get('axis1_storage_type', ''),
            'axis2_storage_type': row.get('axis2_storage_type', ''),
            'payload_sha256': str(row.get('payload_sha256') or '').lower(),
            'nontrivial': row.get('nontrivial', ''),
            'geometry_conflict': str(bool(row.get('geometry_conflict', False))).upper(),
            'axis_conflict': str(bool(row.get('axis_conflict', False))).upper(),
            'source_class': row.get('source', ''),
        })
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = text_buffer.getvalue().encode('utf-8')
    compressed = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=compressed, compresslevel=9, mtime=0) as gz:
        gz.write(raw)
    path.write_bytes(compressed.getvalue())
    return {
        'schema': FULL_GEOMETRY_OBJECTS_SCHEMA,
        'path': str(path),
        'rows': len(ordered),
        'unique_images': len(image_ids),
        'bytes': path.stat().st_size,
        'sha256': sha256_file(path),
        'ordering': 'image_id,address,extent,kind,element_type,dimensions,payload_sha256',
        'compression': 'gzip_mtime_0_fixed_filename',
    }

def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')

def norm_code(value: str) -> str:
    return re.sub('[^A-Z0-9]', '', (value or '').upper())

def parse_int(value: Any) -> Optional[int]:
    if value is None or value == '':
        return None
    try:
        return int(str(value), 0)
    except ValueError:
        try:
            return int(str(value))
        except ValueError:
            return None

def parse_string_list(value: Any) -> List[str]:
    """Parse JSON string/list fields, including a JSON string nested inside a CSV field."""
    if value is None or value == '':
        return []
    current = value
    for _ in range(2):
        if not isinstance(current, str):
            break
        try:
            parsed = json.loads(current)
        except (TypeError, ValueError):
            break
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
        if isinstance(parsed, str):
            current = parsed
            continue
        return []
    if isinstance(current, (tuple, set)):
        return [str(item).strip() for item in current if str(item).strip()]
    if isinstance(current, str):
        return [item.strip() for item in re.split('[;,]', current) if item.strip()]
    return []

def image_key(sha: str, fallback: str='') -> str:
    return 'ROMIMG:' + (sha[:16].lower() if sha else hashlib.sha256(fallback.encode()).hexdigest()[:16])

def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))

def iter_catalogues(catalogue_dir: Optional[Path]) -> Iterable[Tuple[Path, dict, dict]]:
    if not catalogue_dir or not catalogue_dir.exists():
        return
    for manifest_path in sorted(catalogue_dir.rglob('*.manifest.json')):
        try:
            manifest = load_json(manifest_path)
            inp = manifest.get('input', {})
            outputs = manifest.get('outputs', [])
            cat_path = None
            for output in outputs:
                op = str(output.get('path', ''))
                if op.endswith('.catalogue.json'):
                    candidate = catalogue_dir / Path(op).name
                    if candidate.exists():
                        cat_path = candidate
                        break
            if cat_path is None:
                candidate = manifest_path.with_name(manifest_path.name.replace('.manifest.json', '.catalogue.json'))
                if candidate.exists():
                    cat_path = candidate
            if cat_path:
                yield (manifest_path, manifest, load_json(cat_path))
        except (OSError, ValueError, json.JSONDecodeError):
            continue

def geometry_rows_from_catalogue(doc: dict) -> List[dict]:
    rows: List[dict] = []
    for candidate in doc.get('candidates', []):
        base = parse_int(candidate.get('base', candidate.get('ea')))
        variants = candidate.get('geometry_variants') or []
        if not variants and candidate.get('spans'):
            for span in candidate.get('spans', []):
                variants.append({'byte_length': span.get('byte_length'), 'dim1': candidate.get('dim1'), 'dim2': candidate.get('dim2'), 'element_type': span.get('element_type'), 'element_width_bytes': span.get('element_width_bytes'), 'helper_kind': candidate.get('kind'), 'end_exclusive': span.get('end_exclusive'), 'payload_sha256': span.get('sha256')})
        axis1s = candidate.get('axis1_variants') or []
        axis2s = candidate.get('axis2_variants') or []
        axis1 = axis1s[0].get('type', '') if axis1s else candidate.get('axis1_type', '')
        axis2 = axis2s[0].get('type', '') if axis2s else candidate.get('axis2_type', '')
        for variant in variants:
            width = parse_int(variant.get('element_width_bytes'))
            if width is None:
                et = str(variant.get('element_type', ''))
                width = {'uint8': 1, 'int8': 1, 'uint16': 2, 'int16': 2, 'uint32': 4, 'int32': 4}.get(et)
            length = parse_int(variant.get('byte_length'))
            end = parse_int(variant.get('end_exclusive'))
            rows.append({'address': base, 'end_exclusive': end if end is not None else base + length if base is not None and length is not None else None, 'byte_length': length, 'kind': variant.get('helper_kind', candidate.get('helper_kind', '')), 'element_type': variant.get('element_type', ''), 'element_width_bytes': width, 'byte_order': ('big_endian' if width and width > 1 else ('byte' if width == 1 else 'unknown')), 'dim1': parse_int(variant.get('dim1')), 'dim2': parse_int(variant.get('dim2')), 'axis1_storage_type': axis1, 'axis2_storage_type': axis2, 'payload_sha256': variant.get('payload_sha256', ''), 'geometry_conflict': bool(candidate.get('geometry_conflict')), 'axis_conflict': bool(candidate.get('axis1_conflict') or candidate.get('axis2_conflict')), 'source': 'scanner_catalogue'})
    return [r for r in rows if r['address'] is not None and r['byte_length'] is not None]

def geometry_rows_from_base(path: Optional[Path]) -> Iterable[Tuple[str, str, dict]]:
    if not path or not path.exists():
        return
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        # Exact column names emitted by build_nissan_base_table_set.py.
        required = {"image_id", "rom_sha256", "address", "table_kind", "extent_bytes", "element_type", "element_width_bytes", "dim1", "dim2"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError("Base table object file missing columns: " + ", ".join(sorted(missing)))
        for raw in reader:
            addr = parse_int(raw.get("address"))
            extent = parse_int(raw.get("extent_bytes"))
            end = parse_int(raw.get("end_exclusive"))
            if end is None and addr is not None and extent is not None:
                end = addr + extent
            row = {"address": addr, "end_exclusive": end, "byte_length": extent, "kind": raw.get("table_kind", ""), "element_type": raw.get("element_type", ""), "element_width_bytes": parse_int(raw.get("element_width_bytes")), "byte_order": raw.get("byte_order", ""), "dim1": parse_int(raw.get("dim1")), "dim2": parse_int(raw.get("dim2")), "axis1_storage_type": raw.get("axis1_storage_type", ""), "axis2_storage_type": raw.get("axis2_storage_type", ""), "payload_sha256": raw.get("payload_sha256", ""), "geometry_conflict": False, "axis_conflict": False, "source": "base_table_set", "source_path": raw.get("source_file", ""), "primary_fid": raw.get("primary_fid", ""), "cpu": raw.get("cpu", ""), "rom_size": parse_int(raw.get("rom_size_bytes"))}
            yield (raw.get("rom_sha256", ""), raw.get("image_id", ""), row)

def geometry_rows_from_target_register(path: Optional[Path], target_sha256: str = '') -> List[Tuple[str, dict]]:
    """
    Load pinned target (`EL19A`) `TARGET_CANDIDATE` full-geometry table observations
    from `EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json` when explicitly requested.
    """
    if not path or not path.exists():
        return []
    doc = load_json(path)
    target = doc.get('target') or {}
    default_sha = str(target_sha256 or target.get('rom_sha256') or '').strip().lower()
    default_fid = str(target.get('fid') or '8CMCKRN5').strip().upper()
    default_cpu = str(target.get('processor_profile') or 'SH7058').strip()
    out: List[Tuple[str, dict]] = []
    for raw in doc.get('records') or []:
        if raw.get('record_class') != 'TARGET_CANDIDATE':
            continue
        addr = parse_int(raw.get('address'))
        extent = parse_int(raw.get('byte_length'))
        width = parse_int(raw.get('element_width_bytes'))
        if addr is None or extent is None or extent <= 0:
            continue
        sha = str(raw.get('target_rom_sha256') or default_sha).strip().lower()
        if not sha:
            continue
        etype = str(raw.get('element_type') or '').strip()
        bo = 'big_endian' if (width and width > 1) else ('byte' if width == 1 else 'unknown')
        row = {
            'address': addr,
            'end_exclusive': parse_int(raw.get('end_exclusive_hex')) or (addr + extent),
            'byte_length': extent,
            'kind': str(raw.get('helper_kinds') or ''),
            'element_type': etype,
            'element_width_bytes': width,
            'byte_order': bo,
            'dim1': parse_int(raw.get('dim1')),
            'dim2': parse_int(raw.get('dim2')),
            'axis1_storage_type': '',
            'axis2_storage_type': '',
            'payload_sha256': str(raw.get('payload_sha256') or '').strip().lower(),
            'nontrivial': '0' if str(raw.get('constant', '')).upper() in ('TRUE', '1', 'YES') else '1',
            'geometry_conflict': False,
            'axis_conflict': False,
            'source': 'target_register',
            'source_path': str(path),
            'primary_fid': default_fid,
            'cpu': str(raw.get('processor_profile') or default_cpu),
            'rom_size': 1048576,
            'helper_addresses': str(raw.get('helper_addresses') or ''),
            'call_pcs': str(raw.get('distinct_call_pcs') or ''),
        }
        out.append((sha, row))
    return out

XML_CROSSWALK_SCHEMA = 'nissan-xml-table-payload-crosswalk-v1'
XML_CROSSWALK_FIELDS = [
    'crosswalk_id', 'classification', 'extraction_disposition', 'identity_link_status',
    'identity_match_basis', 'xml_doc_id', 'xml_source_path', 'xml_archive_member',
    'xml_source_sha256', 'xml_rom_base', 'xml_inherited_from', 'xml_ecuid', 'xmlid',
    'table_index', 'table_name', 'table_category', 'table_type', 'storageaddress_raw',
    'storageaddress_hex', 'storagetype_raw', 'storagetype_normalized', 'element_type',
    'element_width_bytes', 'byte_order', 'sizex', 'sizey', 'scaling', 'scaling_units',
    'scaling_expression', 'axis_storage_signature', 'axis_details_json', 'linked_fid',
    'linked_rom_id', 'linked_decoded_rom_sha256', 'linked_container_sha256',
    'linked_source_path', 'payload_sha256', 'byte_length', 'payload_match_key',
    'geometry_compatibility', 'axis_signature_status', 'counterpart_image_id',
    'counterpart_decoded_rom_sha256', 'counterpart_source_path', 'counterpart_fid',
    'counterpart_address_hex', 'counterpart_dim1', 'counterpart_dim2',
    'counterpart_element_type', 'counterpart_element_width_bytes',
    'counterpart_byte_order', 'counterpart_axis_storage_signature',
    'counterpart_payload_sha256', 'counterpart_byte_length',
    'counterpart_candidate_component_id', 'counterpart_target_role',
    'target_identity_basis', 'evidence_class', 'is_target_proof', 'error',
]

def _fmt_address(value: Any) -> str:
    return '' if value is None else f'0x{int(value):05X}'

def _normalize_element_type(value: Any) -> str:
    return str(value or '').strip().lower()

def _normalize_byte_order(value: Any, width: Any) -> str:
    try:
        width_i = int(width or 0)
    except (TypeError, ValueError):
        width_i = 0
    if width_i <= 1:
        return 'byte'
    text = str(value or '').strip().lower()
    if text in ('big', 'big_endian', 'msb_first', '>'):
        return 'big_endian'
    if text in ('little', 'little_endian', 'msb_last', '<'):
        return 'little_endian'
    return text or 'unknown'

def build_xml_payload_crosswalk(
    payload_records: Sequence[dict],
    full_geometry_rows: Sequence[Tuple[str, dict, dict]],
    component_by_image: Optional[Dict[str, str]] = None,
    target_sha256: str = '',
    identity_binding_summary: Optional[dict] = None,
) -> Tuple[List[dict], dict]:
    """
    Join exact XML-derived raw payloads to every table observation in the
    full-geometry corpus. Exactness is `payload_sha256 + byte_length` only;
    same-address and shape-like leads are never promoted to exact matches.
    """
    components = component_by_image or {}
    pinned_sha = (target_sha256 or '').strip().lower()
    exact_index: Dict[str, List[dict]] = collections.defaultdict(list)
    address_index: Dict[int, List[dict]] = collections.defaultdict(list)

    def counterpart(iid: str, profile: dict, row: dict) -> dict:
        sha = str(profile.get('decoded_rom_sha256') or '').strip().lower()
        source = str(row.get('source_path') or '')
        if not source:
            paths = profile.get('source_paths') or []
            source = str(paths[0]) if paths else ''
        fid = str(row.get('primary_fid') or '')
        if not fid:
            fids = profile.get('fid_values') or []
            fid = ';'.join(str(x) for x in fids)
        dim1 = parse_int(row.get('dim1'))
        dim2 = parse_int(row.get('dim2'))
        width = parse_int(row.get('element_width_bytes'))
        ax1 = str(row.get('axis1_storage_type') or '')
        ax2 = str(row.get('axis2_storage_type') or '')
        payload_sha = str(row.get('payload_sha256') or '').strip().lower()
        length = parse_int(row.get('byte_length'))
        return {
            'image_id': iid,
            'decoded_rom_sha256': sha,
            'source_path': source,
            'fid': fid,
            'address': parse_int(row.get('address')),
            'address_hex': _fmt_address(row.get('address')),
            'dim1': dim1,
            'dim2': dim2,
            'element_type': str(row.get('element_type') or ''),
            'element_width_bytes': width,
            'byte_order': str(row.get('byte_order') or ''),
            'axis_storage_signature': ';'.join([ax1, ax2]),
            'payload_sha256': payload_sha,
            'byte_length': length,
            'candidate_component_id': components.get(iid, ''),
        }

    for iid, profile, row in full_geometry_rows:
        item = counterpart(iid, profile, row)
        if item['payload_sha256'] and item['byte_length'] is not None:
            exact_index[f"{item['payload_sha256']}:{item['byte_length']}"].append(item)
        if item['address'] is not None:
            address_index[item['address']].append(item)

    rows_out: List[dict] = []
    classification_counts = collections.Counter()
    disposition_counts = collections.Counter()

    def empty_counterpart() -> Dict[str, Any]:
        return {
            'counterpart_image_id': '', 'counterpart_decoded_rom_sha256': '',
            'counterpart_source_path': '', 'counterpart_fid': '', 'counterpart_address_hex': '',
            'counterpart_dim1': '', 'counterpart_dim2': '', 'counterpart_element_type': '',
            'counterpart_element_width_bytes': '', 'counterpart_byte_order': '',
            'counterpart_axis_storage_signature': '', 'counterpart_payload_sha256': '',
            'counterpart_byte_length': '', 'counterpart_candidate_component_id': '',
            'counterpart_target_role': 'DONOR_COUNTERPART_TARGET_ROLE_UNRESOLVED',
            'target_identity_basis': 'not_pinned_to_el19a',
        }

    def add_row(record: dict, classification: str, item: Optional[dict] = None,
                geometry_status: str = '', axis_status: str = '', evidence_class: str = '') -> None:
        if item is None:
            extra = empty_counterpart()
        else:
            is_pinned = bool(pinned_sha and item['decoded_rom_sha256'] == pinned_sha)
            extra = {
                'counterpart_image_id': item['image_id'],
                'counterpart_decoded_rom_sha256': item['decoded_rom_sha256'],
                'counterpart_source_path': item['source_path'],
                'counterpart_fid': item['fid'],
                'counterpart_address_hex': item['address_hex'],
                'counterpart_dim1': item['dim1'] if item['dim1'] is not None else '',
                'counterpart_dim2': item['dim2'] if item['dim2'] is not None else '',
                'counterpart_element_type': item['element_type'],
                'counterpart_element_width_bytes': item['element_width_bytes'] if item['element_width_bytes'] is not None else '',
                'counterpart_byte_order': item['byte_order'],
                'counterpart_axis_storage_signature': item['axis_storage_signature'],
                'counterpart_payload_sha256': item['payload_sha256'],
                'counterpart_byte_length': item['byte_length'] if item['byte_length'] is not None else '',
                'counterpart_candidate_component_id': item['candidate_component_id'],
                'counterpart_target_role': 'EL19A_TARGET_COUNTERPART_PINNED' if is_pinned else 'DONOR_COUNTERPART_TARGET_ROLE_UNRESOLVED',
                'target_identity_basis': 'pinned_decoded_rom_sha256' if is_pinned else 'not_pinned_to_el19a',
            }
        disposition = str(record.get('extraction_disposition') or '')
        base = {
            'classification': classification,
            'extraction_disposition': disposition,
            'identity_link_status': record.get('identity_link_status', ''),
            'identity_match_basis': record.get('identity_match_basis', ''),
            'xml_doc_id': record.get('doc_id', ''),
            'xml_source_path': record.get('source_path', ''),
            'xml_archive_member': record.get('archive_member', '') or '',
            'xml_source_sha256': record.get('source_sha256', ''),
            'xml_rom_base': record.get('rom_base', ''),
            'xml_inherited_from': ';'.join(str(x) for x in (record.get('inherited_from') or [])),
            'xml_ecuid': record.get('xml_ecuid', ''),
            'xmlid': record.get('xmlid', ''),
            'table_index': record.get('table_index') if record.get('table_index') is not None else '',
            'table_name': record.get('table_name', ''),
            'table_category': record.get('table_category', ''),
            'table_type': record.get('table_type', ''),
            'storageaddress_raw': record.get('storageaddress_raw', ''),
            'storageaddress_hex': record.get('storageaddress_hex', '') or '',
            'storagetype_raw': record.get('storagetype_raw', ''),
            'storagetype_normalized': record.get('storagetype_normalized', ''),
            'element_type': record.get('element_type', ''),
            'element_width_bytes': record.get('element_width_bytes') if record.get('element_width_bytes') is not None else '',
            'byte_order': record.get('byte_order', ''),
            'sizex': record.get('sizex') if record.get('sizex') is not None else '',
            'sizey': record.get('sizey') if record.get('sizey') is not None else '',
            'scaling': record.get('scaling', ''),
            'scaling_units': record.get('scaling_units', ''),
            'scaling_expression': record.get('scaling_expression', ''),
            'axis_storage_signature': record.get('axis_storage_signature', ''),
            'axis_details_json': record.get('axis_details_json', '[]'),
            'linked_fid': record.get('linked_fid', ''),
            'linked_rom_id': record.get('linked_rom_id', ''),
            'linked_decoded_rom_sha256': record.get('linked_decoded_rom_sha256', ''),
            'linked_container_sha256': record.get('linked_container_sha256', ''),
            'linked_source_path': record.get('linked_source_path', ''),
            'payload_sha256': record.get('payload_sha256', '') or '',
            'byte_length': record.get('byte_length') if record.get('byte_length') is not None else '',
            'payload_match_key': record.get('payload_match_key', '') or '',
            'geometry_compatibility': geometry_status,
            'axis_signature_status': axis_status,
            'evidence_class': evidence_class or 'donor_xml_payload_crosswalk',
            'is_target_proof': False,
            'error': record.get('error', '') or '',
        }
        base.update(extra)
        base['crosswalk_id'] = 'XW:' + hashlib.sha256(
            '|'.join(str(base.get(field, '')) for field in XML_CROSSWALK_FIELDS if field != 'crosswalk_id').encode('utf-8')
        ).hexdigest()[:16]
        rows_out.append(base)
        classification_counts[classification] += 1
        disposition_counts[disposition] += 1

    for record in payload_records:
        disposition = str(record.get('extraction_disposition') or '')
        if disposition != 'EXTRACTED':
            classification = (
                'UNLINKED_XML_IDENTITY' if disposition == 'UNLINKED_XML_IDENTITY'
                else 'UNSUPPORTED_OR_INCOMPLETE_XML_TABLE'
            )
            add_row(record, classification, evidence_class='xml_extraction_disposition')
            continue

        matches = exact_index.get(str(record.get('payload_match_key') or ''), [])
        if not matches:
            add_row(record, 'NO_EXACT_SCAN_PAYLOAD_MATCH', evidence_class='xml_payload_unmatched')
        else:
            for item in matches:
                dims_ok = (record.get('sizex') == item['dim1'] and record.get('sizey') == item['dim2'])
                type_ok = _normalize_element_type(record.get('element_type')) == _normalize_element_type(item['element_type'])
                width_ok = record.get('element_width_bytes') == item['element_width_bytes']
                order_ok = _normalize_byte_order(record.get('byte_order'), record.get('element_width_bytes')) == _normalize_byte_order(item['byte_order'], item['element_width_bytes'])
                xml_axes = str(record.get('axis_storage_signature') or '')
                scan_axes = str(item['axis_storage_signature'] or '')
                if xml_axes.replace(';', '') and scan_axes.replace(';', ''):
                    axis_status = 'MATCH' if xml_axes == scan_axes else 'MISMATCH'
                else:
                    axis_status = 'UNRESOLVED_ONE_SIDE_ABSENT'
                geometry_ok = dims_ok and type_ok and width_ok and order_ok and axis_status != 'MISMATCH'
                classification = ('EXACT_PAYLOAD_AND_GEOMETRY_MATCH' if geometry_ok
                                  else 'EXACT_PAYLOAD_GEOMETRY_OR_REPRESENTATION_CONFLICT')
                details = {
                    'dims': dims_ok, 'element_type': type_ok, 'width': width_ok,
                    'byte_order': order_ok, 'axis_signature': axis_status != 'MISMATCH',
                }
                add_row(record, classification, item=item,
                        geometry_status='COMPATIBLE' if geometry_ok else 'CONFLICT:' + ';'.join(
                            f'{k}={v}' for k, v in details.items() if not v
                        ),
                        axis_status=axis_status,
                        evidence_class='donor_exact_payload')

        # Address coincidence is only a weak lead, emitted independently of any
        # exact payload placements above. It never changes their classification.
        addr = record.get('storageaddress')
        if addr is not None:
            for item in address_index.get(int(addr), []):
                if f"{item['payload_sha256']}:{item['byte_length']}" == record.get('payload_match_key'):
                    continue
                add_row(record, 'SAME_ADDRESS_ONLY_WEAK', item=item,
                        geometry_status='NOT_EVALUATED_WEAK_ADDRESS_ONLY',
                        axis_status='NOT_EVALUATED_WEAK_ADDRESS_ONLY',
                        evidence_class='donor_same_address_weak')

    rows_out.sort(key=lambda r: (
        str(r.get('xml_source_path') or ''), str(r.get('xml_doc_id') or ''),
        int(r.get('table_index') or 0) if r.get('table_index') != '' else 0,
        str(r.get('classification') or ''), str(r.get('counterpart_image_id') or ''),
        str(r.get('counterpart_address_hex') or ''), str(r.get('crosswalk_id') or ''),
    ))
    document_ids = {
        str(r.get('doc_id') or '').strip()
        for r in payload_records if str(r.get('doc_id') or '').strip()
    }
    linked_document_ids = {
        str(r.get('doc_id') or '').strip()
        for r in payload_records
        if str(r.get('doc_id') or '').strip()
        and r.get('identity_link_status') == 'LINKED_EXACT_FID'
    }
    linked_image_shas = {
        str(r.get('linked_decoded_rom_sha256') or '').strip().lower()
        for r in payload_records
        if str(r.get('linked_decoded_rom_sha256') or '').strip()
    }
    identity_match_basis_counts = collections.Counter(
        str(r.get('identity_match_basis') or 'UNSPECIFIED')
        for r in payload_records
    )
    binding = identity_binding_summary or {}
    summary = {
        'schema': XML_CROSSWALK_SCHEMA,
        'rows_total': len(rows_out),
        'rows_by_classification': dict(sorted(classification_counts.items())),
        'rows_by_extraction_disposition': dict(sorted(disposition_counts.items())),
        'xml_payload_records': len(payload_records),
        # Full document denominator comes from the reference-index binding pass;
        # rows-only counts are retained separately because some XML docs contain
        # no top-level table payloads and therefore do not appear in this TSV.
        'docs_total': int(binding.get('docs_total', len(document_ids))),
        'docs_linked_exact_fid': int(binding.get('docs_linked_exact_fid', len(linked_document_ids))),
        'docs_unlinked_xml_identity': int(binding.get('docs_unlinked_xml_identity', len(document_ids - linked_document_ids))),
        'linked_candidate_images': int(binding.get('linked_candidate_images', len(linked_image_shas))),
        'decoded_roms_with_fid': int(binding.get('decoded_roms_with_fid', len(linked_image_shas))),
        'docs_by_match_basis': binding.get('docs_by_match_basis') or dict(sorted(identity_match_basis_counts.items())),
        'table_bearing_docs': len(document_ids),
        'table_bearing_exact_fid_docs': len(linked_document_ids),
        'table_bearing_decoded_images': len(linked_image_shas),
        'full_geometry_observation_rows_indexed': len(full_geometry_rows),
        'exact_payload_lookup_keys': len(exact_index),
        'exact_payload_placement_rows': sum(len(v) for v in exact_index.values()),
        'pinned_target_counterpart_rows': sum(
            1 for r in rows_out if r.get('counterpart_target_role') == 'EL19A_TARGET_COUNTERPART_PINNED'
        ),
        'target_identity_basis': 'configured_pinned_decoded_rom_sha256' if pinned_sha else 'unconfigured',
    }
    return rows_out, summary

def multiset_jaccard(a: collections.Counter, b: collections.Counter) -> float:
    if not a and (not b):
        return 1.0
    inter = sum((a & b).values())
    union = sum((a | b).values())
    return inter / union if union else 1.0

def build_index(args: argparse.Namespace) -> dict:
    crosswalk_rows = read_tsv(Path(args.rom_id_crosswalk))
    vehicle_rows = read_tsv(Path(args.vehicle_catalog)) if getattr(args, 'vehicle_catalog', None) else []
    ecu_fid_rows = read_tsv(Path(args.ecu_fid_catalog)) if getattr(args, 'ecu_fid_catalog', None) else []
    scan_rows = read_tsv(Path(args.scan_inventory)) if getattr(args, 'scan_inventory', None) else []
    dat_rows = read_tsv(Path(args.dat_scan_index)) if getattr(args, 'dat_scan_index', None) else []
    mass_scan_rows = read_tsv(Path(args.mass_scan_results)) if getattr(args, 'mass_scan_results', None) else []
    original_inventory_rows = read_tsv(Path(args.mass_file_inventory)) if getattr(args, 'mass_file_inventory', None) else []
    inventory_by_sha: Dict[str, List[dict]] = collections.defaultdict(list)
    for inventory_row in original_inventory_rows:
        inventory_sha = (inventory_row.get('sha256') or '').strip().lower()
        if inventory_sha:
            inventory_by_sha[inventory_sha].append(inventory_row)
    code_by_norm: Dict[str, dict] = {}
    for row in crosswalk_rows:
        code = norm_code(row.get('ROM_ID_Normalized', row.get('ROM_ID_AsListed', '')))
        if not code:
            continue
        if code in code_by_norm:
            raise ValueError(f'Duplicate normalized ROM ID in crosswalk: {code}')
        code_by_norm[code] = row
    images: Dict[str, dict] = {}
    scan_sources: List[dict] = []
    source_count_by_sha = collections.Counter()

    def add_image(sha: str, fallback: str='') -> dict:
        key = image_key(sha, fallback)
        if key not in images:
            images[key] = {'image_id': key, 'decoded_rom_sha256': (sha or '').lower(), 'rom_size_bytes': '', 'cpu_tags': set(), 'fid_values': set(), 'loader_values': set(), 'source_paths': set(), 'scan_datasets': set(), 'helper_count': None, 'call_count': None, 'resolved_calls': None, 'table_count': None, 'nontrivial_table_count': None, 'checksum_summary': set(), 'table_rows': []}
        source_count_by_sha[images[key]['decoded_rom_sha256']] += 1
        return images[key]
    for row in scan_rows:
        status = (row.get('status') or row.get('Status') or '').upper()
        sha = row.get('decoded_rom_sha256', row.get('DecodedROMSHA256', ''))
        filename = row.get('filename', row.get('Filename', ''))
        source_path = row.get('path', row.get('SourcePath', filename))
        if status not in ('SCAN_OK', 'DECODED_IMAGE_DUPLICATE', 'EXACT_CONTAINER_DUPLICATE') or not sha:
            scan_sources.append({'dataset': 'workbench_scan', 'source_path': source_path, 'filename': filename, 'scan_status': status or 'UNKNOWN', 'decoded_rom_sha256': sha, 'container_sha256': row.get('container_sha256', row.get('ContainerSHA256', '')), 'image_id': '', 'error': row.get('error', row.get('Error', ''))})
            continue
        image = add_image(sha, source_path)
        key = image['image_id']
        image['rom_size_bytes'] = row.get('decoded_size', row.get('DecodedSize', image['rom_size_bytes'])) or image['rom_size_bytes']
        cpu = row.get('cpu', row.get('fid_cpu', row.get('CPU', '')))
        if cpu:
            image['cpu_tags'].update((x.strip() for x in re.split('[;,]', cpu) if x.strip()))
        fid = row.get('fid', row.get('PrimaryNissanMetadataFID', ''))
        if fid:
            image['fid_values'].add(fid.strip().upper())
        loader = row.get('loader', row.get('Loader', ''))
        if loader:
            image['loader_values'].add(loader.strip())
        image['source_paths'].add(source_path)
        image['scan_datasets'].add('rr_roms_workbench')
        image['helper_count'] = parse_int(row.get('helper_count', row.get('HelperCount')))
        image['call_count'] = parse_int(row.get('call_sites', row.get('CallSites')))
        image['resolved_calls'] = parse_int(row.get('resolved_calls', row.get('ResolvedCalls')))
        image['table_count'] = parse_int(row.get('unique_tables', row.get('UniqueTables', row.get('table_count', row.get('TableCount')))))
        scan_sources.append({'dataset': 'workbench_scan', 'source_path': source_path, 'filename': filename, 'scan_status': status, 'decoded_rom_sha256': sha, 'container_sha256': row.get('container_sha256', row.get('ContainerSHA256', '')), 'image_id': key, 'error': row.get('error', '')})
    for row in dat_rows:
        sha = row.get('PayloadSHA256', '')
        source_path = row.get('SourceFile', '')
        if not sha:
            continue
        image = add_image(sha, source_path)
        key = image['image_id']
        image['rom_size_bytes'] = row.get('ROMSizeBytes', image['rom_size_bytes']) or image['rom_size_bytes']
        cpu = row.get('CPU', '')
        if cpu:
            image['cpu_tags'].add(cpu)
        fid = row.get('PrimaryNissanMetadataFID', '')
        if fid:
            image['fid_values'].add(fid.strip().upper())
        image['source_paths'].add(source_path)
        image['scan_datasets'].add('direct_dat_431')
        image['helper_count'] = max(image['helper_count'] or 0, parse_int(row.get('HelperCount')) or 0)
        image['call_count'] = max(image['call_count'] or 0, parse_int(row.get('CallSiteAssociations')) or 0)
        image['resolved_calls'] = max(image['resolved_calls'] or 0, parse_int(row.get('UniqueCallPCs')) or 0)
        image['table_count'] = max(image['table_count'] or 0, parse_int(row.get('TableCount')) or 0)
        image['nontrivial_table_count'] = max(image['nontrivial_table_count'] or 0, parse_int(row.get('NontrivialTableCount')) or 0)
        image['checksum_summary'].update((f'{k}={v}' for k, v in row.items() if k.startswith('Checksum_') and v))
        scan_sources.append({'dataset': 'direct_dat_431', 'source_path': source_path, 'filename': source_path, 'scan_status': 'DETAILED_POSITIVE', 'decoded_rom_sha256': sha, 'container_sha256': row.get('PayloadKey', ''), 'image_id': key, 'error': ''})
    detailed_dat_sha = {(row.get('PayloadSHA256') or '').strip().lower() for row in dat_rows if row.get('PayloadSHA256')}
    mass_rows_by_input_sha: Dict[str, List[dict]] = collections.defaultdict(list)
    for row in mass_scan_rows:
        input_sha = (row.get('input_sha256') or '').strip().lower()
        if input_sha:
            mass_rows_by_input_sha[input_sha].append(row)
        status = (row.get('status') or '').upper()
        decoded_sha = (row.get('decoded_rom_sha256') or '').strip().lower()
        source_path = row.get('source', '')
        inventory_matches = inventory_by_sha.get(input_sha, [])
        image_id = ''
        if status == 'SCANNED' and decoded_sha:
            image = add_image(decoded_sha, source_path)
            image_id = image['image_id']
            image['rom_size_bytes'] = row.get('rom_size_bytes', image['rom_size_bytes']) or image['rom_size_bytes']
            image['cpu_tags'].update(parse_string_list(row.get('cpu_tags', '')))
            image['loader_values'].add(row.get('loader', '').strip()) if row.get('loader', '').strip() else None
            image['source_paths'].add(source_path) if source_path else None
            image['source_paths'].update((item.get('relative', '') for item in inventory_matches if item.get('relative')))
            image['scan_datasets'].add('historical_mass_scan')
            image['helper_count'] = max(image['helper_count'] or 0, parse_int(row.get('helpers')) or 0)
            image['call_count'] = max(image['call_count'] or 0, parse_int(row.get('call_sites')) or 0)
            image['resolved_calls'] = max(image['resolved_calls'] or 0, parse_int(row.get('resolved_calls')) or 0)
            image['table_count'] = max(image['table_count'] or 0, parse_int(row.get('unique_tables')) or 0)
        scan_sources.append({
            'dataset': 'historical_mass_scan',
            'source_path': source_path,
            'filename': Path(source_path).name if source_path else '',
            'scan_status': status or 'UNKNOWN',
            'decoded_rom_sha256': decoded_sha,
            'container_sha256': input_sha,
            'image_id': image_id,
            'error': row.get('error', ''),
            'input_key': row.get('input_key', ''),
            'codec': row.get('codec', ''),
            'source_count': row.get('source_count', ''),
            'file_inventory_match_count': len(inventory_matches),
            'file_inventory_paths': ';'.join(sorted({item.get('relative', '') for item in inventory_matches if item.get('relative')})),
            'file_inventory_classifications': ';'.join(sorted({item.get('classification', '') for item in inventory_matches if item.get('classification')})),
            'rom_size_bytes': row.get('rom_size_bytes', ''),
            'cpu_tags': row.get('cpu_tags', ''),
            'fid_tags': row.get('fid_tags', ''),
            'loader': row.get('loader', ''),
            'helpers': row.get('helpers', ''),
            'helper_kinds': row.get('helper_kinds', ''),
            'call_sites': row.get('call_sites', ''),
            'resolved_calls': row.get('resolved_calls', ''),
            'unique_tables': row.get('unique_tables', ''),
            'detailed_positive_431_match': 'YES' if decoded_sha and decoded_sha in detailed_dat_sha else 'NO'
        })
    mass_hash_link_rows = []
    for input_sha in sorted(set(mass_rows_by_input_sha) | set(inventory_by_sha)):
        scan_matches = mass_rows_by_input_sha.get(input_sha, [])
        inventory_matches = inventory_by_sha.get(input_sha, [])
        decoded_hashes = sorted({(row.get('decoded_rom_sha256') or '').lower() for row in scan_matches if row.get('decoded_rom_sha256')})
        mass_hash_link_rows.append({
            'input_sha256': input_sha,
            'join_status': 'EXACT_SHA256_MATCH' if scan_matches and inventory_matches else ('MASS_SCAN_ONLY' if scan_matches else 'INVENTORY_ONLY'),
            'scan_result_row_count': len(scan_matches),
            'scan_input_keys': ';'.join(sorted({row.get('input_key', '') for row in scan_matches if row.get('input_key')})),
            'scan_codecs': ';'.join(sorted({row.get('codec', '') for row in scan_matches if row.get('codec')})),
            'scan_statuses': ';'.join(sorted({row.get('status', '') for row in scan_matches if row.get('status')})),
            'scan_source_references': ';'.join(sorted({row.get('source', '') for row in scan_matches if row.get('source')})),
            'decoded_rom_sha256s': ';'.join(decoded_hashes),
            'image_ids': ';'.join(sorted({image_key(sha) for sha in decoded_hashes})),
            'file_inventory_row_count': len(inventory_matches),
            'file_inventory_paths': ';'.join(sorted({row.get('relative', '') for row in inventory_matches if row.get('relative')})),
            'file_inventory_classifications': ';'.join(sorted({row.get('classification', '') for row in inventory_matches if row.get('classification')})),
            'sha256_pair_count': len(scan_matches) * len(inventory_matches)
        })
    base_rows_by_image: Dict[str, List[dict]] = collections.defaultdict(list)
    base_count = 0
    if getattr(args, 'base_table_objects', None):
        base_path = Path(args.base_table_objects)
        for sha, source_iid, row in geometry_rows_from_base(base_path):
            image = add_image(sha, source_iid)
            image['source_paths'].add('base_table_set:' + source_iid)
            if row.get('source_path'):
                image['source_paths'].add(row['source_path'])
            image['scan_datasets'].add('base_table_set_434')
            if row.get('primary_fid'):
                image['fid_values'].add(row['primary_fid'].upper())
            if row.get('cpu'):
                image['cpu_tags'].add(row['cpu'])
            if row.get('rom_size'):
                image['rom_size_bytes'] = str(row['rom_size'])
            base_rows_by_image[image['image_id']].append(row)
            base_count += 1
    catalogue_files = 0
    for manifest_path, manifest, doc in iter_catalogues(Path(args.catalogue_dir) if getattr(args, 'catalogue_dir', None) else None):
        inp = manifest.get('input', {})
        sha = inp.get('decoded_rom_sha256', '')
        source_path = inp.get('path', manifest_path.name)
        if not sha:
            continue
        image = add_image(sha, source_path)
        key = image['image_id']
        image['source_paths'].add(source_path)
        image['scan_datasets'].add('workbench_structural_catalogue')
        meta = doc.get('manifest', {}).get('summary', {}) or {}
        if meta:
            image['helper_count'] = max(image['helper_count'] or 0, parse_int(meta.get('helper_count')) or 0)
            image['call_count'] = max(image['call_count'] or 0, parse_int(meta.get('call_count')) or 0)
            image['resolved_calls'] = max(image['resolved_calls'] or 0, parse_int(meta.get('resolved_call_count')) or 0)
            image['table_count'] = max(image['table_count'] or 0, parse_int(meta.get('unique_resolved_table_bases')) or 0)
        if key not in base_rows_by_image:
            image['table_rows'].extend(geometry_rows_from_catalogue(doc))
        catalogue_files += 1
    if getattr(args, 'target_register', None):
        target_reg_path = Path(args.target_register)
        pinned_target_sha = str(getattr(args, 'target_decoded_sha256', '') or '').strip().lower()
        for sha, row in geometry_rows_from_target_register(target_reg_path, pinned_target_sha):
            image = add_image(sha, str(target_reg_path))
            if image['table_rows'] or base_rows_by_image.get(image['image_id']):
                continue
            image['source_paths'].add(str(target_reg_path))
            image['scan_datasets'].add('el19a_target_register')
            if row.get('primary_fid'):
                image['fid_values'].add(row['primary_fid'].upper())
            if row.get('cpu'):
                image['cpu_tags'].add(row['cpu'])
            if row.get('rom_size'):
                image['rom_size_bytes'] = str(row['rom_size'])
            base_rows_by_image[image['image_id']].append(row)
    fid_by_norm: Dict[str, List[dict]] = collections.defaultdict(list)
    for row in ecu_fid_rows:
        for key_name in ('FID', 'ECUID'):
            value = norm_code(row.get(key_name, ''))
            if value:
                fid_by_norm[value].append({'namespace': key_name, 'record': row})
    code_patterns = [(code, re.compile('(?<![A-Z0-9])' + re.escape(code) + '(?![A-Z0-9])', re.I)) for code in sorted(code_by_norm, key=len, reverse=True)]
    identifiers: List[dict] = []
    for image in images.values():
        # matched_codes: code -> {'paths': set, 'filename_token': bool, 'ecu_part_number': bool}
        matched_codes: Dict[str, Dict[str, Any]] = {}
        for source_path in image['source_paths']:
            basename = Path(source_path).name.upper()
            for code, pattern in code_patterns:
                if pattern.search(basename):
                    entry = matched_codes.setdefault(code, {'paths': set(), 'filename_token': False, 'ecu_part_number': False})
                    entry['paths'].add(source_path)
                    entry['filename_token'] = True
            # ECU part-number hypothesis (WO70120): source paths may encode an
            # ECU part number of the form 23710 + <5-char ROM code>, with an
            # optional separator. The 5-char suffix is only joined when it is an
            # exact key in the UpRev master ROM code index, so a matching part
            # number is never treated as an image hash, FID or ECUID.
            for part_match in re.finditer(r'(?<![A-Z0-9])23710[-_]?([A-Z0-9]{5})(?![A-Z0-9])', basename):
                candidate = part_match.group(1)
                if candidate in code_by_norm:
                    entry = matched_codes.setdefault(candidate, {'paths': set(), 'filename_token': False, 'ecu_part_number': False})
                    entry['paths'].add(source_path)
                    entry['ecu_part_number'] = True
        for code, info in sorted(matched_codes.items()):
            row = code_by_norm[code]
            if info['filename_token'] and info['ecu_part_number']:
                link_basis = 'exact_filename_token+ecu_part_number_23710_prefix'
                link_status = 'EXACT_CATALOGUE_CODE_MATCH'
            elif info['filename_token']:
                link_basis = 'exact_filename_token'
                link_status = 'EXACT_CATALOGUE_CODE_MATCH'
            else:
                link_basis = 'ecu_part_number_23710_prefix'
                link_status = 'EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER'
            identifiers.append({'image_id': image['image_id'], 'identifier_namespace': 'UPREV_ROM_CODE', 'identifier': row.get('ROM_ID_AsListed', code), 'normalized_identifier': code, 'link_basis': link_basis, 'link_status': link_status, 'match_confidence': 'HIGH_FOR_CODE_TOKEN' if info['filename_token'] else 'HIGH_FOR_ECU_PART_NUMBER', 'master_rom_id': row.get('MasterROM_ID', ''), 'is_master_rom': row.get('IsMasterROM', ''), 'model': row.get('Model', ''), 'make': row.get('Make', ''), 'vehicle_year': row.get('VehicleYear', ''), 'engine_code': row.get('EngineCode', ''), 'transmission': row.get('Transmission', ''), 'source_line': row.get('SourceLine', ''), 'source_paths': ';'.join(sorted(info['paths']))})
        for fid in sorted(image['fid_values']):
            f_norm = norm_code(fid)
            exact = fid_by_norm.get(f_norm, [])
            if exact:
                for hit in exact:
                    r = hit['record']
                    identifiers.append({'image_id': image['image_id'], 'identifier_namespace': 'NISSAN_' + hit['namespace'], 'identifier': fid, 'normalized_identifier': f_norm, 'link_basis': 'exact_fid_or_ecuid', 'link_status': 'EXACT_IN_ECU_FID_INVENTORY', 'match_confidence': 'EXACT_IDENTIFIER', 'master_rom_id': '', 'is_master_rom': '', 'model': r.get('Model', ''), 'make': 'Nissan', 'vehicle_year': r.get('YearText', ''), 'engine_code': r.get('EngineText', ''), 'transmission': '', 'source_line': r.get('SourceLine', ''), 'source_paths': ';'.join(sorted(image['source_paths']))})
                    ecuid = norm_code(r.get('ECUID', '')) if hit['namespace'] == 'FID' else ''
                    if ecuid and ecuid in code_by_norm:
                        code_row = code_by_norm[ecuid]
                        identifiers.append({'image_id': image['image_id'], 'identifier_namespace': 'UPREV_ROM_CODE', 'identifier': code_row.get('ROM_ID_AsListed', ecuid), 'normalized_identifier': ecuid, 'link_basis': 'exact_ecuid_to_catalogue_code_via_fid_inventory', 'link_status': 'EXACT_CATALOGUE_CODE_VIA_ECUID', 'match_confidence': 'EXACT_ECUID_CROSSWALK', 'master_rom_id': code_row.get('MasterROM_ID', ''), 'is_master_rom': code_row.get('IsMasterROM', ''), 'model': code_row.get('Model', ''), 'make': code_row.get('Make', ''), 'vehicle_year': code_row.get('VehicleYear', ''), 'engine_code': code_row.get('EngineCode', ''), 'transmission': code_row.get('Transmission', ''), 'source_line': code_row.get('SourceLine', ''), 'source_paths': ';'.join(sorted(image['source_paths']))})
            else:
                prefix_hits = []
                for candidate, hits in fid_by_norm.items():
                    if min(len(candidate), len(f_norm)) >= 8 and (candidate.startswith(f_norm) or f_norm.startswith(candidate)):
                        prefix_hits.extend(((candidate, hit) for hit in hits))
                for candidate, hit in prefix_hits:
                    r = hit['record']
                    identifiers.append({'image_id': image['image_id'], 'identifier_namespace': 'NISSAN_' + hit['namespace'], 'identifier': fid, 'normalized_identifier': f_norm, 'link_basis': 'prefix_candidate_not_identity', 'link_status': 'PREFIX_CANDIDATE', 'match_confidence': 'LOW_UNCONFIRMED', 'master_rom_id': '', 'is_master_rom': '', 'model': r.get('Model', ''), 'make': 'Nissan', 'vehicle_year': r.get('YearText', ''), 'engine_code': r.get('EngineText', ''), 'transmission': '', 'source_line': r.get('SourceLine', ''), 'source_paths': ';'.join(sorted(image['source_paths']))})
    profiles: Dict[str, dict] = {}
    full_geometry_observations: List[Tuple[str, dict, dict]] = []
    for iid, image in images.items():
        # Prefer the fresh current-workbench catalogue when present; fall back to
        # the pinned 434-layout base set for images without a fresh detailed catalogue.
        rows = list(image['table_rows']) or list(base_rows_by_image.get(iid, []))
        if rows:
            if image['table_count'] is None:
                image['table_count'] = len(rows)
            if image['nontrivial_table_count'] is None:
                image['nontrivial_table_count'] = sum((str(r.get('nontrivial', '')).lower() in ('1', 'true', 'yes') for r in rows))
            if image['helper_count'] is None:
                helpers = {x for r in rows for x in str(r.get('helper_addresses', '')).split(';') if x}
                image['helper_count'] = len(helpers)
            if image['call_count'] is None:
                pcs = {x for r in rows for x in str(r.get('call_pcs', '')).split(';') if x}
                image['call_count'] = len(pcs)
            if image['resolved_calls'] is None:
                image['resolved_calls'] = image['call_count']
        strict = collections.Counter()
        geometry = collections.Counter()
        payloads = collections.defaultdict(set)
        payload_hashes = set()
        for row in rows:
            address = parse_int(row.get('address'))
            length = parse_int(row.get('byte_length'))
            kind = str(row.get('kind', ''))
            etype = str(row.get('element_type', ''))
            width = parse_int(row.get('element_width_bytes'))
            dim1 = parse_int(row.get('dim1'))
            dim2 = parse_int(row.get('dim2'))
            ax1 = str(row.get('axis1_storage_type', ''))
            ax2 = str(row.get('axis2_storage_type', ''))
            byte_order = str(row.get('byte_order', 'unknown'))
            sig_geometry = (kind, etype, width, byte_order, dim1, dim2, ax1, ax2)
            sig_strict = (address, length, *sig_geometry)
            geometry[sig_geometry] += 1
            strict[sig_strict] += 1
            ph = str(row.get('payload_sha256', ''))
            if ph:
                payload_hashes.add(ph)
                payloads[ph].add(address)
        unique_shapes = len(geometry)
        profile = {'image_id': iid, 'decoded_rom_sha256': image['decoded_rom_sha256'], 'cpu_tags': sorted(image['cpu_tags']), 'fid_values': sorted(image['fid_values']), 'rom_size_bytes': image['rom_size_bytes'], 'source_paths': sorted(image['source_paths']), 'scan_datasets': sorted(image['scan_datasets']), 'profile_basis': 'FULL_GEOMETRY' if rows else 'SUMMARY_ONLY', 'structural_observation_count': sum(strict.values()), 'unique_geometry_signatures': unique_shapes, 'strict_signature_count': len(strict), 'payload_hash_count': len(payload_hashes), 'strict_counter': strict, 'geometry_counter': geometry, 'payload_hashes': payload_hashes, 'payload_addresses': payloads, 'table_kinds': collections.Counter((str(r.get('kind', '')) for r in rows)), 'helper_count': image['helper_count'], 'call_count': image['call_count'], 'resolved_calls': image['resolved_calls'], 'table_count': image['table_count'], 'nontrivial_table_count': image['nontrivial_table_count']}
        profiles[iid] = profile
        if profile['profile_basis'] == 'FULL_GEOMETRY':
            for row in rows:
                full_geometry_observations.append((iid, profile, row))
    code_hashes_by_sha: Dict[str, set] = collections.defaultdict(set)
    ref_index_doc: dict = {}
    if getattr(args, 'reference_index', None):
        ref_index_doc = load_json(Path(args.reference_index))
        for code_hash, entries in ref_index_doc.get('lookups', {}).get('code_hash_index', {}).items():
            for entry in entries:
                sha = entry.get('decoded_rom_sha256', '').lower()
                if sha:
                    code_hashes_by_sha[sha].add(code_hash)
    full_ids = [iid for iid, p in profiles.items() if p['profile_basis'] == 'FULL_GEOMETRY']
    shape_document_frequency = collections.Counter()
    for iid in full_ids:
        shape_document_frequency.update(set(profiles[iid]['geometry_counter']))
    profile_count = max(1, len(full_ids))

    def rare_geometry_jaccard(ca: collections.Counter, cb: collections.Counter) -> Tuple[float, float]:
        weighted_intersection = 0.0
        weighted_union = 0.0
        for sig in set(ca) | set(cb):
            df = shape_document_frequency.get(sig, 0)
            weight = math.log((profile_count + 1) / (df + 1))
            weighted_intersection += min(ca.get(sig, 0), cb.get(sig, 0)) * weight
            weighted_union += max(ca.get(sig, 0), cb.get(sig, 0)) * weight
        return (weighted_intersection / weighted_union if weighted_union else 0.0, weighted_intersection)
    def normalize_model_year(raw_value: str) -> Tuple[str, str]:
        """Normalize a model-year string. Returns (normalized, status)."""
        value = str(raw_value or '').strip()
        if not value:
            return '', 'UNRESOLVED_MISSING'
        if re.fullmatch(r'\d{4}', value):
            return value, 'NORMALIZED_FOUR_DIGIT'
        if re.fullmatch(r'\d{2}', value):
            return '20' + value, 'NORMALIZED_TWO_DIGIT'
        if re.search(r'[-/]', value):
            return '', 'UNRESOLVED_RANGE'
        if re.fullmatch(r'\d{1,3}', value) or re.fullmatch(r'\d{5,}', value):
            return '', 'UNRESOLVED_MALFORMED'
        return '', 'UNRESOLVED_NON_YEAR'

    metadata_by_image: Dict[str, dict] = {}
    for iid in images:
        linked = [r for r in identifiers if r['image_id'] == iid and r['link_status'] in ('EXACT_CATALOGUE_CODE_MATCH', 'EXACT_CATALOGUE_CODE_VIA_ECUID', 'EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER')]
        linked += [r for r in identifiers if r['image_id'] == iid and r['identifier_namespace'].startswith('NISSAN_') and (r['link_status'] == 'EXACT_IN_ECU_FID_INVENTORY')]
        raw_years = sorted({str(r.get('vehicle_year', '')).strip() for r in linked if str(r.get('vehicle_year', '')).strip()})
        raw_engines = sorted({str(r.get('engine_code', '')).strip() for r in linked if str(r.get('engine_code', '')).strip()})
        raw_models = sorted({str(r.get('model', '')).strip() for r in linked if str(r.get('model', '')).strip()})
        raw_trans = sorted({str(r.get('transmission', '')).strip() for r in linked if str(r.get('transmission', '')).strip()})
        join_bases = sorted({str(r.get('link_status', '')).strip() for r in linked if str(r.get('link_status', '')).strip()})
        if not raw_years:
            norm_year = ''
            year_status = 'UNRESOLVED_MISSING'
        elif len(raw_years) > 1:
            norm_year = ''
            year_status = 'UNRESOLVED_CONFLICTING_SOURCES'
        else:
            norm_year, year_status = normalize_model_year(raw_years[0])
        metadata_by_image[iid] = {
            'models': raw_models,
            'years': raw_years,
            'engines': raw_engines,
            'transmissions': raw_trans,
            'model_year_raw': ';'.join(raw_years),
            'model_year_normalized': norm_year,
            'model_year_status': year_status,
            'model_year_join_basis': ';'.join(join_bases),
            'engine_code': ';'.join(raw_engines),
            'model': ';'.join(raw_models),
        }
    candidate_pairs: Dict[Tuple[str, str], dict] = {}
    for a_id, b_id in itertools.combinations(sorted(full_ids), 2):
        a, b = (profiles[a_id], profiles[b_id])
        strict_j = multiset_jaccard(a['strict_counter'], b['strict_counter'])
        geom_j = multiset_jaccard(a['geometry_counter'], b['geometry_counter'])
        rare_geom_j, rare_geom_common = rare_geometry_jaccard(a['geometry_counter'], b['geometry_counter'])
        shared_payloads = a['payload_hashes'] & b['payload_hashes']
        shared_payload_same_addr = sum((bool(a['payload_addresses'].get(h, set()) & b['payload_addresses'].get(h, set())) for h in shared_payloads))
        code_shared = code_hashes_by_sha.get(a['decoded_rom_sha256'], set()) & code_hashes_by_sha.get(b['decoded_rom_sha256'], set())
        strict_common = sum((a['strict_counter'] & b['strict_counter']).values())
        geometry_common = sum((a['geometry_counter'] & b['geometry_counter']).values())
        reasons = []
        if code_shared:
            reasons.append('IDENTICAL_CODE_REGION_HASH')
        if strict_j >= 0.8 and strict_common >= 12:
            reasons.append('HIGH_STRICT_LAYOUT_OVERLAP')
        if rare_geom_j >= 0.8 and rare_geom_common >= 8:
            reasons.append('SHAPE_PROFILE_SIMILARITY_LEAD')
        elif strict_j >= 0.3 and strict_common >= 20:
            reasons.append('MODERATE_STRICT_LAYOUT_OVERLAP')
        if shared_payload_same_addr >= 12:
            reasons.append('REPEATED_EXACT_PAYLOADS_AT_SAME_ADDRESS')
        if not reasons:
            continue
        score = min(1.0, 0.45 * strict_j + 0.35 * geom_j + (0.2 if code_shared else 0.0))
        candidate_pairs[a_id, b_id] = {'image_a': a_id, 'image_b': b_id, 'relationship_types': ';'.join(reasons), 'relationship_score': round(score, 6), 'strict_layout_jaccard': round(strict_j, 6), 'geometry_multiset_jaccard': round(geom_j, 6), 'rare_geometry_weighted_jaccard': round(rare_geom_j, 6), 'rare_geometry_weighted_common': round(rare_geom_common, 6), 'strict_common_observations': strict_common, 'geometry_common_observations': geometry_common, 'shared_payload_hashes': len(shared_payloads), 'shared_payloads_same_address': shared_payload_same_addr, 'shared_code_region_hashes': len(code_shared), 'common_code_hashes': ';'.join(sorted(code_shared)), 'rom_size_a': a['rom_size_bytes'], 'rom_size_b': b['rom_size_bytes'], 'cpu_a': ';'.join(a['cpu_tags']), 'cpu_b': ';'.join(b['cpu_tags']), 'fid_a': ';'.join(a['fid_values']), 'fid_b': ';'.join(b['fid_values']), 'models_a': ';'.join(metadata_by_image[a_id]['models']), 'models_b': ';'.join(metadata_by_image[b_id]['models']), 'years_a': ';'.join(metadata_by_image[a_id]['years']), 'years_b': ';'.join(metadata_by_image[b_id]['years']), 'engines_a': ';'.join(metadata_by_image[a_id]['engines']), 'engines_b': ';'.join(metadata_by_image[b_id]['engines']), 'transmissions_a': ';'.join(metadata_by_image[a_id]['transmissions']), 'transmissions_b': ';'.join(metadata_by_image[b_id]['transmissions']), 'model_year_raw_a': metadata_by_image[a_id].get('model_year_raw', ''), 'model_year_raw_b': metadata_by_image[b_id].get('model_year_raw', ''), 'model_year_a': metadata_by_image[a_id].get('model_year_normalized', ''), 'model_year_b': metadata_by_image[b_id].get('model_year_normalized', ''), 'model_year_status_a': metadata_by_image[a_id].get('model_year_status', ''), 'model_year_status_b': metadata_by_image[b_id].get('model_year_status', ''), 'model_year_join_basis_a': metadata_by_image[a_id].get('model_year_join_basis', ''), 'model_year_join_basis_b': metadata_by_image[b_id].get('model_year_join_basis', ''), 'engine_code_a': metadata_by_image[a_id].get('engine_code', ''), 'engine_code_b': metadata_by_image[b_id].get('engine_code', ''), 'model_a': metadata_by_image[a_id].get('model', ''), 'model_b': metadata_by_image[b_id].get('model', ''), 'evidence_boundary': 'STRUCTURAL_FAMILY_CANDIDATE_NOT_SEMANTIC_OR_ECU_IDENTITY'}
    by_fid: Dict[str, List[str]] = collections.defaultdict(list)
    for iid, profile in profiles.items():
        for fid in profile['fid_values']:
            by_fid[fid].append(iid)
    for fid, ids in by_fid.items():
        for a_id, b_id in itertools.combinations(sorted(set(ids)), 2):
            pair = (a_id, b_id)
            if pair in candidate_pairs:
                candidate_pairs[pair]['relationship_types'] += ';SAME_PRIMARY_FID_GROUP'
            else:
                a, b = (profiles[a_id], profiles[b_id])
                candidate_pairs[pair] = {'image_a': a_id, 'image_b': b_id, 'relationship_types': 'SAME_PRIMARY_FID_GROUP', 'relationship_score': 0.0, 'strict_layout_jaccard': '', 'geometry_multiset_jaccard': '', 'strict_common_observations': 0, 'geometry_common_observations': 0, 'rare_geometry_weighted_jaccard': '', 'rare_geometry_weighted_common': 0, 'shared_payload_hashes': 0, 'shared_payloads_same_address': 0, 'shared_code_region_hashes': 0, 'common_code_hashes': '', 'rom_size_a': a['rom_size_bytes'], 'rom_size_b': b['rom_size_bytes'], 'cpu_a': ';'.join(a['cpu_tags']), 'cpu_b': ';'.join(b['cpu_tags']), 'fid_a': fid, 'fid_b': fid, 'models_a': ';'.join(metadata_by_image[a_id]['models']), 'models_b': ';'.join(metadata_by_image[b_id]['models']), 'years_a': ';'.join(metadata_by_image[a_id]['years']), 'years_b': ';'.join(metadata_by_image[b_id]['years']), 'engines_a': ';'.join(metadata_by_image[a_id]['engines']), 'engines_b': ';'.join(metadata_by_image[b_id]['engines']), 'transmissions_a': ';'.join(metadata_by_image[a_id]['transmissions']), 'transmissions_b': ';'.join(metadata_by_image[b_id]['transmissions']), 'model_year_raw_a': metadata_by_image[a_id].get('model_year_raw', ''), 'model_year_raw_b': metadata_by_image[b_id].get('model_year_raw', ''), 'model_year_a': metadata_by_image[a_id].get('model_year_normalized', ''), 'model_year_b': metadata_by_image[b_id].get('model_year_normalized', ''), 'model_year_status_a': metadata_by_image[a_id].get('model_year_status', ''), 'model_year_status_b': metadata_by_image[b_id].get('model_year_status', ''), 'model_year_join_basis_a': metadata_by_image[a_id].get('model_year_join_basis', ''), 'model_year_join_basis_b': metadata_by_image[b_id].get('model_year_join_basis', ''), 'engine_code_a': metadata_by_image[a_id].get('engine_code', ''), 'engine_code_b': metadata_by_image[b_id].get('engine_code', ''), 'model_a': metadata_by_image[a_id].get('model', ''), 'model_b': metadata_by_image[b_id].get('model', ''), 'evidence_boundary': 'FID_GROUP_ONLY_STRUCTURAL_OR_PHYSICAL_IDENTITY_NOT_ESTABLISHED'}
    relationships = sorted(candidate_pairs.values(), key=lambda r: (-float(r['relationship_score']), -int(r['shared_payload_hashes']), r['image_a'], r['image_b']))
    parent = {iid: iid for iid in images}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = (find(a), find(b))
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    for rel in relationships:
        kinds = rel['relationship_types']
        strict_j = float(rel['strict_layout_jaccard'] or 0)
        if 'IDENTICAL_CODE_REGION_HASH' in kinds or (strict_j >= 0.8 and int(rel['strict_common_observations']) >= 12):
            union(rel['image_a'], rel['image_b'])
    groups: Dict[str, List[str]] = collections.defaultdict(list)
    for iid in images:
        groups[find(iid)].append(iid)
    components = []
    component_by_image = {}
    for root, members in sorted(groups.items()):
        if len(members) < 2:
            continue
        cid = 'CANDIDATE_FAMILY:' + hashlib.sha256('|'.join(sorted(members)).encode()).hexdigest()[:12]
        for iid in members:
            component_by_image[iid] = cid
        components.append({'candidate_component_id': cid, 'image_count': len(members), 'image_ids': ';'.join(sorted(members)), 'status': 'STRICT_LAYOUT_CANDIDATE_COMPONENT_NOT_VERIFIED_FAMILY'})

    # WO70049: typed XML-payload evidence crosswalk. It is emitted after the
    # structural components are known but never feeds the clustering algorithm.
    payload_records = list((ref_index_doc.get('xml_table_payload') or {}).get('records') or [])
    xml_payload_index = ref_index_doc.get('xml_table_payload') or {}
    xml_crosswalk_rows, xml_crosswalk_summary = build_xml_payload_crosswalk(
        payload_records,
        full_geometry_observations,
        component_by_image=component_by_image,
        target_sha256=str(getattr(args, 'target_decoded_sha256', '') or ''),
        identity_binding_summary=xml_payload_index.get('identity_binding') or {},
    )

    by_master_rom: Dict[str, List[str]] = collections.defaultdict(list)
    for identifier in identifiers:
        master_id = norm_code(identifier.get('master_rom_id', ''))
        if identifier.get('identifier_namespace') == 'UPREV_ROM_CODE' and identifier.get('link_status') in ('EXACT_CATALOGUE_CODE_MATCH', 'EXACT_CATALOGUE_CODE_VIA_ECUID', 'EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER') and master_id:
            by_master_rom[master_id].append(identifier['image_id'])
    for master_id, ids in by_master_rom.items():
        for a_id, b_id in itertools.combinations(sorted(set(ids)), 2):
            pair = (a_id, b_id)
            if pair in candidate_pairs:
                if 'CATALOGUE_MASTER_ROM_GROUP' not in candidate_pairs[pair]['relationship_types']:
                    candidate_pairs[pair]['relationship_types'] += ';CATALOGUE_MASTER_ROM_GROUP'
            else:
                a, b = (profiles[a_id], profiles[b_id])
                candidate_pairs[pair] = {'image_a': a_id, 'image_b': b_id, 'relationship_types': 'CATALOGUE_MASTER_ROM_GROUP', 'relationship_score': 0.0, 'strict_layout_jaccard': '', 'geometry_multiset_jaccard': '', 'rare_geometry_weighted_jaccard': '', 'rare_geometry_weighted_common': 0, 'strict_common_observations': 0, 'geometry_common_observations': 0, 'shared_payload_hashes': 0, 'shared_payloads_same_address': 0, 'shared_code_region_hashes': 0, 'common_code_hashes': '', 'rom_size_a': a['rom_size_bytes'], 'rom_size_b': b['rom_size_bytes'], 'cpu_a': ';'.join(a['cpu_tags']), 'cpu_b': ';'.join(b['cpu_tags']), 'fid_a': ';'.join(a['fid_values']), 'fid_b': ';'.join(b['fid_values']), 'models_a': ';'.join(metadata_by_image[a_id]['models']), 'models_b': ';'.join(metadata_by_image[b_id]['models']), 'years_a': ';'.join(metadata_by_image[a_id]['years']), 'years_b': ';'.join(metadata_by_image[b_id]['years']), 'engines_a': ';'.join(metadata_by_image[a_id]['engines']), 'engines_b': ';'.join(metadata_by_image[b_id]['engines']), 'transmissions_a': ';'.join(metadata_by_image[a_id]['transmissions']), 'transmissions_b': ';'.join(metadata_by_image[b_id]['transmissions']), 'model_year_raw_a': metadata_by_image[a_id].get('model_year_raw', ''), 'model_year_raw_b': metadata_by_image[b_id].get('model_year_raw', ''), 'model_year_a': metadata_by_image[a_id].get('model_year_normalized', ''), 'model_year_b': metadata_by_image[b_id].get('model_year_normalized', ''), 'model_year_status_a': metadata_by_image[a_id].get('model_year_status', ''), 'model_year_status_b': metadata_by_image[b_id].get('model_year_status', ''), 'model_year_join_basis_a': metadata_by_image[a_id].get('model_year_join_basis', ''), 'model_year_join_basis_b': metadata_by_image[b_id].get('model_year_join_basis', ''), 'engine_code_a': metadata_by_image[a_id].get('engine_code', ''), 'engine_code_b': metadata_by_image[b_id].get('engine_code', ''), 'model_a': metadata_by_image[a_id].get('model', ''), 'model_b': metadata_by_image[b_id].get('model', ''), 'evidence_boundary': 'CATALOGUE_MASTER_ROM_GROUP_ONLY_NOT_STRUCTURAL_FAMILY_PROOF'}
    relationships = sorted(candidate_pairs.values(), key=lambda r: (-float(r['relationship_score']), -int(r['shared_payload_hashes']), r['image_a'], r['image_b']))
    group_members: Dict[Tuple[str, str], List[dict]] = collections.defaultdict(list)
    for row in crosswalk_rows:
        group_members[str(row.get('SourceLine', '')), norm_code(row.get('MasterROM_ID', ''))].append(row)
    master_group_rows = []
    for (source_line, master_id), members in sorted(group_members.items()):
        master_rows = [r for r in members if str(r.get('IsMasterROM', '')).upper() == 'YES']
        anchor = master_rows[0] if master_rows else members[0]
        master_group_rows.append({'master_group_id': f'UPREV_MASTER_GROUP:{source_line}:{master_id}', 'master_rom_id': anchor.get('MasterROM_ID', master_id), 'model': anchor.get('Model', ''), 'make': anchor.get('Make', ''), 'vehicle_year': anchor.get('VehicleYear', ''), 'engine_code': anchor.get('EngineCode', ''), 'transmission': anchor.get('Transmission', ''), 'rom_code_count': len(members), 'rom_codes': ';'.join(sorted({r.get('ROM_ID_AsListed', '') for r in members})), 'master_flagged_code_count': len(master_rows), 'source_line': source_line, 'source_url': anchor.get('SourceURL', '')})
    image_rows = []
    for iid, img in sorted(images.items()):
        profile = profiles[iid]
        exact_codes = [r for r in identifiers if r['image_id'] == iid and r['identifier_namespace'] == 'UPREV_ROM_CODE' and (r['link_status'] in ('EXACT_CATALOGUE_CODE_MATCH', 'EXACT_CATALOGUE_CODE_VIA_ECUID', 'EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER'))]
        exact_fids = [r for r in identifiers if r['image_id'] == iid and r['identifier_namespace'].startswith('NISSAN_') and (r['link_status'] == 'EXACT_IN_ECU_FID_INVENTORY')]
        years = sorted({r['vehicle_year'] for r in exact_codes if r['vehicle_year']})
        image_rows.append([iid, img['decoded_rom_sha256'], img['rom_size_bytes'], ';'.join(sorted(img['cpu_tags'])), ';'.join(sorted(img['fid_values'])), ';'.join(sorted(img['loader_values'])), ';'.join(sorted(img['scan_datasets'])), len(img['source_paths']), ';'.join(sorted(img['source_paths'])), len({r['normalized_identifier'] for r in exact_codes}), len(exact_fids), ';'.join(sorted({r['identifier'] for r in exact_codes})), ';'.join(sorted({r['master_rom_id'] for r in exact_codes if r['master_rom_id']})), ';'.join(sorted({r['is_master_rom'] for r in exact_codes if r['is_master_rom']})), ';'.join(years), profile['profile_basis'], profile['structural_observation_count'], profile['unique_geometry_signatures'], profile['helper_count'], profile['call_count'], profile['resolved_calls'], profile['table_count'], profile['nontrivial_table_count'], component_by_image.get(iid, '')])
    profile_rows = []
    for iid, p in sorted(profiles.items()):
        profile_rows.append([iid, p['decoded_rom_sha256'], p['profile_basis'], p['rom_size_bytes'], ';'.join(p['cpu_tags']), ';'.join(p['fid_values']), p['structural_observation_count'], p['unique_geometry_signatures'], p['strict_signature_count'], p['payload_hash_count'], json.dumps(dict(sorted(p['table_kinds'].items())), sort_keys=True), p['helper_count'], p['call_count'], p['resolved_calls'], p['table_count'], p['nontrivial_table_count'], component_by_image.get(iid, ''), ';'.join(p['scan_datasets']), ';'.join(p['source_paths'])])
    generation = collections.defaultdict(lambda: {'images': set(), 'full': set(), 'summary': set(), 'observations': 0, 'tables': []})
    for ident in identifiers:
        if ident['link_status'] not in ('EXACT_CATALOGUE_CODE_MATCH', 'EXACT_CATALOGUE_CODE_VIA_ECUID', 'EXACT_IN_ECU_FID_INVENTORY'):
            continue
        basis = 'UPREV_ROM_CODE' if ident['identifier_namespace'] == 'UPREV_ROM_CODE' else 'ECU_FID_INVENTORY'
        key = (basis, ident.get('make', ''), ident.get('model', ''), ident.get('vehicle_year', ''), ident.get('engine_code', ''), ident.get('transmission', ''))
        iid = ident['image_id']
        generation[key]['images'].add(iid)
        if profiles[iid]['profile_basis'] == 'FULL_GEOMETRY':
            generation[key]['full'].add(iid)
            generation[key]['observations'] += profiles[iid]['structural_observation_count']
        else:
            generation[key]['summary'].add(iid)
        if profiles[iid]['table_count'] is not None:
            generation[key]['tables'].append(profiles[iid]['table_count'])
    generation_rows = []
    for key, values in sorted(generation.items()):
        basis, make, model, year, engine, trans = key
        vals = values['tables']
        generation_rows.append([basis, make, model, year, engine, trans, len(values['images']), len(values['full']), len(values['summary']), values['observations'], min(vals) if vals else '', round(statistics.median(vals), 2) if vals else '', max(vals) if vals else ''])
    ident_fields = ['image_id', 'identifier_namespace', 'identifier', 'normalized_identifier', 'link_basis', 'link_status', 'match_confidence', 'master_rom_id', 'is_master_rom', 'model', 'make', 'vehicle_year', 'engine_code', 'transmission', 'source_line', 'source_paths']
    ident_rows = [[r.get(k, '') for k in ident_fields] for r in identifiers]
    scan_fields = ['dataset', 'source_path', 'filename', 'scan_status', 'decoded_rom_sha256', 'container_sha256', 'image_id', 'error', 'input_key', 'codec', 'source_count', 'file_inventory_match_count', 'file_inventory_paths', 'file_inventory_classifications', 'rom_size_bytes', 'cpu_tags', 'fid_tags', 'loader', 'helpers', 'helper_kinds', 'call_sites', 'resolved_calls', 'unique_tables', 'detailed_positive_431_match']
    scan_out_rows = [[r.get(k, '') for k in scan_fields] for r in scan_sources]
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    full_geometry_object_export = write_full_geometry_objects(
        out / 'nissan_rom_full_geometry_table_objects.tsv.gz',
        full_geometry_observations,
        component_by_image,
    )
    write_tsv(out / 'nissan_master_rom_code_index.tsv', list(crosswalk_rows[0].keys()) if crosswalk_rows else [], ([r.get(k, '') for k in crosswalk_rows[0].keys()] for r in crosswalk_rows) if crosswalk_rows else [])
    group_fields = ['master_group_id', 'master_rom_id', 'model', 'make', 'vehicle_year', 'engine_code', 'transmission', 'rom_code_count', 'rom_codes', 'master_flagged_code_count', 'source_line', 'source_url']
    write_tsv(out / 'nissan_master_rom_groups.tsv', group_fields, ([g.get(k, '') for k in group_fields] for g in master_group_rows))
    write_tsv(out / 'nissan_rom_image_index.tsv', ['image_id', 'decoded_rom_sha256', 'rom_size_bytes', 'cpu_tags', 'nissan_fid_values', 'loader_values', 'scan_datasets', 'source_count', 'source_paths', 'exact_catalogue_code_links', 'exact_fid_inventory_links', 'observed_rom_codes', 'master_rom_groups', 'master_status_values', 'catalogue_vehicle_years', 'profile_basis', 'structural_observation_count', 'unique_geometry_signatures', 'helper_count', 'call_count', 'resolved_calls', 'table_count', 'nontrivial_table_count', 'candidate_component_id'], image_rows)
    write_tsv(out / 'nissan_rom_scan_sources.tsv', scan_fields, scan_out_rows)
    mass_result_fields = list(mass_scan_rows[0].keys()) if mass_scan_rows else ['input_key', 'codec', 'input_sha256', 'source', 'source_count', 'status', 'decoded_rom_sha256', 'rom_size_bytes', 'cpu_tags', 'fid_tags', 'loader', 'helpers', 'helper_kinds', 'call_sites', 'resolved_calls', 'unique_tables', 'error']
    mass_result_fields += ['image_id', 'detailed_positive_431_match', 'file_inventory_match_count', 'file_inventory_paths', 'file_inventory_classifications']
    mass_result_out = []
    for row in mass_scan_rows:
        input_sha = (row.get('input_sha256') or '').strip().lower()
        decoded_sha = (row.get('decoded_rom_sha256') or '').strip().lower()
        matches = inventory_by_sha.get(input_sha, [])
        values = dict(row)
        values.update({
            'image_id': image_key(decoded_sha, row.get('source', '')) if row.get('status') == 'SCANNED' and decoded_sha else '',
            'detailed_positive_431_match': 'YES' if decoded_sha and decoded_sha in detailed_dat_sha else 'NO',
            'file_inventory_match_count': len(matches),
            'file_inventory_paths': ';'.join(sorted({item.get('relative', '') for item in matches if item.get('relative')})),
            'file_inventory_classifications': ';'.join(sorted({item.get('classification', '') for item in matches if item.get('classification')}))
        })
        mass_result_out.append([values.get(key, '') for key in mass_result_fields])
    write_tsv(out / 'nissan_historical_mass_scan_results.tsv', mass_result_fields, mass_result_out)
    inventory_fields = list(original_inventory_rows[0].keys()) if original_inventory_rows else ['relative', 'extension', 'size_bytes', 'sha256', 'classification']
    write_tsv(out / 'nissan_original_file_inventory.tsv', inventory_fields, ([row.get(key, '') for key in inventory_fields] for row in original_inventory_rows))
    mass_link_fields = ['input_sha256', 'join_status', 'scan_result_row_count', 'scan_input_keys', 'scan_codecs', 'scan_statuses', 'scan_source_references', 'decoded_rom_sha256s', 'image_ids', 'file_inventory_row_count', 'file_inventory_paths', 'file_inventory_classifications', 'sha256_pair_count']
    write_tsv(out / 'nissan_mass_scan_input_hash_links.tsv', mass_link_fields, ([row.get(key, '') for key in mass_link_fields] for row in mass_hash_link_rows))
    write_tsv(out / 'nissan_rom_identifier_links.tsv', ident_fields, ident_rows)
    write_tsv(out / 'nissan_rom_structural_profiles.tsv', ['image_id', 'decoded_rom_sha256', 'profile_basis', 'rom_size_bytes', 'cpu_tags', 'nissan_fid_values', 'structural_observation_count', 'unique_geometry_signatures', 'strict_signature_count', 'payload_hash_count', 'table_kind_counts_json', 'helper_count', 'call_count', 'resolved_calls', 'table_count', 'nontrivial_table_count', 'candidate_component_id', 'scan_datasets', 'source_paths'], profile_rows)
    xml_crosswalk_export = write_tsv_gzip(
        out / 'nissan_xml_table_payload_crosswalk.tsv.gz',
        XML_CROSSWALK_FIELDS,
        ([row.get(field, '') for field in XML_CROSSWALK_FIELDS] for row in xml_crosswalk_rows),
    )
    write_tsv(out / 'nissan_rom_generation_summary.tsv', ['metadata_basis', 'make', 'model', 'vehicle_year', 'engine_code', 'transmission', 'unique_images', 'full_geometry_images', 'summary_only_images', 'structural_observations', 'min_scanned_table_count', 'median_scanned_table_count', 'max_scanned_table_count'], generation_rows)
    rel_fields = list(relationships[0].keys()) if relationships else ['image_a', 'image_b', 'relationship_types', 'relationship_score', 'strict_layout_jaccard', 'geometry_multiset_jaccard', 'rare_geometry_weighted_jaccard', 'rare_geometry_weighted_common', 'strict_common_observations', 'geometry_common_observations', 'shared_payload_hashes', 'shared_payloads_same_address', 'shared_code_region_hashes', 'common_code_hashes', 'rom_size_a', 'rom_size_b', 'cpu_a', 'cpu_b', 'fid_a', 'fid_b', 'models_a', 'models_b', 'years_a', 'years_b', 'engines_a', 'engines_b', 'transmissions_a', 'transmissions_b', 'evidence_boundary']
    write_tsv(out / 'nissan_rom_family_relationships.tsv', rel_fields, ([r.get(k, '') for k in rel_fields] for r in relationships))
    write_tsv(out / 'nissan_rom_candidate_components.tsv', ['candidate_component_id', 'image_count', 'image_ids', 'status'], ([r[k] for k in ('candidate_component_id', 'image_count', 'image_ids', 'status')] for r in components))
    source_paths = [getattr(args, 'rom_id_crosswalk', None), getattr(args, 'vehicle_catalog', None), getattr(args, 'ecu_fid_catalog', None), getattr(args, 'scan_inventory', None), getattr(args, 'dat_scan_index', None), getattr(args, 'base_table_objects', None), getattr(args, 'reference_index', None), getattr(args, 'mass_scan_results', None), getattr(args, 'mass_file_inventory', None)]
    inputs = {}
    for p in source_paths:
        if p:
            pp = Path(p)
            if pp.exists():
                inputs[str(pp)] = {'sha256': sha256_file(pp), 'bytes': pp.stat().st_size}
    mass_status_counts = collections.Counter((row.get('status') or 'UNKNOWN').upper() for row in mass_scan_rows)
    inventory_class_counts = collections.Counter((row.get('classification') or 'UNKNOWN') for row in original_inventory_rows)
    mass_scanned_rows = [row for row in mass_scan_rows if (row.get('status') or '').upper() == 'SCANNED']
    mass_decoded_hashes = {(row.get('decoded_rom_sha256') or '').strip().lower() for row in mass_scanned_rows if row.get('decoded_rom_sha256')}
    matched_mass_rows = [row for row in mass_scan_rows if (row.get('input_sha256') or '').strip().lower() in inventory_by_sha]
    mass_scan_hash_groups = len(mass_rows_by_input_sha)
    inventory_sha_rows = [row for row in original_inventory_rows if (row.get('sha256') or '').strip()]
    exact_hash_groups = sum((1 for sha in mass_rows_by_input_sha if sha in inventory_by_sha))
    exact_hash_pair_count = sum((len(mass_rows_by_input_sha[sha]) * len(inventory_by_sha[sha]) for sha in mass_rows_by_input_sha if sha in inventory_by_sha))
    _meta_images = list(metadata_by_image.values())
    _meta_year_norm = sum(1 for m in _meta_images if m.get('model_year_normalized'))
    _meta_year_missing = sum(1 for m in _meta_images if m.get('model_year_status') == 'UNRESOLVED_MISSING')
    _meta_year_conflict = sum(1 for m in _meta_images if m.get('model_year_status') == 'UNRESOLVED_CONFLICTING_SOURCES')
    _meta_year_two = sum(1 for m in _meta_images if m.get('model_year_status') == 'NORMALIZED_TWO_DIGIT')
    _meta_year_malformed = sum(1 for m in _meta_images if m.get('model_year_status') in ('UNRESOLVED_MALFORMED', 'UNRESOLVED_NON_YEAR', 'UNRESOLVED_RANGE'))
    _meta_engine = sum(1 for m in _meta_images if m.get('engine_code'))
    _meta_model = sum(1 for m in _meta_images if m.get('model'))
    _meta_join = {}
    for m in _meta_images:
        for b in str(m.get('model_year_join_basis', '')).split(';'):
            if b:
                _meta_join[b] = _meta_join.get(b, 0) + 1
    _edges_year_a = sum(1 for r in relationships if r.get('model_year_a'))
    _edges_year_b = sum(1 for r in relationships if r.get('model_year_b'))
    _edges_engine_a = sum(1 for r in relationships if r.get('engine_code_a'))
    _edges_engine_b = sum(1 for r in relationships if r.get('engine_code_b'))
    summary = {'schema': SCHEMA, 'profile_schema': PROFILE_SCHEMA, 'xml_crosswalk_schema': XML_CROSSWALK_SCHEMA, 'xml_table_payload_crosswalk_rows': len(xml_crosswalk_rows), 'xml_table_payload_crosswalk_export': xml_crosswalk_export, 'xml_table_payload_crosswalk_summary': xml_crosswalk_summary, 'master_rom_code_rows': len(crosswalk_rows), 'master_rom_groups': len(master_group_rows), 'master_rom_ids': len(code_by_norm), 'master_flagged_rows': sum((r.get('IsMasterROM', '') == 'YES' for r in crosswalk_rows)), 'vehicle_catalog_rows': len(vehicle_rows), 'ecu_fid_inventory_rows': len(ecu_fid_rows), 'scan_inventory_rows': len(scan_rows), 'direct_dat_detailed_rows': len(dat_rows), 'historical_mass_scan_result_rows': len(mass_scan_rows), 'historical_mass_scan_unique_input_hashes': mass_scan_hash_groups, 'historical_mass_scan_status_counts': dict(sorted(mass_status_counts.items())), 'historical_mass_scan_scanned_rows': mass_status_counts.get('SCANNED', 0), 'historical_mass_scan_load_rejected_rows': mass_status_counts.get('LOAD_REJECTED', 0), 'historical_mass_scan_unique_decoded_images': len(mass_decoded_hashes), 'historical_mass_scan_detailed_positive_match_rows': sum((1 for row in mass_scan_rows if (row.get('decoded_rom_sha256') or '').strip().lower() in detailed_dat_sha and (row.get('status') or '').upper() == 'SCANNED')), 'historical_mass_scan_exact_file_sha_match_result_rows': len(matched_mass_rows), 'historical_mass_scan_unmatched_input_sha256_groups': sum((1 for sha in mass_rows_by_input_sha if sha not in inventory_by_sha)), 'historical_mass_scan_unmatched_file_sha_result_rows': len(mass_scan_rows) - len(matched_mass_rows), 'original_file_inventory_rows': len(original_inventory_rows), 'original_file_inventory_class_counts': dict(sorted(inventory_class_counts.items())), 'original_file_inventory_rows_with_sha256': len(inventory_sha_rows), 'original_file_inventory_rows_without_sha256': len(original_inventory_rows) - len(inventory_sha_rows), 'mass_scan_exact_sha256_link_groups': exact_hash_groups, 'mass_scan_exact_sha256_pair_relations': exact_hash_pair_count, 'mass_scan_inventory_only_sha256_rows': sum((1 for row in inventory_sha_rows if (row.get('sha256') or '').lower() not in mass_rows_by_input_sha)), 'unique_decoded_images': len(images), 'source_scan_records': len(scan_sources), 'image_profile_full_geometry': sum((p['profile_basis'] == 'FULL_GEOMETRY' for p in profiles.values())), 'image_profile_summary_only': sum((p['profile_basis'] == 'SUMMARY_ONLY' for p in profiles.values())), 'base_table_object_rows': base_count, 'full_geometry_table_objects': full_geometry_object_export, 'scanner_catalogue_files': catalogue_files, 'identifier_links': len(identifiers), 'exact_ecuid_to_catalogue_code_links': sum((r.get('link_status') == 'EXACT_CATALOGUE_CODE_VIA_ECUID' for r in identifiers)), 'family_relationship_edges': len(relationships), 'candidate_components': len(components), 'component_images': sum((len(r['image_ids'].split(';')) for r in components)), 'relationship_policy': 'exact code-region hashes and strict address+geometry overlap can form candidate components; address-ignored shape similarity, payload reuse, same-FID and master-ROM-group links remain separate leads and never imply semantic identity', 'metadata_normalization_distinct_images': len(_meta_images),
'metadata_normalization_images_with_normalized_year': _meta_year_norm,
'metadata_normalization_images_year_missing': _meta_year_missing,
'metadata_normalization_images_year_conflicting_sources': _meta_year_conflict,
'metadata_normalization_images_year_two_digit_normalized': _meta_year_two,
'metadata_normalization_images_year_unresolved': _meta_year_malformed,
'metadata_normalization_images_with_engine_code': _meta_engine,
'metadata_normalization_images_with_model': _meta_model,
'metadata_normalization_join_basis_counts': _meta_join,
'metadata_normalization_relationship_edges_with_model_year_a': _edges_year_a,
'metadata_normalization_relationship_edges_with_model_year_b': _edges_year_b,
'metadata_normalization_relationship_edges_with_engine_code_a': _edges_engine_a,
'metadata_normalization_relationship_edges_with_engine_code_b': _edges_engine_b,
'inputs': inputs}
    image_fields = ['image_id', 'decoded_rom_sha256', 'rom_size_bytes', 'cpu_tags', 'nissan_fid_values', 'loader_values', 'scan_datasets', 'source_count', 'source_paths', 'exact_catalogue_code_links', 'exact_fid_inventory_links', 'observed_rom_codes', 'master_rom_groups', 'master_status_values', 'catalogue_vehicle_years', 'profile_basis', 'structural_observation_count', 'unique_geometry_signatures', 'helper_count', 'call_count', 'resolved_calls', 'table_count', 'nontrivial_table_count', 'candidate_component_id']
    profile_fields = ['image_id', 'decoded_rom_sha256', 'profile_basis', 'rom_size_bytes', 'cpu_tags', 'nissan_fid_values', 'structural_observation_count', 'unique_geometry_signatures', 'strict_signature_count', 'payload_hash_count', 'table_kind_counts_json', 'helper_count', 'call_count', 'resolved_calls', 'table_count', 'nontrivial_table_count', 'candidate_component_id', 'scan_datasets', 'source_paths']
    relationship_fields = ['image_a', 'image_b', 'relationship_types', 'relationship_score', 'evidence_boundary']
    index_json = {'schema': SCHEMA, 'summary': summary, 'xml_table_payload_crosswalk': {'path': 'nissan_xml_table_payload_crosswalk.tsv.gz', 'row_count': len(xml_crosswalk_rows), 'bytes': xml_crosswalk_export['bytes'], 'sha256': xml_crosswalk_export['sha256'], 'schema': XML_CROSSWALK_SCHEMA, 'summary': xml_crosswalk_summary, 'note': 'Full row-level crosswalk is stored in the deterministic compressed TSV companion; this JSON carries only its verified pointer and summary.'}, 'master_rom_codes': crosswalk_rows, 'master_rom_groups': master_group_rows, 'generation_summary': [dict(zip(['metadata_basis', 'make', 'model', 'vehicle_year', 'engine_code', 'transmission', 'unique_images', 'full_geometry_images', 'summary_only_images', 'structural_observations', 'min_scanned_table_count', 'median_scanned_table_count', 'max_scanned_table_count'], row)) for row in generation_rows], 'images': [dict(zip(image_fields, row)) for row in image_rows], 'identifiers': [dict(zip(ident_fields, row)) for row in ident_rows], 'scan_sources': [dict(zip(scan_fields, row)) for row in scan_out_rows], 'structural_profiles': [dict(zip(profile_fields, row)) for row in profile_rows], 'relationships': [{field: r.get(field, '') for field in relationship_fields} for r in relationships], 'relationships_detail': {'path': 'nissan_rom_family_relationships.tsv', 'row_count': len(relationships), 'note': 'Full per-edge evidence fields are in the companion TSV; the JSON projection retains query fields only.'}, 'candidate_components': components}
    write_json(out / 'nissan_rom_family_index.json', index_json)
    write_json(out / 'nissan_rom_family_index_manifest.json', {'schema': SCHEMA + '-manifest', 'summary': summary, 'outputs': {p.name: {'bytes': p.stat().st_size, 'sha256': sha256_file(p)} for p in sorted(out.iterdir()) if p.is_file() and p.name != 'nissan_rom_family_index_manifest.json'}})
    return summary

def cmd_build(ns: argparse.Namespace) -> int:
    summary = build_index(ns)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0

# ---------------------------------------------------------------------------
# mr18-function-lineage-v1 (WO70100): typed function-profile lineage evidence
# ---------------------------------------------------------------------------

FUNCTION_LINEAGE_SCHEMA = 'nissan-mr18-function-lineage-v1'
LINEAGE_BOUNDARY = ('FUNCTION_LINEAGE_LEAD_ONLY; never auto-merges family components; '
                    'never transfers names, units, addresses, dimensions, axes or scales')


def _sparse_cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
    keys = set(a) | set(b)
    dot = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    return dot / (na * nb)


def _set_jaccard(a: set, b: set) -> float:
    union = len(a | b)
    return (len(a & b) / union) if union else 0.0


def _load_lineage_module_context():
    repo_root = Path(__file__).resolve().parent.parent
    tools_dir = repo_root / 'tools'
    for p in (str(repo_root), str(tools_dir)):
        if p not in sys.path:
            sys.path.insert(0, p)
    from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402
    from lib.romtool.profiles.nissan_sh705x import discover_helpers  # noqa: E402
    from sh705x_semantic_context import extract_binary_function_contexts  # noqa: E402
    return load_any_rom, parse_nissan_metadata, discover_helpers, extract_binary_function_contexts


def _profile_lineage_image(spec: dict, loaders) -> dict:
    load_any_rom, parse_nissan_metadata, discover_helpers, extract_binary_function_contexts = loaders
    src = Path(spec['path'])
    rom = load_any_rom(src)
    decoded_sha = hashlib.sha256(rom).hexdigest()
    expected = (spec.get('expected_sha256') or '').strip().lower()
    if expected and decoded_sha != expected:
        raise ValueError(f'pinned SHA mismatch for {src}: got {decoded_sha}, expected {expected}')
    meta = parse_nissan_metadata(rom)
    helpers = discover_helpers(rom)
    func_ctxs, _pool_pcs = extract_binary_function_contexts(rom, helpers=helpers)
    helper_signatures = collections.Counter(
        (h.kind, h.elem_type, h.dim1, h.dim2) for h in helpers.values()
    )
    rom_size = len(rom)
    functions = []
    agg_opcode: Dict[str, float] = collections.Counter()
    agg_branch: Dict[str, float] = collections.Counter()
    call_degree_hist: Dict[str, float] = collections.Counter()
    referenced_consts: set = set()
    for fn_start in sorted(func_ctxs):
        ctx = func_ctxs[fn_start]
        for k, v in ctx['opcode_histogram'].items():
            agg_opcode[k] += v
        for k, v in ctx['branch_counts'].items():
            agg_branch[k] += v
        call_degree_hist[str(min(len(ctx['sub_calls']), 12))] += 1
        for ref in ctx['cal_refs']:
            ea = ref.get('ea')
            if isinstance(ea, int) and 0 <= ea < rom_size:
                referenced_consts.add(ea)
        functions.append({
            'func_hex': ctx['func_hex'],
            'end_pc_hex': f'0x{ctx["end_pc"]:08X}',
            'byte_length': ctx['byte_length'],
            'insn_count': ctx['insn_count'],
            'code_shape_sha256': ctx['code_shape_sha256'],
            'opcode_histogram': ctx['opcode_histogram'],
            'branch_counts': ctx['branch_counts'],
            'call_degree': len(ctx['sub_calls']),
            'gbr_base_count': len(ctx['gbr_bases']),
            'cal_ref_count': len(ctx['cal_refs']),
        })
    fid = meta.get('app_fid') or {}
    return {
        'source_path': spec['path'],
        'role': spec.get('role', 'comparison_image'),
        'cohort_label': spec.get('cohort_label', ''),
        'decoded_rom_sha256': decoded_sha,
        'sha_pin_verified': bool(expected) and decoded_sha == expected,
        'rom_size_bytes': rom_size,
        'fid': fid.get('tag', ''),
        'fid_cpu': fid.get('cpu', ''),
        'loader_tag': (meta.get('loaders') or [{}])[-1].get('tag', '') if meta.get('loaders') else '',
        'helper_count': len(helpers),
        'helper_signatures': {f'{k[0]}|{k[1]}|{k[2]}x{k[3]}': v for k, v in sorted(helper_signatures.items())},
        'function_count': len(functions),
        'aggregated_opcode_histogram': dict(sorted(agg_opcode.items())),
        'aggregated_branch_counts': dict(sorted(agg_branch.items())),
        'call_degree_histogram': dict(sorted(call_degree_hist.items())),
        'referenced_constant_count': len(referenced_consts),
        'referenced_constants': [f'0x{ea:08X}' for ea in sorted(referenced_consts)],
        'functions': functions,
    }


def _compare_lineage_images(a: dict, b: dict) -> dict:
    shapes_a = {f['code_shape_sha256'] for f in a['functions']}
    shapes_b = {f['code_shape_sha256'] for f in b['functions']}
    shared = shapes_a & shapes_b
    shared_small = {
        f['code_shape_sha256']
        for f in a['functions'] if f['insn_count'] < 12
    } & shared
    body_j = _set_jaccard(shapes_a, shapes_b)
    op_cos = _sparse_cosine(a['aggregated_opcode_histogram'], b['aggregated_opcode_histogram'])
    br_cos = _sparse_cosine(a['aggregated_branch_counts'], b['aggregated_branch_counts'])
    helper_a = collections.Counter({k: v for k, v in a['helper_signatures'].items()})
    helper_b = collections.Counter({k: v for k, v in b['helper_signatures'].items()})
    helper_j = multiset_jaccard(helper_a, helper_b)
    const_a = set(a['referenced_constants'])
    const_b = set(b['referenced_constants'])
    const_j = _set_jaccard(const_a, const_b)
    deg_cos = _sparse_cosine(a['call_degree_histogram'], b['call_degree_histogram'])
    denom = min(len(shapes_a), len(shapes_b)) or 1
    shared_frac = len(shared) / denom
    score = (
        0.35 * body_j
        + 0.20 * shared_frac
        + 0.15 * op_cos
        + 0.10 * helper_j
        + 0.10 * const_j
        + 0.05 * br_cos
        + 0.05 * deg_cos
    )
    if len(shared) >= 50 and body_j >= 0.60 and op_cos >= 0.97:
        classification = 'STRONG_FUNCTION_LINEAGE_LEAD'
    elif len(shared) >= 50 or (len(shared) >= 15 and body_j >= 0.05):
        classification = 'MODERATE_FUNCTION_LINEAGE_LEAD'
    elif len(shared) >= 8 and score >= 0.50:
        classification = 'WEAK_FUNCTION_SIMILARITY_LEAD'
    else:
        classification = 'NO_SUPPORTED_FUNCTION_RELATIONSHIP'
    min_funcs = min(a['function_count'], b['function_count'])
    if min_funcs >= 300:
        uncertainty = 'LOW'
    elif min_funcs >= 100:
        uncertainty = 'MEDIUM'
    else:
        uncertainty = 'HIGH'
    return {
        'image_a': a['decoded_rom_sha256'][:16],
        'image_b': b['decoded_rom_sha256'][:16],
        'role_a': a['role'],
        'role_b': b['role'],
        'cohort_a': a['cohort_label'],
        'cohort_b': b['cohort_label'],
        'function_count_a': a['function_count'],
        'function_count_b': b['function_count'],
        'shared_function_body_hashes': len(shared),
        'shared_body_fraction_of_smaller': round(shared_frac, 6),
        'shared_small_function_hashes': len(shared_small),
        'function_body_jaccard': round(body_j, 6),
        'opcode_profile_cosine': round(op_cos, 6),
        'branch_profile_cosine': round(br_cos, 6),
        'helper_signature_jaccard': round(helper_j, 6),
        'constant_reference_jaccard': round(const_j, 6),
        'call_degree_cosine': round(deg_cos, 6),
        'lineage_score': round(score, 6),
        'classification': classification,
        'uncertainty': uncertainty,
        'feature_contributions': json.dumps({
            'function_body_jaccard': round(0.35 * body_j, 6),
            'shared_body_fraction': round(0.20 * shared_frac, 6),
            'opcode_profile_cosine': round(0.15 * op_cos, 6),
            'helper_signature_jaccard': round(0.10 * helper_j, 6),
            'constant_reference_jaccard': round(0.10 * const_j, 6),
            'branch_profile_cosine': round(0.05 * br_cos, 6),
            'call_degree_cosine': round(0.05 * deg_cos, 6),
        }, sort_keys=True),
        'evidence_boundary': LINEAGE_BOUNDARY,
    }


def _apply_noise_floor_baseline(pairs: List[dict]) -> int:
    """Downgrade lineage pairs at/below the negative-control shared-hash noise floor."""
    control_pairs = [p for p in pairs if 'negative_control' in (p['role_a'], p['role_b'])]
    noise_floor = max((p['shared_function_body_hashes'] for p in control_pairs), default=0)
    for p in pairs:
        p['pre_baseline_classification'] = p['classification']
        p['negative_control_noise_floor'] = noise_floor
        if ('negative_control' not in (p['role_a'], p['role_b'])
                and p['shared_function_body_hashes'] <= noise_floor
                and p['classification'] != 'NO_SUPPORTED_FUNCTION_RELATIONSHIP'):
            p['classification'] = 'NO_SUPPORTED_FUNCTION_RELATIONSHIP'
            p['baseline_downgrade_applied'] = 'true'
        else:
            p['baseline_downgrade_applied'] = 'false'
    return noise_floor


def build_function_lineage(args: argparse.Namespace) -> dict:
    loaders = _load_lineage_module_context()
    spec_doc = json.loads(Path(args.image_spec).read_text(encoding='utf-8'))
    specs = spec_doc.get('images') if isinstance(spec_doc, dict) else spec_doc
    if not specs:
        raise ValueError('image spec contains no images')
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    profiled = [_profile_lineage_image(spec, loaders) for spec in specs]
    jsonl_path = out / 'nissan_mr18_function_lineage.jsonl'
    with jsonl_path.open('w', encoding='utf-8', newline='\n') as fh:
        for prof in profiled:
            fh.write(json.dumps(prof, sort_keys=True) + '\n')
    pairs = []
    for a, b in itertools.combinations(profiled, 2):
        pairs.append(_compare_lineage_images(a, b))
    # Control-calibrated noise floor: exact function-body sharing up to the best
    # negative-control pair is indistinguishable from unrelated-SH705x background.
    noise_floor = _apply_noise_floor_baseline(pairs)
    pair_fields = ['image_a', 'image_b', 'role_a', 'role_b', 'cohort_a', 'cohort_b',
                   'function_count_a', 'function_count_b', 'shared_function_body_hashes',
                   'shared_body_fraction_of_smaller', 'shared_small_function_hashes',
                   'function_body_jaccard', 'opcode_profile_cosine', 'branch_profile_cosine',
                   'helper_signature_jaccard', 'constant_reference_jaccard', 'call_degree_cosine',
                   'lineage_score', 'classification', 'pre_baseline_classification',
                   'baseline_downgrade_applied', 'negative_control_noise_floor',
                   'uncertainty', 'feature_contributions',
                   'evidence_boundary']
    write_tsv(out / 'nissan_mr18_function_lineage_pairs.tsv', pair_fields,
              ([p.get(k, '') for k in pair_fields] for p in pairs))
    classification_counts = collections.Counter(p['classification'] for p in pairs)
    summary = {
        'schema': FUNCTION_LINEAGE_SCHEMA,
        'image_spec': args.image_spec,
        'images': [{k: prof[k] for k in ('source_path', 'role', 'cohort_label', 'decoded_rom_sha256',
                                         'sha_pin_verified', 'rom_size_bytes', 'fid', 'fid_cpu',
                                         'helper_count', 'function_count')}
                   for prof in profiled],
        'pair_count': len(pairs),
        'negative_control_noise_floor': noise_floor,
        'negative_control_noise_floor_note': ('max exact function-body hash count shared between any pair involving '
                                              'a negative-control image; lineage pairs at or below this level are '
                                              'downgraded to NO_SUPPORTED_FUNCTION_RELATIONSHIP'),
        'classification_counts': dict(sorted(classification_counts.items())),
        'classification_policy': ('STRONG_FUNCTION_LINEAGE_LEAD requires >=50 shared exact function-body hashes, '
                                  'body Jaccard >=0.60 and opcode cosine >=0.97; MODERATE requires >=50 shared hashes '
                                  'or (>=15 shared and body Jaccard >=0.05); score-only support is WEAK; any lineage '
                                  'pair whose shared-hash count does not exceed the negative-control noise floor is '
                                  'downgraded to NO_SUPPORTED_FUNCTION_RELATIONSHIP.'),
        'false_positive_guards': ('small-function (<12 instruction) shared hashes are counted separately; '
                                  'exact code-region hash and strict layout overlap remain the only automatic '
                                  'component-union mechanisms; this tool never merges components.'),
        'outputs': {
            p.name: {'bytes': p.stat().st_size, 'sha256': sha256_file(p)}
            for p in sorted(out.iterdir())
            if p.is_file() and p.name.startswith('nissan_mr18_function_lineage')
        },
    }
    write_json(out / 'nissan_mr18_function_lineage_summary.json', summary)
    return summary


def cmd_function_lineage(ns: argparse.Namespace) -> int:
    summary = build_function_lineage(ns)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


def cmd_query(ns: argparse.Namespace) -> int:
    index_doc = load_json(Path(ns.index))
    code_query = norm_code(ns.rom_code or '')
    fid_query = norm_code(ns.fid or '')
    sha_query = (ns.sha256 or '').lower()
    code_hits = [r for r in index_doc.get('master_rom_codes', []) if code_query and norm_code(r.get('ROM_ID_Normalized', '')) == code_query]
    ident_hits = []
    for item in index_doc.get('identifiers', []):
        norm = norm_code(item.get('normalized_identifier', ''))
        if code_query and norm == code_query or (fid_query and norm == fid_query):
            ident_hits.append(item)
    image_ids = {r['image_id'] for r in ident_hits}
    if sha_query:
        for row in index_doc.get('images', []):
            if str(row.get('decoded_rom_sha256', '')).lower() == sha_query:
                image_ids.add(row.get('image_id'))
    image_hits = [r for r in index_doc.get('images', []) if r.get('image_id') in image_ids]
    relationship_hits = [r for r in index_doc.get('relationships', []) if r.get('image_a') in image_ids or r.get('image_b') in image_ids]
    result = {'rom_code_matches': code_hits, 'identifier_links': ident_hits, 'images': image_hits, 'family_relationships': relationship_hits}
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0

def main(argv: Optional[Sequence[str]]=None) -> int:
    parser = argparse.ArgumentParser(description='Build/query the Nissan master-ROM and structural-family index')
    sub = parser.add_subparsers(dest='action', required=True)
    build = sub.add_parser('build')
    build.add_argument('--rom-id-crosswalk', required=True)
    build.add_argument('--vehicle-catalog')
    build.add_argument('--ecu-fid-catalog')
    build.add_argument('--scan-inventory')
    build.add_argument('--catalogue-dir')
    build.add_argument('--dat-scan-index')
    build.add_argument('--base-table-objects')
    build.add_argument('--mass-scan-results', default='EVIDENCE/mass dat scan/scan_results.tsv')
    build.add_argument('--mass-file-inventory', default='EVIDENCE/mass dat scan/file_inventory.tsv')
    build.add_argument('--reference-index')
    build.add_argument('--target-register')
    build.add_argument('--target-decoded-sha256', default='')
    build.add_argument('--out-dir', required=True)
    build.set_defaults(func=cmd_build)
    query = sub.add_parser('query')
    query.add_argument('--index', required=True)
    query.add_argument('--rom-code')
    query.add_argument('--fid')
    query.add_argument('--sha256')
    query.set_defaults(func=cmd_query)
    lineage = sub.add_parser('function-lineage')
    lineage.add_argument('--image-spec', required=True,
                         help='JSON file: {"images": [{"path", "role", "cohort_label", "expected_sha256"}]}')
    lineage.add_argument('--out-dir', required=True)
    lineage.set_defaults(func=cmd_function_lineage)
    args = parser.parse_args(argv)
    return args.func(args)
if __name__ == '__main__':
    raise SystemExit(main())