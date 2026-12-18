import json, csv

V1_JSON = r"C:\EL19A-\EVIDENCE\WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V1.json"
OUT_TSV = r"C:\EL19A-\EVIDENCE\WO90344_RECONCILIATION_V1.tsv"
d = json.load(open(V1_JSON, encoding="utf-8"))

el = d["el19a_evaluation"]
em = d["em43a_evaluation"]
el_labels = ["helper_bounded","helper_cfg","pattern_first","hybrid_bounded","hybrid_cfg"]
em_stages = ["helper_bounded_alias","helper_cfg_alias","pattern_first_no_alias","pattern_first_alias","hybrid_cfg_alias"]

def em_any(s): return s["helper_candidate"] or s["helper_axis"] or s["pattern_start"] or s["pattern_exact_extent"]
def em_bound(s): return s["helper_axis"] or s["pattern_association_edges"] > 0

header = ["population","record_id","address","class_or_shape","storage_type","count","expected_byte_length","first_stage_detected"]
for st in el_labels: header += [f"el19a_{st}_detected", f"el19a_{st}_bound"]
for st in em_stages: header += [f"em43a_{st}_detected", f"em43a_{st}_bound"]
header += ["detected_all_stages","bound_all_stages"]

def blank_row():
    return {c: "" for c in header}

rows = []
for r in el["per_vector_reconciliation"]:
    rec = blank_row()
    rec["population"]="el19a"; rec["record_id"]=r["record_id"]; rec["address"]=r["address"]
    rec["class_or_shape"]=r.get("truth_shape","")
    gt = r.get("ground_truth") or {}
    rec["storage_type"]=gt.get("storage_type",""); rec["count"]=gt.get("count","")
    rec["expected_byte_length"]=r.get("expected_byte_length","")
    rec["first_stage_detected"]=r["first_stage_detected"]
    any_det=any_bound=False
    for lbl in el_labels:
        s=r["states"][lbl]
        rec[f"el19a_{lbl}_detected"]=1 if s["detected_exact"] else 0
        rec[f"el19a_{lbl}_bound"]=1 if s["bound_to_table"] else 0
        any_det=any_det or s["detected_exact"]; any_bound=any_bound or s["bound_to_table"]
    rec["detected_all_stages"]=1 if any_det else 0
    rec["bound_all_stages"]=1 if any_bound else 0
    rows.append(rec)

for r in em["per_anchor_reconciliation"]:
    rec = blank_row()
    rec["population"]="em43a"; rec["record_id"]=r["anchor_id"]; rec["address"]=r["address"]
    rec["class_or_shape"]=r["anchor_class"]
    rec["expected_byte_length"]=r.get("expected_byte_length","")
    rec["first_stage_detected"]=r["first_stage_detected"]
    any_det=any_bound=False
    for lbl in em_stages:
        s=r["states"][lbl]
        rec[f"em43a_{lbl}_detected"]=1 if em_any(s) else 0
        rec[f"em43a_{lbl}_bound"]=1 if em_bound(s) else 0
        any_det=any_det or em_any(s); any_bound=any_bound or em_bound(s)
    rec["detected_all_stages"]=1 if any_det else 0
    rec["bound_all_stages"]=1 if any_bound else 0
    rows.append(rec)

with open(OUT_TSV,"w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f, fieldnames=header, delimiter="\t", lineterminator="\n")
    w.writeheader(); w.writerows(rows)

print("wrote", OUT_TSV, "rows:", len(rows), "cols:", len(header))
# consistency re-check
def cnt(pop,col): return sum(1 for x in rows if x["population"]==pop and str(x[col])=="1")
print("EL19A helper_cfg detected:", cnt("el19a","el19a_helper_cfg_detected"),"(59)")
print("EL19A pattern_first bound:", cnt("el19a","el19a_pattern_first_bound"),"(0)")
print("EL19A hybrid_cfg bound:", cnt("el19a","el19a_hybrid_cfg_bound"),"(59)")
print("EM43A hybrid_cfg_alias detected:", cnt("em43a","em43a_hybrid_cfg_alias_detected"),"(26)")
print("EM43A helper_bounded_alias detected:", cnt("em43a","em43a_helper_bounded_alias_detected"),"(17)")
print("EM43A scalar any-stage:", sum(1 for x in rows if x["population"]=="em43a" and x["record_id"] in ("EM43A-09964","EM43A-0996C") and x["detected_all_stages"]=="1"),"(0)")
print("rows:", sum(1 for x in rows if x["population"]=="el19a"),"el19a +", sum(1 for x in rows if x["population"]=="em43a"),"em43a")