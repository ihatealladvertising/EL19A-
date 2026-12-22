#!/usr/bin/env python3
"""Promote/annotate curated EL19A V23 using all available evidence (loosened).

- Keeps structural layout/addresses/axes unchanged.
- Adds evidence annotations and (where clearly supported) promotes names/categories.
- Marks all promotions as hypothesis (is_target_proof=False) unless already target-proven.
"""
from __future__ import annotations
import json, csv, hashlib, xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml'
NCFC=ROOT/'out/ncfc/el19a_ncfc_match_report.json'
XDF=ROOT/'out/19be2a_bridge/curated_base/xdf_el19a_crosswalk.json'
A2L=ROOT/'EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_2_donor_target_crosswalk.tsv'
COV=ROOT/'EVIDENCE/EL19A_CURATED_V23_COVERAGE_V1.json'
OUT=ROOT/'out/el19a_best_promoted/EL19A_8CMCKRN5_best_promoted_v1.xml'
REPORT=ROOT/'out/el19a_best_promoted/promote_report.json'
OUT.parent.mkdir(parents=True, exist_ok=True)

N=lambda a:int(a,16)
rom=(ROOT/'VERSA f501.bin').read_bytes()

ncfc=json.load(NCFC.open(encoding='utf-8'))
nm={N(m['address']):m for m in ncfc['matches'] if m.get('address')}
xdf=json.load(XDF.open(encoding='utf-8'))
xdf_ann = {int(k,16):v for k,v in xdf.get('annotations',{}).items()}
# build xdf items by approximate translated address? we don't have proven translation except anchors.
# but we can index by donor title keywords for manual mapping.
xdf_items=xdf.get('items',[])

# A2L crosswalk (non-promoting hints; many false friends - only keep as notes)
a2l=defaultdict(list)
if A2L.exists():
    with A2L.open(encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            a2l[N(r['target_address'])].append(r)

# load direct-read observations summary (which ROM addresses are read by code)
# Use the small tsv context sweep to see which addresses appear as direct reader hits.
direct_addr_counts=defaultdict(int)
sweep_tsv=ROOT/'EVIDENCE/EL19A_CFG_SWEEP_CURATED/EL19A_DIRECT_READER_AND_PERIPHERAL_SWEEP_V1.tsv'
if sweep_tsv.exists():
    with sweep_tsv.open(encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            # try common columns
            for k in ('rom_address','address','target_address','data_address','literal'):
                v=r.get(k)
                if v and v.startswith('0x'):
                    try: direct_addr_counts[N(v)] += 1
                    except: pass
                    break

# curated
cur_tree=ET.parse(BASE); cur_rom=cur_tree.getroot().find('rom')
child_ids={id(c) for p in cur_rom.iter('table') for c in p.findall('table')}
tops=[e for e in cur_rom.iter('table') if e.get('storageaddress') and id(e) not in child_ids]

# explicit XDF donor-name promotions (user loosened restrictions) - ONLY where we have an anchor mapping.
# Anchors from crosswalk: 0x9B2E<-0x9951 Cold Ignition Trim, 0x9C2E<-0x9A51 High Octane Ignition Trim, 0x9DAE<-0x9B51 Regular Ignition Trim
# 0xA552 Fuel Compensation 16x16, 0xB012/B112/B212 Knock Map 1/2/3 conflict unresolved (keep existing name but note)
XDF_NAME_PROMOTIONS = {
    0x9B2E: {
        'name': 'Cold Ignition Trim (16x16) [XDF-STRUCTURAL LEAD 19BE2A 0x9951; scaling unresolved]',
        'category': 'Main//Ignition Timing//Base & Blend Maps',
        'note': 'XDF donor 19BE2A.xdf "Cold Ignition Trim ?" (0x9951, 16x16 uint8 axis 0x9950 "rpm n-64"). EL19A bytes/axes read from target ROM. Structural/offset lead (+0x1DD block) only; bit7/x-64 degree scaling UNPROVEN on EL19A; is_target_proof=False.',
    },
    0x9C2E: {
        'name': 'High Octane Ignition Trim (16x16) [XDF-STRUCTURAL LEAD 19BE2A 0x9A51; scaling unresolved]',
        'category': 'Main//Ignition Timing//Base & Blend Maps',
        'note': 'XDF donor 19BE2A.xdf "High Octane Ignition Trim ?" (0x9A51, 16x16 uint8 axis 0x9A50 "rpm n-64"). EL19A bytes/axes read from target ROM. Structural/offset lead (+0x1DD) only; bit7/x-64 degree scaling UNPROVEN on EL19A; is_target_proof=False.',
    },
    0x9DAE: {
        'name': 'Regular Ignition Trim (16x16) [XDF-STRUCTURAL LEAD 19BE2A 0x9B51; scaling unresolved]',
        'category': 'Main//Ignition Timing//Base & Blend Maps',
        'note': 'XDF donor 19BE2A.xdf "Regular Ignition Trim ?" (0x9B51, 16x16 uint8 axis 0x9B50 "rpm n-64"). EL19A bytes/axes read from target ROM. Structural/offset lead (+0x25D) only; bit7/x-64 degree scaling UNPROVEN on EL19A; is_target_proof=False.',
    },
    0xA552: {
        'name': 'Target Fuel Enrichment / Compensation Map (16x16) [XDF CONFIRMED SCALING MATCH 19BE2A 0xA2D1] (0A552)',
        'category': 'Main//Fuel Delivery//Enrichment, Trim & Compensation',
        'note': 'XDF donor 19BE2A.xdf "Fuel Compensation" (0xA2D1, 16x16 uint16, eq X/128*100) matches EL19A target bytes+axis+scaling (Data_Pct_x0p78125). Scaling equivalence confirmed; functional role remains donor-hypothesis (is_target_proof=False).',
    },
}

changes=[]
for e in tops:
    a=N(e.get('storageaddress'))
    m=nm.get(a)
    ann=xdf_ann.get(a)
    desc_el=e.find('description')
    if desc_el is None:
        desc_el=ET.SubElement(e,'description'); desc_el.text=''
    base_desc=desc_el.text or ''

    notes=[]

    # XDF anchor promotion
    if a in XDF_NAME_PROMOTIONS:
        p=XDF_NAME_PROMOTIONS[a]
        old_name=e.get('name')
        e.set('name', p['name'])
        if p.get('category'): e.set('category', p['category'])
        notes.append('[PROMOTED-HYPOTHESIS loosened] ' + p['note'])
        changes.append({'address':hex(a),'kind':'xdf_anchor_promotion','from':old_name,'to':p['name']})

    # NCFC corpus naming hints (non-destructive: append to description; only rename if generic)
    if m:
        cls=m.get('match_class')
        conf=m.get('match_confidence')
        hits=m.get('corpus_name_hits') or []
        # collect donor names
        donor_names=[]
        for h in hits[:5]:
            nmh=h.get('table_name') or h.get('name') or h.get('xml_name')
            if nmh and nmh not in donor_names: donor_names.append(str(nmh)[:80])
        # also near motif
        for h in (m.get('near_motif_hits') or [])[:3]:
            nmh=h.get('table_name') or h.get('name')
            if nmh and str(nmh)[:80] not in donor_names: donor_names.append(str(nmh)[:80])
        if donor_names and cls in ('EXACT_PAYLOAD_AND_GEOMETRY','SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN','GEOMETRY_AND_LINKED_CFG_OR_LEAD'):
            notes.append(f"[NCFC {cls} conf={conf} is_target_proof=False] donor-name hints: {' | '.join(donor_names[:4])}")
        elif donor_names and cls=='TARGET_LOCAL_ONLY':
            notes.append(f"[NCFC TARGET_LOCAL_ONLY conf={conf}] donor-name hints (weak): {' | '.join(donor_names[:2])}")
        # promote generic unknown-use names when exact payload+geometry and donor names agree
        cur_name=e.get('name') or ''
        generic = ('Unknown Use' in cur_name) or ('Unnamed' in cur_name) or cur_name.startswith('[P] 1D') or cur_name.startswith('[P] 2D') or cur_name.startswith('[P] 3D')
        if generic and donor_names and cls=='EXACT_PAYLOAD_AND_GEOMETRY' and conf in ('MEDIUM_EXACT_PAYLOAD','HIGH_EXACT_PAYLOAD'):
            # pick a compact donor name
            dn=donor_names[0]
            new_name=f"{dn} [NCFC-EXACT DONOR HINT; is_target_proof=False] ({hex(a).upper().replace('X','x')})"
            e.set('name', new_name)
            # move to Main//Corroborated Donor Hints (Promoted-Hypothesis) only if currently Other//Unknown Use
            cat=e.get('category') or ''
            if cat.startswith('Other//Unknown Use'):
                e.set('category','Main//Corroborated Donor Hints (NCFC Exact; Non-Target-Proof)//' + cat.split('//')[-1])
            notes.append(f"[PROMOTED-HYPOTHESIS loosened] renamed from generic using NCFC exact donor hint: {dn}")
            changes.append({'address':hex(a),'kind':'ncfc_exact_rename','from':cur_name,'to':new_name})

    # A2L hints (only as note, never rename)
    if a in a2l:
        syms=[]
        for r in a2l[a][:3]:
            syms.append(f"{r.get('donor_symbol')}({r.get('semantic_disposition')},target_proof={r.get('is_target_proof')})")
        notes.append('[A2L cross-arch donor hint, not target proof] ' + ' | '.join(syms))

    # direct read evidence
    dc=direct_addr_counts.get(a,0)
    if dc:
        notes.append(f'[CFG/direct-sweep] ROM address referenced by {dc} direct-read observation row(s) in curated sweep.')

    if notes:
        # prepend notes (keep existing)
        new_desc = '\n'.join(notes) + ('\n' + base_desc if base_desc else '')
        desc_el.text = new_desc.strip()

ET.indent(cur_tree, space='  ')
xml_bytes=("<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(cur_tree.getroot(), encoding='unicode') + "\n").encode('utf-8')
OUT.write_bytes(xml_bytes)

# validate
import sys; sys.path.insert(0,str(ROOT/'tools'))
import romraider_xml_export as rxml
v=rxml.validate_romraider_xml(xml_bytes.decode('utf-8'), rom_size=len(rom), rom_bytes=rom, require_inline_scaling=True)
rep={
 'out':str(OUT.relative_to(ROOT)),'sha256':hashlib.sha256(xml_bytes).hexdigest(),'bytes':len(xml_bytes),
 'base_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest(),
 'validator':{'valid':v['valid'],'errors':len(v['errors']),'warnings':len(v['warnings']),'summary':v['summary']},
 'changes':len(changes),'change_kinds':{},
 'sample_changes':changes[:40],
}
from collections import Counter
rep['change_kinds']=dict(Counter(c['kind'] for c in changes))
REPORT.write_text(json.dumps(rep,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(rep,indent=2,ensure_ascii=False))
