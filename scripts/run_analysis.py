"""Run the full analysis and write every table to results/.

    python scripts/run_analysis.py

Every number quoted in the README comes from a file this script writes;
results/findings.json collects the headline ones in one place.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gradecap import classes, panel, rule  # noqa: E402
from gradecap.data import (ALT_PULLS, COMPARABLE_SPRINGS, FALL_PAIRS, FALLS, ORDER,  # noqa: E402
                           REPO, SPRING_PAIRS, SPRINGS, TERMS, classify, load_all, load_term)
from gradecap.premed import premed_band  # noqa: E402

OUT = REPO / "results"
OUT.mkdir(exist_ok=True)
PRE_SPRINGS = ["S22", "S24", "S25"]   # springs pulled on day 57-63 of term (S23: day 115)
F = {}                                # headline numbers -> findings.json


def save(df, name, index=True):
    df.to_csv(OUT / f"{name}.csv", index=index, float_format="%.4g")
    return df


def r(x, nd=1):
    return None if pd.isna(x) else round(float(x), nd)


d = load_all()
d26_early = classify(load_term("F26_sep15"))

# ---------------------------------------------------------------- provenance
prov = (d.groupby("term").agg(sections=("Class Number", "size"), ugrad=("UGrad", "sum"),
                              grad=("Grad", "sum"), withdrawals=("Withdraw", "sum"))
          .reindex(ORDER))
prov.insert(0, "label", [TERMS[t].label for t in ORDER])
prov.insert(1, "run_date", [TERMS[t].run_date for t in ORDER])
prov.insert(2, "day_of_term", [TERMS[t].day_of_term for t in ORDER])
prov["comparable_pull"] = [TERMS[t].comparable for t in ORDER]
save(prov, "terms")
F["terms"] = {"first": TERMS[ORDER[0]].label, "last": TERMS[ORDER[-1]].label, "n": len(ORDER),
              "sections": int(prov["sections"].sum())}

f26 = d[d.term == "F26"]
band = pd.cut(f26.catalog_num, [-1, 99, 199, 299, 999, 1999, 10**9],
              labels=["<100", "100-199", "200-299", "300-999", "1000-1999", "2000+"])
lv = f26.groupby(band, observed=True).agg(sections=("UGrad", "size"), ugrad=("UGrad", "sum"),
                                          grad=("Grad", "sum"))
lv["pct_graduate"] = 100 * lv.grad / (lv.grad + lv.ugrad)
save(lv.rename_axis("catalog_band"), "level_bands")

# ---------------------------------------------------------------- aggregate shares
flags = {"gened": "is_gened", "graduate_level": "is_gradlevel", "premed_core": "is_premed",
         "first_year_seminar": "is_fyseminar", "computer_science": "is_cs", "seas": "is_seas",
         "quant_core": "is_quant"}
tot = d.groupby("term")["UGrad"].sum()
shares = pd.DataFrame({k: 100 * d[d[c]].groupby("term")["UGrad"].sum().reindex(ORDER).fillna(0) / tot
                       for k, c in flags.items()}).reindex(ORDER)
shares["cs_ugrad"] = d[d.is_cs].groupby("term")["UGrad"].sum().reindex(ORDER)
shares["gened_sections"] = d[d.is_gened].groupby("term").size().reindex(ORDER)
shares["gened_ugrad"] = d[d.is_gened].groupby("term")["UGrad"].sum().reindex(ORDER)
shares["sections"] = prov["sections"]
shares["ugrad_total"] = tot.reindex(ORDER)
save(shares, "shares_by_term")
F["cs_share"] = {t: r(shares.loc[t, "computer_science"], 2) for t in ORDER}
F["sections"] = {t: int(shares.loc[t, "sections"]) for t in ORDER}

# ---------------------------------------------------------------- matched panel
gaps = save(panel.hypothesis_gaps(d), "hypothesis_gaps", index=False)
bench = save(panel.benchmark(gaps), "hypothesis_benchmark", index=False)
F["panel"] = {}
for (t0, t1) in [("F25", "F26"), ("S25", "S26")]:
    p = panel.matched_panel(d, t0, t1)
    F["panel"][f"{t0}->{t1}"] = {"courses": len(p), "ugrad_t0": int(p[t0].sum()), "ugrad_t1": int(p[t1].sum())}
F["benchmark"] = {f"{row.hypothesis}_{row.season.lower()}": {
    "gap_pp": r(row.gap_pp), "ci": [r(row.ci_lo), r(row.ci_hi)], "pre_min": r(row.pre_min),
    "pre_max": r(row.pre_max), "pre_pairs": int(row.pre_pairs), "z": r(row.z_vs_pre),
    "outside_pre_range": bool(row.outside_pre_range)} for row in bench.itertuples()}
F["all_gaps"] = {f"{row.hypothesis}_{row.pair}": r(row.gap_pp) for row in gaps.itertuples()}

# Provisional: Spring 2027 (pulled before the term) against Spring 2026.
gp = []
p = panel.matched_panel(d, "S26", "S27")
for key, (label, col) in panel.HYPOTHESES.items():
    gp.append({"hypothesis": key, "label": label, "pair": "S26->S27",
               **panel.gap(p, "S26", "S27", p[col].fillna(False))})
save(pd.DataFrame(gp), "provisional_S26_S27_gaps", index=False)

# Departments
dm_f = save(panel.dept_moves(d, FALL_PAIRS), "dept_moves_fall")
dm_s = save(panel.dept_moves(d, SPRING_PAIRS), "dept_moves_spring")
F["dept_fall"] = {k: {"gap_pp": r(v["F25->F26"]), "z": r(v["z"]), "pre_min": r(v["pre_min"]),
                      "pre_max": r(v["pre_max"])} for k, v in dm_f.iterrows()}
F["dept_spring"] = {k: {"gap_pp": r(v["S25->S26"]), "z": r(v["z"]), "pre_min": r(v["pre_min"]),
                        "pre_max": r(v["pre_max"])} for k, v in dm_s.iterrows()}

# Named courses (undergraduate enrollment, all sections)
COURSES = ["COMPSCI 50", "COMPSCI 61", "COMPSCI 32", "COMPSCI 1200", "MATH MA", "MATH 1A", "MATH 1B",
           "MATH 21A", "MATH 21B", "MATH 22A", "MATH 25A", "MATH 55A", "STAT 104", "STAT 110",
           "ECON 10A", "ECON 10B", "PSY 1", "GOV 50", "HUMAN 10A", "LIFESCI 1A", "EXPOS 20"]
cs_tbl = (d.groupby(["course", "term"])["UGrad"].sum().unstack("term")
            .reindex(index=COURSES, columns=ORDER).fillna(0).astype(int))
save(cs_tbl, "courses")
F["courses"] = {c: {t: int(cs_tbl.loc[c, t]) for t in FALLS} for c in COURSES}

# Pre-med core basket
d["premed_band"] = premed_band(d)
pm = (d[d.premed_tier == "CORE"].groupby(["premed_band", "term"])["UGrad"].sum()
        .unstack("term").reindex(columns=ORDER).fillna(0).astype(int))
pm.loc["All pre-med core"] = pm.sum()
save(pm, "premed_core")

# Withdrawals: springs pulled at comparable dates only
wd = prov.loc[PRE_SPRINGS + ["S26"], ["run_date", "day_of_term", "withdrawals", "ugrad"]].copy()
wd["per_10k"] = 10_000 * wd.withdrawals / wd.ugrad
save(wd, "withdrawals_spring")
F["withdrawals"] = {t: {"n": int(wd.loc[t, "withdrawals"]), "per_10k": r(wd.loc[t, "per_10k"])} for t in wd.index}

# ---------------------------------------------------------------- class level
xc = classes.classroom(d)
xe = classes.classroom(d26_early)
both = pd.concat([xc, xe])

exp = save(classes.exposure(both, ORDER + ["F26_sep15"]), "class_size_exposure")
exp.insert(0, "day_of_term", [(TERMS.get(t) or ALT_PULLS[t]).day_of_term for t in exp.index])
save(exp, "class_size_exposure")
F["median_class"] = {t: r(exp.loc[t, "median_class_size"], 0) for t in exp.index}
F["seat_weighted_class"] = {t: r(exp.loc[t, "seat_weighted_class_size"]) for t in exp.index}
F["pct_classes_le5"] = {t: r(exp.loc[t, "pct_classes_lt6"]) for t in exp.index}
F["pct_seats_le5"] = {t: r(exp.loc[t, "pct_seats_lt6"]) for t in exp.index}
F["pct_classes_lt50"] = {t: r(exp.loc[t, "pct_classes_lt50"]) for t in exp.index}
F["pct_seats_lt50"] = {t: r(exp.loc[t, "pct_seats_lt50"]) for t in exp.index}
cr = np.corrcoef(exp.loc[ORDER, "day_of_term"].astype(float), exp.loc[ORDER, "pct_seats_lt13"].astype(float))[0, 1]
F["corr_day_of_term_small_seats"] = r(cr, 2)

save(classes.size_distribution(xc, PRE_SPRINGS + ["S26"]), "class_size_distribution_springs")
bt = save(classes.bunching_test(xc, PRE_SPRINGS, "S26"), "bunching_test", index=False)
F["bunching"] = {row.measure: {"pre": r(row.pre_pct, 2), "post": r(row.post_pct, 2), "diff_pp": r(row.diff_pp, 2),
                               "ci": [r(row.ci_lo, 2), r(row.ci_hi, 2)]} for row in bt.itertuples()}
F["n5_share_by_spring"] = {t: r(100 * (xc[xc.term == t].n == 5).mean(), 2) for t in PRE_SPRINGS + ["S26"]}

# Small-class seat share vs a linear pre-trend (aligned springs)
yrs = np.array([TERMS[t].year for t in PRE_SPRINGS])
tr = {}
for col in ["pct_seats_lt13", "pct_seats_lt20", "pct_seats_lt50", "seat_weighted_class_size"]:
    b1, b0 = np.polyfit(yrs, exp.loc[PRE_SPRINGS, col].astype(float), 1)
    pred = b0 + b1 * 2026
    tr[col] = {"predicted": pred, "actual": float(exp.loc["S26", col]), "residual": float(exp.loc["S26", col]) - pred}
save(pd.DataFrame(tr).T.rename_axis("measure"), "spring_small_class_pretrend")
F["spring_pretrend_residuals"] = {k: r(v["residual"], 2) for k, v in tr.items()}

# Effective cap: main definition plus sensitivity variants
variants = [("class", "floor", False), ("class", "round", False), ("class", "floor", True),
            ("course", "floor", False)]
ec_all = []
for unit, rounding, xfy in variants:
    e = classes.effective_cap(both, ORDER + ["F26_sep15"], unit, rounding, xfy)
    e.insert(0, "variant", f"{unit}|{rounding}|{'no_fysemr' if xfy else 'all'}")
    ec_all.append(e)
ec = save(pd.concat(ec_all), "effective_cap")
main = ec[ec.variant == "class|floor|all"]
reg = main.loc[[t for t in ORDER if TERMS[t].comparable], "allowed_pct"].astype(float)
F["effective_cap"] = {
    "by_term": {t: r(main.loc[t, "allowed_pct"]) for t in main.index},
    "mean_comparable_terms": r(reg.mean()), "min": r(reg.min()), "max": r(reg.max()),
    "min_term": reg.idxmin(), "max_term": reg.idxmax(), "n_terms": len(reg),
    "variants_mean": {v: r(ec[(ec.variant == v)].loc[list(reg.index), "allowed_pct"].astype(float).mean())
                      for v in ec.variant.unique()},
    "unit_avg_allowed_pct_mean": r(main.loc[list(reg.index), "unit_avg_allowed_pct"].astype(float).mean()),
    "median_unit_size": {t: r(main.loc[t, "median_unit_size"], 0) for t in main.index},
    "pct_seats_uncapped_mean": r(main.loc[list(reg.index), "pct_seats_uncapped"].astype(float).mean()),
    "pct_seats_allowed_ge50_mean": r(main.loc[list(reg.index), "pct_seats_allowed_ge50"].astype(float).mean()),
    "committee_estimate": rule.COMMITTEE_ESTIMATE_PCT,
    "binding_n": rule.binding_n(),
}
bands = save(classes.seats_by_size_band(xc, [t for t in ORDER if TERMS[t].comparable]), "seats_by_size_band")
save(rule.cap_curve(), "cap_curve", index=False)
comp = [t for t in ORDER if TERMS[t].comparable]
sz = xc[xc.term.isin(comp)].groupby("n").agg(classes=("n", "size"), seats=("n", "sum"))
sz["classes_per_term"] = sz["classes"] / len(comp)
sz["seats_per_term"] = sz["seats"] / len(comp)
sz["pct_seats"] = 100 * sz["seats"] / sz["seats"].sum()
sz["allowed_pct"] = 100 * rule.allowed_rate(sz.index.to_numpy())
save(sz.rename_axis("class_size"), "seats_by_class_size")
cum = sz["classes"].cumsum() / sz["classes"].sum()
F["pooled_class_size"] = {"median_class": int(cum[cum >= 0.5].index[0]),
                          "seat_weighted": r((sz.index * sz["seats"]).sum() / sz["seats"].sum(), 0),
                          "terms": len(comp)}

# Pull-date check: the same Fall 2026 term, pulled 15 Sep vs 6 Oct
pc = pd.DataFrame({
    "F26_sep15": [int(d26_early.UGrad.sum()), len(d26_early), float(exp.loc["F26_sep15", "pct_seats_lt13"]),
                  float(exp.loc["F26_sep15", "median_class_size"]), float(main.loc["F26_sep15", "allowed_pct"])],
    "F26_oct06": [int(f26.UGrad.sum()), len(f26), float(exp.loc["F26", "pct_seats_lt13"]),
                  float(exp.loc["F26", "median_class_size"]), float(main.loc["F26", "allowed_pct"])]},
    index=["ugrad_enrollments", "sections", "pct_seats_in_classes_le12", "median_class_size",
           "effective_cap_pct"]).rename_axis("measure")
save(pc, "pull_date_check")
F["pull_date_check"] = {k: [r(v["F26_sep15"], 2), r(v["F26_oct06"], 2)] for k, v in pc.iterrows()}

with open(OUT / "findings.json", "w") as fh:
    json.dump(F, fh, indent=1, sort_keys=False)
print(f"wrote {len(list(OUT.glob('*.csv')))} tables and findings.json to {OUT.relative_to(REPO)}/")
