# Tailoring Spec — how to tailor a resume to a job

This is the rulebook the tailoring step MUST follow for every job. The goal:
re-angle the resume toward the target role **without ever inventing facts**.

## Inputs
- `base/base-resume.json` — the source of truth (locked facts).
- A job description (title, company, responsibilities, keywords).

## Candidate positioning (keep the core intact)
Read the candidate's positioning from `base-resume.json` — its `summary` and the
optional `_targeting` field (background, skill levels, and the type of roles they
target). Lead with the strengths that fit the target; never overstate a skill level
beyond what the base supports.

## Outputs (per job)
- `resume.tailored.json` — English tailored resume.
- `resume.tailored.de.json` — German translation of the tailored resume.
- Both rendered to PDF via `scripts/build_resume.py`.
- Both MUST pass `scripts/guard.py` before they count as done.

## What you MAY change
1. **Summary** — rewrite to lead with the angle the job wants. Stay truthful to the
   base facts. ~3-5 sentences.
2. **Bullet wording and order** — reword bullets to surface relevant skills first;
   reorder so the most relevant bullets lead. **KEEP EVERY BULLET. Never drop, trim,
   summarise, or shorten a bullet — not even one, not even a "clearly irrelevant" one.**
   Every role and every project keeps ALL of its base bullets, fully descriptive, at
   the same length and detail as base-resume.json. Reorder for angle; never thin out.
   A reader must always see the full picture of what was done.
3. **Skills grouping/labels/order** — regroup and relabel skill categories to match
   the job's language (e.g. "Project and Delivery" for a PM role). You may surface
   skills that are genuinely implied by the base resume. Do not invent tools the
   candidate has never used.
4. **Project selection/order and stack labels** — pick the most relevant projects
   first; relabel the stack line to highlight relevant tech (still truthful).

## Segment base resumes (`_segmentRules`)
A base resume may be a **segment** file (a base tuned for one role family, e.g.
Business Development / Project Management). If the base JSON carries a
`_segmentRules` object, treat every rule in it as MANDATORY on top of this spec.
Segment rules are stricter, not looser — where a segment rule and a general rule
disagree, the segment rule wins, but a segment rule may never authorise inventing
facts or changing a locked field. Typical segment rules:
- keep a section's total content length at or above the base (never shrink it);
- keep certain sections (e.g. projects) untouched unless a rule explicitly allows it;
- preserve a human "personal touch" sentence in the summary and only tailor the rest.

## Length lock — never cut short, never over-expand (STRICT)
The BASE file (the segment base a job tailors from, else `base-resume.json`) is the single
source of truth for how long each section should be. When tailoring:
- Each section's total content length — every work-experience role, every project, skills,
  and the summary — must **NEVER drop below the base**, and must **NOT be expanded much
  beyond it**. Keep it roughly the same length as the base.
- Reword and reorder freely to fit the JD; that is where tailoring happens. But do not shorten
  a bullet to save space, and do not pad one to fill space, even if it seems irrelevant.
- If the base role has N bullets, the tailored role keeps ~N bullets of similar length.
- Any deliberate change to a section's length belongs in the BASE file, never in a tailored
  copy. (Bases are curated by the user; e.g. the business-development base is locked.)

## Layout & white space (NO GAPS)
The rendered resume MUST read as one continuous document — **never leave visible white
space or gaps** between or inside sections. Do not pad, do not shorten a section so far
that the page opens up a gap, and do not reorder sections in a way that strands a header
at the bottom of a page. Content flows top to bottom with no empty bands. If tailoring a
section shorter would create a gap, keep it at its base length instead.

## What you MUST NOT change (LOCKED)
These must be byte-identical to `base-resume.json`:
- `candidate.name`, `email`, `phone`, `linkedin`, `github`, `location`, `photo`
- Every `workExperience[].company`, `role`, `dates`, `location`
- Every `education[]` entry (degree, institution, location, dates)
- Never add a job, employer, degree, or date that is not in the base.
- Never inflate metrics (the "~40%" stays "~40%", never becomes "60%").
- Never claim a language level or skill the base does not support.

## Bullet ids
Keep the base `id` on each bullet you reuse (e.g. `exp_001_b005`). This lets the
guard confirm you only used real bullets. Do not create new ids.

## Tone
Mix of professional + clear + slightly punchy. No fluff, no buzzword salad.
Use small hyphens "-", never em-dashes. Avoid unnecessary hyphenation.

## German version (`.de.json`)
- Translate `summary`, bullet `text`, skill category labels, and skill values where
  natural into professional German.
- Language `level` values that are CEFR codes (A1, A2, B1, B2, C1, C2) stay
  IDENTICAL in both languages — never translate them. Translate only the language
  NAMES (English→Englisch, German→Deutsch).
- KEEP locked facts identical and in original form: company names, role titles,
  dates, locations, degree names, contact details. (Do NOT translate "Analyst",
  "M.Sc. Data Science", company names, etc.)
- Keep technical terms that German tech CVs normally keep in English
  (Python, Machine Learning, Stakeholder, Reporting, etc.).

## Definition of done
1. `resume.tailored.json` and `resume.tailored.de.json` both written.
2. `python scripts/guard.py base/base-resume.json <tailored.json>` → PASS for both.
3. Both PDFs render without error.
