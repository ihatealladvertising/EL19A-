# EL19A Mode 06 Row Trace Status

The first concrete-row exercise was checked against the materials available in the working checkout. The checkout contains the architectural anchors and descriptor-region references, but it does not contain a target-backed row dump that exposes the row-specific MID/TID bytes, measured-value address, limit address, status bit, and response slot together.

## Result

The row-level trace is therefore **not promoted to a completed mapping**. The established result remains the shared descriptor contract:

`request → row selection → calculated field offsets → measured/limit/status sources → Mode 06 formatter`

The donor XDF’s Mode 06 labels were not used to fill the target row fields because that would collapse target evidence and donor semantics.

## Exact data required to close one row

For a selected row near `0x16750`, the next evidence capture must include:

1. raw row bytes;
2. the row stride and field offsets used by the shared reader;
3. computed measured-value RAM address;
4. lower/upper limit or mask sources;
5. readiness/status bit source;
6. the monitor writer for the measured value;
7. Z22 response byte position and scaling;
8. any overlap with `sub_ABD58` qualification inputs.

## Why this is still useful

The failed promotion is informative: the remaining blocker is now a specific evidence-capture gap, not uncertainty about the overall architecture. It also prevents donor-derived Mode 06 names or limits from entering the target calibration map without a target row contract.
