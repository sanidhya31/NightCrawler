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
        for file in ("batch.example.json", "first-run-tracker.md"):
            archive.write(ROOT / "skill/references" / file, "nightcrawler/references/" + file)
        for file in ("deliver.py", "guard.py", "latex_delivery.py", "workbook.py", "search_plan.py", "trial_tracker.py",
                     "tracker_sync.py", "spotlight_export.py", "delivery-requirements.txt"):
            archive.write(ROOT / "scripts" / file, "nightcrawler/scripts/" + file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    package(parser.parse_args().output)
