#!/usr/bin/env python3
"""Cluster max-pool pool-only candidates using direct-read evidence and proximity to known table blocks.

Non-promoting: this tool only ranks/groups raw pool candidates. It does not add
table entries or assert semantics; output is a cluster ledger for review.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
from collections import defaultdict
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'CALIBRATIONS/EL19A_8CMCKRN5_best_promoted_v1.xml'
MAX_POOL = ROOT / 'CALIBRATIONS/EL19A_8CMCKRN5_max_pool_v1.preview.xml'
DIRECT = ROOT / 'EVIDENCE/EL19A_CFG_SWEEP_CURATED/EL19A_DIRECT_ROM_READ_DISCOVERY_V1.json'
OUT_DIR = ROOT / 'out/el19a_cluster'

N = lambda a: int(a, 16) if isinstance(a, str) else a


def load_rom_elements(path):
    """Return all table elements (including children) from an XML rom."""
    tree = ET.parse(path)
    rom_el = tree.getroot().find('.//rom')
    return [e for e in rom_el.iter('table')]


def addr_of(e):
    a = e.get('storageaddress')
    return N(a) if a else None


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # base intervals (all table elements)
    base_elems = load_rom_elements(BASE)
    intervals = []  # (start, end, category)
    base_addrs = set()
    for e in base_elems:
        a = addr_of(e)
        if a is None:
            continue
        base_addrs.add(a)
        b = 8 if (e.get('storagetype') in ('uint8', 'int8')) else 16
        n = int(e.get('sizex') or 1) * int(e.get('sizey') or 1)
        intervals.append((a, a + n * b // 8, e.get('category') or ''))

    def nearest_interval(a):
        best = None
        for idx, (s, e, c) in enumerate(intervals):
            if s <= a < e:
                return 0, (idx, s, e, c)
            if a < s:
                d = s - a
            else:
                d = a - e + 1
            if best is None or d < best[0]:
                best = (d, (idx, s, e, c))
        if best is None:
            return None, None
        return best[0], best[1]

    # max pool tops (tables with storageaddress that are not children)
    max_elems = load_rom_elements(MAX_POOL)
    child_ids = {id(c) for x in max_elems for c in x.findall('table')}
    max_tops = [e for e in max_elems if addr_of(e) is not None and id(e) not in child_ids]
    pool_only = [(a, e) for (a, e) in [(addr_of(e), e) for e in max_tops] if a not in base_addrs]

    # direct candidates indexed by object base
    d = json.load(DIRECT.open(encoding='utf-8'))
    cand_by_base = defaultdict(list)
    for c in d.get('candidates', []):
        b = c.get('object_base')
        if b is None:
            oh = c.get('object_base_hex')
            if isinstance(oh, str) and oh.startswith('0x'):
                b = N(oh)
        if b is not None:
            cand_by_base[b].append(c)

    rows = []
    for a, e in pool_only:
        cands = cand_by_base.get(a, [])
        n_direct = len(cands)
        reader_sites = sum(len(c.get('reader_sites') or []) for c in cands)
        obs = sum(len(c.get('observations') or []) for c in cands)
        target_read = any(c.get('target_read_instruction_observed') for c in cands)
        min_span = min([int(c.get('minimum_observed_span_bytes') or 0) for c in cands if c.get('minimum_observed_span_bytes') is not None] or [0])
        dist, near = nearest_interval(a)
        rows.append({
            'address': a,
            'hex': hex(a),
            'type': e.get('type'),
            'sizex': e.get('sizex'),
            'sizey': e.get('sizey'),
            'storagetype': e.get('storagetype'),
            'name': e.get('name') or '',
            'n_direct': n_direct,
            'reader_sites': reader_sites,
            'observations': obs,
            'target_read': target_read,
            'min_span': min_span,
            'dist_to_base': dist if dist is not None else None,
            'near_interval': near,
            'near_category': (near[3] if near else None),
        })

    direct_ev = [r for r in rows if r['n_direct'] > 0]
    print(f'pool_only={len(rows)} direct_evidence_rows={len(direct_ev)}')

    # block clustering: group by nearest base interval identity
    block_groups = defaultdict(list)
    for r in rows:
        key = r['near_interval']
        if key is None:
            key = ('none', r['address'])
        block_groups[key].append(r)

    # run clustering: consecutive sorted addresses with gap <= 0x20
    sorted_rows = sorted(rows, key=lambda r: r['address'])
    run_groups = []
    cur = []
    prev = None
    for r in sorted_rows:
        if prev is not None and r['address'] - prev <= 0x20:
            cur.append(r)
        else:
            if cur:
                run_groups.append(cur)
            cur = [r]
        prev = r['address']
    if cur:
        run_groups.append(cur)

    def summarize(rows_):
        return {
            'count': len(rows_),
            'addresses': [r['hex'] for r in rows_],
            'n_direct': sum(r['n_direct'] for r in rows_),
            'reader_sites': sum(r['reader_sites'] for r in rows_),
            'observations': sum(r['observations'] for r in rows_),
            'target_read_any': any(r['target_read'] for r in rows_),
            'types': sorted({r['type'] for r in rows_}),
            'near_categories': sorted({str(r['near_category']) for r in rows_}),
            'max_dist': max([r['dist_to_base'] for r in rows_] or [None]),
        }

    block_report = {}
    for key, rs in block_groups.items():
        s = summarize(rs)
        k = key if isinstance(key, tuple) and key and key[0] != 'none' else ('none',)
        block_report[str(k)] = s

    run_report = [summarize(g) for g in run_groups]

    # interesting clusters: >=2 members, or with direct evidence
    interesting_block = {k: s for k, s in block_report.items() if s['count'] >= 2 or s['n_direct'] > 0}
    interesting_run = [s for s in run_report if s['count'] >= 2 or s['n_direct'] > 0]

    out = {
        'schema': 'el19a-pool-cluster/v1',
        'base': str(BASE),
        'max_pool': str(MAX_POOL),
        'direct': str(DIRECT),
        'pool_only_total': len(rows),
        'direct_evidence_rows': len(direct_ev),
        'block_cluster_count': len(block_report),
        'block_interesting_count': len(interesting_block),
        'run_cluster_count': len(run_report),
        'run_interesting_count': len(interesting_run),
        'block_clusters': block_report,
        'run_clusters': run_report,
    }
    (OUT_DIR / 'el19a_pool_cluster_ledger.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')

    print('block clusters:', len(block_report), 'interesting:', len(interesting_block))
    print('run clusters:', len(run_report), 'interesting:', len(interesting_run))
    print('wrote', OUT_DIR / 'el19a_pool_cluster_ledger.json')


if __name__ == '__main__':
    main()
