#!/usr/bin/env python3
"""EL19A f501 live probe CLI: GREEN (read-only) and YELLOW (gated) only.

Safety defaults:
  * No hardware is opened unless --live is given.
  * Yellow live runs also need --confirm-yellow.
  * The script never sends red-stage frames (34/36/37/BF/34 83/0x4B34).
  * Reuses the WO90386 reader transport for SID 0x23 reads and exchange.

Commands:
  plan                 print green reads, yellow steps and red exclusions
  green [--live]       read-only RAM/ROM snapshot (and optional RAM pointer scan)
  yellow [--live --confirm-yellow]  gated probes; see --help
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from el19a_flash import live_probe, reader_adapter  # noqa: E402

WORKTREE = HERE.parent
DEFAULT_LOG_DIR = WORKTREE / "EVIDENCE" / "EL19A_LIVE_PROBE_LOGS"


def _default_log_path(mode):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return DEFAULT_LOG_DIR / ("%s_%s.json" % (mode, stamp))


def _write_log(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def _open_live(args):
    """Open WO90386 reader transport and return (transport, read_memory)."""
    module = reader_adapter.load_reader_module(args.reader)
    cm = reader_adapter.open_reader_transport(args.reader, args.dll)
    transport = cm.__enter__()

    def read_memory(address, length):
        return bytes(module.read_memory(transport.tp, address, length))

    return cm, transport, read_memory


def _close_live(cm):
    try:
        cm.__exit__(None, None, None)
    except Exception:
        pass


def cmd_plan(args):
    print(json.dumps(live_probe.yellow_preview(), indent=2))
    return 0


def cmd_green(args):
    if not args.live:
        preview = {
            "mode": "OFFLINE preview (no reader opened)",
            "command": "green",
            "reads": [{"name": n, "address": "0x%08X" % a, "size": s, "label": lbl}
                      for n, a, s, _g, lbl in live_probe.GREEN_READS],
            "scan_windows": [["0x%08X" % s, "0x%08X" % e, lbl]
                             for s, e, lbl in live_probe.SCAN_WINDOWS]
            if args.scan_ram else [],
            "note": "Pass --live to open the WO90386 reader transport.",
        }
        print(json.dumps(preview, indent=2))
        return 0
    log = []
    try:
        cm, transport, read_memory = _open_live(args)
    except Exception as exc:
        print("LIVE OPEN FAILED: %s" % exc, file=sys.stderr)
        return 2
    try:
        report = live_probe.run_green(read_memory, scan_ram=args.scan_ram, log=log)
        report = dict(report)
        report["timestamp"] = datetime.now(timezone.utc).isoformat()
        report["log"] = log
    finally:
        _close_live(cm)
    path = Path(args.log) if args.log else _default_log_path("green")
    _write_log(path, report)
    summary = {"ok": report["ok"], "errors": report["errors"],
               "decoded": report["decoded"], "ram_scans": report.get("ram_scans"),
               "log_path": str(path)}
    print(json.dumps(summary, indent=2))
    return 0 if report["ok"] else 1


def cmd_yellow(args):
    if not args.live:
        preview = {
            "mode": "OFFLINE preview (no reader opened)",
            "command": "yellow",
            "steps": live_probe.YELLOW_PLAN,
            "options": {"with_key": args.with_key, "arm_gate": args.arm_gate,
                        "probe_unestablished": args.probe_unestablished,
                        "crc": args.crc},
            "red_tests": live_probe.RED_TESTS,
            "note": "Pass --live --confirm-yellow to run gated yellow probes.",
        }
        print(json.dumps(preview, indent=2))
        return 0
    if not args.confirm_yellow:
        print("REFUSED: live yellow run needs --confirm-yellow.", file=sys.stderr)
        return 2
    log = []
    try:
        cm, transport, read_memory = _open_live(args)
    except Exception as exc:
        print("LIVE OPEN FAILED: %s" % exc, file=sys.stderr)
        return 2
    try:
        result = live_probe.run_yellow(
            transport.exchange, read_memory,
            crc=args.crc, with_key=args.with_key, arm_gate=args.arm_gate,
            probe_unestablished=args.probe_unestablished,
            timeout_ms=args.timeout_ms, gate_settle_s=args.gate_settle_s,
            log=log)
        result = dict(result)
        result["timestamp"] = datetime.now(timezone.utc).isoformat()
    finally:
        _close_live(cm)
    path = Path(args.log) if args.log else _default_log_path("yellow")
    _write_log(path, result)
    summary = {k: result.get(k) for k in
               ("ok", "stopped", "stop_reason", "timestamp")}
    summary["steps"] = result.get("steps")
    summary["final"] = result.get("final", {}).get("decoded") if result.get("final") else None
    summary["log_path"] = str(path)
    print(json.dumps(summary, indent=2))
    return 0 if result["ok"] else 1


def _add_live_args(p):
    p.add_argument("--live", action="store_true", help="open WO90386 reader transport")
    p.add_argument("--reader", default=None, help="path to WO90386 rom_reader.py")
    p.add_argument("--dll", default=None, help="optional J2534 DLL override")
    p.add_argument("--log", default=None, help="JSON log output path")
    p.add_argument("--timeout-ms", type=int, default=1500, help="exchange timeout in ms")


def main(argv=None):
    ap = argparse.ArgumentParser(description="EL19A f501 green/yellow live probes")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("plan", help="print green reads, yellow steps and red exclusions").set_defaults(
        fn=cmd_plan)

    p = sub.add_parser("green", help="read-only RAM/ROM snapshot")
    _add_live_args(p)
    p.add_argument("--scan-ram", action="store_true",
                   help="scan RAM windows for a 0x00004B34 pointer (slow)")
    p.set_defaults(fn=cmd_green)

    p = sub.add_parser("yellow", help="gated yellow probes")
    _add_live_args(p)
    p.add_argument("--confirm-yellow", action="store_true",
                   help="required with --live to confirm the gated yellow probes")
    p.add_argument("--with-key", dest="with_key", action="store_true", default=True,
                   help="send one 27 02 key after 27 01 (default: on)")
    p.add_argument("--no-key", dest="with_key", action="store_false",
                   help="skip the 27 02 key step")
    p.add_argument("--arm-gate", action="store_true",
                   help="also send 31 82 00 to arm and observe the digest gate")
    p.add_argument("--probe-unestablished", action="store_true",
                   help="also send single negative probes 10 85 and 31 81 (last steps)")
    p.add_argument("--no-crc", dest="crc", action="store_false", default=True,
                   help="do not append ~CRC16 little-endian to outgoing frames")
    p.add_argument("--gate-settle-s", type=float, default=0.5,
                   help="wait after 31 82 00 before read-back snapshot")
    p.set_defaults(fn=cmd_yellow)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
