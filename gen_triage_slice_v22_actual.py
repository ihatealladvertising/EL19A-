import json
import csv
from pathlib import Path
import sys
sys.path.insert(0, r'C:\EL19A-\tools')

# Load enhanced catalogue
cat = json.load(open(r'C:\EL19A-\out\catalogue_v22_enhanced.json'))
scalar_candidates = cat.get('scalar_candidates', [])

# Filter to range 0x04000–0x06013 (first 100)
slice_candidates = [sc for sc in scalar_candidates if 0x04000 <= sc.get('address', 0) <= 0x06013]
slice_candidates = slice_candidates[:100]

print(f'Scalar candidates in 0x04000-0x06013: {len(slice_candidates)}')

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

# Build V22 table extents
v22_extents = {}
for addr, ent in xml_tables.items():
    storagetype = ent.get('storagetype', 'uint8')
    sizex = ent.get('sizex', 1)
    sizey = ent.get('sizey', 1)
    elem_size = 1 if storagetype in ('uint8', 'int8') else 2
    extent = sizex * sizey * elem_size
    v22_extents[addr] = {'start': addr, 'end': addr + extent, 'name': ent.get('name', ''), 'type': ent.get('type', '')}

# Classify each candidate in slice
results = []
for sc in slice_candidates:
    addr = sc.get('address')
    addr_hex = sc.get('address_hex', f'0x{addr:05X}')
    evidence_class = sc.get('evidence_class', '')
    
    in_v22_root = addr in v22_table_addrs
    in_v22_axis = addr in v22_axis_addrs
    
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
    
    if in_v22_root:
        classification = 'ROOT_MATCH'
    elif in_v22_axis:
        classification = 'AXIS_MATCH'
    elif alias_overlap:
        classification = 'ALIAS_OVERLAP'
    else:
        classification = 'NOT_REPRESENTED'
    
    results.append({
        'address': addr,
        'address_hex': addr_hex,
        'classification': classification,
        'evidence_class': evidence_class,
        'in_v22_root': in_v22_root,
        'in_v22_axis': in_v22_axis,
        'v22_name': xml_tables.get(addr, {}).get('name', '') if in_v22_root else '',
        'v22_type': xml_tables.get(addr, {}).get('type', '') if in_v22_root else '',
        'alias_overlap': alias_overlap,
        'overlap_name': overlap_name,
        'overlap_type': overlap_type,
    })

# Write triage slice TSV
triage_path = Path(r'C:\EL19A-\EVIDENCE\EL19A_DIRECT_READ_TRIAGE_SLICE_02_ACTUAL_V22_V1.tsv')
with triage_path.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow([
        'address', 'address_hex', 'classification', 'evidence_class',
        'in_v22_root', 'in_v22_axis',
        'v22_name', 'v22_type',
        'alias_overlap', 'overlap_name', 'overlap_type'
    ])
    for r in results:
        w.writerow([
            r['address'], r['address_hex'], r['classification'], r['evidence_class'],
            r['in_v22_root'], r['in_v22_axis'],
            r['v22_name'], r['v22_type'],
            r['alias_overlap'], r['overlap_name'], r['overlap_type']
        ])

print(f'Triage slice written to {triage_path}')

# Summary
from collections import Counter
class_counts = Counter(r['classification'] for r in results)
evidence_counts = Counter(r['evidence_class'] for r in results)

print('\nClassification counts:')
for cls, cnt in sorted(class_counts.items()):
    print(f'  {cls}: {cnt}')

print('\nEvidence class counts:')
for ec, cnt in sorted(evidence_counts.items()):
    print(f'  {ec}: {cnt}')

# Compare with previous (vs Release 1 XML)
print('\nPrevious (vs Release 1 XML):')
print('  NOT_REPRESENTED: 100')
print('  scalar_like_read: 97')
print('  indexed_array_like_read: 3')