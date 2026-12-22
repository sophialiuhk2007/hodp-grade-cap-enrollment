"""Draw every figure from the tables in results/ (run scripts/run_analysis.py first).

    python scripts/make_figures.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gradecap import style as S  # noqa: E402
from gradecap.data import REPO, TERMS  # noqa: E402

plt = S.plt
RES = REPO / "results"
OUT = REPO / "figures"
OUT.mkdir(exist_ok=True)
F = json.loads((RES / "findings.json").read_text())


def read(name, **kw):
    return pd.read_csv(RES / f"{name}.csv", **kw)


def m(text):
    """Typographic minus signs in numbers."""
    import re
    return re.sub(r"(?<![\w])-(?=\d)", "\u2212", text)


# ===================================================================== 1. hypotheses
THEORY = {
    "gened": ("Gen Ed courses", "Students take more Gen Eds"),
    "small": ("Small classes", "Students move to classes of \u226412"),
    "grad": ("Graduate courses", "Students take more grad courses"),
    "cs": ("Computer Science", "Students avoid CS"),
    "seas": ("Other SEAS courses", "Students avoid engineering"),
    "quant": ("Math, Stat, Physics, Econ, Chem", "Students avoid hard quant courses"),
    "premed": ("Pre-med courses", "Pre-med students avoid them"),
}


def fig_hypotheses():
    g = read("hypothesis_gaps")
    b = read("hypothesis_benchmark")
    keys = list(THEORY)
    fig, axes = plt.subplots(1, 2, figsize=(10, 6.6), sharey=True)
    fig.subplots_adjust(left=0.265, right=0.975, top=0.75, bottom=0.165, wspace=0.08)
    y = np.arange(len(keys))[::-1]
    for ax, season, pair in [(axes[0], "Fall", "Fall 2025 \u2192 Fall 2026"),
                             (axes[1], "Spring", "Spring 2025 \u2192 Spring 2026")]:
        for yi, k in zip(y, keys):
            pre = g[(g.hypothesis == k) & (g.season == season) & (~g.treated)]
            post = b[(b.hypothesis == k) & (b.season == season)].iloc[0]
            ax.add_patch(plt.Rectangle((pre.gap_pp.min(), yi - 0.2), pre.gap_pp.max() - pre.gap_pp.min(),
                                       0.4, color=S.PRE_BAND, lw=0, zorder=1))
            ax.scatter(pre.gap_pp, [yi] * len(pre), s=26, color=S.PRE, zorder=2, lw=0)
            ax.plot([post.ci_lo, post.ci_hi], [yi, yi], color=S.BLUE, lw=2, zorder=3, alpha=0.55)
            ax.scatter([post.gap_pp], [yi], s=70, color=S.BLUE, zorder=4, edgecolor=S.SURFACE, lw=2)
            ax.annotate(m(f"{post.gap_pp:+.1f}"), (post.gap_pp, yi), xytext=(0, 8.5),
                        textcoords="offset points", ha="center", va="bottom", fontsize=8.6, color=S.INK)
        ax.axvline(0, color=S.AXIS, lw=1, zorder=0)
        ax.set_xlim(-48, 48)
        ax.set_xticks([-40, -20, 0, 20, 40])
        ax.set_xticklabels(["\u221240", "\u221220", "0", "+20", "+40"])
        S.grid(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_title(pair, loc="left", fontsize=10.5, fontweight="bold", color=S.INK, pad=8)
        ax.set_xlabel("Change compared with all other courses (percentage points)"
                      if season == "Fall" else "", loc="left")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([""] * len(y))
    for yi, k in zip(y, keys):
        name, theory = THEORY[k]
        axes[0].annotate(name, (0, yi), xycoords=("axes fraction", "data"), xytext=(-12, 3),
                         textcoords="offset points", ha="right", va="bottom", fontsize=10,
                         fontweight="bold", color=S.INK)
        axes[0].annotate(theory, (0, yi), xycoords=("axes fraction", "data"), xytext=(-12, -2),
                         textcoords="offset points", ha="right", va="top", fontsize=8.3, color=S.INK2)
    axes[0].set_ylim(-0.7, len(keys) - 0.4)
    S.header(fig, "Most student theories about the A-grade cap do not agree with the data",
             "Each row shows how much a group of courses grew, compared with all other courses.\n"
             "Blue dot: 2026. Grey band: the normal range from earlier years. Most blue dots are in the grey band.")
    handles = [Patch(color=S.PRE_BAND, label="Normal range (earlier years)"),
               Line2D([], [], ls="", marker="o", ms=5.5, color=S.PRE, label="One earlier year"),
               Line2D([0, 1], [0, 0], color=S.BLUE, lw=2, alpha=0.55, marker="o", ms=8, mfc=S.BLUE,
                      mec=S.SURFACE, mew=1.5, label="2026 (line: 95% confidence interval)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.012, 0.845), ncol=3,
               handlelength=1.6, columnspacing=1.6, fontsize=8.6)
    S.footer(fig, "Only courses offered in both years are compared. Earlier years: Fall 2021\u201325 and Spring 2022\u201325.")
    S.save(fig, OUT / "fig1_hypotheses.png")


# ===================================================================== 0. scorecard
def fig_scorecard():
    b = read("hypothesis_benchmark").set_index(["hypothesis", "season"])
    gaps = F["all_gaps"]
    # The verdict words are fixed text, so check that the numbers still support them.
    assert (b.z_vs_pre.abs() < 2).all(), "a 2026 change is now unusual: revise the verdicts"
    assert b.loc[("grad", "Fall"), "gap_pp"] < 0
    assert b.loc[("cs", "Fall"), "gap_pp"] < -20 and gaps["cs_F24->F25"] < -20
    rows = [("Students take more Gen Eds", "No", "Normal change"),
            ("Students move to small classes", "No", "Normal change"),
            ("Students take more graduate courses", "No", "Slightly fewer did"),
            ("Students avoid Computer Science", "Yes, but", "The drop started a year before the cap"),
            ("Students avoid engineering", "No", "Normal change"),
            ("Students avoid Math, Stat, Physics, Econ, Chem", "No", "Normal change"),
            ("Pre-med students avoid pre-med courses", "No", "Normal change")]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(left=0.02, right=0.98, top=0.8, bottom=0.08)
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.axis("off")
    for i, (theory, ans, note) in enumerate(rows):
        y = len(rows) - 1 - i
        if i:
            ax.axhline(y + 0.5, xmin=0.01, xmax=0.99, color=S.GRID, lw=1)
        ax.text(0.01, y, theory, va="center", fontsize=11.5, color=S.INK)
        yes = ans != "No"
        ax.add_patch(FancyBboxPatch((0.535, y - 0.25), 0.105, 0.5,
                                    boxstyle="round,pad=0,rounding_size=0.03", mutation_aspect=4,
                                    fc=S.BLUE if yes else S.PRE_BAND, ec="none"))
        ax.text(0.5875, y, ans, ha="center", va="center", fontsize=10.5, fontweight="bold",
                color="#ffffff" if yes else S.INK)
        ax.text(0.665, y, note, va="center", fontsize=10, color=S.INK2)
    ax.text(0.01, len(rows) - 0.35, "Theory", fontsize=9, color=S.INK2, va="bottom")
    ax.text(0.5875, len(rows) - 0.35, "In the data?", fontsize=9, color=S.INK2, va="bottom", ha="center")
    S.header(fig, "The data shows no sign of six of seven student theories",
             "We compared 2026 enrollment with earlier years (Fall 2021 \u2013 Spring 2026).")
    S.footer(fig)
    S.save(fig, OUT / "fig0_scorecard.png")


# ===================================================================== 2. cap curve
def fig_cap_curve():
    sz = read("seats_by_class_size")
    cc = read("cap_curve")
    ec = F["effective_cap"]
    pc = F["pooled_class_size"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 7.6), sharex=True,
                                 gridspec_kw={"height_ratios": [1.25, 1], "hspace": 0.14})
    fig.subplots_adjust(left=0.09, right=0.965, top=0.82, bottom=0.13)
    n = cc.class_size.to_numpy()
    a1.step(n, cc.allowed_pct, where="post", color=S.BLUE, lw=2, zorder=3)
    a1.axhline(20, color=S.INK2, lw=1.5, ls=(0, (6, 4)), zorder=2)
    a1.text(780, 21.5, "Stated cap: 20%", ha="right", va="bottom", fontsize=8.8, color=S.INK2)
    a1.axhline(ec["mean_comparable_terms"], color=S.INK2, lw=1.5, ls=(0, (6, 4)), zorder=2)
    a1.text(780, ec["mean_comparable_terms"] + 1.5,
            f"Real cap for all students: {ec['mean_comparable_terms']:.0f}%",
            ha="right", va="bottom", fontsize=8.8, color=S.INK, fontweight="bold")
    for xn, lab, dx, dy, ha in [(5, "5 students or fewer: all can get an A", 22, -12, "left"),
                                (10, "10 students: 6 A's (60%)", 10, 14, "left"),
                                (25, "25 students: 9 A's (36%)", -4, -13, "right"),
                                (100, "100 students: 24 A's (24%)", 6, 11, "left")]:
        v = float(cc.loc[cc.class_size == xn, "allowed_pct"].iloc[0])
        a1.scatter([xn], [v], s=55, color=S.BLUE, edgecolor=S.SURFACE, lw=2, zorder=4)
        a1.annotate(lab, (xn, v), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                    fontsize=8.8, color=S.INK)
    a1.set_ylim(0, 108)
    a1.set_yticks([0, 20, 40, 60, 80, 100])
    a1.set_yticklabels([f"{t}%" for t in [0, 20, 40, 60, 80, 100]])
    a1.set_ylabel("Share of the class that can get an A")
    S.grid(a1)
    a1.spines["left"].set_visible(False)

    # bottom: where undergraduate seats actually are, log-spaced bins
    edges = np.unique(np.round(np.logspace(0, np.log10(900), 26)).astype(int))
    seats = sz.set_index("class_size")["seats_per_term"]
    vals = [seats[(seats.index >= lo) & (seats.index < hi)].sum() for lo, hi in zip(edges[:-1], edges[1:])]
    share = 100 * np.array(vals) / seats.sum()
    lefts, widths = edges[:-1], np.diff(edges)
    a2.bar(lefts, share, width=widths * 0.86, align="edge", color=S.BLUE, alpha=0.85, lw=0)
    a2.set_ylabel("Share of students")
    a2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    S.grid(a2)
    a2.spines["left"].set_visible(False)
    a2.set_xscale("log")
    a2.set_xlim(0.85, 900)
    ticks = [1, 2, 5, 10, 20, 50, 100, 200, 500]
    a2.set_xticks(ticks)
    a2.set_xticklabels([str(t) for t in ticks])
    a2.minorticks_off()
    a2.set_xlabel("Number of undergraduates in the class (log scale)")
    top = share.max() * 1.22
    a2.set_ylim(0, top)
    for v, lab in [(pc["median_class"], f"Typical class: {pc['median_class']} students"),
                   (pc["seat_weighted"], f"Class of the average student: {pc['seat_weighted']:.0f}")]:
        a2.axvline(v, color=S.INK2, lw=1.5, ls=(0, (6, 4)), zorder=3)
        a2.text(v * 1.06, top * 0.97, lab, ha="left", va="top", fontsize=8.8, color=S.INK,
                bbox=dict(boxstyle="square,pad=0.15", fc=S.SURFACE, ec="none"))
    S.header(fig, f"The \u201c20% + 4\u201d rule lets about {ec['mean_comparable_terms']:.0f}% of grades be A's, not 20%",
             "Top: the share of a class that can get an A. Small classes can give more A's.\n"
             f"Bottom: the class sizes that students sit in ({pc['terms']} terms). Together, the two give {ec['mean_comparable_terms']:.0f}%.")
    S.footer(fig, "A grades allowed = 0.20 \u00d7 n + 4, rounded down (n = undergraduates in the class). "
                  "Thesis and research supervision are not included.")
    S.save(fig, OUT / "fig2_cap_curve.png")


# ===================================================================== 3. effective cap by term
def fig_cap_terms():
    ec = read("effective_cap")
    terms = [t for t in TERMS]
    piv = ec.pivot(index="term", columns="variant", values="allowed_pct").reindex(terms)
    x = np.arange(len(terms))
    fig, ax = plt.subplots(figsize=(9, 4.9))
    fig.subplots_adjust(left=0.08, right=0.8, top=0.82, bottom=0.17)
    lo, hi = piv["course|floor|all"], piv["class|round|all"]
    ax.fill_between(x, lo, hi, color=S.BLUE, alpha=0.10, lw=0)
    main = piv["class|floor|all"]
    comp = np.array([TERMS[t].comparable for t in terms])
    ax.plot(x[comp], main[comp], color=S.BLUE, lw=2, zorder=3)
    ax.scatter(x[comp], main[comp], s=50, color=S.BLUE, edgecolor=S.SURFACE, lw=2, zorder=4)
    ax.scatter(x[~comp], main[~comp], s=50, facecolor=S.SURFACE, edgecolor=S.BLUE, lw=1.8, zorder=4)
    ax.annotate("Spring 2027:\nearly data", (x[~comp][0], main[~comp].iloc[0]),
                xytext=(0, 12), textcoords="offset points", ha="center", va="bottom", fontsize=7.8, color=S.INK2)
    ax.axhline(F["effective_cap"]["committee_estimate"], color=S.INK2, lw=1.5, ls=(0, (6, 4)))
    ax.axhline(20, color=S.INK2, lw=1.5, ls=(0, (6, 4)))
    lab = dict(fontsize=8.8, va="center", ha="left", clip_on=False)
    xr = len(terms) - 0.35
    ax.text(xr, 20, "Stated cap: 20%", color=S.INK2, **lab)
    ax.text(xr, F["effective_cap"]["committee_estimate"] - 0.6, "Faculty committee\nestimate: 34%",
            color=S.INK2, **lab)
    ax.text(0, 39.6, "Blue line: each class has its own cap, rounded down", color=S.INK,
            fontweight="bold", fontsize=8.8, va="bottom", ha="left")
    ax.annotate("Band: other ways to read the rule.\n"
                f"Low ({lo.iloc[-2]:.0f}%): all sections of a course share one cap.\n"
                f"High ({hi.iloc[-2]:.0f}%): round to the nearest whole A.",
                (1, lo.iloc[1]), xytext=(1.0, 26.2), ha="left", va="center", fontsize=8.6, color=S.INK2,
                arrowprops=dict(arrowstyle="-", color=S.INK2, lw=0.8))
    ax.set_xticks(x)
    ax.set_xticklabels([TERMS[t].label.replace(" 20", "\n") for t in terms], fontsize=8.4)
    ax.set_xlim(-0.4, len(terms) - 0.6)
    ax.set_ylim(15, 42.5)
    ax.set_yticks([20, 25, 30, 35, 40])
    ax.set_yticklabels([f"{t}%" for t in [20, 25, 30, 35, 40]])
    ax.set_ylabel("A grades allowed (% of all grades)")
    S.grid(ax)
    ax.spines["left"].set_visible(False)
    e = F["effective_cap"]
    S.header(fig, f"In every term since 2021, the rule gives {e['min']:.0f}\u2013{e['max']:.0f}% A's",
             "We applied the rule to the real classes of each term. The result changes very little.")
    S.footer(fig)
    S.save(fig, OUT / "fig3_cap_by_term.png")


# ===================================================================== 4. CS share
def fig_cs():
    sh = read("shares_by_term", index_col=0)
    fig, ax = plt.subplots(figsize=(9, 4.9))
    fig.subplots_adjust(left=0.08, right=0.86, top=0.76, bottom=0.17)
    date = {t: TERMS[t].start for t in TERMS}
    for season, col in [("Fall", S.BLUE), ("Spring", S.ORANGE)]:
        ts = [t for t in TERMS if TERMS[t].season == season]
        comp = [t for t in ts if TERMS[t].comparable]
        xs = [date[t] for t in comp]
        ys = sh.loc[comp, "computer_science"].to_numpy()
        ax.plot(xs, ys, color=col, lw=2, zorder=3)
        ax.scatter(xs, ys, s=52, color=col, edgecolor=S.SURFACE, lw=2, zorder=4)
        for t in ts:
            if not TERMS[t].comparable:
                ax.plot([date[comp[-1]], date[t]], [ys[-1], sh.loc[t, "computer_science"]], color=col, lw=1.5,
                        ls=(0, (2, 2.5)), zorder=2)
                ax.scatter([date[t]], [sh.loc[t, "computer_science"]], s=52, facecolor=S.SURFACE,
                           edgecolor=col, lw=1.8, zorder=4)
        last = [t for t in ts][-1]
        ax.annotate(f"{season} terms", (date[last], sh.loc[last, "computer_science"]), xytext=(12, 0),
                    textcoords="offset points", va="center", fontsize=9.2, color=S.INK, fontweight="bold")
    for t, dy, ha in [("F23", 10, "center"), ("F26", 10, "center")]:
        v = sh.loc[t, "computer_science"]
        ax.annotate(f"{v:.1f}%", (date[t], v), xytext=(0, dy), textcoords="offset points", ha=ha,
                    fontsize=8.8, color=S.INK, fontweight="bold")
    ax.annotate("Spring 2027:\nearly data", (date["S27"], sh.loc["S27", "computer_science"]),
                xytext=(0, -12), textcoords="offset points", ha="center", va="top", fontsize=7.8, color=S.INK2)
    ax.axvspan(pd.Timestamp("2026-02-01"), pd.Timestamp("2026-05-20"), color=S.PRE_BAND, lw=0, zorder=0)
    ax.text(pd.Timestamp("2026-03-27"), 7.45, "Cap proposed\nand approved", ha="center", va="top",
            fontsize=8, color=S.INK2)
    f0, f1 = date["F24"], date["F25"]
    v0, v1 = sh.loc["F24", "computer_science"], sh.loc["F25", "computer_science"]
    mid = (f0 + (f1 - f0) / 2, (v0 + v1) / 2)
    ax.annotate("The large drop started here,\none year before the cap", mid, xytext=(-30, -58), textcoords="offset points",
                ha="right", va="top", fontsize=8.2, color=S.INK2,
                arrowprops=dict(arrowstyle="-", color=S.INK2, lw=0.8))
    ax.set_ylim(3, 7.5)
    ax.set_yticks([3, 4, 5, 6, 7])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_ylabel("CS share of all enrollments")
    ax.set_xlim(pd.Timestamp("2021-06-01"), pd.Timestamp("2027-04-01"))
    S.grid(ax)
    ax.spines["left"].set_visible(False)
    cs = F["cs_share"]
    S.header(fig, "Fewer students take CS, but the drop started before the cap",
             f"CS fell from {cs['F23']:.1f}% of all enrollments (Fall 2023) to {cs['F26']:.1f}% (Fall 2026).\n"
             "The drop from 2024 to 2025 was almost as large as the drop from 2025 to 2026.")
    S.footer(fig)
    S.save(fig, OUT / "fig4_cs_share.png")


# ===================================================================== 5. bunching
def fig_bunching():
    dist = read("class_size_distribution_springs", index_col=0).iloc[:15]
    bt = F["bunching"]
    pre = dist[["S22", "S24", "S25"]]
    x = np.arange(1, len(dist) + 1)
    fig, ax = plt.subplots(figsize=(9, 4.9))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.79, bottom=0.2)
    ax.axvspan(0.5, 5.5, color=S.PRE_BAND, lw=0, zorder=0)
    ax.text(3, 11.3, "5 students or fewer:\nall can get an A", ha="center", va="top", fontsize=8.8, color=S.INK2)
    ax.bar(x - 0.08, dist["S26"], width=0.46, color=S.BLUE, lw=0, zorder=2, label="Spring 2026")
    for xi, (lo, hi) in zip(x, zip(pre.min(axis=1), pre.max(axis=1))):
        ax.plot([xi + 0.27, xi + 0.27], [lo, hi], color=S.INK2, lw=2, zorder=3, solid_capstyle="butt")
    ax.scatter(x + 0.27, pre.mean(axis=1), s=14, color=S.INK2, zorder=4)
    ax.annotate(f"Classes of 5: {bt['share of classes with n == 5']['post']:.2f}% in 2026,\n"
                f"{bt['share of classes with n == 5']['pre']:.2f}% before",
                (5, dist.loc["5", "S26"]), xytext=(24, 52), textcoords="offset points", fontsize=8.8,
                color=S.INK, arrowprops=dict(arrowstyle="-", color=S.INK2, lw=0.8))
    ax.set_xticks(x)
    ax.set_xlim(0.5, len(dist) + 0.6)
    ax.set_ylim(0, 11.5)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_ylabel("Share of all classes")
    ax.set_xlabel("Number of undergraduates in the class")
    S.grid(ax)
    ax.spines["left"].set_visible(False)
    handles = [Patch(color=S.BLUE, label="Spring 2026"),
               Line2D([], [], color=S.INK2, lw=2, marker="o", ms=3.5, label="Springs 2022, 2024, 2025 (range and average)")]
    ax.legend(handles=handles, loc="upper right", fontsize=8.6)
    b5, ble = bt["share of classes with n == 5"], bt["share of classes with n <= 5"]
    S.header(fig, "Students did not move into classes of five",
             "In a class of 5 or fewer, all students can get an A. If students wanted those classes,\n"
             "the bar at 5 would grow in 2026. It did not change.")
    S.footer(fig, m(f"Change at 5 students: {b5['diff_pp']:+.2f} percentage points (95% CI {b5['ci'][0]:+.1f} to "
                    f"{b5['ci'][1]:+.1f}). Spring 2023 is not used: its data is from late in the term."))
    S.save(fig, OUT / "fig5_bunching.png")


# ===================================================================== 6. departments
def fig_departments():
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 9.2))
    fig.subplots_adjust(left=0.205, right=0.985, top=0.745, bottom=0.11, wspace=0.6)
    for ax, name, col, title in [(axes[0], "dept_moves_fall", "F25->F26", "Fall 2025 \u2192 Fall 2026"),
                                 (axes[1], "dept_moves_spring", "S25->S26", "Spring 2025 \u2192 Spring 2026")]:
        dm = read(name, index_col=0)
        dm = dm[dm.pre_n >= 2].sort_values(col)
        pairs = [c for c in dm.columns if "->" in c and c != col]
        y = np.arange(len(dm))
        for yi, (dept, row) in zip(y, dm.iterrows()):
            ax.plot([row.pre_min, row.pre_max], [yi, yi], color=S.PRE_BAND, lw=7, solid_capstyle="round", zorder=1)
            ax.scatter(row[pairs].dropna(), [yi] * row[pairs].notna().sum(), s=16, color=S.PRE, lw=0, zorder=2)
            unusual = abs(row.z) >= 2
            c = (S.RED if row[col] < 0 else S.BLUE) if unusual else S.INK2
            ax.scatter([row[col]], [yi], s=58 if unusual else 34, color=c, edgecolor=S.SURFACE, lw=1.6, zorder=4)
            if unusual:
                xr = max(row.pre_max, row[col])
                ax.annotate(m(f"{row[col]:+.0f} pp, z = {row.z:+.1f}"), (xr, yi), xytext=(9, 0),
                            textcoords="offset points", ha="left", va="center", fontsize=8.2,
                            color=S.INK, fontweight="bold")
        ax.set_yticks(y)
        ax.set_yticklabels([d.replace("Langs & Civ", "Languages").replace("Organismic & Evolutionary Biol",
                            "Organismic & Evol. Biology").replace("Chemistry & Chemical Biology", "Chemistry")
                            for d in dm.index], fontsize=8.6, color=S.INK)
        ax.tick_params(axis="y", length=0)
        ax.axvline(0, color=S.AXIS, lw=1, zorder=0)
        ax.set_xlim(-38, 56)
        ax.set_xticks([-30, -15, 0, 15, 30, 45])
        ax.set_xticklabels(["\u221230", "\u221215", "0", "+15", "+30", "+45"])
        S.grid(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", pad=8)
        ax.set_xlabel("Change compared with all other courses (pp)", loc="left")
    handles = [Line2D([], [], color=S.PRE_BAND, lw=7, label="Normal range for the department"),
               Line2D([], [], ls="", marker="o", ms=4.5, color=S.PRE, label="One earlier year"),
               Line2D([], [], ls="", marker="o", ms=7, color=S.RED, label="2026: unusual drop"),
               Line2D([], [], ls="", marker="o", ms=7, color=S.BLUE, label="2026: unusual rise"),
               Line2D([], [], ls="", marker="o", ms=6, color=S.INK2, label="2026: normal")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.012, 0.842), ncol=3, fontsize=8.4,
               columnspacing=1.4, handlelength=1.6)
    df = F["dept_fall"]
    S.header(fig, "Only a few departments changed more than usual in 2026",
             "Psychology had the largest unusual drop. CS dropped more, but it dropped by the same amount\n"
             "the year before. With about 40 comparisons, chance alone can give some unusual dots.")
    S.footer(fig, "Unusual: more than 2 standard deviations from the department's earlier years (|z| \u2265 2). "
                  "Departments with \u2265200 enrollments only.")
    S.save(fig, OUT / "fig6_departments.png")


# ===================================================================== 7. courses
def fig_courses():
    c = read("courses", index_col=0)
    falls = [t for t in TERMS if TERMS[t].season == "Fall"]
    yrs = [TERMS[t].year for t in falls]
    picks = [("COMPSCI 50", "CS 50"), ("COMPSCI 61", "CS 61"), ("PSY 1", "Psych 1"),
             ("MATH 22A", "Math 22a (proof-based)"), ("MATH 55A", "Math 55a"), ("STAT 104", "Stat 104")]
    fig, axes = plt.subplots(2, 3, figsize=(10, 6.2), sharex=True)
    fig.subplots_adjust(left=0.06, right=0.975, top=0.79, bottom=0.12, hspace=0.42, wspace=0.28)
    for ax, (code, name) in zip(axes.ravel(), picks):
        v = c.loc[code, falls].to_numpy(float)
        col = S.RED if v[-1] < v[-2] else S.BLUE
        ax.plot(yrs, v, color=col, lw=2, zorder=3)
        ax.scatter(yrs, v, s=34, color=col, edgecolor=S.SURFACE, lw=1.6, zorder=4)
        ax.annotate(f"{int(v[-1])}", (yrs[-1], v[-1]), xytext=(0, 8), textcoords="offset points",
                    ha="center", fontsize=9, color=S.INK, fontweight="bold")
        ax.annotate(f"{int(v[0])}", (yrs[0], v[0]), xytext=(0, 8), textcoords="offset points",
                    ha="center", fontsize=8.6, color=S.INK2)
        ax.set_title(name, loc="left", fontsize=10.5, fontweight="bold", pad=6)
        ax.set_ylim(0, max(v) * 1.3)
        ax.set_xticks(yrs)
        ax.set_xticklabels([f"\u2019{str(y)[2:]}" for y in yrs])
        S.grid(ax)
        ax.spines["left"].set_visible(False)
    for ax in axes[:, 0]:
        ax.set_ylabel("Students")
    cs50 = c.loc["COMPSCI 50", falls]
    S.header(fig, f"CS 50 lost {100 * (1 - cs50.iloc[-1] / cs50.iloc[0]):.0f}% of its fall students since 2021",
             "Undergraduates in six large courses, each fall. Red: down in 2026. Blue: up in 2026.")
    S.footer(fig, "The data for each fall comes from a different week of the term. Some courses lose students in the first weeks.")
    S.save(fig, OUT / "fig7_courses.png")


if __name__ == "__main__":
    for f in [fig_scorecard, fig_hypotheses, fig_cap_curve, fig_cap_terms, fig_cs, fig_bunching, fig_departments, fig_courses]:
        f()
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.png"))))
