"""Package the portable NightCrawler skill without developer credentials."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def package(output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.write(ROOT / "skill/SKILL.md", "nightcrawler/SKILL.md")
        archive.write(ROOT / "skill/references/batch.example.json", "nightcrawler/references/batch.example.json")
        for file in ("deliver.py", "guard.py", "workbook.py", "delivery-requirements.txt"):
            archive.write(ROOT / "scripts" / file, "nightcrawler/scripts/" + file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    package(parser.parse_args().output)
