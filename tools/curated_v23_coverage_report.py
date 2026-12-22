#!/usr/bin/env python3
"""Curated EL19A V23 expected-vs-found coverage report (read-only, non-promoting)."""
from __future__ import annotations
import csv, json, hashlib, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml"
V22 = ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"
INV = ROOT / "EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv"
NCFC = ROOT / "out/ncfc/el19a_ncfc_match_report.json"
CAT = ROOT / "out/19be2a_bridge/curated_base/signature_catalog.json"
FINDER = ROOT / "out/19be2a_bridge/curated_base/finder_el19a.json"
XDF = ROOT / "out/19be2a_bridge/curated_base/xdf_el19a_crosswalk.json"
OUT_JSON = ROOT / "EVIDENCE/EL19A_CURATED_V23_COVERAGE_V1.json"
OUT_MD = ROOT / "EVIDENCE/EL19A_CURATED_V23_COVERAGE_V1.md"

def N(a): return int(a,16) if isinstance(a,str) else int(a)
def sha(p): b=Path(p).read_bytes(); return hashlib.sha256(b).hexdigest(), len(b)

def load_xml(p):
    r=ET.parse(p).getroot().find('rom')
    all_t=[e for e in r.iter('table') if e.get('storageaddress')]
    child_ids={id(c) for p in all_t for c in p.findall('table')}
    tops=[e for e in all_t if id(e) not in child_ids]
    return tops, all_t

def main():
    tops,all_t=load_xml(CURATED)
    v22_tops,_=load_xml(V22)
    inv=list(csv.DictReader(INV.open(encoding='utf-8'),delimiter='\t'))
    v22_roots={N(x['address']):x for x in inv if x['role']=='ROOT'}
    v22_axes={N(x['address']):x for x in inv if x['role']=='AXIS' and x.get('address')}
    ncfc=json.load(NCFC.open(encoding='utf-8'))
    nc={N(m['address']):m for m in ncfc['matches'] if m.get('address')}
    cat=json.load(CAT.open(encoding='utf-8'))
    finder=json.load(FINDER.open(encoding='utf-8'))
    xdf=json.load(XDF.open(encoding='utf-8'))
    hit_addrs={N(h['address']) for h in finder['hits']}
    cat_addrs={N(s['address']) for s in cat['signatures']}

    top_addrs={N(e.get('storageaddress')):e for e in tops}
    all_addrs={N(e.get('storageaddress')):e for e in all_t}
    v22_top_addrs={N(e.get('storageaddress')):e for e in v22_tops}

    # V22 scaling diffs
    scaling_diffs=[]
    for a in sorted(set(v22_top_addrs)&set(top_addrs)):
        vs,cs=v22_top_addrs[a].get('scaling'), top_addrs[a].get('scaling')
        if vs!=cs:
            scaling_diffs.append({"address":hex(a),"v22_scaling":vs,"curated_scaling":cs,"name":top_addrs[a].get('name')})

    root_rows=[]
    for a,e in sorted(top_addrs.items()):
        m=nc.get(a)
        root_rows.append({
            "address":hex(a),"name":e.get('name'),"category":e.get('category'),
            "type":e.get('type'),"scaling":e.get('scaling'),
            "storagetype":e.get('storagetype'),"sizex":e.get('sizex'),"sizey":e.get('sizey'),
            "in_v22_root_inventory":a in v22_roots,
            "in_v22_xml":a in v22_top_addrs,
            "ncfc_match_class": (m or {}).get('match_class'),
            "ncfc_match_confidence": (m or {}).get('match_confidence'),
            "finder_hit": a in hit_addrs,
            "catalog_signature": a in cat_addrs,
            "non_raw_scaling": not (e.get('scaling') or '').startswith('Raw_'),
            "is_target_proof": False,
        })

    acc=ncfc['expected_set_accounting']
    # missing-family triage (non-promoting): see if any curated root name/category contains family tokens
    family_rows=[]
    for fam in acc.get('missing_expected_families_sample',[]):
        toks=[t.lower() for t in fam.replace('(',' ').replace(')',' ').replace('/',' ').replace(':',' ').split() if len(t)>2]
        name_hits=[]
        for a,e in top_addrs.items():
            hay=((e.get('name') or '')+' '+(e.get('category') or '')).lower()
            score=sum(1 for t in toks if t in hay)
            if score>=max(2,len(toks)-1):
                name_hits.append({"address":hex(a),"name":e.get('name'),"category":e.get('category'),"token_score":score})
        # xdf donor anchor hint
        xdf_hint=None
        fam_l=fam.lower()
        if 'cold ignition trim' in fam_l: xdf_hint={'xref':'19BE2A.xdf 0x9951 -> EL19A 0x09B2E structural lead only','status':'NON_PROMOTING'}
        if 'high octane ignition trim' in fam_l: xdf_hint={'xref':'19BE2A.xdf 0x9A51 -> EL19A 0x09C2E structural lead only','status':'NON_PROMOTING'}
        if 'regular ignition trim' in fam_l: xdf_hint={'xref':'19BE2A.xdf 0x9B51 -> EL19A 0x09DAE structural lead only','status':'NON_PROMOTING'}
        family_rows.append({"family":fam,"name_token_hits":name_hits[:8],"xdf_donor_hint":xdf_hint,"status":"UNRESOLVED_NON_PROMOTING"})

    summary={
        "schema":"el19a-curated-v23-coverage/v1",
        "is_target_proof":False,
        "semantic_equivalence_asserted":False,
        "inputs":{
            "curated_xml":{"path":str(CURATED.relative_to(ROOT)),"sha256":sha(CURATED)[0],"bytes":sha(CURATED)[1]},
            "v22_xml":{"path":str(V22.relative_to(ROOT)),"sha256":sha(V22)[0],"bytes":sha(V22)[1]},
            "ncfc_report":{"path":str(NCFC.relative_to(ROOT)),"sha256":sha(NCFC)[0]},
            "signature_catalog":{"path":str(CAT.relative_to(ROOT)),"sha256":sha(CAT)[0]},
            "finder":{"path":str(FINDER.relative_to(ROOT)),"sha256":sha(FINDER)[0]},
            "xdf_crosswalk":{"path":str(XDF.relative_to(ROOT)),"sha256":sha(XDF)[0]},
        },
        "counts":{
            "curated_roots":len(tops),"curated_axes":len(all_t)-len(tops),"curated_unique_addresses":len(all_addrs),
            "v22_roots_inventory":len(v22_roots),"v22_axes_inventory_unique":len(v22_axes),
            "v22_roots_present_in_curated":len(set(v22_roots)&set(top_addrs)),
            "v22_roots_missing_from_curated":len(set(v22_roots)-set(top_addrs)),
            "v22_axes_present_in_curated":len(set(v22_axes)&set(all_addrs)),
            "v22_axes_missing_from_curated":len(set(v22_axes)-set(all_addrs)),
            "ncfc_exact_payload_geometry_roots":sum(1 for r in root_rows if r['ncfc_match_class']=='EXACT_PAYLOAD_AND_GEOMETRY'),
            "ncfc_near_pattern_roots":sum(1 for r in root_rows if r['ncfc_match_class']=='SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN'),
            "ncfc_cfg_or_lead_roots":sum(1 for r in root_rows if r['ncfc_match_class']=='GEOMETRY_AND_LINKED_CFG_OR_LEAD'),
            "ncfc_target_local_only_roots":sum(1 for r in root_rows if r['ncfc_match_class']=='TARGET_LOCAL_ONLY'),
            "ncfc_no_entry_roots":sum(1 for r in root_rows if r['ncfc_match_class'] is None),
            "finder_hit_roots":sum(1 for r in root_rows if r['finder_hit']),
            "non_raw_scaling_roots":sum(1 for r in root_rows if r['non_raw_scaling']),
            "scaling_diffs_vs_v22":len(scaling_diffs),
        },
        "v22_roots_missing_from_curated":[hex(a) for a in sorted(set(v22_roots)-set(top_addrs))],
        "v22_axes_missing_from_curated":[hex(a) for a in sorted(set(v22_axes)-set(all_addrs))],
        "scaling_diffs_vs_v22":scaling_diffs,
        "ncfc_expected_set_accounting":acc,
        "missing_family_triage":family_rows,
        "roots":root_rows,
    }
    OUT_JSON.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

    c=summary['counts']
    lines=[
        '# EL19A curated V23 coverage report (V1)',
        '',
        f'- Curated base: `{summary["inputs"]["curated_xml"]["path"]}` SHA-256 `{summary["inputs"]["curated_xml"]["sha256"]}`',
        f'- V22 baseline: `{summary["inputs"]["v22_xml"]["path"]}` SHA-256 `{summary["inputs"]["v22_xml"]["sha256"]}`',
        f'- NCFC report: `{summary["inputs"]["ncfc_report"]["path"]}` SHA-256 `{summary["inputs"]["ncfc_report"]["sha256"]}`',
        f'- No promotion: `is_target_proof=False`, `semantic_equivalence_asserted=False`.',
        '',
        '## Counts',
        '',
        f'| Metric | Value |',
        f'|---|---:|',
    ]
    for k,v in c.items(): lines.append(f'| {k} | {v} |')
    lines += [
        '',
        '## V22 gaps (curated base)',
        '',
        f'- Missing V22 roots: {summary["v22_roots_missing_from_curated"] or "none"}',
        f'- Missing V22 axis addresses: {summary["v22_axes_missing_from_curated"] or "none"}',
        '',
        '## V22→curated scaling diffs (13)',
        '',
        '| Address | V22 scaling | Curated scaling | Name |',
        '|---|---|---|---|',
    ]
    for d in scaling_diffs:
        lines.append(f"| {d['address']} | `{d['v22_scaling']}` | `{d['curated_scaling']}` | {d['name']} |")
    lines += [
        '',
        '## Missing strict SH7058 template families (NCFC expected-set; non-promoting triage)',
        '',
        'These are family-level NCFC gaps; name-token hits are lexical only and do not prove identity.',
        '',
    ]
    for fr in family_rows:
        hint = f" XDF donor hint: {fr['xdf_donor_hint']['xref']}" if fr['xdf_donor_hint'] else ''
        lines.append(f"- `{fr['family']}`: {len(fr['name_token_hits'])} lexical name hits.{hint}")
        for h in fr['name_token_hits'][:3]:
            lines.append(f"  - {h['address']} `{h['name']}` ({h['category']})")
    OUT_MD.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in summary['counts'].items()}))

if __name__=='__main__':
    main()
