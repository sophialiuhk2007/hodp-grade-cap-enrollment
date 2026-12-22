"""Matched-course panel.

Aggregate shares confound behaviour with what the catalogue happened to offer:
a department that cancels a 400-person lecture loses share without any student
changing their mind. The panel holds the catalogue fixed - only courses that ran
with undergraduates in BOTH terms of a year-pair - and reports each group as a
GAP: the group's enrollment growth minus the growth of the rest of the matched
catalogue, in percentage points. The 2026 gap is then read against the same gap
in earlier year-pairs (the pre-trend benchmark).
"""
import numpy as np
import pandas as pd

from .data import FALL_PAIRS, SPRING_PAIRS, TREATED, pair_label

SMALL_CLASS_MAX = 12   # at n <= 12 the cap still allows at least half the room an A

# Hypotheses tested on the panel. Group membership is fixed by the base term.
HYPOTHESES = {
    "gened": ("Gen Ed courses", "is_gened"),
    "small": (f"Small classes (\u2264{SMALL_CLASS_MAX} undergrads per section)", "is_small"),
    "grad": ("Graduate-level courses", "is_gradlevel"),
    "cs": ("Computer Science", "is_cs"),
    "seas": ("Other SEAS departments", "is_seas"),
    "quant": ("Math, Stat, Physics, Econ, Chem", "is_quant"),
    "premed": ("Pre-med core courses", "is_premed"),
}


def matched_panel(d, t0, t1):
    """One row per course offered with undergraduates in both terms."""
    x = d[d["term"].isin([t0, t1])]
    p = (x.groupby(["course", "term"])["UGrad"].sum().unstack("term")
           .reindex(columns=[t0, t1]).fillna(0))
    base = x[x["term"] == t0]
    meta = base.groupby("course").agg(
        dept=("dept", "first"), is_gened=("is_gened", "any"), is_gradlevel=("is_gradlevel", "any"),
        is_cs=("is_cs", "any"), is_seas=("is_seas", "any"), is_quant=("is_quant", "any"),
        is_premed=("is_premed", "any"))
    sec = base[base["UGrad"] > 0].groupby("course")["UGrad"].mean()
    meta["is_small"] = sec.reindex(meta.index) <= SMALL_CLASS_MAX
    p = p.join(meta)
    return p[(p[t0] > 0) & (p[t1] > 0)].copy()


def _boot_weights(n, b, rng):
    return rng.multinomial(n, np.full(n, 1 / n), size=b)


def gap(p, t0, t1, mask, b=2000, seed=0):
    """Group growth minus rest-of-panel growth (pp), with a course-resampling 95% CI."""
    m = np.asarray(mask, dtype=bool)
    a0, a1 = p[t0].to_numpy(float), p[t1].to_numpy(float)
    g = 100 * (a1[m].sum() / a0[m].sum() - 1)
    r = 100 * (a1[~m].sum() / a0[~m].sum() - 1)
    rng = np.random.default_rng(seed)
    w = _boot_weights(len(p), b, rng)
    gm, rm = w[:, m], w[:, ~m]
    with np.errstate(divide="ignore", invalid="ignore"):   # a draw can miss a tiny group
        gb = 100 * ((gm @ a1[m]) / (gm @ a0[m]) - 1)
        rb = 100 * ((rm @ a1[~m]) / (rm @ a0[~m]) - 1)
    lo, hi = np.nanpercentile(gb - rb, [2.5, 97.5])
    return {"group_growth_pct": g, "rest_growth_pct": r, "gap_pp": g - r, "ci_lo": lo, "ci_hi": hi,
            "group_courses": int(m.sum()), "group_ugrad_base": int(a0[m].sum())}


def hypothesis_gaps(d):
    """Every hypothesis x every year-pair, both seasons."""
    rows = []
    for season, pairs in [("Fall", FALL_PAIRS), ("Spring", SPRING_PAIRS)]:
        for t0, t1 in pairs:
            p = matched_panel(d, t0, t1)
            for key, (label, col) in HYPOTHESES.items():
                r = gap(p, t0, t1, p[col].fillna(False))
                rows.append({"hypothesis": key, "label": label, "season": season,
                             "pair": pair_label(t0, t1), "treated": pair_label(t0, t1) in TREATED,
                             "panel_courses": len(p), **r})
    return pd.DataFrame(rows)


def benchmark(gaps):
    """Read the treated-year gap against the pre-period gaps for the same season."""
    rows = []
    for (h, season), g in gaps.groupby(["hypothesis", "season"], sort=False):
        pre, post = g[~g["treated"]], g[g["treated"]].iloc[0]
        sd = pre["gap_pp"].std(ddof=1)
        rows.append({"hypothesis": h, "label": post["label"], "season": season, "pair": post["pair"],
                     "gap_pp": post["gap_pp"], "ci_lo": post["ci_lo"], "ci_hi": post["ci_hi"],
                     "pre_pairs": len(pre), "pre_min": pre["gap_pp"].min(),
                     "pre_max": pre["gap_pp"].max(), "pre_mean": pre["gap_pp"].mean(),
                     "pre_sd": sd, "z_vs_pre": (post["gap_pp"] - pre["gap_pp"].mean()) / sd,
                     "outside_pre_range": not (pre["gap_pp"].min() <= post["gap_pp"] <= pre["gap_pp"].max())})
    return pd.DataFrame(rows)


def dept_moves(d, pairs, min_base=200):
    """Department gap vs the matched catalogue, per pair, plus a z-score of the
    last pair against the department's own earlier pairs."""
    cols = {}
    for t0, t1 in pairs:
        p = matched_panel(d, t0, t1)
        overall = 100 * (p[t1].sum() / p[t0].sum() - 1)
        g = p.groupby("dept")[[t0, t1]].sum()
        g = g[g[t0] >= min_base]
        cols[pair_label(t0, t1)] = 100 * (g[t1] / g[t0] - 1) - overall
    r = pd.DataFrame(cols)
    keys = list(cols)
    r = r.dropna(subset=[keys[-1]])
    hist = r[keys[:-1]]
    r["pre_n"] = hist.notna().sum(axis=1)
    r["pre_mean"] = hist.mean(axis=1)
    r["pre_min"] = hist.min(axis=1)
    r["pre_max"] = hist.max(axis=1)
    r["z"] = (r[keys[-1]] - r["pre_mean"]) / hist.std(axis=1).replace(0, np.nan)
    return r.sort_values(keys[-1]).rename_axis("dept")
