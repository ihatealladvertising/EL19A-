#!/usr/bin/env python3
"""M4R-first, source-paired evidence pass for the pinned EM43A SH7058 catalogue.

Donor A2L declarations and decoded donor values remain cross-architecture evidence.
No donor name, unit, conversion, or physical axis meaning is transferred to EM43A.
"""
from __future__ import annotations
import argparse, csv, gzip, hashlib, html, json, math, struct, subprocess, sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.romraider_ref_index import parse_a2l_bytes_relational
from tools.sh705x_rom_loader import load_ems3110_cal_bytes
from tools.export_m4r_relational_a2l import extract_symbol_raw, type_spec, normalize16, pearson

TARGET_SHA = "a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca"
ALIAS_SHA = "425dbb14fdee71a8f9aa43c5c5a4d069d72aac8f619c15d7a253c6f257cadd0d"
SOURCES = [
 {"key":"M4R-712","a2l":"EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L",
  "cal":"EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP",
  "a2l_sha":"46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c",
  "decoded_sha":"c4c8a275f49157de6878ad32dc32ea29d4e6a3f4facb6abc85074026226839f2"},
 {"key":"M4R-746","a2l":"EVIDENCE/renault new/m4r/RD9A0200_INV.A2L",
  "cal":"EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19",
  "a2l_sha":"bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d",
  "decoded_sha":"2283cc8efc3d290fdf85eca0f1b2c05ec7d5cd41cb5c4fe8bfc305f59a24fa22"}
]
FMT = {"uint8":(">B",1,False),"int8":(">b",1,True),"uint16":(">H",2,False),
       "int16":(">h",2,True),"uint32":(">I",4,False),"int32":(">i",4,True),
       "float32":(">f",4,True),"float64":(">d",8,True)}
STRONG = {"EXACT_RAW_PAYLOAD","NORMALIZED_16_BIN_EXACT","PEARSON_GE_0_990"}

def sha(b): return hashlib.sha256(b).hexdigest()
def jd(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def write_jsonl_gz(path, rows):
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="",mode="wb",fileobj=raw,compresslevel=9,mtime=0) as gz:
            for row in rows: gz.write((jd(row)+"\n").encode())
def write_tsv(path, rows, fields):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter="\t",extrasaction="ignore"); w.writeheader()
        for r in rows:
            w.writerow({k:jd(v) if isinstance(v,(dict,list,tuple)) else v for k,v in r.items()})
def decode(raw,dtype):
    spec=FMT.get((dtype or "").lower())
    if not spec: raise ValueError("unsupported storage type "+str(dtype))
    fmt,width,_=spec
    if len(raw)%width: raise ValueError("payload not divisible by element width")
    return list(struct.unpack(fmt[0]+str(len(raw)//width)+fmt[1],raw))
def dsign(dtype):
    s=type_spec(dtype)
    return (s[1],s[2]) if s else None
def tsign(dtype):
    s=FMT.get((dtype or "").lower())
    return (s[1],s[2]) if s else None
def compare(a,b,ar=None,br=None):
    if ar is not None and br is not None and sha(ar)==sha(br): return "EXACT_RAW_PAYLOAD"
    if a is not None and b is not None and len(a)==len(b):
        na,nb=normalize16(a),normalize16(b)
        if na is not None and nb is not None and na==nb: return "NORMALIZED_16_BIN_EXACT"
        r=pearson(a,b)
        if r is not None and r>=0.99: return "PEARSON_GE_0_990"
    return "GEOMETRY_STORAGE_ONLY"

def load_source(spec):
    ap=ROOT/spec["a2l"]; cp=ROOT/spec["cal"]
    a2l_raw=ap.read_bytes(); cal_raw=cp.read_bytes()
    ah=sha(a2l_raw)
    if ah!=spec["a2l_sha"]: raise RuntimeError(spec["key"]+" A2L SHA mismatch: "+ah)
    image, cal_meta=load_ems3110_cal_bytes(cal_raw); dh=sha(image)
    if dh!=spec["decoded_sha"]: raise RuntimeError(spec["key"]+" decoded calibration SHA mismatch: "+dh)
    p=parse_a2l_bytes_relational(a2l_raw,source_path=spec["a2l"])
    symbols=[]; relational=[]
    for s0 in p["symbols"]:
        s=dict(s0)
        s["raw_data"]=extract_symbol_raw(s,p["record_layouts"],image,p["byte_order"],p["compu_methods"])
        s["compu_method_details"]=p["compu_methods"].get(s.get("compu_method") or "")
        s["compu_table_details"]=p["compu_tabs"].get(s.get("compu_tab_ref") or "")
        s["source_key"]=spec["key"]; s["evidence_class"]="cross_arch_donor"
        s["sh705x_compatible"]=False; s["is_target_proof"]=False
        symbols.append(s); relational.append({"record_type":"symbol","source_key":spec["key"],"record":s})
    for kind,coll in [("compu_method",p["compu_methods"]),("compu_table",p["compu_tabs"]),
                      ("record_layout",p["record_layouts"]),("function",p["functions"]),("group",p["groups"])]:
        for name,definition in coll.items():
            relational.append({"record_type":kind,"source_key":spec["key"],"name":name,
                               "definition":definition,"a2l_sha256":ah,"is_target_proof":False})
    meta={"source_key":spec["key"],"a2l_path":spec["a2l"],"a2l_sha256":ah,
          "calibration_path":spec["cal"],"calibration_container_sha256":sha(cal_raw),
          "decoded_calibration_sha256":dh,"decoded_calibration_bytes":len(image),
          "decoded_calibration_metadata":cal_meta,"processor_identity":p.get("processor_identity"),
          "byte_order":p.get("byte_order"),
          "counts":{"symbols":len(symbols),
                    "CHARACTERISTIC":sum(s["record_kind"]=="CHARACTERISTIC" for s in symbols),
                    "AXIS_PTS":sum(s["record_kind"]=="AXIS_PTS" for s in symbols),
                    "MEASUREMENT":sum(s["record_kind"]=="MEASUREMENT" for s in symbols),
                    "COMPU_METHOD":len(p["compu_methods"]),"COMPU_TABLE":len(p["compu_tabs"]),
                    "RECORD_LAYOUT":len(p["record_layouts"]),"FUNCTION":len(p["functions"]),
                    "GROUP":len(p["groups"]),
                    "duplicate_address_groups":len(p.get("duplicate_addresses",{}))}}
    return meta,symbols,relational

def donor_dims(s):
    ax=[int(a.get("max_points") or 0) for a in (s.get("axes") or [])]
    ax=[x for x in ax if x>0]
    if (s.get("char_type") or "").upper()=="VALUE": dims=[1]
    elif ax: dims=ax
    elif s.get("number"): dims=[int(s["number"])]
    else: dims=[]
    return dims,math.prod(dims) if dims else 0

def axis_rows_for_candidate(c,rom):
    result=[]
    for key in ("axis1_variants","axis2_variants"):
        rows=[]
        for a in c.get(key,[]):
            addr,n,dt=int(a["address"]),int(a["count"]),a["type"]
            width=FMT.get(dt,(None,0,False))[1]; end=addr+n*width
            raw=b""; vals=None; status="OK"
            if not width or addr<0 or end>len(rom): status="OUT_OF_BOUNDS_OR_UNSUPPORTED"
            else:
                raw=rom[addr:end]
                if len(raw)!=n*width: status="EXTENT_LENGTH_MISMATCH"
                elif sha(raw)!=a.get("sha256"): status="PAYLOAD_SHA256_MISMATCH"
                else: vals=decode(raw,dt)
            rows.append({"address":addr,"address_hex":f"0x{addr:06X}","count":n,"dtype":dt,
                         "width":width,"end_exclusive":end,"sha256_expected":a.get("sha256"),
                         "sha256_observed":sha(raw) if raw else None,"raw_hex":raw.hex() if raw else None,
                         "raw_values":vals,"status":status,"address_alias":a.get("address_alias")})
        result.append(rows)
    return result

def compare_target_candidate(c,g,rom):
    base=int(c["base"]); n=int(g["dim1"])*int(g["dim2"]); width=int(g["element_width_bytes"])
    end=base+n*width; status="OK"; raw=b""; vals=None
    if not g.get("in_bounds") or base<0 or end>len(rom): status="OUT_OF_BOUNDS"
    else:
        raw=rom[base:end]
        if len(raw)!=int(g["byte_length"]): status="EXTENT_LENGTH_MISMATCH"
        elif sha(raw)!=g.get("payload_sha256"): status="PAYLOAD_SHA256_MISMATCH"
        else:
            try: vals=decode(raw,g["element_type"])
            except Exception as e: status="DECODE_ERROR:"+str(e)
    return {"geometry":g,"status":status,"raw_hex":raw.hex() if raw else None,
            "raw_values":vals,"observed_payload_sha256":sha(raw) if raw else None,"raw":raw}

def axis_matches(symbol, target_axes, axis_index):
    result=[]
    for i,desc in enumerate(symbol.get("axes") or []):
        ref=desc.get("axis_pts_ref"); donor_axes=axis_index.get(ref or "",[])
        candidates=target_axes[i] if i<len(target_axes) else []
        comparisons=[]
        for da in donor_axes:
            dr=da.get("raw_data") or {}; dhex=dr.get("raw_bytes_hex")
            draw=bytes.fromhex(dhex) if dhex else None; dvals=dr.get("raw_values")
            for ta in candidates:
                if int(ta["count"])!=int(da.get("max_points") or 0): continue
                if tsign(ta["dtype"])!=dsign(da.get("datatype_hint") or ""): continue
                tr=bytes.fromhex(ta["raw_hex"]) if ta.get("raw_hex") else None
                mode=compare(ta.get("raw_values"),dvals,tr,draw) if ta["status"]=="OK" else "TARGET_AXIS_UNVERIFIED"
                comparisons.append({
                    "donor_axis_name":da.get("name"),"donor_axis_description":da.get("desc"),
                    "donor_axis_address":da.get("address_hex"),"donor_axis_unit":da.get("unit"),
                    "donor_axis_input_quantity":da.get("input_quantity"),
                    "donor_axis_compu_method":da.get("compu_method"),
                    "donor_axis_compu_method_details":da.get("compu_method_details"),
                    "donor_axis_values":dvals,"donor_axis_physical_values":dr.get("physical_values"),
                    "target_axis_address":ta["address_hex"],"target_axis_values":ta.get("raw_values"),
                    "match_class":mode,"is_target_proof":False})
        status=("NO_EXACT_AXIS_PTS_REF" if not ref else "DONOR_AXIS_DECLARATION_NOT_FOUND" if not donor_axes
                else "NO_COMPATIBLE_TARGET_AXIS_VECTOR" if not comparisons else "COMPARED")
        result.append({"axis_index":i,"axis_pts_ref":ref,"status":status,"comparisons":comparisons})
    return result

def match_candidate(c,g,raw,vals,target_axes,chars,axis_index,source_key):
    dims=[int(g["dim1"])] if int(g["dim2"])==1 else [int(g["dim1"]),int(g["dim2"])]
    result=[]
    for s in chars:
        sdims=s["_dims"]
        if sdims!=dims or s["_count"]!=math.prod(dims) or s["_storage"]!=tsign(g["element_type"]): continue
        rd=s.get("raw_data") or {}; dhex=rd.get("raw_bytes_hex")
        draw=bytes.fromhex(dhex) if dhex else None; dvals=rd.get("raw_values")
        data_mode=compare(vals,dvals,raw,draw) if rd.get("status")=="OK" else "GEOMETRY_STORAGE_ONLY"
        axev=axis_matches(s,target_axes,axis_index)
        axm=[z["match_class"] for a in axev for z in a.get("comparisons",[])]
        axstrong=any(x in STRONG for x in axm)
        result.append({
            "target_candidate_id":c["candidate_id"],"target_address":c["base_hex"],
            "target_file_offset":c["base"],"target_dimensions":dims,
            "target_storage":g["element_type"],"target_payload_sha256":sha(raw),
            "source_key":source_key,"donor_symbol_id":s.get("symbol_id"),
            "donor_symbol":s.get("name"),"donor_description":s.get("desc"),
            "donor_characteristic_type":s.get("char_type"),"donor_address":s.get("address_hex"),
            "donor_dimensions":sdims,"donor_storage_type":s.get("datatype_hint"),
            "donor_record_layout":s.get("record_layout"),"donor_compu_method":s.get("compu_method"),
            "donor_compu_method_details":s.get("compu_method_details"),
            "donor_unit":s.get("unit"),"donor_compu_table_details":s.get("compu_table_details"),
            "donor_conversion":rd.get("conversion"),"donor_raw_values":dvals,
            "donor_physical_values":rd.get("physical_values"),
            "donor_raw_payload_sha256":sha(draw) if draw else None,
            "data_match_class":data_mode,"donor_axis_evidence":axev,
            "axis_strong_match":axstrong,"strong_donor_correlation":data_mode in STRONG or axstrong,
            "evidence_class":"cross_arch_donor","is_target_proof":False})
    return result

def trace_candidate(c,obs_by_base):
    obs=obs_by_base.get(int(c["base"]),[]); aliases=[]
    for item in c.get("address_aliases",[]):
        a=(item.get("address_aliases") or {}).get("r4") or {}
        aliases.append({"call_pc":item.get("call_pc"),"raw_registers":item.get("raw_registers"),
                        "source_address_space":a.get("source_address_space"),"raw_address":a.get("raw_address"),
                        "resolved_file_offset":a.get("resolved_file_offset"),"alias_id":a.get("alias_id"),
                        "alias_map_id":a.get("alias_map_id"),"byte_offset":a.get("byte_offset"),
                        "extent_validation":a.get("extent_validation"),
                        "origin_crosswalk_status":a.get("origin_crosswalk_status"),
                        "origin_crosswalk_matches":a.get("origin_crosswalk_matches")})
    base=int(c["base"])
    mirror_note=None
    if 0x0C0000 <= base < 0x0C0800:
        mirror_note={"mirror_range_start": "0x0C0000", "mirror_range_end_exclusive": "0x0C0800",
          "page_index_zero_based": (base-0x0C0000)//0x800,
          "page_offset": f"0x{(base-0x0C0000)%0x800:03X}",
          "initial_copy": "sub_0BE424 copies 0x800 bytes from ROM 0x0C0000 to RAM FFFF6040",
          "page_selector": "sub_BE674 uses U8[FFFF6003]&0x0F and copies ROM 0x0C0000+(idx-1)*0x800 to RAM FFFF6040",
          "state_path": "sub_BE5DC updates selection state from U8[FFFF2199]&0x0A",
          "meaning_limit": "Backing and page-selection evidence do not identify physical table semantics or prove every helper consumer."}
    return {"candidate_id":c["candidate_id"],"file_offset":c["base"],"address_hex":c["base_hex"],
            "mirror_page_code_evidence":mirror_note,
            "helper_kinds":c.get("helper_kinds"),"helper_addresses":c.get("helper_addresses"),
            "call_pcs":c.get("call_pcs"),"alias_call_evidence":aliases,
            "observations":[{"call_pc":o.get("call_pc"),"helper":o.get("helper_hex"),
              "helper_kind":o.get("helper_kind"),"raw_registers":o.get("raw_registers"),
              "argument_evidence_method":o.get("argument_evidence_method"),
              "argument_evidence_limits":o.get("argument_evidence_limits"),
              "instruction_context":o.get("instruction_context")} for o in obs],
            "interpretation":"Helper pointer/call evidence only. Alias-backed records also resolve to the pinned RAM mirror backing ROM address. Candidate-specific query producer, branch path, downstream physical consumer and physical meaning are not established.",
            "is_target_physical_semantic_proof":False}

def build_xml(path,candidates,rom,axes_by_id):
    root=ET.Element("roms"); r=ET.SubElement(root,"rom"); ri=ET.SubElement(r,"romid")
    for tag,value in [("xmlid","EM43A_SH7058_RAW_PROVISIONAL_M4R_FIRST_V1"),
      ("internalidaddress","0x22C98"),("internalidstring","6CMCAZNP2"),("ecuid","EM43A"),
      ("make","Nissan"),("model","EM43A (SH705822N)"),("memmodel","SH705822N"),
      ("endian","Big"),("filesize","1024kb")]:
        ET.SubElement(ri,tag).text=value
    included=[]; excluded=[]
    for c in candidates:
        gs=c.get("geometry_variants") or []
        if len(gs)!=1:
            excluded.append({"address":c["base_hex"],"reason":"MISSING_OR_MULTIPLE_GEOMETRY_VARIANTS"}); continue
        g=gs[0]; ev=candidate_evidence[c["candidate_id"]]["geometry"]
        if ev["status"]!="OK":
            excluded.append({"address":c["base_hex"],"reason":ev["status"]}); continue
        raw=ev["raw"]; dims=(int(g["dim1"]),int(g["dim2"])); two=dims[1]>1
        a1,a2=axes_by_id[c["candidate_id"]]
        v1=[a for a in a1 if a["status"]=="OK"]; v2=[a for a in a2 if a["status"]=="OK"]
        if c.get("axis1_conflict") or c.get("axis2_conflict"):
            excluded.append({"address":c["base_hex"],"reason":"AXIS_VARIANT_CONFLICT"}); continue
        if len(set(raw))<=1:
            excluded.append({"address":c["base_hex"],"reason":"UNIFORM_BYTE_PAYLOAD_RETAINED_IN_EVIDENCE_NOT_EDITOR_XML"}); continue
        if two and (len(v1)!=1 or len(v2)!=1):
            excluded.append({"address":c["base_hex"],"reason":"2D_OBJECT_WITHOUT_TWO_UNIQUE_VERIFIED_AXIS_VECTORS"}); continue
        if len(v1)>1 or len(v2)>1:
            excluded.append({"address":c["base_hex"],"reason":"MULTIPLE_AXIS_VARIANTS_NO_UNIQUE_XML_AXIS"}); continue
        if v1 and int(v1[0]["count"])!=int(g["dim1"]):
            excluded.append({"address":c["base_hex"],"reason":"AXIS1_POINT_COUNT_DIFFERS_FROM_TABLE_GEOMETRY"}); continue
        if v2 and int(v2[0]["count"])!=int(g["dim2"]):
            excluded.append({"address":c["base_hex"],"reason":"AXIS2_POINT_COUNT_DIFFERS_FROM_TABLE_GEOMETRY"}); continue
        dtype=g["element_type"]; name=f"RAW_{c['base_hex'][2:]}_{dims[0]}x{dims[1]}_{dtype.upper()}"
        attrs={"name":name,"category":"[Provisional / Structural Only]","type":"3D" if two else "1D",
               "scaling":"EM43A_Raw_Identity","storageaddress":c["base_hex"],
               "storagetype":dtype,"endian":"big","sizex":str(dims[0])}
        if two: attrs["sizey"]=str(dims[1])
        t=ET.SubElement(r,"table",attrs)
        ET.SubElement(t,"scaling",{"name":"EM43A_Raw_Identity","units":"raw","expression":"x","to_byte":"x",
          "format":"0","fineincrement":"1","coarseincrement":"5","storagetype":dtype,"endian":"big"})
        for a,typ in [(v1[0] if v1 else None,"X Axis"),(v2[0] if v2 else None,"Y Axis")]:
            if a is None: continue
            child=ET.SubElement(t,"table",{"name":"Axis "+typ[0]+" (raw)","type":typ,
              "scaling":"EM43A_Raw_Identity","storageaddress":a["address_hex"],
              "storagetype":a["dtype"],"endian":"big",
              ("sizex" if typ=="X Axis" else "sizey"):str(a["count"])})
            ET.SubElement(child,"scaling",{"name":"EM43A_Raw_Identity","units":"raw","expression":"x",
              "to_byte":"x","format":"0","fineincrement":"1","coarseincrement":"5",
              "storagetype":a["dtype"],"endian":"big"})
        trace={"candidate_id":c["candidate_id"],"helper_kinds":c.get("helper_kinds"),
               "call_pcs":c.get("call_pcs"),"payload_sha256":sha(raw),
               "semantic_assignment":"NONE; raw identity only"}
        ET.SubElement(t,"description").text="Raw-only EM43A candidate. No physical name, unit, conversion or semantic transfer. "+json.dumps(trace,sort_keys=True)
        included.append({"address":c["base_hex"],"name":name,"bytes":len(raw),"storage":dtype,
                         "dim1":dims[0],"dim2":dims[1],"sha256":sha(raw)})
    ET.indent(root,space="  "); ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)
    ET.parse(path)
    return included,excluded

def main():
    global candidate_evidence
    p=argparse.ArgumentParser()
    p.add_argument("--rom",type=Path,required=True); p.add_argument("--catalogue",type=Path,required=True)
    p.add_argument("--alias-map",type=Path,required=True); p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args(); out=a.out_dir; out.mkdir(parents=True,exist_ok=True)
    rom=a.rom.read_bytes(); amap=a.alias_map.read_bytes(); catraw=a.catalogue.read_bytes()
    if len(rom)!=0x100000 or sha(rom)!=TARGET_SHA: raise RuntimeError("EM43A ROM pin/size mismatch")
    if sha(amap)!=ALIAS_SHA: raise RuntimeError("EM43A alias map pin mismatch")
    cat=json.loads(catraw)
    ti=cat.get("target_identity",{})
    if ti.get("decoded_rom_sha256")!=TARGET_SHA or ti.get("address_alias_map",{}).get("file_sha256")!=ALIAS_SHA:
        raise RuntimeError("Catalogue does not contain the pinned EM43A tuned image and alias map")
    cs=cat.get("candidates") or []; axes=cat.get("axes") or []
    if len(cs)!=289 or len(axes)!=147: raise RuntimeError(f"Expected 289 candidates / 147 axes, got {len(cs)} / {len(axes)}")

    axis_rows=[]
    for x in axes:
        addr,n,dt=int(x["address"]),int(x["count"]),x["axis_type"]
        width=FMT.get(dt,(None,0,False))[1]; end=addr+n*width; raw=b""; vals=None; status="OK"
        if not width or addr<0 or end>len(rom): status="OUT_OF_BOUNDS_OR_UNSUPPORTED"
        else:
            raw=rom[addr:end]
            if len(raw)!=n*width: status="EXTENT_LENGTH_MISMATCH"
            elif sha(raw)!=x["sha256"]: status="PAYLOAD_SHA256_MISMATCH"
            else: vals=decode(raw,dt)
        axis_rows.append({"axis_id":x["axis_id"],"address":x["address_hex"],"address_space":x["address_space"],
          "count":n,"storage_type":dt,"element_width_bytes":width,"extent_start":addr,"extent_end_exclusive":end,
          "expected_sha256":x["sha256"],"observed_sha256":sha(raw) if raw else None,
          "raw_values":vals,"status":status,"consumer_tables":x.get("consumer_tables"),
          "address_alias":x.get("address_alias")})

    candidate_evidence={}; axes_by_id={}; obs_by_base=defaultdict(list); geo_ok=uniform=0
    for o in cat.get("observations",[]):
        if o.get("base") is not None: obs_by_base[int(o["base"])].append(o)
    for c in cs:
        geos=[]
        for g in c.get("geometry_variants",[]):
            base=int(c["base"]); width=int(g["element_width_bytes"])
            n=int(g["dim1"])*int(g["dim2"]); end=base+n*width; raw=b""; vals=None; status="OK"
            if not g.get("in_bounds") or base<0 or end>len(rom): status="OUT_OF_BOUNDS"
            else:
                raw=rom[base:end]
                if len(raw)!=int(g["byte_length"]): status="EXTENT_LENGTH_MISMATCH"
                elif sha(raw)!=g["payload_sha256"]: status="PAYLOAD_SHA256_MISMATCH"
                else:
                    try: vals=decode(raw,g["element_type"])
                    except Exception as e: status="DECODE_ERROR:"+str(e)
            if status=="OK":
                geo_ok+=1
                if len(set(raw))<=1: uniform+=1
            geos.append({"geometry":g,"status":status,"raw":raw,"raw_values":vals,
                         "observed_sha256":sha(raw) if raw else None})
        ta=axis_rows_for_candidate(c,rom); axes_by_id[c["candidate_id"]]=ta
        candidate_evidence[c["candidate_id"]]={"geometry":geos[0] if len(geos)==1 else {"status":"MULTIPLE_OR_MISSING"},
            "axis1":ta[0],"axis2":ta[1],"trace":trace_candidate(c,obs_by_base)}

    donor_meta=[]; donor_rel=[]; donor_data={}
    for spec in SOURCES:
        meta,syms,rel=load_source(spec); donor_meta.append(meta); donor_rel.extend(rel)
        chars=[]; axidx=defaultdict(list)
        for s in syms:
            if s["record_kind"]=="CHARACTERISTIC":
                dims,n=donor_dims(s); raw=s.get("raw_data") or {}
                s["_dims"]=dims; s["_count"]=n; s["_storage"]=dsign(s.get("datatype_hint") or "")
                chars.append(s)
            elif s["record_kind"]=="AXIS_PTS": axidx[s["name"]].append(s)
        donor_data[spec["key"]]={"chars":chars,"axes":axidx}

    all_matches={}; strong= {"M4R-712":defaultdict(list),"M4R-746":defaultdict(list)}
    for spec in SOURCES:
        key=spec["key"]; rows=[]
        for c in cs:
            geos=c.get("geometry_variants") or []
            if len(geos)!=1: continue
            e=candidate_evidence[c["candidate_id"]]["geometry"]
            if e["status"]!="OK": continue
            rows.extend(match_candidate(c,geos[0],e["raw"],e["raw_values"],axes_by_id[c["candidate_id"]],
                donor_data[key]["chars"],donor_data[key]["axes"],key))
        all_matches[key]=rows
        for r in rows:
            if r["strong_donor_correlation"]: strong[key][int(r["target_file_offset"])].append(r)

    per_source={}
    for key,rows in all_matches.items():
        per_source[key]={"compatible_pairs":len(rows),
          "strong_target_candidates":len(strong[key]),
          "strong_symbol_pairs":sum(map(len,strong[key].values())),
          "exact_payload_pairs":sum(r["data_match_class"]=="EXACT_RAW_PAYLOAD" for r in rows),
          "normalized_shape_pairs":sum(r["data_match_class"]=="NORMALIZED_16_BIN_EXACT" for r in rows),
          "pearson_pairs":sum(r["data_match_class"]=="PEARSON_GE_0_990" for r in rows),
          "geometry_storage_only_pairs":sum(r["data_match_class"]=="GEOMETRY_STORAGE_ONLY" for r in rows)}

    intersections=[]; disagreements=[]; status_counts=Counter()
    for c in cs:
        base=int(c["base"]); x=strong["M4R-712"].get(base,[]); y=strong["M4R-746"].get(base,[])
        nx={r["donor_symbol"] for r in x}; ny={r["donor_symbol"] for r in y}; shared=sorted(nx&ny)
        status=("BOTH_SOURCES_SHARED_SYMBOL" if shared else "BOTH_SOURCES_DIFFERENT_SYMBOL_HYPOTHESES" if x and y
          else "M4R-712_ONLY" if x else "M4R-746_ONLY" if y else "NO_STRONG_M4R_CORRELATION")
        row={"target_candidate_id":c["candidate_id"],"target_address":c["base_hex"],
          "m4r712_strong_symbol_names":sorted(nx),"m4r746_strong_symbol_names":sorted(ny),
          "shared_symbol_names":shared,"status":status,
          "m4r712_strong_match_count":len(x),"m4r746_strong_match_count":len(y)}
        intersections.append(row); status_counts[status]+=1
        if status in ("BOTH_SOURCES_DIFFERENT_SYMBOL_HYPOTHESES","M4R-712_ONLY","M4R-746_ONLY"): disagreements.append(row)

    traces=[trace_candidate(c,obs_by_base) for c in cs]
    evidence_rows=[]
    for c in cs:
        m={k:strong[k].get(int(c["base"]),[]) for k in ("M4R-712","M4R-746")}
        evidence_rows.append({"target":{"rom_sha256":TARGET_SHA,"fid":"6CMCAZNP2","cpu":"SH705822N",
          "address_space":"file_offset_equals_ROM_EA_for_flat_pinned_image"},
          "candidate":c,"verified_geometry":{k:v for k,v in candidate_evidence[c["candidate_id"]]["geometry"].items() if k!="raw"},
          "verified_axis1":candidate_evidence[c["candidate_id"]]["axis1"],
          "verified_axis2":candidate_evidence[c["candidate_id"]]["axis2"],
          "target_code_trace":candidate_evidence[c["candidate_id"]]["trace"],
          "m4r_strong_matches":m,"provenance":{"target_structural":"EM43A SH7058 helper-call catalogue plus exact ROM byte verification",
          "donor":"source-paired EMS3110 A2L and decoded calibration","evidence_class":"cross_arch_donor",
          "semantic_equivalence_asserted":False,"is_target_proof":False,"donor_semantics_transferred":False}})

    xml_in,xml_ex=build_xml(out/"EM43A_RAW_PROVISIONAL_M4R_FIRST_V1.xml",cs,rom,axes_by_id)
    xr=ET.parse(out/"EM43A_RAW_PROVISIONAL_M4R_FIRST_V1.xml").getroot()
    xt=[x for x in xr.findall(".//table") if x.attrib.get("name","").startswith("RAW_")]
    if len(xt)!=len(xml_in): raise RuntimeError("XML count validation failed")
    xadd=[int(x.attrib["storageaddress"],16) for x in xt]
    if len(xadd)!=len(set(xadd)): raise RuntimeError("XML duplicate storageaddress")
    for x in xt:
        addr=int(x.attrib["storageaddress"],16)
        n=int(x.attrib["sizex"])*int(x.attrib.get("sizey","1"))
        if addr+n*FMT[x.attrib["storagetype"]][1]>len(rom): raise RuntimeError("XML extent outside ROM")

    vectors=sum(1 for c in cs if c["geometry_variants"] and int(c["geometry_variants"][0]["dim2"])==1)
    grids=len(cs)-vectors
    scalars=sum(1 for c in cs if c["geometry_variants"] and
        int(c["geometry_variants"][0]["dim1"])==1 and int(c["geometry_variants"][0]["dim2"])==1)
    union=len(set(strong["M4R-712"])|set(strong["M4R-746"]))
    inter=len(set(strong["M4R-712"])&set(strong["M4R-746"]))
    coverage={"structurally_identified_candidates":len(cs),"verified_candidate_geometry_extents":geo_ok,
      "confirmed_target_axis_vectors":sum(x["status"]=="OK" for x in axis_rows),
      "axis_verification_failures":sum(x["status"]!="OK" for x in axis_rows),
      "one_dimensional_vectors":vectors,"multidimensional_grids_or_surfaces":grids,
      "scalar_like_candidates_in_helper_catalogue":scalars,
      "uniform_payload_candidates_excluded_from_editor_xml":uniform,
      "raw_structural_xml_objects":len(xml_in),"deliberately_excluded_xml_objects":len(xml_ex),
      "m4r_union_strongly_correlated_candidates":union,"m4r_intersection_strongly_correlated_candidates":inter,
      "m4r_intersection_status_counts":dict(status_counts),"strong_correlations_by_source":per_source,
      "target_helper_observations":len(cat.get("observations",[])),
      "target_candidate_callsites":sum(len(c.get("call_pcs") or []) for c in cs),
      "target_code_confirmed_physical_meanings":0,"candidate_specific_query_consumer_traces_complete":0,
      "unresolved_vector_semantics":vectors,"unresolved_scalar_like_semantics":scalars,
      "unresolved_physical_semantics_candidates":len(cs)}

    fields=["target_address","target_dimensions","target_storage","target_payload_sha256","donor_symbol",
      "donor_description","donor_address","donor_dimensions","donor_storage_type","donor_record_layout",
      "donor_compu_method","donor_compu_method_details","donor_compu_table_details","donor_conversion","donor_unit",
      "donor_raw_values","donor_physical_values","donor_raw_payload_sha256","data_match_class","axis_strong_match",
      "donor_axis_evidence","strong_donor_correlation","evidence_class","is_target_proof"]
    for key,filename in [("M4R-712","EM43A_M4R712_MATCHES.tsv"),("M4R-746","EM43A_M4R746_MATCHES.tsv")]:
        write_tsv(out/filename,all_matches[key],fields)
    fields2=["target_candidate_id","target_address","m4r712_strong_symbol_names","m4r746_strong_symbol_names",
      "shared_symbol_names","status","m4r712_strong_match_count","m4r746_strong_match_count"]
    write_tsv(out/"EM43A_M4R_INTERSECTION.tsv",intersections,fields2)
    write_tsv(out/"EM43A_M4R_DISAGREEMENTS.tsv",disagreements,fields2)
    write_tsv(out/"EM43A_TARGET_AXES.tsv",axis_rows,["axis_id","address","address_space","count",
      "storage_type","element_width_bytes","extent_start","extent_end_exclusive","expected_sha256",
      "observed_sha256","raw_values","status","consumer_tables","address_alias"])
    write_tsv(out/"EM43A_TARGET_CODE_TRACE.tsv",traces,["candidate_id","file_offset","address_hex",
      "helper_kinds","helper_addresses","call_pcs","alias_call_evidence","observations","interpretation",
      "is_target_physical_semantic_proof"])
    write_jsonl_gz(out/"EM43A_CANDIDATE_EVIDENCE.jsonl.gz",evidence_rows)
    write_jsonl_gz(out/"EM43A_M4R_DONOR_RELATIONAL.jsonl.gz",donor_rel)

    excluded_counts=Counter(x["reason"] for x in xml_ex)
    lines=["# EM43A M4R-first evidence pass","",
      "## Disposition","",
      "This is a raw structural starting definition plus source-attributed cross-architecture correlation. "
      "It is not an OEM semantic definition. M4R sources are EMS3110 cross-architecture references. "
      "No M4R name, physical unit, conversion or axis meaning is transferred to EM43A. XML scaling is raw identity only.","",
      "## Pinned sources","",
      f'- EM43A tuned SHA-256: {TARGET_SHA}; 1 MiB; FID 6CMCAZNP2; SH705822N.',
      f'- Alias map SHA-256: {ALIAS_SHA}; map ID EM43A_RAM_MIRROR_2026-12-01.']
    for m in donor_meta:
        lines += [f'- {m["source_key"]}: {m["a2l_path"]}, A2L SHA-256 {m["a2l_sha256"]}; paired {m["calibration_path"]}, container SHA-256 {m["calibration_container_sha256"]}, decoded SHA-256 {m["decoded_calibration_sha256"]}.',
                  f'  Parsed declarations: {jd(m["counts"])}.']
    lines += ["","## Coverage","",
      "| Class | Count | Qualification |","|---|---:|---|",
      f'| Structural candidates | {len(cs)} | Alias-aware SH7058 helper-candidate catalogue. |',
      f'| Candidate extents/hash verified | {geo_ok} | Exact byte lengths and payload SHA-256 rechecked. |',
      f'| Target axis vectors verified | {coverage["confirmed_target_axis_vectors"]} / 147 | Extents and SHA-256 rechecked; raw numeric values included. |',
      f'| One-dimensional vectors | {vectors} | Structural only; physical meaning unresolved. |',
      f'| Multidimensional grids/surfaces | {grids} | Structural only. |',
      f'| Scalar-like single-element candidates | {scalars} | Not a complete scalar census. |',
      f'| Raw XML objects | {len(xml_in)} | Generic names and identity scaling only. |',
      f'| XML exclusions | {len(xml_ex)} | Reasons enumerated below; retained in evidence JSONL. |',
      f'| Target-code-confirmed physical meanings | 0 | The mirror/query/call evidence does not prove physical units or meanings per candidate. |',
      f'| Unresolved vector semantics | {vectors} | No candidate-wide producer/branch/consumer proof. |',
      f'| Unresolved scalar-like semantics | {scalars} | No candidate-wide semantic promotion. |',
      "","## Independent donor comparisons","",
      "| Donor | Compatible pairs | Strongly correlated candidates | Exact bytes | Normalized 16-bin | Pearson >=0.990 | Geometry/storage only |",
      "|---|---:|---:|---:|---:|---:|---:|"]
    for key in ("M4R-712","M4R-746"):
        q=per_source[key]
        lines.append(f'| {key} | {q["compatible_pairs"]} | {q["strong_target_candidates"]} | {q["exact_payload_pairs"]} | {q["normalized_shape_pairs"]} | {q["pearson_pairs"]} | {q["geometry_storage_only_pairs"]} |')
    lines += ["",f"- Strong-correlation union: {union} target candidates.",
      f"- Strong-correlation intersection: {inter} target candidates.",
      f"- Intersection/disagreement classes: {jd(dict(status_counts))}.",
      "- A strong donor correlation is exact payload, normalized-vector identity, Pearson >=0.990, or a candidate-linked axis meeting one of those comparisons. It remains donor-only evidence, never target proof.",
      "- Same-address symbol declarations and duplicate source declarations are preserved. If the two M4R sources supply differing names, dimensions, payload evidence or axis relationships, the disagreement report retains it.",
      "","## EM43A code and addressing evidence","",
      f'- {len(cat.get("observations",[]))} helper observations and {sum(len(c.get("call_pcs") or []) for c in cs)} candidate callsites retained.',
      "- Per-candidate helper kind/address, call PCs, R4/R5/R6 observations, instruction context and alias crosswalk are in EM43A_TARGET_CODE_TRACE.tsv.",
      "- Alias entries prove the R4 pointer can be resolved through the hash-pinned EM43A RAM-to-ROM map. Existing EM43A code reports document the loader copy from ROM 0x0C0000 to RAM FFFF6040 and the page-copy routine. That proves address backing, not physical table semantics.",
      "- The scanner's own evidence limit says its call argument resolution is a bounded linear register window, not complete CFG/dataflow; query producer, signedness and downstream consumer are not inferred.",
      "- Raw EM43A LST files are not tracked in this workflow checkout. Existing reports cite local listing lines, but a new exhaustive query/branch/consumer trace cannot be reproduced from those citations alone. Per-candidate target physical meaning therefore remains unresolved.",
      "","## Exclusions","",
      f'- Exclusion counts: {jd(dict(excluded_counts))}.',
      "- Uniform-byte objects are excluded from editor XML but remain in the candidate evidence inventory; uniformity is not proof of OEM non-tunability.",
      "| Address | Reason |","|---|---|"]
    lines += [f'| {x["address"]} | {x["reason"]} |' for x in xml_ex]
    lines += ["","## Interpretation","",
      "The generated XML is a raw structural provisional definition, not a ready-to-tune semantic definition. Every entry has a generic address-derived name, target-confirmed dimensions/storage, and identity scaling. A later promotion requires target-side query source, branch conditions, downstream consumer and conversion derivation. Donor semantics remain source-local.",
      "","## Files","",
      "- EM43A_RAW_PROVISIONAL_M4R_FIRST_V1.xml",
      "- EM43A_M4R712_MATCHES.tsv and EM43A_M4R746_MATCHES.tsv",
      "- EM43A_M4R_INTERSECTION.tsv and EM43A_M4R_DISAGREEMENTS.tsv",
      "- EM43A_TARGET_AXES.tsv and EM43A_TARGET_CODE_TRACE.tsv",
      "- EM43A_CANDIDATE_EVIDENCE.jsonl.gz and EM43A_M4R_DONOR_RELATIONAL.jsonl.gz",
      "- manifest.json"]
    (out/"EM43A_M4R_COVERAGE.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    output=[x for x in sorted(out.iterdir()) if x.is_file() and x.name!="manifest.json"]
    manifest={"schema":"em43a-m4r-first-definition-pass-v1",
      "source_revision":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
      "target":{"path":str(a.rom),"sha256":sha(rom),"bytes":len(rom),"fid":"6CMCAZNP2","cpu":"SH705822N"},
      "alias_map":{"path":str(a.alias_map),"sha256":sha(amap),"map_id":"EM43A_RAM_MIRROR_2026-12-01"},
      "catalogue":{"path":str(a.catalogue),"sha256":sha(catraw),"candidates":len(cs),"axes":len(axes)},
      "donor_sources":donor_meta,"coverage":coverage,
      "xml_validation":{"well_formed":True,"table_count":len(xml_in),"excluded_count":len(xml_ex),
        "unique_table_addresses":True,"extents_within_rom":True,"identity_scaling_only":True},
      "evidence_limits":{"donor_semantics_transferred":False,"target_physical_semantics_proven":False,
        "candidate_specific_query_consumer_trace_complete":False,"raw_em43a_listing_available_to_workflow":False,
        "m4r_sources_kept_separate":True},
      "outputs":{x.name:{"bytes":x.stat().st_size,"sha256":sha(x.read_bytes())} for x in output}}
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"coverage":coverage,"xml_included":len(xml_in),"xml_excluded":len(xml_ex),
      "output_dir":str(out),"manifest":str(out/"manifest.json")},indent=2,sort_keys=True))

if __name__=="__main__": main()
