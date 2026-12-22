"""Pre-med requirement courses.

The basket comes from FAS Career Services' premedical requirements page
(careerservices.fas.harvard.edu/resources/premedical-information-for-harvard-
students-timelines-courses-and-resources/). The page mixes two kinds of course,
so they are kept apart:

  CORE    courses that exist mainly to serve the pre-med / life-science
          requirement (intro chem, orgo, the PhysSci physics sequence, intro bio,
          biochem). Pre-meds are a large share of the seats, so a change here is
          informative about pre-med behaviour. This is the basket the tests use.

  SHARED  requirements the whole College takes anyway (Expos, Math Ma/1a, Stat,
          Psych 1). Pre-meds are a small minority of these seats, so they are
          not used as a pre-med signal.

Matching is on exact (subject, catalog) strings so that CHEM 17 is not confused
with CHEM 171, and PHYSICS 15C (not a pre-med option) is excluded.
"""
import pandas as pd

CORE = {
    "Intro chemistry": [
        ("LPS", "A"), ("LIFESCI", "1A"), ("LIFESCI", "50A"),
        ("PHYSCI", "11"), ("PHYSCI", "10"), ("CHEM", "103"),
        ("CHEM", "40"), ("CHEM", "60"), ("CHEM", "160"), ("ENG-SCI", "181"),
    ],
    "Organic chemistry": [("CHEM", "17"), ("CHEM", "27"), ("CHEM", "20"), ("CHEM", "30")],
    "Biology": [
        ("LIFESCI", "1B"), ("LIFESCI", "2"), ("LIFESCI", "50B"),
        ("MCB", "60"), ("MCB", "68"), ("OEB", "10"), ("OEB", "58"),
        ("SCRB", "50"), ("HEB", "10"), ("HEB", "50"), ("HEB", "55"), ("ENG-SCI", "53"),
    ],
    "Biochemistry": [("MCB", "63"), ("MCB", "65"), ("MCB", "130"),
                     ("CHEM", "170"), ("CHEM", "171"), ("BCMP", "234")],
    "Physics": [
        ("PHYSCI", "2"), ("PHYSCI", "3"), ("PHYSCI", "12A"), ("PHYSCI", "12B"),
        ("APPHY", "50A"), ("APPHY", "50B"),
        ("PHYSICS", "15A"), ("PHYSICS", "15B"), ("PHYSICS", "16"),
        ("PHYSICS", "19"), ("PHYSICS", "153"),
    ],
}

SHARED = {
    "Math": [("MATH", "MA"), ("MATH", "MB"), ("MATH", "LS"), ("MATH", "1A"), ("MATH", "1B"),
             ("MATH", "18A"), ("MATH", "18B"), ("MATH", "19A"), ("MATH", "21A"), ("MATH", "21B"),
             ("APMTH", "21A"), ("APMTH", "21B"), ("APMTH", "22A"), ("APMTH", "22B")],
    "Statistics": [("STAT", "100"), ("STAT", "102"), ("STAT", "104"), ("STAT", "110"),
                   ("STAT", "111"), ("STAT", "139"), ("MATH", "19B"), ("PSY", "1900"),
                   ("GOV", "50"), ("SOCIOL", "1156"), ("APMTH", "101"), ("ENG-SCI", "150")],
    "Writing (Expos)": [("EXPOS", "10"), ("EXPOS", "20")],
    "Psych / sociology": [("PSY", "1"), ("SOCIOL", "1000")],
}

_LOOKUP = {}
for _tier, _bands in [("CORE", CORE), ("SHARED", SHARED)]:
    for _band, _pairs in _bands.items():
        for _p in _pairs:
            _LOOKUP.setdefault(_p, (_tier, _band))


def premed_tier(d: pd.DataFrame) -> pd.Series:
    key = zip(d["subject"], d["catalog"].fillna(""))
    return pd.Series([_LOOKUP.get(k, (None, None))[0] for k in key], index=d.index)


def premed_band(d: pd.DataFrame) -> pd.Series:
    key = zip(d["subject"], d["catalog"].fillna(""))
    return pd.Series([_LOOKUP.get(k, (None, None))[1] for k in key], index=d.index)
