"""One visual system for every figure (static PNG, light surface).

Palette: validated categorical slots (blue, orange) from the dataviz reference
palette; neutral greys for the baseline / pre-period; text never wears a series
color. Run the palette validator after changing any hex here.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SURFACE = "#ffffff"
INK = "#191919"          # primary text
INK2 = "#666666"         # secondary text: subtitles, axis titles, notes
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
PRE = "#b4b4b4"          # pre-period marks (neutral, not a series color)
PRE_BAND = "#ececec"     # pre-period range band
BLUE = "#257de0"         # slot 1: the 2026 / focus series, Fall
ORANGE = "#f47230"       # slot 2: Spring
RED = "#ec4647"          # diverging negative pole
DPI = 200
SOURCE = ("Source: FAS Registrar enrollment reports (public archive), Fall 2021 – Fall 2026. "
          "Analysis: Harvard Open Data Project.")

plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 10,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": AXIS,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "axes.labelsize": 9.5, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.8, "xtick.major.width": 0.8, "ytick.major.width": 0.8,
    "xtick.major.size": 3, "ytick.major.size": 0, "lines.solid_capstyle": "round",
    "legend.frameon": False, "legend.fontsize": 9,
    "svg.fonttype": "none",
})


def header(fig, title, subtitle=None, top=0.975, x=0.02):
    """Finding-as-title, then a plain-language subtitle saying what is plotted."""
    fig.text(x, top, title, ha="left", va="top", fontsize=14.5, fontweight="bold", color=INK)
    if subtitle:
        fig.text(x, top - 0.062, subtitle, ha="left", va="top", fontsize=9.8, color=INK2,
                 linespacing=1.4)


def footer(fig, note=None, y=0.018, x=0.02):
    text = SOURCE if note is None else f"{note}\n{SOURCE}"
    fig.text(x, y, text, ha="left", va="bottom", fontsize=7.6, color=INK2, linespacing=1.45)


def grid(ax, axis="y"):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GRID, lw=0.8)
    ax.grid(axis="x" if axis == "y" else "y", visible=False)


def save(fig, path):
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
