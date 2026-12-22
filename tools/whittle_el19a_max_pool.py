#!/usr/bin/env python3
"""Rank and whittle max-pool RAW_GEOM_ONLY candidates using direct-read/CFG evidence.

Non-promoting: evidence ranking only. No semantic names/units asserted as target proof.
"""
from __future__ import annotations
import json, hashlib, xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'CALIBRATIONS/EL19A_8CMCKRN5_best_promoted_v1.xml'
MAX_POOL=ROOT/'CALIBRATIONS/EL19A_8CMCKRN5_max_pool_v1.preview.xml'
DIRECT=ROOT/'EVIDENCE/EL19A_CFG_SWEEP_CURATED/EL19A_DIRECT_ROM_READ_DISCOVERY_V1.json'
NCFC=ROOT/'out/ncfc/el19a_ncfc_match_report.json'
OUT_DIR=ROOT/'out/el19a_whittle'
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON=OUT_DIR/'whittle_ranked.json'
OUT_MD=OUT_DIR/'whittle_ranked.md'
OUT_XML=OUT_DIR/'EL19A_8CMCKRN5_whittled_v1.preview.xml'
OUT_REPORT=OUT_DIR/'whittle_report.json'

N=lambda a:int(a,16)
rom=(ROOT/'VERSA f501.bin').read_bytes()

base_tree=ET.parse(BASE); base_rom=base_tree.getroot().find('rom')
max_tree=ET.parse(MAX_POOL); max_rom=max_tree.getroot().find('rom')

# curated/base addresses and intervals
base_addrs=set()
base_intervals=[]
main_intervals=[]
for e in base_rom.iter('table'):
    a=e.get('storageaddress')
    if not a: continue
    a=N(a); base_addrs.add(a)
    b=8 if e.get('storagetype') in ('uint8','int8') else 16
    n=int(e.get('sizex') or 1)*int(e.get('sizey') or 1)
    end=a+n*b//8
    base_intervals.append((a,end,(e.get('category') or '')))
    if (e.get('category') or '').startswith('Main//'):
        main_intervals.append((a,end))

def nearest_interval_dist(a, intervals):
    # distance to nearest interval (0 if inside)
    best=10**9
    for item in intervals:
        s,e = item[0], item[1]
        if a < s: d=s-a
        elif a >= e: d=a-e+1
        else: return 0
        if d < best: best=d
    return best

# load direct candidates
print('loading direct discovery...')
d=json.load(DIRECT.open(encoding='utf-8'))
cands=d.get('candidates',[])
print('direct candidates',len(cands))
# index by object base
direct_by_addr=defaultdict(list)
for c in cands:
    base=c.get('object_base')
    if base is None:
        oh=c.get('object_base_hex')
        if isinstance(oh,str) and oh.startswith('0x'):
            try: base=N(oh)
            except: base=None
    if base is None: continue
    direct_by_addr[int(base)].append(c)

# collect max-pool-only entries
child_ids={id(c) for x in max_rom.iter('table') for c in x.findall('table')}
max_tops=[e for e in max_rom.iter('table') if e.get('storageaddress') and id(e) not in child_ids]
pool_only=[]
for e in max_tops:
    a=N(e.get('storageaddress'))
    if a in base_addrs: continue
    pool_only.append((a,e))
print('pool-only entries',len(pool_only))

rows=[]
for a,e in pool_only:
    dcands=direct_by_addr.get(a,[])
    reader_sites=0
    obs=0
    target_read=False
    classes=set()
    min_span=0
    widths=set()
    for c in dcands:
        rs=c.get('reader_sites') or []
        ob=c.get('observations') or []
        reader_sites += len(rs) if isinstance(rs,list) else 0
        obs += len(ob) if isinstance(ob,list) else 0
        target_read = target_read or bool(c.get('target_read_instruction_observed'))
        classes.add(c.get('discovery_class'))
        try: min_span=max(min_span,int(c.get('minimum_observed_span_bytes') or 0))
        except: pass
        w=c.get('element_width_bytes')
        if w: widths.add(int(w))
    near_main=nearest_interval_dist(a,main_intervals)
    near_any=nearest_interval_dist(a,base_intervals)
    t=e.get('type'); sx=int(e.get('sizex') or 1); sy=int(e.get('sizey') or 1)
    score=0
    reasons=[]
    if dcands:
        score += 120; reasons.append('direct_read_candidate')
    if target_read:
        score += 25; reasons.append('target_read_instruction_observed')
    score += min(reader_sites,20)*3
    if reader_sites: reasons.append(f'reader_sites={reader_sites}')
    score += min(obs,20)*1
    if obs: reasons.append(f'observations={obs}')
    if t=='3D': score += 20; reasons.append('3D')
    elif t=='2D': score += 10; reasons.append('2D')
    if near_main==0: score += 15; reasons.append('inside_main_interval')
    elif near_main <= 0x40: score += 12; reasons.append('near_main_<=0x40')
    elif near_main <= 0x200: score += 8; reasons.append('near_main_<=0x200')
    elif near_main <= 0x800: score += 3; reasons.append('near_main_<=0x800')
    if min_span >= 16: score += 5; reasons.append(f'min_span={min_span}')
    # prefer addresses in calibration data-ish range
    if a >= 0x8000: score += 2
    rows.append({
        'address':hex(a),'score':score,'type':t,'sizex':sx,'sizey':sy,
        'storagetype':e.get('storagetype'),'name':e.get('name'),
        'direct_candidates':len(dcands),'reader_sites':reader_sites,'observations':obs,
        'target_read_instruction_observed':target_read,'discovery_classes':sorted(x for x in classes if x),
        'min_observed_span_bytes':min_span,'element_widths':sorted(widths),
        'nearest_main_distance':near_main,'nearest_any_curated_distance':near_any,
        'reasons':reasons,
        'is_target_proof':False,'semantic_equivalence_asserted':False,
    })

rows.sort(key=lambda r:(-r['score'], r['address']))
OUT_JSON.write_text(json.dumps({'schema':'el19a-whittle-rank/v1','base':str(BASE.name),'max_pool':str(MAX_POOL.name),'direct_candidates_indexed':len(cands),'pool_only_count':len(rows),'rows':rows},indent=2)+'\n',encoding='utf-8')

# build whittled XML: base + rows with score >= threshold OR has direct-read evidence OR 2D/3D
THRESH=120  # direct-read candidate gives 120
selected=[r for r in rows if r['score']>=THRESH or r['type'] in ('2D','3D')]
sel_addrs={int(r['address'],16) for r in selected}

# also create a stricter "direct-evidence" xml
direct_rows=[r for r in rows if r['direct_candidates']>0]
geom_rows=[r for r in rows if r['type'] in ('2D','3D')]

wh_tree=ET.parse(BASE); wh_rom=wh_tree.getroot().find('rom')
# map address to element from max pool
max_by_addr={}
for a,e in pool_only: max_by_addr[a]=e

for r in selected:
    a=int(r['address'],16); e=max_by_addr.get(a)
    if e is None: continue
    ne=ET.fromstring(ET.tostring(e,encoding='utf-8'))
    desc=ne.find('description')
    if desc is None: desc=ET.SubElement(ne,'description'); desc.text=''
    note=(f"[WHITTLED PROMOTION is_target_proof=False] score={r['score']} reasons={r['reasons']} "
          f"direct_candidates={r['direct_candidates']} reader_sites={r['reader_sites']} observations={r['observations']} "
          f"target_read={r['target_read_instruction_observed']} nearest_main_dist={hex(r['nearest_main_distance'])}.")
    desc.text=(note+'\n'+(desc.text or '')).strip()
    ne.set('category', ne.get('category','BlueSky//MaxPool').replace('BlueSky//MaxPool','BlueSky//Whittled (direct/shape evidence; non-target-proof)'))
    wh_rom.append(ne)

ET.indent(wh_tree, space='  ')
xml_bytes=("<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(wh_tree.getroot(), encoding='unicode') + "\n").encode('utf-8')
OUT_XML.write_bytes(xml_bytes)

# validate
import sys; sys.path.insert(0,str(ROOT/'tools'))
import romraider_xml_export as rxml
v=rxml.validate_romraider_xml(xml_bytes.decode('utf-8'), rom_size=len(rom), rom_bytes=rom, require_inline_scaling=True)

rep={
 'base':str(BASE.relative_to(ROOT)),'max_pool':str(MAX_POOL.relative_to(ROOT)),
 'out_xml':str(OUT_XML.relative_to(ROOT)),'out_xml_sha256':hashlib.sha256(xml_bytes).hexdigest(),'out_xml_bytes':len(xml_bytes),
 'pool_only_total':len(rows),
 'selected_total':len(selected),
 'selected_direct_evidence':sum(1 for r in selected if r['direct_candidates']>0),
 'selected_geom_2d3d_only':sum(1 for r in selected if r['direct_candidates']==0 and r['type'] in ('2D','3D')),
 'direct_evidence_rows_total':len(direct_rows),
 'geom_2d3d_rows_total':len(geom_rows),
 'score_threshold':THRESH,
 'validator':{'valid':v['valid'],'errors':len(v['errors']),'warnings':len(v['warnings']),'summary':v['summary']},
 'top_40':rows[:40],
}
OUT_REPORT.write_text(json.dumps(rep,indent=2)+'\n',encoding='utf-8')

# md
lines=[
 '# EL19A max-pool whittle ranking (v1)',
 '',
 f'- Base: `{rep["base"]}`',
 f'- Max pool: `{rep["max_pool"]}`',
 f'- Pool-only candidates ranked: {rep["pool_only_total"]}',
 f'- Selected into whittled XML (score>={THRESH} OR 2D/3D): {rep["selected_total"]}',
 f'- Selected with direct-read evidence: {rep["selected_direct_evidence"]}',
 f'- Selected 2D/3D without direct-read: {rep["selected_geom_2d3d_only"]}',
 f'- Direct-read evidenced rows (total): {rep["direct_evidence_rows_total"]}',
 f'- Validator: valid={v["valid"]} errors={len(v["errors"])} warnings={len(v["warnings"])} roots={v["summary"]["table_count"]}',
 '',
 '## Top 40 ranked pool-only candidates',
 '',
 '| score | addr | type | size | direct | readers | obs | near_main | name |',
 '|---:|---|---|---:|---:|---:|---:|---:|---|',
]
for r in rows[:40]:
    lines.append(f"| {r['score']} | {r['address']} | {r['type']} | {r['sizex']}x{r['sizey']} | {r['direct_candidates']} | {r['reader_sites']} | {r['observations']} | {hex(r['nearest_main_distance'])} | {str(r['name'])[:70]} |")
OUT_MD.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({k:rep[k] for k in ['pool_only_total','selected_total','selected_direct_evidence','selected_geom_2d3d_only','direct_evidence_rows_total','geom_2d3d_rows_total','validator']}, indent=2))
