"""Generate two deterministic one-page PDFs for the GitHub archive proof."""

import argparse
from hashlib import sha256
from pathlib import Path


def make_pdf(revision: int) -> bytes:
    page = (
        b"BT /F1 18 Tf 60 720 Td (NightCrawler synthetic resume) Tj "
        b"0 -30 Td (Jordan Example - Accounting) Tj "
        + f"0 -30 Td (Test fixture, revision {revision}) Tj ET\n".encode("ascii")
    )
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(page)} >>\nstream\n".encode("ascii")
        + page
        + b"endstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, entry in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode("ascii") + entry + b"\nendobj\n")

    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for disposable fixtures")
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    for revision in (1, 2):
        pdf = make_pdf(revision)
        path = output / f"synthetic-resume-v{revision}.pdf"
        path.write_bytes(pdf)
        print(f"{sha256(pdf).hexdigest()}  {path}")
