"""Build editable LaTeX sources and compile the exact sources to PDF."""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from string import Template


RENDERER = "elegant-latex-v2"

HEADINGS = {
    "en": ("Summary", "Education", "Work experience", "Projects", "Technical skills", "Languages", "Publications"),
    "de": ("Kurzprofil", "Ausbildung", "Berufserfahrung", "Projekte", "Fachkenntnisse", "Sprachen", "Publikationen"),
}

PREAMBLE = Template(r"""% Layout adapted from Elegant resume template by Christian Maria Giannetti.
% https://www.overleaf.com/latex/templates/elegant-resume-template/gcnbfnxkcwby
% CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
% Adaptations: standalone layout, single-column text, simplified contact/skills.
\documentclass[10pt,a4paper]{article}
\usepackage[margin=19mm,top=15mm,bottom=15mm]{geometry}
\usepackage{fontspec}
\usepackage{xcolor}
\definecolor{navyblue}{RGB}{0,54,123}
\setlength{\parindent}{0pt}
\setlength{\parskip}{3pt}
\setlength{\emergencystretch}{2em}
\raggedbottom
\clubpenalty=10000
\widowpenalty=10000
\pagestyle{empty}
\tracinglostchars=3
\makeatletter
\@beginparpenalty=10000
\makeatother
\newcommand{\cvsection}[1]{\par\medskip\noindent
  {\color{navyblue}\bfseries\itshape #1\par\vskip1pt\hrule}%
  \nobreak\smallskip}
\newenvironment{cvbullets}{\begin{list}{\textbullet}{%
  \setlength{\leftmargin}{1.4em}\setlength{\topsep}{2pt}%
  \setlength{\itemsep}{1pt}\setlength{\parsep}{0pt}\setlength{\partopsep}{0pt}}}{\end{list}}
\begin{document}
\begin{center}
  {\Large\bfseries\itshape\color{navyblue} ${name}}\par
  ${contacts}\par
  ${review_label}
\end{center}
${body}
\end{document}
""")

ESCAPES = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#", "$": r"\$",
    "%": r"\%", "&": r"\&", "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}


def tex_text(text):
    """Insert user and job text as text, including characters special to TeX."""
    return "".join(ESCAPES.get(c, c) for c in " ".join(text.split()))


def resume_body(resume, language):
    summary, education, experience, projects, skills, languages, publications = HEADINGS[language]
    yield r"\cvsection{" + summary + "}"
    yield tex_text(resume["candidate"]["summary"]) + "\n"
    for key, heading, title_fields, detail_fields in (
        ("education", education, ("degree", "institution"), ("dates", "location")),
        ("workExperience", experience, ("company", "role"), ("dates", "location")),
        ("projects", projects, ("name",), ()),
    ):
        entries = resume.get(key, [])
        if not entries:
            continue
        yield r"\cvsection{" + heading + "}"
        for entry in entries:
            title = " | ".join(tex_text(entry[k]) for k in title_fields if entry.get(k))
            yield r"\textbf{" + title + r"}\par\nobreak"
            details = " | ".join(tex_text(entry[k]) for k in detail_fields if entry.get(k))
            if details:
                yield r"\textit{" + details + r"}\par\nobreak"
            if key != "education" and entry.get("bullets"):
                yield r"\begin{cvbullets}"
                for bullet in entry["bullets"]:
                    yield r"\item " + tex_text(bullet["text"])
                yield r"\end{cvbullets}"
            yield r"\par\penalty0"
    if resume.get("skills"):
        yield r"\cvsection{" + skills + "}"
        for group, values in resume["skills"].items():
            yield tex_text(group + ": " + ", ".join(values)) + r"\par"
    if resume.get("languages"):
        yield r"\cvsection{" + languages + "}"
        for language in resume["languages"]:
            yield tex_text(language["name"] + " - " + language["level"]) + r"\par"
    if resume.get("publications"):
        yield r"\cvsection{" + publications + "}"
        for publication in resume["publications"]:
            yield tex_text(" | ".join(filter(None, (publication["title"], publication.get("venue"))))) + r"\par"


def compile_tex(tectonic, source, cache, *, offline):
    flags = ["--untrusted", "-Z", "deterministic-mode"]
    if offline:
        flags.append("--only-cached")
    try:
        result = subprocess.run(
            [tectonic, *flags, source.name], cwd=source.parent,
            env={**os.environ, "TECTONIC_CACHE_DIR": str(cache), "SOURCE_DATE_EPOCH": "1767225600"},
            capture_output=True, text=True, timeout=60 if offline else 240, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"LaTeX compilation could not finish for {source.name}") from error
    if result.returncode or re.search(r"Missing character:|Overfull \\[hv]box", result.stderr + result.stdout):
        # Compiler diagnostics may contain snippets of the user's résumé.
        raise ValueError(f"LaTeX compilation failed or text did not fit in {source.name}. Check the compiler cache, fonts and document layout.")
    if not source.with_suffix(".pdf").is_file():
        raise ValueError(f"LaTeX did not produce the PDF for {source.name}")


def prepare_latex(destination):
    tectonic = shutil.which("tectonic")
    if tectonic is None:
        raise ValueError("LaTeX delivery needs the Tectonic compiler in this execution environment")
    cache = Path(os.environ.get("TECTONIC_CACHE_DIR") or destination / ".latex-cache").resolve()
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="nightcrawler-tex-") as temp:
        source = Path(temp) / "setup.tex"
        source.write_text(PREAMBLE.substitute(
                name="Sample", contacts="Template setup", review_label=r"\smallskip\textbf{Draft for review}\par", body=(
                r"\cvsection{Sample}\textbf{Bold}\par\textit{Italic}\par"
                r"\begin{cvbullets}\item Sample text äöüß\end{cvbullets}"
            ),
        ), encoding="utf-8")
        try:
            compile_tex(tectonic, source, cache, offline=True)
        except ValueError:
            try:
                compile_tex(tectonic, source, cache, offline=False)
            except ValueError as error:
                raise ValueError("This host could not prepare the standard LaTeX fonts and packages") from error
    return tectonic, cache


def render_latex(item, folder, compiler, *, language="en", draft=False):
    candidate = item["resume"]["candidate"]
    contacts = "\\par\n".join(tex_text(candidate[key]) for key in (
        "location", "email", "phone", "linkedin", "github",
    ) if candidate.get(key))
    documents = {"resume": "\n".join(resume_body(item["resume"], language))}
    if "cover_letter" in item:
        cover = item["cover_letter"]
        documents["cover-letter"] = "\n".join([
            tex_text(cover["company"]) + r"\par",
            r"\cvsection{" + tex_text(cover["role"]) + "}",
            tex_text(cover.get("greeting", "Guten Tag," if language == "de" else "Dear Hiring Team,")) + r"\par",
            *(tex_text(p) + r"\par" for p in cover["paragraphs"]),
            tex_text(cover.get("closing", "Mit freundlichen Grüßen" if language == "de" else "Kind regards,")) + r"\par",
            tex_text(candidate["name"]) + r"\par",
        ])

    tectonic, cache = compiler
    suffix = ".de" if language == "de" else ""
    review_label = ""
    if draft:
        label = "Entwurf zur Prüfung" if language == "de" else "Draft for review"
        review_label = r"\smallskip\textbf{" + label + r"}\par"
    for kind, body in documents.items():
        source = folder / f"{kind}{suffix}.tex"
        source.write_text(PREAMBLE.substitute(name=tex_text(candidate["name"]), contacts=contacts,
                                              review_label=review_label, body=body), encoding="utf-8")
        compile_tex(tectonic, source, cache, offline=True)
