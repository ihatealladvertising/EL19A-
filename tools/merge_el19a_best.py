#!/usr/bin/env python3
"""Merge curated V23 base with high-signal blue-sky/NCFC candidates (read-only inputs)."""
from __future__ import annotations
import json, hashlib, xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CURATED=ROOT/'CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml'
BLUE=ROOT/'out/auto_def/el19a_best/EL19A_8CMCKRN5_best_v23.blue_sky.preview.xml'
NCFC=ROOT/'out/ncfc/el19a_ncfc_match_report.json'
A2L=ROOT/'EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_2_donor_target_crosswalk.tsv'
OUT=ROOT/'out/el19a_best_merged/EL19A_8CMCKRN5_best_v23_merged.preview.xml'
REPORT=ROOT/'out/el19a_best_merged/merge_report.json'

def N(a): return int(a,16)
def sha(b): return hashlib.sha256(b).hexdigest()

rom=(ROOT/'VERSA f501.bin').read_bytes()
cur_tree=ET.parse(CURATED); cur_rom=cur_tree.getroot().find('rom')
blue_tree=ET.parse(BLUE); blue_rom=blue_tree.getroot().find('rom')
ncfc=json.load(NCFC.open(encoding='utf-8'))
nc={N(m['address']):m for m in ncfc['matches'] if m.get('address')}
# A2L
import csv
a2l={}
with A2L.open(encoding='utf-8',newline='') as f:
    for r in csv.DictReader(f,delimiter='\t'):
        a2l.setdefault(N(r['target_address']),[]).append(r)

cur_addrs=set()
for e in cur_rom.iter('table'):
    a=e.get('storageaddress')
    if a: cur_addrs.add(N(a))
# also include axes addresses

child_ids={id(c) for x in blue_rom.iter('table') for c in x.findall('table')}
blue_tops=[e for e in blue_rom.iter('table') if e.get('storageaddress') and id(e) not in child_ids]

added=[]; skipped=0; reasons={}
for e in blue_tops:
    a=N(e.get('storageaddress'))
    if a in cur_addrs:
        skipped+=1; continue
    m=nc.get(a)
    cls=(m or {}).get('match_class')
    # include if has real NCFC evidence beyond local-only low-confidence scalar/axis-noise
    include = cls in ('EXACT_PAYLOAD_AND_GEOMETRY','SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN','GEOMETRY_AND_LINKED_CFG_OR_LEAD','AXIS_VECTOR_EXACT')
    # also include strong A2L anchor? no - A2L crosswalk in this file was mostly false friends; skip
    if not include:
        reasons[cls or 'NO_NCFC']=reasons.get(cls or 'NO_NCFC',0)+1
        continue
    # avoid overlap with existing curated extents
    bits=8 if e.get('storagetype') in ('uint8','int8') else 16
    n=int(e.get('sizex') or 1)*int(e.get('sizey') or 1)
    end=a + n*bits//8
    overlap=False
    for c in cur_rom.iter('table'):
        ca=c.get('storageaddress')
        if not ca: continue
        ca=N(ca); cb=8 if c.get('storagetype') in ('uint8','int8') else 16
        cn=int(c.get('sizex') or 1)*int(c.get('sizey') or 1); ce=ca+cn*cb//8
        if a < ce and ca < end:
            overlap=True; break
    if overlap:
        reasons['OVERLAP']=reasons.get('OVERLAP',0)+1
        continue
    # clone element
    ne=ET.fromstring(ET.tostring(e,encoding='utf-8'))
    # clean name/category for merged raw candidate
    old=ne.get('name') or ''
    ne.set('name', f"[NCFC-{cls}] {old}")
    ne.set('category', 'BlueSky//NCFC-Corroborated (Raw Only; Non-Target-Proof)')
    desc=ne.find('description')
    if desc is None: desc=ET.SubElement(ne,'description')
    note=f"[MERGED BLUE-SKY CANDIDATE / is_target_proof=false] NCFC match_class={cls} confidence={(m or {}).get('match_confidence')} matched_layers={(m or {}).get('matched_layers')} contradictions={(m or {}).get('contradictions')[:2] if m else []}. Target bytes read from EL19A ROM; no semantic promotion."
    desc.text = (note + "\n" + (desc.text or '')).strip()
    cur_rom.append(ne)
    added.append({"address":hex(a),"name":old,"class":cls,"confidence":(m or {}).get('match_confidence')})

ET.indent(cur_tree, space='  ')
OUT.parent.mkdir(parents=True, exist_ok=True)
xml_bytes = ("<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(cur_tree.getroot(), encoding='unicode') + "\n").encode('utf-8')
OUT.write_bytes(xml_bytes)

# validate
import sys; sys.path.insert(0,str(ROOT/'tools'))
import romraider_xml_export as rxml
v=rxml.validate_romraider_xml(xml_bytes.decode('utf-8'), rom_size=len(rom), rom_bytes=rom, require_inline_scaling=True)
report={
 'out':str(OUT),'sha256':sha(xml_bytes),'bytes':len(xml_bytes),
 'curated_roots':sum(1 for e in cur_rom.findall('table')),
 'added':len(added),'skipped_existing':skipped,'skip_reasons':reasons,
 'validator':{'valid':v['valid'],'errors':len(v['errors']),'warnings':len(v['warnings']),'summary':v['summary']},
 'added_by_class':{k:sum(1 for x in added if x['class']==k) for k in sorted(set(x['class'] for x in added))},
 'sample_added':added[:30],
}
REPORT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:report[k] for k in ['sha256','bytes','curated_roots','added','skipped_existing','skip_reasons','added_by_class','validator']}, indent=2))
