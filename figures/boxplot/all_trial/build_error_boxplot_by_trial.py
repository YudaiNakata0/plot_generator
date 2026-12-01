#!/usr/bin/env python3
"""Per-trial position-error box plots vs. wall angle, all in one axes (SVG + PDF + PNG).

Improved version of rmse_by_angle: instead of one RMSE marker per trial, every trial is
drawn as a thin box plot of its position error r (like a candlestick chart).

What the figure shows
  * x: wall angle; inside each angle group the diameters sit side by side
    (d = 5: blue, 7: orange, 10: grey) and the trials of one condition are adjacent thin boxes
    in trial-number order.
  * box = 25-75 %, centre line = median, whiskers = min-max (whis=[0, 100], as in scripts/boxplot_*).
  * Excluded (same as rmse_by_angle): d = 14, filament / noFC / noVS trials, d7 +10 deg #2 (out of use).

Data: stats/errors/d{d}_{angle}deg_{n}_errors_*.npz (key "error_r", mm)
Run from the repository top:  ./storage/build_error_boxplot_by_trial.py [--no-export]
Outputs (same directory as this script): error_boxplot_by_trial.svg / .pdf / .png
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = Path(__file__).resolve().parent
ERRORS = OUT.parent / "stats" / "errors"

# ================================================================ CONFIG ===
ANGLES = [-20, -10, 0, 10, 20]
DIAMETERS = [5, 7, 10]
EXCLUDE = {(7, 10, 2)}  # (d, angle, trial): out of use
# (d, angle, trial) that were NOT sealed (water test failed).  Taken from rmse_by_angle.svg
# (hollow markers; its source exp_report.md is not in this repository) by matching each
# marker's RMSE to stats/errors/rms.csv -- all 33 markers matched exactly.
NOT_SEALED = {
    (5, -20, 2), (7, -20, 3),
    (10, 0, 1), (10, 0, 2),
    (5, 10, 3), (7, 10, 1), (7, 10, 4),
    (5, 20, 1), (5, 20, 2), (5, 20, 3),
    (7, 20, 1), (7, 20, 2), (7, 20, 3),
}
FAIL_LS = (0, (1, 1.5))  # dotted: box outline / median / whiskers / caps of not-sealed trials
EDGE = "black"  # box outline, median, whiskers and caps
FILL = {  # box fill colour per diameter
    5: "#92B1D9",
    7: "#C1D8E9",
    10: "#DBDDEF",
}
CAP_W = 0.35        # width of the whisker caps [deg]
# horizontal centre of each diameter inside an angle group [deg]
SLOTS_TWO = {5: -2.2, 7: 2.2}             # angles with d = 5 and 7 only
SLOTS_THREE = {5: -3.2, 7: 0.0, 10: 3.2}  # 0 deg, where d = 10 was also tested
PITCH = 0.85        # distance between neighbouring trial boxes [deg]
BOX_W = 0.72        # box width [deg]
LINE_W = 1.0
YMAX = 30
FIGSIZE = (760 / 72, 290 / 72)   # same size as rmse_by_angle / d5_boxplots_wide
LEGEND_X = -15.2    # left edge of the diameter legend (inside the axes, top) [deg]
LEGEND2_X = -1.8    # left edge of the sealed / not sealed legend [deg]
FONT_PX = 24
# ===========================================================================

plt.rcParams.update({
    "svg.fonttype": "none",
    "font.family": ["Times New Roman", "Liberation Serif"],
    "font.size": FONT_PX,
    "axes.unicode_minus": False,
    "mathtext.fontset": "stix",
})


def collect():
    """{(d, angle): [(trial number, error_r array), ...]} in trial-number order."""
    pat = re.compile(r"d(\d+)_(-?\d+)deg_(\d+)_errors_.+\.npz$")
    found = defaultdict(list)
    for path in ERRORS.glob("d*_errors_*.npz"):
        m = pat.match(path.name)
        if not m:
            continue
        d, angle, n = int(m[1]), int(m[2]), int(m[3])
        if d not in DIAMETERS or angle not in ANGLES or (d, angle, n) in EXCLUDE:
            continue
        found[(d, angle)].append((n, np.load(path)["error_r"]))
    return {k: sorted(v, key=lambda t: t[0]) for k, v in found.items()}


def main():
    data = collect()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for angle in ANGLES:
        present = [d for d in DIAMETERS if (d, angle) in data]
        slots = SLOTS_THREE if len(present) == 3 else SLOTS_TWO
        for d in present:
            trials = data[(d, angle)]
            runs = [r for _, r in trials]
            x0 = angle + slots[d]
            pos = [x0 + PITCH * (i - (len(runs) - 1) / 2) for i in range(len(runs))]
            line = {"color": EDGE, "linewidth": LINE_W}
            bp = ax.boxplot(runs, positions=pos, widths=BOX_W, whis=[0, 100], patch_artist=True,
                            manage_ticks=False, showfliers=False,
                            boxprops={"facecolor": FILL[d], "edgecolor": EDGE, "linewidth": LINE_W},
                            medianprops={"color": EDGE, "linewidth": LINE_W + 0.2},
                            whiskerprops=line, capprops=line, zorder=3)
            # matplotlib 3.5 has no `capwidths`: set the cap length here (2 caps per box)
            for i, cap in enumerate(bp["caps"]):
                x = pos[i // 2]
                cap.set_xdata([x - CAP_W / 2, x + CAP_W / 2])
            # not sealed: dotted outline, median, whiskers and caps
            for i, (n, _) in enumerate(trials):
                if (d, angle, n) in NOT_SEALED:
                    bp["boxes"][i].set_linestyle(FAIL_LS)
                    lines = bp["whiskers"][2 * i:2 * i + 2] + bp["caps"][2 * i:2 * i + 2]
                    for art in [bp["medians"][i]] + lines:
                        art.set_linestyle(FAIL_LS)

    ax.set_xlim(-25.5, 25.5)
    ax.set_xticks(ANGLES)
    ax.set_xticklabels([str(a) for a in ANGLES])
    for a in ANGLES[:-1]:  # light separators between angle groups
        ax.axvline(a + 5, color="#e0e0e0", linewidth=1, zorder=0)
    ax.set_ylim(0, YMAX)
    ax.set_yticks(range(0, YMAX + 1, 10))
    ax.yaxis.grid(True, linestyle="--", color="#b0b0b0", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.set_xlabel("Wall angles [deg]")
    ax.set_ylabel("Position error [mm]")

    # frame as in FC_boxplots.svg (matplotlib default: rounded, white, alpha 0.8, edge #cccccc);
    # inner spacing tightened so the legends fit in the empty space above the boxes
    leg_kw = dict(loc="upper left", bbox_transform=ax.transData, frameon=True,
                  handlelength=1.5, handletextpad=0.5, labelspacing=0.25,
                  borderpad=0.3, borderaxespad=0.3)
    # diameters: above the -10 deg group
    diam = ax.legend(handles=[Patch(facecolor=FILL[d], edgecolor=EDGE, linewidth=LINE_W,
                                    label=f"d = {d} mm") for d in DIAMETERS],
                     bbox_to_anchor=(LEGEND_X, YMAX), **leg_kw)
    ax.add_artist(diam)
    # sealed / not sealed: above the 0 .. +10 deg groups (two rows, so it clears their whiskers)
    ax.legend(handles=[Patch(facecolor="white", edgecolor=EDGE, linewidth=LINE_W, label="Sealed"),
                       Patch(facecolor="white", edgecolor=EDGE, linewidth=LINE_W,
                             linestyle=FAIL_LS, label="Not sealed")],
              bbox_to_anchor=(LEGEND2_X, YMAX), **leg_kw)

    fig.tight_layout(pad=0.3)
    svg = OUT / "error_boxplot_by_trial.svg"
    fig.savefig(svg)
    fig.savefig(OUT / "error_boxplot_by_trial.png", dpi=200)
    if "--no-export" not in sys.argv:
        pdf = OUT / "error_boxplot_by_trial.pdf"
        if shutil.which("inkscape"):
            subprocess.run(["inkscape", str(svg), "--export-type=pdf",
                            f"--export-filename={pdf}"], check=True)
        else:
            subprocess.run(["rsvg-convert", "-f", "pdf", str(svg), "-o", str(pdf)], check=True)


if __name__ == "__main__":
    main()
