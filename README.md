# EDIA Veterinary v4

EDIA Veterinary is a species-first emergency medication reference for dogs and cats. It extends the idea behind [EDIA v3](https://github.com/houman96/CS50-Python-Project-EDIA-v3) into a separate educational project using veterinary sources.

## Use the app

[Open EDIA Veterinary v4](https://houman96.github.io/CS50-Python-Project-EDIA-v4/) on GitHub Pages.

Open `docs/index.html` in a browser. Choose **Dog** or **Cat**, then filter by **Drug**, **Condition**, or both. Expand a result to see its context and source. **Source dose** displays a regimen from the cited setting. **Protocol link** identifies an option whose regimen should be read in its full protocol. Changing species clears the previous filters and the open results.

The app works offline. Opening the linked references requires internet access. This prototype awaits independent veterinary review. Use the complete source and an approved local protocol for patient care.

## Dataset

`entries.tsv` records the intended species, condition, drug or treatment, source key and placement, optional dose/route/timing, clinical context and precautions. The build expands explicitly shared rows into separate species-specific records. `sources.json` records the source organization, title, year when available and URL. The references were compiled on December 10, 2026.

Coverage includes veterinary CPR, seizure emergencies, initial fluid resuscitation, symptomatic hypoglycemia, acute heart failure, selected toxicoses, diabetic ketoacidosis and feline urethral obstruction. Protocol links are used when dose, route or sequence is context-dependent. This first release is scoped to an educational lookup with source links.

## Rebuild and host

Run `python3 build.py` from this folder. Python's standard library validates the dataset and embeds it into `docs/index.html`. For GitHub Pages, use `main` and `/docs` as the publishing source. No package installation, backend, accounts or credentials are required by the app.
