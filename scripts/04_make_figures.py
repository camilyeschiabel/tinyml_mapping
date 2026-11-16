#!/usr/bin/env python3
"""
Generate the figures of the results section.

Usage
-----
  python3 04_make_figures.py extraction.csv study_databases.csv -o figures

Requires matplotlib (pip install matplotlib).

Each figure is saved as PDF (vector, for LaTeX) and PNG (preview). The PDFs
embed TrueType fonts (pdf.fonttype 42), since ACM rejects Type 3 fonts.
All figures are readable and now use a colorblind-friendly palette (Okabe-Ito).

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
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

plt.rcParams.update({
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "font.family": "serif", "font.size": 8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7,
})
WIDTH = 3.4  # inches: one column of the ACM two-column format

# Paleta Okabe-Ito: padrão-ouro de acessibilidade (colorblind-safe e B&W safe)
COLORS = ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]
# Hachuras sutis mantidas para garantir acessibilidade (dupla codificação)
HATCHES = ["", "", "", "", "////"]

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
REASON_LABEL = {"D1": "D1 Only non-tiny hardware", "D2": "D2 MCU only collects data",
                "D3": "D3 No ML model", "D4": "D4 No workload idea",
                "D5": "D5 Out of scope", "D6": "D6 No deployment or target",
                "D7": "D7 Retracted or inaccessible"}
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


def save(fig, folder, name):
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(folder / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  {name}.pdf")


def hbar(ax, labels, values, total, colors=None, hatches=None):
    y = range(len(labels))
    bars = ax.barh(list(y), values, color=colors or COLORS[0], edgecolor="white", linewidth=0.8)
    if hatches:
        for b, h in zip(bars, hatches):
            b.set_hatch(h)
            b.set_edgecolor("black")
            b.set_linewidth(0.5)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    for i, v in enumerate(values):
        ax.text(v + max(values) * 0.01, i, f"{v} ({100 * v / total:.0f}%)", va="center", fontsize=6.5)
    ax.set_xlim(0, max(values) * 1.25)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("extraction")
    p.add_argument("databases")
    p.add_argument("-o", "--output", default="figures")
    args = p.parse_args()
    folder = Path(args.output)
    folder.mkdir(parents=True, exist_ok=True)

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

    # ---------------- RQ1: years by type ----------------
    types = ["EMPIRICAL", "FRAMEWORK_HW", "SURVEY", "THEORETICAL", "NOT_CLASSIFIED"]
    c = Counter((r["_year"], r["_type"] if r["_type"] in TYPE_LABEL else "NOT_CLASSIFIED")
                for r in rows)
    fig, ax = plt.subplots(figsize=(WIDTH, 2.4))
    bottom = [0] * len(YEARS)
    for t, color, h in zip(types, COLORS[:5], HATCHES):
        vals = [c[(y, t)] for y in YEARS]
        ax.bar(YEARS, vals, bottom=bottom, color=color, hatch=h, edgecolor="white",
               linewidth=0.8, label=TYPE_LABEL[t])
        bottom = [b + v for b, v in zip(bottom, vals)]
    for i, total in enumerate(bottom):
        ax.text(i, total + 0.8, str(total), ha="center", fontsize=6.5)
    ax.set_ylabel("Studies")
    ax.set_ylim(0, max(bottom) * 1.15)
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False)
    save(fig, folder, "fig_years")

    # ---------------- RQ1: database overlap (Venn) ----------------
    combo = Counter(frozenset(dbs.get(r["ID"].strip(), [])) for r in rows)
    G, S, I = "Google Scholar", "Scopus", "IEEE Xplore"
    regions = {
        (-0.75, 0.45): combo[frozenset({G})], (2.75, 0.45): combo[frozenset({S})],
        (1.0, -2.6): combo[frozenset({I})], (1.0, 0.65): combo[frozenset({G, S})],
        (0.1, -1.05): combo[frozenset({G, I})], (1.9, -1.05): combo[frozenset({S, I})],
        (1.0, -0.45): combo[frozenset({G, S, I})],
    }
    fig, ax = plt.subplots(figsize=(WIDTH, 3.0))
    for i, (x, y) in enumerate([(0, 0), (2, 0), (1, -1.7)]):
        ax.add_patch(Circle((x, y), 1.5, facecolor=COLORS[i], alpha=0.45, edgecolor="white", lw=1.2))
    for (x, y), v in regions.items():
        ax.text(x, y, str(v), ha="center", va="center", fontsize=8, fontweight='bold', color='0.1')
    ax.text(-0.6, 1.7, G, ha="center", fontsize=8, color=COLORS[0], fontweight='bold')
    ax.text(2.6, 1.7, S, ha="center", fontsize=8, color=COLORS[1], fontweight='bold')
    ax.text(1.0, -3.45, I, ha="center", fontsize=8, color=COLORS[2], fontweight='bold')
    ax.set_xlim(-1.8, 3.8)
    ax.set_ylim(-3.7, 2.0)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, folder, "fig_overlap")

    # ---------------- RQ2: exclusion reasons ----------------
    reasons = Counter(r["B6_discard_reason"].strip() for r in applied if not r["_inc"])
    order = [k for k, _ in reasons.most_common()]
    fig, ax = plt.subplots(figsize=(WIDTH, 0.35 * len(order) + 0.5))
    hbar(ax, [REASON_LABEL.get(k, k) for k in order], [reasons[k] for k in order],
         sum(reasons.values()), colors=COLORS[3])
    ax.set_xlabel(f"Excluded studies (n = {sum(reasons.values())})")
    save(fig, folder, "fig_exclusion")

    # ---------------- RQ3: data type x task heatmap ----------------
    cell = Counter()
    for w in workloads:
        pairs = [(d, t) for d in w["dtypes"] for t in w["tasks"]]
        for pr in pairs:
            cell[pr] += 1 / len(pairs)
    dts = [d for d, _ in Counter(d for (d, _), v in cell.items() for _ in [0]).most_common()]
    dts = sorted({d for d, _ in cell}, key=lambda d: -sum(v for (dd, _), v in cell.items() if dd == d))
    tks = sorted({t for _, t in cell}, key=lambda t: -sum(v for (_, tt), v in cell.items() if tt == t))
    data = [[cell[(d, t)] for t in tks] for d in dts]
    fig, ax = plt.subplots(figsize=(WIDTH * 1.35, 0.32 * len(dts) + 1.1))
    vmax = max(max(row) for row in data)
    
    # Usando paleta viridis (perceptualmente uniforme, acessível)
    ax.imshow(data, cmap="viridis", vmin=0, vmax=vmax * 1.3, aspect="auto")
    for i, d in enumerate(dts):
        for j, t in enumerate(tks):
            v = data[i][j]
            if v:
                txt = f"{v:.0f}" if abs(v - round(v)) < 1e-9 else f"{v:.1f}"
                # Ajuste de cor do texto baseado no colormap (viridis) para contraste
                ax.text(j, i, txt, ha="center", va="center", fontsize=6.5,
                        color="black" if v > vmax * 0.7 else "white")
            if (d, t) in MLPERF_PAIRS:
                # Cor de destaque para as marcações
                ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor=COLORS[5],
                                       linewidth=1.8, linestyle="-"))
                ax.text(j + 0.45, i - 0.42, MLPERF_PAIRS[(d, t)], ha="right", va="top", fontsize=5, color=COLORS[5], fontweight='bold')
    ax.set_xticks(range(len(tks)))
    ax.set_xticklabels([TASK_LABEL.get(t, t) for t in tks])
    ax.set_yticks(range(len(dts)))
    ax.set_yticklabels([DT_LABEL.get(d, d) for d in dts])
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(f"Workloads (n = {len(workloads)}); outlined cells are MLPerf Tiny pairs", loc="left")
    save(fig, folder, "fig_datatype_task")

    # ---------------- RQ3: data type by year ----------------
    dy = Counter((d, w["year"]) for w in workloads for d in w["dtypes"])
    main_dts = [d for d in dts if sum(dy[(d, y)] for y in YEARS) >= 10]
    styles = ["-", "--", ":", "-.", (0, (5, 1)), (0, (1, 1))]
    markers = ["o", "s", "^", "D", "v", "x"]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.3))
    for i, (d, ls, mk) in enumerate(zip(main_dts, styles, markers)):
        ax.plot(YEARS, [dy[(d, y)] for y in YEARS], linestyle=ls, marker=mk, color=COLORS[i % len(COLORS)],
                markersize=4.5, linewidth=1.5, label=DT_LABEL.get(d, d))
    ax.set_ylabel("Workloads")
    ax.legend(ncol=2, frameon=False, loc="upper left")
    ax.set_ylim(0, max(dy.values()) * 1.35)
    save(fig, folder, "fig_datatype_year")

    # ---------------- RQ4: architectures and paradigms ----------------
    fams = Counter(f for r in applied_inc for f in split(r["E1_architecture_family"]))
    pars = Counter(x for r in applied_inc for x in split(r["E2_paradigm"]))
    n = len(applied_inc)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(WIDTH * 2, 2.9),
                                 gridspec_kw={"width_ratios": [1.15, 1]})
    fo = [k for k, _ in fams.most_common()]
    
    color_in = COLORS[0]
    color_off = COLORS[1]
    color_out = "white"
    
    hbar(a1, [FAM_LABEL.get(k, k) for k in fo], [fams[k] for k in fo], n,
         colors=[color_in if k in SUITE_FAMILIES else color_out for k in fo],
         hatches=["" if k in SUITE_FAMILIES else "////" for k in fo])
    a1.set_xlabel(f"Studies (n = {n})")
    a1.set_title("Architecture families", loc="left")
    
    po = [k for k, _ in pars.most_common()]
    hbar(a2, [PAR_LABEL.get(k, k) for k in po], [pars[k] for k in po], n,
         colors=[color_in if k in SUITE_PARADIGMS else (color_off if k in OFF_DEVICE else color_out)
                 for k in po],
         hatches=["" if k in SUITE_PARADIGMS | OFF_DEVICE else "////" for k in po])
    a2.set_xlabel(f"Studies (n = {n})")
    a2.set_title("Learning paradigms", loc="left")
    
    handles = [Rectangle((0, 0), 1, 1, facecolor=color_in, edgecolor="white", lw=0.5),
               Rectangle((0, 0), 1, 1, facecolor=color_off, edgecolor="white", lw=0.5),
               Rectangle((0, 0), 1, 1, facecolor=color_out, edgecolor="black", lw=0.5, hatch="////")]
    fig.legend(handles, ["In MLPerf Tiny", "Off-device technique", "Outside MLPerf Tiny"],
               ncol=3, loc="lower center", frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.subplots_adjust(bottom=0.2)
    save(fig, folder, "fig_models")

    # ---------------- RQ5: reporting completeness ----------------
    def reported(r, field):
        v = r[field].strip()
        if field == "F3_tiny_hardware":
            return v not in EMPTY and not v.lower().startswith(("none", "nenhum"))
        return v not in EMPTY
    fields = [("Tiny hardware", "F3_tiny_hardware"), ("Latency", "G4_latency"),
              ("Model size", "G2_model_size"), ("Runtime", "G6_runtime"),
              ("Numeric format", "G1_numeric_format"), ("Peak RAM", "G3_peak_ram"),
              ("On-device preprocessing", "G7_on_device_preproc"), ("Energy", "G5_energy")]
    vals = sorted([(name, sum(reported(r, f) for r in applied_inc)) for name, f in fields],
                  key=lambda x: -x[1])
    fig, ax = plt.subplots(figsize=(WIDTH, 2.4))
    hbar(ax, [v[0] for v in vals], [v[1] for v in vals], n, colors=COLORS[2])
    ax.set_xlabel(f"Studies that report the resource (n = {n})")
    save(fig, folder, "fig_reporting")

    # ---------------- RQ6: use of MLPerf Tiny ----------------
    tps = ["EMPIRICAL", "FRAMEWORK_HW", "SURVEY", "THEORETICAL"]
    metrics = [("Mention", "C1_mentions_mlperf_tiny"), ("Use a workload", "C2_uses_mlperf_workload"),
               ("Report limitations", "C3_mentions_limitation")]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.3))
    width = 0.26
    for k, ((label, field), color) in enumerate(zip(metrics, [COLORS[0], COLORS[1], "white"])):
        vals = [sum(r[field].strip() == "YES" for r in included if r["_type"] == t) for t in tps]
        xs = [i + (k - 1) * width for i in range(len(tps))]
        ax.bar(xs, vals, width, color=color, edgecolor="black", linewidth=0.5, label=label,
               hatch="////" if color == "white" else "")
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.3, str(v), ha="center", fontsize=6)
    ax.set_xticks(range(len(tps)))
    ax.set_xticklabels([f"{TYPE_LABEL[t]}\n(n = {sum(r['_type'] == t for r in included)})"
                        for t in tps])
    ax.set_ylabel("Included studies")
    ax.legend(frameon=False)
    save(fig, folder, "fig_mlperf_use")

    # ---------------- RQ7: workload ideas ----------------
    impl = {(d, dm) for w in workloads for d in w["dtypes"] for dm in w["domains"]}
    ideas = Counter()
    unspecified = 0
    for r in included:
        if r["_type"] in APPLIED:
            continue
        for item in split(r["H2_workload_ideas"]):
            parts = [x.strip() for x in item.split("|")]
            if len(parts) >= 3:
                if parts[1] == "UNSPECIFIED":
                    unspecified += 1
                    continue
                ideas[(parts[1], (parts[1], parts[2]) in impl)] += 1
    order = sorted({d for d, _ in ideas}, key=lambda d: -(ideas[(d, True)] + ideas[(d, False)]))
    fig, ax = plt.subplots(figsize=(WIDTH, 0.3 * len(order) + 0.8))
    yes = [ideas[(d, True)] for d in order]
    no = [ideas[(d, False)] for d in order]
    y = range(len(order))
    
    ax.barh(list(y), yes, color=COLORS[0], edgecolor="white", lw=0.5,
            label="Data type and domain among implemented workloads")
    ax.barh(list(y), no, left=yes, color="white", hatch="////", edgecolor="black", lw=0.5,
            label="Not among implemented workloads")
    ax.set_yticks(list(y))
    ax.set_yticklabels([DT_LABEL.get(d, d) for d in order])
    ax.invert_yaxis()
    ax.set_xlabel(f"Workload ideas with a stated data type (n = {sum(ideas.values())}; "
                  f"{unspecified} unspecified not shown)")
    ax.legend(frameon=False, loc="lower right")
    save(fig, folder, "fig_ideas")

    print("Done.")


if __name__ == "__main__":
    main()