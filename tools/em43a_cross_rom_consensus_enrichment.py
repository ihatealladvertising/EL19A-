#!/usr/bin/env python3
"""Source-paired Juke SH7058 corroboration and L4 consensus enrichment for EM43A."""
from __future__ import annotations
import argparse,csv,hashlib,json,sys
from collections import defaultdict,Counter
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from tools.em43a_m4r_first_definition_pass import FMT,sha,decode,donor_dims,dsign,axis_rows_for_candidate,match_candidate,write_tsv,write_jsonl_gz
from tools.romraider_ref_index import parse_a2l_bytes_relational
from tools.export_m4r_relational_a2l import extract_symbol_raw, BASE_ADDR
from tools.sh705x_rom_loader import load_s19_bytes
TARGET_SHA="a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca"
JUKE_A2L="EVIDENCE/RFCC_2XHK19BDF1.a2l"
JUKE_S19="EVIDENCE/side project/9APCTDEM06.s19"
JUKE_A2L_SHA="0ad173da11676ef6504bfde507f4c172c45ca3adda1d466a6b13dd61ee5a5d9d"
JUKE_S19_SHA="a3bac2abaffd71fee628419903e9422116047d87663f41148c928668a6613352"
JUKE_DECODED_SHA="4bcde3a7cab646917509beea312aa15eedfb23a59e1e5c43526eae9b0fa3fba0"
JUKE_SEMANTIC_TRANSFER_EXCLUSIONS={"mTRPAMB","mTINWFT","mTISCTA","mTTMHOS","mTTWN","mTISCPAMB"}

def read_tsv(p):
    with p.open(encoding="utf-8",newline="") as f: return list(csv.DictReader(f,delimiter="\t"))

def extract_juke_symbol_raw(symbol, record_layouts, image, byte_order, compu_methods):
    # Juke A2L ROM EAs are zero-based (e.g. 0x127A2), while the shared M4R
    # decoder expects the EMS3110 0xA0000000 base. Rebase only the decoder copy;
    # preserve the original A2L address/address_hex in the source record.
    decoder_symbol=dict(symbol)
    address=decoder_symbol.get("address")
    if address is None: return None
    if isinstance(address,str): address=int(address,16)
    decoder_symbol["address"]=BASE_ADDR+int(address)
    # The Juke A2L has a malformed/combined RECORD_LAYOUT parse for
    # REC_AXIS_UBYTE and REC_AXIS_UWORD. Restore the explicit datatype from
    # the AXIS_PTS layout identifier rather than leaving AXIS_PTS values null.
    layouts=dict(record_layouts)
    layout_name=decoder_symbol.get("record_layout") or ""
    if decoder_symbol.get("record_kind")=="AXIS_PTS" and layout_name not in layouts:
        if layout_name.startswith("REC_AXIS_"):
            dtype=layout_name[len("REC_AXIS_"):]
            layouts[layout_name]={"name":layout_name,"axis_x_datatype":dtype,"axis_y_datatype":None,
                "fnc_datatype":None,"fallback_reason":"datatype recovered from explicit AXIS_PTS RECORD_LAYOUT name"}
    return extract_symbol_raw(decoder_symbol,layouts,image,byte_order,compu_methods)


def normalize_juke_axis_datatype(symbol):
    if symbol.get("record_kind")=="AXIS_PTS" and not symbol.get("datatype_hint"):
        layout_name=symbol.get("record_layout") or ""
        if layout_name.startswith("REC_AXIS_"):
            symbol["datatype_hint"]=layout_name[len("REC_AXIS_"):]
    return symbol


def load_juke():
    ar=(ROOT/JUKE_A2L).read_bytes(); sr=(ROOT/JUKE_S19).read_bytes()
    if sha(ar)!=JUKE_A2L_SHA: raise RuntimeError("Juke A2L SHA mismatch")
    if sha(sr)!=JUKE_S19_SHA: raise RuntimeError("Juke S19 SHA mismatch")
    image=load_s19_bytes(sr)
    if len(image)!=0x100000 or sha(image)!=JUKE_DECODED_SHA:
        raise RuntimeError(f"Juke decoded image pin mismatch: {len(image)} {sha(image)}")
    p=parse_a2l_bytes_relational(ar,source_path=JUKE_A2L)
    symbols=[]; relational=[]
    for s0 in p["symbols"]:
        s=normalize_juke_axis_datatype(dict(s0))
        s["raw_data"]=extract_juke_symbol_raw(s,p["record_layouts"],image,p["byte_order"],p["compu_methods"])
        s["compu_method_details"]=p["compu_methods"].get(s.get("compu_method") or "")
        s["compu_table_details"]=p["compu_tabs"].get(s.get("compu_tab_ref") or "")
        s["source_key"]="JUKE-SH7058-06"; s["evidence_class"]="same_arch_sh7058_donor"
        s["sh705x_compatible"]=True; s["is_target_proof"]=False
        symbols.append(s); relational.append({"record_type":"symbol","source_key":"JUKE-SH7058-06","record":s})
    for kind,coll in [("compu_method",p["compu_methods"]),("compu_table",p["compu_tabs"]),("record_layout",p["record_layouts"]),("function",p["functions"]),("group",p["groups"])]:
        for name,definition in coll.items():
            relational.append({"record_type":kind,"source_key":"JUKE-SH7058-06","name":name,"definition":definition,"a2l_sha256":JUKE_A2L_SHA,"is_target_proof":False})
    chars=[]; axes=defaultdict(list)
    for s in symbols:
        if s.get("record_kind")=="CHARACTERISTIC":
            dims,count=donor_dims(s); s["_dims"]=dims; s["_count"]=count
            s["_storage"]=dsign(s.get("datatype_hint") or ""); chars.append(s)
        elif s.get("record_kind")=="AXIS_PTS": axes[s["name"]].append(s)
    meta={"source_key":"JUKE-SH7058-06","architecture":"SH7058RFCC","a2l_path":JUKE_A2L,"a2l_sha256":JUKE_A2L_SHA,
      "calibration_path":JUKE_S19,"calibration_container_sha256":JUKE_S19_SHA,"decoded_calibration_sha256":JUKE_DECODED_SHA,
      "decoded_calibration_bytes":len(image),"byte_order":p.get("byte_order"),"processor_identity":p.get("processor_identity"),
      "counts":{"symbols":len(symbols),"CHARACTERISTIC":sum(s.get("record_kind")=="CHARACTERISTIC" for s in symbols),
      "AXIS_PTS":sum(s.get("record_kind")=="AXIS_PTS" for s in symbols),"COMPU_METHOD":len(p["compu_methods"]),
      "COMPU_TABLE":len(p["compu_tabs"]),"RECORD_LAYOUT":len(p["record_layouts"]),"FUNCTION":len(p["functions"]),
      "GROUP":len(p["groups"]),"duplicate_address_groups":len(p.get("duplicate_addresses",{}))}}
    return meta,image,chars,axes,relational

def convsig(r):
    c=r.get("donor_conversion") or {}
    if isinstance(c,str):
        try: c=json.loads(c)
        except Exception: c={}
    if not isinstance(c,dict): c={}
    if not c: return None
    return (str(c.get("raw_to_physical_formula")),str(c.get("unit")),
      round(float(c["scale"]),15) if c.get("scale") is not None else None,
      round(float(c["offset"]),15) if c.get("offset") is not None else None)

def exact_axis_indices(r):
    try: ev=json.loads(r.get("donor_axis_evidence") or "[]")
    except Exception: return {}
    return {int(x.get("axis_index",-1)):[z for z in x.get("comparisons",[]) if z.get("match_class")=="EXACT_RAW_PAYLOAD"]
      for x in ev if any(z.get("match_class")=="EXACT_RAW_PAYLOAD" for z in x.get("comparisons",[]))}

def strong_by_address(rows, juke_exact_only=False):
    d=defaultdict(list)
    for r in rows:
        strong = r.get("strong_donor_correlation") is True or r.get("strong_donor_correlation")=="True"
        if juke_exact_only:
            strong = (r.get("data_match_class")=="EXACT_RAW_PAYLOAD"
                      and int(r.get("target_distinct_byte_values") or 0)>=4)
        if strong: d[r["target_address"]].append(r)
    return d

def build_consensus(m712,m746,juke):
    a,b,c=strong_by_address(m712),strong_by_address(m746),strong_by_address(juke,juke_exact_only=True)
    out=[]
    for addr in sorted(set(a)|set(b)|set(c),key=lambda x:int(x,16)):
        aa,bb,jj=a.get(addr,[]),b.get(addr,[]),c.get(addr,[])
        na={x["donor_symbol"] for x in aa}; nb={x["donor_symbol"] for x in bb}; shared=sorted(na&nb)
        claims=[]
        for name in shared:
            for x in [z for z in aa if z["donor_symbol"]==name]:
              for y in [z for z in bb if z["donor_symbol"]==name]:
                if x["data_match_class"]!="EXACT_RAW_PAYLOAD" or y["data_match_class"]!="EXACT_RAW_PAYLOAD": continue
                if x["donor_dimensions"]!=y["donor_dimensions"] or x["donor_storage_type"]!=y["donor_storage_type"]: continue
                if (x.get("donor_description") or "").strip()!=(y.get("donor_description") or "").strip(): continue
                sx,sy=convsig(x),convsig(y)
                if sx!=sy: continue
                # Juke is a secondary same-architecture check, not an L4 vote.
                # Only a same-symbol exact match may corroborate this particular
                # L4 identity; a different symbol at the same candidate address
                # is recorded separately and never attributed as support.
                juke_candidate_exact=[z for z in jj if z["data_match_class"]=="EXACT_RAW_PAYLOAD" and
                    z["donor_dimensions"]==x["donor_dimensions"] and z["donor_storage_type"]==x["donor_storage_type"]]
                jx=[z for z in juke_candidate_exact if z["donor_symbol"]==name]
                jconv=[z for z in jx if convsig(z)==sx]
                claims.append({"symbol":name,"description":x.get("donor_description"),"dimensions":x["donor_dimensions"],
                  "storage":x["donor_storage_type"],"m4r712_match":"EXACT_RAW_PAYLOAD","m4r746_match":"EXACT_RAW_PAYLOAD",
                  "juke_exact_symbols":sorted({z["donor_symbol"] for z in jx}),
                  "juke_candidate_exact_other_symbols":sorted({z["donor_symbol"] for z in juke_candidate_exact if z["donor_symbol"]!=name}),
                  "m4r_conversion_signature":sx,
                  "juke_conversion_agreement":bool(jconv),
                  "juke_corroboration":"SAME_SYMBOL_EXACT_PAYLOAD_AND_CONVERSION" if jconv else
                    "SAME_SYMBOL_EXACT_PAYLOAD_CONVERSION_DIFFERS" if jx else
                    "OTHER_SYMBOL_EXACT_MATCH_NOT_IDENTITY" if juke_candidate_exact else
                    "NO_STRONG_JUKE_MATCH; NOT_A_CONTRADICTION","conversion_promotion":bool(sx),
                  "axis_exact_m4r712":sorted(exact_axis_indices(x)),"axis_exact_m4r746":sorted(exact_axis_indices(y)),
                  "juke_axis_exact":sorted({i for z in jx for i in exact_axis_indices(z)}),
                  "is_target_proof":False,"sources":["M4R-712","M4R-746"]})
        status="L4_CROSS_ROM_CONSENSUS" if claims else ("L3_MULTI_SOURCE_CORRELATION" if aa and bb and jj else
          "L3_PARTIAL_MULTI_SOURCE" if (aa or bb) and jj else "DONOR_CORRELATED" if aa or bb or jj else "NO_STRONG_CORRELATION")
        out.append({"target_address":addr,"m4r712_strong_symbols":sorted(na),"m4r746_strong_symbols":sorted(nb),
          "m4r_shared_symbols":shared,"juke_strong_symbols":sorted({z["donor_symbol"] for z in jj}),
          "status":status,"l4_claims":claims,"m4r712_strong_pairs":len(aa),"m4r746_strong_pairs":len(bb),"juke_strong_pairs":len(jj)})
    return out

def promote_xml(raw_xml,consensus,out_path):
    tree=ET.parse(raw_xml); root=tree.getroot(); ix={x["target_address"]:x for x in consensus}
    promoted=[]; seen=0
    for t in root.findall(".//table"):
        addr=t.attrib.get("storageaddress")
        if not addr or not t.attrib.get("name","").startswith("RAW_"): continue
        seen+=1; row=ix.get(addr)
        if not row or row["status"]!="L4_CROSS_ROM_CONSENSUS": continue
        names={x["symbol"] for x in row["l4_claims"]}
        if len(names)!=1: continue
        claim=next(x for x in row["l4_claims"] if x["symbol"] in names)
        t.set("name",f"[P] {claim['symbol']} - {claim.get('description') or ''} ({addr})")
        t.set("category","[CROSS-ROM-CONSENSUS] / Provisional")
        if claim["conversion_promotion"]:
            sig=claim["m4r_conversion_signature"]; scale,offset=sig[2],sig[3]; unit=sig[1] or "raw"
            if scale not in (None,0):
                sn=f"EM43A_Consensus_{claim['symbol']}"; t.set("scaling",sn)
                for sc in t.findall("scaling"): t.remove(sc)
                ET.SubElement(t,"scaling",{"name":sn,"units":unit,"expression":f"(x*{scale:.15g})+({offset or 0:.15g})",
                  "to_byte":f"(x-({offset or 0:.15g}))/{scale:.15g}","format":"0.000","fineincrement":"0.1",
                  "coarseincrement":"1","storagetype":t.attrib["storagetype"],"endian":"big"})
        d=t.find("description")
        note=" L4 consensus: exact target payload in independent source-paired M4R-712 and M4R-746; shared M4R symbol/description/geometry/storage and matching conversion signatures. Juke SH7058 was checked as a secondary source; its non-match is not a contradiction. Donor evidence is not target-code proof."
        if d is not None: d.text=(d.text or "")+note
        promoted.append({"address":addr,"symbol":claim["symbol"],"conversion_promoted":claim["conversion_promotion"],
          "m4r_axis_exact_indices_712":claim["axis_exact_m4r712"],"m4r_axis_exact_indices_746":claim["axis_exact_m4r746"],
          "juke_axis_exact_indices":claim["juke_axis_exact"]})
    ET.indent(root,space="  "); tree.write(out_path,encoding="utf-8",xml_declaration=True); ET.parse(out_path)
    return promoted,seen



JUKE_COMMON_CLAIM_FAMILIES = {
    frozenset({"mTAPTR1", "mTAPTR1_S"}): {
        "display_name": "APOST/APOTR1 conversion map",
        "description": "APOST/APOTR1 conversion map; primary/secondary calculation variant unresolved",
        "axis_labels": {0: "APOST/APOTR1 angle axis", 1: "Vehicle speed axis"},
    },
    frozenset({"mTBASP1_S", "mTBASPDL1", "mTSNWP1_S", "mTSNWPDL1"}): {
        "display_name": "Pedal characteristic table 1",
        "description": "Pedal characteristic table 1; base/snow mode and primary/secondary calculation variant unresolved",
        "axis_labels": {0: "Pedal position axis"},
    },
    frozenset({"mTEBRTH_S", "mTENBRTH"}): {
        "display_name": "Engine-brake-region accelerator-ratio threshold",
        "description": "Engine-brake-region accelerator-ratio threshold; primary/secondary calculation variant unresolved",
        "axis_labels": {0: "Vehicle speed axis"},
    },
    frozenset({"mTFDMAX_S", "mTTFDMAX"}): {
        "display_name": "Maximum driving-force table",
        "description": "Maximum driving-force table; primary/secondary calculation variant unresolved",
        "axis_labels": {0: "Vehicle speed axis"},
    },
    frozenset({"mTFDMIN_S", "mTTFDMIN"}): {
        "display_name": "Minimum driving-force table",
        "description": "Minimum driving-force table; primary/secondary calculation variant unresolved",
        "axis_labels": {0: "Vehicle speed axis"},
    },
    frozenset({"mTTRQRTO", "mTTRQRT_S"}): {
        "display_name": "Torque-converter torque-ratio table",
        "description": "Torque-converter torque-ratio table; primary/secondary calculation variant unresolved",
        "axis_labels": {},
    },
}
M4R_COMMON_DELAY_SYMBOLS = {
    "Ctp_agb_csm_drag_red_dly_cor",
    "Ctp_egb_dri_drag_red_dly_temp",
    "Ctp_egb_dri_neut_dly_temp",
}
JUKE_PARTIAL_CANDIDATE_ADDRESSES = {
    "0x0D19E", "0x0FE32", "0x10108", "0x108BE", "0x10AA6", "0x10AC6",
    "0x11DC4", "0x12644", "0x12704", "0x12754", "0x1290E", "0x1298E", "0x10CA6",
}
M4R_COMMON_DELAY_ADDRESSES = {"0x0FDB2", "0x10780"}


def _axis_conversion_signature(conversion):
    if not isinstance(conversion, dict):
        return None
    return (str(conversion.get("raw_to_physical_formula")), str(conversion.get("unit")),
            round(float(conversion["scale"]), 15) if conversion.get("scale") is not None else None,
            round(float(conversion.get("offset") or 0.0), 15))


def _common_juke_axis(rows, axis_index, neutral_name):
    """Keep an axis only if every competing declaration links identical target bytes and conversion."""
    matches = []
    for row in rows:
        ev = row.get("donor_axis_evidence") or []
        if isinstance(ev, str):
            ev = json.loads(ev)
        axis_rows = [x for x in ev if int(x.get("axis_index", -1)) == axis_index]
        exact = [c for x in axis_rows for c in x.get("comparisons", [])
                 if c.get("match_class") == "EXACT_RAW_PAYLOAD"]
        if len(exact) != 1:
            return None
        matches.append(exact[0])
    addresses = {x.get("target_axis_address") for x in matches}
    conversions = {_axis_conversion_signature(x.get("donor_axis_conversion")) for x in matches}
    if len(addresses) != 1 or None in addresses or len(conversions) != 1 or None in conversions:
        return None
    first = matches[0]
    conv = first.get("donor_axis_conversion") or {}
    return {
        "axis_index": axis_index, "target_axis_address": first["target_axis_address"],
        "donor_axis_name": neutral_name, "donor_axis_desc": conv.get("unit") or "raw",
        "donor_axis_conversion": conv,
        "donor_axis_alternatives": sorted({x.get("donor_axis_name") or "" for x in matches}),
        "is_target_proof": False,
    }


def select_juke_l3_candidates(juke_rows, consensus):
    """Select exact-payload Juke L3 objects, including common claims across known duplicate-symbol families."""
    groups=defaultdict(list)
    for row in juke_rows:
        if row.get("data_match_class")=="EXACT_RAW_PAYLOAD" and int(row.get("target_distinct_byte_values") or 0)>=4:
            groups[row["target_address"]].append(row)
    consensus_ix={x["target_address"]:x for x in consensus}
    selected=[]; skipped=[]
    for address, rows in sorted(groups.items(),key=lambda x:int(x[0],16)):
        names={x["donor_symbol"] for x in rows}
        if names & JUKE_SEMANTIC_TRANSFER_EXCLUSIONS:
            skipped.append({"address":address,"reason":"USER_DIRECTED_SEMANTIC_TRANSFER_EXCLUSION","symbols":sorted(names)})
            continue
        conversions={convsig(x) for x in rows}
        def norm_dims(value):
            if isinstance(value,str): value=json.loads(value)
            return tuple(value or [])
        dims={norm_dims(x.get("donor_dimensions")) for x in rows}
        storage={x.get("donor_storage_type") for x in rows}
        if len(conversions)!=1 or len(dims)!=1 or len(storage)!=1:
            skipped.append({"address":address,"reason":"JUKE_COMMON_CLAIM_STRUCTURE_OR_CONVERSION_CONFLICT","symbols":sorted(names)})
            continue
        dimension=list(next(iter(dims)))
        if len(names)==1:
            descriptions={x.get("donor_description") or "" for x in rows}
            if len(descriptions)!=1:
                skipped.append({"address":address,"reason":"JUKE_DUPLICATE_DECLARATION_CONFLICT","symbols":sorted(names)})
                continue
            display_name=next(iter(names))
            description=next(iter(descriptions))
            axis_labels={}
            claim_kind="UNIQUE_SYMBOL"
        else:
            family=JUKE_COMMON_CLAIM_FAMILIES.get(frozenset(names))
            if family is None:
                skipped.append({"address":address,"reason":"MULTIPLE_JUKE_SYMBOL_HYPOTHESES_UNRESOLVED","symbols":sorted(names)})
                continue
            display_name=family["display_name"]
            description=family["description"]
            axis_labels=family["axis_labels"]
            claim_kind="COMMON_FAMILY_CLAIM"
        required={0,1} if len(dimension)>1 and dimension[1]>1 else set()
        axis_info=[]
        max_axes=2 if required else (1 if dimension else 0)
        for idx in range(max_axes):
            axis=_common_juke_axis(rows,idx,axis_labels.get(idx) or ("X axis" if idx==0 else "Y axis"))
            if axis is not None:
                axis_info.append(axis)
        if required and {x["axis_index"] for x in axis_info} != required:
            skipped.append({"address":address,"reason":"EXACT_TARGET_AXIS_LINKS_INCOMPLETE_OR_CONFLICTING",
                            "symbols":sorted(names),"required_axis_indexes":sorted(required),
                            "verified_axis_indexes":[x["axis_index"] for x in axis_info]})
            continue
        conv=next(iter(conversions))
        m4r=consensus_ix.get(address,{})
        selected.append({
            "address":address,"symbol":display_name,"display_name":display_name,"description":description,
            "donor_symbols":sorted(names),"claim_kind":claim_kind,"dimensions":dimension,
            "storage":next(iter(storage)),"conversion_signature":conv,"conversion_promoted":conv is not None,
            "axis_info":axis_info,"axis_basis":"EXACT_TARGET_AXIS_LINK" if axis_info else "NO_EXACT_AXIS_LINK_RAW_INDEX",
            "target_payload_sha256":rows[0].get("target_payload_sha256"),
            "donor_payload_sha256":rows[0].get("donor_raw_payload_sha256"),
            "m4r712_alternatives":m4r.get("m4r712_strong_symbols",[]),
            "m4r746_alternatives":m4r.get("m4r746_strong_symbols",[]),
            "is_target_proof":False,
            "evidence_tier":"L3_JUKE_COMMON_CLAIM" if claim_kind=="COMMON_FAMILY_CLAIM" else "L3_JUKE_EXACT_PAYLOAD_AND_TARGET_AXES",
            "source_key":"JUKE-SH7058-06"
        })
    return selected,skipped

def scaling_element(name, conversion, storage_type):
    if not conversion or conversion.get("scale") in (None,0):
        return name,{"name":name,"units":"raw","expression":"x","to_byte":"x","format":"0",
            "fineincrement":"1","coarseincrement":"5","storagetype":storage_type,"endian":"big"}
    scale=float(conversion["scale"]); offset=float(conversion.get("offset") or 0.0)
    unit=conversion.get("unit") or "raw"
    return name,{"name":name,"units":unit,"expression":f"(x*{scale:.15g})+({offset:.15g})",
        "to_byte":f"(x-({offset:.15g}))/{scale:.15g}","format":"0.000","fineincrement":"0.1",
        "coarseincrement":"1","storagetype":storage_type,"endian":"big"}


def promote_juke_l3_objects(xml_path, selected):
    tree=ET.parse(xml_path); root=tree.getroot(); rom=root.find("rom")
    if rom is None: raise RuntimeError("RomRaider XML missing rom element")
    by_addr={t.attrib.get("storageaddress"):t for t in rom.findall("table")
             if t.attrib.get("type") in ("1D","2D","3D")}
    promoted=[]; skipped=[]
    for claim in selected:
        t=by_addr.get(claim["address"])
        if t is None or not t.attrib.get("name","").startswith("RAW_"):
            skipped.append({"address":claim["address"],"reason":"TARGET_OBJECT_NOT_IN_RAW_XML"}); continue
        t.set("name",f"[P] {claim.get('display_name', claim['symbol'])} ({claim['address']})")
        t.set("category","[SH7058-DONOR-CORRELATED] / Provisional")
        conv={}
        if claim["conversion_signature"]:
            sig=claim["conversion_signature"]
            conv={"scale":sig[2],"offset":sig[3],"unit":sig[1]}
        data_scale=f"EM43A_Juke_{claim.get('claim_kind', 'UNIQUE_SYMBOL')}_{claim.get('display_name', claim['symbol']).replace(' ', '_')}"
        data_scale, data_attrs=scaling_element(data_scale,conv,t.attrib["storagetype"])
        t.set("scaling",data_scale)
        for old in t.findall("scaling"): t.remove(old)
        ET.SubElement(t,"scaling",data_attrs)
        axis_promotions=[]
        for axis in claim["axis_info"]:
            target_addr=axis.get("target_axis_address")
            at=next((x for x in t.findall("table") if x.attrib.get("storageaddress")==target_addr),None)
            if at is None:
                skipped.append({"address":claim["address"],"reason":"EXACT_AXIS_NOT_PRESENT_IN_XML","axis_address":target_addr}); continue
            axis_name=axis.get("donor_axis_name") or f"Axis {axis['axis_index']}"
            axis_desc=axis.get("donor_axis_desc") or axis.get("donor_axis_unit") or ""
            at.set("name",f"{axis_name} - {axis_desc}".strip(" -"))
            axis_conv=axis.get("donor_axis_conversion") or {}
            axis_scale=f"EM43A_Juke_Axis_{axis_name}"
            axis_scale,axis_attrs=scaling_element(axis_scale,axis_conv,at.attrib["storagetype"])
            at.set("scaling",axis_scale)
            for old in at.findall("scaling"): at.remove(old)
            ET.SubElement(at,"scaling",axis_attrs)
            axis_promotions.append({"axis_index":axis["axis_index"],"target_axis_address":target_addr,
                "symbol":axis_name,"unit":axis_conv.get("unit"),"conversion":axis_conv})
        axis_note=("Exact candidate-linked target axis vector(s) also match the Juke A2L." if claim["axis_info"] else
          "No exact candidate-linked target axis vector was established; the 1D axis remains raw/index and no donor physical axis domain is transferred.")
        alternatives=", ".join(claim.get("donor_symbols") or [claim["symbol"]])
        note=(" L3 same-architecture donor correlation: exact full target payload matches the source-paired "
          "Juke SH7058 A2L/S19. "+axis_note+" Common claim type: "+claim.get("claim_kind","UNIQUE_SYMBOL")+
          ". Competing donor declarations retained: "+alternatives+". This is a provisional definition transfer, "
          "not target-code proof; Juke is MR16DDT and engine-family equivalence to EM43A is not asserted. "
          "No unresolved symbol suffix, base/snow mode or primary/secondary variant was selected.")
        d=t.find("description")
        if d is None: d=ET.SubElement(t,"description")
        d.text=(d.text or "")+note
        promoted.append({"address":claim["address"],"symbol":claim.get("display_name",claim["symbol"]),
            "donor_symbols":claim.get("donor_symbols",[claim["symbol"]]),"claim_kind":claim.get("claim_kind","UNIQUE_SYMBOL"),
            "description":claim["description"],"conversion_promoted":claim["conversion_promoted"],
            "flat_target_payload":False,"dimensions":claim["dimensions"],"axis_promotions":axis_promotions,
            "evidence_tier":claim.get("evidence_tier","L3_JUKE_EXACT_PAYLOAD_AND_TARGET_AXES"),"is_target_proof":False})
    ET.indent(root,space="  "); tree.write(xml_path,encoding="utf-8",xml_declaration=True); ET.parse(xml_path)
    return promoted,skipped

def add_consensus_flat_objects(xml_path, consensus, cat, evidence_path, rom):
    """Add uniquely identified L4 flat objects omitted by the raw-only baseline."""
    tree=ET.parse(xml_path); root=tree.getroot(); r=root.find("rom")
    if r is None: raise RuntimeError("RomRaider XML missing rom element")
    rid=r.find("romid")
    if rid is not None and rid.find("xmlid") is not None: rid.find("xmlid").text="EM43A_SH7058_CROSS_ROM_CONSENSUS_V1"
    evidence={}
    import gzip
    with gzip.open(evidence_path,"rt",encoding="utf-8") as f:
        for line in f:
            x=json.loads(line); evidence[x["candidate"]["base_hex"]]=x
    candidates={x["base_hex"]:x for x in cat.get("candidates",[])}
    occupied=[]
    for t in r.findall("table"):
        if t.attrib.get("type") not in ("1D","2D","3D"): continue
        addr=t.attrib.get("storageaddress")
        if not addr: continue
        typ=t.attrib.get("storagetype","uint8"); width=FMT[typ][1]
        n=int(t.attrib.get("sizex","1"))*int(t.attrib.get("sizey","1"))
        occupied.append((int(addr,16),int(addr,16)+n*width))
    added=[]; skipped=[]
    for row in consensus:
        if row["status"]!="L4_CROSS_ROM_CONSENSUS": continue
        addr=row["target_address"]
        claims=row.get("l4_claims") or []
        names=sorted({x["symbol"] for x in claims})
        common_delay=(set(names)==M4R_COMMON_DELAY_SYMBOLS and
            len({tuple(x.get("m4r_conversion_signature") or []) for x in claims})==1 and
            bool(claims) and claims[0].get("m4r_conversion_signature")==["(raw*1-0)/100","s",0.01,-0.0])
        if len(names)!=1 and not common_delay:
            skipped.append({"address":addr,"reason":"MULTIPLE_SHARED_SYMBOL_HYPOTHESES","symbols":names}); continue
        if any(x[0]==int(addr,16) for x in occupied):
            skipped.append({"address":addr,"reason":"ALREADY_PRESENT_IN_XML"}); continue
        c=candidates.get(addr); ev=evidence.get(addr)
        if not c or not ev:
            skipped.append({"address":addr,"reason":"CANDIDATE_EVIDENCE_NOT_FOUND"}); continue
        geos=c.get("geometry_variants") or []
        if len(geos)!=1:
            skipped.append({"address":addr,"reason":"GEOMETRY_NOT_UNIQUE"}); continue
        g=geos[0]; base=int(addr,16); dim1=int(g["dim1"]); dim2=int(g["dim2"])
        dtype=g["element_type"]; width=FMT[dtype][1]; end=base+dim1*dim2*width
        if end>len(rom) or sha(rom[base:end])!=g.get("payload_sha256"):
            skipped.append({"address":addr,"reason":"TARGET_PAYLOAD_RECHECK_FAILED"}); continue
        if len(set(rom[base:end]))!=1:
            skipped.append({"address":addr,"reason":"NOT_UNIFORM_PAYLOAD_FOR_FLAT_INCLUSION"}); continue
        if any(not (end<=s or base>=e) for s,e in occupied):
            skipped.append({"address":addr,"reason":"DATA_EXTENT_OVERLAPS_EXISTING_XML_OBJECT"}); continue
        a1=[x for x in (ev.get("verified_axis1") or []) if x.get("status")=="OK"]
        a2=[x for x in (ev.get("verified_axis2") or []) if x.get("status")=="OK"]
        if dim2>1 and (len(a1)!=1 or len(a2)!=1):
            skipped.append({"address":addr,"reason":"MULTIDIMENSIONAL_AXES_NOT_UNIQUE"}); continue
        if dim2==1 and len(a1)>1:
            skipped.append({"address":addr,"reason":"AXIS1_VARIANTS_NOT_UNIQUE"}); continue
        if a1 and int(a1[0]["count"])!=dim1:
            skipped.append({"address":addr,"reason":"AXIS1_COUNT_MISMATCH"}); continue
        if a2 and int(a2[0]["count"])!=dim2:
            skipped.append({"address":addr,"reason":"AXIS2_COUNT_MISMATCH"}); continue
        claim=next(x for x in claims if x["symbol"]==names[0]) if len(names)==1 else None
        if common_delay:
            sig=claims[0]["m4r_conversion_signature"]
            claim={"symbol":"Gearbox transition delay","description":"Gearbox transition/drag-reduction delay; transition subtype unresolved",
                   "conversion_promotion":True,"m4r_conversion_signature":sig}
            object_name=f"[P] {claim['symbol']} — transition subtype unresolved ({addr})"
            category="[CROSS-ROM-CONSENSUS] / Provisional — subtype unresolved"
        else:
            object_name=f"[P] {claim['symbol']} - {claim.get('description') or ''} ({addr})"
            category="[CROSS-ROM-CONSENSUS] / Flat Initial Calibration"
        sn=f"EM43A_Consensus_{claim['symbol'].replace(' ','_')}" if claim.get("conversion_promotion") else "EM43A_Raw_Identity"
        t=ET.SubElement(r,"table",{"name":object_name,
          "category":category,"type":"3D" if dim2>1 else "1D",
          "scaling":sn,"storageaddress":addr,"storagetype":dtype,"endian":"big","sizex":str(dim1),
          **({"sizey":str(dim2)} if dim2>1 else {})})
        if claim.get("conversion_promotion"):
            sig=claim["m4r_conversion_signature"]; scale,offset=sig[2],sig[3]; unit=sig[1] or "raw"
            if scale in (None,0): raise RuntimeError("L4 conversion has invalid scale")
            expr=f"(x*{scale:.15g})+({offset or 0:.15g})"
            inv=f"(x-({offset or 0:.15g}))/{scale:.15g}"
            ET.SubElement(t,"scaling",{"name":sn,"units":unit,"expression":expr,"to_byte":inv,
              "format":"0.000","fineincrement":"0.1","coarseincrement":"1","storagetype":dtype,"endian":"big"})
        else:
            ET.SubElement(t,"scaling",{"name":sn,"units":"raw","expression":"x","to_byte":"x",
              "format":"0","fineincrement":"1","coarseincrement":"5","storagetype":dtype,"endian":"big"})
        for ax,axis_type in [(a1[0] if a1 else None,"X Axis"),(a2[0] if a2 else None,"Y Axis")]:
            if ax is None: continue
            at=ET.SubElement(t,"table",{"name":f"Axis {axis_type[0]} (raw)","type":axis_type,
              "scaling":"EM43A_Raw_Identity","storageaddress":ax["address_hex"],"storagetype":ax["dtype"],
              "endian":"big",("sizex" if axis_type=="X Axis" else "sizey"):str(ax["count"])})
            ET.SubElement(at,"scaling",{"name":"EM43A_Raw_Identity","units":"raw","expression":"x","to_byte":"x",
              "format":"0","fineincrement":"1","coarseincrement":"5","storagetype":ax["dtype"],"endian":"big"})
        if common_delay:
            note=("Target payload is flat (one distinct byte value). Both independent source-paired M4R "
              "A2L/calibration pairs provide exact target-payload matches and agree on the /100 seconds "
              "conversion across the retained alternatives: "+", ".join(names)+". Only the common time "
              "conversion is promoted; drag-reduction versus Drive-to-neutral transition subtype remains "
              "unresolved. Target axes, if present, remain raw. Donor evidence is not target-code proof.")
        else:
            note=("Target payload is currently flat (one distinct byte value). Included because two independent "
              "source-paired M4R A2L/calibration pairs converge on the same symbol, description, geometry, storage "
              "and conversion. Flatness does not prove non-tunability or runtime activity. Juke SH7058 had no "
              "strong candidate match. Donor semantics are not target-code proof.")
        ET.SubElement(t,"description").text=note
        occupied.append((base,end))
        added.append({"address":addr,"symbol":claim["symbol"],"description":claim.get("description"),
          "donor_symbols":names,"claim_kind":"COMMON_CONVERSION_CLAIM" if common_delay else "L4_UNIQUE_SYMBOL",
          "conversion_promoted":bool(claim.get("conversion_promotion")),"flat_target_payload":True,
          "dimensions":[dim1,dim2],"storage":dtype,"axis1":a1[0]["address_hex"] if a1 else None,
          "axis2":a2[0]["address_hex"] if a2 else None,"is_target_proof":False})
    ET.indent(root,space="  "); tree.write(xml_path,encoding="utf-8",xml_declaration=True); ET.parse(xml_path)
    return added,skipped

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--rom",type=Path,required=True); p.add_argument("--catalogue",type=Path,required=True)
    p.add_argument("--m4r-dir",type=Path,required=True); p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args(); out=a.out_dir; out.mkdir(parents=True,exist_ok=True)
    rom=a.rom.read_bytes()
    if len(rom)!=0x100000 or sha(rom)!=TARGET_SHA: raise RuntimeError("EM43A ROM pin mismatch")
    cat=json.loads(a.catalogue.read_text(encoding="utf-8"))
    if cat.get("target_identity",{}).get("decoded_rom_sha256")!=TARGET_SHA: raise RuntimeError("Catalogue pin mismatch")
    meta,jrom,chars,axis_index,rel=load_juke(); jrows=[]
    for c in cat.get("candidates",[]):
        gs=c.get("geometry_variants") or []
        if len(gs)!=1: continue
        g=gs[0]; base=int(c["base"]); n=int(g["dim1"])*int(g["dim2"]); end=base+n*int(g["element_width_bytes"])
        if not g.get("in_bounds") or base<0 or end>len(rom): continue
        raw=rom[base:end]
        if len(raw)!=int(g["byte_length"]) or sha(raw)!=g.get("payload_sha256"): continue
        vals=decode(raw,g["element_type"]); ta=axis_rows_for_candidate(c,rom)
        matched=match_candidate(c,g,raw,vals,ta,chars,axis_index,"JUKE-SH7058-06")
        for mr in matched:
            mr["target_distinct_byte_values"]=int(g.get("distinct_byte_values") or len(set(raw)))
            ev=mr.get("donor_axis_evidence") or []
            if isinstance(ev,str): ev=json.loads(ev)
            for axis_ev in ev:
                for comparison in axis_ev.get("comparisons",[]):
                    ref=axis_ev.get("axis_pts_ref")
                    matches=[ax for ax in axis_index.get(ref,[]) if ax.get("address_hex")==comparison.get("donor_axis_address")]
                    if len(matches)==1:
                        comparison["donor_axis_conversion"]=(matches[0].get("raw_data") or {}).get("conversion")
                        comparison["donor_axis_desc"]=matches[0].get("desc") or matches[0].get("unit")
            mr["donor_axis_evidence"]=ev
        jrows.extend(matched)
    for r in jrows:
        r["evidence_class"]="same_arch_sh7058_donor"; r["sh705x_compatible"]=True
        r["is_target_proof"]=False; r["semantic_equivalence_asserted"]=False
    m712=read_tsv(a.m4r_dir/"EM43A_M4R712_MATCHES.tsv"); m746=read_tsv(a.m4r_dir/"EM43A_M4R746_MATCHES.tsv")
    consensus=build_consensus(m712,m746,jrows)
    rawxml=a.m4r_dir/"EM43A_RAW_PROVISIONAL_M4R_FIRST_V1.xml"
    enriched=out/"EM43A_CROSS_ROM_CONSENSUS_V1.xml"
    l4_existing_promoted,seen=promote_xml(rawxml,consensus,enriched)
    juke_selected,juke_selection_skipped=select_juke_l3_candidates(jrows,consensus)
    juke_l3_promoted,juke_xml_skipped=promote_juke_l3_objects(enriched,juke_selected)
    flat_added,flat_skipped=add_consensus_flat_objects(enriched,consensus,cat,a.m4r_dir/"EM43A_CANDIDATE_EVIDENCE.jsonl.gz",rom)
    partial_selected={x["address"] for x in juke_selected if x.get("claim_kind")=="COMMON_FAMILY_CLAIM"}
    if partial_selected != JUKE_PARTIAL_CANDIDATE_ADDRESSES:
        raise RuntimeError("Juke common-claim promotion set mismatch: expected "+
                           repr(sorted(JUKE_PARTIAL_CANDIDATE_ADDRESSES))+" observed "+repr(sorted(partial_selected)))
    common_delay_added={x["address"] for x in flat_added if x.get("claim_kind")=="COMMON_CONVERSION_CLAIM"}
    if common_delay_added != M4R_COMMON_DELAY_ADDRESSES:
        raise RuntimeError("M4R common-delay promotion set mismatch: expected "+
                           repr(sorted(M4R_COMMON_DELAY_ADDRESSES))+" observed "+repr(sorted(common_delay_added)))
    excluded_symbols={s for x in juke_selection_skipped for s in x.get("symbols",[]) if s in JUKE_SEMANTIC_TRANSFER_EXCLUSIONS}
    if excluded_symbols != JUKE_SEMANTIC_TRANSFER_EXCLUSIONS:
        raise RuntimeError("Juke semantic-transfer exclusions changed: "+repr(sorted(excluded_symbols)))
    l4_promoted=l4_existing_promoted+flat_added
    all_promoted=l4_promoted+juke_l3_promoted
    check=ET.parse(enriched).getroot()
    data_tables=[x for x in check.findall("./rom/table") if x.attrib.get("type") in ("1D","2D","3D")]
    data_addrs=[x.attrib.get("storageaddress") for x in data_tables]
    if len(data_addrs)!=len(set(data_addrs)): raise RuntimeError("Enriched XML has duplicate data storage addresses")
    for x in data_tables:
        typ=x.attrib["storagetype"]; n=int(x.attrib.get("sizex","1"))*int(x.attrib.get("sizey","1"))
        ea=int(x.attrib["storageaddress"],16)
        if ea<0 or ea+n*FMT[typ][1]>len(rom): raise RuntimeError("Enriched XML data extent outside target ROM")
    write_tsv(out/"EM43A_JUKE_SH7058_MATCHES.tsv",jrows,[
      "target_address","target_dimensions","target_storage","target_payload_sha256","target_distinct_byte_values","donor_symbol","donor_description",
      "donor_address","donor_dimensions","donor_storage_type","donor_record_layout","donor_compu_method",
      "donor_compu_method_details","donor_compu_table_details","donor_conversion","donor_unit","donor_raw_values",
      "donor_physical_values","donor_raw_payload_sha256","data_match_class","axis_strong_match","donor_axis_evidence",
      "strong_donor_correlation","evidence_class","sh705x_compatible","is_target_proof","semantic_equivalence_asserted"])
    write_tsv(out/"EM43A_CROSS_ROM_CONSENSUS.tsv",consensus,[
      "target_address","m4r712_strong_symbols","m4r746_strong_symbols","m4r_shared_symbols","juke_strong_symbols",
      "status","l4_claims","m4r712_strong_pairs","m4r746_strong_pairs","juke_strong_pairs"])
    write_jsonl_gz(out/"EM43A_JUKE_DONOR_RELATIONAL.jsonl.gz",rel)
    status=Counter(x["status"] for x in consensus)
    juke_exact=[x for x in jrows if x.get("data_match_class")=="EXACT_RAW_PAYLOAD" and int(x.get("target_distinct_byte_values") or 0)>=4]
    juke_exact_candidates={x["target_address"] for x in juke_exact}
    juke_exact_axis_candidates=set()
    juke_both_axis_candidates=set()
    for row in juke_exact:
        ev=row.get("donor_axis_evidence") or []
        if isinstance(ev,str): ev=json.loads(ev)
        exact_indexes={int(ax.get("axis_index",-1)) for ax in ev if any(c.get("match_class")=="EXACT_RAW_PAYLOAD" for c in ax.get("comparisons",[]))}
        if exact_indexes: juke_exact_axis_candidates.add(row["target_address"])
        dims=row.get("target_dimensions")
        if isinstance(dims,str): dims=json.loads(dims)
        if len(dims)>1 and dims[1]>1 and {0,1}.issubset(exact_indexes): juke_both_axis_candidates.add(row["target_address"])
    report=["# EM43A cross-ROM consensus enrichment","",
      "M4R-712 and M4R-746 were independently evaluated first. The source-paired Juke SH7058 A2L/S19 image is a secondary same-architecture corroborator.","",
      f"- Target SHA-256: {TARGET_SHA}.",
      f"- Juke A2L SHA-256: {JUKE_A2L_SHA}; S19 SHA-256: {JUKE_S19_SHA}; decoded SHA-256: {JUKE_DECODED_SHA}.",
      f"- Juke declarations: {json.dumps(meta['counts'],sort_keys=True)}.",
      f"- Juke compatible pairs: {len(jrows)}; high-diversity exact payload pairs: {len(juke_exact)} across {len(juke_exact_candidates)} candidates; exact candidate-linked axis matches: {len(juke_exact_axis_candidates)} candidates; 2D bases with both exact axes: {len(juke_both_axis_candidates)}.",
      f"- Consensus statuses: {json.dumps(dict(status),sort_keys=True)}.",
      f"- Juke L3 provisional promotions: {len(juke_l3_promoted)} (including {len(partial_selected)} common-claim promotions); Juke exact-match candidates held/excluded: {len(juke_selection_skipped)+len(juke_xml_skipped)}.",
      f"- Juke common-claim addresses: {json.dumps(sorted(partial_selected),sort_keys=True)}; six explicit semantic-transfer exclusions remain held.",
      f"- M4R common-delay conversions promoted: {json.dumps(sorted(common_delay_added),sort_keys=True)}; /100 seconds only, transition subtype unresolved.",
      f"- M4R L4 promotions: {len(l4_promoted)}; newly included flat L4 objects: {len(flat_added)}; ambiguous/unsafe L4 placements retained outside XML: {len(flat_skipped)}; raw XML entries reviewed: {seen}.",
      f"- Final XML data objects: {len(data_tables)}; Juke L3 renamed existing objects; M4R L4 flat objects were newly added.","",
      "## L4 gate","",
      "Exact target payload in both independent source-paired M4R images; shared M4R symbol and description; compatible dimensions/storage; and identical M4R conversion signatures. These two independent source-paired ROM/A2L identities are sufficient for L4. Conversion is promoted only when both M4R sources declare the same formula and unit. Shape-only matches are never promoted.","",
      "## L3 Juke gate","",
      "A Juke L3 provisional promotion requires a high-diversity exact full-payload match to the source-paired Juke SH7058 A2L/S19 image and a unique symbol/description/conversion hypothesis. For 2D maps, all candidate-linked target axes must match exactly. For 1D vectors, the object may be included with a raw/index axis when no exact target axis link exists; no donor physical axis domain is transferred in that case. The following user-directed semantic transfer exclusions remain held: mTRPAMB, mTINWFT, mTISCTA, mTTMHOS, mTTWN and mTISCPAMB. Juke is MR16DDT; no engine-family equivalence to EM43A is asserted.","",
      "## Provenance boundary","",
      "Donor-derived facts remain is_target_proof=false. Runtime query/branch/consumer/endpoint proof is reported separately and is not inferred.","",
      "## Juke L3 promotions",""]
    for x in juke_l3_promoted: report.append(f"- {x['address']}: {x['symbol']} — {x['description']}; conversion={x['conversion_promoted']}; axes={x['axis_promotions']}.")
    report.extend(["","## M4R L4 flat additions",""])
    for x in flat_added: report.append(f"- {x['address']}: {x['symbol']}; conversion={x['conversion_promoted']}; dimensions={x['dimensions']}; axes={x['axis1']}/{x['axis2']}.")
    (out/"EM43A_CROSS_ROM_CONSENSUS.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    write_tsv(out/"EM43A_JUKE_L3_PROMOTIONS.tsv",juke_l3_promoted,[
      "address","symbol","donor_symbols","claim_kind","description","conversion_promoted","dimensions","axis_promotions","evidence_tier","is_target_proof"])
    manifest={"schema":"em43a-cross-rom-consensus-v1","target_sha256":TARGET_SHA,
      "donors":[{"key":"M4R-712","role":"first_line_cross_arch_source_paired"},{"key":"M4R-746","role":"first_line_cross_arch_source_paired"},
       {"key":"JUKE-SH7058-06","role":"secondary_same_arch_source_paired","a2l_sha256":JUKE_A2L_SHA,
        "s19_sha256":JUKE_S19_SHA,"decoded_sha256":JUKE_DECODED_SHA,"counts":meta["counts"]}],
      "coverage":{"juke_match_pairs":len(jrows),"juke_exact_payload_pairs_high_diversity":len(juke_exact),
        "juke_exact_payload_candidates_high_diversity":len(juke_exact_candidates),
        "juke_exact_payload_candidates_with_exact_axis_link":len(juke_exact_axis_candidates),
        "juke_2d_candidates_with_both_exact_axes":len(juke_both_axis_candidates),
        "juke_l3_candidates_selected":len(juke_selected),"juke_l3_xml_promotions":len(juke_l3_promoted),
        "juke_l3_candidates_skipped":len(juke_selection_skipped)+len(juke_xml_skipped),
        "consensus_status_counts":dict(status),"l4_unique_promotions":len(l4_promoted),
        "flat_l4_objects_added":len(flat_added),"l4_objects_skipped_from_xml":len(flat_skipped),
        "xml_data_objects":len(data_tables),"xml_raw_objects_reviewed":seen},
      "policy":"CONTROL/CROSS_ROM_CALIBRATION_CONSENSUS_POLICY.md",
      "provenance":{"donor_semantics_are_target_proof":False,"runtime_proof_asserted":False,
        "shape_only_promotion":False,"m4r_sources_kept_separate":True},
      "promoted":all_promoted,"juke_l3_selection_skipped":juke_selection_skipped,
      "juke_l3_xml_skipped":juke_xml_skipped,"flat_objects_skipped":flat_skipped,"outputs":{}}
    for f in sorted(out.iterdir()):
        if f.is_file() and f.name!="manifest.json": manifest["outputs"][f.name]={"bytes":f.stat().st_size,"sha256":sha(f.read_bytes())}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"coverage":manifest["coverage"],"promoted":all_promoted,"out_dir":str(out)},indent=2,sort_keys=True))
if __name__=="__main__": main()
