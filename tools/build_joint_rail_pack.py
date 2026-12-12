#!/usr/bin/env python3
"""
Joint 1TV1B (MR16DDT) + V6 (64811000p2_m) Loop-Partitioned EL19A Rail Bracket Pack Builder
===========================================================================================

Fuses:
  - `EVIDENCE/MR_CORPUS_A2L_XML_BIN_ANCHOR_ATLAS_V1.tsv` (374 v22 tables + V6 rail brackets)
  - `EVIDENCE/JUKE_1TV1B_DAMOS_CATALOG_V1.tsv` (7,267 1TV1B DAMOS symbols)
  - `EVIDENCE/JUKE_1TV1B_CROSS_ROM_LEADS_V1.tsv` (130 non-constant >=8B cross-ROM hits)
  - `CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json` (EL19A SH-2 call_pc & query hints)

Outputs:
  - `EVIDENCE/EL19A_JOINT_1TV1B_V6_RAIL_BRACKETS_V1.tsv`
  - `EVIDENCE/EL19A_JOINT_1TV1B_V6_WO90271_PREP_V1.md`

All external donor symbols, units, and rail bracket candidates remain strictly
`DONOR_HYPOTHESIS_ONLY` until verified in target EL19A SH-2 disassembly/consumers.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

DEFAULT_ATLAS_TSV = Path("EVIDENCE/MR_CORPUS_A2L_XML_BIN_ANCHOR_ATLAS_V1.tsv")
DEFAULT_1TV1B_CATALOG_TSV = Path("EVIDENCE/JUKE_1TV1B_DAMOS_CATALOG_V1.tsv")
DEFAULT_1TV1B_LEADS_TSV = Path("EVIDENCE/JUKE_1TV1B_CROSS_ROM_LEADS_V1.tsv")
DEFAULT_READER_JSON = Path("CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json")


def load_tsv(path: Path) -> List[dict]:
    with path.open("r", encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def extract_v6_candidate_symbols(cand_str: str) -> List[str]:
    """Extract leading `m*` Hitachi symbols from `mSYM1 (...); mSYM2 (...)` strings."""
    if not cand_str:
        return []
    out: List[str] = []
    for part in cand_str.split(";"):
        part = part.strip()
        m = re.match(r"^(m[A-Za-z0-9_]+)\b", part)
        if m:
            out.append(m.group(1))
    return out


def compute_strict_1tv1b_lis(leads: List[dict]) -> List[dict]:
    """
    Build the strictly monotonic non-_S 1TV1B <-> EL19A anchor spine across
    EL19A main calibration space (`0x08000..0x115FF`) using exact verbatim hits.
    """
    by_el: Dict[int, List[Tuple[int, int, str, str, int, int]]] = defaultdict(list)
    for r in leads:
        if not r.get("el19a_hits") or r["symbol"].endswith("_S"):
            continue
        j_ea = int(r["juke_1tv1b_ea"], 16)
        if j_ea >= 0x15D00:
            continue
        for h in r["el19a_hits"].split(";"):
            e_ea = int(h, 16)
            if 0x08000 <= e_ea < 0x11600:
                by_el[e_ea].append(
                    (
                        e_ea,
                        j_ea,
                        r["symbol"],
                        r["dims"],
                        int(r["z_bpe"]),
                        int(r["z_bytes"]),
                    )
                )

    seq: List[dict] = []
    for e_ea in sorted(by_el):
        cands = sorted(by_el[e_ea], key=lambda x: x[1])
        primary_j = cands[0][1]
        syms = "/".join(sorted({c[2] for c in cands if c[1] == primary_j}))
        seq.append(
            {
                "el_ea": e_ea,
                "juke_ea": primary_j,
                "symbol": syms,
                "dims": cands[0][3],
                "bpe": cands[0][4],
                "bytes": cands[0][5],
            }
        )

    n = len(seq)
    if n == 0:
        return []
    dp = [1] * n
    prev = [-1] * n
    for i in range(n):
        for j in range(i):
            if seq[j]["juke_ea"] < seq[i]["juke_ea"] and dp[j] + 1 > dp[i]:
                dp[i] = dp[j] + 1
                prev[i] = j

    idx = max(range(n), key=lambda i: dp[i])
    lis: List[dict] = []
    while idx != -1:
        lis.append(seq[idx])
        idx = prev[idx]
    lis.reverse()
    return lis


def _load_reader_provenance(reader_json: Path) -> Dict[int, dict]:
    """Summarize EL19A SH-2 call_pcs, helpers, and query RAM hints per table address."""
    data = json.loads(reader_json.read_text(encoding="utf-8"))
    by_addr: Dict[int, dict] = defaultdict(
        lambda: {"call_pcs": set(), "helpers": set(), "queries": set()}
    )

    for obs in data.get("observations", []):
        addr_s = obs.get("address")
        if not addr_s:
            continue
        addr = int(addr_s, 16)
        if obs.get("call_pc"):
            by_addr[addr]["call_pcs"].add(obs["call_pc"])
        if obs.get("helper_hex"):
            by_addr[addr]["helpers"].add(obs["helper_hex"])
        for axk in ("axis1_address", "axis2_address", "x_axis_address", "y_axis_address"):
            if obs.get(axk):
                by_addr[addr]["queries"].add(f"{axk}={obs[axk]}")

    for sgo in data.get("static_grid_observations", []):
        addr_s = sgo.get("address")
        if not addr_s:
            continue
        addr = int(addr_s, 16)
        axes = sgo.get("axes") or {}
        for k, v in axes.items():
            if v:
                by_addr[addr]["queries"].add(f"{k}:{v}")

    return by_addr


def classify_wo_loop(
    v22_name: str,
    el_ea: int,
    direct_sym: str,
    v6_sym: str,
    intersection_syms: Sequence[str],
    juke_cands: Sequence[str],
    v6_cands: Sequence[str],
    queries_str: str,
) -> str:
    """
    Assign a row to WO90272 (Sensors), WO90273 (Fuel), WO90274 (Spark),
    WO90275 (ETC/Torque/Airflow/IVT), or MISC_DIAG based strictly on existing
    labels, queries, or consensus donor symbols.
    """
    text_primary = " ".join([v22_name, queries_str, direct_sym, v6_sym, " ".join(intersection_syms)]).upper()
    text_all = text_primary + " " + " ".join(juke_cands[:3] + v6_cands[:3]).upper()

    # Check high-specificity addresses & keywords first (WO90274 Spark)
    if any(
        k in text_primary
        for k in (
            "IGNITION",
            "SPARK",
            "DWELL",
            "KNOCK",
            "ADVANCE",
            "RETARD",
            "MADV",
            "MKLMRT",
            "MTDWL",
            "MTRTT",
            "MTDLY",
            "MTTRARET",
            "MTRTD",
            "MPIADV",
            "MSGADV",
        )
    ) or el_ea in (0x09B2E, 0x09C2E, 0x09DAE, 0x0A0F2, 0x0A452, 0x0A652):
        return "WO90274_SPARK"

    # WO90272 Sensor Input Conditioning
    if any(
        k in text_primary
        for k in (
            "NTC",
            "COOLANT",
            "IAT",
            "AMBIENT PRESSURE",
            "BAROMETRIC",
            "BATTERY",
            "PEDAL SENSOR",
            "AN27",
            "AN31",
            "MTTWN",
            "MTRPAMB",
            "MQTBL",
            "MAF ",
            "MTTOIL",
            "ADNV",
            "MTDWLVB",
        )
    ) and "TORQUE" not in v22_name.upper():
        return "WO90272_SENSORS"

    # WO90275 ETC / Torque / Airflow / IVT
    if any(
        k in text_primary
        for k in (
            "THROTTLE",
            "ETC",
            "TVO",
            "QH0",
            "TORQUE",
            "FORCE",
            "PEDAL",
            "APOST",
            "ISC",
            "IDLE",
            "IVT",
            "CAM",
            "VTC",
            "MTTGTVO",
            "MTTQH0",
            "MTQH0",
            "MTGADNV",
            "MTTGADNV",
            "MTTFD",
            "MTAPTR",
            "MTMAXPTQ",
            "MTBAS",
            "MTSNW",
            "MTENBRTH",
            "MTRATIO",
            "MTTXNEL",
            "MTTWISC",
            "MTAIS",
            "MTISC",
            "MTTQ",
            "MTTRQ",
            "MMVT",
            "MMTFDD",
            "AJRMP",
            "0x65",
            "0x6B",
        )
    ) or (0x10080 <= el_ea <= 0x13200 and any(s in text_primary for s in ("MTT", "MTAP", "MTFD", "MTRATIO", "MTBAS", "MTTQH"))):
        return "WO90275_ETC_TORQUE_AIRFLOW_IVT"

    # WO90273 Fuel / IPW / O2 / Catalyst / Exhaust Temp
    if any(
        k in text_primary
        for k in (
            "FUEL",
            "INJECTOR",
            "PULSE",
            "LATENCY",
            "TITM",
            "LAMBDA",
            "A/F",
            "O2",
            "CATALYST",
            "CRANKING",
            "TP ",
            "MTF",
            "MTIN",
            "MTLA",
            "MTAF",
            "MTKN",
            "MTLB",
            "MTICAT",
            "MFCPTN",
            "MTSATMP",
            "MTEX",
            "MTKWCT",
            "MTTMHOS",
            "MTTVBHOS",
            "MTTNKAS",
            "MTSTNGTM",
            "KHTMAP",
        )
    ):
        return "WO90273_FUEL"

    # Secondary check on bracketed donor candidate prefixes when primary labels were generic RAW_
    if any(p in text_all for p in ("MADV", "MKLMRT", "MTDWL", "MTADV", "MTRTD")):
        return "WO90274_SPARK"
    if any(p in text_all for p in ("MTTGTVO", "MTQH0", "MTTQH0", "MTFD", "MTISC", "MTAIS", "MTBAS", "MTRATIO", "MTTQ", "MTTRQ", "MTAP")):
        return "WO90275_ETC_TORQUE_AIRFLOW_IVT"
    if any(p in text_all for p in ("MTF", "MTIN", "MTAF", "MTLA", "MTLB", "MTICAT", "MKHT", "MTEX")):
        return "WO90273_FUEL"
    if any(p in text_all for p in ("MTTWN", "MTRPAMB", "MQTBL", "MTTOIL")):
        return "WO90272_SENSORS"

    return "MISC_UNRESOLVED_DOMAIN"


def build_joint_rail_pack(
    atlas_tsv: Path = DEFAULT_ATLAS_TSV,
    catalog_tsv: Path = DEFAULT_1TV1B_CATALOG_TSV,
    leads_tsv: Path = DEFAULT_1TV1B_LEADS_TSV,
    reader_json: Path = DEFAULT_READER_JSON,
    max_juke_gap: int = 0x1000,
) -> Tuple[List[dict], List[dict], dict]:
    atlas_rows = load_tsv(atlas_tsv)
    cat_rows = load_tsv(catalog_tsv)
    lead_rows = load_tsv(leads_tsv)
    prov_by_addr = _load_reader_provenance(reader_json)

    lis = compute_strict_1tv1b_lis(lead_rows)
    lis_by_el = {item["el_ea"]: item for item in lis}

    # Index 1TV1B ROM entries >= 0x8000 sorted by z_addr (excluding _S mirrors for main rail matching)
    juke_rom_main = sorted(
        [
            r
            for r in cat_rows
            if r["mem_space"] == "ROM"
            and int(r["z_addr"], 16) >= 0x8000
            and not r["symbol"].endswith("_S")
        ],
        key=lambda r: int(r["z_addr"], 16),
    )

    # Index direct leads by EL19A target EA
    direct_by_el: Dict[int, List[dict]] = defaultdict(list)
    pearson_by_v22_addr: Dict[int, List[dict]] = defaultdict(list)
    for lr in lead_rows:
        if lr.get("el19a_hits"):
            for h in lr["el19a_hits"].split(";"):
                direct_by_el[int(h, 16)].append(lr)
        if lr.get("pearson_r") and lr.get("v22_target"):
            for part in lr["v22_target"].split("|"):
                m = re.match(r"^\s*(0x[0-9A-Fa-f]+):", part)
                if m:
                    pearson_by_v22_addr[int(m.group(1), 16)].append(lr)

    # Combine atlas rows + uncovered EL19A cal tables discovered verbatim in 1TV1B
    seen_el_addrs = {int(r["el19a_ea"], 16) for r in atlas_rows}
    extra_rows: List[dict] = []
    for lr in lead_rows:
        if lr.get("v22_status") != "UNCOVERED_EL19A_CAL":
            continue
        for h in lr["el19a_hits"].split(";"):
            ea_int = int(h, 16)
            if ea_int in seen_el_addrs or not (0x08000 <= ea_int < 0x18000):
                continue
            seen_el_addrs.add(ea_int)
            extra_rows.append(
                {
                    "el19a_ea": f"0x{ea_int:05X}",
                    "v22_name": f"UNCOVERED_IN_V22 [1TV1B_VERBATIM:{lr['symbol']}]",
                    "dims": lr["dims"],
                    "element_type": f"uint{int(lr['z_bpe']) * 8}",
                    "byte_length": lr["z_bytes"],
                    "el13a_same": "UNCHECKED",
                    "mr20_hit_count": lr["mr20_hit_count"],
                    "gtr_ols_hit": "True" if lr["gtr_hits"] else "False",
                    "v6_a2l_symbols": "",
                    "v6_a2l_addrs": "",
                    "m4r_best_symbol": "",
                    "v6_rail_bracket_left": "",
                    "v6_rail_bracket_right": "",
                    "v6_rail_gap_bytes": "",
                    "v6_rail_same_size_count": "0",
                    "v6_rail_same_size_candidates": "",
                }
            )

    combined = sorted(atlas_rows + extra_rows, key=lambda r: int(r["el19a_ea"], 16))
    packed_rows: List[dict] = []
    stats = Counter()

    for row in combined:
        el_ea = int(row["el19a_ea"], 16)
        blen = int(row["byte_length"])
        etype = row.get("element_type", "")
        bpe = 2 if "16" in etype else 1

        # Direct 1TV1B lead (prefer verbatim non-_S, then any verbatim, then Pearson >= 0.995)
        d_hits = direct_by_el.get(el_ea, [])
        d_non_s = [x for x in d_hits if not x["symbol"].endswith("_S")]
        p_hits = pearson_by_v22_addr.get(el_ea, [])
        direct_sym = ""
        direct_tier = ""
        direct_unit = ""
        if d_non_s or d_hits:
            chosen = d_non_s if d_non_s else d_hits
            direct_sym = "/".join(sorted({x["symbol"] for x in chosen}))
            direct_tier = chosen[0]["match_tier"]
            direct_unit = chosen[0]["z_unit_label"]
        elif p_hits:
            best_p = max(p_hits, key=lambda x: float(x["pearson_r"]))
            direct_sym = best_p["symbol"]
            direct_tier = f"PEARSON_{best_p['pearson_r']}"
            direct_unit = best_p["z_unit_label"]

        # Bracket inside strict 1TV1B LIS (main region < 0x11600)
        j_left_str = ""
        j_right_str = ""
        j_gap_hex = ""
        j_cands: List[dict] = []
        if el_ea not in lis_by_el and el_ea < 0x11600:
            left = max((a for a in lis if a["el_ea"] < el_ea), default=None, key=lambda a: a["el_ea"])
            right = min((a for a in lis if a["el_ea"] > el_ea), default=None, key=lambda a: a["el_ea"])
            if left and right and (right["juke_ea"] - left["juke_ea"]) <= max_juke_gap:
                j_left_str = f"{left['symbol']}@0x{left['el_ea:05X']}" if False else f"{left['symbol']} (EL19A 0x{left['el_ea']:05X} / 1TV1B 0x{left['juke_ea']:05X})"
                j_right_str = f"{right['symbol']} (EL19A 0x{right['el_ea']:05X} / 1TV1B 0x{right['juke_ea']:05X})"
                j_gap_hex = f"0x{right['juke_ea'] - left['juke_ea']:X}"
                j_cands = [
                    c
                    for c in juke_rom_main
                    if left["juke_ea"] < int(c["z_addr"], 16) < right["juke_ea"]
                    and int(c["z_bytes"]) == blen
                    and int(c["z_bpe"]) == bpe
                ]

        juke_cand_syms = [c["symbol"] for c in j_cands]
        juke_cands_fmt = "; ".join(
            f"{c['symbol']}({c['cols']}x{c['rows']},{c['z_unit_label'] or '-'})"
            for c in j_cands
        )

        v6_cand_str = row.get("v6_rail_same_size_candidates", "")
        v6_cand_syms = extract_v6_candidate_symbols(v6_cand_str)

        # Compute exact Hitachi symbol intersection between 1TV1B bracket & V6 bracket
        # Include direct/exact V6 match vs bracket intersection
        inter_syms = sorted(set(juke_cand_syms) & set(v6_cand_syms))

        prov = prov_by_addr.get(el_ea, {})
        call_pcs = ";".join(sorted(prov.get("call_pcs", ())))
        helpers = ";".join(sorted(prov.get("helpers", ())))
        queries = "; ".join(sorted(prov.get("queries", ())))

        v6_sym = row.get("v6_a2l_symbols", "")
        loop_lane = classify_wo_loop(
            v22_name=row["v22_name"],
            el_ea=el_ea,
            direct_sym=direct_sym,
            v6_sym=v6_sym,
            intersection_syms=inter_syms,
            juke_cands=juke_cand_syms,
            v6_cands=v6_cand_syms,
            queries_str=queries,
        )

        is_raw = row["v22_name"].startswith("RAW_") or row["v22_name"].startswith("UNCOVERED_IN_V22")
        stats["total_rows"] += 1
        stats[f"loop:{loop_lane}"] += 1
        if direct_sym or v6_sym:
            stats["direct_1tv1b_or_v6"] += 1
        if j_cands:
            stats["juke_bracketed"] += 1
        if 1 <= len(j_cands) <= 5:
            stats["juke_tight_1_to_5"] += 1
        if inter_syms:
            stats["intersection_1tv1b_v6"] += 1
        if is_raw and (direct_sym or inter_syms or (1 <= len(j_cands) <= 5) or (1 <= len(v6_cand_syms) <= 4)):
            stats["raw_high_leverage_narrowed"] += 1

        packed_rows.append(
            {
                "el19a_ea": row["el19a_ea"],
                "loop_lane": loop_lane,
                "v22_name": row["v22_name"],
                "is_raw_or_uncovered": "True" if is_raw else "False",
                "dims": row["dims"],
                "element_type": etype,
                "byte_length": row["byte_length"],
                "el13a_same": row.get("el13a_same", ""),
                "mr20_hit_count": row.get("mr20_hit_count", ""),
                "gtr_ols_hit": row.get("gtr_ols_hit", ""),
                "m4r_best_symbol": row.get("m4r_best_symbol", ""),
                "el19a_call_pcs": call_pcs,
                "el19a_helpers": helpers,
                "el19a_queries": queries,
                "direct_1tv1b_symbol": direct_sym,
                "direct_1tv1b_tier": direct_tier,
                "direct_1tv1b_unit": direct_unit,
                "direct_v6_symbol": v6_sym,
                "intersection_1tv1b_v6": ";".join(inter_syms),
                "juke_bracket_left": j_left_str,
                "juke_bracket_right": j_right_str,
                "juke_bracket_gap": j_gap_hex,
                "juke_cand_count": len(j_cands),
                "juke_cands": juke_cands_fmt,
                "v6_cand_count": row.get("v6_rail_same_size_count") or "0",
                "v6_cands": v6_cand_str,
                "evidence_tier": "DONOR_HYPOTHESIS_ONLY",
            }
        )

    return packed_rows, lis, dict(stats)


def write_joint_tsv(rows: List[dict], path: Path) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter="\t")
        w.writeheader()
        w.writerows(rows)


def write_prep_md(
    rows: List[dict],
    lis: List[dict],
    stats: dict,
    cat_tsv: Path,
    out_md: Path,
) -> None:
    cat_rows = load_tsv(cat_tsv)
    # Summarize 1TV1B 0x08200..0x09800 1-byte scalar/flag prefix layout for scalar/flag WO checks
    scalar_prefixes = Counter(
        r["symbol"][:4]
        for r in cat_rows
        if r["mem_space"] == "ROM" and 0x08200 <= int(r["z_addr"], 16) < 0x09800
    )

    inter_rows = [r for r in rows if r["intersection_1tv1b_v6"]]
    raw_narrowed = [
        r
        for r in rows
        if r["is_raw_or_uncovered"] == "True"
        and (
            r["direct_1tv1b_symbol"]
            or r["intersection_1tv1b_v6"]
            or (1 <= int(r["juke_cand_count"] or 0) <= 4)
            or (1 <= int(r["v6_cand_count"] or 0) <= 2)
        )
    ]

    lines = [
        "# EL19A Joint `1TV1B + V6` Rail Bracket Pack for `WO90271–WO90275` (v1)",
        "",
        "**Evidence Rule:** All `1TV1B`, `V6`, `MR20`, `M4R`, and `1JF51A` symbols/units/brackets below are strictly **`DONOR_HYPOTHESIS_ONLY`** until verified against `EL19A` SH-2 callers, query RAM, arithmetic, and output sinks in `WO90272–WO90275`.",
        "",
        "## 1. Joint Calibration Coverage Summary (`385` Rows = `374` `v22` + `11` Uncovered `1TV1B` Cal Leads)",
        f"- **Strict Monotonic `1TV1B ↔ EL19A` Verbatim LIS Spine:** `{len(lis)}` anchors spanning `0x0AC62..0x1109A` (paired with the earlier `34`-point V6 LIS).",
        f"- **Direct External Hitachi Anchor (`1TV1B` verbatim/`r>=0.995` or `V6`):** **{stats.get('direct_1tv1b_or_v6', 0)}** rows",
        f"- **Tight `1TV1B` Monotonic Bracket (`gap <= 0x1000`):** **{stats.get('juke_bracketed', 0)}** rows (**{stats.get('juke_tight_1_to_5', 0)}** narrowed to `1–5` same-width `1TV1B` tables)",
        f"- **Exact Double-Confirmed Intersection (`1TV1B ∩ V6`):** **{stats.get('intersection_1tv1b_v6', 0)}** tables collapse directly onto shared Hitachi `m*` symbol(s)",
        f"- **High-Leverage Narrowed Raw/Uncovered Targets:** **{stats.get('raw_high_leverage_narrowed', 0)}** targets ready for immediate `WO90272–WO90275` falsification",
        "",
        "## 2. Exact `1TV1B ∩ V6` Double-Confirmed Consensus Leads",
        "| `EL19A` EA | Loop | Size | `EL13A` Same | `EL19A` Caller/Query | `1TV1B ∩ V6` Symbol(s) | Current `v22` Name |",
        "|---|---|---:|:---:|---|---|---|",
    ]
    for r in inter_rows:
        cq = r["el19a_call_pcs"] or r["el19a_queries"][:48]
        lines.append(
            f"| `{r['el19a_ea']}` | `{r['loop_lane']}` | `{r['dims']}` ({r['byte_length']}B) | `{r['el13a_same']}` | `{cq}` | **`{r['intersection_1tv1b_v6']}`** | `{r['v22_name'][:52]}` |"
        )

    for lane_title, lane_id in [
        ("WO90272 — Sensor Conditioning & Linearization Targets", "WO90272_SENSORS"),
        ("WO90273 — Fuel, IPW, O2 & Catalyst Targets", "WO90273_FUEL"),
        ("WO90274 — Spark Advance, Knock & Dwell Targets", "WO90274_SPARK"),
        ("WO90275 — ETC, Torque, Airflow & IVT Targets", "WO90275_ETC_TORQUE_AIRFLOW_IVT"),
    ]:
        lane_rows = [r for r in raw_narrowed if r["loop_lane"] == lane_id]
        lines += [
            "",
            f"## 3. {lane_title} (`{len(lane_rows)}` High-Leverage Narrowed Raw/Uncovered Targets)",
            "| `EL19A` EA | Size | `EL13A` | `MR20` | `EL19A` Callers/Queries | Primary Hypothesis (`Direct` / `1TV1B∩V6` / Tight `1TV1B` or `V6`) |",
            "|---|---:|:---:|:---:|---|---|",
        ]
        for r in lane_rows[:35]:
            cq = "; ".join(x for x in (r["el19a_call_pcs"], r["el19a_queries"]) if x)[:64]
            hyp_parts = []
            if r["direct_1tv1b_symbol"]:
                hyp_parts.append(f"DIRECT:{r['direct_1tv1b_symbol']}({r['direct_1tv1b_tier']},{r['direct_1tv1b_unit']})")
            if r["intersection_1tv1b_v6"]:
                hyp_parts.append(f"1TV1B∩V6:{r['intersection_1tv1b_v6']}")
            if r["juke_cands"] and int(r["juke_cand_count"] or 0) <= 4:
                hyp_parts.append(f"1TV1B[{r['juke_cand_count']}]:{r['juke_cands'][:80]}")
            if r["v6_cands"] and int(r["v6_cand_count"] or 0) <= 2:
                hyp_parts.append(f"V6[{r['v6_cand_count']}]:{r['v6_cands'][:80]}")
            hyp = " | ".join(hyp_parts)
            lines.append(
                f"| `{r['el19a_ea']}` | `{r['dims']}` ({r['byte_length']}B) | `{r['el13a_same']}` | `{r['mr20_hit_count']}` | `{cq}` | `{hyp}` |"
            )

    top_prefixes = ", ".join(f"`{k}` ({v})" for k, v in scalar_prefixes.most_common(12))
    lines += [
        "",
        "## 4. `0x08200–0x097FF` Scalar & Flag Linker Architecture (`1TV1B` Reference)",
        "- Hitachi packs 1-byte scalars/flags ahead of the 2D/1D table rails (`1TV1B` `0x08200..0x09800`) in alphabetical module-prefix order.",
        f"- **Densest `1TV1B` scalar/flag module prefixes in `0x08200..0x097FF`:** {top_prefixes}.",
        "- **Actionable rule for ChatGPT (`WO90271–WO90275`):** Use `EL19A_JOINT_1TV1B_V6_RAIL_BRACKETS_V1.tsv` sorted by `el19a_ea` (remembering Hitachi emits `1TV1B` candidates in alphabetical `m*` order within every `[L..R]` bracket!) and verify each candidate directly at the listed `el19a_call_pcs` / `el19a_queries` in SH-2.",
    ]

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Joint 1TV1B + V6 Loop-Partitioned EL19A Rail Bracket Pack.")
    ap.add_argument("--atlas", default=str(DEFAULT_ATLAS_TSV))
    ap.add_argument("--catalog", default=str(DEFAULT_1TV1B_CATALOG_TSV))
    ap.add_argument("--leads", default=str(DEFAULT_1TV1B_LEADS_TSV))
    ap.add_argument("--reader-json", default=str(DEFAULT_READER_JSON))
    ap.add_argument("--out-tsv", default="EVIDENCE/EL19A_JOINT_1TV1B_V6_RAIL_BRACKETS_V1.tsv")
    ap.add_argument("--out-md", default="EVIDENCE/EL19A_JOINT_1TV1B_V6_WO90271_PREP_V1.md")
    args = ap.parse_args()

    rows, lis, stats = build_joint_rail_pack(
        atlas_tsv=Path(args.atlas),
        catalog_tsv=Path(args.catalog),
        leads_tsv=Path(args.leads),
        reader_json=Path(args.reader_json),
    )
    write_joint_tsv(rows, Path(args.out_tsv))
    write_prep_md(rows, lis, stats, Path(args.catalog), Path(args.out_md))
    print(f"Built joint rail pack: {len(rows)} rows, {len(lis)} strict 1TV1B LIS anchors. Stats={stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
