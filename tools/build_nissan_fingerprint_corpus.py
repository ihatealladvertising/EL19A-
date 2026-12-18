#!/usr/bin/env python3
"""Build a compact, federated query index from verified Nissan fingerprint sources."""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.nissan_fingerprint_corpus import build_fingerprint_corpus_index


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--out", default="out/nissan_fingerprint_corpus_index_v1.json.gz")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    output = Path(args.out)
    if not output.is_absolute():
        output = root / output
    index = build_fingerprint_corpus_index(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(index, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("utf-8")
    with output.open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, compresslevel=6, mtime=0) as gz:
            gz.write(payload)
    print(json.dumps({
        "path": str(output),
        "schema": index["schema"],
        "partition_summaries": {
            name: {
                "observations": part["observation_count"],
                "distinct_decoded_roms": part["distinct_decoded_rom_count"],
                "geometry_profiles": part["profile_count"],
            }
            for name, part in index["partitions"].items()
        },
        "xml_crosswalk": {
            "rows": index["xml_crosswalk"]["row_count"],
            "xml_documents": index["xml_crosswalk"]["xml_document_count"],
            "payload_label_keys": index["xml_crosswalk"]["payload_label_key_count"],
        },
        "source_audit": index["source_audit"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
