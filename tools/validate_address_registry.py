#!/usr/bin/env python3
"""Standalone validator/query CLI for versioned ROM address registries."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.address_registry import (  # noqa: E402
    AddressRegistryError,
    load_address_registry,
    query_address,
    validate_address_registry,
    validate_source_crosswalk,
)


def _emit(value: object) -> None:
    json.dump(value, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only validation and query for versioned ROM address registries"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="validate a JSON registry and optional TSV crosswalk")
    validate_parser.add_argument("--registry", required=True, type=Path)
    validate_parser.add_argument("--crosswalk", type=Path)
    validate_parser.add_argument("--expected-target-sha256")

    query_parser = subparsers.add_parser("query", help="return every record matching a numeric address")
    query_parser.add_argument("--registry", required=True, type=Path)
    query_parser.add_argument("--address", required=True)
    query_parser.add_argument("--address-space")
    query_parser.add_argument("--record-class")
    query_parser.add_argument("--expected-target-sha256")

    args = parser.parse_args(argv)
    try:
        registry = load_address_registry(
            args.registry,
            expected_target_sha256=getattr(args, "expected_target_sha256", None),
        )
    except AddressRegistryError as exc:
        _emit({"valid": False, "errors": [str(exc)]})
        return 2

    if args.command == "validate":
        registry_report = validate_address_registry(
            registry,
            expected_target_sha256=args.expected_target_sha256,
        )
        result = {"registry": registry_report}
        if args.crosswalk:
            crosswalk_report = validate_source_crosswalk(args.crosswalk, registry)
            result["source_crosswalk"] = crosswalk_report
            if not crosswalk_report["valid"]:
                result["valid"] = False
            else:
                result["valid"] = registry_report["valid"]
        else:
            result["valid"] = registry_report["valid"]
        _emit(result)
        return 0 if result["valid"] else 2

    matches = query_address(
        registry,
        args.address,
        address_space=args.address_space,
        record_class=args.record_class,
    )
    _emit({
        "address": args.address,
        "address_space": args.address_space,
        "record_class": args.record_class,
        "match_count": len(matches),
        "matches": matches,
    })
    return 0 if matches else 1


if __name__ == "__main__":
    raise SystemExit(main())
