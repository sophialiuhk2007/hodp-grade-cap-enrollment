"""Independent check of the headline numbers.

Re-computes them straight from the raw CSVs with the standard library only. It
shares no code with the gradecap package, so a bug in one is unlikely to be
copied into the other. Exits with an error if any number differs from
results/findings.json.

    python scripts/verify.py
"""
import csv
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RAW = Path(os.environ.get("GRADECAP_DATA", REPO / "data" / "raw"))
FILES = {"F21": "F21.csv", "S22": "S22.csv", "F22": "F22.csv", "S23": "S23.csv", "F23": "F23.csv",
         "S24": "S24.csv", "F24": "F24.csv", "S25": "S25.csv", "F25": "F25.csv", "S26": "S26.csv",
         "F26": "F26_2026-10-06.csv", "S27": "S27_2026-11-19.csv"}
COMPARABLE = [t for t in FILES if t != "S27"]
ALIAS = {"FRSEMR": "FYSEMR", "HSEMR-EL": "FYSEMR", "HSEMR-LE": "FYSEMR", "AAAS": "AFRAMER", "ECE": "ENG-SCI"}
SUP = re.compile(r"(reading\s*(and|&)\s*research|supervised\s+read|^research$|graduate\s+research"
                 r"|research-related|dissertation|direction\s+of|directed\s+(writing|study|research)"
                 r"|independent\s+(study|research|work)|experiential\s+study|general\s+examination"
                 r"|thesis\s+research)", re.I)


def rows(name):
    with open(RAW / name, encoding="latin-1", newline="") as fh:
        hdr = None
        for r in csv.reader(fh):
            if not r:
                continue
            if hdr is None:
                if r[0] in ("Class Number", "Course ID"):
                    hdr = r
                continue
            if r[0].strip().isdigit():
                yield dict(zip(hdr, r))


D = {}
for t, name in FILES.items():
    out = []
    for r in rows(name):
        parts = r["Course Title"].strip().split(None, 1)
        subj = ALIAS.get(parts[0], parts[0])
        cat = parts[1].strip().upper() if len(parts) > 1 else ""
        num = re.search(r"\d+", cat)
        out.append({"course": f"{subj} {cat}", "subj": subj, "num": int(num.group()) if num else None,
                    "dept": r["Course Department"].strip(), "u": int(r["UGrad"] or 0),
                    "tot": int(r["Total"] or 0), "name": r["Course Name"] or ""})
    D[t] = out

F = json.loads((REPO / "results" / "findings.json").read_text())
fails = []


def check(label, mine, theirs, tol):
    ok = theirs is not None and abs(mine - theirs) <= tol
    print(f"  {'ok ' if ok else 'FAIL'} {label:<48} verify={mine:<10.4g} pipeline={theirs}")
    if not ok:
        fails.append(label)


print("CS share of undergraduate enrollments (%)")
for t in FILES:
    tot = sum(x["u"] for x in D[t])
    cs = sum(x["u"] for x in D[t] if x["dept"] == "Computer Science")
    check(t, 100 * cs / tot, F["cs_share"][t], 0.006)

print("Sections per term")
for t in FILES:
    check(t, len(D[t]), F["sections"][t], 0)


def gap(t0, t1, member):
    a, b, grp = defaultdict(int), defaultdict(int), defaultdict(bool)
    for x in D[t0]:
        a[x["course"]] += x["u"]
        grp[x["course"]] |= member(x)
    for x in D[t1]:
        b[x["course"]] += x["u"]
    keys = [k for k in a if a[k] > 0 and b.get(k, 0) > 0]
    g0 = sum(a[k] for k in keys if grp[k]); g1 = sum(b[k] for k in keys if grp[k])
    r0 = sum(a[k] for k in keys if not grp[k]); r1 = sum(b[k] for k in keys if not grp[k])
    return 100 * (g1 / g0 - 1) - 100 * (r1 / r0 - 1)


print("Matched-course gaps (percentage points)")
is_cs = lambda x: x["dept"] == "Computer Science"
is_ge = lambda x: x["subj"] == "GENED"
check("CS, Fall 2025 -> 2026", gap("F25", "F26", is_cs), F["benchmark"]["cs_fall"]["gap_pp"], 0.06)
check("CS, Fall 2024 -> 2025", gap("F24", "F25", is_cs), F["all_gaps"]["cs_F24->F25"], 0.06)
check("CS, Spring 2025 -> 2026", gap("S25", "S26", is_cs), F["benchmark"]["cs_spring"]["gap_pp"], 0.06)
check("Gen Ed, Fall 2025 -> 2026", gap("F25", "F26", is_ge), F["benchmark"]["gened_fall"]["gap_pp"], 0.06)
check("Gen Ed, Spring 2025 -> 2026", gap("S25", "S26", is_ge), F["benchmark"]["gened_spring"]["gap_pp"], 0.06)


def classes(t):
    return [x["u"] for x in D[t] if x["u"] >= 1 and x["tot"] >= 1
            and not SUP.search(x["name"]) and x["num"] != 91]


def allowed(n):
    return min(math.floor(0.20 * n + 4), n)


print("Effective cap: A's allowed / undergraduate seats (%)")
caps = {}
for t in FILES:
    c = classes(t)
    caps[t] = 100 * sum(allowed(n) for n in c) / sum(c)
    check(t, caps[t], F["effective_cap"]["by_term"][t], 0.06)
check("mean over comparable terms", sum(caps[t] for t in COMPARABLE) / len(COMPARABLE),
      F["effective_cap"]["mean_comparable_terms"], 0.06)

print("Share of classes with exactly 5 undergraduates (%)")
for t in ["S22", "S24", "S25", "S26"]:
    c = classes(t)
    check(t, 100 * sum(1 for n in c if n == 5) / len(c), F["n5_share_by_spring"][t], 0.006)

print("Fall undergraduate enrollment, selected courses")
for course in ["COMPSCI 50", "MATH 22A", "MATH 55A", "STAT 104", "PSY 1"]:
    for t in ["F21", "F25", "F26"]:
        check(f"{course} {t}", sum(x["u"] for x in D[t] if x["course"] == course), F["courses"][course][t], 0)

print()
if fails:
    sys.exit(f"{len(fails)} check(s) FAILED: {fails}")
print("All checks passed.")
