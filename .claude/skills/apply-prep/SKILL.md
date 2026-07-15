---
name: apply-prep
description: Overnight job-application prep for werkstudent/internship roles in Germany. Pulls LinkedIn jobs via Apify, ranks them, tailors the resume (EN+DE) per job, logs everything to the Google Sheet tracker, and writes a morning digest. Use when the user says "run apply-prep", "find jobs", "do the overnight run", or on the nightly schedule.
---

# apply-prep — overnight job application prep

Prepares tailored applications so the user wakes up and just clicks apply.
**Never auto-applies.** The user applies manually.

## Environment
- Run everything with the D-drive venv: `./.venv/Scripts/python.exe`
- Project root: `D:\Projects\claude stuff`
- All paths relative to project root. Everything stays on D drive.

## Inputs (already configured)
- `config.json` — search keywords, filters, ranking rules, volume cap, Google sheet.
- `base/base-resume.json` — source of truth for LOCKED FACTS (name, contact, employers,
  roles, dates, education) — identical across every segment.
- `segments/<slug>.json` — per-SEGMENT base resumes (own framing/summary/skills/bullet
  order). Each cluster tailors from its mapped segment (config.filters.segments; resolve
  with `scripts/segment.py --for "<Cluster>"` or `library.py --base "<Cluster>"`).
  A tech/analyst job pulls the tech (python) base, PM pulls project-management, client/BD
  pulls business-development — the base FOLLOWS the job's cluster (best-fit, no forced BD/PM).
- `base/tailoring-spec.md` — the rules for tailoring (incl. per-base `_segmentRules`
  and the no-white-space rule). READ THIS before tailoring.
- `.env` — Apify tokens (rotation handled by search.py).
- `.secrets/google-key.json` — Sheets service account.

## Steps (run in order)

### 0a. Skip if already done
If `runs/<today>/DONE` exists, today's run already completed — STOP immediately,
do nothing. (The launcher also checks this, but double-check here.)

### 0. Roll over the sheet (start of run)
```
./.venv/Scripts/python.exe scripts/tracker.py --rollover <YYYY-MM-DD>
```
Archives older daily tabs into `Past` and deletes them; creates today's tab.
The `Past` and `Backlog` tabs are preserved.

### 1. Pull jobs
```
./.venv/Scripts/python.exe scripts/search.py <YYYY-MM-DD>
```
Saves `runs/<date>/jobs.json`. Token rotation is automatic.

### 2. Filter + rank
```
./.venv/Scripts/python.exe scripts/rank.py <YYYY-MM-DD>
```
Saves `runs/<date>/ranked.json`. Each job has a `bucket`:
  - `"tailor"`  = top picks (count = config.filters.volume_cap) -> full resume + letter
  - `"backlog"` = next tier (config.filters.backlog_cap) -> Backlog tab, gets the
    matching (UNtailored) library cluster resume, no cover letter
Scoring blends profile-match + fewest applicants + recency, minus a penalty for
fluent-German-required roles. No-reposts is automatic (seen_links.txt).

### 2b. Log the backlog (link + score; resume cells filled later in 4b)
```
./.venv/Scripts/python.exe scripts/tracker.py --backlog-from runs/<date>/ranked.json
```
Writes each backlog row with the cluster in the note column. Resume EN/DE and
Cover letter cells are left BLANK here; step 4b attaches the matching library
cluster resume links. Backlog jobs are NEVER tailored and get NO cover letter —
they simply reuse the resume "db" (the library cluster resumes) by cluster.

### 3. Build cluster resumes (the library — REUSE first, generate only if needed)
Read `runs/<date>/tailor.json` (top jobs; each has `cluster`, `sources`, and its JD).
Collect the DISTINCT clusters among the top jobs. For EACH distinct cluster:
  - Check whether it needs (re)generating:
    ```
    ./.venv/Scripts/python.exe scripts/library.py --need "<Cluster Name>"
    ```
    Exit 0 = generate it. Exit 1 = a fresh one already exists -> REUSE, skip generation.
  - If it needs generating: resolve THIS cluster's SEGMENT base:
    ```
    SEG=$(./.venv/Scripts/python.exe scripts/library.py --base "<Cluster Name>")   # e.g. segments/python.json
    ```
    Following `base/tailoring-spec.md` (obey the segment's `_segmentRules`), tailor
    `$SEG` toward the CLUSTER ANGLE (use the cluster's theme/keywords from config as the
    target — NOT one company). Start from the SEGMENT base, never base/base-resume.json.
    Keep ALL bullets (full, descriptive — do not trim); leave NO white space.
    Write `library/<slug>.tailored.json` (EN) and `library/<slug>.tailored.de.json`
    (DE, `"lang":"de"`), guard both AGAINST THE SEGMENT BASE
    (`scripts/guard.py $SEG library/<slug>.tailored.json`), render both
    (`build_resume.py library/<slug>.tailored.json library/<slug>` and the `.de`),
    then `./.venv/Scripts/python.exe scripts/library.py --record "<Cluster Name>"`.
  This makes at most ~4 resumes for all 10 jobs (the big token saver). A resume is
  reused across days until `base-resume.json` changes (the library auto-detects).

### 4. Deliver each top job — STRICT one-at-a-time, with per-job resume tweaks
For EACH job in tailor.json, in rank order, FULLY deliver before starting the next
(if the token limit hits mid-run, every delivered job is complete in the sheet).
RESUME RULE: if `runs/<date>/<slug>/.delivered` already exists for a job, it was
fully delivered by an earlier (cut-short) run — SKIP it and move to the next.
  a. slug = `<company>-<short-title>`. Make `runs/<date>/<slug>/` only (NO G Drive folder).
     Write `job.md` (title, company, link(s), JD, cluster, why matched).
  b. PER-JOB resume tweak (start from cluster base, layer job-specific adjustments):
     - Get the cluster base via `library.py --get "<cluster>"` — read the cluster's
       `.tailored.json` as the STARTING POINT (not base-resume.json).
     - Apply LIGHT per-job tweaks following `base/tailoring-spec.md`:
         * Reorder bullets within each role so the most JD-relevant ones lead.
         * Tweak the summary (~3-5 sentences) to reflect this specific role's angle.
         * Reorder skills to surface the most relevant group/keywords first.
         * Do NOT drop bullets, invent facts, or change any locked fields.
     - Write the tweaked EN version to `runs/<date>/<slug>/resume.tailored.json`
       and the DE version to `runs/<date>/<slug>/resume.tailored.de.json`.
     - Guard BOTH against this job's SEGMENT base (resolve with
       `library.py --base "<cluster>"`): `scripts/guard.py <segment base> <tweaked.json>`
       → must PASS. (Locked facts are identical across segments, so this also protects them.)
     - Render BOTH: `build_resume.py runs/<date>/<slug>/resume.tailored.json
       runs/<date>/<slug>/resume` and the `.de` variant.
     - The library cluster files are NEVER modified — they stay as the reusable base.
  c. Generate a per-JOB cover letter (this company + role swapped in, personal touch),
     EN and/or DE, via build_coverletter.py into `runs/<date>/<slug>/cover_letter.pdf`.
  d. Log ONE row for this job via `tracker.py --job runs/<date>/<slug>/job-row.json`:
     - `job_link` = raw URL only (no "LinkedIn:" / "Indeed:" prefix). If multiple
       sources, use the best single URL.
     - `role` = the job title (NOT "title" — tracker reads the "role" key).
     - `resume_en` / `resume_de` / `cover_letter` = leave blank for now; step 4b fills them.
     - `notes` = cluster name + [WATCHLIST] if job.watchlist.
  e. This job is now COMPLETE — create an empty marker file
     `runs/<date>/<slug>/.delivered`. (This is the per-job checkpoint: a retry
     after a token-limit cut skips every folder that has one, per the RESUME RULE.)

### 4b. Publish PDFs to the private GitHub repo + write links into sheet
After all jobs are delivered, publish every job's PDFs to the PRIVATE GitHub repo
configured in `config.json` -> `github` ({owner, repo, branch, local_clone}) and
write clickable github.com links into the sheet:
```
./.venv/Scripts/python.exe scripts/upload_github.py <YYYY-MM-DD>
```
Files land at github.com/<owner>/<repo>/raw/<branch>/<date>/<slug>/resume.pdf etc.
The repo is PRIVATE, so `/raw/` links (served as application/pdf) open in the
browser PDF viewer only for the account owner while logged into GitHub (not public,
not search-indexed). This replaced the old GCS bucket (scripts/upload_public.py)
after its Google Cloud billing account closed; upload_public.py is kept only as a
fallback if GCS billing is ever restored. The script finds the date's job folders
AUTOMATICALLY (every `runs/<date>/<slug>/` with a job-row.json, in ranked.json
order) — nothing to edit. It uses the machine's existing `gh`/git auth to push, and
sheet writes still use the Google service account (Sheets API only). One-time
setup: create an EMPTY private repo, clone it locally, and set `config.github`.

This step ALSO does two things automatically:
  1. Publishes each library cluster resume (EN + DE) to a stable path
     github.com/<owner>/<repo>/raw/<branch>/library/<slug>.pdf (reusable "db").
  2. Back-fills THIS date's Backlog rows: for each backlog job it reads the cluster
     from the note column and writes the matching library resume links into
     Resume EN (col E) + Resume DE (col F). Backlog jobs are NOT tailored and get
     NO cover letter (col G stays blank) — they reuse the cluster resume as-is.

### 4c. Write the morning digest
Create `runs/<date>/digest.md`:
  - Top section: the tailored jobs (ranked), each with company, role, why-matched,
    applicantsCount, postedAt, links to the local PDFs and the job posting.
    Mark any [WATCHLIST] company (from config.filters.watchlist_flag) clearly.
  - Bottom section: the remaining kept-but-not-tailored jobs as a quick list
    (title, company, link) in case the user wants more.

### 5. Summarize to the user
Report: how many found / kept / tailored, any watchlist hits, where the digest is,
and confirm the Google Sheet was updated.

### 6. Mark done (CRITICAL for the self-retry schedule)
Only after EVERY tailor-bucket job has its `.delivered` marker (rendered, logged,
uploaded), create an empty marker file `runs/<today>/DONE`.
If the run was cut short (e.g. token/usage limit hit before all jobs finished),
do NOT create DONE — leave it missing so the next scheduled repeat resumes, and
the per-job `.delivered` markers make it skip straight to the unfinished jobs.

## Step 7: Apply (ON DEMAND ONLY — never part of the nightly run)
Runs only when the user explicitly asks ("apply to the marked jobs", "run the apply
step"). The user first reviews the morning sheet and types `yes` (or `y`/`x`) in the
`Apply?` column (K) on the jobs they want. Then:

### 7a. Build the queue (also stages CVs for upload)
PREREQUISITE (one-time): the browser session can only upload files from a folder that
has been CONNECTED to the session (the project folder is NOT auto-trusted). Connect
`config.apply.upload_dir` once (folder picker / request_directory). After that no
approval is needed.
```
./.venv/Scripts/python.exe scripts/apply_select.py <YYYY-MM-DD>
```
Writes `runs/<date>/apply-queue.json` (marked jobs + `job_md` + platform) AND copies
each job's 3 PDFs into `config.apply.upload_dir/<date>/<slug>/`, exposing them in the
queue as `resume_en_upload` / `resume_de_upload` / `cover_letter_upload`. Those are the
paths the apply step uploads FROM. Watchlist companies are auto-excluded; marked rows
with no matching run folder are reported as skipped. Run the apply step the SAME day as
the nightly run — postings expire within a few days.

### 7b. ONE-TIME confirmation gate
Read the queue and show the user the exact list it will submit to (company + role +
language). Proceed ONLY after a clear "go". This is the single human gate; there is no
per-application prompt after it.

### 7b2. Ban-risk pre-flight & safety checks (per job, AUTOMATIC — abort on any hit)
Before touching the apply controls on each job, run these checks. If ANY trips, do NOT
apply to that job: skip it, flag `Needs manual` with the reason, and move on. When in
doubt, skip — a missed application is recoverable, a banned account is not.
  - **Bot/anti-automation challenge:** any CAPTCHA, reCAPTCHA, "verify you are human",
    "unusual traffic", hCaptcha, Cloudflare challenge -> ABORT job (never solve it).
  - **Login / account wall:** if applying needs sign-in or creating an account -> ABORT
    (never enter credentials or register).
  - **Easy Apply / in-platform submit:** LinkedIn Easy Apply or any one-click in-platform
    apply -> ABORT (use external/normal apply only).
  - **Domain sanity:** the apply form's domain must plausibly belong to the employer or a
    known ATS (e.g. greenhouse, lever, personio, smartrecruiters, workday, softgarden,
    join.com). If it redirects somewhere unrelated/suspicious -> ABORT and ask the user.
  - **Rate / pace safety (whole run):** apply to ONE job at a time, never in parallel;
    do not rapid-fire. If a platform shows ANY warning ("applying too fast", temporary
    limit, soft block, security checkpoint) -> STOP THE ENTIRE RUN immediately and report,
    do not continue to the next job.
  - **Payment / ID:** if the form asks for bank details, ID/passport numbers, or any
    payment -> ABORT.
These checks are in addition to (not a replacement for) the start-of-run gate in 7b.

### 7c. Apply to each job (Claude-in-Chrome; `mcp__Claude_in_Chrome__*`)
Browser must be connected (`list_connected_browsers`). For EACH job in the queue, in
order:
  1. Open `job_link`. Read `job_md` to detect the posting LANGUAGE.
  2. LANGUAGE RULE (from `base/apply-profile.json`): German posting -> attach
     `resume_de` + the German cover letter and answer every free-text question IN
     GERMAN. Otherwise attach `resume_en` + English cover and answer in English.
  3. Use **NORMAL apply only** (the "Apply" / "Bewerben" button that redirects to the
     company site or external ATS). Works for LinkedIn, StepStone, and XING postings.
     - **NEVER use LinkedIn "Easy Apply"** (in-platform one-click submit) — account
       flag/ban risk. If a posting offers ONLY Easy Apply, SKIP + flag
       "Easy Apply only - manual".
     - Anything gated behind login, account creation, CAPTCHA, or a multi-step ATS
       account -> SKIP, do not attempt.
  4. On the external form, fill contact fields from `base/apply-profile.json` + locked
     resume facts; upload the correct-language resume from the queue's STAGED upload
     path (`resume_de_upload` for German postings, else `resume_en_upload`) and the
     cover letter (`cover_letter_upload`) where a field exists. Always upload from the
     `*_upload` paths (inside the connected `upload_dir`), never the `runs/` paths.
  5. Answer screening questions ONLY from `apply-profile.json` + resume facts. Standard
     answers: start = immediately / "ab sofort"; salary = 14 EUR/h (annual gross ~13000
     EUR if asked); German A1, English C1; ~15-20 h/week. If a REQUIRED question is not
     covered (or its profile value is still a `<<FILL>>` placeholder), SKIP + flag.
  6. **Auto-submit.** Then screenshot the confirmation to
     `runs/<date>/<slug>/apply-confirmation.png` (`preview_screenshot`/Chrome screenshot).
  7. Record the result (updates the daily row AND appends to the permanent `Applied`
     tab so we always know where we applied with which CV):
     ```
     ./.venv/Scripts/python.exe scripts/tracker.py --apply-result <result.json>
     ```
     result.json keys: `{date, job_link, company, role, platform, status, note,
     cv_used, cv_link, cover_letter, confirmation, applied_at}` where:
     - `cv_used` = "DE" or "EN" (per the language rule); `cv_link` = the matching
       `resume_de_url`/`resume_en_url` from the queue; `cover_letter` = `cover_letter_url`.
     - `confirmation` = the screenshot path.
     - success -> status `"Applied (auto)"`. skipped -> status `"Needs manual"`, note =
       reason (Easy-Apply-only / login / CAPTCHA / account / unanswerable question).

### 7d. Summarize
Report per job: Applied / Needs manual (+reason). Point to the confirmation screenshots
and the `Applied` tab.

### Apply-step HARD LIMITS (cannot be overridden, even by the user)
- NEVER use LinkedIn Easy Apply. Normal/external apply only.
- NEVER enter passwords, create accounts, solve CAPTCHAs, or enter bank/ID/payment
  details. Those jobs are skipped + flagged, never attempted.
- Only ever apply to jobs explicitly marked `yes` in the `Apply?` column.
- Watchlist (config `watchlist_flag`) companies are never auto-applied.

## Hard rules
- Never invent facts, inflate metrics, or change locked fields. The guard enforces
  this — if it fails, the tailoring is wrong, not the guard.
- The NIGHTLY run never applies or submits anything. Applying is a SEPARATE,
  explicit, user-triggered step (see "Step 7: Apply") that only ever touches jobs
  the user marked `yes` in the sheet's `Apply?` column.
- Keep all work on the D drive.
- If Apify returns 0 jobs (bad night), write a digest saying so and stop gracefully.

## Resume writing rules — PERMANENT, NO EXCEPTIONS

### Length lock — never cut short, never over-expand (STRICT, NO EXCEPTIONS)
The reference length for every section is the resume's BASE file — the SEGMENT base it
tailors from (`segments/<slug>.json`), or `base/base-resume.json` where no segment applies.
When tailoring for a specific job, each section's total content length — every work-experience
role, every project, skills, and the summary — must **NEVER drop below the base, and must NOT
be expanded much beyond it**. Reword and reorder freely to fit the JD, but keep the length of
each section roughly the same as the base. This holds even for a bullet that seems irrelevant
to the job: do not shorten it to save space, and do not pad it to fill space. The base file is
the single source of truth for how long each section should be — if the base has 4 bullets
for a given role, a tailored resume keeps ~4 bullets of similar length. Same for projects and
everything else. Length changes belong in the BASE file (a deliberate edit), never in a
tailored copy.

### Bullet length — ALWAYS keep the resume descriptive
Every bullet must be FULLY DESCRIPTIVE — the same length and detail level as the
corresponding bullet in the base file (segment base). Never shorten, trim, or summarise a
bullet below the base. If a bullet in the base is 2 lines, the tailored version must also be
2 lines. **KEEP EVERY BULLET. Never drop a bullet — not one, not a "clearly irrelevant" one.**
Every role AND both projects keep ALL of their base bullets in every tailored and
cluster resume. Reordering is allowed; dropping or shortening is NOT.

### Projects — never touch/thin the projects
NEVER include the Badminton Booking Bot or any personal hobby/automation project.
Only include: Agro-FarmCare (ML web app) and Decipher XML Macro Tool + Web Extension.
Reorder those two based on job relevance, but do not add or remove them, and KEEP
ALL bullets of BOTH projects, fully descriptive, in every resume (never trim to a
"top 3"). The projects section is always shown in full.

### No dashes
NEVER use em dashes (—) or en dashes (–) anywhere in resume or cover letter text.
Replace with a comma, a colon, or rewrite the sentence. Example:
  BAD:  "coordinating workflows and managing expectations — keeping delivery on track"
  GOOD: "coordinating workflows, managing expectations, and keeping delivery on track"

### Upload
PDFs go to the PRIVATE GitHub repo configured in `config.json` -> `github`
({owner, repo, branch, local_clone}) via scripts/upload_github.py. Uses the
`gh`/git auth already on the machine; no billing, no Drive, no OAuth token. Sheet
links are github.com `/raw/` URLs (served as application/pdf; open for the
logged-in owner only). Step 4b command:
`./.venv/Scripts/python.exe scripts/upload_github.py <YYYY-MM-DD>`
(Old GCS uploader scripts/upload_public.py is a fallback only — its bucket's
billing account is closed.)
