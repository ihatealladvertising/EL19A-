# EL19A Canonical Calibration Address Register — v1

**Register ID:** `EL19A-ADDRESS-REGISTER-v1`  
**Target:** 2008 Nissan EL19A / SH7058 / FID `8CMCKRN5`  
**Target image SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Built from main:** `c70c689f90427ca1efeafb839cffa230ff5428b7`  
**Owning work order:** [WO70051](../../CONTROL/WO70051.md)

## Purpose

This is the pinned numeric-address and structural-evidence input for the next Nissan/Renault ROM-tool development stage. It consolidates the existing target-side readiness matrix and the later FND-000028 additions. It is not a claim that every physical calibration function, unit, conversion or control strategy is known.

## Contents

- **295 target-side object records:** 291 baseline candidates plus 4 FND-000028 supplemental objects.
- **178 definition-only/source-only records:** kept separate because target bytes and geometry are not confirmed for these objects.
- **473 total records.**
- The target baseline carries byte hash, extent, geometry, reader-call coverage, scope/XML presence, Findings links and unresolved fields from the WO70031 469-row matrix.
- FND-000028 adds `0x0B002`, `0x0E5D0`, `0x0E5D8`, `0x0E5E0`, and enriches existing rows `0x0AFF2` and `0x0E5E8`.

## Files

- `EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json` — canonical versioned object model.
- `EL19A_CALIBRATION_ADDRESS_REGISTER_v1.tsv` — flat export with source fields retained and normalized registry columns appended.
- `EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv` — 3,044 source-level rows from both scope matrices, both XML definitions (including nested axis/child declarations), the discovered-table catalogue and donor payload comparisons. The exact raw source records and Git blob IDs are retained.

## Address and evidence rules

1. `address_normalized` is an unsigned numeric key rendered as eight hexadecimal digits. `address` preserves the original source representation.
2. `address_space` is never inferred from low bits. ROM EA, RAM EA, axis role, nested declaration and inline object remain distinct.
3. Main calibration objects and nested axis declarations are not double-counted. Axis references remain relationships.
4. Duplicate declarations, aliases, mirrored payloads, reciprocal objects and overlapping extents remain separate rows/relationships. A common payload hash does not merge placements.
5. `TARGET_CANDIDATE` means target-side extent/geometry/payload validation inherited from WO70031. `TARGET_SUPPLEMENTAL_OBJECT` means FND-000028 added a target-side structural/reader object after that baseline. `DEFINITION_ONLY_REFERENCE` means definition/source evidence only; it is not target-byte proof.
6. The two existing structural holds at `0x0D8D6` and `0x0DAB6` remain holds. The 0xE678/0xE688 user presentation exceptions remain narrowly scoped.
7. `0x0848A`, `0x0848B`, `0x08550` and `0x0924E` are marked `PENDING_WO70050`; this register does not pre-empt that reconciliation.
8. Donor matches—including M4R/EMS3110—are separate typed evidence. No donor name, unit, conversion, axis or physical identity is copied into a target field.

## Important availability limit

The original raw `EVIDENCE/VERSA f501.bin` is not fetchable from remote `main` at the time this register was built. The target SHA-256 and byte-validation basis are inherited from the verified WO70031 output/report. The four FND-000028 supplements are tied to that finding; their payload hashes are reused only from equal-length all-zero target objects where the finding establishes byte identity. No fresh raw-image re-read is claimed.

## Tool ingestion contract

The future tool should load this JSON as the EL19A target profile and validate `target.source_sha256`, `processor_profile`, `schema`, and source-manifest identities before using rows. Generic ROM/container and processor backends must not hard-code these addresses. New scan observations may enrich the register but may not overwrite target facts without an additive revision and reconciliation.

## Revision policy

Version 1 is frozen. Corrections require a new version, pinned inputs, an explicit old/new comparison and an additive reconciliation. Do not edit v1 in place. Physical calibration semantics can remain unresolved without invalidating already-verified numeric address/extent/type/geometry fields.

## Preserved source parse warning

`CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R1.csv` source line 71 (`0x0924E`) has 18 parsed fields for a 17-column header because an embedded comma in `evidence_links` is unquoted. The canonical JSON preserves the exact raw line, source Git blob SHA, line number, parsed/expected field counts and warning. The register does not repair or silently reinterpret that source row; use the independently reconciled WO70031/FND-000004 evidence for its current target-side description.

## XML declaration reconciliation

- Release 1 XML: 254 top-level address-bearing declarations, 254 unique normalized addresses, plus 145 nested address-bearing axis/child declarations.
- Best-guess XML: 261 top-level address-bearing declarations but 254 unique normalized addresses, plus 142 nested address-bearing declarations. Its seven repeated/overlay declarations occur at `0x09B2E`, `0x09C2E`, `0x09DAE` (three declarations each) and `0x0E904` (two declarations).
- Both XMLs therefore share the same 254 unique top-level numeric addresses. The seven extra best-guess declarations are not seven new unique addresses; they are retained separately in the source crosswalk.

The source crosswalk has 3,044 data rows across six source families: R1 scope matrix 261, base scope matrix 261, Release 1 XML 399, best-guess XML 403, discovered-table catalogue 185 and WO70026 donor-conservation rows 1,535. It classifies 515 top-level XML declarations and 287 nested axis/child declarations. The one malformed R1 scope row is retained as a raw source record and flagged.
