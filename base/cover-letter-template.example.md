# Cover Letter Template — Modular Framework (EXAMPLE)

Copy this to `base/cover-letter-template.md` and fill in the placeholders with your
own story. The real file is gitignored so your personal details stay off the repo.

The skill generates `cover-letter.md` (EN) and `cover-letter.de.md` per job. The
renderer (`scripts/build_coverletter.py`) only lays out the letterhead + paragraphs
+ regards; the letterhead (name + contact) is pulled automatically from
`base-resume.json`. THIS file defines the voice and the section plan.

The letter is **modular**: a FIXED personal brand that stays consistent across every
application, with only the company-specific sections swapped per JD. Write your
personal brand in one line, e.g. *someone who dislikes repetitive work, automates and
improves processes, learns quickly, and builds practical solutions.* A consistent,
specific brand beats the generic "motivated student passionate about technology"
letter recruiters see hundreds of.

## Global rules
- Read like a real, confident, genuine person. AVOID generic AI-generated phrases
  and clichés.
- **No dashes as sentence breaks** (no em-dashes, no " - "). Use commas, colons, and
  full stops. Genuinely hyphenated words (problem-solving, higher-value, long-term)
  are fine.
- ~350-450 words, one page.
- Honesty: never exaggerate experience. Locked facts match the resume (employers,
  roles, dates, education). Never invent metrics.
- Never mention any AI assistant or how anything was built.
- A hobby / side project lives ONLY in cover letters, never in the resume.
- German posting -> the WHOLE letter in German; keep contact details, the target
  company name, and CEFR levels as-is.

## The 6 sections

**IMPORTANT — sections 1 and 4 must NOT overlap.** Section 1 = why THIS company and
its world attract you (mission, product, domain, environment). Section 4 = the
concrete TASKS of the role and why doing that work excites you. Never list the role's
duties in section 1, and never re-pitch the company in section 4.

### 1. Opening — why THIS company / domain (TAILORED)
Name the position + company, then what genuinely draws you to THIS company and the
world it operates in: a REAL detail from the mission / product / domain / team, and
why that environment appeals to how you like to work. Keep it about attraction and
fit, NOT a list of the job's responsibilities (those belong in section 4).

### 2. Core story — your motivation, LIGHTLY MOLDED to the job (near-fixed spine)
Keep a constant spine describing what genuinely motivates you (your personal brand).
Example spine: what motivates you is finding better ways to solve repetitive
problems; whenever a task needs the same manual effort again and again, you start
looking to simplify or automate it, and you have carried that into your professional
experience (reference your employers from `base-resume.json` at an OVERVIEW level:
name them but do not lean on one, list titles, cite metrics, or enumerate tasks).
- **Bend the spine toward THIS job and show interest.** Add one clause connecting
  your motivation to the role's world (e.g. for PM: "keeping delivery on track is
  making recurring reporting and follow-ups run smoothly"; for data: "clean,
  repeatable data workflows").

### 3. Proof — evidence, MOLDED toward the role (near-fixed spine)
Show, don't just claim. Point to a real personal side project you built to fix a
recurring problem you ran into (keep it generic if you prefer; NEVER mention AI or how
it was built). State the skills your academic + professional experience gave you
(software development, problem-solving, process improvement, working with technical
systems, quick tool uptake, or whatever is true for you).
- **Tie the takeaway to what THIS role needs and show interest**, so the proof points
  at the job rather than floating free.

### 4. Why this role — the concrete tasks FROM THE JD (TAILORED, distinct from section 1)
One short paragraph about the ACTUAL work of THIS posting and why doing it excites
you. **This is where the letter must prove it read the JD:** pull 3-4 concrete
responsibilities or tools NAMED in the posting and reflect them back (honestly, never
claiming a tool your base does not support). Do not settle for generic role language.
- **Project / delivery / coordination:** name the real duties the JD lists (meetings
  and action points, status reports, stakeholder updates, documentation/version
  control, dashboards, cross-functional work) and any named tools.
- **Data / tech / analytics:** name the real data sources, reporting, dashboards,
  analyses, or pipelines the JD lists and connect them to measurable impact.
- **Product:** name the real duties (user research, requirements, working with
  engineering) and tie to user/business value.
- Keep it truthful and one short paragraph; specific beats broad.

### 5. Location / flexibility (CONDITIONAL — include only what applies)
- **If the city is far from your home city** (`base-resume.json` candidate.location):
  acknowledge the role is based in <City>; you are based elsewhere but fully flexible
  on travel and relocation, prepared to commute or relocate and adjust your schedule
  to the team's needs.
- **If a working-student / part-time role:** you value flexibility and long-term
  commitment and can balance your studies while being a reliable contributor.
- Skip entirely when neither applies (near/remote role, nothing to add).

### 6. Closing (COMMON)
Offer your curiosity, problem-solving mindset, and enthusiasm for continuous
improvement; thank them and say you look forward to discussing how you can support
their work.
Kind regards,
<Name>

## What is fixed vs swapped
- **Fixed / reused every time:** sections 2 (core story), 3 (proof), 6 (closing).
- **Tailored per JD:** section 1 (opening) and section 4 (why this role).
- **Conditional:** section 5 (location/flexibility).
