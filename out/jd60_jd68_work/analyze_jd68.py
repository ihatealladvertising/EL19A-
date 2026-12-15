#!/usr/bin/env python3
"""Read-only provenance and structural analysis for 23710JD68D.dat and 23710JD68E.dat (WO90291)."""

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path("/app/applet")
sys.path.insert(0, str(ROOT / "tools"))
from sh705x_rom_loader import decrypt_consult_dat_word, load_dat_bytes  # noqa: E402

BINS_ZIP = ROOT / "bins.zip"
OUT_DIR = ROOT / "out" / "jd60_jd68_work"

SEARCH_TERMS = [
    "jd68",
    "jd73",
    "1037537759",
    "1037537760",
    "537759",
    "537760",
    "edc16cp33",
    "c576",
    "d2b1",
    "af96d3fe",
    "42586f10",
    "79dfc497",
    "b4735285",
    "2a8e3d28",
    "a9123655",
]


def parse_bosch_kwp_dat(raw: bytes) -> dict:
    header = raw[:0x25]
    pos = 0x25
    frames = []
    bad_csum = 0
    bad_prefix = 0
    trailers = set()

    while pos < len(raw):
        # Expected frame length: 76 bytes (0x4C):
        # [0..5]=80 15 fc 48 34 82, [6..8]=addr24, [9]=40, [10..73]=64B data, [74..75]=trailer?, [76]? wait let's check stride!
        # Let's determine exact stride dynamically by looking for next 80 15 fc 48 34 82 or EOF.
        if raw[pos : pos + 6] != b"\x80\x15\xfc\x48\x34\x82":
            bad_prefix += 1
            break
        # Check frame length = 77 bytes:
        # 6 (hdr) + 3 (addr) + 1 (len=0x40) + 64 (data) + 2 (trailer) + 1 (csum) = 77 bytes? Wait let's inspect!
        if pos + 77 <= len(raw) and (pos + 77 == len(raw) or raw[pos + 77 : pos + 83] == b"\x80\x15\xfc\x48\x34\x82"):
            flen = 77
        elif pos + 76 <= len(raw) and (pos + 76 == len(raw) or raw[pos + 76 : pos + 82] == b"\x80\x15\xfc\x48\x34\x82"):
            flen = 76
        else:
            raise ValueError(f"Unexpected frame stride at 0x{pos:x}: {raw[pos:pos+90].hex()}")

        frame = raw[pos : pos + flen]
        addr = int.from_bytes(frame[6:9], "big")
        size_byte = frame[9]
        payload = frame[10 : 10 + size_byte]
        trailer = frame[10 + size_byte : -1]
        csum_stored = frame[-1]
        csum_calc = sum(frame[:-1]) & 0xFF
        if csum_calc != csum_stored:
            bad_csum += 1
        trailers.add(trailer.hex())
        frames.append((addr, payload, trailer))
        pos += flen

    # Build contiguous spans
    spans = []
    cur_start = None
    cur_end = None
    for addr, payload, _ in frames:
        if cur_start is None:
            cur_start = addr
            cur_end = addr + len(payload)
        elif addr == cur_end:
            cur_end += len(payload)
        else:
            spans.append((cur_start, cur_end, cur_end - cur_start))
            cur_start = addr
            cur_end = addr + len(payload)
    if cur_start is not None:
        spans.append((cur_start, cur_end, cur_end - cur_start))

    max_end = max(end for _, end, _ in spans)
    img_raw = bytearray(b"\xff" * max_end)
    for addr, payload, _ in frames:
        img_raw[addr : addr + len(payload)] = payload

    # Also build legacy Hitachi decrypted-word image (32-bit BE words, active spans vs whole image)
    img_dec_active = bytearray(b"\xff" * max_end)
    for addr, payload, _ in frames:
        dec = bytearray(len(payload))
        for i in range(0, len(payload), 4):
            w = int.from_bytes(payload[i : i + 4], "big")
            dw = decrypt_consult_dat_word(w)
            dec[i : i + 4] = dw.to_bytes(4, "big")
        img_dec_active[addr : addr + len(payload)] = dec

    img_dec_full = bytearray(len(img_raw))
    for i in range(0, len(img_raw), 4):
        w = int.from_bytes(img_raw[i : i + 4], "big")
        dw = decrypt_consult_dat_word(w)
        img_dec_full[i : i + 4] = dw.to_bytes(4, "big")

    return {
        "header_hex": header.hex(),
        "header_ascii": "".join(chr(b) if 32 <= b < 127 else "." for b in header),
        "frame_count": len(frames),
        "frame_len": flen,
        "trailer_values": sorted(trailers),
        "bad_prefix": bad_prefix,
        "bad_csum": bad_csum,
        "parsed_to_eof": pos == len(raw),
        "spans": spans,
        "total_payload_bytes": sum(s[2] for s in spans),
        "max_end": max_end,
        "img_raw": bytes(img_raw),
        "img_dec_active": bytes(img_dec_active),
        "img_dec_full": bytes(img_dec_full),
    }


def extract_ascii_hits(buf: bytes, min_len: int = 8) -> list[tuple[int, str]]:
    out = []
    for m in re.finditer(rb"[\x20-\x7e]{" + str(min_len).encode() + rb",}", buf):
        s = m.group(0).decode("ascii")
        if any(k in s.upper() for k in ("BOSCH", "EDC16", "MPC561", "1037", "JD68", "JD73", "PA_P", "C576", "D2B1", "1981")):
            out.append((m.start(), s))
    return out


def search_repo() -> dict[str, list[dict]]:
    hits = {t: [] for t in SEARCH_TERMS}
    # 1. Search workspace files (excluding huge archives/out/jd60_jd68_work)
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith(".git") or rel.startswith("out/jd60_jd68_work") or p.suffix in {".bin", ".dat", ".zip", ".pyc"}:
            continue
        if p.stat().st_size > 20 * 1024 * 1024:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        low = text.lower()
        for term in SEARCH_TERMS:
            if term in low:
                lines = []
                for idx, line in enumerate(text.splitlines(), 1):
                    if term in line.lower():
                        lines.append((idx, line[:220]))
                        if len(lines) >= 10:
                            break
                hits[term].append({"source": rel, "matches": lines})

    # 2. Search inside el19a_evidence_results_2026-12-13.zip and el19a_tools_and_workflow_2026-12-13.zip
    for zname in ("el19a_evidence_results_2026-12-13.zip", "el19a_tools_and_workflow_2026-12-13.zip"):
        zp = ROOT / zname
        if not zp.exists():
            continue
        with zipfile.ZipFile(zp) as zf:
            for info in zf.infolist():
                if info.is_dir() or info.file_size > 20 * 1024 * 1024:
                    continue
                if Path(info.filename).suffix.lower() not in {".csv", ".tsv", ".md", ".txt", ".json", ".py"}:
                    continue
                text = zf.read(info.filename).decode("utf-8", errors="ignore")
                low = text.lower()
                for term in SEARCH_TERMS:
                    if term in low:
                        lines = []
                        for idx, line in enumerate(text.splitlines(), 1):
                            if term in line.lower():
                                lines.append((idx, line[:220]))
                                if len(lines) >= 10:
                                    break
                        hits[term].append({"source": f"{zname}!{info.filename}", "matches": lines})
    return hits


def diff_images(a: bytes, b: bytes) -> list[dict]:
    assert len(a) == len(b)
    runs = []
    i = 0
    n = len(a)
    while i < n:
        if a[i] != b[i]:
            start = i
            while i < n and a[i] != b[i]:
                i += 1
            runs.append(
                {
                    "start": f"0x{start:06X}",
                    "end_excl": f"0x{i:06X}",
                    "length": i - start,
                    "jd68d_hex": a[start:i].hex()[:128],
                    "jd68e_hex": b[start:i].hex()[:128],
                    "jd68d_ascii": "".join(chr(x) if 32 <= x < 127 else "." for x in a[start:i])[:64],
                    "jd68e_ascii": "".join(chr(x) if 32 <= x < 127 else "." for x in b[start:i])[:64],
                }
            )
        else:
            i += 1
    return runs


def main():
    with zipfile.ZipFile(BINS_ZIP) as zf:
        members = [m.filename for m in zf.infolist()]
        raw_d = zf.read("23710JD68D.dat")
        raw_e = zf.read("23710JD68E.dat")
        # Also test load_dat_bytes error behavior for reproducibility
        loader_errors = {}
        for name, raw in (("23710JD68D.dat", raw_d), ("23710JD68E.dat", raw_e)):
            try:
                load_dat_bytes(raw)
                loader_errors[name] = "OK"
            except Exception as exc:
                loader_errors[name] = f"{type(exc).__name__}: {exc}"

    parsed_d = parse_bosch_kwp_dat(raw_d)
    parsed_e = parse_bosch_kwp_dat(raw_e)

    summary = {
        "bins_zip_members": members,
        "loader_errors": loader_errors,
        "variants": {},
    }

    for name, raw, parsed in (
        ("23710JD68D.dat", raw_d, parsed_d),
        ("23710JD68E.dat", raw_e, parsed_e),
    ):
        summary["variants"][name] = {
            "source_bytes": len(raw),
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "header_hex": parsed["header_hex"],
            "header_ascii": parsed["header_ascii"],
            "frame_count": parsed["frame_count"],
            "frame_len": parsed["frame_len"],
            "trailer_values": parsed["trailer_values"],
            "bad_prefix": parsed["bad_prefix"],
            "bad_csum": parsed["bad_csum"],
            "parsed_to_eof": parsed["parsed_to_eof"],
            "spans": [{"start": f"0x{s:06X}", "end_excl": f"0x{e:06X}", "length": l} for s, e, l in parsed["spans"]],
            "total_payload_bytes": parsed["total_payload_bytes"],
            "reconstructed_size": parsed["max_end"],
            "reconstructed_raw_sha256": hashlib.sha256(parsed["img_raw"]).hexdigest(),
            "reconstructed_dec_active_sha256": hashlib.sha256(parsed["img_dec_active"]).hexdigest(),
            "reconstructed_dec_full_sha256": hashlib.sha256(parsed["img_dec_full"]).hexdigest(),
            "ascii_markers": [{"offset": f"0x{off:06X}", "text": txt} for off, txt in extract_ascii_hits(parsed["img_raw"])],
        }

    # Diff JD68D vs JD68E
    runs = diff_images(parsed_d["img_raw"], parsed_e["img_raw"])
    summary["diff_jd68d_vs_jd68e"] = {
        "run_count": len(runs),
        "total_diff_bytes": sum(r["length"] for r in runs),
        "identical_bytes": parsed_d["max_end"] - sum(r["length"] for r in runs),
        "spans_with_diffs": [],
        "runs_preview": runs[:60],
        "all_runs_summary": [
            {
                "start": r["start"],
                "end_excl": r["end_excl"],
                "length": r["length"],
                "jd68d_ascii": r["jd68d_ascii"],
                "jd68e_ascii": r["jd68e_ascii"],
            }
            for r in runs
        ],
    }

    # Group diffs by KWP span
    for s, e, l in parsed_d["spans"]:
        span_diff = sum(
            max(0, min(int(r["end_excl"], 16), e) - max(int(r["start"], 16), s))
            for r in runs
        )
        summary["diff_jd68d_vs_jd68e"]["spans_with_diffs"].append(
            {
                "start": f"0x{s:06X}",
                "end_excl": f"0x{e:06X}",
                "length": l,
                "diff_bytes": span_diff,
            }
        )

    summary["repo_search"] = search_repo()

    out_path = OUT_DIR / "jd68_analysis.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote {out_path}")
    for vname, vdata in summary["variants"].items():
        print(
            vname,
            "raw_sha256=", vdata["reconstructed_raw_sha256"],
            "dec_full_sha256=", vdata["reconstructed_dec_full_sha256"],
            "frames=", vdata["frame_count"],
            "bad_csum=", vdata["bad_csum"],
            "trailers=", vdata["trailer_values"],
        )
    print(
        "Diff summary:",
        summary["diff_jd68d_vs_jd68e"]["run_count"],
        "runs,",
        summary["diff_jd68d_vs_jd68e"]["total_diff_bytes"],
        "diff bytes",
    )


if __name__ == "__main__":
    main()
