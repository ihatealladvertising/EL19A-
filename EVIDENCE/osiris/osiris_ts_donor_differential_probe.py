#!/usr/bin/env python3
"""Read-only, hash-pinned Osiris T/S and MR18 donor differential probe.

Uses the corrected ROMData payload boundary at 0x74. Donor consensus is not
treated as verified Osiris plaintext. No input ROM is modified.
"""
from __future__ import annotations
import argparse, hashlib, json, struct
from collections import Counter
from pathlib import Path

START, END, PAGE = 0x9000, 0x12000, 0x1000
MASKS = (0x183C6370, 0xB3D96186, 0x6488FC19, 0x8CCA02C9, 0xB0256182,
         0x6774FC1D, 0xD042BECA, 0x8936DE33)
PINNED = {
 "stock_container_sha256":"08edbbe5a00939e50db745380c0dba86a58bc0ba8dc9c626efa78f7dc0efc4a9",
 "tuned_container_sha256":"651ef3357032807c484b23fdbaab47a868cfc23462b5794093b0c457b5a0b7d5",
 "EL13A_sha256":"50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a",
 "8W83B_sha256":"b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606",
 "f501_sha256":"bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"}

def sha(b): return hashlib.sha256(b).hexdigest()

def parse_romdata(path):
 raw=path.read_bytes()
 if not raw.startswith(b"UpRev Osiris ROM File Ver "): raise ValueError(f"{path}: invalid Osiris header")
 pos=0x60; found=None
 while pos+20<=len(raw):
  tag=raw[pos:pos+10] if raw[pos:pos+10]==b"AITuneDesc" else raw[pos:pos+8]
  if not all(32<=x<127 for x in tag): break
  tl=len(tag); n,total,flags=struct.unpack_from("<III",raw,pos+tl)
  begin=pos+tl+12; end=begin+n; recend=pos+total
  if total<tl+12+n or recend>len(raw) or end>recend: raise ValueError(f"{path}: invalid section at {pos:#x}")
  if tag.decode("ascii").strip()=="ROMData":
   if found is not None: raise ValueError("duplicate ROMData")
   found=(raw[begin:end],{"offset":begin,"length":n,"trailer":raw[end:recend].hex()})
  pos=recend
 if found is None or found[1]["offset"]!=0x74 or len(found[0])!=0x100000:
  raise ValueError(f"{path}: expected corrected 1 MiB ROMData at 0x74")
 return raw,found[0],found[1]

def top(counter,n=8):
 return [{"value":f"0x{k:08X}","count":v} for k,v in counter.most_common(n)]

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ("stock","tuned","el13a","8w83b","f501"): ap.add_argument("--"+name,type=Path,required=True)
 ap.add_argument("--out-json",type=Path,required=True); a=ap.parse_args()
 sr,S,si=parse_romdata(a.stock); tr,T,ti=parse_romdata(a.tuned)
 D={"EL13A":a.el13a.read_bytes(),"8W83B":a.w83b.read_bytes(),"f501":a.f501.read_bytes()}
 inputs={"stock_container_sha256":sha(sr),"tuned_container_sha256":sha(tr),**{k+"_sha256":sha(v) for k,v in D.items()}}
 for k,v in PINNED.items():
  if inputs.get(k)!=v: raise ValueError(f"hash mismatch for {k}: {inputs.get(k)}")
 if any(len(v)!=0x100000 for v in D.values()): raise ValueError("all three donor ROMs must be 1 MiB")
 xor=bytes(x^y for x,y in zip(T[START:END],S[START:END]))
 same=sum(T[i]==S[i] for i in range(START,END))
 nz=[i for i,x in enumerate(xor,START) if x]; spans=[]
 if nz:
  lo=prev=nz[0]
  for i in nz[1:]:
   if i!=prev+1: spans.append((lo,prev+1));lo=i
   prev=i
  spans.append((lo,prev+1))
 periodic={}
 for period in range(1,33):
  hits=[]
  for lo,hi in spans:
   chunk=xor[lo-START:hi-START]
   if hi-lo>32 and all(chunk[i]==chunk[i%period] for i in range(len(chunk))): hits.append([f"0x{lo:X}",f"0x{hi:X}"])
  if hits: periodic[str(period)]=hits
 pages=[]
 for lo in range(START,END,PAGE):
  eq=sum(T[i]==S[i] for i in range(lo,lo+PAGE))
  cons=sum(len({D[k][i] for k in D})==1 for i in range(lo,lo+PAGE))
  words=Counter(int.from_bytes(T[i:i+4],"big")^int.from_bytes(S[i:i+4],"big") for i in range(lo,lo+PAGE,4))
  pages.append({"page":f"0x{lo:05X}","same_TS_bytes":eq,"three_donor_consensus_bytes":cons,
                "top_T_XOR_S_words":top(words)})
 rows=[]
 for i in range(START,END,4):
  s=int.from_bytes(S[i:i+4],"big");t=int.from_bytes(T[i:i+4],"big")
  d={k:int.from_bytes(v[i:i+4],"big") for k,v in D.items()}
  rows.append((i,s,t,t^s,(t-s)&0xffffffff,d))
 sub=Counter(r[4] for r in rows)
 donor_specs={
  "EL13A_XOR_8W83B":lambda r:r[5]["EL13A"]^r[5]["8W83B"],
  "EL13A_XOR_f501":lambda r:r[5]["EL13A"]^r[5]["f501"],
  "8W83B_XOR_f501":lambda r:r[5]["8W83B"]^r[5]["f501"],
  "EL13A_MINUS_8W83B":lambda r:(r[5]["EL13A"]-r[5]["8W83B"])&0xffffffff,
  "EL13A_MINUS_f501":lambda r:(r[5]["EL13A"]-r[5]["f501"])&0xffffffff}
 pagea=[r for r in rows if r[0]//PAGE==0xA]
 pd={k:Counter(fn(r) for r in pagea) for k,fn in donor_specs.items()}
 pagea_obj={"aligned_words":len(pagea),"unique_TS_XOR_words":len({r[3] for r in pagea}),
  "unique_TS_MINUS_words":len({r[4] for r in pagea}),
  "top_TS_XOR_words":top(Counter(r[3] for r in pagea),10),
  "donor_difference_top_words":{k:top(v,8) for k,v in pd.items()},
  "TS_XOR_equal_to_any_same_offset_donor_XOR_or_subtraction":sum(any(r[3]==fn(r) for fn in donor_specs.values()) for r in pagea)}
 recurring={}
 for mask in MASKS:
  pat=mask.to_bytes(4,"big")
  loc=[i for i in range(START,END-3) if xor[i-START:i-START+4]==pat]
  sw=[S[i:i+4] for i in loc];tw=[T[i:i+4] for i in loc]
  triples=[tuple(D[k][i:i+4] for k in D) for i in loc]
  recurring[f"0x{mask:08X}"]={"sliding_occurrences":len(loc),"aligned_occurrences":sum(i%4==0 for i in loc),
   "unique_S_words":len(set(sw)),"unique_T_words":len(set(tw)),"unique_donor_triples":len(set(triples)),
   "donor_three_way_equal_count":sum(len(set(x))==1 for x in triples),"positions":[f"0x{i:05X}" for i in loc]}
 conditions={}
 for scope,(lo,hi) in {"full_window":(START,END),"page_0A000":(0xA000,0xB000)}.items():
  conditions[scope]={}
  for val in (0,0x80,0xff):
   ids=[i for i in range(lo,hi) if D["EL13A"][i]==D["8W83B"][i]==D["f501"][i]==val]
   conditions[scope][f"0x{val:02X}"]={"count":len(ids),"unique_T_XOR_S_byte_masks":len({T[i]^S[i] for i in ids})}
 result={"schema":"osiris-ts-donor-differential-v1","inputs":inputs,
  "extraction":{"payload_offset":"0x74","stock_payload_sha256":sha(S),"tuned_payload_sha256":sha(T),
    "window_start":f"0x{START:05X}","window_end_exclusive":f"0x{END:05X}","window_bytes":END-START,
    "stock_romdata_trailer":si["trailer"],"tuned_romdata_trailer":ti["trailer"]},
  "summary":{"TS_same_bytes":same,"TS_different_bytes":END-START-same,
    "TS_different_percent":round((END-START-same)*100/(END-START),4),"nonzero_T_XOR_S_contiguous_spans":len(spans),
    "spans_at_least_16_bytes":sum(b-a>=16 for a,b in spans),"spans_longer_than_32_bytes":sum(b-a>32 for a,b in spans),
    "byte_periodic_spans_period_1_to_32":periodic,"aligned_32bit_word_count":len(rows),
    "unique_T_minus_S_mod_2_32_words":len(sub),"top_T_minus_S_mod_2_32_words":top(sub,12),
    "unique_T_minus_S_mod_256_bytes":len({(T[i]-S[i])&255 for i in range(START,END)})},
  "per_page":pages,"page_0A000":pagea_obj,
  "donor_difference_top_words":{k:top(Counter(fn(r) for r in rows),12) for k,fn in donor_specs.items()},
  "recurring_T_XOR_S_words":recurring,"fixed_transition_tests":conditions,
  "interpretation":[
   "MR18 donor consensus is comparative evidence, not verified plaintext for EM43A.",
   "Every occurrence of each listed recurring T XOR S word has a different S word and a different T word.",
   "On 0x0A000, T XOR S equals none of the five tested same-offset donor XOR/subtraction words.",
   "T minus S modulo 2^32 has 1,024 unique values among 1,024 aligned words on 0x0A000; no fixed additive word delta is supported.",
   "Consensus donor bytes 0x00, 0x80 and 0xFF do not map to one unique T XOR S byte mask.",
   "No Osiris plaintext or general decryption transform is identified."
  ]}
 a.out_json.parent.mkdir(parents=True,exist_ok=True)
 a.out_json.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
 print(f"Wrote {a.out_json}")

if __name__=="__main__": main()
