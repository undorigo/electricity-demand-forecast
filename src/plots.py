"""One quiet look for every chart in the notebooks.

Series colors are used in this fixed order, so the same thing keeps its color
from chart to chart. Text stays gray or black; only the data carries color.
"""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
SERIES = (BLUE, ORANGE, AQUA, YELLOW)
CONTEXT = "#b4b4b4"          # what a chart compares against, e.g. the naive rule
INK, INK_2 = "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"


def style() -> None:
    mpl.rcParams.update({
        "figure.figsize": (9, 3.6), "figure.dpi": 110, "figure.facecolor": "white",
        "axes.facecolor": "white", "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "axes.prop_cycle": mpl.cycler(color=SERIES),
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.titlecolor": INK, "axes.labelcolor": INK_2, "axes.labelsize": 9,
        "xtick.color": INK_2, "ytick.color": INK_2, "xtick.labelsize": 9, "ytick.labelsize": 9,
        "xtick.major.size": 0, "ytick.major.size": 0,
        "lines.linewidth": 2, "lines.solid_capstyle": "round",
        "legend.frameon": False, "legend.fontsize": 9, "legend.labelcolor": INK_2,
        "font.family": "sans-serif",
    })


def thousands(ax, axis: str = "y") -> None:
    """Tick labels as 40K, 60K instead of 40000, 60000."""
    fmt = FuncFormatter(lambda v, _: f"{v / 1000:,.0f}K")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def commas(ax, axis: str = "x") -> None:
    """Tick labels as 1,000 and 2,000."""
    fmt = FuncFormatter(lambda v, _: f"{v:,.0f}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def subtitle(ax, text: str) -> None:
    """A gray line under the title: what is plotted, in which unit."""
    ax.text(0, 1.02, text, transform=ax.transAxes, color=INK_2, fontsize=9, va="bottom")


def figure(title: str, sub: str, **kw):
    fig, ax = plt.subplots(**kw)
    ax.set_title(title, pad=22)
    subtitle(ax, sub)
    return fig, ax
