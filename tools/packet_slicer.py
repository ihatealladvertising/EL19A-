#!/usr/bin/env python3
"""On-demand <=8KB ChatGPT micro-packet slicer for WO90271-WO90275.

Writes ephemeral packets into gitignored `LOCAL_PACKETS/` (never creating
thousands of tracked repository files) so lowered-reasoning ChatGPT and
local workers can process one bounded sub-claim per turn without hitting
workspace or context ceilings.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_V22_JOIN = ROOT / "EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv"
DEFAULT_MR20_LINKED = ROOT / "EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv"
DEFAULT_OUT_DIR = ROOT / "LOCAL_PACKETS"
ARCHIVE_EVIDENCE_ZIP = ROOT / "el19a_evidence_results_2026-12-13.zip"
ARCHIVE_V22_JOIN_MEMBER = "EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv"
REQUIRED_V22_JOIN_COLS = frozenset({
    "table_addr",
    "v22_category",
    "el19a_el13a_differs",
    "query_resolved_flag",
})


def load_v22_join_rows(v22_join_path: Path = DEFAULT_V22_JOIN) -> Tuple[List[dict], bytes]:
    """Load V22 CFG query/sink join rows, validating schema and recovering archived default if overwritten."""
    raw_bytes = v22_join_path.read_bytes()
    reader = csv.DictReader(io.StringIO(raw_bytes.decode("utf-8")), delimiter="\t")
    fields = set(reader.fieldnames or ())
    if REQUIRED_V22_JOIN_COLS.issubset(fields):
        return list(reader), raw_bytes

    if v22_join_path.resolve() == DEFAULT_V22_JOIN.resolve() and ARCHIVE_EVIDENCE_ZIP.exists():
        with zipfile.ZipFile(ARCHIVE_EVIDENCE_ZIP) as zf:
            if ARCHIVE_V22_JOIN_MEMBER in zf.namelist():
                z_raw = zf.read(ARCHIVE_V22_JOIN_MEMBER)
                z_reader = csv.DictReader(io.StringIO(z_raw.decode("utf-8")), delimiter="\t")
                z_fields = set(z_reader.fieldnames or ())
                if REQUIRED_V22_JOIN_COLS.issubset(z_fields):
                    return list(z_reader), z_raw

    missing = sorted(REQUIRED_V22_JOIN_COLS - fields)
    raise ValueError(
        f"V22 CFG join TSV {v22_join_path} is missing required columns {missing} "
        f"(found columns: {sorted(fields)})"
    )


def classify_wo_loop(row: dict) -> str:
    """Assign an EL19A V22 table row to its primary signal-path work order."""
    blob = " ".join([
        row.get("table_addr", ""),
        row.get("v22_name", ""),
        row.get("v22_category", ""),
        row.get("query1_rams", ""),
        row.get("query2_rams", ""),
        row.get("post_call_stores", ""),
    ]).upper()

    if any(k in blob for k in ("NTC", "SENSOR", "COOLANT", "TEMP", "AN27", "IAT", "0X0F406", "0X0E9BC", "FFFF84B8", "FFFF84BA", "FFFF84BF", "FFFF84C1", "FFFF84BC", "FFFF99A4")):
        return "WO90272"
    if any(k in blob for k in ("FUEL", "PULSEWIDTH", "REV LIMITER", "TRANSIENT CORRECTION", "0X0AC62", "0X0ACE2", "0X0ACA2", "0X0AD22", "FFFF8494", "FFFF119C", "FFFF1D66", "FFFF126E")):
        return "WO90273"
    if any(k in blob for k in ("IGNITION", "KNOCK", "SPARK", "DWELL", "0X09C2E", "0X09DAE", "0X09B2E", "FFFF85CB", "FFFF1324", "FFFF1992")):
        return "WO90274"
    if any(k in blob for k in ("THROTTLE", "AIRFLOW", "PEDAL", "TORQUE", "IDLE", "DASHPOT", "VEHICLE SPEED", "BAROMETRIC", "0X0FEE0", "0X10206", "0X104EC", "0X10954", "0X10AF4", "0X10ECA", "0X1109A", "FFFF345E", "FFFF84EA", "FFFF854A", "FFFF1000")):
        return "WO90275"
    return "WO90271"


def format_packet(
    wo_id: str,
    batch_num: int,
    total_batches: int,
    v22_rows: List[dict],
    donor_by_addr: Dict[str, List[dict]],
) -> str:
    lines = [
        f"# {wo_id} Micro-Packet {batch_num}/{total_batches} (`RECORD_ONLY`, <=8KB)",
        "",
        "Adjudicate ONLY these EL19A tables + exact-payload MR18/MR20 SH-2 CFG counterparts. Do NOT scan large repo files.",
        "Keep `is_target_proof=false` for all donor rows; cite exact PC/RAM/SHA.",
        "",
        "| Table | Type | EL13A Diff | EL19A Query RAMs | EL19A Post-Call Stores | MR20 Exact CFG Hits | V22 Label |",
        "|---|---|---|---|---|---|---|",
    ]
    addrs = []
    for r in v22_rows:
        t = r["table_addr"]
        addrs.append(t)
        q = (r.get("query1_rams") or r.get("query1_exprs") or "—")[:42]
        if r.get("query2_rams"):
            q = f"{q}; Q2:{r['query2_rams']}"[:46]
        s = (r.get("post_call_stores") or "—")[:42]
        mr20 = r.get("mr20_exact_cfg_table_roms") or r.get("mr20_exact_cfg_axis_roms") or "—"
        lines.append(
            f"| `{t}` | `{r.get('v22_type', '')}` | `{r.get('el19a_el13a_differs', '')}` | "
            f"`{q}` | `{s}` | `{mr20}` | {r.get('v22_name', '')[:55]} |"
        )

    lines += [
        "",
        "## Linked Donor SH-2 CFG Callsites (MR18/MR20)",
        "| Target V22 | Donor ROM | Donor Call | Donor Table | Donor Query RAMs | Donor Post-Call Stores |",
        "|---|---|---|---|---|---|",
    ]
    for a in addrs:
        for d in donor_by_addr.get(a, []):
            dq = d.get("donor_query1_ram") or d.get("donor_query1_expr") or "—"
            if d.get("donor_query2_ram"):
                dq = f"{dq}; Q2:{d['donor_query2_ram']}"
            ds = d.get("donor_post_call_stores") or "—"
            lines.append(
                f"| `{a}` | `{d['rom_id']}` | `{d['call_pc']}` | `{d['table_addr']}` | `{dq[:36]}` | `{ds[:36]}` |"
            )

    return "\n".join(lines) + "\n"


def _dedup_donor_map(mr20_linked_path: Path) -> Dict[str, List[dict]]:
    donor_by_addr: Dict[str, List[dict]] = defaultdict(list)
    seen_per_addr: Dict[str, set] = defaultdict(set)
    if mr20_linked_path.exists():
        with mr20_linked_path.open(encoding="utf-8", newline="") as f:
            for d in csv.DictReader(f, delimiter="\t"):
                for a in (d.get("matched_el19a_v22_addrs") or "").split(";"):
                    a = a.strip()
                    if not a:
                        continue
                    key = (d["rom_id"], d["call_pc"], d["table_addr"])
                    if key not in seen_per_addr[a]:
                        seen_per_addr[a].add(key)
                        donor_by_addr[a].append(d)
    return donor_by_addr


def build_packets(
    *,
    v22_join_path: Path = DEFAULT_V22_JOIN,
    mr20_linked_path: Path = DEFAULT_MR20_LINKED,
    out_dir: Path = DEFAULT_OUT_DIR,
    max_bytes: int = 7800,
    wo_filter: Optional[str] = None,
) -> dict:
    v22_rows, _ = load_v22_join_rows(v22_join_path)

    donor_by_addr = _dedup_donor_map(mr20_linked_path)

    # Prioritize rows with resolved query/sink or MR20 hits first, skip pure constant-fill unless diff
    by_wo: Dict[str, List[dict]] = defaultdict(list)
    for r in v22_rows:
        if "Constant Surfaces" in (r.get("v22_category") or "") and r.get("el19a_el13a_differs") != "true":
            continue
        if r.get("query_resolved_flag") != "true" and not r.get("mr20_exact_cfg_table_roms"):
            continue
        wo = classify_wo_loop(r)
        if wo_filter and wo != wo_filter.upper():
            continue
        by_wo[wo].append(r)

    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("WO9027*_PACKET_*.md"):
        old.unlink()

    manifest: Dict[str, List[dict]] = {}
    for wo, rows in sorted(by_wo.items()):
        # Each unit is (table_rows, partial_donor_map) guaranteed <= max_bytes
        units: List[tuple[List[dict], Dict[str, List[dict]]]] = []
        cur_rows: List[dict] = []
        cur_donors: Dict[str, List[dict]] = defaultdict(list)

        for r in rows:
            taddr = r["table_addr"]
            dlist = donor_by_addr.get(taddr, [])
            # Check if adding full table + its donors fits in current packet
            trial_rows = cur_rows + [r]
            trial_donors = {**cur_donors, taddr: dlist}
            if cur_rows and len(format_packet(wo, 99, 99, trial_rows, trial_donors).encode("utf-8")) <= max_bytes:
                cur_rows = trial_rows
                cur_donors[taddr] = dlist
                continue

            if cur_rows:
                units.append((cur_rows, dict(cur_donors)))
                cur_rows = []
                cur_donors = defaultdict(list)

            # Single table: check if it fits with all donors; otherwise slice its donor rows
            if len(format_packet(wo, 99, 99, [r], {taddr: dlist}).encode("utf-8")) <= max_bytes:
                cur_rows = [r]
                cur_donors[taddr] = dlist
            else:
                sub_d: List[dict] = []
                for d in dlist:
                    cand = sub_d + [d]
                    if sub_d and len(format_packet(wo, 99, 99, [r], {taddr: cand}).encode("utf-8")) > max_bytes:
                        units.append(([r], {taddr: sub_d}))
                        sub_d = [d]
                    else:
                        sub_d = cand
                if sub_d:
                    units.append(([r], {taddr: sub_d}))

        if cur_rows:
            units.append((cur_rows, dict(cur_donors)))

        manifest[wo] = []
        for idx, (ch_rows, ch_donors) in enumerate(units, start=1):
            p = out_dir / f"{wo}_PACKET_{idx:02d}.md"
            content = format_packet(wo, idx, len(units), ch_rows, ch_donors)
            p.write_text(content, encoding="utf-8")
            manifest[wo].append({
                "file": p.name,
                "bytes": len(content.encode("utf-8")),
                "tables": len(ch_rows),
            })

    index_lines = [
        "# Ephemeral ChatGPT Micro-Packet Index (`LOCAL_PACKETS/`)",
        "",
        "Gitignored on-demand slices (`<= 8 KB` each). Feed ONE packet per ChatGPT turn.",
        "",
        "| WO | Packets | Tables Covered | Sample Packet |",
        "|---|---:|---:|---|",
    ]
    for wo, items in sorted(manifest.items()):
        tot_t = sum(x["tables"] for x in items)
        sample = items[0]["file"] if items else "—"
        index_lines.append(f"| `{wo}` | {len(items)} | {tot_t} | `{sample}` |")
    (out_dir / "INDEX.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")

    return {
        "out_dir": str(out_dir),
        "wo_packet_counts": {k: len(v) for k, v in manifest.items()},
        "total_packets": sum(len(v) for v in manifest.values()),
        "max_packet_bytes": max((x["bytes"] for v in manifest.values() for x in v), default=0),
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Slice EL19A/MR20 CFG bridge TSVs into <=8KB ChatGPT packets")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--max-bytes", type=int, default=7800)
    ap.add_argument("--wo", default=None, help="Filter single WO (e.g. WO90273)")
    args = ap.parse_args(argv)
    print(json.dumps(build_packets(out_dir=args.out_dir, max_bytes=args.max_bytes, wo_filter=args.wo), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
