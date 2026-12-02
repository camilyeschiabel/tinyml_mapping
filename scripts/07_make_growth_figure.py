#!/usr/bin/env python3
"""
Generate the Google Scholar growth figure (fig_growth) matching the style of
04_make_figures.py and ACM Computing Surveys (CSUR) accessibility guidelines.

Usage
-----
  python3 07_make_growth_figure.py -o results/figures

Requires matplotlib and fonttools (pip install -r requirements.txt).

Design & ACM Accessibility Notes
--------------------------------
- Drawn at the exact paper width (FIG_WIDTH["fig_growth"] = 0.50 of \linewidth,
  i.e., 3.16 in), without bbox_inches="tight", so typography prints at true
  6.5-7.5 pt and stays consistent with all other figures in the manuscript.
- Uses Linux Biolinum O (with DejaVu Sans fallback) and Paul Tol's colour-blind
  safe palette (#4477AA / #2B5278) with >= 4.5:1 WCAG AA contrast against white.
- Redundant visual encoding for accessibility (ACM SIGACCESS / CSUR):
  complete years use solid fill, while the partial year (2026*) combines a
  tinted fill, darker border, diagonal hatching, and an inline legend/label.
- Embeds PDF Title/Description metadata and keeps clean vector text (fonttype 42)
  for screen readers and searchable PDFs.
"""

import argparse
import itertools
import os
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.patches import FancyArrowPatch, Patch
from matplotlib.path import Path as MplPath


# ============================================================================
# Layout: width of the figure in the paper
# ============================================================================
TEXT_WIDTH = 6.32  # inches: \linewidth of the ACM manuscript format (455 pt)
FIG_WIDTH = {
    "fig_growth": 0.50,
}


def width(name):
    return TEXT_WIDTH * FIG_WIDTH[name]


# ============================================================================
# Typeface (same setup as 04_make_figures.py)
# ============================================================================
BIOLINUM = {"LinBiolinum_R.otf", "LinBiolinum_RB.otf", "LinBiolinum_RI.otf"}
FONT_DIRS = [
    "/usr/share/texlive/texmf-dist/fonts/opentype/public/libertine",
    "/usr/local/texlive",
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    str(Path.home() / ".fonts"),
    str(Path.home() / ".local/share/fonts"),
    "/Library/Fonts",
    str(Path.home() / "Library/Fonts"),
]
CACHE = Path.home() / ".cache" / "tinyml_mapping_fonts"


def find_biolinum():
    found = {}
    kpse = shutil.which("kpsewhich")
    if kpse:
        for name in BIOLINUM:
            out = subprocess.run([kpse, name], capture_output=True, text=True).stdout.strip()
            if out:
                found[name] = out
    for d in FONT_DIRS:
        if len(found) == len(BIOLINUM) or not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d):
            for f in files:
                if f in BIOLINUM and f not in found:
                    found[f] = os.path.join(root, f)
    return found


def otf_to_ttf(src, dst):
    """Convert a CFF-based OpenType font to TrueType outlines (fontTools)."""
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont, newTable

    font = TTFont(src)
    order = font.getGlyphOrder()
    glyphs = font.getGlyphSet()
    font["loca"] = newTable("loca")
    font["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder, glyf.glyphs = order, {}
    for name in order:
        pen = TTGlyphPen(glyphs)
        glyphs[name].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf[name] = pen.glyph()
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    font["head"].glyphDataFormat = 0
    font["maxp"] = maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    for attr in (
        "maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs",
        "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions",
        "maxComponentElements",
    ):
        setattr(maxp, attr, 1 if attr == "maxZones" else 0)
    post = font["post"]
    post.formatType, post.extraNames, post.mapping, post.glyphOrder = 2.0, [], {}, order
    font.sfntVersion = "\000\001\000\000"
    font.save(dst)


def setup_font():
    found = find_biolinum()
    if len(found) < len(BIOLINUM):
        print("WARNING: Linux Biolinum not found (install TeX Live or fonts-linuxlibertine); "
              "using DejaVu Sans")
        return "DejaVu Sans"
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        for name, path in found.items():
            ttf = CACHE / name.replace(".otf", ".ttf")
            if not ttf.exists():
                otf_to_ttf(path, ttf)
            fm.fontManager.addfont(str(ttf))
        return "Linux Biolinum O"
    except Exception as e:
        print(f"WARNING: could not prepare Linux Biolinum ({e}); using DejaVu Sans")
        return "DejaVu Sans"


# ============================================================================
# Style (Paul Tol colour-blind safe palette, WCAG AA contrast >= 4.5:1)
# ============================================================================
INK = "#1E1E1E"         # >16:1 contrast on white
MUTED = "#595959"       # ~7.0:1 contrast on white (WCAG AAA)
GRID = "#EBEBEB"        # subtle guide lines
BLUE = "#4477AA"        # Paul Tol Bright Blue (~4.8:1 contrast on white)
BLUE_DARK = "#24476B"   # High-contrast accent (~9.5:1 contrast on white)
BLUE_TINT = "#EEF4FA"   # Soft tint for hatched partial-year bar


def apply_style(family):
    plt.rcParams.update({
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": family,
        "font.size": 7.5,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.titlesize": 8,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 6,
        "axes.labelsize": 7.5,
        "axes.labelpad": 4,
        "axes.edgecolor": MUTED,
        "axes.linewidth": 0.65,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "axes.grid": False,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "xtick.labelsize": 6.8,
        "ytick.labelsize": 6.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelcolor": INK,
        "ytick.labelcolor": INK,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.major.pad": 4,
        "ytick.major.pad": 3,
        "hatch.linewidth": 0.7,
        "lines.linewidth": 1.4,
        "lines.markersize": 4,
        "patch.linewidth": 0,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "figure.constrained_layout.use": True,
        "figure.constrained_layout.h_pad": 0.02,
        "figure.constrained_layout.w_pad": 0.02,
    })


# ============================================================================
# Overlap check & save helpers (from 04_make_figures.py)
# ============================================================================
def _text_polygon(t, renderer):
    """Corners of the (possibly rotated) rectangle that a text occupies."""
    import math
    box = t.get_window_extent(renderer)
    th = math.radians(t.get_rotation() % 180)
    c, s = abs(math.cos(th)), abs(math.sin(th))
    W, H = box.width, box.height
    det = c * c - s * s
    if abs(det) < 1e-6:
        w, h, th = W, H, 0.0
    else:
        w, h = (W * c - H * s) / det, (H * c - W * s) / det
    cx, cy = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
    ux, uy = math.cos(th), math.sin(th)
    vx, vy = -uy, ux
    return [
        (cx + a * w / 2 * ux + b * h / 2 * vx, cy + a * w / 2 * uy + b * h / 2 * vy)
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def _polygons_overlap(p, q, tol=0.5):
    """Separating-axis test for two convex quadrilaterals (pixels)."""
    for poly in (p, q):
        for k in range(4):
            x1, y1 = poly[k]
            x2, y2 = poly[(k + 1) % 4]
            ax_, ay_ = y1 - y2, x2 - x1
            n = (ax_ ** 2 + ay_ ** 2) ** 0.5 or 1
            pp = [(x * ax_ + y * ay_) / n for x, y in p]
            qq = [(x * ax_ + y * ay_) / n for x, y in q]
            if max(pp) <= min(qq) + tol or max(qq) <= min(pp) + tol:
                return False
    return True


def check_overlaps(fig, name):
    """Warn if any two visible text labels of the figure overlap."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    texts = [
        t for t in fig.findobj(matplotlib.text.Text)
        if t.get_visible() and t.get_text().strip() and t.get_figure() is fig
    ]
    polys = [(t, _text_polygon(t, renderer)) for t in texts]
    found = [
        (a.get_text(), b.get_text())
        for (a, p), (b, q) in itertools.combinations(polys, 2)
        if _polygons_overlap(p, q)
    ]
    for a, b in found:
        print(f"  WARNING: overlapping text in {name}: {a!r} / {b!r}")
    return not found


def save(fig, folder, name, pdf_metadata=None):
    check_overlaps(fig, name)
    fig.savefig(folder / f"{name}.pdf", metadata=pdf_metadata)
    fig.savefig(folder / f"{name}.png")
    plt.close(fig)
    print(f"  {name}.pdf / {name}.png")


# ============================================================================
# Figure: Google Scholar results per year for "TinyML"
# ============================================================================
SCHOLAR_DATA = [
    ("2019",  86,   False),
    ("2020",  212,  False),
    ("2021",  582,  False),
    ("2022",  1100, False),
    ("2023",  1750, False),
    ("2024",  2660, False),
    ("2025",  5460, False),
    ("2026*", 7090, True),
]


def fig_growth(folder):
    labels = [d[0] for d in SCHOLAR_DATA]
    values = [d[1] for d in SCHOLAR_DATA]
    partial = [d[2] for d in SCHOLAR_DATA]
    xs = list(range(len(labels)))

    fig, ax = plt.subplots(figsize=(width("fig_growth"), 2.15))

    # Complete years (2019-2025): solid Paul Tol blue
    complete_xs = [x for x, p in zip(xs, partial) if not p]
    complete_vals = [v for v, p in zip(values, partial) if not p]
    ax.bar(
        complete_xs, complete_vals, width=0.58,
        color=BLUE, edgecolor=BLUE, linewidth=0.6, zorder=2,
    )

    # Partial year (2026*): redundant encoding (tinted fill + border + hatch)
    partial_xs = [x for x, p in zip(xs, partial) if p]
    partial_vals = [v for v, p in zip(values, partial) if p]
    ax.bar(
        partial_xs, partial_vals, width=0.58,
        facecolor=BLUE_TINT, edgecolor=BLUE_DARK, linewidth=0.85,
        hatch="////", zorder=2,
    )

    # Direct value labels above bars (clean, single tier, tabular formatting)
    for x, v, is_partial in zip(xs, values, partial):
        ax.text(
            x, v + 140, f"{v:,}",
            ha="center", va="bottom",
            fontsize=6.3,
            fontweight="bold" if is_partial else "normal",
            color=BLUE_DARK if is_partial else INK,
            zorder=4,
        )

    # Discreet curved trend arrow for cumulative 2019 -> 2025 growth (~63x)
    verts = [
        (0.0, 620),    # start just above 2019 bar
        (1.4, 3000),   # control point 1 (follows growth curve smoothly)
        (3.8, 5300),   # control point 2
        (5.55, 5750),  # end beside top-left of 2025 bar
    ]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    arrow = FancyArrowPatch(
        path=MplPath(verts, codes),
        arrowstyle="-|>,head_length=3.0,head_width=1.7",
        color=BLUE_DARK,
        linewidth=0.95,
        zorder=3,
    )
    ax.add_patch(arrow)
    ax.text(
        2.55, 4350, "≈ 63× (2019–2025)",
        ha="center", va="center",
        fontsize=6.5, fontweight="bold", color=BLUE_DARK,
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="none", alpha=0.92),
        zorder=5,
    )

    # Compact accessible legend clarifying solid vs. partial year encoding
    legend_handles = [
        Patch(facecolor=BLUE, edgecolor=BLUE, linewidth=0.6, label="Full year"),
        Patch(facecolor=BLUE_TINT, edgecolor=BLUE_DARK, linewidth=0.8,
              hatch="////", label="Partial year (*)"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper left",
        frameon=False,
        fontsize=6.3,
        handlelength=1.2,
        handleheight=0.9,
        labelspacing=0.3,
        borderpad=0.1,
    )

    # Horizontal x-axis labels (no rotation needed at 6.5 pt)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels, fontsize=6.5)

    # Y-axis with top 8,000 gridline clearly visible and thousands separators
    ax.set_yticks([0, 2000, 4000, 6000, 8000])
    ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_xlim(-0.55, len(xs) - 0.45)
    ax.set_ylim(0, 8400)
    ax.set_ylabel("Google Scholar results", fontsize=7.2)
    ax.yaxis.grid(True)
    ax.spines["left"].set_visible(False)

    metadata = {
        "Title": "Annual Google Scholar search results for TinyML (2019–2026)",
        "Subject": (
            "Bar chart showing yearly Google Scholar results for TinyML: "
            "86 in 2019, 212 in 2020, 582 in 2021, 1,100 in 2022, 1,750 in 2023, "
            "2,660 in 2024, 5,460 in 2025 (~63x growth), and 7,090 in partial year 2026."
        ),
    }
    save(fig, folder, "fig_growth", pdf_metadata=metadata)


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("-o", "--output", default="results/figures")
    args = p.parse_args()
    folder = Path(args.output)
    folder.mkdir(parents=True, exist_ok=True)
    apply_style(setup_font())

    print(f"Writing fig_growth to {folder}/")
    fig_growth(folder)
    print("Done.")


if __name__ == "__main__":
    main()
