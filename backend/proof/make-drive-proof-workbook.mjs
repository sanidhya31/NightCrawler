import fs from "node:fs/promises";
import { join } from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const [outputDir, resultPath, jobPath] = process.argv.slice(2);
if (!outputDir) throw new Error("Usage: <output directory> [drive-result.json] [apify-job.json]");
const result = resultPath ? JSON.parse(await fs.readFile(resultPath, "utf8")) : null;
const link = result ? result.link : "synthetic-resume-v1.pdf";
if (result) {
  const url = new URL(link);
  if (url.protocol !== "https:" || !["drive.google.com", "drive.usercontent.google.com"].includes(url.host)) {
    throw new Error("Expected a Google Drive browser link");
  }
}
const job = jobPath ? JSON.parse(await fs.readFile(jobPath, "utf8")) : {
  title: "Accounting Assistant",
  companyName: "Example Company",
  link: "https://example.invalid/job",
};
if (![job.title, job.companyName, job.link].every((field) => typeof field === "string" && field.trim())) {
  throw new Error("Expected one job with title, companyName and link");
}

const workbook = Workbook.create();
const sheet = workbook.worksheets.add("Applications");
sheet.showGridLines = false;
sheet.getRange("A1:D2").values = [
  ["Job title", "Employer", "Posting", "Résumé"],
  [job.title, job.companyName, job.link, null],
];
// Only the validated destination is written as a formula. Job fields stay text.
sheet.getRange("D2").formulas = [[
  `=HYPERLINK("${link.replaceAll('"', '""')}","Open résumé PDF")`,
]];
sheet.getRange("A1:D2").format.rowHeight = 25;
sheet.getRange("A1:D2").format.verticalAlignment = "center";
sheet.getRange("A1:D1").format.fill = "#193951";
sheet.getRange("A1:D1").format.font = { bold: true, color: "#FFFFFF" };
sheet.getRange("A2:D2").format.fill = "#EFF6FA";
sheet.getRange("D2").format.font = { bold: true, color: "#175A93" };
sheet.getRange("A:A").format.columnWidth = 32;
sheet.getRange("B:B").format.columnWidth = 22;
sheet.getRange("C:C").format.columnWidth = 49;
sheet.getRange("C2").format.wrapText = true;
sheet.getRange("C2").format.autofitRows();
sheet.getRange("D:D").format.columnWidth = 22;
sheet.freezePanes.freezeRows(1);
workbook.recalculate();
await fs.mkdir(outputDir, { recursive: true });
const preview = await workbook.render({ sheetName: "Applications", range: "A1:D2", scale: 1.5 });
await fs.writeFile(join(outputDir, "workbook-preview.png"), new Uint8Array(await preview.arrayBuffer()));
const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(join(outputDir, "NightCrawler.xlsx"));
