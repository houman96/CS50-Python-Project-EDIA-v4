"""Validate the veterinary reference dataset and write the standalone site."""

import argparse
import csv
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
SPECIES = {"Dog", "Cat"}
COMPILED_ON = "2026-12-10"
COLUMNS = ("Species", "Condition", "Drug", "Source", "Section", "Dose", "Route", "Timing", "Context", "Precautions")
MARKER = "@@EDIA_DATA@@"
BOOK_SOURCE = {
    "organization": "British Small Animal Veterinary Association",
    "year": 2023,
    "title": "BSAVA Small Animal Formulary · 11th edition, Part A",
    "url": "https://www.bsava.com/wp-content/uploads/2026/01/21289-Publications-Catalogue-2026-A5-Landscape.pdf#page=2",
}
DRUG_ALIASES = {
    "n-acetylcysteine": "acetylcysteine",
    "phytonadione (vitamin k1)": "vitamin k1",
    "adrenaline": "epinephrine",
}


def load_sources(path):
    sources = json.loads(path.read_text(encoding="utf-8"))
    for key, source in sources.items():
        url = urlparse(source["url"])
        if url.scheme != "https" or not url.netloc or not source["title"].strip() or not source["organization"].strip():
            raise ValueError(f"Invalid source {key}")
    return sources


def load_entries(path, sources):
    seen = set()
    covered_species = set()
    used_sources = set()
    entries = []
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, delimiter="\t", strict=True)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Unexpected dataset columns")
        for row in reader:
            line = reader.line_num
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Wrong number of fields on line {line}")
            fields = {key.lower(): value.strip() for key, value in row.items()}
            if any(not value for key, value in fields.items() if key not in ("dose", "route", "timing")):
                raise ValueError(f"Missing required information on line {line}")
            regimen_fields = [fields[key] for key in ("dose", "route", "timing")]
            if any(regimen_fields) and not all(regimen_fields):
                raise ValueError(f"Source dose on line {line} needs dose, route and timing")
            row_sources = [key.strip() for key in fields.pop("source").split(",")]
            if not set(row_sources) <= sources.keys() or len(set(row_sources)) != len(row_sources):
                raise ValueError(f"Invalid source keys on line {line}")
            species_names = [name.strip() for name in fields.pop("species").split(",")]
            if not set(species_names) <= SPECIES or len(set(species_names)) != len(species_names):
                raise ValueError(f"Invalid species on line {line}")
            used_sources.update(row_sources)
            for name in species_names:
                key = (name, fields["condition"].casefold(), fields["drug"].casefold())
                if key in seen:
                    raise ValueError(f"Duplicate species, condition and drug on line {line}")
                seen.add(key)
                covered_species.add(name)
                entries.append({"species": name, "sources": row_sources, **fields})
    if covered_species != SPECIES or used_sources != sources.keys():
        raise ValueError("The published dataset must cover both species and use every listed source")
    return entries


def reference_key(entry):
    drug = entry["drug"].casefold()
    return entry["species"], DRUG_ALIASES.get(drug, drug), entry["condition"].casefold()


def add_book_topics(entries):
    joined = {reference_key(entry): entry for entry in entries}
    for book_entry in load_entries(ROOT / "bsava-selected.tsv", {"bsava": BOOK_SOURCE}):
        key = reference_key(book_entry)
        if key in joined:
            if book_entry["dose"]:
                raise ValueError(f"Book dose overlaps another source for {key}")
            original = joined[key]
            original["sources"].append("bsava")
            original["bookContext"] = book_entry["context"]
            original["bookSection"] = book_entry["section"]
            original["bookPrecautions"] = book_entry["precautions"]
        else:
            book_entry["kind"] = "Book dose" if book_entry["dose"] else "Book guidance"
            joined[key] = book_entry
    return list(joined.values())


def load_catalog(path):
    catalog = json.loads(path.read_text(encoding="utf-8"))
    seen = set()
    for entry in catalog:
        key = (entry["species"], entry["noteKey"])
        if entry["species"] not in SPECIES or key in seen or not entry["groups"]:
            raise ValueError(f"Invalid catalog entry {key}")
        if not (1 <= entry["page"] <= entry["end"] <= 400):
            raise ValueError(f"Invalid page range for {key}")
        seen.add(key)
        entry["sources"] = ["bsava"]
        entry["section"] = (
            f'p. {entry["page"]}' if entry["page"] == entry["end"]
            else f'pp. {entry["page"]}–{entry["end"]}'
        )
    return catalog


def load_book_sections(path, catalog):
    sections = json.loads(path.read_text(encoding="utf-8"))
    monographs = {entry["noteKey"]: entry for entry in catalog}
    for key, entry in sections.items():
        monograph = monographs.get(key)
        if not monograph:
            raise ValueError(f"Unknown monograph in BSAVA sections: {key}")
        for item in entry["doses"] + entry["cautions"]:
            if not (monograph["page"] <= item["firstPage"] <= item["lastPage"] <= monograph["end"]):
                raise ValueError(f"BSAVA section page is outside its monograph: {key}")
            if not item["text"].strip():
                raise ValueError(f"Empty BSAVA section: {key}")
            lines = item["text"].splitlines()
            parent_item = False
            for line in lines:
                if line.startswith("■ "):
                    if not parent_item:
                        raise ValueError(f"BSAVA subitem needs a parent bullet: {key}")
                else:
                    parent_item = line.startswith("• ")
            if "table" in item:
                table = item["table"]
                rows = table["rows"]
                if (not 1 <= table["afterParagraph"] <= len(lines)
                        or len(rows) < 2
                        or any(len(row) != 2 or not all(row) for row in rows)):
                    raise ValueError(f"Invalid BSAVA dosing table: {key}")
        for block in entry["doses"]:
            if not set(block["species"]) <= SPECIES:
                raise ValueError(f"Invalid species in BSAVA dosing: {key}")
    return sections


def build(destination, private_notes_path=None):
    date.fromisoformat(COMPILED_ON)
    sources = load_sources(ROOT / "sources.json")
    entries = load_entries(ROOT / "entries.tsv", sources)
    entries = add_book_topics(entries)
    catalog = load_catalog(ROOT / "formulary-catalog.json")
    book_sections = load_book_sections(ROOT / "bsava-clinical-sections.json", catalog)
    sources["bsava"] = BOOK_SOURCE
    guidance = json.loads((ROOT / "formulary-guidance.json").read_text(encoding="utf-8"))
    private_notes = None
    if private_notes_path:
        private_notes = json.loads(private_notes_path.read_text(encoding="utf-8"))
        if private_notes.keys() != {entry["noteKey"] for entry in catalog}:
            raise ValueError("The private excerpts must cover the same monographs as the catalog")
    template = (ROOT / "page.html").read_text(encoding="utf-8")
    if template.count(MARKER) != 1:
        raise ValueError("Expected one data marker in page.html")
    data = json.dumps({
        "entries": entries + catalog,
        "sources": sources,
        "guidance": guidance,
        "bookSections": book_sections,
        "privateNotes": private_notes,
        "monographCount": len({entry["noteKey"] for entry in catalog}),
        "compiledOn": COMPILED_ON,
    }, ensure_ascii=False)
    data = data.replace("<", "\\u003c")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(template.replace(MARKER, data), encoding="utf-8")
    dose_count = sum(bool(entry["dose"]) for entry in entries)
    print(f"Built {len(entries)} condition references ({dose_count} dose summaries) and {len(catalog)} species catalog records.")
    dose_monographs = sum(
        any(block.get("title") != "Application" for block in entry["doses"])
        for entry in book_sections.values()
    )
    print(f"Included page-located BSAVA dosing for {dose_monographs} monographs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "index.html")
    parser.add_argument("--private-notes", type=Path)
    args = parser.parse_args()
    build(args.output, args.private_notes)
