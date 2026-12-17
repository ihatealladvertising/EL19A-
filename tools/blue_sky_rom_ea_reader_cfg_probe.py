#!/usr/bin/env python3
"""Replay EM43A direct-reader CFG observations retained in the ROM-EA candidate domain."""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from lib.romtool.processors.sh705x import build_bounded_cfg

def _sha(b: bytes) -> str: return hashlib.sha256(b).hexdigest()
def _num(v: Any) -> int | None:
    if isinstance(v,bool): return None
    if isinstance(v,int): return v
    if isinstance(v,str):
        try: return int(v,16) if v.lower().startswith("0x") else int(v)
        except ValueError: return None
    return None

def build_report(rom: bytes, evidence: dict, max_blocks: int=96, max_instructions_per_block: int=64) -> dict:
    target_sha=_sha(rom)
    target=evidence.get("target") or {}
    if str(target.get("decoded_rom_sha256") or "").lower()!=target_sha:
        raise ValueError("reader evidence target SHA does not match decoded ROM")
    candidate=evidence.get("reader_candidate") or {}
    if candidate.get("address_space")!="rom_ea_candidate":
        raise ValueError("this follow-up only accepts an explicitly unjoined ROM-EA candidate")
    base=_num(candidate.get("object_base"))
    offsets=sorted({_num(x) for x in candidate.get("observed_offsets") or [] if _num(x) is not None})
    width=_num(candidate.get("element_width_bytes"))
    if base is None or width not in (1,2,4) or not offsets:
        raise ValueError("reader candidate lacks a valid base, width, or observed offsets")
    read_eas=sorted(base+x for x in offsets)
    reader_sites={_num(x) for x in candidate.get("reader_sites") or [] if _num(x) is not None}
    function_rows=[]
    for entry in sorted({_num(x) for x in (candidate.get("function_entries") or []) if _num(x) is not None}):
        cfg=build_bounded_cfg(rom,entry,max_blocks=max_blocks,max_instructions_per_block=max_instructions_per_block,default_evidence_ref=f"ev:rom-ea-direct-reader:{entry:05X}",continue_after_unknown_callee=False)
        events=list(cfg.get("memory_access_events") or [])
        matched=[]
        for event in events:
            pc=_num(event.get("instruction_pc"))
            if pc is None: pc=_num(event.get("pc"))
            ea=_num(event.get("effective_data_ea"))
            if ea is None: ea=_num(event.get("effective_ea"))
            if pc in reader_sites or ea in read_eas:
                matched.append(event)
        function_rows.append({
            "function_entry_pc":entry,"function_entry_hex":f"0x{entry:05X}",
            "block_count":len(cfg.get("blocks") or []),"edge_count":len(cfg.get("edges") or []),
            "memory_access_event_count":len(events),"matched_reader_event_count":len(matched),
            "matched_reader_events":matched,
            "blocks":cfg.get("blocks") or [],"edges":cfg.get("edges") or [],
            "call_site_states":cfg.get("call_site_states") or [],
            "pool_events":cfg.get("pool_events") or [],"transforms":cfg.get("transforms") or [],
            "boundaries":cfg.get("boundaries") or [],
            "unknown_transitions":cfg.get("unknown_transitions") or [],
            "unsupported_transitions":cfg.get("unsupported_transitions") or [],
        })
    return {
        "schema":"sh705x-em43a-rom-ea-direct-reader-cfg-followup-v1",
        "target_rom_sha256":target_sha,
        "source_scanner_artifact":evidence.get("source_artifact") or {},
        "candidate_identity":{
            "candidate_id":candidate.get("candidate_id"),"address_space":"rom_ea_candidate",
            "base":base,"base_hex":f"0x{base:06X}","element_width_bytes":width,
            "observed_offsets":offsets,"observed_effective_eas":[f"0x{x:06X}" for x in read_eas],
            "reader_sites":[f"0x{x:05X}" for x in sorted(reader_sites)],
            "extent_bytes":None,"extent_status":"NOT_PROVEN",
        },
        "input_contract":{
            "candidate_seed_source":"independently completed direct-reader inventory",
            "known_good_anchor_input":False,"uprev_crosswalk_input":False,
            "file_offset_translation_applied":False,"candidate_count_added":0,
            "xml_declarations_added":0,"rom_modified":False,
        },
        "cfg_configuration":{"max_blocks":max_blocks,"max_instructions_per_block":max_instructions_per_block,
            "initial_register_state":"unknown at each reported function entry",
            "helper_effects_injected":False,"branch_predicates_injected":False},
        "summary":{
            "function_count":len(function_rows),
            "matched_reader_events":sum(x["matched_reader_event_count"] for x in function_rows),
            "total_cfg_blocks":sum(x["block_count"] for x in function_rows),
            "candidate_count_added":0,"xml_declarations_added":0,
        },
        "functions":function_rows,
        "address_domain_boundary":{
            "reader_ea_domain":"rom_ea_candidate","anchor_domain":"file_offset",
            "numeric_equality_is_translation":False,
            "global_rom_ea_to_file_offset_mapping":"UNRESOLVED",
            "numeric_anchor_comparison_may_be_attached_only_after_cfg":True,
        },
        "interpretation_limits":{"physical_semantics":"UNRESOLVED","complete_object_extent_proven":False,
            "reader_domain_mapped_to_file_offset":False,"is_target_proof":False},
    }

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("--rom",required=True,type=Path); ap.add_argument("--reader-evidence",required=True,type=Path); ap.add_argument("--expected-sha256",required=True); ap.add_argument("--out",required=True,type=Path); ap.add_argument("--max-blocks",type=int,default=96); ap.add_argument("--max-instructions-per-block",type=int,default=64); a=ap.parse_args()
    rom=a.rom.read_bytes(); observed=_sha(rom)
    if observed.lower()!=a.expected_sha256.lower(): raise SystemExit(f"ROM SHA mismatch: {observed}")
    report=build_report(rom,json.loads(a.reader_evidence.read_text()),a.max_blocks,a.max_instructions_per_block)
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("ROM-EA reader CFG:",report["candidate_identity"]["candidate_id"],"functions=",report["summary"]["function_count"],"matched-events=",report["summary"]["matched_reader_events"],"candidate-added=0")
if __name__=="__main__": main()
