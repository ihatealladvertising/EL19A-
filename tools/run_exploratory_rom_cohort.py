#!/usr/bin/env python3
"""Run pinned MR18/MR20 blue-sky scans; ingest M4R only as quarantined donors."""
from __future__ import annotations
import argparse, copy, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from lib.romtool.ncfc_corpus import build_ncfc_unified_index, load_ncfc_unified_index, save_ncfc_unified_index
from lib.romtool.nissan_kb import NISSAN_KB_VERSION, _ingest_paired_a2l, _norm_storage, build_nissan_kb, load_nissan_kb, save_nissan_kb
from tools.auto_define_rom import DEFAULT_NCFC_INDEX_PATH, auto_define_rom
from tools.sh705x_discovery_v2 import atomic_write_json
from tools.sh705x_rom_loader import load_any_rom, load_ems3110_cal_bytes, parse_nissan_metadata, read_container_bytes

NISSAN = [
    ("MR18", "EL19A", "VERSA f501.bin"),
    ("MR18", "EL13A_CVT", "EVIDENCE/mr18bin.zip!23710-EL13A-08-C11-MR18DE-CVT.bin"),
    ("MR18", "8W83B_AT", "EVIDENCE/mr18bin.zip!23710-8W83B-08-C11-MR18DE-AT.bin"),
    ("MR18", "EE310_MT", "EVIDENCE/mr18bin.zip!23710-EE310-07-C11-MR18DE-MT.bin"),
    ("MR20", "QASHQAI_MR20", "EVIDENCE/side project/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.bin"),
    ("MR20", "23710_BB13D", "EVIDENCE/side project/dat.zip!23710BB13D.dat"),
    ("MR20", "23710_9AH3E", "EVIDENCE/side project/dat.zip!237109AH3E.dat"),
    ("MR20", "23710_4ME6B", "EVIDENCE/side project/dat.zip!237104ME6B.dat"),
    ("MR20", "23710_9SA1A", "EVIDENCE/side project/dat.zip!237109SA1A.dat"),
]
EXCLUDED_NON_MR_COHORT = [
    {
        "claimed_cohort": "MR20",
        "label": "23710_3HN8A",
        "source_path": "EVIDENCE/side project/dat.zip!237103HN8A.dat",
        "actual_engine_family": "HR12DE",
        "cpu": "SH705828N",
        "reason": "EXCLUDED_HR12DE_NOT_MR18_OR_MR20",
    },
    {
        "claimed_cohort": "MR18",
        "label": "EM43A",
        "source_path": "EVIDENCE/mr18bin.zip!EM43A.OsirisROM",
        "actual_engine_family": "MR18DE_UPREV_MIRROR_FIXTURE",
        "cpu": "SH705822N",
        "reason": "EXCLUDED_EM43A_SCANNER_CALIBRATION_FIXTURE_NEVER_SEEDS_NCFC",
    },
]
M4R=[
("M4R-712","EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L","EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP"),
("M4R-712","EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L","EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19"),
("M4R-712","EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L","EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.hex"),
("M4R-712","EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L","EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.s19"),
("M4R-712","EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L","EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS_carti_RR.s19"),
("M4R-712","EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L","EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS_carti_RR.hex"),
("M4R-746","EVIDENCE/renault new/m4r/RD9A0200_INV.A2L","EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19"),
("M4R-746","EVIDENCE/renault new/m4r/RD9A0200_INV.A2L","EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.hex"),
]
def sha(b): return hashlib.sha256(b).hexdigest()
def tag_m4r(r):
    r.update(evidence_class="cross_arch_donor",processor_profile="EMS3110",sh705x_compatible=False,
             is_target_proof=False,quarantined_m4r=False,architecture_transfer_allowed=False,
             semantic_hypotheses_usable=True,semantic_equivalence_asserted=False)
    return r
def merge_m4r_axes(kb,tables,source_id):
    idx=kb.setdefault("axis_vectors",{}); added=0
    for t in tables:
        for a in t.get("axes") or []:
            h=a.get("axis_sha256"); n=int(a.get("count") or 0)
            st=_norm_storage(a.get("storagetype") or "uint16"); vals=a.get("raw_values")
            if not h or n<1 or not isinstance(vals,list) or len(vals)!=n: continue
            key=f"{h}:{st}:{n}"
            e=idx.setdefault(key,{"key":key,"axis_sha256":h,"storagetype":st,"count":n,
                "raw_values":vals,"sources":[],"name_variants":[],"scaling_variants":[],
                "conflict":False,"consensus":False,"fi_only":False})
            names=set(e.get("name_variants") or [])
            names.update(str(x) for x in (e.get("name"),a.get("name")) if x)
            e["name_variants"]=sorted(names)
            if not e.get("name") and a.get("name"): e["name"]=a["name"]
            sources=set(e.get("sources") or []); sources.add(source_id); e["sources"]=sorted(sources)
            sigs=set(e.get("scaling_variants") or [])
            for sc in (e.get("scaling") or {},a.get("scaling") or {}):
                sig=f"{sc.get('units') or ''}|{sc.get('expression') or ''}"
                if sig!="|": sigs.add(sig)
            e["scaling_variants"]=sorted(sigs)
            e["conflict"]=bool(e.get("conflict")) or len(names)>1 or len(sigs)>1
            e.update(fi_only=False,evidence_class="cross_arch_donor",sh705x_compatible=False,
                      is_target_proof=False,architecture_transfer_allowed=False,semantic_hypotheses_usable=True)
            added+=1
    return added
def extend_m4r(kb,root):
    tables=kb.setdefault("tables",[])
    for r in tables:
        if str(r.get("source_id") or "").startswith("m4r_ems3110_"): tag_m4r(r)
    known={str(r.get("source_rom_sha256") or "").lower() for r in tables
           if str(r.get("source_id") or "").startswith("m4r_ems3110_") and r.get("source_rom_sha256")}
    seen=set(); inventory=[]; failures=[]; nt=na=0
    for family,ar,cr in M4R:
        ap=root/ar; cp=root/cr
        row={"family":family,"a2l_path":ar,"calibration_path":cr,"source_present":ap.exists() and cp.exists(),
             "processor_profile":"EMS3110","evidence_class":"cross_arch_donor","is_target_proof":False}
        if not row["source_present"]:
            row["status"]="SOURCE_MISSING"; failures.append(row); inventory.append(row); continue
        row["a2l_sha256"]=sha(ap.read_bytes()); raw=cp.read_bytes(); row["container_sha256"]=sha(raw)
        try: image,meta=load_ems3110_cal_bytes(raw); digest=sha(image)
        except Exception as ex:
            row.update(status="DECODE_FAILED",error=f"{type(ex).__name__}: {ex}")
            failures.append(row); inventory.append(row); continue
        row.update(decoded_sha256=digest,decoded_bytes=len(image),loader_meta=meta)
        if digest in known: row["status"]="ALREADY_IN_BASE_KB"
        elif digest in seen: row["status"]="DUPLICATE_DECODED_IMAGE"
        else:
            seen.add(digest); sid=f"m4r_ems3110_{family.lower().replace('-','')}_{digest[:10]}"
            profile={"engine_code":"M4R","engine_family":"M4R","aspiration_class":"na",
                     "cylinder_count":4,"processor_profile":"EMS3110"}
            rows,_=_ingest_paired_a2l(ap,cp,sid,loader_kind="ems3110",source_profile=profile)
            if not rows:
                row.update(status="DECODED_NO_A2L_CHARACTERISTICS",source_id=sid); failures.append(row)
            else:
                for t in rows: tag_m4r(t); t["source_variant_sha256"]=digest
                axes=merge_m4r_axes(kb,rows,sid); tables.extend(rows); nt+=len(rows); na+=axes
                row.update(status="ADDED_TO_RESEARCH_DONOR_CORPUS",source_id=sid,
                           a2l_characteristics_added=len(rows),axis_hypotheses_added=axes)
        inventory.append(row)
    return {"source_reference_count":len(inventory),"unique_additional_decoded_images":len(seen),
            "new_characteristic_records":nt,"new_axis_hypotheses":na,
            "decode_or_ingest_failures":failures,"inventory":inventory}
def run_nissan(root, out, kb, research_kb, *, ncfc_index=None):
    seen = {}
    results = []
    failures = []
    for group, label, rel in NISSAN:
        spec = str((root / rel).resolve())
        try:
            raw, member = read_container_bytes(spec)
            data = load_any_rom(Path(spec))
            digest = sha(data)
            meta = parse_nissan_metadata(data)
        except Exception as ex:
            row = {"cohort": group, "label": label, "source_path": rel, "status": "LOAD_FAILED",
                   "error": f"{type(ex).__name__}: {ex}"}
            results.append(row)
            failures.append(row)
            continue
        common = {"cohort": group, "label": label, "source_path": rel, "container_member_name": member,
                  "raw_member_sha256": sha(raw), "decoded_rom_sha256": digest, "decoded_bytes": len(data), "metadata": meta}
        if digest in seen:
            results.append({**common, "status": "DUPLICATE_DECODED_IMAGE", "alias_of": seen[digest]})
            continue
        seen[digest] = label
        dest = out / group.lower() / label.lower()
        try:
            run = auto_define_rom(
                Path(spec), out_dir=dest, stem=f"{label}_research", kb=kb, exploratory_kb=research_kb,
                repo_root=root, mode="full", flow_mode="cfg", include_scalars=True, skip_trivial=False,
                aspiration="auto", strict=True, output_type="exploratory", ncfc_index=ncfc_index,
            )
            val = json.loads(Path(run["outputs"]["validation_path"]).read_text(encoding="utf-8"))
            hp = Path(run["outputs"]["hypotheses_path"])
            hyp = json.loads(hp.read_text(encoding="utf-8"))
            if val.get("valid") is not True:
                raise RuntimeError(f"XML validation failed: {val.get('errors')}")
            c = hyp.get("candidate_corpus_matches") or {}
            sm = c.get("summary") or {}
            ncfc_block = run.get("ncfc") or {}
            ncfc_sum = ncfc_block.get("summary") or {}
            ncfc_exp = ncfc_block.get("expected_set_accounting") or {}
            hs = run.get("hypotheses_summary") or {}
            item = {
                **common,
                "status": "OK",
                "output_type": "exploratory_non_tunable",
                "tuning_allowed": False,
                "flash_eligible": False,
                "xml_path": run["outputs"]["xml_path"],
                "hypotheses_path": str(hp),
                "ncfc_matches_path": run["outputs"].get("ncfc_matches_path"),
                "validation": val.get("summary"),
                "scan_summary": run.get("scan_summary"),
                "match_summary": run.get("match_summary"),
                "candidate_count": hs.get("candidate_count"),
                "emitted_raw_candidate_count": hs.get("candidate_emitted_raw_count"),
                "exact_payload_hypotheses": sm.get("exact_payload_geometry_match_hypotheses", 0),
                "low_information_exact_payload_hypotheses": sm.get("low_information_exact_payload_hypotheses", 0),
                "shape_only_hypotheses": sm.get("shape_only_match_hypotheses", 0),
                "low_information_shape_hypotheses": sm.get("low_information_shape_hypotheses", 0),
                "axis_vector_hypotheses": sm.get("axis_vector_match_hypotheses", 0),
                "ncfc_matched_geometry_count": hs.get("ncfc_matched_geometry_count", 0),
                "ncfc_exact_payload_geometry_count": hs.get("ncfc_exact_payload_geometry_count", 0),
                "ncfc_near_pattern_geometry_count": hs.get("ncfc_near_pattern_geometry_count", 0),
                "ncfc_summary": ncfc_sum,
                "ncfc_expected_set_accounting": ncfc_exp,
                "ncfc_em43a_quarantine": ncfc_block.get("em43a_quarantine"),
                "information_ranking_is_annotation_only": sm.get("information_ranking_is_annotation_only", True),
                "candidate_exclusion_by_information_content": sm.get("candidate_exclusion_by_information_content", False),
                "donor_source_table_records_considered": c.get("source_table_record_count_considered"),
                "donor_axis_vectors_considered": c.get("source_axis_vector_count_considered"),
                "elapsed_seconds": run.get("elapsed_seconds"),
            }
            atomic_write_json(dest / f"{label}_research.run.json", run)
            results.append(item)
        except Exception as ex:
            row = {**common, "status": "RUN_FAILED", "error": f"{type(ex).__name__}: {ex}"}
            results.append(row)
            failures.append(row)
    return {
        "source_reference_count": len(NISSAN),
        "excluded_non_mr_cohort": list(EXCLUDED_NON_MR_COHORT),
        "unique_decoded_rom_count": len(seen),
        "successful_exploratory_runs": sum(r.get("status") == "OK" for r in results),
        "mr18_successful_runs": sum(r.get("status") == "OK" and r.get("cohort") == "MR18" for r in results),
        "mr20_successful_runs": sum(r.get("status") == "OK" and r.get("cohort") == "MR20" for r in results),
        "duplicate_image_alias_count": sum(r.get("status") == "DUPLICATE_DECODED_IMAGE" for r in results),
        "failures": failures,
        "results": results,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=ROOT / "out/nissan_exploratory_cohort")
    p.add_argument("--kb", type=Path, default=ROOT / "out/nissan_sh705x_kb.json.gz")
    p.add_argument("--ncfc-index", type=Path, default=DEFAULT_NCFC_INDEX_PATH)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    out = a.out_dir if a.out_dir.is_absolute() else ROOT / a.out_dir
    kp = a.kb if a.kb.is_absolute() else ROOT / a.kb
    ncp = a.ncfc_index if a.ncfc_index.is_absolute() else ROOT / a.ncfc_index
    out.mkdir(parents=True, exist_ok=True)
    if kp.is_file():
        loaded = load_nissan_kb(kp)
        base = loaded if loaded.get("version") == NISSAN_KB_VERSION else build_nissan_kb(ROOT)
    else:
        base = build_nissan_kb(ROOT)
        save_nissan_kb(base, kp)
    research = copy.deepcopy(base)
    if ncp.is_file():
        ncfc_idx = load_ncfc_unified_index(ncp)
    else:
        ncfc_idx = build_ncfc_unified_index(ROOT, kb=base)
        save_ncfc_unified_index(ncfc_idx, ncp)
    m4r = extend_m4r(research, ROOT)
    nissan = run_nissan(ROOT, out, base, research, ncfc_index=ncfc_idx)
    report = {
        "schema": "nissan-mr18-mr20-m4r-exploratory-cohort-v1",
        "output_type": "exploratory_non_tunable",
        "purpose": "Broad cross-ROM discovery only; no semantic promotion or tuning authority.",
        "tuning_allowed": False,
        "flash_eligible": False,
        "target_exemplar": "EL19A / VERSA f501.bin / FID 8CMCKRN5",
        "ncfc_deterministic_id": ncfc_idx.get("deterministic_id"),
        "em43a_quarantine": ncfc_idx.get("em43a_quarantine"),
        "excluded_non_mr_cohort": list(EXCLUDED_NON_MR_COHORT),
        "m4r_evidence_boundary": "EMS3110 A2L-linked source-local semantic hypotheses may inform investigation; no EMS3110 code/RAM/scheduler/actuator semantics transfer; never target proof.",
        "m4r": m4r,
        "nissan_sh705x": nissan,
    }
    atomic_write_json(out / "exploratory_cohort_summary.json", report)
    brief = {
        "ncfc_deterministic_id": report["ncfc_deterministic_id"],
        "excluded_non_mr_cohort": [x["label"] for x in EXCLUDED_NON_MR_COHORT],
        "m4r": {k: v for k, v in m4r.items() if k != "inventory"},
        "nissan_sh705x": {k: v for k, v in nissan.items() if k != "results"},
        "output_dir": str(out),
    }
    print(json.dumps(brief, indent=2) if a.json else
          f"Nissan blue-sky runs {nissan['successful_exploratory_runs']}/{len(NISSAN)}; M4R new images {m4r['unique_additional_decoded_images']}; failures {len(nissan['failures']) + len(m4r['decode_or_ingest_failures'])}")
    return 2 if nissan["failures"] or m4r["decode_or_ingest_failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
