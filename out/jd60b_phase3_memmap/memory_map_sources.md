# Phase 3 — memory-map sources and how the normalized table was made

Read-only research. No input, Phase 0, Phase 1 or Phase 2 file was changed.

## Documents used

| Short name | Exact title | Revision | Sections / pages used | URL |
|---|---|---|---|---|
| MPC555UM | MPC555 / MPC556 User's Manual (Motorola / Freescale) | Rev. 15 October 2000 | Section 1.3 and Figure 1-3 (MPC555/MPC556 internal memory map, pp. 1-6 to 1-8); Section 5.3 Table 5-1 (USIU address map); Section 6.13.1.2 / Table 6-11 (IMMR: ISB, FLEN); Section 7.5 (hard reset configuration word, ISB); Section 10.8.3 (BR0–BR3); Section 10.8.5 (DMBR); Appendix A Tables A-2 (flash arrays), A-4 (flash control), A-13 (SRAM control), A-14 (SRAM arrays) | https://www.nxp.com/docs/en/data-sheet/MPC555UM.pdf |
| MPC561RM | MPC561 / MPC563 Reference Manual (Freescale); covers additional devices MPC562 and MPC564 | Rev. 1.2, 08/2005 | Section 1.8 and Figures 1-3, 1-4 (address map and internal memory map, pp. 1-12 to 1-14); Section 5.1 Table 5-1 (USIU address map); Section 6.2.2.1.2 (IMMR: ISB, FLEN); Section 10.9 Table 10-6 and 10.9.3 (BR0–BR3 at 0x2FC100.., p. 10-32 to 10-34); Section 15.3 Table 15-1 (QSMCM); Section 18.2 Table 18-1 (PPM, 100 bytes); Section 22.3 (CALRAM, 32 KB at 0x3F8000–0x3FFFFF); Appendix B Tables B-1 to B-17 | https://www.nxp.com/docs/en/data-sheet/MPC561RM.pdf |
| MPC5xxMAP | Motorola MPC5xx Memory Maps (comparison table of all MPC5xx variants) | Rev. C, March 2003 | memory map table, address column with the six variant columns | https://www.nxp.com/docs/en/supporting-information/MPC500_MEMORY_MAP.pdf |
| AN2109 | MPC555 Interrupts (Application Note) | Rev. 0, 26 July 2001 | Section 2.3 and 2.4 (exception vector base 0x00000000 or 0xFFF00000; 8-byte vector relocation) | https://www.nxp.com/docs/en/application-note/AN2109.pdf |

## What the manuals say that matters here

1. The internal memory block is one 4-Mbyte block. Its base is selected by IMMR[ISB]:
   0x00000000, 0x00400000, 0x00800000, 0x00C00000, 0x01000000, 0x01400000,
   0x01800000, 0x01C00000 (MPC555UM Table 6-11; MPC561RM 6.2.2.1.2). The manual
   pages print offsets with the block at 0x00000000; the normalized table keeps
   those as `offset_start` / `offset_end`, and also gives the same region with the
   block relocated to 0x00400000 (`abs_start_base_400000`, `abs_end_base_400000`).
2. IMMR[FLEN]: on-chip flash disabled means "all internal cycles to the allocated
   Flash address space are mapped to external memory". The default after reset is
   FLEN = 0 (boot from external memory). (MPC555UM Table 6-11; MPC561RM 6.2.2.1.2.)
3. Memory controller chip-select banks 0–3 have programmable base addresses
   (BR0–BR3 at 0x2FC100/0x2FC104 ...; BA field, masked by the option register).
   They have no fixed documented base (MPC555UM 10.8.3; MPC561RM 10.9).
4. Exception vector base is 0x00000000 (MSR[IP] = 0) or 0xFFF00000 (MSR[IP] = 1).
   With exception table relocation the vector spacing can be 8 bytes; the reset
   vector then is the base plus the fixed reset offset (MPC555UM Table 6-11 MSR
   bit 25; MPC555UM BBCMCR ETRE; AN2109 2.3–2.4).
5. MPC555 has 448 KB CMF flash (CMF_A 256 KB + CMF_B 192 KB), 26 KB SRAM
   (SRAM_A 10 KB at 0x3F9800–0x3FBFFF, SRAM_B 16 KB at 0x3FC000–0x3FFFFF), and
   the address range 0x3F8000–0x3F97FF is reserved (MPC555UM Tables A-2, A-14).
6. MPC561/MPC562 have no on-chip flash array (flash is available only on
   MPC563/MPC564), and 32 KB CALRAM at 0x3F8000–0x3FFFFF (MPC561RM Figure 1-4
   note, Section 22.3).
7. MPC561/MPC562 also differ from MPC555 in the peripheral map: QSMCM is 1 KB
   plus QSMCM_B 1 KB and a PPM block at 0x305C00 (MPC561RM Figure 1-4), and
   DPTRAM is 8 KB (MPC555 is QSMCM 4 KB, DPTRAM 6 KB).

## Limits of the table

- The table is a top-level region map, not a full register list. A region marked
  `implemented = yes` can still contain reserved addresses inside it.
- The OCR of the PDF manuals was used to read Figure 1-3 / Figure 1-4. Where the
  figure text was broken, the table uses the section text, the appendix table, or
  the MPC5xxMAP table. Each row carries its own source section.
- Some rows (DECRAM, BBC control) come from the MPC5xxMAP comparison table; the
  MPC555UM Figure 1-3 text is partly unreadable and its chapter 4 covers the BBC.
  No Phase 3 result depends on those rows: no reference and no block lands there.
- Chip-select bases are programmable. The table cannot list them; only the
  register locations (BR0–BR3 = 0x2FC100–0x2FC11C) are documented.
- I could not find a documented fixed region that starts at 0x480000.

## Sources are listed per row

Every row in `memory_map_normalized.tsv` has `source_document`, `source_revision`,
`source_section` and `source_url`. Fixed anchors (ISB bases, vector bases,
chip-select register addresses) are in `address_anchors.tsv`.
