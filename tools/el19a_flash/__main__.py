"""CLI for the EL19A flash foundation modules (offline / planning only)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import ncs_codec, reader_adapter, rom_image, transfer_block, workflow


def _read(path):
    return Path(path).read_bytes()


class MockTransport:
    """Offline scripted transport for workflow tests and simulation mode."""

    def __init__(self, image):
        self.image = bytes(image)
        self.last_request = None

    def exchange(self, request, timeout_ms=1000):
        self.last_request = bytes(request)
        req = self.last_request
        if not req:
            return None
        sid = req[0]
        if sid == 0x10:
            if req[:2] == b"\x10\x85":
                return b"\x50\x85"
            if req[:2] == b"\x10\xFB":
                return b"\x50\xFB"
            return bytes((0x7F, sid, 0x12))
        if sid == 0x27:
            if req[:2] == b"\x27\x81":
                return b"\x67\x81\x11\x22\x33\x44"
            if req[:2] == b"\x27\x82":
                return b"\x67\x82"
            return bytes((0x7F, sid, 0x12))
        if sid == 0x31:
            if req[:2] == b"\x31\x81":
                return b"\x71\x81\x00\x02"
            if req[:2] == b"\x31\x82":
                return b"\x71\x82\x00\x02"
            return bytes((0x7F, sid, 0x12))
        if sid == 0x34:
            return b"\x74\x82\x00\x02"
        if sid == 0x23:
            return b"\x63"
        return bytes((0x7F, sid, 0x11))


def _cmd_inspect(args):
    rep = rom_image.validate_image(_read(args.image), path=args.image)
    print(json.dumps(rep, indent=2))
    return 0 if rep["complete"] else 2


def _cmd_compare(args):
    rep = rom_image.compare_images(_read(args.reference), _read(args.candidate))
    print(json.dumps(rep, indent=2))
    return 0 if rep.get("same_size") else 2


def _cmd_readback(args):
    rep = rom_image.verify_readback(_read(args.intended), _read(args.readback))
    print(json.dumps(rep, indent=2))
    return 0 if rep["verified"] else 2


def _cmd_transfer_preview(args):
    image = _read(args.image)
    scode = int(args.scode, 16) if args.scode else None
    seq = transfer_block.build_transfer_sequence(image, scode=scode)
    summary = {
        "dialect": "RomRaider TestJ2534NCS reference transfer dialect",
        "f501_compatible": False,
        "note": "Reference format only; NOT established as an f501 transfer handler.",
        "blocks": len(seq),
        "first_address": "0x%06X" % seq[0][0],
        "last_address": "0x%06X" % seq[-1][0],
        "frame_size": len(seq[0][1]),
        "first_frame_hex": seq[0][1].hex().upper(),
        "last_frame_hex": seq[-1][1].hex().upper(),
        "finalize_frame_hex": transfer_block.build_finalize_block().hex().upper(),
        "scode_used": "0x%08X" % (scode if scode is not None
                                   else transfer_block.scode_from_image(image)),
    }
    print(json.dumps(summary, indent=2))
    if args.out:
        Path(args.out).write_bytes(seq[0][1])
    return 0


def _cmd_plan(args):
    wf = workflow.Workflow()
    print(json.dumps({
        "target": "EL19A / VERSA f501",
        "mode": "planning (non-destructive)",
        "capabilities": wf.capability_report(),
        "stages": wf.plan(),
        "service_table_note": workflow.SERVICE_TABLE_NOTE,
        "image": (rom_image.validate_image(_read(args.image), path=args.image)
                  if args.image else None),
        "reader_artifact": str(reader_adapter.find_reader_artifact()) if args.reader_available else None,
    }, indent=2))
    return 0


def _cmd_simulate(args):
    image = _read(args.image)
    scode = int(args.scode, 16) if args.scode else None
    wf = workflow.Workflow(MockTransport(image), simulation=True,
                           simulation_override_unverified=True)
    key = bytes.fromhex(args.key) if args.key else b"\x00\x00\x00\x00"
    readback = _read(args.readback) if args.readback else image
    results = {}
    results["validate_image"] = wf.validate_image(image, path=args.image)
    results["identify_target"] = wf.identify_target()
    results["programming_session"] = wf.programming_session().hex().upper()
    results["security_authorization"] = wf.security_authorization(key=key).hex().upper()
    results["erase"] = wf.erase().hex().upper()
    results["transfer"] = wf.transfer(scode=scode)
    results["ecu_verification"] = wf.ecu_verification().hex().upper()
    results["finalization"] = wf.finalization().hex().upper()
    results["readback_comparison"] = wf.readback_comparison(readback)
    print(json.dumps({
        "mode": "simulation with mock transport (NOT live, NOT f501 programming proof)",
        "last_completed_stage": workflow.STAGE_NAMES[wf.last_completed_stage],
        "blocks_sent": results["transfer"]["blocks"],
        "last_transfer_address": "0x%06X" % results["transfer"]["last_address"],
        "readback_verified": results["readback_comparison"]["verified"],
        "aborted": wf.aborted,
    }, indent=2))
    return 0


def _cmd_reader_info(args):
    path = reader_adapter.find_reader_artifact(args.reader)
    module = reader_adapter.load_reader_module(path)
    print(json.dumps({
        "reader_artifact": str(path),
        "dll_path_from_reader": str(module.DLL_PATH),
        "transport_class": module.J2534Transport.__name__,
        "has_read_memory": hasattr(module, "read_memory"),
        "dll_loaded": False,
    }, indent=2))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="EL19A flash foundation modules (offline)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("inspect", help="validate one ROM image")
    p.add_argument("image")
    p.set_defaults(fn=_cmd_inspect)

    p = sub.add_parser("compare", help="compare candidate against reference image")
    p.add_argument("reference")
    p.add_argument("candidate")
    p.set_defaults(fn=_cmd_compare)

    p = sub.add_parser("readback", help="verify read-back against intended image")
    p.add_argument("intended")
    p.add_argument("readback")
    p.set_defaults(fn=_cmd_readback)

    p = sub.add_parser("transfer-preview", help="preview RomRaider reference transfer blocks")
    p.add_argument("image")
    p.add_argument("--scode", default=None, help="explicit SCode hex (default: image 0x5FE0)")
    p.add_argument("--out", default=None, help="optional file for the first transfer frame")
    p.set_defaults(fn=_cmd_transfer_preview)

    p = sub.add_parser("plan", help="print f501 capability boundary and stage plan")
    p.add_argument("--image", default=None)
    p.add_argument("--reader-available", action="store_true")
    p.set_defaults(fn=_cmd_plan)

    p = sub.add_parser("simulate", help="run workflow with a mock transport")
    p.add_argument("--image", required=True)
    p.add_argument("--scode", default=None)
    p.add_argument("--key", default=None, help="4-byte hex key for simulation only")
    p.add_argument("--readback", default=None, help="read-back image (default: image)")
    p.set_defaults(fn=_cmd_simulate)

    p = sub.add_parser("reader-info", help="locate and inspect the WO90386 reader artifact")
    p.add_argument("--reader", default=None)
    p.set_defaults(fn=_cmd_reader_info)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
