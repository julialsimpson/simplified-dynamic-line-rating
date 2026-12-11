"""
plots.py — static figures for the two demo experiments.

Created: 2026-12-11
Decisions and assumptions:
    # DECISION: legends below the axes, horizontal; every subplot has its own
    #   x tick labels and x axis title; notes go below the plot.
    # DECISION: colors match the interactive page (validated for color-vision
    #   deficiency against #FAF3EA): #1E73A8, #C8553D, #8E5BB0.
Modifications: (none)
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

S1, S2, S3 = "#1E73A8", "#C8553D", "#8E5BB0"
INK, GRID, PAPER = "#3A3C22", "#E6DCCB", "#FAF3EA"


def _style(ax):
    ax.set_facecolor(PAPER)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK, labelsize=8)
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def plot_bearing_sweep(rows, cor, path):
    wd = np.array([r["wind_from_deg"] for r in rows])
    A = np.array([[r[f"span_{k}"] for k in range(cor.n)] for r in rows])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), facecolor=PAPER, gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    _style(ax)
    for k in range(cor.n):
        ax.plot(wd, A[:, k], color=GRID if k not in (0, 8, 9) else S3, lw=1 if k not in (0, 8, 9) else 1.4)
    ax.plot(wd, A.min(1), color=S2, lw=2.2)
    ax.set_xticks(range(0, 361, 45))
    ax.set_xlabel("Wind direction (degrees, from)", color=INK, fontsize=9)
    ax.set_ylabel("Ampacity (A)", color=INK, fontsize=9)
    ax.set_title("Same weather at every point; only the bearing differs", color=INK, fontsize=10)
    ax2 = axes[1]
    _style(ax2)
    ax2.bar(range(cor.n), np.round(cor.bearing_deg % 180), color=S1, width=0.7)
    ax2.set_xticks(range(cor.n))
    ax2.set_xlabel("Rating point (0 = Holbrook, 12 = Ruland Road)", color=INK, fontsize=9)
    ax2.set_ylabel("Conductor axis (degrees, mod 180)", color=INK, fontsize=9)
    ax2.set_title("Conductor bearing by point", color=INK, fontsize=10)
    h = [plt.Line2D([], [], color=S2, lw=2.2, label="Corridor minimum (weakest span)"),
         plt.Line2D([], [], color=S3, lw=1.4, label="Points 0, 8, 9 (bearing outliers)"),
         plt.Line2D([], [], color=GRID, lw=1, label="Other points")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.text(0.5, 0.005, "* Illustrative: 30 °C, 2 m/s, 1000 W/m², Drake ACSR at 95 °C; IEEE Std 738-2023.",
             ha="center", fontsize=7, color=INK)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_frechet(rows, path):
    rho = [r["rho"] for r in rows]
    fig, ax = plt.subplots(figsize=(7, 4.2), facecolor=PAPER)
    _style(ax)
    ax.fill_between(rho, [r["frechet_lower"] for r in rows], [r["comonotone"] for r in rows],
                    color=S1, alpha=0.12, lw=0)
    ax.plot(rho, [r["comonotone"] for r in rows], color=S2, lw=2, ls="--")
    ax.plot(rho, [r["corridor_quantile"] for r in rows], color=S1, lw=2.2, marker="o", ms=4)
    ax.plot(rho, [r["frechet_lower"] for r in rows], color=S3, lw=2, ls=":")
    ax.set_xlabel("Correlation between spans (0 = independent, 1 = lockstep)", color=INK, fontsize=9)
    ax.set_ylabel("Corridor rating at P10 (A)", color=INK, fontsize=9)
    h = [plt.Line2D([], [], color=S1, lw=2.2, marker="o", ms=4, label="Corridor 10th percentile"),
         plt.Line2D([], [], color=S2, lw=2, ls="--", label="Min of per-span 10th percentiles"),
         plt.Line2D([], [], color=S3, lw=2, ls=":", label="Fréchet lower bound")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.text(0.5, 0.005, "* Illustrative synthetic draws (equicorrelated Gaussian copula); not HRRR, not the vine.",
             ha="center", fontsize=7, color=INK)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
