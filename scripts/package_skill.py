"""Package NightCrawler or install it for a local assistant user."""

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
USER_SKILLS = {"codex": Path(".agents/skills"), "claude": Path(".claude/skills")}


def skill_files():
    yield ROOT / "skill/SKILL.md", Path("SKILL.md")
    yield ROOT / "skill/agents/openai.yaml", Path("agents/openai.yaml")
    for file in ("batch.example.json", "first-run-tracker.md"):
        relative = Path("references") / file
        yield ROOT / "skill" / relative, relative
    for file in ("deliver.py", "guard.py", "latex_delivery.py", "workbook.py", "search_plan.py", "trial_tracker.py",
                 "tracker_sync.py", "spotlight_export.py", "delivery-requirements.txt"):
        relative = Path("scripts") / file
        yield ROOT / relative, relative


def package(output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for source, relative in skill_files():
            archive.write(source, (Path("nightcrawler") / relative).as_posix())


def install(host, *, home=None):
    base = (Path.home() if home is None else Path(home)) / USER_SKILLS[host]
    destination = base / "nightcrawler"
    files = list(skill_files())
    if destination.exists() or destination.is_symlink():
        if destination.is_dir() and not destination.is_symlink() and all(
            (destination / relative).is_file() and (destination / relative).read_bytes() == source.read_bytes()
            for source, relative in files
        ):
            return destination
        raise FileExistsError(f"A different NightCrawler copy exists at {destination}. Back it up before replacing it.")

    base.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=base, prefix=".nightcrawler-install-") as temp:
        staged = Path(temp) / "nightcrawler"
        for source, relative in files:
            target = staged / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        staged.rename(destination)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", help="Write the portable ZIP to this path")
    parser.add_argument("--install-for", choices=USER_SKILLS, help="Install for this assistant across local chats")
    args = parser.parse_args()
    if (args.output is None) == (args.install_for is None):
        parser.error("Choose an output ZIP or a user-wide installation")
    if args.install_for:
        try:
            print(install(args.install_for))
        except OSError as error:
            parser.exit(2, f"Could not install NightCrawler: {error}\n")
    else:
        package(args.output)
