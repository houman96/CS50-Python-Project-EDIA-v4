"""Validate the veterinary reference dataset and write the standalone site."""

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


def build():
    date.fromisoformat(COMPILED_ON)
    sources = load_sources(ROOT / "sources.json")
    entries = load_entries(ROOT / "entries.tsv", sources)
    template = (ROOT / "page.html").read_text(encoding="utf-8")
    if template.count(MARKER) != 1:
        raise ValueError("Expected one data marker in page.html")
    data = json.dumps({"entries": entries, "sources": sources, "compiledOn": COMPILED_ON}, ensure_ascii=False)
    data = data.replace("<", "\\u003c")
    destination = ROOT / "docs" / "emergency.html"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(template.replace(MARKER, data), encoding="utf-8")
    (destination.parent / ".nojekyll").touch()
    dose_count = sum(bool(entry["dose"]) for entry in entries)
    print(f"Built {len(entries)} species-specific references ({dose_count} dose summaries) from {len(sources)} sources.")


if __name__ == "__main__":
    build()
