#!/usr/bin/env python3
"""
Generate the flowchart of the selection process (fig_selection, Section 4.3).

Usage
-----
  python3 08_make_selection_figure.py data/extraction.csv -o results/figures

Requires matplotlib and fonttools (pip install -r requirements.txt).

Design
------
- Same typeface, palette, and size rules as 04_make_figures.py, whose helpers
  are reused: drawn at the exact width it has in the paper, Linux Biolinum,
  fonts embedded as TrueType (fonttype 42), no cropping.
- Each database keeps the color it has in the overlap figure (fig_overlap):
  Google Scholar yellow, Scopus cyan, IEEE Xplore teal. Included studies are
  blue and excluded studies rose, as in the other figures. Every number is
  written in the boxes, so no information depends on color alone.
- The counts of included studies by type and of excluded studies by reason
  are read from the extraction sheet, so the figure stays consistent with it.
  The counts of the search and selection steps come from Section 4.3.
"""

import argparse
import csv
import importlib.util
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("figs", HERE / "04_make_figures.py")
figs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(figs)

NAME = "fig_selection"
WIDTH = figs.TEXT_WIDTH * 0.90   # \includegraphics[width=0.9\linewidth]
HEIGHT = 4.15

DB = [  # name, color, results, records, record note
    ("Google Scholar", figs.YELLOW, "\u224817,000 results", "1,201 records", "first 20 pages per year"),
    ("Scopus", figs.CYAN, "4,150 results", "4,150 records", "full export"),
    ("IEEE Xplore", figs.TEAL, "3,067 results", "2,838 records",
     "per-year export; 2025\nlimited to the first 1,000"),
]
NEUTRAL_FILL, NEUTRAL_EDGE = "#F4F4F4", "#8A8A8A"
IN_FILL, OUT_FILL = "#DDE6F0", "#FBE3E6"


def tint(hex_color, alpha):
    """Blend a color with white (opaque result, safe for every PDF viewer)."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    mix = lambda c: round(255 - alpha * (255 - c))
    return f"#{mix(r):02X}{mix(g):02X}{mix(b):02X}"


def box(ax, x, y, w, h, title, detail=None, fill=NEUTRAL_FILL, edge=NEUTRAL_EDGE, lw=0.8):
    """Rounded box centered at (x, y) with a bold title and optional detail."""
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=0.05",
                                facecolor=fill, edgecolor=edge, linewidth=lw, zorder=2))
    if detail is None:
        ax.text(x, y, title, ha="center", va="center", fontsize=7.5,
                fontweight="bold", zorder=3)
        return
    n = detail.count("\n") + 1
    shift = 0.055 * n
    ax.text(x, y + shift, title, ha="center", va="center", fontsize=7.5,
            fontweight="bold", zorder=3)
    ax.text(x, y + shift - 0.075, detail, ha="center", va="top", fontsize=6.6,
            color=figs.MUTED, linespacing=1.15, zorder=3)


def arrow(ax, start, end):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=7,
                                 color=figs.MUTED, linewidth=0.8,
                                 shrinkA=0, shrinkB=0, zorder=1))


def counts(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    included = Counter(r["B1_paper_type"].strip() for r in rows if r["B5_discard"].strip() == "NO")
    reasons = Counter(r["B6_discard_reason"].strip() for r in rows if r["B5_discard"].strip() == "YES")
    return len(rows), included, reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", help="extraction sheet (CSV, UTF-8)")
    parser.add_argument("-o", "--output", default="figures", help="output folder")
    args = parser.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    figs.apply_style(figs.setup_font())
    plt.rcParams["figure.constrained_layout.use"] = False

    n_studies, inc, exc = counts(args.csv)
    n_inc, n_exc = sum(inc.values()), sum(exc.values())

    fig = plt.figure(figsize=(WIDTH, HEIGHT))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, WIDTH)
    ax.set_ylim(0, HEIGHT)
    ax.axis("off")

    # Layout (inches)
    left, right = 0.95, WIDTH - 0.04
    gap = 0.14
    cw = (right - left - 2 * gap) / 3
    cols = [left + cw / 2 + i * (cw + gap) for i in range(3)]
    mid = (left + right) / 2
    wide = right - left
    rows = {"search": 3.86, "records": 3.25, "top": 2.62, "all": 2.13,
            "unique": 1.64, "elig": 1.08, "final": 0.38}
    hs = {"search": 0.40, "records": 0.50, "top": 0.40, "all": 0.26,
          "unique": 0.40, "elig": 0.40, "final": 0.56}

    stages = [("search", "Search"), ("records", "Collection"), ("top", "Selection"),
              ("all", "Merge"), ("unique", "Deduplication"), ("elig", "Eligibility"),
              ("final", "Result")]
    for key, label in stages:
        ax.text(0.04, rows[key], label, ha="left", va="center", fontsize=7,
                fontweight="bold", color=figs.MUTED)

    for x, (name, color, results, records, note) in zip(cols, DB):
        box(ax, x, rows["search"], cw, hs["search"], name, results,
            fill=tint(color, 0.45), edge=color, lw=1.0)
        box(ax, x, rows["records"], cw, hs["records"], records, note,
            fill=tint(color, 0.18), edge=color)
        box(ax, x, rows["top"], cw, hs["top"], "120 studies", "20 most cited per year",
            fill=tint(color, 0.18), edge=color)
        for a, b in (("search", "records"), ("records", "top")):
            arrow(ax, (x, rows[a] - hs[a] / 2), (x, rows[b] + hs[b] / 2))
        arrow(ax, (x, rows["top"] - hs["top"] / 2), (x, rows["all"] + hs["all"] / 2))

    box(ax, mid, rows["all"], wide, hs["all"], "360 records")
    box(ax, mid, rows["unique"], wide, hs["unique"],
        f"{n_studies} unique studies after removing duplicates",
        "187 in one database \u00b7 65 in two \u00b7 14 in all three \u00b7 1 repeated within Scopus")
    box(ax, mid, rows["elig"], wide, hs["elig"], "Eligibility assessment based on the full text",
        "language model (Claude Opus 5.5) with manual verification of every record")
    for a, b in (("all", "unique"), ("unique", "elig")):
        arrow(ax, (mid, rows[a] - hs[a] / 2), (mid, rows[b] + hs[b] / 2))

    fw = (wide - gap) / 2
    xi, xe = left + fw / 2, right - fw / 2
    detail_inc = (f"{inc['EMPIRICAL']} empirical \u00b7 {inc['FRAMEWORK_HW']} framework or hardware\n"
                  f"{inc['SURVEY']} surveys \u00b7 {inc['THEORETICAL']} theoretical")
    order = ["D1", "D2", "D3", "D4", "D5", "D6", "D7"]
    parts = [f"{c}: {exc[c]}" for c in order if exc.get(c)]
    detail_exc = " \u00b7 ".join(parts[:3]) + "\n" + " \u00b7 ".join(parts[3:])
    box(ax, xi, rows["final"], fw, hs["final"], f"{n_inc} included studies", detail_inc,
        fill=IN_FILL, edge=figs.BLUE, lw=1.0)
    box(ax, xe, rows["final"], fw, hs["final"], f"{n_exc} excluded studies", detail_exc,
        fill=OUT_FILL, edge=figs.ROSE, lw=1.0)
    for x in (xi, xe):
        arrow(ax, (x, rows["elig"] - hs["elig"] / 2), (x, rows["final"] + hs["final"] / 2))

    fig.text(0, 0, "")  # keep the canvas size fixed
    figs.save(fig, out, NAME)


if __name__ == "__main__":
    main()
