"""Runtime loader for the deterministic packed relational-ranker tests."""
from pathlib import Path
import base64
import gzip

import sys

_payload = Path(__file__).with_name(Path(__file__).name + ".gz.b64")
_source = gzip.decompress(base64.b64decode(_payload.read_bytes()))
exec(compile(_source, str(Path(__file__)), "exec"), globals())

_tests_dir = str(Path(__file__).resolve().parent)
if _tests_dir in sys.path:
    sys.path.remove(_tests_dir)
sys.path.insert(0, _tests_dir)
