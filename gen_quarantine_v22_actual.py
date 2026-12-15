import json
import csv
from pathlib import Path
import sys
sys.path.insert(0, r'C:\EL19A-\tools')

# Load the CFG reconciliation results
cfg_recon_path = Path(r'C:\EL19A-\EVIDENCE\EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv')
absent_addrs = []

with cfg_recon_path.open('r', encoding='utf-8') as f:
    reader = csv.DictReader(f, delimiter='\t')
    for row in reader:
        if row['classification'] in ('ROOT_ABSENT', 'AXIS_ABSENT', 'HOLD'):
            absent_addrs.append({
                'address': int(row['address']),
                'address_hex': row['address_hex'],
                'classification': row['classification'],
                'helper': row['helper'],
                'helper_hex': row['helper_hex'],
                'helper_kind': row['helper_kind'],
                'call_pc': row['call_pc'],
                'call_pc_hex': row['call_pc_hex'],
                'dim1': row['dim1'],
                'dim2': row['dim2'],
                'elem_type': row['elem_type'],
            })

print(f'Addresses absent from V22 (ROOT_ABSENT, AXIS_ABSENT, HOLD): {len(absent_addrs)}')
for a in absent_addrs:
    print(f"  {a['address_hex']}: {a['classification']}, helper={a['helper_hex']}, kind={a['helper_kind']}, call_pc={a['call_pc_hex']}, dim={a['dim1']}x{a['dim2']}, elem={a['elem_type']}")

# Load ROM for byte pattern analysis
rom_path = Path(r'EVIDENCE/VERSA f501.bin')
rom = rom_path.read_bytes()

# Load ACTUAL V22 XML tables
from sh7058_cross_rom_scanner import load_xml_tables
xml_tables = load_xml_tables(Path('CALIBRATIONS/EL19A_SH7058_tunable_v22.xml'))

# Build V22 table extents
v22_extents = {}
for addr, ent in xml_tables.items():
    storagetype = ent.get('storagetype', 'uint8')
    sizex = ent.get('sizex', 1)
    sizey = ent.get('sizey', 1)
    elem_size = 1 if storagetype in ('uint8', 'int8') else 2
    extent = sizex * sizey * elem_size
    v22_extents[addr] = {'start': addr, 'end': addr + extent, 'name': ent.get('name', ''), 'type': ent.get('type', '')}

# For each absent address, analyze byte pattern and classify
def classify_absent(addr, rom, v22_extents):
    """Classify an absent address based on byte pattern."""
    if addr >= len(rom):
        return 'OUT_OF_BOUNDS'
    
    # Read a window around the address
    window_start = max(0, addr - 32)
    window_end = min(len(rom), addr + 64)
    window = rom[window_start:window_end]
    offset_in_window = addr - window_start
    
    # Check if it's in a V22 table extent (alias/overlap)
    for v22_addr, extent in v22_extents.items():
        if extent['start'] <= addr < extent['end']:
            return f'ALIAS_OVERLAP:{v22_addr:05X}:{extent["name"]}'
    
    # Check byte patterns
    byte_val = rom[addr] if addr < len(rom) else None
    
    # Check for constant/flat region (same value for 16+ bytes)
    if addr + 16 <= len(rom):
        next_16 = rom[addr:addr+16]
        if len(set(next_16)) == 1:
            return f'CONSTANT_FLAT:{byte_val:02X}'
    
    # Check for near-constant (same value for 8+ bytes)
    if addr + 8 <= len(rom):
        next_8 = rom[addr:addr+8]
        if len(set(next_8)) == 1:
            return f'NEAR_CONSTANT:{byte_val:02X}'
    
    # Check for repetitive pattern (alternating or small period)
    if addr + 16 <= len(rom):
        next_16 = rom[addr:addr+16]
        if len(set(next_16)) <= 4:
            return f'REPETITIVE:{len(set(next_16))}_vals'
    
    # Check if it looks like a table (structured data)
    if addr + 32 <= len(rom):
        next_32 = rom[addr:addr+32]
        distinct = len(set(next_32))
        if distinct >= 8 and distinct <= 20:
            return f'CANDIDATE_TABLE:{distinct}_vals'
    
    # Check if it looks like an axis (monotonic or regular spacing)
    if addr + 32 <= len(rom):
        next_32 = rom[addr:addr+32]
        # Check for monotonic increasing
        is_mono_inc = all(next_32[i] <= next_32[i+1] for i in range(len(next_32)-1))
        is_mono_dec = all(next_32[i] >= next_32[i+1] for i in range(len(next_32)-1))
        if is_mono_inc or is_mono_dec:
            return f'CANDIDATE_AXIS:monotonic'
    
    return f'UNCLASSIFIED:{byte_val:02X}' if byte_val is not None else 'UNCLASSIFIED'

# Classify each absent address
quarantine = []
for a in absent_addrs:
    addr = a['address']
    classification = classify_absent(addr, rom, v22_extents)
    a['disposition'] = classification
    quarantine.append(a)
    print(f"  {a['address_hex']}: {classification}")

# Write quarantine TSV
quarantine_path = Path(r'C:\EL19A-\EVIDENCE\EL19A_CFG_CANDIDATE_QUARANTINE_V2_ACTUAL_V22.tsv')
with quarantine_path.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow([
        'address', 'address_hex', 'cfg_classification', 'disposition',
        'helper', 'helper_hex', 'helper_kind', 'call_pc', 'call_pc_hex',
        'dim1', 'dim2', 'elem_type'
    ])
    for q in quarantine:
        w.writerow([
            q['address'], q['address_hex'], q['classification'], q['disposition'],
            q['helper'], q['helper_hex'], q['helper_kind'], q['call_pc'], q['call_pc_hex'],
            q['dim1'], q['dim2'], q['elem_type']
        ])

print(f'\nQuarantine written to {quarantine_path}')

# Summary
from collections import Counter
disp_counts = Counter(q['disposition'].split(':')[0] for q in quarantine)
print('\nDisposition counts:')
for disp, cnt in sorted(disp_counts.items()):
    print(f'  {disp}: {cnt}')