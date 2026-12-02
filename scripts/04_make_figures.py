#!/usr/bin/env python3
"""
Generate the figures of the results section.

Usage
-----
  python3 04_make_figures.py extraction.csv sample.csv -o figures

Requires matplotlib and fonttools (pip install -r requirements.txt).

Design
------
- Each figure is drawn at the exact width it has in the paper (FIG_WIDTH, in
  inches, from the \\includegraphics widths of the LaTeX source), and saved
  without cropping, so its text prints at the stated size (7-8 pt) and all
  figures share the same type size. If a width changes in the LaTeX source,
  change it here too.
- Typeface: Linux Biolinum, the sans-serif face of the ACM template. The
  script looks for the OpenType files installed with TeX Live or with the
  fonts-linuxlibertine package, converts them to TrueType in a local cache
  (ACM requires embedded fonts and rejects Type 3), and falls back to
  DejaVu Sans if they are not found.
- Colors: Paul Tol's colour-blind safe palettes. The same meaning keeps the
  same color in every figure (blue: inside MLPerf Tiny or among implemented
  workloads; rose: outside it). Values are written next to every bar, so no
  information depends on color alone.
- After drawing each figure, the script checks whether any two text labels
  overlap and prints a warning if they do.

Each figure is saved as PDF (vector, for LaTeX) and PNG (preview).

Figures
-------
  fig_years            RQ1  sampled studies by year and study type (studies)
  fig_overlap          RQ1  overlap between databases (studies)
  fig_exclusion        RQ2  exclusion reasons of empirical and framework or
                            hardware studies (studies)
  fig_datatype_task    RQ3  data type x task, MLPerf Tiny pairs outlined
                            (workloads)
  fig_datatype_year    RQ3  data type by year of publication (workloads)
  fig_models           RQ4  architecture families and learning paradigms,
                            inside or outside the suite (studies)
  fig_reporting        RQ5  share of studies that report each resource
                            (studies)
  fig_mlperf_use       RQ6  mention, use, and limitations of MLPerf Tiny by
                            study type (studies)
  fig_ideas            RQ7  workload ideas by data type, split by whether
                            the data type and domain appear among the
                            implemented workloads (ideas)
"""

import argparse
import csv
import itertools
import os
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Rectangle

# ============================================================================
# Layout: widths of the figures in the paper
# ============================================================================
TEXT_WIDTH = 6.32  # inches: \linewidth of the ACM manuscript format (455 pt)
FIG_WIDTH = {      # fraction of \linewidth used in \includegraphics
    "fig_years": 0.58, "fig_overlap": 0.38, "fig_exclusion": 0.60,
    "fig_datatype_task": 0.48, "fig_datatype_year": 0.48, "fig_models": 1.00,
    "fig_reporting": 0.50, "fig_mlperf_use": 0.50, "fig_ideas": 0.48,
}


def width(name):
    return TEXT_WIDTH * FIG_WIDTH[name]


# ============================================================================
# Typeface
# ============================================================================
BIOLINUM = {"LinBiolinum_R.otf", "LinBiolinum_RB.otf", "LinBiolinum_RI.otf"}
FONT_DIRS = ["/usr/share/texlive/texmf-dist/fonts/opentype/public/libertine",
             "/usr/local/texlive", "/usr/share/fonts", "/usr/local/share/fonts",
             str(Path.home() / ".fonts"), str(Path.home() / ".local/share/fonts"),
             "/Library/Fonts", str(Path.home() / "Library/Fonts")]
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
    for attr in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs",
                 "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions",
                 "maxComponentElements"):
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
    except Exception as e:  # conversion failed: fall back rather than embed Type 3
        print(f"WARNING: could not prepare Linux Biolinum ({e}); using DejaVu Sans")
        return "DejaVu Sans"


# ============================================================================
# Style
# ============================================================================
INK = "#222222"       # text
MUTED = "#666666"     # secondary text, axes
GRID = "#E5E5E5"
# Paul Tol, "bright" and "muted" schemes (colour-blind safe)
BLUE, CYAN, GREEN, YELLOW = "#4477AA", "#66CCEE", "#228833", "#CCBB44"
ROSE, PURPLE, GREY, INDIGO = "#EE6677", "#AA3377", "#BBBBBB", "#332288"
TEAL, SAND, WINE = "#44AA99", "#DDCC77", "#882255"
IN_SUITE, OFF_DEVICE_C, OUTSIDE = BLUE, GREY, ROSE
# sequential map for the heatmap: white -> Tol blue -> indigo
SEQ = LinearSegmentedColormap.from_list("tol_blue", ["#F4F7FB", "#BBD1E8", "#6699CC",
                                                     "#4477AA", "#223F6B"])


def apply_style(family):
    plt.rcParams.update({
        "pdf.fonttype": 42, "ps.fonttype": 42,
        "font.family": family, "font.size": 7.5,
        "text.color": INK, "axes.labelcolor": INK,
        "axes.titlesize": 8, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.titlepad": 6, "axes.labelsize": 7.5, "axes.labelpad": 3,
        "axes.edgecolor": MUTED, "axes.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.axisbelow": True, "axes.grid": False,
        "grid.color": GRID, "grid.linewidth": 0.6,
        "xtick.labelsize": 7, "ytick.labelsize": 7,
        "xtick.color": MUTED, "ytick.color": MUTED,
        "xtick.labelcolor": INK, "ytick.labelcolor": INK,
        "xtick.major.size": 0, "ytick.major.size": 0,
        "xtick.major.pad": 3, "ytick.major.pad": 3,
        "legend.fontsize": 7, "legend.frameon": False,
        "legend.handlelength": 1.1, "legend.handleheight": 0.9,
        "legend.handletextpad": 0.4, "legend.columnspacing": 1.0,
        "legend.borderaxespad": 0.2,
        "lines.linewidth": 1.4, "lines.markersize": 4,
        "patch.linewidth": 0,
        "figure.dpi": 150, "savefig.dpi": 300,
        "figure.constrained_layout.use": True,
        "figure.constrained_layout.h_pad": 0.02, "figure.constrained_layout.w_pad": 0.02,
    })


# ============================================================================
# Labels and constants
# ============================================================================
EMPTY = {"", "-"}
YEARS = ["2021", "2022", "2023", "2024", "2025", "2026"]
APPLIED = {"EMPIRICAL", "FRAMEWORK_HW"}
TYPE_LABEL = {"EMPIRICAL": "Empirical", "FRAMEWORK_HW": "Framework or hardware",
              "SURVEY": "Survey", "THEORETICAL": "Theoretical",
              "NOT_CLASSIFIED": "Not classified (D7)"}
DT_LABEL = {"IMAGE": "Image", "AUDIO": "Audio", "TIME_SERIES": "Time series",
            "TABULAR": "Tabular", "RF_RADAR_SIGNAL": "RF or radar",
            "POINT_CLOUD_3D": "3D point cloud", "TEXT": "Text",
            "MULTIMODAL": "Multimodal", "OTHER": "Other"}
TASK_LABEL = {"BINARY_CLASSIF": "Binary\nclassif.", "MULTICLASS_CLASSIF": "Multiclass\nclassif.",
              "ANOMALY": "Anomaly\ndetection", "OBJECT_DETECTION": "Object\ndetection",
              "SEGMENTATION": "Segmen-\ntation", "REGRESSION_FORECAST": "Regression,\nforecast",
              "CONTROL_PLANNING": "Control,\nplanning", "DATA_COMPRESSION": "Compres-\nsion",
              "OTHER": "Other"}
TASK_SHORT = {"BINARY_CLASSIF": "Binary classif.", "MULTICLASS_CLASSIF": "Multiclass classif.",
              "ANOMALY": "Anomaly detection", "OBJECT_DETECTION": "Object detection",
              "SEGMENTATION": "Segmentation", "REGRESSION_FORECAST": "Regression, forecast",
              "CONTROL_PLANNING": "Control, planning", "DATA_COMPRESSION": "Compression",
              "OTHER": "Other"}
REASON_LABEL = {"D1": "D1  Only non-tiny hardware", "D2": "D2  MCU only collects data",
                "D3": "D3  No ML model", "D4": "D4  No workload idea",
                "D5": "D5  Out of scope", "D6": "D6  No deployment or target",
                "D7": "D7  Retracted or inaccessible"}
FAM_LABEL = {"CNN": "CNN", "MLP_DNN": "Dense", "AUTOENCODER": "Autoencoder", "RNN": "RNN",
             "TCN": "TCN", "TRANSFORMER_ATTENTION": "Transformer, attention", "GNN": "GNN",
             "KAN": "KAN", "TREES_ENSEMBLE": "Trees, ensembles",
             "CLASSIC_NON_TREE": "Classical (non-tree)", "CLUSTERING": "Clustering",
             "HDC": "Hyperdimensional", "BNN_TSETLIN": "BNN, Tsetlin", "SNN": "SNN",
             "FUZZY": "Fuzzy", "OTHER": "Other"}
PAR_LABEL = {"OFFLINE_INFERENCE": "Offline inference", "TRANSFER_LEARNING": "Transfer learning",
             "NAS_AUTOML": "NAS, AutoML", "CONTINUAL_ON_DEVICE": "Continual, on-device",
             "ONLINE_STREAMING": "Online, incremental", "FEDERATED": "Federated",
             "META_LEARNING": "Meta-learning", "REINFORCEMENT": "Reinforcement", "OTHER": "Other"}
MLPERF_PAIRS = {("AUDIO", "MULTICLASS_CLASSIF"): "KWS", ("IMAGE", "BINARY_CLASSIF"): "VWW",
                ("IMAGE", "MULTICLASS_CLASSIF"): "IC", ("AUDIO", "ANOMALY"): "AD",
                ("AUDIO", "BINARY_CLASSIF"): "STRM"}
SUITE_FAMILIES = {"CNN", "MLP_DNN", "AUTOENCODER"}
SUITE_PARADIGMS = {"OFFLINE_INFERENCE"}
OFF_DEVICE = {"TRANSFER_LEARNING", "NAS_AUTOML"}


def split(value):
    return [v.strip() for v in value.split(";") if v.strip() not in EMPTY]


def per_workload(values, n):
    return [[v] for v in values] if len(values) == n else [values] * n


def fmt(v):
    return f"{v:.0f}" if abs(v - round(v)) < 1e-9 else f"{v:.1f}"


# ============================================================================
# Helpers
# ============================================================================
def _text_polygon(t, renderer):
    """Corners of the (possibly rotated) rectangle that a text occupies."""
    import math
    box = t.get_window_extent(renderer)
    th = math.radians(t.get_rotation() % 180)
    c, s = abs(math.cos(th)), abs(math.sin(th))
    W, H = box.width, box.height
    det = c * c - s * s
    if abs(det) < 1e-6:  # 45 degrees: cannot recover the sides, use the box
        w, h, th = W, H, 0.0
    else:
        w, h = (W * c - H * s) / det, (H * c - W * s) / det
    cx, cy = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
    ux, uy = math.cos(th), math.sin(th)
    vx, vy = -uy, ux
    return [(cx + a * w / 2 * ux + b * h / 2 * vx, cy + a * w / 2 * uy + b * h / 2 * vy)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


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
    texts = [t for t in fig.findobj(matplotlib.text.Text)
             if t.get_visible() and t.get_text().strip() and t.get_figure() is fig]
    polys = [(t, _text_polygon(t, renderer)) for t in texts]
    found = [(a.get_text(), b.get_text()) for (a, p), (b, q) in itertools.combinations(polys, 2)
             if _polygons_overlap(p, q)]
    for a, b in found:
        print(f"  WARNING: overlapping text in {name}: {a!r} / {b!r}")
    return not found


def save(fig, folder, name):
    check_overlaps(fig, name)
    for ext in ("pdf", "png"):
        fig.savefig(folder / f"{name}.{ext}")  # no cropping: exact paper size
    plt.close(fig)
    print(f"  {name}.pdf")


def hbar(ax, labels, values, total, colors, track=None, pct=True):
    """Horizontal bars with a value label at the end of each bar."""
    y = list(range(len(labels)))
    if track:
        ax.barh(y, [track] * len(y), color="#F0F0F0", height=0.72, zorder=0)
    ax.barh(y, values, color=colors, height=0.72, zorder=2)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    xmax = track or max(values)
    for i, v in enumerate(values):
        # round half up (12.5% -> 13%), as in the text; Python's format rounds half to even
        label = f"{v}  ({int(100 * v / total + 0.5 + 1e-9)}%)" if pct else f"{v}"
        ax.text(v + xmax * 0.015, i, label, va="center", ha="left", fontsize=6.5, color=INK)
    ax.set_xlim(0, xmax * 1.22)
    ax.spines["left"].set_visible(False)
    ax.xaxis.grid(True)
    return ax


def spread(values, min_gap):
    """Shift label positions apart so that they are at least min_gap apart."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    pos = list(values)
    for _ in range(50):
        moved = False
        for a, b in zip(order, order[1:]):
            if pos[b] - pos[a] < min_gap:
                d = (min_gap - (pos[b] - pos[a])) / 2
                pos[a] -= d
                pos[b] += d
                moved = True
        if not moved:
            break
    return pos


# ============================================================================
# Figures
# ============================================================================
def fig_years(rows, folder):
    types = ["EMPIRICAL", "FRAMEWORK_HW", "SURVEY", "THEORETICAL", "NOT_CLASSIFIED"]
    colors = [BLUE, CYAN, TEAL, SAND, GREY]
    c = Counter((r["_year"], r["_type"] if r["_type"] in TYPE_LABEL else "NOT_CLASSIFIED")
                for r in rows)
    fig, ax = plt.subplots(figsize=(width("fig_years"), 2.35))
    bottom = [0] * len(YEARS)
    for t, color in zip(types, colors):
        vals = [c[(y, t)] for y in YEARS]
        ax.bar(YEARS, vals, bottom=bottom, color=color, width=0.68,
               edgecolor="white", linewidth=0.6, label=TYPE_LABEL[t], zorder=2)
        for i, v in enumerate(vals):  # value inside segments large enough
            if v >= 5:
                ax.text(i, bottom[i] + v / 2, str(v), ha="center", va="center", fontsize=6.3,
                        color="white" if color in (BLUE, TEAL) else INK)
        bottom = [b + v for b, v in zip(bottom, vals)]
    for i, total in enumerate(bottom):
        ax.text(i, total + 1.0, str(total), ha="center", va="bottom", fontsize=7,
                fontweight="bold")
    ax.set_ylabel("Studies")
    ax.set_ylim(0, max(bottom) * 1.12)
    ax.yaxis.grid(True)
    ax.spines["left"].set_visible(False)
    ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=6.6)
    save(fig, folder, "fig_years")


def fig_overlap(rows, dbs, folder):
    combo = Counter(frozenset(dbs.get(r["ID"].strip(), [])) for r in rows)
    G, S, I = "Google Scholar", "Scopus", "IEEE Xplore"
    centers = [(0, 0), (2, 0), (1, -1.7)]
    colors = [YELLOW, CYAN, TEAL]
    regions = {
        (-0.8, 0.35): combo[frozenset({G})], (2.8, 0.35): combo[frozenset({S})],
        (1.0, -2.75): combo[frozenset({I})], (1.0, 0.6): combo[frozenset({G, S})],
        (0.08, -1.1): combo[frozenset({G, I})], (1.92, -1.1): combo[frozenset({S, I})],
        (1.0, -0.5): combo[frozenset({G, S, I})],
    }
    w = width("fig_overlap")
    fig, ax = plt.subplots(figsize=(w, w * 1.02))
    for (x, y), col in zip(centers, colors):
        ax.add_patch(Circle((x, y), 1.5, facecolor=col, alpha=0.30, edgecolor="none"))
        ax.add_patch(Circle((x, y), 1.5, facecolor="none", edgecolor=col, lw=1.2))
    for (x, y), v in regions.items():
        ax.text(x, y, str(v), ha="center", va="center", fontsize=8.5, fontweight="bold")
    ax.text(-0.55, 1.68, G, ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax.text(2.55, 1.68, S, ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax.text(1.0, -3.36, I, ha="center", va="top", fontsize=7.5, fontweight="bold")
    ax.set_xlim(-1.65, 3.65)
    ax.set_ylim(-3.75, 2.05)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, folder, "fig_overlap")


def fig_exclusion(applied, folder):
    reasons = Counter(r["B6_discard_reason"].strip() for r in applied if not r["_inc"])
    order = [k for k, _ in reasons.most_common()]
    n = sum(reasons.values())
    fig, ax = plt.subplots(figsize=(width("fig_exclusion"), 0.27 * len(order) + 0.55))
    hbar(ax, [REASON_LABEL.get(k, k) for k in order], [reasons[k] for k in order], n,
         colors=ROSE)
    ax.set_xlabel(f"Excluded studies (n = {n})")
    save(fig, folder, "fig_exclusion")


def fig_datatype_task(workloads, folder):
    cell = Counter()
    for w in workloads:
        pairs = [(d, t) for d in w["dtypes"] for t in w["tasks"]]
        for pr in pairs:
            cell[pr] += 1 / len(pairs)
    dts = sorted({d for d, _ in cell}, key=lambda d: -sum(v for (dd, _), v in cell.items() if dd == d))
    tks = sorted({t for _, t in cell}, key=lambda t: -sum(v for (_, tt), v in cell.items() if tt == t))
    data = [[cell[(d, t)] for t in tks] for d in dts]
    vmax = max(max(row) for row in data)
    fig, ax = plt.subplots(figsize=(width("fig_datatype_task"), 0.2 * len(dts) + 0.95))
    ax.imshow([[v if v else float("nan") for v in row] for row in data], cmap=SEQ,
              vmin=0, vmax=vmax, aspect="auto")
    for i, d in enumerate(dts):
        for j, t in enumerate(tks):
            v = data[i][j]
            dark = v > vmax * 0.45
            if (d, t) in MLPERF_PAIRS:
                ax.add_patch(Rectangle((j - 0.47, i - 0.47), 0.94, 0.94, fill=False,
                                       edgecolor=ROSE, linewidth=1.5, zorder=3))
                # number above and workload name below a fixed gap, so that their
                # boxes cannot touch whatever the font metrics of the machine
                ax.text(j, i + 0.03, fmt(v), ha="center", va="bottom", fontsize=6.6,
                        fontweight="bold", color="white" if dark else INK)
                ax.text(j, i + 0.07, MLPERF_PAIRS[(d, t)], ha="center", va="top",
                        fontsize=5.2, color="white" if dark else INK)
            elif v:
                ax.text(j, i, fmt(v), ha="center", va="center", fontsize=6.6,
                        color="white" if dark else INK)
    ax.set_xticks(range(len(tks)))
    ax.set_xticklabels([TASK_SHORT.get(t, t) for t in tks], fontsize=6.6, rotation=38,
                       ha="right", rotation_mode="anchor")
    ax.set_yticks(range(len(dts)))
    ax.set_yticklabels([DT_LABEL.get(d, d) for d in dts])
    ax.set_xticks([x - 0.5 for x in range(1, len(tks))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(dts))], minor=True)
    ax.grid(which="minor", color="white", linewidth=1.2)
    ax.tick_params(which="minor", length=0)
    ax.spines[:].set_visible(False)
    save(fig, folder, "fig_datatype_task")
    return dts


def fig_datatype_year(workloads, dts, folder):
    dy = Counter((d, w["year"]) for w in workloads for d in w["dtypes"])
    main_dts = [d for d in dts if sum(dy[(d, y)] for y in YEARS) >= 10]
    colors = [BLUE, ROSE, GREEN, PURPLE]
    markers = ["o", "s", "^", "D"]
    styles = ["-", "--", "-", "--"]
    fig, ax = plt.subplots(figsize=(width("fig_datatype_year"), 2.15))
    ends = []
    for d, col, mk, ls in zip(main_dts, colors, markers, styles):
        vals = [dy[(d, y)] for y in YEARS]
        ax.plot(range(len(YEARS)), vals, color=col, marker=mk, linestyle=ls,
                markersize=3.6, markeredgecolor="white", markeredgewidth=0.5, zorder=3)
        ends.append((vals[-1], DT_LABEL.get(d, d), col))
    top = max(dy.values())
    pos = spread([e[0] for e in ends], top * 0.085)
    for (v, label, col), p in zip(ends, pos):
        ax.text(len(YEARS) - 1 + 0.22, p, label, color=col, va="center", ha="left",
                fontsize=7, fontweight="bold")
    ax.set_xticks(range(len(YEARS)))
    ax.set_xticklabels(YEARS)
    ax.set_xlim(-0.3, len(YEARS) - 1 + 1.35)
    ax.set_ylim(-0.8, top * 1.12)
    ax.set_ylabel("Workloads")
    ax.yaxis.grid(True)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_bounds(0, len(YEARS) - 1)
    save(fig, folder, "fig_datatype_year")


def fig_models(applied_inc, folder):
    fams = Counter(f for r in applied_inc for f in split(r["E1_architecture_family"]))
    pars = Counter(x for r in applied_inc for x in split(r["E2_paradigm"]))
    n = len(applied_inc)
    fo = [k for k, _ in fams.most_common()]
    po = [k for k, _ in pars.most_common()]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(width("fig_models"), 2.75),
                                 gridspec_kw={"width_ratios": [1, 1]})
    hbar(a1, [FAM_LABEL.get(k, k) for k in fo], [fams[k] for k in fo], n,
         colors=[IN_SUITE if k in SUITE_FAMILIES else OUTSIDE for k in fo])
    a1.set_title("Architecture families")
    a1.set_xlabel(f"Studies (n = {n})")
    hbar(a2, [PAR_LABEL.get(k, k) for k in po], [pars[k] for k in po], n,
         colors=[IN_SUITE if k in SUITE_PARADIGMS else (OFF_DEVICE_C if k in OFF_DEVICE else OUTSIDE)
                 for k in po])
    a2.set_title("Learning paradigms")
    a2.set_xlabel(f"Studies (n = {n})")
    for ax in (a1, a2):
        ax.tick_params(axis="y", labelsize=6.6)
    handles = [Rectangle((0, 0), 1, 1, color=c) for c in (IN_SUITE, OFF_DEVICE_C, OUTSIDE)]
    fig.legend(handles, ["In MLPerf Tiny", "Off-device technique", "Outside MLPerf Tiny"],
               ncol=3, loc="outside lower center")
    save(fig, folder, "fig_models")


def fig_reporting(applied_inc, folder):
    def reported(r, field):
        v = r[field].strip()
        if field == "F3_tiny_hardware":
            return v not in EMPTY and not v.lower().startswith(("none", "nenhum"))
        return v not in EMPTY
    fields = [("Tiny hardware", "F3_tiny_hardware"), ("Latency", "G4_latency"),
              ("Model size", "G2_model_size"), ("Runtime", "G6_runtime"),
              ("Numeric format", "G1_numeric_format"), ("Peak RAM", "G3_peak_ram"),
              ("On-device preprocessing", "G7_on_device_preproc"), ("Energy", "G5_energy")]
    n = len(applied_inc)
    vals = sorted([(name, sum(reported(r, f) for r in applied_inc)) for name, f in fields],
                  key=lambda x: -x[1])
    fig, ax = plt.subplots(figsize=(width("fig_reporting"), 2.05))
    hbar(ax, [v[0] for v in vals], [v[1] for v in vals], n, colors=BLUE, track=n)
    ax.set_xlabel(f"Studies that report the resource (n = {n})")
    save(fig, folder, "fig_reporting")


def fig_mlperf_use(included, folder):
    tps = ["EMPIRICAL", "FRAMEWORK_HW", "SURVEY", "THEORETICAL"]
    names = {"EMPIRICAL": "Empirical", "FRAMEWORK_HW": "Framework\nor hardware",
             "SURVEY": "Survey", "THEORETICAL": "Theoretical"}
    metrics = [("Mention", "C1_mentions_mlperf_tiny", BLUE),
               ("Use a workload", "C2_uses_mlperf_workload", ROSE),
               ("Report limitations", "C3_mentions_limitation", GREEN)]
    fig, ax = plt.subplots(figsize=(width("fig_mlperf_use"), 2.2))
    bw = 0.25
    top = 0
    for k, (label, field, color) in enumerate(metrics):
        vals = [sum(r[field].strip() == "YES" for r in included if r["_type"] == t) for t in tps]
        xs = [i + (k - 1) * bw for i in range(len(tps))]
        ax.bar(xs, vals, bw * 0.92, color=color, label=label, zorder=2)
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.25, str(v), ha="center", va="bottom", fontsize=6.3)
        top = max(top, max(vals))
    ax.set_xticks(range(len(tps)))
    ax.set_xticklabels([f"{names[t]}\n(n = {sum(r['_type'] == t for r in included)})"
                        for t in tps], fontsize=6.6, linespacing=1.05)
    ax.set_ylabel("Included studies")
    ax.set_ylim(0, top * 1.15)
    ax.yaxis.grid(True)
    ax.spines["left"].set_visible(False)
    ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=6.6)
    save(fig, folder, "fig_mlperf_use")


def fig_ideas(included, workloads, folder):
    impl = {(d, dm) for w in workloads for d in w["dtypes"] for dm in w["domains"]}
    ideas = Counter()
    for r in included:
        if r["_type"] in APPLIED:
            continue
        for item in split(r["H2_workload_ideas"]):
            parts = [x.strip() for x in item.split("|")]
            if len(parts) >= 3 and parts[1] != "UNSPECIFIED":
                ideas[(parts[1], (parts[1], parts[2]) in impl)] += 1
    order = sorted({d for d, _ in ideas}, key=lambda d: -(ideas[(d, True)] + ideas[(d, False)]))
    yes = [ideas[(d, True)] for d in order]
    no = [ideas[(d, False)] for d in order]
    y = list(range(len(order)))
    fig, ax = plt.subplots(figsize=(width("fig_ideas"), 0.2 * len(order) + 0.85))
    ax.barh(y, yes, color=IN_SUITE, height=0.72, label="Among implemented workloads", zorder=2)
    ax.barh(y, no, left=yes, color=OUTSIDE, height=0.72, label="Not implemented", zorder=2)
    top = max(a + b for a, b in zip(yes, no))
    for i, (a, b) in enumerate(zip(yes, no)):
        ax.text(a + b + top * 0.015, i, f"{a + b}" + (f"  ({b} not impl.)" if b else ""),
                va="center", ha="left", fontsize=6.3)
    ax.set_yticks(y)
    ax.set_yticklabels([DT_LABEL.get(d, d) for d in order])
    ax.invert_yaxis()
    ax.set_xlim(0, top * 1.36)
    ax.set_xticks(range(0, int(top) + 1, 25))
    ax.spines["bottom"].set_bounds(0, max(range(0, int(top) + 1, 25)))
    ax.xaxis.grid(True)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(f"Workload ideas with a stated data type (n = {sum(ideas.values())})")
    ax.legend(ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=6.6)
    save(fig, folder, "fig_ideas")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("extraction")
    p.add_argument("databases")
    p.add_argument("-o", "--output", default="figures")
    args = p.parse_args()
    folder = Path(args.output)
    folder.mkdir(parents=True, exist_ok=True)
    apply_style(setup_font())

    with open(args.extraction, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(args.databases, encoding="utf-8-sig", newline="") as f:
        dbs = {r["ID"].strip(): split(r["Databases"]) for r in csv.DictReader(f)}
    for r in rows:
        r["_type"] = r["B1_paper_type"].strip()
        r["_inc"] = r["B5_discard"].strip() == "NO"
        r["_year"] = r["A0_year"].strip()
    applied = [r for r in rows if r["_type"] in APPLIED]
    applied_inc = [r for r in applied if r["_inc"]]
    included = [r for r in rows if r["_inc"]]

    workloads = []
    for r in applied_inc:
        codes = split(r["D0_workload_code"])
        n = len(codes)
        dts = per_workload(split(r["D2_data_type"]), n)
        tks = per_workload(split(r["D4_task"]), n)
        dms = per_workload(split(r["D5_domain"]), n)
        for i in range(n):
            workloads.append({"year": r["_year"], "dtypes": dts[i], "tasks": tks[i],
                              "domains": dms[i]})
    print(f"{len(rows)} studies, {len(applied_inc)} included empirical or framework/hardware, "
          f"{len(workloads)} workloads\nWriting figures to {folder}/")

    fig_years(rows, folder)
    fig_overlap(rows, dbs, folder)
    fig_exclusion(applied, folder)
    dts = fig_datatype_task(workloads, folder)
    fig_datatype_year(workloads, dts, folder)
    fig_models(applied_inc, folder)
    fig_reporting(applied_inc, folder)
    fig_mlperf_use(included, folder)
    fig_ideas(included, workloads, folder)
    print("Done.")


if __name__ == "__main__":
    main()
