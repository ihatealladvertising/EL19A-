#!/usr/bin/env python3
"""Build exact Stage-4 context matrices from pinned, previously published EL19A traces.

Inputs are represented in the output manifest by their remote Git blob hashes.
This script does not re-decode ROM/LST or infer physical meanings.  It only
normalizes and joins six exact callsite rows from WO70079's map-consumer trace
with matching Stage-1 CFG (table, call-PC, R5/R6) observations and WO70079's
map-reader/query register rows.  WO90232's existing exact AEE4C row is retained.
"""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path

TARGET_SHA = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
LST_SHA = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549"
MAP_QUERY_GIT_BLOB = "1830cf391e0757a5686b7fe1185c7827dccfed57"
MAP_CONSUMER_GIT_BLOB = "41e5a68e2391f990c5ac6ca6323b9c227121d58c"

CALL_COLS = [
    "consumer_map", "call_pc", "routine_or_caller", "helper", "geometry",
    "axis1_pointer_R5_Y", "axis2_pointer_R6_X", "query1_R7", "query2_stack",
    "selector_or_gate", "first_result_or_sink", "discovery_note",
    "evidence_source_ids", "evidence_anchors", "target_rom_sha256", "listing_sha256",
]
AXIS_COLS = [
    "map_address", "dimension", "helper", "call_pc", "axis_rom_address",
    "axis_raw_values", "query_ram", "query_expression", "query_producer_or_domain",
    "physical_display", "result_or_consumer", "status", "evidence",
    "evidence_source_ids", "target_rom_sha256", "listing_sha256", "source_register_row",
    "source_map_class", "context_note",
]

# The six rows below are an exact normalized projection of the six published
# WO70079 map_consumer_trace_v1.tsv records.  Address, call-PC, axis pointer,
# and query operands were cross-checked against the live Stage-1 CFG scan.
CONSUMERS = [
    {
        "row": "MCT-01", "addr": "0x0A0E2", "pc": "0x43F02", "helper": "sub_22B44", "geom": "4x4 UBYTE",
        "x": "0x0E002", "y": "0x0E006", "qx": "U8[FFFF849A]", "qy": "U8[FFFF85A4]",
        "gate": "",
        "consumer": "Result: sub_22B44 byte; raw staging U8[FFFF1207], derived staging U8[FFFF1206]. First consumer @0x43F6A: scaled output feeds signed-divide ratio and sub_21AC0 at 0x43F8C. Physical channel/units and observable actuator response unresolved.",
        "note": "MCT-01 exact target callsite; query roles mapped Y->R5/R7, X->R6/stack. Enclosing gain blend is downstream context, not a callsite selector.",
        "anchors": "FND-000009;REC-000009;FND-000028;FND-000032;WO70079;WO70084",
    },
    {
        "row": "MCT-02", "addr": "0x0A272", "pc": "0x37CEA", "helper": "sub_22BC0", "geom": "4x4 UBYTE",
        "x": "0x0E002", "y": "0x0E006", "qx": "U8[FFFF84A4]", "qy": "U16[FFFF85DA]",
        "gate": "",
        "consumer": "NONE FOUND in the bounded callsite trace: result is staged as U8[FFFF8567] at 0x37CF2; no arithmetic consumer is established in the reviewed window. Adjacent following logic consumes U16[FFFF8496], not this staged byte.",
        "note": "MCT-02 exact target callsite; result staging is proven, downstream read/consumer beyond the bounded trace is unresolved.",
        "anchors": "FND-000009;REC-000009;FND-000028;WO70079;WO70084",
    },
    {
        "row": "MCT-03", "addr": "0x0A342", "pc": "0x37BF8", "helper": "sub_22C38", "geom": "8x8 UBYTE",
        "x": "0x0DFF2", "y": "0x0DFFA", "qx": "U8[FFFF857A]", "qy": "U16[FFFF85DA]",
        "gate": "U8[FFFF85FB].bit7 == 0 selects 0x0A342: branch at 0x37BE8 overrides the default R4 pointer 0x0A382. Selector physical meaning unresolved.",
        "consumer": "First consumer @0x37C02: edge-latch publish to U8[FFFF185A] when bit5 of U8[FFFF1E40] is set; scaled result also feeds UWORD[FFFF189C]/UWORD[FFFF18C4] at 0x37C3A/0x37C3E. Downstream subsystem/units unresolved.",
        "note": "MCT-03 exact target callsite and branch-selected R4 pointer; no physical query domain or actuator semantics inferred.",
        "anchors": "FND-000009;REC-000009;WO70079;WO70084",
    },
    {
        "row": "MCT-04", "addr": "0x0A382", "pc": "0x37BF8", "helper": "sub_22C38", "geom": "8x8 UBYTE",
        "x": "0x0DFF2", "y": "0x0DFFA", "qx": "U8[FFFF857A]", "qy": "U16[FFFF85DA]",
        "gate": "U8[FFFF85FB].bit7 == 1 retains 0x0A382; the clear branch at 0x37BE8 overrides to 0x0A342. Selector physical meaning and cross-variant population unresolved.",
        "consumer": "Shared first consumer @0x37C02 with MCT-03: edge-latch publish to U8[FFFF185A] under bit5 of U8[FFFF1E40]; shared UWORD[FFFF189C]/UWORD[FFFF18C4] result path. This row does not promote a separate physical map identity.",
        "note": "MCT-04 source row is marked source-only in the older map register, but Stage-1 CFG independently records exact target call R4=0x0A382 at 0x37BF8; reuse only the shared target call/query path and preserve source-only caution.",
        "anchors": "FND-000009;REC-000009;WO70079;WO65323",
    },
    {
        "row": "MCT-05", "addr": "0x0B756", "pc": "0x39FE2", "helper": "sub_22CF8", "geom": "8x8 UWORD BE",
        "x": "0x0FCFC", "y": "0x0FD3C", "qx": "U16[FFFF85B2]", "qy": "U16[FFFF8494]",
        "gate": "",
        "consumer": "First consumer @0x3A0E0: zero-extended result increments long[FFFF86D4], with 0x17FFF saturation and 0x8000 folding; companions U16[FFFFA3A4]/U16[FFFF234C] remain unexplained. No physical unit assigned.",
        "note": "MCT-05 exact target callsite; same operating-point setup precedes the paired 0x0B7D6 call, but the two accumulator paths remain distinct.",
        "anchors": "FND-000007;REC-000007;FND-000024;WO70079",
    },
    {
        "row": "MCT-06", "addr": "0x0B7D6", "pc": "0x39FF4", "helper": "sub_22CF8", "geom": "8x8 UWORD BE",
        "x": "0x0FCFC", "y": "0x0FD3C", "qx": "U16[FFFF85B2]", "qy": "U16[FFFF8494]",
        "gate": "",
        "consumer": "First consumer @0x3A134: zero-extended result increments a second independent long[FFFF86D8] accumulator, with saturation/folding. Whether accumulators are later combined and physical units remain unresolved.",
        "note": "MCT-06 exact target callsite; query bytes are re-read 18 bytes after the 0x0B756 call. The older query register lists this placement as source-only/shared, but the Stage-1 CFG reader identifies target R4=0x0B7D6 at 0x39FF4.",
        "anchors": "FND-000007;REC-000007;FND-000024;WO70079",
    },
]

# Axis/query register rows from WO70079, pinned by map_reader_query_register_v1.tsv.
# Every status remains raw/unresolved; no physical domain is added here.
AXES = {
    ("0x0A0E2", "X"): ("0x0E002", "16,48,80,112", "U8[FFFF849A]", "producer unresolved; raw byte query, physical domain/unit unresolved", "RAW_RAM_QUERY; PHYSICAL_UNIT_UNRESOLVED", "13", "TARGET_CANDIDATE"),
    ("0x0A0E2", "Y"): ("0x0E006", "16,32,64,120", "U8[FFFF85A4]", "producer unresolved in map-register row; closed WO90260 source/mirror trace is separately linked; physical display/domain unresolved", "RAW_RAM_QUERY; PHYSICAL_UNIT_UNRESOLVED", "14", "TARGET_CANDIDATE"),
    ("0x0A272", "X"): ("0x0E002", "16,48,80,112", "U8[FFFF84A4]", "producer unresolved; raw byte query, physical domain/unit unresolved", "RAW_RAM_QUERY; PHYSICAL_UNIT_UNRESOLVED", "17", "TARGET_CANDIDATE"),
    ("0x0A272", "Y"): ("0x0E006", "16,32,64,120", "U16[FFFF85DA]", "producer/physical conversion unresolved; UWORD query compared against Y breakpoints with ×4 breakpoint transform", "RAW_RAM_QUERY; PHYSICAL_UNIT_UNRESOLVED", "18", "TARGET_CANDIDATE"),
    ("0x0A342", "X"): ("0x0DFF2", "8,16,24,40,56,80,104,128", "U8[FFFF857A]", "caller query byte from FFFF857A; WO90259 establishes a derived-state producer/lookup feedback path, not a raw sensor or physical unit", "RAW_RAM_QUERY; PHYSICAL_DOMAIN_UNRESOLVED", "19", "TARGET_CANDIDATE"),
    ("0x0A342", "Y"): ("0x0DFFA", "0,32,64,96,128,160,192,224", "U16[FFFF85DA]", "caller UWORD query; producer and physical domain unresolved", "RAW_RAM_QUERY; PHYSICAL_UNIT_UNRESOLVED", "20", "TARGET_CANDIDATE"),
    ("0x0A382", "X"): ("0x0DFF2", "8,16,24,40,56,80,104,128", "U8[FFFF857A]", "same query/path as the selected 0x0A342 alternative at shared call 0x37BF8; this placement remains source-only in the older register", "SHARED_CALLSITE_RAW_QUERY; PHYSICAL_DOMAIN_UNRESOLVED", "127", "DEFINITION_SOURCE_ONLY_NOT_IN_TARGET_EXPORT"),
    ("0x0A382", "Y"): ("0x0DFFA", "0,32,64,96,128,160,192,224", "U16[FFFF85DA]", "same query/path as the selected 0x0A342 alternative at shared call 0x37BF8; physical domain unresolved", "SHARED_CALLSITE_RAW_QUERY; PHYSICAL_UNIT_UNRESOLVED", "129", "DEFINITION_SOURCE_ONLY_NOT_IN_TARGET_EXPORT"),
    ("0x0B756", "X"): ("0x0FCFC", "96,128,160,192,224,256,288,320", "U16[FFFF85B2]", "raw UWORD query; producer and physical units unresolved", "RAW_RAM_QUERY; PHYSICAL_UNIT_UNRESOLVED", "65", "TARGET_CANDIDATE"),
    ("0x0B756", "Y"): ("0x0FD3C", "6144,8192,10240,12288,14336,18432,22528,26624", "U16[FFFF8494]", "raw UWORD query; WO90261 closes the rolling-copy/source path, but physical units remain unresolved", "RAW_RAM_QUERY; PHYSICAL_UNIT_UNRESOLVED", "66", "TARGET_CANDIDATE"),
    ("0x0B7D6", "X"): ("0x0FCFC", "96,128,160,192,224,256,288,320", "U16[FFFF85B2]", "same axis/query vector as 0x0B756; MCT-06 proves the second call re-reads the query at 0x39FF2", "SHARED_CALLSITE_RAW_QUERY; PHYSICAL_UNIT_UNRESOLVED", "139", "SOURCE_ONLY_WO_AND_XML_REFERENCE"),
    ("0x0B7D6", "Y"): ("0x0FD3C", "6144,8192,10240,12288,14336,18432,22528,26624", "U16[FFFF8494]", "same axis/query vector as 0x0B756; MCT-06 proves the second call re-reads the query at 0x39FEA", "SHARED_CALLSITE_RAW_QUERY; PHYSICAL_UNIT_UNRESOLVED", "141", "SOURCE_ONLY_WO_AND_XML_REFERENCE"),
}


def write(path: Path, fields: list[str], rows: list[dict[str,str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter="\t",lineterminator="\n",extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def main(args):
    call_rows=[]
    for c in CONSUMERS:
        # Context-engine ABI: R5 is Y / query1_R7; R6 is X / query2_stack.
        call_rows.append({
            "consumer_map":c["addr"], "call_pc":c["pc"], "routine_or_caller":f"{c['helper']}@{c['pc']}",
            "helper":c["helper"], "geometry":c["geom"], "axis1_pointer_R5_Y":c["y"], "axis2_pointer_R6_X":c["x"],
            "query1_R7":c["qy"], "query2_stack":c["qx"], "selector_or_gate":c["gate"],
            "first_result_or_sink":c["consumer"], "discovery_note":c["note"],
            "evidence_source_ids":"stage4_derived_callsite_matrix;wo70079_map_consumer_trace;wo70079_map_reader_query_register",
            "evidence_anchors":c["anchors"], "target_rom_sha256":TARGET_SHA, "listing_sha256":LST_SHA,
        })
    # Existing exact WO90232 V21 row is retained as the seventh callsite.
    call_rows.insert(0, {
        "consumer_map": "0x0A452", "call_pc": "0xAEE4C",
        "routine_or_caller": "sub_AEE10 from sub_AE5C4@0xAE6BC", "helper": "sub_22C00",
        "geometry": "8x8 UBYTE", "axis1_pointer_R5_Y": "0x0F576",
        "axis2_pointer_R6_X": "0x0F57E", "query1_R7": "U8[FFFF85A4]",
        "query2_stack": "U8[FFFF84BA]", "selector_or_gate": "generic multi-curve scheduler path",
        "first_result_or_sink": "FFFF130B then FFFF16FC/16DC/16F0 and FFFF1700",
        "discovery_note": "R5/Y=0x0F576; R6/X=0x0F57E; output remains generic scheduler intermediate",
        "evidence_source_ids": "stage4_derived_callsite_matrix;wo90232_callsite_context",
        "evidence_anchors": "WO90232 V21; pinned EL19A target reader callsite",
        "target_rom_sha256": TARGET_SHA, "listing_sha256": LST_SHA,
    })
    axis_rows=[]
    for c in CONSUMERS:
        for dim, role, axis_addr, qexpr in (
            ("Y","axis1_pointer_R5_Y",c["y"],c["qy"]),
            ("X","axis2_pointer_R6_X",c["x"],c["qx"]),
        ):
            key=(c["addr"],dim)
            addr,values,register_expr,description,display,rowid,mapclass=AXES[key]
            assert addr.upper()==axis_addr.upper(),(c["row"],dim,addr,axis_addr)
            assert register_expr.replace(" ","").lower()==qexpr.replace(" ","").lower(),(c["row"],dim,register_expr,qexpr)
            axis_rows.append({
                "map_address":c["addr"], "dimension":dim, "helper":c["helper"], "call_pc":c["pc"],
                "axis_rom_address":addr, "axis_raw_values":values, "query_ram":register_expr,
                "query_expression":register_expr, "query_producer_or_domain":description,
                "physical_display":display,
                "result_or_consumer":c["consumer"], "status":"RAW_QUERY_SOURCE_UNITS_UNRESOLVED",
                "evidence":f"WO70079 map_reader_query_register_v1.tsv row {rowid}; {c['row']} from map_consumer_trace_v1.tsv; CFG exact call proof",
                "evidence_source_ids":"stage4_derived_axis_domain_matrix;wo70079_map_consumer_trace;wo70079_map_reader_query_register",
                "target_rom_sha256":TARGET_SHA, "listing_sha256":LST_SHA,
                "source_register_row":rowid, "source_map_class":mapclass,
                "context_note":c["note"],
            })
    # The two rows below preserve the previously verified WO90232 V21 axis/query
    # context for the 0x0A452 call; no new ROM/LST trace is performed here.
    axis_rows = [
        {
            "map_address":"0x0A452","dimension":"X","helper":"sub_22C00","call_pc":"0xAEE4C",
            "axis_rom_address":"0x0F57E","axis_raw_values":"65,80,100,120,130,140,150,155",
            "query_ram":"U8[FFFF84BA]","query_expression":"direct byte query; raw-minus-50 NTC conversion, no additional reader scaling",
            "query_producer_or_domain":"ADC2_B channel 0x1B -> ROM NTC curve 0x0F406 -> U8[FFFF84C1] -> seven-byte snapshot mirror -> U8[FFFF84BA]; sensor wiring unresolved",
            "physical_display":"AN27 NTC domain; sensor assignment unresolved",
            "result_or_consumer":"result stages FFFF130B then joins generic scheduler math",
            "status":"NTC_QUERY_DOMAIN_TARGET_ARITHMETIC",
            "evidence":"LST 0xAEE2E-0xAEE4C; WO90248; WO90232 V21",
            "evidence_source_ids":"stage4_derived_axis_domain_matrix;wo90232_axis_domain_matrix",
            "target_rom_sha256":TARGET_SHA,"listing_sha256":LST_SHA,"source_register_row":"WO90232 V21",
            "source_map_class":"TARGET_CALLSITE_TRACE","context_note":"Existing exact callsite context retained unchanged from the prior Stage-4 fixture.",
        },
        {
            "map_address":"0x0A452","dimension":"Y","helper":"sub_22C00","call_pc":"0xAEE4C",
            "axis_rom_address":"0x0F576","axis_raw_values":"20,24,32,40,56,72,88,112",
            "query_ram":"U8[FFFF85A4]","query_expression":"floor(RPM/400) bucket; capped at 255 on known writer/mirror path",
            "query_producer_or_domain":"loc_3470C -> FFFF85CC -> sub_20DCE mirror; PID 0x0C cross-check",
            "physical_display":"Axis_RPM_x400_P (400 RPM/bin)",
            "result_or_consumer":"generic multi-curve scheduler result FFFF1700",
            "status":"AXIS_DOMAIN_SUPPORTED_WITH_SNAPSHOT_AND_WRITER_LIMITS",
            "evidence":"LST 0x34716-0x34798; WO90260; WO90232 V21",
            "evidence_source_ids":"stage4_derived_axis_domain_matrix;wo90232_axis_domain_matrix",
            "target_rom_sha256":TARGET_SHA,"listing_sha256":LST_SHA,"source_register_row":"WO90232 V21",
            "source_map_class":"TARGET_CALLSITE_TRACE","context_note":"Existing exact callsite context retained unchanged from the prior Stage-4 fixture.",
        },
    ] + axis_rows
    out=Path(args.out_dir)
    write(out/"lookup_callsite_matrix_v2.tsv",CALL_COLS,call_rows)
    write(out/"axis_domain_matrix_v2.tsv",AXIS_COLS,axis_rows)
    print(json.dumps({"callsite_rows":len(call_rows),"axis_domain_rows":len(axis_rows),"callsite_path":str(out/"lookup_callsite_matrix_v2.tsv"),"axis_path":str(out/"axis_domain_matrix_v2.tsv")},indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--out-dir",required=True); main(ap.parse_args())
