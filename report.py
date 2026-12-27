"""Combine the saved answers with the marks and print the before/after table.

  python report.py            print the table
  python report.py --excel    also write evaluation/evaluation_sheet.xlsx (needs openpyxl)
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent / "evaluation"
RUNS = ("before", "after")
TYPES = ("easy", "hard", "not in document")


def load():
    with open(HERE / "marks.csv", encoding="utf-8-sig", newline="") as file:
        marks = {m["id"]: m for m in csv.DictReader(file)}
    runs = {n: json.loads((HERE / f"run_{n}.json").read_text(encoding="utf-8")) for n in RUNS}
    return marks, runs


def summary(marks, runs):
    def total(run, column, kind=None):
        return sum(float(marks[r["id"]][f"{run}_{column}"] or 0)
                   for r in runs[run]["rows"] if kind in (None, r["type"]))

    lines = [("Chunk size (words)", *(str(runs[n]["chunk_words"]) for n in RUNS))]
    n = len(marks)
    lines.append(("Accuracy", *(f"{total(r, 'mark'):g}/{n} ({total(r, 'mark') / n:.0%})" for r in RUNS)))
    for kind in TYPES:
        size = sum(r["type"] == kind for r in runs["before"]["rows"])
        lines.append((f"- {kind}", *(f"{total(r, 'mark', kind):g}/{size}" for r in RUNS)))
    lines.append(("Made something up", *(f"{total(r, 'made_up'):g}/{n} ({total(r, 'made_up') / n:.0%})" for r in RUNS)))
    lines.append(("Cited a page that supports the answer", *(f"{total(r, 'page_ok'):g}/20" for r in RUNS)))
    times = {r: [x["seconds"] for x in runs[r]["rows"]] for r in RUNS}
    lines.append(("Average response time", *(f"{sum(times[r]) / n:.1f} s" for r in RUNS)))
    lines.append(("Slowest response", *(f"{max(times[r]):.1f} s" for r in RUNS)))
    lines.append(("Memory used by the model", *(f"{runs[r]['model_memory_gb']} GB" for r in RUNS)))
    return lines


def excel(marks, runs):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook()
    top, sheet = book.active, book.create_sheet("All 25 questions")
    top.title = "Summary"
    head = ["ID", "Type", "Question", "Correct answer", "Page"]
    for r in RUNS:
        size = runs[r]["chunk_words"]
        head += [f"{r.title()} ({size} words): answer", "Mark", "Made up", "Page supports it", "Seconds"]
    head.append("Marking note")
    sheet.append(head)
    for a, b in zip(runs["before"]["rows"], runs["after"]["rows"]):
        m, row = marks[a["id"]], [a["id"], a["type"], a["question"], a["expected_answer"],
                                  int(a["answer_page"]) if a["answer_page"] else "none"]
        for r, x in zip(RUNS, (a, b)):
            ok = m[f"{r}_page_ok"]
            row += [x["answer"], float(m[f"{r}_mark"]), int(m[f"{r}_made_up"]),
                    int(ok) if ok else "n/a", x["seconds"]]
        sheet.append(row + [m["note"]])

    q = "'All 25 questions'!"
    top.append(["Measure", "Before", "After"])
    top.append(["Chunk size (words)", *(runs[r]["chunk_words"] for r in RUNS)])
    top.append(["Accuracy", *(f"=SUM({q}{c}2:{c}26)/25" for c in "GL")])
    for kind in TYPES:
        top.append([f"Marks: {kind}", *(f'=SUMIF({q}B2:B26,"{kind}",{q}{c}2:{c}26)' for c in "GL")])
    top.append(["Answers with something made up", *(f"=SUM({q}{c}2:{c}26)/25" for c in "HM")])
    top.append(["Cited page supports the answer (of 20)", *(f"=SUM({q}{c}2:{c}26)" for c in "IN")])
    top.append(["Average response time (seconds)", *(f"=AVERAGE({q}{c}2:{c}26)" for c in "JO")])
    top.append(["Slowest response (seconds)", *(f"=MAX({q}{c}2:{c}26)" for c in "JO")])
    top.append(["Memory used by the model (GB)", *(runs[r]["model_memory_gb"] for r in RUNS)])
    for note in ("", "Marks: 1 correct, 0.5 partly correct, 0 wrong. Only the chunk size changed between runs.",
                 f"Model: {runs['before']['model']} running locally through Ollama."):
        top.append([note])
    for cell in ("B3", "C3", "B7", "C7"):
        top[cell].number_format = "0%"
    for cell in ("B9", "C9", "B10", "C10"):
        top[cell].number_format = "0.0"
    for s, widths in ((top, [44, 12, 12]),
                      (sheet, [6, 16, 42, 38, 7, 46, 7, 9, 13, 9, 46, 7, 9, 13, 9, 48])):
        for i, w in enumerate(widths, 1):
            s.column_dimensions[get_column_letter(i)].width = w
        for cell in s[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="0B6B5D")
        for row in s.iter_rows():
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=s is sheet or cell.row == 1)
    sheet.freeze_panes = "D2"
    path = HERE / "evaluation_sheet.xlsx"
    book.save(path)
    print(f"Saved {path}")


if __name__ == "__main__":
    marks, runs = load()
    print("| Measure | Before | After |\n|---|---|---|")
    for line in summary(marks, runs):
        print("| " + " | ".join(line) + " |")
    if "--excel" in sys.argv:
        excel(marks, runs)
