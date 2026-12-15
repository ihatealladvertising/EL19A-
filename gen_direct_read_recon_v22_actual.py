import json
import csv
from pathlib import Path
import sys
sys.path.insert(0, r'C:\EL19A-\tools')

# Load enhanced catalogue
cat = json.load(open(r'C:\EL19A-\out\catalogue_v22_enhanced.json'))
scalar_candidates = cat.get('scalar_candidates', [])
main_candidates = cat.get('candidates', [])
axes = cat.get('axes', [])

print(f'Scalar candidates: {len(scalar_candidates)}')
print(f'Main candidates: {len(main_candidates)}')
print(f'Axes: {len(axes)}')

# Load ACTUAL V22 XML tables
from sh7058_cross_rom_scanner import load_xml_tables
xml_tables = load_xml_tables(Path('CALIBRATIONS/EL19A_SH7058_tunable_v22.xml'))

# Build V22 address sets
v22_table_addrs = set(xml_tables.keys())
v22_axis_addrs = set()
for addr, ent in xml_tables.items():
    for axis_name, axis_addr in ent.get('axes', {}).items():
        if axis_addr is not None:
            v22_axis_addrs.add(axis_addr)

v22_all_addrs = v22_table_addrs | v22_axis_addrs

print(f'V22 tables: {len(v22_table_addrs)}')
print(f'V22 axes: {len(v22_axis_addrs)}')
print(f'V22 all: {len(v22_all_addrs)}')

# Also build V22 table extents for overlap detection
v22_extents = {}
for addr, ent in xml_tables.items():
    storagetype = ent.get('storagetype', 'uint8')
    sizex = ent.get('sizex', 1)
    sizey = ent.get('sizey', 1)
    elem_size = 1 if storagetype in ('uint8', 'int8') else 2
    extent = sizex * sizey * elem_size
    v22_extents[addr] = {'start': addr, 'end': addr + extent, 'name': ent.get('name', ''), 'type': ent.get('type', '')}

# Classify each scalar candidate
classifications = []
for sc in scalar_candidates:
    addr = sc.get('address')
    addr_hex = sc.get('address_hex', f'0x{addr:05X}')
    evidence_class = sc.get('evidence_class', '')
    
    # Check if in V22 table roots
    in_v22_root = addr in v22_table_addrs
    
    # Check if in V22 axes
    in_v22_axis = addr in v22_axis_addrs
    
    # Check if overlaps with any V22 table extent (alias/overlap)
    alias_overlap = False
    overlap_name = ''
    overlap_type = ''
    if not in_v22_root and not in_v22_axis:
        for v22_addr, extent in v22_extents.items():
            if extent['start'] <= addr < extent['end']:
                alias_overlap = True
                overlap_name = extent['name']
                overlap_type = extent['type']
                break
    
    # Classification
    if in_v22_root:
        classification = 'ROOT_MATCH'
    elif in_v22_axis:
        classification = 'AXIS_MATCH'
    elif alias_overlap:
        classification = 'ALIAS_OVERLAP'
    else:
        classification = 'NOT_REPRESENTED'
    
    # V22 info
    v22_name = xml_tables.get(addr, {}).get('name', '') if in_v22_root else ''
    v22_type = xml_tables.get(addr, {}).get('type', '') if in_v22_root else ''
    v22_axis_parent = ''
    v22_axis_name = ''
    if in_v22_axis:
        for v22_addr, ent in xml_tables.items():
            for axis_name, axis_addr in ent.get('axes', {}).items():
                if axis_addr == addr:
                    v22_axis_parent = ent.get('name', '')
                    v22_axis_name = axis_name
                    break
            if v22_axis_parent:
                break
    
    classifications.append({
        'address': addr,
        'address_hex': addr_hex,
        'classification': classification,
        'evidence_class': evidence_class,
        'in_v22_root': in_v22_root,
        'in_v22_axis': in_v22_axis,
        'v22_name': v22_name,
        'v22_type': v22_type,
        'v22_axis_parent': v22_axis_parent,
        'v22_axis_name': v22_axis_name,
        'alias_overlap': alias_overlap,
        'overlap_name': overlap_name,
        'overlap_type': overlap_type,
    })

# Write reconciliation TSV
recon_path = Path(r'C:\EL19A-\EVIDENCE\EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1.tsv')
with recon_path.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow([
        'address', 'address_hex', 'classification', 'evidence_class',
        'in_v22_root', 'in_v22_axis',
        'v22_name', 'v22_type', 'v22_axis_parent', 'v22_axis_name',
        'alias_overlap', 'overlap_name', 'overlap_type'
    ])
    for c in classifications:
        w.writerow([
            c['address'], c['address_hex'], c['classification'], c['evidence_class'],
            c['in_v22_root'], c['in_v22_axis'],
            c['v22_name'], c['v22_type'], c['v22_axis_parent'], c['v22_axis_name'],
            c['alias_overlap'], c['overlap_name'], c['overlap_type']
        ])

print(f'Direct-read reconciliation written to {recon_path}')
print(f'Total scalar candidates: {len(classifications)}')

# Summary stats
from collections import Counter
class_counts = Counter(c['classification'] for c in classifications)
print('\nClassification counts:')
for cls, cnt in sorted(class_counts.items()):
    print(f'  {cls}: {cnt}')

# Also write summary JSON
summary = {
    'schema': 'EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1',
    'total_scalar_candidates': len(classifications),
    'classification_counts': dict(class_counts),
    'v22_xml_tables': len(v22_table_addrs),
    'v22_xml_axes': len(v22_axis_addrs),
    'notes': 'Reconciliation against actual V22 release XML (EL19A_SH7058_tunable_v22.xml)'
}
summary_path = Path(r'C:\EL19A-\EVIDENCE\EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1_summary.json')
with summary_path.open('w', encoding='utf-8') as f:
    json.dump(summary, f, indent=2)

print(f'Summary written to {summary_path}')

# Compare with previous (vs Release 1 XML)
print('\nPrevious (vs Release 1 XML):')
print('  represented_root: 75')
print('  represented_child_axis: 1')
print('  alias_overlap: 2')
print('  not_represented: 2661')
print('  V22 tables: 254')
print('  V22 axes: 104')