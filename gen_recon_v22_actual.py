import json
import csv
from pathlib import Path
import sys
sys.path.insert(0, r'C:\EL19A-\tools')

# Load enhanced catalogue
cat = json.load(open(r'C:\EL19A-\out\catalogue_v22_enhanced.json'))

# Load ACTUAL V22 XML tables
from sh7058_cross_rom_scanner import load_xml_tables
xml_tables = load_xml_tables(Path('CALIBRATIONS/EL19A_SH7058_tunable_v22.xml'))

# Build V22 address map with extents
v22_map = {}
for addr, ent in xml_tables.items():
    storagetype = ent.get('storagetype', 'uint8')
    sizex = ent.get('sizex', 1)
    sizey = ent.get('sizey', 1)
    elem_size = 1 if storagetype in ('uint8', 'int8') else 2
    extent = sizex * sizey * elem_size
    v22_map[addr] = {
        'name': ent.get('name'),
        'type': ent.get('type'),
        'storagetype': storagetype,
        'sizex': sizex,
        'sizey': sizey,
        'extent': extent,
        'end': addr + extent,
    }

# V22 axes
v22_axes = {}
for addr, ent in xml_tables.items():
    for axis_name, axis_addr in ent.get('axes', {}).items():
        if axis_addr is not None:
            v22_axes[axis_addr] = {'parent': addr, 'name': axis_name, 'parent_name': ent.get('name')}

# Load scan for richer call graph
scan = json.load(open(r'C:\EL19A-\out\scan_v22_enhanced.json'))
tables = scan['tables']

# Build CFG context sweep from scan tables (richer than catalogue observations)
# One row per (table, call_pc) + axis rows
rows = []
for table_hex, t in tables.items():
    table_addr = t['table']
    for call_pc in t.get('call_pcs', []):
        helper = t.get('helpers', [None])[0] if t.get('helpers') else None
        axis1s = t.get('axis1s', [])
        axis2s = t.get('axis2s', [])
        
        # Table row
        rows.append({
            'addr_type': 'table',
            'address': table_addr,
            'address_hex': table_hex,
            'call_pc': call_pc,
            'call_pc_hex': '0x{:05X}'.format(call_pc),
            'helper': helper,
            'helper_hex': '0x{:05X}'.format(helper) if helper else '',
            'helper_kind': scan['helpers'].get('0x{:05X}'.format(helper), {}).get('kind', '') if helper else '',
            'dim1': t.get('dim1'),
            'dim2': t.get('dim2'),
            'elem_type': t.get('elem_type'),
            'axis1_addr': axis1s[0] if axis1s else None,
            'axis1_hex': '0x{:05X}'.format(axis1s[0]) if axis1s else '',
            'axis2_addr': axis2s[0] if axis2s else None,
            'axis2_hex': '0x{:05X}'.format(axis2s[0]) if axis2s else '',
        })
        
        # Axis1 row (one per call_pc, using first axis1)
        if axis1s:
            rows.append({
                'addr_type': 'axis1',
                'address': axis1s[0],
                'address_hex': '0x{:05X}'.format(axis1s[0]),
                'call_pc': call_pc,
                'call_pc_hex': '0x{:05X}'.format(call_pc),
                'helper': helper,
                'helper_hex': '0x{:05X}'.format(helper) if helper else '',
                'helper_kind': scan['helpers'].get('0x{:05X}'.format(helper), {}).get('kind', '') if helper else '',
                'dim1': t.get('dim1'),
                'dim2': t.get('dim2'),
                'elem_type': t.get('elem_type'),
                'axis1_addr': axis1s[0],
                'axis1_hex': '0x{:05X}'.format(axis1s[0]),
                'axis2_addr': axis2s[0] if axis2s else None,
                'axis2_hex': '0x{:05X}'.format(axis2s[0]) if axis2s else '',
            })
        
        # Axis2 row
        if axis2s:
            rows.append({
                'addr_type': 'axis2',
                'address': axis2s[0],
                'address_hex': '0x{:05X}'.format(axis2s[0]),
                'call_pc': call_pc,
                'call_pc_hex': '0x{:05X}'.format(call_pc),
                'helper': helper,
                'helper_hex': '0x{:05X}'.format(helper) if helper else '',
                'helper_kind': scan['helpers'].get('0x{:05X}'.format(helper), {}).get('kind', '') if helper else '',
                'dim1': t.get('dim1'),
                'dim2': t.get('dim2'),
                'elem_type': t.get('elem_type'),
                'axis1_addr': axis1s[0] if axis1s else None,
                'axis1_hex': '0x{:05X}'.format(axis1s[0]) if axis1s else '',
                'axis2_addr': axis2s[0],
                'axis2_hex': '0x{:05X}'.format(axis2s[0]),
            })

# Write CFG context sweep TSV
cfg_path = Path(r'C:\EL19A-\EVIDENCE\EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv')
with cfg_path.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow([
        'addr_type', 'address', 'address_hex', 'call_pc', 'call_pc_hex',
        'helper', 'helper_hex', 'helper_kind', 'dim1', 'dim2', 'elem_type',
        'axis1_addr', 'axis1_hex', 'axis2_addr', 'axis2_hex'
    ])
    for r in rows:
        w.writerow([
            r['addr_type'], r['address'], r['address_hex'], r['call_pc'], r['call_pc_hex'],
            r['helper'], r['helper_hex'], r['helper_kind'], r['dim1'], r['dim2'], r['elem_type'],
            r['axis1_addr'], r['axis1_hex'], r['axis2_addr'], r['axis2_hex']
        ])

print(f'CFG context sweep written to {cfg_path}')
print(f'Total rows: {len(rows)}')

# Now compute unique addresses by type
table_addrs = set(r['address'] for r in rows if r['addr_type'] == 'table')
axis1_addrs = set(r['address'] for r in rows if r['addr_type'] == 'axis1')
axis2_addrs = set(r['address'] for r in rows if r['addr_type'] == 'axis2')
all_addrs = table_addrs | axis1_addrs | axis2_addrs

print(f'Unique table addresses: {len(table_addrs)}')
print(f'Unique axis1 addresses: {len(axis1_addrs)}')
print(f'Unique axis2 addresses: {len(axis2_addrs)}')
print(f'Combined unique addresses: {len(all_addrs)}')

# Addresses that are only axes (not tables)
axis_only_addrs = (axis1_addrs | axis2_addrs) - table_addrs
print(f'Axis-only addresses (not top-level): {len(axis_only_addrs)}')

# Check V22 representation
v22_table_addrs = set(v22_map.keys())
v22_axis_addrs = set(v22_axes.keys())
v22_all_addrs = v22_table_addrs | v22_axis_addrs

# Absent from V22 roots and axes
absent_from_v22 = all_addrs - v22_all_addrs
print(f'Absent from V22 (roots + axes): {len(absent_from_v22)}')

# Top-level absent
top_level_absent = table_addrs - v22_table_addrs
print(f'Top-level (table) absent from V22 roots: {len(top_level_absent)}')

# Axis absent
axis_absent = (axis1_addrs | axis2_addrs) - v22_axis_addrs
print(f'Axis absent from V22 axes: {len(axis_absent)}')

# Known structural hold 0x0D8D6
hold_addr = 0x0D8D6
print(f'Hold address 0x{hold_addr:05X} in table_addrs: {hold_addr in table_addrs}')
print(f'Hold address 0x{hold_addr:05X} in v22_table_addrs: {hold_addr in v22_table_addrs}')

# Now produce the reconciliation TSV
# Classify each unique address
classifications = []

# All addresses
for addr in sorted(all_addrs):
    addr_hex = '0x{:05X}'.format(addr)
    is_table = addr in table_addrs
    is_axis = addr in axis1_addrs or addr in axis2_addrs
    is_hold = (addr == hold_addr)
    
    # V22 status
    in_v22_root = addr in v22_table_addrs
    in_v22_axis = addr in v22_axis_addrs
    in_v22 = in_v22_root or in_v22_axis
    
    # Classification
    if is_hold:
        classification = 'HOLD'
    elif is_table and in_v22_root:
        classification = 'ROOT_MATCH'
    elif is_table and not in_v22_root:
        classification = 'ROOT_ABSENT'
    elif is_axis and not is_table:
        if in_v22_axis:
            classification = 'AXIS_MATCH'
        elif in_v22_root:
            classification = 'AXIS_AS_ROOT'
        else:
            classification = 'AXIS_ABSENT'
    else:
        classification = 'UNKNOWN'
    
    # Get helper and call site info
    helper = ''
    helper_hex = ''
    helper_kind = ''
    call_pc = ''
    call_pc_hex = ''
    dim1 = ''
    dim2 = ''
    elem_type = ''
    
    # Find first occurrence
    for r in rows:
        if r['address'] == addr:
            helper = r.get('helper', '')
            helper_hex = r.get('helper_hex', '')
            helper_kind = r.get('helper_kind', '')
            call_pc = r.get('call_pc', '')
            call_pc_hex = r.get('call_pc_hex', '')
            dim1 = r.get('dim1', '')
            dim2 = r.get('dim2', '')
            elem_type = r.get('elem_type', '')
            break
    
    # V22 info
    v22_name = v22_map.get(addr, {}).get('name', '') if in_v22_root else ''
    v22_type = v22_map.get(addr, {}).get('type', '') if in_v22_root else ''
    v22_parent = v22_axes.get(addr, {}).get('parent_name', '') if in_v22_axis else ''
    v22_axis_name = v22_axes.get(addr, {}).get('name', '') if in_v22_axis else ''
    
    classifications.append({
        'address': addr,
        'address_hex': addr_hex,
        'classification': classification,
        'is_top_level': is_table,
        'is_axis_only': is_axis and not is_table,
        'in_v22_root': in_v22_root,
        'in_v22_axis': in_v22_axis,
        'v22_name': v22_name,
        'v22_type': v22_type,
        'v22_parent': v22_parent,
        'v22_axis_name': v22_axis_name,
        'helper': helper,
        'helper_hex': helper_hex,
        'helper_kind': helper_kind,
        'call_pc': call_pc,
        'call_pc_hex': call_pc_hex,
        'dim1': dim1,
        'dim2': dim2,
        'elem_type': elem_type,
    })

# Write reconciliation TSV
recon_path = Path(r'C:\EL19A-\EVIDENCE\EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv')
with recon_path.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow([
        'address', 'address_hex', 'classification', 'is_top_level', 'is_axis_only',
        'in_v22_root', 'in_v22_axis', 'v22_name', 'v22_type', 'v22_parent', 'v22_axis_name',
        'helper', 'helper_hex', 'helper_kind', 'call_pc', 'call_pc_hex',
        'dim1', 'dim2', 'elem_type'
    ])
    for c in classifications:
        w.writerow([
            c['address'], c['address_hex'], c['classification'], c['is_top_level'], c['is_axis_only'],
            c['in_v22_root'], c['in_v22_axis'], c['v22_name'], c['v22_type'], c['v22_parent'], c['v22_axis_name'],
            c['helper'], c['helper_hex'], c['helper_kind'], c['call_pc'], c['call_pc_hex'],
            c['dim1'], c['dim2'], c['elem_type']
        ])

print(f'Reconciliation written to {recon_path}')
print(f'Total classified addresses: {len(classifications)}')

# Summary stats
from collections import Counter
class_counts = Counter(c['classification'] for c in classifications)
print('\nClassification counts:')
for cls, cnt in sorted(class_counts.items()):
    print(f'  {cls}: {cnt}')

print(f'\nTotals:')
print(f'  Unique addresses (table+axis1+axis2): {len(all_addrs)}')
print(f'  Not top-level (axis-only): {len(axis_only_addrs)}')
print(f'  Absent from V22 (roots+axes): {len(absent_from_v22)}')
print(f'  Top-level absent from V22 roots: {len(top_level_absent)}')
print(f'  Axis absent from V22 axes: {len(axis_absent)}')

# WO90298 expected: 376 unique, 61 not top-level, 59 absent (against Release 1 XML)
print(f'\nWO90298 (vs Release 1 XML) expected: 376 unique, 61 not top-level, 59 absent')
print(f'Actual (vs actual V22 XML): {len(all_addrs)} unique, {len(axis_only_addrs)} not top-level, {len(absent_from_v22)} absent')