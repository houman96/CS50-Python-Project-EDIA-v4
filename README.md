# EDIA Veterinary v4

EDIA Veterinary includes a browser reader for the BSAVA *Small Animal Formulary*, 11th edition, Part A (Canine and Feline), and a separate species-first emergency lookup. [Open EDIA Veterinary v4](https://houman96.github.io/CS50-Python-Project-EDIA-v4/) or [open the emergency lookup directly](https://houman96.github.io/CS50-Python-Project-EDIA-v4/emergency.html).

## Formulary reader

Open `docs/index.html` and choose your copy of the 484-page Part A PDF. The reader uses the PDF's 496 bookmarks, including 433 drug monographs. Browse by title or search the text of all pages. Open results in the page preview or your PDF reader. Page navigation distinguishes the book's printed number from the physical PDF page.

The reader processes the selected PDF in browser memory. The hosted app and repository contain the reader code and its PDF.js dependency. Tables, dose text, and warnings are shown together on the source page. Confirm the species, indication, formulation, and cautions in the full monograph and check current clinical guidance before use.

## Emergency lookup

Open `docs/emergency.html`. Choose **Dog** or **Cat**, then filter by **Drug**, **Condition**, or both. Expand a result to see its context and source. **Source dose** displays a regimen from the cited setting. **Protocol link** points to the applicable source. Switching species resets both filters and closes open results.

The emergency lookup is an educational prototype pending independent veterinary review. `entries.tsv` records species, condition, treatment, source key and placement, optional dose/route/timing, clinical context and precautions. `sources.json` records the source organization, title, year when available and URL. The emergency references were compiled on December 10, 2026.

## Build and host

Run `python3 build_formulary.py` and `python3 build.py` from this folder. Both use the Python standard library. The generated `docs/index.html` includes the vendored PDF.js code and runs offline. The PDF.js version and Apache 2.0 license are in `vendor/pdfjs/`. GitHub Pages serves `main` from `/docs`.
