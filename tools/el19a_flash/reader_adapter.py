"""Integration with the executed WO90386 EL19A ROM reader.

WO90386 ran ``rom_reader.py`` (Python 3.12 x86, ctypes J2534) from:
    C:\\Users\\Vivian\\AppData\\Local\\Temp\\WO90386_EL19A_ROM_Read\\rom_reader.py
That file contains the working J2534 transport:
    J2534Transport (PassThruOpen/Connect/StartMsgFilter/WriteMsgs/ReadMsgs,
    ISO15765, 0x7E0 request / 0x7E8 response, 2 s default timeout, NRC 0x78
    pending handling), plus read_memory() using service 0x23.

This adapter loads that actual module and wraps its transport for the flash
workflow. It does not re-implement J2534 or ISO-TP. No DLL is loaded and no
hardware call is made at import time; the DLL loads only when
``open_reader_transport()`` is called.
"""

from __future__ import annotations

import importlib.util
import os
from contextlib import contextmanager
from pathlib import Path

from .workflow import WorkflowError

ENV_READER_PATH = "EL19A_WO90386_READER"
DEFAULT_READER_PATH = Path(
    r"C:\Users\Vivian\AppData\Local\Temp\WO90386_EL19A_ROM_Read\rom_reader.py"
)
EXPECTED_READER_SHA256 = None  # not pinned here; WO90386 manifest holds the hash


def find_reader_artifact(path=None) -> Path:
    """Locate the executed WO90386 reader script without loading it."""
    candidates = []
    if path:
        candidates.append(Path(path))
    env = os.environ.get(ENV_READER_PATH)
    if env:
        candidates.append(Path(env))
    candidates.append(DEFAULT_READER_PATH)
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(
        "WO90386 rom_reader.py not found. Set %s or pass an explicit path. Tried: %s"
        % (ENV_READER_PATH, ", ".join(str(c) for c in candidates)))


def load_reader_module(path=None):
    """Import the WO90386 reader module (does not run main() or load the DLL)."""
    reader_path = find_reader_artifact(path)
    spec = importlib.util.spec_from_file_location("wo90386_rom_reader", str(reader_path))
    if spec is None or spec.loader is None:
        raise ImportError("cannot load reader module from %s" % reader_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for attr in ("J2534Transport", "read_memory", "DLL_PATH"):
        if not hasattr(module, attr):
            raise ImportError("reader module %s has no %s" % (reader_path, attr))
    return module


class ReaderTransport:
    """Adapt the WO90386 J2534Transport to the workflow exchange() contract."""

    def __init__(self, j2534_transport):
        self.tp = j2534_transport

    def exchange(self, request, timeout_ms=1000):
        resp = self.tp.request(list(bytes(request)), timeout_ms=timeout_ms)
        return None if resp is None else bytes(resp)


@contextmanager
def open_reader_transport(reader_path=None, dll_path=None):
    """Open the WO90386 reader transport for a live session.

    This is the only function here that loads the J2534 DLL and touches the
    adapter. It uses the reader's own DLL_PATH unless ``dll_path`` is given.
    """
    module = load_reader_module(reader_path)
    dll = Path(dll_path) if dll_path else Path(module.DLL_PATH)
    tp = module.J2534Transport(dll)
    try:
        tp.open()
        tp.connect()
        yield ReaderTransport(tp)
    finally:
        try:
            tp.disconnect()
        except Exception:
            pass


def reader_read_memory(transport, address, length, timeout_ms=2000, reader_path=None):
    """Delegate a 0x23 memory read to the WO90386 reader helper."""
    module = load_reader_module(reader_path)
    tp = getattr(transport, "tp", transport)
    return module.read_memory(tp, address, length)


def require_reader_integration(transport):
    """Confirm a transport implements the exchange contract."""
    if transport is None or not hasattr(transport, "exchange"):
        raise WorkflowError("transport must provide exchange(request, timeout_ms)")
    return transport
