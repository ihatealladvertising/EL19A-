"""EL19A / VERSA f501 flash-script foundation modules.

Small, reusable modules intended for the eventual one-off f501 flash script:

  rom_image         1 MiB image validation, identity, integrity, comparison
  ncs_codec         RomRaider NcsCoDec reference port (NCS word codec + CRC16)
  transfer_block    RomRaider TestJ2534NCS reference transfer dialect
  workflow          staged flash workflow with fail-closed capability gates
  reader_adapter    integration with the executed WO90386 ROM reader transport
  live_probe        green/yellow live probe logic (read-only and gated probes)

No module here transmits to an ECU at import time. The f501 programming
stages remain UNESTABLISHED and fail closed by default.
"""

__all__ = [
    "rom_image",
    "ncs_codec",
    "transfer_block",
    "workflow",
    "reader_adapter",
    "live_probe",
]
