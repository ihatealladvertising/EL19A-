import csv
import json
from pathlib import Path
import sys
sys.path.insert(0, r'C:\EL19A-\tools')

# Load scan data
scan = json.load(open(r'C:\EL19A-\out\scan_v22_enhanced.json'))
tables = scan['tables']

# Load ACTUAL V22 XML (from WO90311)
from sh7058_cross_rom_scanner import load_xml_tables
xml_tables = load_xml_tables(Path('CALIBRATIONS/EL19A_SH7058_tunable_v22.xml'))

# Build V22 address sets
v22_table_addrs = set(xml_tables.keys())
v22_axis_addrs = set()
for addr, ent in xml_tables.items():
    for axis_name, axis_addr in ent.get('axes', {}).items():
        if axis_addr is not None:
            v22_axis_addrs.add(axis_addr)

print(f'Actual V22 tables: {len(v22_table_addrs)}, V22 axes: {len(v22_axis_addrs)}')

# Build query/sink join - PER CALL_PC (same schema as gen_query_sink_v2.py)
rows = []
for table_hex, t in tables.items():
    table_addr = t['table']
    
    # Sink = table address
    sink_resolved = table_addr in v22_table_addrs
    sink_v22_name = xml_tables.get(table_addr, {}).get('name', '') if sink_resolved else ''
    
    # For each call_pc
    for call_pc in t.get('call_pcs', []):
        helper = t.get('helpers', [None])[0] if t.get('helpers') else None
        
        # Query = axis1 addresses
        for axis1_addr in t.get('axis1s', []):
            query_resolved = axis1_addr in v22_axis_addrs
            query_v22_parent = ''
            query_v22_name = ''
            if query_resolved:
                for v22_addr, v22_ent in xml_tables.items():
                    for an, aa in v22_ent.get('axes', {}).items():
                        if aa == axis1_addr:
                            query_v22_parent = v22_addr
                            query_v22_name = an
                            break
                    if query_v22_parent:
                        break
            
            rows.append({
                'table_addr': table_addr,
                'table_hex': table_hex,
                'table_kind': t['kind'],
                'table_dim1': t['dim1'],
                'table_dim2': t['dim2'],
                'table_elem_type': t['elem_type'],
                'helper': helper,
                'call_pc': call_pc,
                'call_pc_hex': '0x{:05X}'.format(call_pc),
                'query_addr': axis1_addr,
                'query_hex': '0x{:05X}'.format(axis1_addr),
                'query_type': 'axis1',
                'query_resolved_flag': query_resolved,
                'query_v22_parent': query_v22_parent,
                'query_v22_axis_name': query_v22_name,
                'sink_addr': table_addr,
                'sink_hex': table_hex,
                'sink_resolved_flag': sink_resolved,
                'sink_v22_name': sink_v22_name,
            })
        
        # Query = axis2 addresses
        for axis2_addr in t.get('axis2s', []):
            query_resolved = axis2_addr in v22_axis_addrs
            query_v22_parent = ''
            query_v22_name = ''
            if query_resolved:
                for v22_addr, v22_ent in xml_tables.items():
                    for an, aa in v22_ent.get('axes', {}).items():
                        if aa == axis2_addr:
                            query_v22_parent = v22_addr
                            query_v22_name = an
                            break
                    if query_v22_parent:
                        break
            
            rows.append({
                'table_addr': table_addr,
                'table_hex': table_hex,
                'table_kind': t['kind'],
                'table_dim1': t['dim1'],
                'table_dim2': t['dim2'],
                'table_elem_type': t['elem_type'],
                'helper': helper,
                'call_pc': call_pc,
                'call_pc_hex': '0x{:05X}'.format(call_pc),
                'query_addr': axis2_addr,
                'query_hex': '0x{:05X}'.format(axis2_addr),
                'query_type': 'axis2',
                'query_resolved_flag': query_resolved,
                'query_v22_parent': query_v22_parent,
                'query_v22_axis_name': query_v22_name,
                'sink_addr': table_addr,
                'sink_hex': table_hex,
                'sink_resolved_flag': sink_resolved,
                'sink_v22_name': sink_v22_name,
            })
        
        # Also include rows for call_pcs with NO axes (sink-only rows)
        if not t.get('axis1s') and not t.get('axis2s'):
            rows.append({
                'table_addr': table_addr,
                'table_hex': table_hex,
                'table_kind': t['kind'],
                'table_dim1': t['dim1'],
                'table_dim2': t['dim2'],
                'table_elem_type': t['elem_type'],
                'helper': helper,
                'call_pc': call_pc,
                'call_pc_hex': '0x{:05X}'.format(call_pc),
                'query_addr': '',
                'query_hex': '',
                'query_type': 'none',
                'query_resolved_flag': '',
                'query_v22_parent': '',
                'query_v22_axis_name': '',
                'sink_addr': table_addr,
                'sink_hex': table_hex,
                'sink_resolved_flag': sink_resolved,
                'sink_v22_name': sink_v22_name,
            })

# Write join TSV (overwrite the old one)
join_path = Path(r'C:\EL19A-\EVIDENCE\EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv')
with join_path.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow([
        'table_addr', 'table_hex', 'table_kind', 'table_dim1', 'table_dim2', 'table_elem_type',
        'helper', 'call_pc', 'call_pc_hex',
        'query_addr', 'query_hex', 'query_type', 'query_resolved_flag',
        'query_v22_parent', 'query_v22_axis_name', 'sink_addr', 'sink_hex',
        'sink_resolved_flag', 'sink_v22_name'
    ])
    for r in rows:
        w.writerow([
            r['table_addr'], r['table_hex'], r['table_kind'], r['table_dim1'], r['table_dim2'], r['table_elem_type'],
            r['helper'], r['call_pc'], r['call_pc_hex'],
            r['query_addr'], r['query_hex'], r['query_type'], r['query_resolved_flag'],
            r['query_v22_parent'], r['query_v22_axis_name'], r['sink_addr'], r['sink_hex'],
            r['sink_resolved_flag'], r['sink_v22_name']
        ])

print(f'Query/sink join written to {join_path}')
print(f'Total rows: {len(rows)}')

# Statistics - only count rows with queries
query_rows = [r for r in rows if r['query_type'] != 'none']
sink_rows = rows  # all rows have sink

query_resolved = sum(1 for r in query_rows if r['query_resolved_flag'] == True)
query_unresolved = sum(1 for r in query_rows if r['query_resolved_flag'] == False)
sink_resolved = sum(1 for r in sink_rows if r['sink_resolved_flag'] == True)
sink_unresolved = sum(1 for r in sink_rows if r['sink_resolved_flag'] == False)

print(f'\nQuery rows (with axes): {len(query_rows)}')
print(f'Query resolved: {query_resolved}')
print(f'Query unresolved: {query_unresolved}')
print(f'\nSink rows (all): {len(sink_rows)}')
print(f'Sink resolved: {sink_resolved}')
print(f'Sink unresolved: {sink_unresolved}')

# Also count per-table (unique)
unique_tables = set(r['table_addr'] for r in rows)
unique_queries = set((r['table_addr'], r['query_addr']) for r in query_rows)
print(f'\nUnique tables: {len(unique_tables)}')
print(f'Unique query-sink pairs: {len(unique_queries)}')

# Per-table sink resolution
unique_table_sink_resolved = sum(1 for t in unique_tables if t in v22_table_addrs)
unique_table_sink_unresolved = len(unique_tables) - unique_table_sink_resolved
print(f'\nPer-table sink resolved: {unique_table_sink_resolved}')
print(f'Per-table sink unresolved: {unique_table_sink_unresolved}')