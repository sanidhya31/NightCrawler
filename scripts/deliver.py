"""Build a validated application batch in a host's file-execution environment."""

import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from guard import validate
from latex_delivery import RENDERER, prepare_latex, render_latex
from search_plan import SHORTLIST_LIMIT, validate_shortlist
from workbook import write_workbook


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def required_text(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 20000:
        raise ValueError(f"Expected nonempty {label} of at most 20,000 characters")
    # XML/ReportLab must not receive control characters from scraped content.
    if any(ord(c) < 32 and c not in "\n\r\t" for c in value):
        raise ValueError(f"Control character in {label}")
    return value


def browser_url(value, drive=False):
    value = required_text(value, "URL")
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Expected an HTTPS browser URL")
    if drive and (parsed.netloc != "drive.google.com" or not re.fullmatch(r"/file/d/[A-Za-z0-9_-]+/view", parsed.path)):
        raise ValueError("Use a private Drive file preview link")
    if drive and parsed.query:
        raise ValueError("Drive preview links must not contain credentials or query parameters")
    return value


def validate_resume_shape(resume):
    if not isinstance(resume, dict) or not isinstance(resume.get("candidate"), dict):
        raise ValueError("Expected résumé data with a candidate object")
    required_text(resume["candidate"].get("name"), "candidate name")
    required_text(resume["candidate"].get("summary"), "summary")
    for key in ("email", "phone", "location", "linkedin", "github", "photo"):
        if key in resume["candidate"] and not isinstance(resume["candidate"][key], str):
            raise ValueError("Candidate contacts must be text")
    for section in ("workExperience", "projects", "education", "languages", "publications"):
        entries = resume.get(section, [])
        if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
            raise ValueError(f"Expected a list of {section} entries")
        if section in ("workExperience", "projects", "education"):
            ids = [required_text(e.get("id"), "source ID") for e in entries]
            if len(set(ids)) != len(ids):
                raise ValueError(f"Duplicate source IDs in {section}")
    skills = resume.get("skills", {})
    if not isinstance(skills, dict) or not all(
        isinstance(group, list) and all(isinstance(s, str) for s in group)
        for group in skills.values()
    ):
        raise ValueError("Expected skill groups containing text")


def validate_application(base, item):
    """Keep structural facts stable; the LLM and user review the truth of wording."""
    if not isinstance(item, dict) or not isinstance(item.get("job"), dict):
        raise ValueError("Expected an application with a job object")
    required_text(item.get("id"), "application ID")
    job = item["job"]
    for key in ("title", "companyName"):
        required_text(job.get(key), f"job {key}")
    browser_url(job["link"])
    resume = item["resume"]
    validate_resume_shape(resume)
    errors, warnings = validate(base, resume)
    if errors or warnings:
        raise ValueError("Résumé fact validation failed: " + "; ".join(errors + warnings))
    # The legacy guard allows dropping selected projects and validates wording IDs
    # loosely. Delivery requires every retained entry to reference its own source.
    for section, keys in (
        ("workExperience", ("company", "role", "dates", "location")),
        ("projects", ("name",)),
        ("education", ("degree", "institution", "dates", "location")),
    ):
        source = {entry["id"]: entry for entry in base.get(section, [])}
        entries = resume.get(section, [])
        ids = [entry["id"] for entry in entries]
        if len(set(ids)) != len(ids):
            raise ValueError(f"Duplicate IDs in {section}")
        for entry in entries:
            original = source.get(entry["id"])
            if original is None or any(entry.get(k) != original.get(k) for k in keys):
                raise ValueError(f"Changed locked facts in {section}")
            if section in ("workExperience", "projects"):
                source_ids = [b["id"] for b in original.get("bullets", [])]
                actual_ids = [b["id"] for b in entry.get("bullets", [])]
                if sorted(actual_ids) != sorted(source_ids):
                    raise ValueError(f"Changed bullet sources in {section}")
        if section == "workExperience" and set(ids) != set(source):
            raise ValueError("Work history was dropped")
    for section in ("languages", "publications"):
        if any(entry not in base.get(section, []) for entry in resume.get(section, [])):
            raise ValueError(f"Unsupported fact in {section}")
    known_skills = {s for group in base.get("skills", {}).values() for s in group}
    if not set(resume.get("skills", {})).issubset(base.get("skills", {})):
        raise ValueError("Added an unconfirmed skill group")
    if any(s not in known_skills for group in resume.get("skills", {}).values() for s in group):
        raise ValueError("Added an unconfirmed skill")
    if "cover_letter" in item:
        cover = item["cover_letter"]
        if not isinstance(cover, dict) or not isinstance(cover.get("paragraphs"), list):
            raise ValueError("Expected cover-letter paragraphs")
        if cover.get("company") != job["companyName"] or cover.get("role") != job["title"]:
            raise ValueError("Cover letter does not match the job")
        if not cover.get("paragraphs"):
            raise ValueError("Cover letter needs paragraphs")
        for paragraph in cover["paragraphs"]:
            required_text(paragraph, "cover letter paragraph")


def render_documents(base, item, folder):
    """Default A4 template using embedded ReportLab Vera fonts, without a browser."""
    import reportlab
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer

    fonts = Path(reportlab.__file__).parent / "fonts"
    for name, file in (("NC", "Vera.ttf"), ("NC-Bold", "VeraBd.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(fonts / file)))
    pdfmetrics.registerFontFamily("NC", normal="NC", bold="NC-Bold", italic="NC", boldItalic="NC-Bold")
    styles = {
        "body": ParagraphStyle("body", fontName="NC", fontSize=9.5, leading=14, spaceAfter=6, alignment=TA_LEFT),
        "name": ParagraphStyle("name", fontName="NC-Bold", fontSize=20, leading=25, spaceAfter=8),
        "heading": ParagraphStyle("heading", fontName="NC-Bold", fontSize=10.5, leading=16, spaceBefore=12, spaceAfter=7, textColor=colors.HexColor("#254C63"), keepWithNext=True),
    }

    def paragraph(text, style="body"):
        text = required_text(text, "document text")
        face = pdfmetrics.getFont(styles[style].fontName).face
        if any(ord(c) not in face.charToGlyph for c in text if not c.isspace()):
            raise ValueError("Default PDF font lacks a character; use a host renderer with a suitable font")
        return Paragraph(escape(text).replace("\n", "<br/>"), styles[style])

    def write(path, story):
        SimpleDocTemplate(str(path), pagesize=A4, topMargin=36, bottomMargin=36,
                          leftMargin=44, rightMargin=44, title=path.stem,
                          author=base["candidate"]["name"], invariant=1).build(story)

    resume = item["resume"]
    candidate = resume["candidate"]
    story = [paragraph(candidate["name"], "name")]
    contact = " | ".join(candidate[k] for k in ("email", "phone", "location", "linkedin", "github") if candidate.get(k))
    if contact:
        story.append(paragraph(contact))
    story.extend([paragraph("Summary", "heading"), paragraph(candidate["summary"])])
    for section, title in (("workExperience", "Experience"), ("projects", "Projects"), ("education", "Education")):
        if resume.get(section):
            story.append(paragraph(title, "heading"))
        for entry in resume.get(section, []):
            fields = {"workExperience": ("role", "company"), "projects": ("name",), "education": ("degree", "institution")}
            heading = " | ".join(str(entry[k]) for k in fields[section] if entry.get(k))
            block = [paragraph(heading)]
            dates = " | ".join(entry[k] for k in ("dates", "location") if entry.get(k)) if section != "projects" else ""
            if dates:
                block.append(paragraph(dates))
            # Keep the heading with the first bullet; long roles may span pages.
            bullets = [paragraph("- " + b["text"]) for b in entry.get("bullets", [])] if section != "education" else []
            story.append(KeepTogether(block + bullets[:1]))
            story.extend(bullets[1:])
    if resume.get("skills"):
        story.append(paragraph("Skills", "heading"))
        for group, values in resume["skills"].items():
            story.append(paragraph(group + ": " + ", ".join(values)))
    if resume.get("languages"):
        story.extend([paragraph("Languages", "heading"), paragraph(
            " | ".join(x["name"] + " - " + x["level"] for x in resume["languages"]))])
    if resume.get("publications"):
        story.append(paragraph("Publications", "heading"))
        story.extend(paragraph(x["title"] + " | " + x.get("venue", "")) for x in resume["publications"])
    write(folder / "resume.pdf", story)
    if "cover_letter" in item:
        cover = item["cover_letter"]
        story = [paragraph(candidate["name"], "name")]
        if contact:
            story.append(paragraph(contact))
        story.extend([Spacer(1, 16), paragraph(cover["company"]), paragraph("Application for " + cover["role"], "heading"), paragraph(cover.get("greeting", "Dear Hiring Team,"))])
        story.extend(paragraph(x) for x in cover["paragraphs"])
        story.extend([Spacer(1, 12), paragraph(cover.get("closing", "Kind regards,")), paragraph(candidate["name"])])
        write(folder / "cover-letter.pdf", story)


def tree_digest(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def build_delivery(batch, destination, *, latex=False, draft=False, search_plan=None):
    """Publish one content-addressed, complete batch. Safe to rerun or run concurrently."""
    if not isinstance(batch, dict) or batch.get("version") != 1:
        raise ValueError("Expected a NightCrawler application batch")
    if batch.get("confirmed") is not True and not (draft and batch.get("base_confirmed") is True):
        raise ValueError("Confirm the base résumé and tailored drafts before delivery")
    if draft and not latex:
        raise ValueError("Draft delivery needs LaTeX so the documents can be labeled for review")
    base = batch["base_resume"]
    validate_resume_shape(base)
    items = batch["applications"]
    if not isinstance(items, list) or not 1 <= len(items) <= SHORTLIST_LIMIT:
        raise ValueError(f"Expected 1 to {SHORTLIST_LIMIT} applications")
    variants_by_id = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Expected an application with a job object")
        item_id = required_text(item.get("id"), "application ID")
        if item_id in variants_by_id:
            raise ValueError("Application IDs must be unique")
        variants = item.get("variants", {"en": item})
        if not isinstance(variants, dict) or not variants or variants.keys() - {"en", "de"}:
            raise ValueError("Expected English and/or German document variants")
        if "de" in variants and not latex:
            raise ValueError("German document variants need the LaTeX renderer")
        variants_by_id[item_id] = {}
        for language, data in variants.items():
            variant = {**data, "id": item_id, "job": item.get("job")}
            validate_application(base, variant)
            variants_by_id[item_id][language] = variant
    if search_plan is not None:
        validate_shortlist(items, search_plan)
    # Optional links come from a completed, authorized upload; no token is accepted.
    drive_links = batch.get("drive_links", {})
    if not isinstance(drive_links, dict):
        raise ValueError("Expected a Drive link mapping")
    for item_id, links in drive_links.items():
        if item_id not in variants_by_id or not isinstance(links, dict):
            raise ValueError("Drive links reference an unknown application")
        document_kinds = set()
        for language, variant in variants_by_id[item_id].items():
            suffix = "_de" if language == "de" else ""
            document_kinds.add("resume" + suffix)
            if "cover_letter" in variant:
                document_kinds.add("cover_letter" + suffix)
        for kind, link in links.items():
            if kind not in document_kinds:
                raise ValueError("Unknown document kind")
            browser_url(link, drive=True)
    batch_input = {"renderer": RENDERER, "batch": batch} if latex else batch
    if draft or search_plan is not None:
        batch_input = {"delivery": batch_input, "draft": draft, "search_plan": search_plan}
    batch_hash = hashlib.sha256(canonical(batch_input)).hexdigest()
    destination = Path(destination)
    compiler = prepare_latex(destination) if latex else None
    destination.mkdir(parents=True, exist_ok=True)
    final = destination / ("batch-" + batch_hash)
    # State and raw drafts stay outside the user ZIP.
    with tempfile.TemporaryDirectory(prefix=".delivery-", dir=destination) as temporary:
        work = Path(temporary)
        rows = []
        for item in items:
            slug = hashlib.sha256(item["id"].encode()).hexdigest()[:20]
            folder = work / "documents" / slug
            folder.mkdir(parents=True)
            links = drive_links.get(item["id"], {})
            row = {"id": item["id"], "job": {k: item["job"][k] for k in ("title", "companyName", "link")},
                   "resume": "", "cover_letter": ""}
            for language, variant in variants_by_id[item["id"]].items():
                if compiler:
                    render_latex(variant, folder, compiler, language=language, draft=draft)
                else:
                    render_documents(base, variant, folder)
                suffix = "_de" if language == "de" else ""
                file_suffix = ".de" if language == "de" else ""
                for kind, name in (("resume", "resume"), ("cover_letter", "cover-letter")):
                    if kind == "cover_letter" and kind not in variant:
                        continue
                    stem = f"documents/{slug}/{name}{file_suffix}"
                    row[kind + suffix] = links.get(kind + suffix, stem + ".pdf")
                    if latex:
                        row[kind + suffix + "_source"] = stem + ".tex"
            rows.append(row)
        backup = None
        if search_plan is not None:
            completed = {row["id"]: row for row in rows}
            backup = []
            for job in search_plan["backup"]:
                reference = completed.get(job["resume_from"], {})
                backup.append({"job": job, "resume": reference.get("resume", ""),
                               "resume_de": reference.get("resume_de", ""), "cover_letter": ""})
        write_workbook(rows, work / "NightCrawler.xlsx", backup=backup)
        (work / "OPEN-ME.txt").write_text(
            "Extract this entire ZIP, then open NightCrawler.xlsx.\n"
            "Each row links to its résumé and cover letter.\n"
            "Drive links require the Google account that owns the private files.\n"
            "Review each document before applying.\n", encoding="utf-8")
        files = tree_digest(work)
        manifest = {"version": 1, "batch_sha256": batch_hash, "files": files, "applications": rows}
        if draft:
            manifest["status"] = "draft_for_review"
        (work / "manifest.json").write_bytes(canonical(manifest))
        with ZipFile(work / "NightCrawler.zip", "w", ZIP_DEFLATED) as archive:
            for name in sorted(tree_digest(work)):
                if name == "NightCrawler.zip":
                    continue
                info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = ZIP_DEFLATED
                archive.writestr(info, (work / name).read_bytes())
        if final.exists():
            if tree_digest(final) != tree_digest(work):
                raise ValueError("Existing delivery differs; preserve it and use a new output directory")
            return final
        try:
            work.rename(final)
        except OSError:
            if not final.is_dir() or tree_digest(final) != tree_digest(work):
                raise
    return final


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--latex", action="store_true", help="Use the Elegant LaTeX layout and include editable sources")
    parser.add_argument("--draft", action="store_true", help="Mark documents as under review after the base facts are confirmed")
    parser.add_argument("--search-plan", type=Path, help="Use the saved search plan and draft only shortlisted jobs")
    args = parser.parse_args()
    try:
        batch = json.loads(args.batch.read_text(encoding="utf-8"))
        search_plan = json.loads(args.search_plan.read_text(encoding="utf-8")) if args.search_plan else None
        result = build_delivery(batch, args.output, latex=args.latex, draft=args.draft, search_plan=search_plan)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f"Delivery input error: {error}\n")
    except ImportError:
        parser.exit(2, "The host needs the package in delivery-requirements.txt. Install it inside the execution environment.\n")
    print(result / "NightCrawler.zip")


if __name__ == "__main__":
    main()
