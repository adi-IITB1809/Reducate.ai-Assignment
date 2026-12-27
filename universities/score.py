"""Score private universities on fit for an AI enabled campus. Usage: python universities/score.py

Reads candidates.csv, writes university_scores.xlsx (needs openpyxl).
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).parent
WEIGHTS = {"state": 35, "ambition": 30, "engineering": 25, "ai": 10}
PARTNER_STATES = {"Gujarat", "Haryana", "Madhya Pradesh", "Odisha", "Rajasthan", "Uttar Pradesh"}
# These sites block automated visits, or the page had moved when opened on 27 December 2026.
SEARCH_ONLY = ("SR University", "Mahindra", "PES", "GITAM", "Kalinga", "Ramdeobaba", "Vignan")

WHY = {
    "Karunya Institute of Technology and Sciences":
        "Best score on every feature. It ties with Hindustan Institute; I put Karunya first because Hindustan is one of four Chennai universities on this list competing for the same students, while Karunya is the only one from Coimbatore.",
    "Anurag University":
        "Telangana has no Coding Pro partner. Anurag has a full Department of Artificial Intelligence, but sits in the 151-200 university band, below its engineering band of 101-150, so it has room and reason to climb.",
    "PES University":
        "Karnataka has no partner. Strong engineering (101-150) with a weaker overall position (151-200). It already teaches AI and ML at two campuses, so the pitch is AI exams and interviews on top, not a new degree.",
    "MIT World Peace University":
        "Maharashtra has no partner. Same gap between engineering (101-150) and overall rank (151-200), and it already runs an AI and Data Science B.Tech that a Centre of Excellence could strengthen.",
    "Amity University Kolkata":
        "West Bengal has no partner and this is the only private university from the state on this list. It already offers AI degrees. Risk: the Amity group may decide centrally, so ask early who signs.",
}


def band(rank):
    """'101-150' -> 101, '87' -> 87, '' -> None"""
    return int(rank.split("-")[0]) if rank else None


def ambition(rank):
    """Share of points for the NIRF university rank. Middle ranks fit best."""
    r = band(rank)
    if r is None:
        return 1 / 3
    return 0.4 if r <= 60 else 2 / 3 if r <= 100 else 1.0 if r < 151 else 26 / 30


def engineering(rank):
    """Share of points for the NIRF engineering rank."""
    r = band(rank)
    if r is None:
        return 0.2
    return 0.4 if r <= 60 else 0.72 if r <= 100 else 1.0 if r < 151 else 0.88 if r < 201 else 0.68


def features(row):
    return {"state": float(row["state"] not in PARTNER_STATES),
            "ambition": ambition(row["nirf_university_2025"]),
            "engineering": engineering(row["nirf_engineering_2025"]),
            "ai": float(bool(row["ai_degree_page"]))}


def rank_all(rows, weights):
    scored = []
    for row in rows:
        points = {k: round(v * weights[k], 1) for k, v in features(row).items()}
        scored.append({**row, **{f"p_{k}": v for k, v in points.items()},
                       "total": round(sum(points.values()), 1)})
    # Ties keep the order of candidates.csv. Two were ordered on purpose: Karunya before
    # Hindustan (see WHY), and Amity Patna and Jharkhand before Ajeenkya because each adds a new state.
    return sorted(scored, key=lambda r: -r["total"])


def best_per_state(ranked, n=5):
    """Coding Pro says it wants one AI campus in each state, so take one per state."""
    picks, seen = [], set()
    for r in ranked:
        if r["state"] not in seen:
            picks.append(r)
            seen.add(r["state"])
    return picks[:n]


def write(final, everyone):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    book = Workbook()

    def sheet(title, rows, widths):
        s = book.create_sheet(title)
        for r in rows:
            s.append(r)
        for i, w in enumerate(widths):
            s.column_dimensions["ABCDEFGHIJKLMN"[i]].width = w
        for cell in s[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="0B6B5D")
        for row in s.iter_rows():
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        s.freeze_panes = "A2"
        return s

    sheet("Top five", [["Pick", "University", "State", "Score", "Why it is at the top"]] +
          [[i, r["university"], r["state"], r["total"], WHY[r["university"]]]
           for i, r in enumerate(best_per_state(final), 1)], [6, 38, 16, 8, 95])

    head = ["Rank", "University", "City", "State", "NIRF 2025 university", "NIRF 2025 engineering",
            "New state (35)", "Room to climb (30)", "Engineering base (25)", "AI degree (10)",
            "Total (100)", "AI degree source", "How the source was checked"]
    rows = [head]
    for i, r in enumerate(final, 1):
        if not r["ai_degree_page"]:
            checked = "No AI degree page found"
        elif r["university"].startswith(SEARCH_ONLY):
            checked = "Found through web search; page did not open automatically"
        else:
            checked = "Page opened, 27 December 2026"
        rows.append([i, r["university"], r["city"], r["state"], r["nirf_university_2025"] or "not listed",
                     r["nirf_engineering_2025"] or "not listed", r["p_state"], r["p_ambition"],
                     r["p_engineering"], r["p_ai"], f"=SUM(G{i + 1}:J{i + 1})",
                     r["ai_degree_page"] or "none", checked])
    sheet("25 universities", rows, [6, 38, 15, 17, 13, 13, 11, 11, 13, 11, 10, 55, 30])

    sheet("Method", [["Feature", "Points", "How it is scored", "Why it matters", "Source"],
        ["New state", 35, "35 if Coding Pro lists no partner in the state, otherwise 0",
         "Coding Pro's site says it wants one AI campus in each state. A second one in the same state breaks that promise.",
         "codingpro.online/ai_campus and codingpro.online/campus"],
        ["Room to climb", 30, "NIRF 2025 university rank: 101-150 = 30, 151-200 = 26, 61-100 = 20, 1-60 = 12, not listed = 10",
         "Coding Pro sells better NAAC and NIRF results. Top universities build their own tools; unlisted ones may not be chasing rank yet.",
         "NIRF 2025 list as republished by dishastars.com (nirfindia.org blocked automated access)"],
        ["Engineering base", 25, "NIRF 2025 engineering rank: 101-150 = 25, 151-200 = 22, 61-100 = 18, 201-300 = 17, 1-60 = 10, not listed = 5",
         "B.Tech students are the first users of AI exams, AI interviews and job preparation.",
         "Same source, engineering list"],
        ["AI degree", 10, "10 if the university advertises an AI or data science degree, otherwise 0",
         "Shows leadership has already committed to AI. Low weight because almost everyone has one.",
         "Link in each row"],
        ["Left out: student strength", "", "Not scored",
         "Sources disagree too much. Hindustan Institute appears with anything from 1,510 to 7,321 students. A bad number is worse than none.", ""],
        ["Left out: existing partners", "", "Removed before scoring",
         "Coding Pro's 10 listed partner universities are already customers.", "codingpro.online/campus"],
        ["Selection", "", f"{len(everyone)} candidates scored, best 25 kept",
         "The candidate pool was chosen by hand, mostly from private universities in NIRF 2025, so a good fit outside it could be missing.",
         "candidates.csv"],
        ["Top five rule", "", "Highest score, one per state", "Follows the one campus per state goal.", ""]],
        [26, 8, 55, 65, 50])

    sheet("All candidates", [["University", "State", "Total", "Kept in the 25"]] +
          [[r["university"], r["state"], r["total"], "yes" if r in final else "no"] for r in everyone],
          [50, 20, 10, 16])
    del book["Sheet"]
    book.save(HERE / "university_scores.xlsx")


def main():
    with open(HERE / "candidates.csv", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    everyone = rank_all(rows, WEIGHTS)
    final = everyone[:25]
    for i, r in enumerate(final, 1):
        print(f"{i:2} {r['total']:5} {r['university']} ({r['state']})")
    print("\nTop five under other weights:")
    for name, w in {"mine": WEIGHTS, "all equal": dict.fromkeys(WEIGHTS, 25),
                    "ambition first": {"state": 25, "ambition": 45, "engineering": 20, "ai": 10},
                    "engineering first": {"state": 25, "ambition": 20, "engineering": 45, "ai": 10}}.items():
        print(f"  {name}: " + "; ".join(r["university"][:24] for r in best_per_state(rank_all(rows, w))))
    if "--no-excel" not in sys.argv:
        write(final, everyone)


if __name__ == "__main__":
    main()
