"""Regression tests for application delivery using only synthetic candidate data."""

import copy
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from deliver import build_delivery
from latex_delivery import tex_text
from package_skill import package
from search_plan import plan_search, tracker_rows
from trial_tracker import trial_write

ROOT = Path(__file__).resolve().parents[1]


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.batch = json.loads((ROOT / "skill/references/batch.example.json").read_text())
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name)

    def test_delivery_roundtrip_and_retry_are_identical(self):
        result = build_delivery(self.batch, self.output)
        original_zip = (result / "NightCrawler.zip").read_bytes()
        self.assertEqual(build_delivery(self.batch, self.output), result)
        self.assertEqual((result / "NightCrawler.zip").read_bytes(), original_zip)
        self.assertEqual(len(list(self.output.glob("batch-*"))), 1)
        with ZipFile(result / "NightCrawler.zip") as bundle:
            self.assertIsNone(bundle.testzip())
            manifest = json.loads(bundle.read("manifest.json"))
            for item in manifest["applications"]:
                self.assertTrue(bundle.read(item["resume"]).startswith(b"%PDF-"))
                self.assertTrue(bundle.read(item["cover_letter"]).startswith(b"%PDF-"))
            self.assertNotIn("batch.json", bundle.namelist())

    def test_new_resume_version_gets_a_new_delivery(self):
        original = build_delivery(self.batch, self.output)
        self.batch["applications"][0]["resume"]["candidate"]["summary"] += " Seeking a focused accounting role."
        revised = build_delivery(self.batch, self.output)
        self.assertNotEqual(original, revised)
        self.assertTrue((original / "NightCrawler.zip").exists())

    def test_corrupted_previous_output_is_preserved_and_reported(self):
        result = build_delivery(self.batch, self.output)
        (result / "NightCrawler.xlsx").write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "Existing delivery differs"):
            build_delivery(self.batch, self.output)
        self.assertEqual((result / "NightCrawler.xlsx").read_bytes(), b"corrupt")

    def test_bad_fact_or_claim_source_fails_before_output(self):
        for field in ("employer", "bullet", "skill", "confirmation"):
            batch = copy.deepcopy(self.batch)
            application = batch["applications"][0]
            if field == "employer":
                application["resume"]["workExperience"][0]["company"] = "Invented Employer"
            elif field == "bullet":
                application["resume"]["workExperience"][0]["bullets"][0]["id"] = "fabricated"
            elif field == "skill":
                application["resume"]["skills"]["Tools"].append("Unconfirmed Tool")
            else:
                batch["confirmed"] = False
            with self.subTest(field=field), self.assertRaises(ValueError):
                build_delivery(batch, self.output)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_job_formula_is_text_and_links_are_native(self):
        self.batch["applications"][0]["job"]["title"] = '=HYPERLINK("https://evil.invalid", "job")'
        self.batch["applications"][0].pop("cover_letter")
        self.batch["drive_links"] = {"job-1": {"resume": "https://drive.google.com/file/d/test-file/view"}}
        result = build_delivery(self.batch, self.output)
        with ZipFile(result / "NightCrawler.xlsx") as workbook:
            sheet = ET.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
            ns = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            self.assertEqual(sheet.findall(".//x:f", ns), [])
            self.assertEqual(sheet.find(".//x:c[@r='B6']/x:is/x:t", ns).text, self.batch["applications"][0]["job"]["title"])
            relationships = workbook.read("xl/worksheets/_rels/sheet1.xml.rels").decode()
            self.assertIn("https://drive.google.com/file/d/test-file/view", relationships)
        with ZipFile(result / "NightCrawler.zip") as bundle:
            self.assertEqual(len([n for n in bundle.namelist() if n.endswith("resume.pdf")]), 2)

    def test_reject_unsafe_links_and_duplicate_jobs(self):
        for link in ("javascript:alert(1)", "http://drive.google.com/file/d/id/view", "https://drive.google.com/file/d/id/view?token=secret"):
            batch = copy.deepcopy(self.batch)
            batch["drive_links"] = {"job-1": {"resume": link}}
            with self.subTest(link=link), self.assertRaises(ValueError):
                build_delivery(batch, self.output)
        self.batch["applications"].append(self.batch["applications"][0])
        with self.assertRaisesRegex(ValueError, "unique"):
            build_delivery(self.batch, self.output)

    def test_concurrent_retries_publish_one_complete_batch(self):
        # Initialize font registration once before simultaneous renders.
        build_delivery(self.batch, self.output / "font-init")
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: build_delivery(self.batch, self.output), range(2)))
        self.assertEqual(results[0], results[1])
        self.assertEqual(len(list(self.output.glob("batch-*"))), 1)

    def test_multiple_roles_at_same_company_and_render_field_allowlist(self):
        extra = copy.deepcopy(self.batch["base_resume"]["workExperience"][0])
        extra.update(id="exp2", role="Senior Accounting Assistant", dates="2025 - 2026")
        extra["bullets"] = [{"id": "exp2-b1", "text": "Reviewed month-end summaries."}]
        for resume in [self.batch["base_resume"]] + [a["resume"] for a in self.batch["applications"]]:
            resume["workExperience"].append(copy.deepcopy(extra))
            resume["candidate"]["linkedin"] = "https://linkedin.com/in/example"
            resume["candidate"]["github"] = "https://github.com/example"
        self.batch["applications"][0]["resume"]["education"][0].update(
            role="Chief Fiction Officer", company="Invented Employer",
            bullets=[{"id": "fake", "text": "Imaginary qualification."}],
        )
        self.batch["applications"][0]["job"]["providerAccessToken"] = "SHOULD_NEVER_LEAK"
        result = build_delivery(self.batch, self.output)
        from pypdf import PdfReader
        manifest = json.loads((result / "manifest.json").read_text())
        pdf = result / manifest["applications"][0]["resume"]
        text = "\n".join(p.extract_text() for p in PdfReader(pdf).pages)
        self.assertIn("Senior Accounting Assistant", text)
        self.assertIn("https://linkedin.com/in/example", text)
        self.assertIn("https://github.com/example", text)
        self.assertNotIn("Chief Fiction Officer", text)
        self.assertNotIn("Imaginary qualification", text)
        self.assertNotIn("Invented Employer", text)
        self.assertNotIn("SHOULD_NEVER_LEAK", (result / "manifest.json").read_text())

    def test_malformed_structures_fail_cleanly(self):
        for batch in ([], {**self.batch, "base_resume": None}, {**self.batch, "drive_links": None}):
            with self.assertRaises(ValueError):
                build_delivery(batch, self.output)

    def test_package_contains_only_the_runtime_and_synthetic_example(self):
        target = self.output / "skill.zip"
        package(target)
        with ZipFile(target) as bundle:
            self.assertEqual(len(bundle.namelist()), 10)
            self.assertIn("nightcrawler/references/first-run-tracker.md", bundle.namelist())
            self.assertIn("nightcrawler/scripts/trial_tracker.py", bundle.namelist())
            self.assertIn("nightcrawler/scripts/deliver.py", bundle.namelist())
            self.assertIn("nightcrawler/scripts/latex_delivery.py", bundle.namelist())
            self.assertIn("nightcrawler/scripts/search_plan.py", bundle.namelist())
            self.assertIn("nightcrawler/SKILL.md", bundle.namelist())
            bundle.extractall(self.output / "unpacked")
        self.assertTrue((self.output / "unpacked/nightcrawler/scripts/guard.py").is_file())

    def test_latex_escapes_text_and_missing_compiler_never_publishes(self):
        self.assertEqual(
            tex_text(r"\input{file} & 50%_# $~^"),
            r"\textbackslash{}input\{file\} \& 50\%\_\# \$\textasciitilde{}\textasciicircum{}",
        )
        with patch("latex_delivery.shutil.which", return_value=None):
            with self.assertRaisesRegex(ValueError, "needs the Tectonic compiler"):
                build_delivery(self.batch, self.output, latex=True)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_search_caps_drafting_and_reuses_resume_links_in_backup(self):
        jobs = []
        for n in range(50):
            jobs.append({"title": "Accountant", "companyName": "Example Employer",
                         "link": f"https://www.linkedin.com/jobs/view/accountant-{1000+n}",
                         "postedAt": f"2026-12-01T10:{n:02d}:00Z", "matches_filters": n != 0,
                         "fit": 100 - n if n else 100})
        duplicate = {**jobs[1], "link": "https://linkedin.com/jobs/view/1001?utm_source=tracking"}
        plan = plan_search([*jobs, duplicate], found_on="2026-12-03")
        self.assertEqual((plan["fetched"], plan["duplicates"]), (51, 1))
        self.assertEqual([job["fit"] for job in plan["main"]], list(range(90, 100)))
        self.assertEqual(len(plan["backup"]), 40)
        self.assertEqual(len(tracker_rows(plan)["Backup"]), 41)
        self.assertTrue(all(job["resume_from"] == plan["main"][0]["id"] for job in plan["backup"]))

        item = self.batch["applications"][0]
        item["job"] = {k: plan["main"][0][k] for k in ("title", "companyName", "link")}
        item["id"] = plan["main"][0]["id"]
        item["cover_letter"].update(company=item["job"]["companyName"], role=item["job"]["title"])
        self.batch["applications"] = [item]
        output = build_delivery(self.batch, self.output, search_plan=plan)
        with ZipFile(output / "NightCrawler.xlsx") as workbook:
            self.assertIn('name="Main"', workbook.read("xl/workbook.xml").decode())
            self.assertIn('name="Backup"', workbook.read("xl/workbook.xml").decode())
            links = workbook.read("xl/worksheets/_rels/sheet2.xml.rels").decode()
            self.assertEqual(links.count("/resume.pdf"), 40)
            self.assertNotIn("cover-letter.pdf", links)
        with ZipFile(output / "NightCrawler.zip") as built:
            self.assertEqual(len([p for p in built.namelist() if p.endswith(".pdf")]), 2)

        item["job"]["link"] = plan["backup"][0]["link"]
        with self.assertRaisesRegex(ValueError, "Only jobs on Main"):
            build_delivery(self.batch, self.output, search_plan=plan)
        self.batch["applications"] = [item] * 11
        with self.assertRaisesRegex(ValueError, "1 to 10"):
            build_delivery(self.batch, self.output)

    def test_bilingual_draft_sources_flow_and_stay_under_one_application(self):
        item = self.batch["applications"][0]
        item["variants"] = {language: {k: item[k] for k in ("resume", "cover_letter")} for language in ("en", "de")}
        self.batch["applications"] = [item]
        self.batch.update(confirmed=False, base_confirmed=True)

        def fake_compile(executable, source, cache, *, offline):
            self.assertTrue(offline)
            source.with_suffix(".pdf").write_bytes(b"%PDF-test")

        with patch("deliver.prepare_latex", return_value=("tectonic", self.output)), patch("latex_delivery.compile_tex", fake_compile):
            result = build_delivery(self.batch, self.output, latex=True, draft=True)
        manifest = json.loads((result / "manifest.json").read_text())
        self.assertEqual(manifest["status"], "draft_for_review")
        row, = manifest["applications"]
        for key in ("resume", "resume_de", "cover_letter", "cover_letter_de"):
            self.assertTrue((result / row[key]).is_file())
            source = (result / row[key + "_source"]).read_text()
            self.assertNotIn(r"\newpage", source)
            self.assertIn("Entwurf zur Prüfung" if key.endswith("_de") else "Draft for review", source)

    def test_trial_writes_literal_values_and_verifies_a_retry(self):
        jobs = [
            {"title": '=IMPORTDATA("https://example.invalid")', "companyName": "Example", "link": "https://example.invalid/job1"},
            {"title": "Accountant", "companyName": "Other Example", "link": "https://example.invalid/job2"},
            {"title": "Same posting", "companyName": "Other Example", "link": "https://example.invalid/job2#description"},
        ]
        args = {"spreadsheet_id": "test-sheet", "sheet_id": 25, "found_on": "2026-12-01", "jobs": jobs}
        first = trial_write(**args, existing_rows=[])
        self.assertEqual(len(first["expected_rows"]), 3)
        request = first["write"]["requests"][0]["updateCells"]
        self.assertEqual(request["rows"][1]["values"][2]["userEnteredValue"], {"stringValue": jobs[0]["title"]})
        self.assertEqual(first["tracker_url"], "https://docs.google.com/spreadsheets/d/test-sheet/edit#gid=25")
        # Sheets can omit the trailing cells of each row.
        readback = [first["expected_rows"][0], *[row[:9] for row in first["expected_rows"][1:]]]
        retry = trial_write(**args, existing_rows=readback)
        self.assertTrue(retry["verified"])
        self.assertIsNone(retry["write"])
        readback[1][8] = "Reviewed"
        with self.assertRaisesRegex(ValueError, "keep it intact"):
            trial_write(**args, existing_rows=readback)


if __name__ == "__main__":
    unittest.main()
