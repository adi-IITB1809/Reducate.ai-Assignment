"""Turn the PDF into data/pages.json. Already done for you: only rerun if the PDF changes.

Needs the free command line tool `pdftotext` (it ships with Git for Windows).
Usage: python prepare_document.py
"""
import json
import subprocess
from pathlib import Path

DATA = Path(__file__).parent / "data"
PDF = DATA / "aicte_btech_ai_ds_curriculum.pdf"
HEADER = "AICTE Model Curriculum for UG Degree Course"


def clean_page(text):
    """Drop the header and printed page number that repeat on every page."""
    lines = [" ".join(line.split()) for line in text.splitlines()]
    lines = [line for line in lines if line]
    if lines and lines[0].startswith(HEADER):
        lines = lines[1:]
        if lines and lines[0].isdigit():  # printed page number
            lines = lines[1:]
    return "\n".join(line for line in lines if set(line) != {"*"})


def main():
    # "-raw" keeps each label beside its value ("Course Code : ES203").
    # The default layout mode jumbles the course tables in this PDF.
    raw = subprocess.run(
        ["pdftotext", "-raw", "-enc", "UTF-8", str(PDF), "-"],
        capture_output=True, check=True,
    ).stdout.decode("utf-8")
    pages = raw.split("\f")[:-1]
    # "page" is the number a PDF viewer shows (printed number + 1).
    out = [{"page": n, "text": clean_page(t)} for n, t in enumerate(pages, 1)]
    out = [p for p in out if p["text"]]
    (DATA / "pages.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(pages)} pages read, {len(out)} with text saved")


if __name__ == "__main__":
    main()
