# EDIA Veterinary v4

[Open EDIA Veterinary v4](https://houman96.github.io/CS50-Python-Project-EDIA-v4/). Choose **Dog** or **Cat**, then filter by **Drug**, **Condition**, or both. Switching species resets both filters and closes open results.

## BSAVA formulary expansion

The expansion maps 433 A–Z entries from the *BSAVA Small Animal Formulary*, 11th edition, Part A (Canine and Feline, 2023) to printed book pages. It matches bookmarks to the monograph headings, reads species labels in the dose sections, and uses the therapeutic index and monograph content to organize the catalog. A cross-reference counts as one book entry.

- **Book dose** shows a selected, indication-specific regimen transcribed from the cited edition. It carries the species, dose, route, timing, and printed page reference.
- **Book guidance** summarizes how the book separates options that need the full passage to interpret. Where an existing emergency reference covers the same species and condition, the BSAVA notes appear with that reference.
- **Monograph** shows the book's formulation and route mentions, therapeutic categories, and page range. Topics in this catalog can include warnings and do not establish an indication for that species.
- **Species caution** flags dose-section text beginning with a restriction or lack of information. Read the exact entry for scope and exceptions.

The original emergency data and source links are included. Formulary guidance also covers prescribing, stewardship, dosing units, handling, fluids, and the specialized protocol appendices. The publication link identifies the edition. Printed page references are for use with your copy. EDIA is educational and awaits independent veterinary review. Verify clinical use against current guidance, the relevant product label, and approved local protocols.

Open a **Monograph** result for the 11th-edition BSAVA dosing, contraindications and interactions. Dose blocks retain the source's species headings and dosing qualifiers. Each block gives the printed page or page range for that section. These are edition-specific extracts. The source pages and newer clinical or product guidance remain important for clinical decisions.

## Open personal notes on the site

Open [Personal formulary notes](https://houman96.github.io/CS50-Python-Project-EDIA-v4/#personal-notes) and choose your EDIA v4 personal HTML file for additional extracted sections, such as uses and adverse reactions. The site reads the file as text in browser memory. Use **Clear personal notes** to remove the notes from the current page.

## Files and builds

`entries.tsv` is the original emergency dataset. `bsava-selected.tsv` adds the condition-specific book entries. `formulary-catalog.json` holds the species-specific catalog facts and printed page ranges. `bsava-clinical-sections.json` contains the BSAVA dosing, contraindications, and interactions with section-level printed page numbers. `formulary-guidance.json` holds summaries of the guidance and appendices. `sources.json` lists the original emergency sources.

Run `python3 build.py` to generate `docs/index.html`. The standard-library build validates the public catalog, embeds it in one HTML file, and runs offline. GitHub Pages serves `main` from `/docs`. Use `python3 build.py --private-notes PATH --output PATH` for a personal edition with additional locally extracted monograph sections.

The prior emergency-only lookup remains available at [Emergency lookup](https://houman96.github.io/CS50-Python-Project-EDIA-v4/emergency.html).
