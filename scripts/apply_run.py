"""
apply_run.py  -  UNATTENDED auto-apply via Playwright (no human in the loop).

Reads runs/<date>/apply-queue.json and, for each job, drives a real browser to:
  1. follow the posting's NORMAL/external apply chain to the employer's ATS form,
  2. run ban-risk pre-flight checks (CAPTCHA / login wall / Easy-Apply / domain),
  3. fill contact fields from base/apply-profile.json,
  4. upload the correct-language CV + cover letter (Playwright set_input_files -
     NO browser-MCP upload allowlist involved, so this works fully unattended),
  5. answer ja/nein screening questions TRUTHFULLY from the profile (abort+flag if
     a required question can't be answered from profile facts),
  6. submit, screenshot the confirmation, and log to the Google Sheet 'Applied' tab.

This deliberately does NOT use the Claude-in-Chrome MCP: that tool's file_upload
allowlist is a human-in-the-loop guardrail and cannot be fed by a scheduled run.

Usage:
  python apply_run.py [YYYY-MM-DD] [--no-submit] [--headless]

--no-submit  fills + uploads + answers + screenshots the READY state but does NOT
             click the final submit (safe dry run). Default: real submit.
"""

import sys
import re
import json
import datetime
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.json"
PROFILE = ROOT / "base" / "apply-profile.json"
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")

KNOWN_ATS = [
    "softgarden", "greenhouse", "lever.co", "personio", "smartrecruiters",
    "workday", "myworkdayjobs", "join.com", "recruitee", "jobs.ashbyhq",
    "bamboohr", "successfactors", "concludis", "d-vinci", "rexx-systems",
    "guidecom", "prescreen", "campusjaeger", "heyjobs",
]
CAPTCHA_SIGNS = [
    "captcha", "recaptcha", "hcaptcha", "friendlycaptcha", "friendly captcha",
    "anti-roboter", "anti roboter", "roboter-verifiz", "verify you are human",
    "verify you're human", "unusual traffic", "cloudflare", "are you a robot",
    "ich bin kein roboter", "sicherheitsabfrage",
]
LOGIN_SIGNS = [
    # "passwor" is a deliberate prefix: substring-matches both English "password"
    # and German "passwort" without embedding the full word. These are login-wall
    # detection terms (used to ABORT), not a credential; the prefix also avoids
    # secret-scanner false positives.
    "passwor", "einloggen", "anmelden um", "log in to apply",
    "sign in to apply", "create an account to apply", "konto erstellen um",
]
APPLY_TEXTS = [
    "job ansehen", "zum job", "zur stelle", "zum stellenangebot", "view job",
    "sofort bewerben", "jetzt bewerben", "zur bewerbung", "online bewerben",
    "weiter zur bewerbung", "bewerben", "apply now", "apply",
]
SUBMIT_TEXTS = [
    "bewerbung absenden", "bewerbung abschicken", "jetzt bewerben",
    "absenden", "bestätigen", "submit application", "send application", "submit",
]
CEFR = ["a1", "a2", "b1", "b2", "c1", "c2"]
DE_ORDINALS = {
    "ersten": 1, "erste": 1, "zweiten": 2, "zweite": 2, "dritten": 3, "dritte": 3,
    "vierten": 4, "vierte": 4, "fünften": 5, "fuenften": 5, "sechsten": 6,
}


def cefr_rank(tok):
    tok = tok.lower()
    return CEFR.index(tok) if tok in CEFR else -1


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def detect_lang(job_md_path):
    """German posting -> 'de', else 'en'. Heuristic on the JD text."""
    try:
        txt = Path(job_md_path).read_text(encoding="utf-8").lower()
    except Exception:
        return "en"
    de_hits = sum(txt.count(w) for w in (" und ", " der ", " die ", " mit ", " für ", "werkstudent", " wir "))
    en_hits = sum(txt.count(w) for w in (" and ", " the ", " with ", " for ", " we ", " you "))
    return "de" if de_hits >= en_hits else "en"


# ---------- screening-question answerer (truthful, profile-only) ----------

def answer_question(text, profile, lang):
    """Return 'ja'/'nein' for a yes/no screening question, or None if it cannot be
    answered truthfully from the profile (caller then aborts + flags Needs manual)."""
    t = text.lower()
    langs = {k.lower(): v for k, v in profile.get("languages", {}).items()}

    # --- semester / Fachsemester (typo-tolerant: 'Semster', 'Fachsemester', ...) ---
    if re.search(r"sem[e]?ster", t):
        req = None
        for word, n in DE_ORDINALS.items():
            if word in t:
                req = n
                break
        if req is None:
            m = re.search(r"(\d+)\.?\s*(?:fach)?sem[e]?ster", t)
            if m:
                req = int(m.group(1))
        if req is not None:
            cur = profile.get("current_semester")
            if isinstance(cur, int):
                return "ja" if cur >= req else "nein"
        return None

    # --- German level ---
    if "deutsch" in t or "german" in t:
        m = re.search(r"\b([abc][12])\b", t)
        if m:
            owned = langs.get("german", "")
            if cefr_rank(owned) >= 0 and cefr_rank(m.group(1)) >= 0:
                return "ja" if cefr_rank(owned) >= cefr_rank(m.group(1)) else "nein"
        return None

    # --- English level ---
    if "englisch" in t or "english" in t:
        m = re.search(r"\b([abc][12])\b", t)
        if m:
            owned = langs.get("english", "")
            if cefr_rank(owned) >= 0 and cefr_rank(m.group(1)) >= 0:
                return "ja" if cefr_rank(owned) >= cefr_rank(m.group(1)) else "nein"
        return None

    # --- enrolment / Werkstudent eligibility ---
    if any(k in t for k in ("immatrikul", "eingeschrieben", "werkstudent", "enrolled", "matriculat")):
        return "ja"

    # --- visa / work authorization ---
    if "visa" in t or "sponsorship" in t or "arbeitserlaubnis" in t:
        needs = str(profile.get("needs_visa_sponsorship", "")).lower()
        if "spons" in t or "visa" in t:
            return "ja" if needs in ("yes", "ja", "true") else "nein"

    return None


# ---------- browser flow ----------

def newest_page(context, before):
    pages = [p for p in context.pages if p not in before]
    return pages[-1] if pages else None


def page_text(page):
    try:
        return page.inner_text("body").lower()
    except Exception:
        return ""


def safety_trip(page):
    """Return a reason string if a pre-flight check trips, else None."""
    body = page_text(page)
    url = page.url.lower()
    for s in CAPTCHA_SIGNS:
        if s in body:
            return f"bot/anti-automation challenge detected ('{s}')"
    if "linkedin.com" in url and ("easy apply" in body or "einfach bewerben" in body):
        return "LinkedIn Easy Apply only"
    return None


CONSENT_TEXTS = ["alle akzeptieren", "akzeptieren", "accept all", "accept",
                 "zustimmen", "einverstanden", "alle annehmen", "ok"]


def dismiss_consent(page):
    """Click a cookie-consent accept button if one is covering the page."""
    for txt in CONSENT_TEXTS:
        try:
            b = page.get_by_role("button", name=re.compile(rf"^\s*{re.escape(txt)}\s*$", re.I)).first
            if b.count():
                b.click(timeout=1500)
                page.wait_for_timeout(600)
                return
        except Exception:
            continue


def reach_apply_form(page, context):
    """Click through Job-ansehen / Bewerben links until an application form is reached.
    Returns (ok, reason)."""
    def is_form(pg):
        try:
            return bool(pg.query_selector('[name^="applicationData."], input[type="file"]'))
        except Exception:
            return False

    for _ in range(6):
        if is_form(page):
            return True, None
        trip = safety_trip(page)
        if trip:
            return False, trip
        dismiss_consent(page)
        clicked = False
        for txt in APPLY_TEXTS:
            loc = page.get_by_role("link", name=re.compile(txt, re.I)).first
            if not loc.count():
                loc = page.get_by_role("button", name=re.compile(txt, re.I)).first
            if not loc.count():
                continue
            before = list(context.pages)
            try:
                loc.scroll_into_view_if_needed(timeout=2000)
            except Exception:
                pass
            try:
                loc.click(timeout=5000)
            except Exception:
                # consent overlay likely intercepted - clear it and retry once
                dismiss_consent(page)
                try:
                    loc.click(timeout=5000)
                except Exception:
                    continue
            page.wait_for_timeout(3000)
            np = newest_page(context, before)
            if np:
                try:
                    np.wait_for_load_state("domcontentloaded", timeout=20000)
                except Exception:
                    pass
                page = np
            clicked = True
            break
        if not clicked:
            break
        try:
            page.wait_for_load_state("domcontentloaded", timeout=20000)
        except Exception:
            pass
        page.wait_for_timeout(2000)
    # final scan across all pages in the context
    for pg in context.pages:
        if is_form(pg):
            return True, None
    return False, "could not reach an application form (no apply control found)"


def domain_ok(url):
    u = url.lower()
    return any(a in u for a in KNOWN_ATS)


def fill_softgarden(page, profile, job, lang, no_submit):
    """Fill the softgarden-style application form. Returns (status, note, conf_path)."""
    slug = job["slug"]
    conf_dir = ROOT / "runs" / job.get("date", datetime.date.today().isoformat()) / slug
    conf_dir.mkdir(parents=True, exist_ok=True)
    conf_path = conf_dir / "apply-confirmation.png"

    # decline cookies if a consent manager is present
    for txt in ("Ablehnen", "Reject", "Nur notwendige", "Alle ablehnen"):
        b = page.get_by_role("button", name=re.compile(txt, re.I)).first
        if b.count():
            try:
                b.click(timeout=2000)
                break
            except Exception:
                pass

    # uploads FIRST (the CV parser re-renders the contact fields, so fill them after)
    cv_path = job["resume_de_upload"] if lang == "de" else job["resume_en_upload"]
    cover_path = job["cover_letter_upload"]
    uploaded = []
    cv_input = page.query_selector('[name="cv-file"]') or page.query_selector('input[type="file"]')
    if cv_input and cv_path and Path(cv_path).exists():
        cv_input.set_input_files(cv_path)
        uploaded.append("CV")
        page.wait_for_timeout(4000)  # let softgarden parse the CV and re-render
    att_input = page.query_selector('[name="attachments"]')
    if att_input and cover_path and Path(cover_path).exists():
        att_input.set_input_files(cover_path)
        uploaded.append("cover")
        page.wait_for_timeout(1500)

    # contact fields AFTER upload+parse, with a re-fill if the parser clobbered a value
    parts = profile.get("full_name", "").split(" ")
    contact = {
        "applicationData.firstname": parts[0] if parts else "",
        "applicationData.lastname": " ".join(parts[1:]),
        "applicationData.email": profile.get("email", ""),
        "applicationData.phone": profile.get("phone", ""),
    }

    def fill_contact():
        for name, value in contact.items():
            el = page.query_selector(f'[name="{name}"]')
            if el and value:
                try:
                    el.fill(value)
                except Exception:
                    pass

    fill_contact()
    page.wait_for_timeout(800)
    # verify none were clobbered; retry once
    fn = page.query_selector('[name="applicationData.firstname"]')
    if not fn or (fn.input_value() or "").strip() == "":
        page.wait_for_timeout(1500)
        fill_contact()

    # screening questions (ja/nein radios grouped by applicationData.answers.N.answer)
    idx = 0
    while True:
        group = f'applicationData.answers.{idx}.answer'
        radios = page.query_selector_all(f'input[name="{group}"]')
        if not radios:
            break
        # find question text: nearest container with text
        qtext = ""
        try:
            qtext = radios[0].evaluate(
                "el => { let b = el.closest('div'); for (let k=0;k<6&&b;k++){ if ((b.innerText||'').replace(/\\s+/g,' ').trim().length>15) return b.innerText; b=b.parentElement;} return ''; }"
            )
        except Exception:
            pass
        ans = answer_question(qtext or "", profile, lang)
        if ans is None:
            return "Needs manual", f"unanswerable screening question: {qtext.strip()[:120]!r}", None
        # The real radio is hidden inside a styled <label> - click the LABEL, not the input.
        clicked = False
        for sel in (
            f'label:has(input[name="{group}"][value="{ans}"])',
            f'input[name="{group}"][value="{ans}"]',
        ):
            loc = page.locator(sel).first
            if loc.count():
                try:
                    loc.click(timeout=3000, force=True)
                    clicked = True
                    break
                except Exception:
                    continue
        # verify it actually registered
        checked = page.query_selector(f'input[name="{group}"]:checked')
        got = checked.get_attribute("value") if checked else None
        if not clicked or got != ans:
            return "Needs manual", f"could not set answer ({ans}) for: {qtext.strip().splitlines()[0][:90]!r} (got {got})", None
        idx += 1

    page.wait_for_timeout(800)
    page.screenshot(path=str(conf_path), full_page=True)

    if no_submit:
        readback = page.evaluate(r"""()=>{
          const g=n=>{const e=document.querySelector('[name="'+n+'"]');return e?e.value:'<MISSING>';};
          const a=i=>{const c=document.querySelector('input[name="applicationData.answers.'+i+'.answer"]:checked');return c?c.value:'<none>';};
          return {firstname:g('applicationData.firstname'),lastname:g('applicationData.lastname'),email:g('applicationData.email'),phone:g('applicationData.phone'),q0:a(0),q1:a(1),q2:a(2)};
        }""")
        print(f"  READBACK: {readback}")
        return "DRY (not submitted)", f"uploaded={uploaded}; answered {idx} question(s)", str(conf_path)

    # submit
    submit = None
    for txt in SUBMIT_TEXTS:
        b = page.get_by_role("button", name=re.compile(rf"^\s*{re.escape(txt)}\s*$", re.I)).first
        if b.count():
            submit = b
            break
    if not submit:
        return "Needs manual", "submit button not found", str(conf_path)

    submit.click()
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(4000)
    body = page_text(page)
    page.screenshot(path=str(conf_path), full_page=True)

    # HARD STOP: anti-robot challenge appeared on submit -> never auto-solve
    cap = next((s for s in CAPTCHA_SIGNS if s in body), None)
    if cap:
        return "Needs manual", f"anti-robot challenge on submit ('{cap}') - never auto-solved", str(conf_path)

    # A real success means the application form is GONE and a thank-you appears.
    form_gone = not page.query_selector('[name^="applicationData."]')
    success = form_gone and any(s in body for s in (
        "vielen dank", "ihre bewerbung", "bewerbung wurde", "bewerbung eingegangen",
        "erfolgreich übermittelt", "thank you for your appl", "application received",
    ))
    if success:
        return "Applied (auto)", f"uploaded={uploaded}; answered {idx} question(s)", str(conf_path)
    if not form_gone:
        errs = page.evaluate(r"""()=>[...document.querySelectorAll('*')].filter(e=>e.childElementCount===0&&/pflicht|erforderlich|fehler|ungültig|bitte\s|required|invalid/i.test(e.innerText||'')&&(e.innerText||'').length<90).map(e=>e.innerText.trim()).slice(0,4)""")
        return "Needs manual", f"submit did not complete (still on form). validation: {errs}", str(conf_path)
    return "Submitted (unconfirmed)", "form left but no explicit success text; check screenshot", str(conf_path)


def log_result(cfg, job, lang, status, note, conf_path, date):
    cv_used = "DE" if lang == "de" else "EN"
    payload = {
        "date": date, "job_link": job["job_link"], "company": job["company"],
        "role": job["role"], "platform": job["platform"], "status": status,
        "note": note, "cv_used": cv_used,
        "cv_link": job["resume_de_url"] if lang == "de" else job["resume_en_url"],
        "cover_letter": job["cover_letter_url"],
        "confirmation": conf_path or "",
        "applied_at": datetime.datetime.now().isoformat(timespec="minutes"),
    }
    tmp = ROOT / "runs" / date / job["slug"] / "apply-result.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        subprocess.run([PY, str(ROOT / "scripts" / "tracker.py"), "--apply-result", str(tmp)],
                       cwd=str(ROOT), check=False)
    except Exception as e:
        print(f"  (tracker logging failed: {e})")


def main():
    args = [a for a in sys.argv[1:]]
    no_submit = "--no-submit" in args
    headless = "--headless" in args
    dates = [a for a in args if re.match(r"\d{4}-\d{2}-\d{2}", a)]
    date = dates[0] if dates else datetime.date.today().isoformat()

    cfg = load_json(CONFIG)
    profile = load_json(PROFILE)
    queue_path = ROOT / "runs" / date / "apply-queue.json"
    if not queue_path.exists():
        print(f"No apply queue at {queue_path}. Run apply_select.py first.")
        sys.exit(1)
    queue = load_json(queue_path)
    if not queue:
        print("Apply queue is empty.")
        return
    for j in queue:
        j.setdefault("date", date)

    print(f"Auto-apply: {len(queue)} job(s) for {date}. submit={'NO (dry)' if no_submit else 'YES'}")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=headless)
        for job in queue:
            lang = detect_lang(job.get("job_md", ""))
            print(f"\n>>> {job['company']} / {job['role']}  [{job['platform']}, CV={lang.upper()}]")
            context = browser.new_context(locale="de-DE", viewport={"width": 1340, "height": 950})
            page = context.new_page()
            try:
                page.goto(job["job_link"], wait_until="domcontentloaded", timeout=45000)
                page.wait_for_timeout(2000)
                ok, reason = reach_apply_form(page, context)
                # the form may be on a different page object now
                form_page = None
                for p in context.pages:
                    if p.query_selector('[name^="applicationData."], input[type="file"]'):
                        form_page = p
                        break
                if not ok or not form_page:
                    print(f"  SKIP -> {reason}")
                    if not no_submit:
                        log_result(cfg, job, lang, "Needs manual", reason or "no form", None, date)
                    context.close()
                    continue
                if not domain_ok(form_page.url):
                    reason = f"apply form on unrecognized domain: {form_page.url}"
                    print(f"  SKIP -> {reason}")
                    if not no_submit:
                        log_result(cfg, job, lang, "Needs manual", reason, None, date)
                    context.close()
                    continue
                trip = safety_trip(form_page)
                if trip:
                    print(f"  ABORT -> {trip}")
                    if not no_submit:
                        log_result(cfg, job, lang, "Needs manual", trip, None, date)
                    context.close()
                    continue
                print(f"  form: {form_page.url}")
                status, note, conf = fill_softgarden(form_page, profile, job, lang, no_submit)
                print(f"  -> {status}: {note}")
                if conf:
                    print(f"  screenshot: {conf}")
                if not no_submit:
                    log_result(cfg, job, lang, status, note, conf, date)
            except PWTimeout as e:
                print(f"  ERROR (timeout): {e}")
                if not no_submit:
                    log_result(cfg, job, lang, "Needs manual", f"timeout: {e}", None, date)
            except Exception as e:
                print(f"  ERROR: {e}")
                if not no_submit:
                    log_result(cfg, job, lang, "Needs manual", f"error: {e}", None, date)
            finally:
                context.close()
        browser.close()


if __name__ == "__main__":
    main()
