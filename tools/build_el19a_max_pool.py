#!/usr/bin/env python3
"""Build max-pool EL19A XML: curated base + deduped non-overlapping blue-sky candidates.

Non-promoting: all added entries are marked RAW/UNPROVEN, is_target_proof=False.
Dedup policy: one candidate per address (prefer NCFC-corroborated > has donor-name > first),
skip addresses already present in curated base or overlapping curated extents.
"""
from __future__ import annotations
import json, hashlib, csv, xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CURATED=ROOT/'CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml'
BLUE=ROOT/'out/auto_def/el19a_best/EL19A_8CMCKRN5_best_v23.blue_sky.preview.xml'
NCFC=ROOT/'out/ncfc/el19a_ncfc_match_report.json'
XDF_XW=ROOT/'out/19be2a_bridge/curated_base/xdf_el19a_crosswalk.json'
OUT_DIR=ROOT/'out/el19a_max_pool'
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_XML=OUT_DIR/'EL19A_8CMCKRN5_max_pool_v1.preview.xml'
OUT_JSON=OUT_DIR/'max_pool_report.json'

N=lambda a:int(a,16)
rom=(ROOT/'VERSA f501.bin').read_bytes()

cur_tree=ET.parse(CURATED); cur_rom=cur_tree.getroot().find('rom')
blue_tree=ET.parse(BLUE); blue_rom=blue_tree.getroot().find('rom')
ncfc=json.load(NCFC.open(encoding='utf-8'))
nc={N(m['address']):m for m in ncfc['matches'] if m.get('address')}

# build curated extent intervals
cur_intervals=[]
cur_addrs=set()
for e in cur_rom.iter('table'):
    a=e.get('storageaddress')
    if not a: continue
    a=N(a); cur_addrs.add(a)
    b=8 if e.get('storagetype') in ('uint8','int8') else 16
    n=int(e.get('sizex') or 1)*int(e.get('sizey') or 1)
    cur_intervals.append((a,a+n*b//8))

def overlaps_curated(a,end):
    # linear scan ok for this size
    for s,e in cur_intervals:
        if a < e and s < end: return True
    return False

child_ids={id(c) for x in blue_rom.iter('table') for c in x.findall('table')}
blue_tops=[e for e in blue_rom.iter('table') if e.get('storageaddress') and id(e) not in child_ids]

# group by address
by_addr={}
for e in blue_tops:
    a=N(e.get('storageaddress'))
    by_addr.setdefault(a,[]).append(e)

def score_candidate(a,e):
    m=nc.get(a); cls=(m or {}).get('match_class')
    s=0
    if cls=='EXACT_PAYLOAD_AND_GEOMETRY': s+=100
    elif cls=='SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN': s+=80
    elif cls=='GEOMETRY_AND_LINKED_CFG_OR_LEAD': s+=70
    elif cls=='AXIS_VECTOR_EXACT': s+=60
    elif cls=='TARGET_LOCAL_ONLY': s+=10
    name=(e.get('name') or '')
    if 'BSKY' in name: s+=0
    # prefer names that carry donor hints
    if any(k in name.lower() for k in ['ignition','fuel','throttle','maf','vvt','rev','knock','torque','idle','cam','injector','boost','lambda','afr']):
        s+=5
    # prefer 2D/3D over 1D when same address dup noise
    t=e.get('type')
    if t=='3D': s+=3
    elif t=='2D': s+=2
    return s, cls

added=[]; skipped_existing=0; skipped_overlap=0; skipped_dup_addr=0
# keep one per address
for a, elems in sorted(by_addr.items()):
    if a in cur_addrs:
        skipped_existing += len(elems)
        continue
    bits=8 if elems[0].get('storagetype') in ('uint8','int8') else 16
    n=int(elems[0].get('sizex') or 1)*int(elems[0].get('sizey') or 1)
    end=a+n*bits//8
    if overlaps_curated(a,end):
        skipped_overlap += len(elems)
        continue
    # pick best representative
    ranked=sorted(elems, key=lambda e: score_candidate(a,e)[0], reverse=True)
    chosen=ranked[0]
    skipped_dup_addr += len(ranked)-1
    sc, cls = score_candidate(a,chosen)
    m=nc.get(a)
    ne=ET.fromstring(ET.tostring(chosen,encoding='utf-8'))
    old=ne.get('name') or ''
    tag = cls or 'RAW_GEOM_ONLY'
    ne.set('name', f"[{tag}] {old}")
    ne.set('category', f"BlueSky//MaxPool ({tag}; non-target-proof)")
    desc=ne.find('description')
    if desc is None: desc=ET.SubElement(ne,'description')
    note=(f"[MAX-POOL CANDIDATE is_target_proof=false semantic_equivalence_asserted=False] "
          f"address={hex(a)} ncfc_class={cls} confidence={(m or {}).get('match_confidence')} "
          f"matched_layers={(m or {}).get('matched_layers')} contradictions={(m or {}).get('contradictions',[])[:2]}. "
          f"Source=blue-sky unrestricted scan + NCFC join; target bytes from EL19A ROM only. "
          f"Representative of {len(ranked)} blue-sky rows at this address.")
    desc.text=(note + "\n" + (desc.text or '')).strip()
    # add inline scaling if missing? validator may require; copy pattern
    if ne.find('scaling') is None:
        st=ne.get('storagetype') or 'uint16'
        sc_el=ET.SubElement(ne,'scaling')
        sc_el.set('units','(raw)')
        sc_el.set('toexpr','x')
        sc_el.set('frexpr','x')
        sc_el.set('format','0')
        sc_el.set('min','0')
        sc_el.set('max','255' if st in ('uint8','int8') else '65535')
        sc_el.set('inc','1')
        sc_el.set('storagetype',st)
    cur_rom.append(ne)
    added.append({'address':hex(a),'class':cls,'name':old,'repr_of':len(ranked),'type':ne.get('type')})

ET.indent(cur_tree, space='  ')
xml_bytes=("<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(cur_tree.getroot(), encoding='unicode') + "\n").encode('utf-8')
OUT_XML.write_bytes(xml_bytes)

# validate
import sys; sys.path.insert(0,str(ROOT/'tools'))
import romraider_xml_export as rxml
v=rxml.validate_romraider_xml(xml_bytes.decode('utf-8'), rom_size=len(rom), rom_bytes=rom, require_inline_scaling=True)

rep={
 'out':str(OUT_XML.relative_to(ROOT)),'sha256':hashlib.sha256(xml_bytes).hexdigest(),'bytes':len(xml_bytes),
 'curated_base_roots':len([e for e in ET.parse(CURATED).getroot().find('rom').findall('table')]),
 'added_unique_addresses':len(added),'skipped_existing_rows':skipped_existing,'skipped_overlap_rows':skipped_overlap,'skipped_duplicate_addr_rows':skipped_dup_addr,
 'total_roots':v['summary']['table_count'],
 'validator':{'valid':v['valid'],'errors':len(v['errors']),'warnings':len(v['warnings']),'summary':v['summary']},
 'added_by_class':{},
 'added_by_type':{},
}
from collections import Counter
rep['added_by_class']=dict(Counter(a['class'] or 'RAW_GEOM_ONLY' for a in added))
rep['added_by_type']=dict(Counter(a['type'] for a in added))
OUT_JSON.write_text(json.dumps(rep,indent=2)+'\n',encoding='utf-8')
print(json.dumps(rep,indent=2))
