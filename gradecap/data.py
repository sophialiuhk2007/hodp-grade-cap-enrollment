"""Loading and tidying the FAS Registrar "Class Enrollment Summary by Term" reports.

Every term comes from the public FAS Registrar enrollment-report archive
(https://registrar.fas.harvard.edu/links/archive/enrollment-reports). The raw
files are not redistributed; see data/README.md for how to fetch them and what
each one should look like.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("GRADECAP_DATA", REPO / "data" / "raw"))

COUNT_COLS = ["UGrad", "Grad", "NonDegree", "XReg", "VUS", "Employee", "Withdraw", "Total"]


@dataclass(frozen=True)
class Term:
    key: str
    file: str
    label: str
    season: str          # "Fall" | "Spring"
    year: int            # calendar year the term starts in
    run_date: str        # "Time run" stamp in the report (ISO); checked on load
    rows: int            # data rows expected in the report; checked on load
    comparable: bool = True   # False = pulled at a point in the term no other year matches

    @property
    def start(self) -> pd.Timestamp:
        # Approximate first day of classes. Only used to express the pull date as
        # "day of term"; exact start dates move by a few days year to year.
        return pd.Timestamp(f"{self.year}-09-01" if self.season == "Fall" else f"{self.year}-01-22")

    @property
    def day_of_term(self) -> int:
        return int((pd.Timestamp(self.run_date) - self.start).days)


TERMS: dict[str, Term] = {t.key: t for t in [
    Term("F21", "F21.csv", "Fall 2021",   "Fall",   2021, "2021-10-08", 2758),
    Term("S22", "S22.csv", "Spring 2022", "Spring", 2022, "2022-03-22", 2891),
    Term("F22", "F22.csv", "Fall 2022",   "Fall",   2022, "2022-12-12", 2865),
    Term("S23", "S23.csv", "Spring 2023", "Spring", 2023, "2023-05-17", 2946),
    Term("F23", "F23.csv", "Fall 2023",   "Fall",   2023, "2023-12-18", 2968),
    Term("S24", "S24.csv", "Spring 2024", "Spring", 2024, "2024-03-19", 3059),
    Term("F24", "F24.csv", "Fall 2024",   "Fall",   2024, "2024-11-05", 3024),
    Term("S25", "S25.csv", "Spring 2025", "Spring", 2025, "2025-03-26", 3031),
    Term("F25", "F25.csv", "Fall 2025",   "Fall",   2025, "2025-10-31", 3048),
    Term("S26", "S26.csv", "Spring 2026", "Spring", 2026, "2026-03-24", 3057),
    Term("F26", "F26_2026-10-06.csv", "Fall 2026", "Fall", 2026, "2026-10-06", 2938),
    # Pulled 19 Nov 2026, about two months BEFORE the term starts. Every other
    # spring was pulled in March, so this is reported descriptively only.
    Term("S27", "S27_2026-11-19.csv", "Spring 2027", "Spring", 2027, "2026-11-19", 2487,
         comparable=False),
]}

# The same Fall 2026 term, pulled three weeks earlier. The previous version of
# this analysis used this file; it is kept only to measure how much the pull
# date alone moves the numbers.
ALT_PULLS: dict[str, Term] = {
    "F26_sep15": Term("F26_sep15", "F26_2026-09-15.csv", "Fall 2026 (15 Sep pull)", "Fall",
                      2026, "2026-09-15", 2877, comparable=False),
}

FALLS = [k for k, t in TERMS.items() if t.season == "Fall"]
SPRINGS = [k for k, t in TERMS.items() if t.season == "Spring"]
ORDER = list(TERMS)
COMPARABLE_SPRINGS = [k for k in SPRINGS if TERMS[k].comparable]

# Policy timeline (sources in README).
#   Feb 2026  proposal made public          -> Spring 2026 is the "announcement" term
#   May 2026  adopted by faculty vote       -> Fall 2026 is the first term after adoption;
#             large intro courses began complying voluntarily
#   Fall 2027 cap binds College-wide
FALL_PAIRS = list(zip(FALLS[:-1], FALLS[1:]))
SPRING_PAIRS = list(zip(COMPARABLE_SPRINGS[:-1], COMPARABLE_SPRINGS[1:]))
TREATED = {"F25->F26", "S25->S26"}


def pair_label(t0: str, t1: str) -> str:
    return f"{t0}->{t1}"


# ----------------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------------
HEADER_STARTS = ("Class Number,", "Course ID,")

# Subject codes the registrar renamed mid-window. Left unmapped they would show
# up as a course "disappearing" in one year and a new one "appearing" in the next.
SUBJECT_ALIASES = {
    "FRSEMR": "FYSEMR",      # First-Year Seminar Program, renamed in 2023
    "HSEMR-EL": "FYSEMR",
    "HSEMR-LE": "FYSEMR",
    "AAAS": "AFRAMER",       # African & African American Studies
    # Fall 2026 split Engineering Sciences: ENG-SCI 152/155/157 became
    # ECE 152/155/157 with identical numbers. Map back so the series is continuous.
    "ECE": "ENG-SCI",
}

# Department labels the registrar re-spelled mid-window.
DEPT_ALIASES = {
    "Human Evolutionary Biology": "Human Biology, Behavior,& Evol",
    "Freshman Seminars": "First Year Seminar Program",
    # Fall 2026 broke "Medical Sciences" into its constituent graduate programs
    # (~0 undergraduates); folding them back keeps the department series comparable.
    "Biological and Biomedical Scie": "Medical Sciences",
    "Biomedical Informatics": "Medical Sciences",
    "Immunology": "Medical Sciences",
    "Speech and Hearing Bioscience": "Medical Sciences",
    "Virology": "Medical Sciences",
    "Electrical and Computer Engine": "Engineering Sciences",
}


def _find_header(path: Path) -> int:
    """Report files have a variable-length preamble, and the ID column was renamed
    from 'Course ID' to 'Class Number' in 2024. Find the real header row."""
    with open(path, encoding="latin-1") as fh:
        for i, line in enumerate(fh):
            if line.startswith(HEADER_STARTS):
                return i
    raise ValueError(f"no header row found in {path}")


def run_date(path: Path) -> pd.Timestamp:
    with open(path, encoding="latin-1") as fh:
        for line in fh:
            m = re.search(r"Time run:\s*([\d/]+)", line)
            if m:
                return pd.to_datetime(m.group(1), format="%m/%d/%Y")
            if line.startswith(HEADER_STARTS):
                break
    return pd.NaT


def _resolve(key: str) -> Term:
    return TERMS.get(key) or ALT_PULLS[key]


def load_term(key: str, root: Path | str | None = None, check: bool = True) -> pd.DataFrame:
    """Load one term's report into a tidy, typed frame (one row per class number)."""
    t = _resolve(key)
    path = Path(root or DATA_DIR) / t.file
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing - see data/README.md for how to fetch it")
    df = pd.read_csv(path, skiprows=_find_header(path), encoding="latin-1", dtype=str)
    df = df.rename(columns={"Course ID": "Class Number"})

    # The report appends a filter/footer block after the data; data rows are the
    # ones with a numeric Class Number.
    df = df[pd.to_numeric(df["Class Number"], errors="coerce").notna()].copy()
    for c in COUNT_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)

    if check:
        rd = run_date(path)
        if rd != pd.Timestamp(t.run_date) or len(df) != t.rows:
            raise ValueError(f"{path.name}: expected run {t.run_date} / {t.rows} rows, "
                             f"found {rd.date()} / {len(df)} rows")

    df = df.rename(columns={"Course Title": "course_code", "Course Name": "course_name",
                            "Course Department": "dept", "Course Section Code": "section"})
    # Instructor names are dropped on purpose: nothing here needs them.
    df = df[["Class Number", "course_code", "course_name", "section", "dept"] + COUNT_COLS]

    df["term"] = key
    df["season"] = t.season
    df["year"] = t.year
    df["run_date"] = pd.Timestamp(t.run_date)

    df["course_code"] = df["course_code"].str.strip()
    df["subject"] = df["course_code"].str.extract(r"^(\S+)")[0].replace(SUBJECT_ALIASES)
    df["catalog"] = df["course_code"].str.split(n=1).str[-1].str.strip().str.upper()
    df["catalog_num"] = pd.to_numeric(df["catalog"].str.extract(r"(\d+)")[0], errors="coerce")
    df["course"] = df["subject"] + " " + df["catalog"].fillna("")
    df["dept"] = df["dept"].fillna("(unknown)").str.strip().replace(DEPT_ALIASES)
    return df.reset_index(drop=True)


def load_all(keys=None, root=None) -> pd.DataFrame:
    keys = keys or ORDER
    return classify(pd.concat([load_term(k, root) for k in keys], ignore_index=True))


# ----------------------------------------------------------------------------
# Taxonomy
# ----------------------------------------------------------------------------
# CS is tested on its own, so it is left out of the two wider groups.
SEAS = ["Applied Computation", "Engineering Sciences",
        "Applied Mathematics", "Biomedical Engineering", "Environmental Sci & Engineer",
        "Applied Physics", "Quantum Science & Engineering"]
QUANT_CORE = ["Mathematics", "Statistics", "Physics",
              "Economics", "Chemistry & Chemical Biology"]

SEMINAR_SUBJECTS = {"FYSEMR"}     # First-Year Seminar Program
TUTORIAL_NUMS = {97, 98, 99}      # sophomore/junior/senior tutorials


def classify(df: pd.DataFrame) -> pd.DataFrame:
    """Add the analysis flags."""
    d = df.copy()
    d["is_gened"] = d["subject"].eq("GENED")
    d["is_fyseminar"] = d["subject"].isin(SEMINAR_SUBJECTS)
    d["is_tutorial"] = d["catalog_num"].isin(TUTORIAL_NUMS)

    # Harvard FAS numbering is NOT "200+ = graduate": the renumbering put a large
    # block of undergraduate courses in the 1000s (all of Gen Ed, Ec 1010s,
    # CS 1200s, Psych 1000s...). results/level_bands.csv shows who sits in each band;
    # the graduate block is 200-999 plus 2000+.
    n = d["catalog_num"]
    d["is_gradlevel"] = ((n >= 200) & (n < 1000)) | (n >= 2000)
    d["is_cs"] = d["dept"].eq("Computer Science")
    d["is_seas"] = d["dept"].isin(SEAS)
    d["is_quant"] = d["dept"].isin(QUANT_CORE)

    from .premed import premed_tier   # local import: premed imports this module
    d["premed_tier"] = premed_tier(d)
    d["is_premed"] = d["premed_tier"].eq("CORE")
    return d
