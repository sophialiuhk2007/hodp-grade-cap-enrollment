"""Class-level analysis: who sits in small classes, bunching at the cap's
threshold, and the effective cap implied by Harvard's real class sizes.

Works at the CLASS level (one registrar class number = one room, one grade
sheet). Summing sections into courses would call EXPOS 20 - 75 seminars of ~14 -
a 918-person course. Under floor(0.20n + 4), a class of 5 or fewer
undergraduates is completely unconstrained, because 0.20 * 5 + 4 = 5.
"""
import re

import numpy as np
import pandas as pd

from . import rule

# Rows at n = 1-6 are dominated by graduate supervision ("Doctoral Dissertation",
# "Reading and Research"...). Those are not classrooms with a grade distribution,
# so they are excluded; the pattern is kept tight so real small seminars survive.
SUPERVISION_RE = re.compile(
    r"(?:reading\s*(?:and|&)\s*research|supervised\s+read|^research$|graduate\s+research"
    r"|research-related|dissertation|direction\s+of|directed\s+(?:writing|study|research)"
    r"|independent\s+(?:study|research|work)|experiential\s+study|general\s+examination"
    r"|thesis\s+research)", re.I)


def classroom(d: pd.DataFrame) -> pd.DataFrame:
    """Graded classrooms containing at least one undergraduate. `n` = undergraduates."""
    x = d[(d["UGrad"] >= 1) & (d["Total"] > 0)].copy()
    sup = x["course_name"].fillna("").str.contains(SUPERVISION_RE) | x["catalog_num"].eq(91)
    x = x[~sup].copy()
    x["n"] = x["UGrad"]
    return x


def exposure(x, terms, thresholds=(6, 13, 20, 50)):
    """Share of classes vs share of undergraduate seats below each size."""
    rows = {}
    for t in terms:
        s = x[x["term"] == t]
        seats = s["n"].sum()
        rec = {"classes": len(s), "ugrad_seats": int(seats),
               "median_class_size": s["n"].median(),
               "seat_weighted_class_size": np.average(s["n"], weights=s["n"])}
        for th in thresholds:
            m = s["n"] < th
            rec[f"pct_classes_lt{th}"] = 100 * m.mean()
            rec[f"pct_seats_lt{th}"] = 100 * s.loc[m, "n"].sum() / seats
        rows[t] = rec
    return pd.DataFrame(rows).T.rename_axis("term")


def size_distribution(x, terms, top=15):
    """Percent of classes at each exact size 1..top (and top+ pooled)."""
    out = {}
    for t in terms:
        s = x[x["term"] == t]["n"]
        c = s.clip(upper=top + 1).value_counts(normalize=True).reindex(range(1, top + 2), fill_value=0)
        out[t] = 100 * c
    df = pd.DataFrame(out)
    df.index = [str(i) for i in range(1, top + 1)] + [f"{top + 1}+"]
    return df.rename_axis("class_size")


def bunching_test(x, pre_terms, post_term, b=4000, seed=0):
    """Post-term minus pooled pre-terms, for share of classes at n == 5 and n <= 5.

    95% CIs from a bootstrap that resamples classes within each side.
    """
    rng = np.random.default_rng(seed)
    pre = x[x["term"].isin(pre_terms)]["n"].to_numpy()
    post = x[x["term"] == post_term]["n"].to_numpy()
    out = []
    for name, f in [("n == 5", lambda v: v == 5), ("n <= 5", lambda v: v <= 5),
                    ("n == 6", lambda v: v == 6)]:
        fp, fq = f(pre).astype(float), f(post).astype(float)
        est = 100 * (fq.mean() - fp.mean())
        bp = rng.choice(fp, (b, len(fp))).mean(1)
        bq = rng.choice(fq, (b, len(fq))).mean(1)
        lo, hi = np.percentile(100 * (bq - bp), [2.5, 97.5])
        out.append({"measure": f"share of classes with {name}", "pre_pct": 100 * fp.mean(),
                    "post_pct": 100 * fq.mean(), "diff_pp": est, "ci_lo": lo, "ci_hi": hi,
                    "pre_terms": "+".join(pre_terms), "post_term": post_term})
    return pd.DataFrame(out)


def units(x, term, unit="class"):
    """Grading units for one term: each class number, or sections pooled by course."""
    s = x[x["term"] == term]
    if unit == "class":
        return s["n"].to_numpy()
    return s.groupby("course")["n"].sum().to_numpy()


def effective_cap(x, terms, unit="class", rounding="floor", exclude_fysemr=False):
    """College-wide ceiling: A's permitted across all units / undergraduate seats."""
    rows = {}
    for t in terms:
        s = x if not exclude_fysemr else x[~x["is_fyseminar"]]
        n = units(s, t, unit)
        allowed = rule.allowed_A(n, rounding)
        rate = allowed / n
        rows[t] = {"units": len(n), "ugrad_seats": int(n.sum()),
                   "allowed_pct": 100 * allowed.sum() / n.sum(),
                   "unit_avg_allowed_pct": 100 * rate.mean(),
                   "median_unit_size": float(np.median(n)),
                   "median_unit_allowed_pct": 100 * float(rule.allowed_rate(np.median(n), rounding)),
                   "pct_seats_uncapped": 100 * n[n <= rule.binding_n(rounding)].sum() / n.sum(),
                   "pct_seats_allowed_ge50": 100 * n[rate >= 0.5].sum() / n.sum(),
                   "pct_seats_allowed_lt25": 100 * n[rate < 0.25].sum() / n.sum()}
    return pd.DataFrame(rows).T.rename_axis("term")


def seats_by_size_band(x, terms, edges=(0, 5, 12, 25, 50, 100, 250, 10**6)):
    """Undergraduate seats by class-size band, with the allowed-A share in each band."""
    labels = [f"{a + 1}-{b}" for a, b in zip(edges[:-2], edges[1:-1])] + [f"{edges[-2] + 1}+"]
    s = x[x["term"].isin(terms)].copy()
    s["band"] = pd.cut(s["n"], edges, labels=labels)
    s["allowed"] = rule.allowed_A(s["n"])
    g = s.groupby("band", observed=False).agg(classes=("n", "size"), seats=("n", "sum"),
                                              allowed=("allowed", "sum"))
    g["pct_seats"] = 100 * g["seats"] / g["seats"].sum()
    g["allowed_pct"] = 100 * g["allowed"] / g["seats"]
    g["pct_of_all_allowed_A"] = 100 * g["allowed"] / g["allowed"].sum()
    return g.rename_axis("class_size_band")
