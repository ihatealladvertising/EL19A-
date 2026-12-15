#!/usr/bin/env python3
"""Runtime loader for the deterministic packed relational ranker source."""
from pathlib import Path
import base64
import gzip

_payload = Path(__file__).with_name(Path(__file__).name + ".gz.b64")
_source = gzip.decompress(base64.b64decode(_payload.read_bytes()))
exec(compile(_source, str(Path(__file__)), "exec"), globals())
