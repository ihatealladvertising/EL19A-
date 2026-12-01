#!/usr/bin/env python3
"""Read-only candidate test for Osiris 12-byte Keys payloads and section trailers."""
import argparse, hashlib, hmac, json, struct, zlib
from pathlib import Path

PINS = {
 "stock": "08edbbe5a00939e50db745380c0dba86a58bc0ba8dc9c626efa78f7dc0efc4a9",
 "tuned": "651ef3357032807c484b23fdbaab47a868cfc23462b5794093b0c457b5a0b7d5",
}

def parse(raw):
    if not raw.startswith(b"UpRev Osiris ROM File Ver "): raise ValueError("not Osiris")
    out, pos = {}, 0x60
    while pos + 20 <= len(raw):
        tag = raw[pos:pos+10] if raw[pos:pos+10] == b"AITuneDesc" else raw[pos:pos+8]
        if not all(32 <= b < 127 for b in tag): break
        n, total, flags = struct.unpack_from("<III", raw, pos+len(tag))
        start, end, rec_end = pos+len(tag)+12, pos+len(tag)+12+n, pos+total
        if total < len(tag)+12+n or rec_end > len(raw) or end > rec_end:
            raise ValueError("bad bounds at 0x%X" % pos)
        name = tag.decode("ascii").strip()
        out[name] = {"offset":pos,"tag":tag,"header":raw[pos+len(tag):start],
          "payload":raw[start:end],"prefix":raw[pos:end],"trailer":raw[end:rec_end]}
        pos = rec_end
    if "ROMData" not in out or len(out["ROMData"]["payload"]) != 0x100000:
        raise ValueError("missing 1 MiB ROMData")
    if out["ROMData"]["offset"]+8+12 != 0x74: raise ValueError("ROMData is not 0x74-aligned")
    return out

def table(poly, reflected):
    t=[]
    for i in range(256):
        c=i if reflected else i<<24
        for _ in range(8):
            if reflected: c=(c>>1)^poly if c&1 else c>>1
            else: c=((c<<1)&0xffffffff)^poly if c&0x80000000 else (c<<1)&0xffffffff
        t.append(c&0xffffffff)
    return t
C32C, MPEG = table(0x82F63B78,True), table(0x04C11DB7,False)
def crc32c(b):
    c=0xffffffff
    for x in b: c=C32C[(c^x)&255]^(c>>8)
    return (c^0xffffffff)&0xffffffff
def crc_mpeg(b):
    c=0xffffffff
    for x in b: c=MPEG[((c>>24)^x)&255]^((c<<8)&0xffffffff)
    return c
def fnv(b):
    h=0x811c9dc5
    for x in b: h=((h^x)*0x01000193)&0xffffffff
    return h
def fletcher(b,little=False):
    if len(b)&1: b+=b"\0"
    words=struct.unpack(("<" if little else ">")+str(len(b)//2)+"H",b); a=c=0
    for x in words: a=(a+x)%65535; c=(c+a)%65535
    return (c<<16)|a
def digests(b):
    out={}
    for name in ("md5","sha1","sha256","sha512","blake2s","blake2b"):
        d=getattr(hashlib,name)(b).digest()
        for n in (4,8,12,16):
            if n<=len(d): out[name+"_first_"+str(n)]=d[:n]; out[name+"_last_"+str(n)]=d[-n:]
    return out

def run(label,path):
    raw=path.read_bytes(); file_hash=hashlib.sha256(raw).hexdigest()
    if file_hash != PINS[label]: raise ValueError(label+" SHA-256 mismatch")
    s=parse(raw); keys=s["Keys"]["payload"]; words=[keys[i:i+4] for i in (0,4,8)]
    sources={"romdata_payload":s["ROMData"]["payload"],
      "file_prefix_through_romdata":raw[:0x100074],"romdata_record_prefix":s["ROMData"]["prefix"],
      "whole_file":raw,"keys_payload":keys,"keys_record_prefix":s["Keys"]["prefix"]}
    key_digest={name:[k for k,v in digests(data).items() if len(v)==12 and v in (keys,keys[::-1])]
                for name,data in sources.items()}
    seeds={"zero":0,"ones":0xffffffff}
    for i,w in enumerate(words):
        seeds["key%d_be"%i]=int.from_bytes(w,"big"); seeds["key%d_le"%i]=int.from_bytes(w,"little")
    seeds["key_xor"]=int.from_bytes(bytes(a^b^c for a,b,c in zip(*words)),"big")
    seeds["key_sum"]=sum(int.from_bytes(w,"big") for w in words)&0xffffffff
    trailers={}
    for name,sec in s.items():
        tr=sec["trailer"]
        if len(tr)!=4: continue
        targets={int.from_bytes(tr,"big"),int.from_bytes(tr,"little")}
        data={"payload":sec["payload"],"section_prefix":sec["prefix"],
              "file_prefix":raw[:sec["offset"]+len(sec["prefix"])]}
        direct=[]; mac=[]; seeded=[]; values={}
        hmac_keys=[("keys12",keys)]+[("word%d_be"%i,w) for i,w in enumerate(words)]
        hmac_keys += [("word%d_le"%i,w[::-1]) for i,w in enumerate(words)]
        for dn,b in data.items():
            alg={"crc32":zlib.crc32(b)&0xffffffff,"crc32c":crc32c(b),
                 "crc32_mpeg2":crc_mpeg(b),"adler32":zlib.adler32(b)&0xffffffff,
                 "fnv1a32":fnv(b),"fletcher32_be":fletcher(b),
                 "fletcher32_le":fletcher(b,True)}
            values.update({dn+"/"+k:"%08X"%v for k,v in alg.items()})
            direct += [dn+"/"+k for k,v in alg.items() if v in targets]
            for k,v in digests(b).items():
                if len(v)==4 and v in (tr,tr[::-1]): direct.append(dn+"/"+k)
            for kn,key in hmac_keys:
                d=hmac.new(key,b,hashlib.sha256).digest()
                if d[:4] in (tr,tr[::-1]) or d[-4:] in (tr,tr[::-1]): mac.append(kn+"/"+dn)
            for sn,seed in seeds.items():
                if (zlib.crc32(b,seed)&0xffffffff) in targets: seeded.append(dn+"/"+sn)
        trailers[name]={"trailer":tr.hex(),"direct_matches":direct,
          "hmac_sha256_matches":mac,"crc32_key_seed_matches":seeded,"candidate_values":values}
    return {"file_sha256":file_hash,"keys_hex":keys.hex(),
      "keys_words_be":["%08X"%int.from_bytes(w,"big") for w in words],
      "keys_words_le":["%08X"%int.from_bytes(w,"little") for w in words],
      "keys_digest_identity_matches":key_digest,"section_trailers":trailers}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stock",type=Path,required=True); ap.add_argument("--tuned",type=Path,required=True)
    ap.add_argument("--out-json",type=Path,required=True); args=ap.parse_args()
    stock,tuned=run("stock",args.stock),run("tuned",args.tuned)
    a,b=bytes.fromhex(stock["keys_hex"]),bytes.fromhex(tuned["keys_hex"])
    out={"schema":"osiris-key-trailer-candidate-test-v1","payload_offset":"0x74",
      "keys_payload_file_offset":"0x10008C","stock":stock,"tuned":tuned,
      "keys_tuned_xor_stock":bytes(x^y for x,y in zip(a,b)).hex(),
      "limits":["No direct digest/checksum/HMAC match among tested candidates; custom/keyed derivation remains possible.",
      "This probe does not inspect UpRev executables or identify the semantics of the Keys values."]}
    args.out_json.parent.mkdir(parents=True,exist_ok=True)
    args.out_json.write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
    print("Wrote",args.out_json)
if __name__=="__main__": main()
