# EL19A Mode 06 descriptor row inspection — `0x16750`

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / Z22 Mode 06 architecture  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Bounded observation

The descriptor neighborhood at `0x16750` contains repeated 16-byte-ish records with leading identifiers `01 83`, `01 84`, `01 85`, and `01 86`, followed by `0B 02 00 05`, RAM pointers in the `FFFFB3xx`/`FFFFB4xx` range, and additional 32-bit values such as `00016744`, `00016748`, and `000095A2`.

This supports the prior model that Mode 06 reporting is descriptor-driven and indirect. The exact MID/TID, measured-value source, limit source, status bit, and response position for each row remain unresolved. No descriptor row is promoted as closed by this pass.

No ROM, calibration, A2L, XML/XDF, tool, ECU, or hardware artifact was changed.
