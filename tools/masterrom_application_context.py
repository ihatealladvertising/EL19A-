#!/usr/bin/env python3
"""CLI entry point for the MasterROM application-context provider."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.application_context import main


if __name__ == "__main__":
    raise SystemExit(main())
