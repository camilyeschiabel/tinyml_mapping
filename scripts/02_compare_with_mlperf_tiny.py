#!/usr/bin/env python3
"""
Compare the workloads of the included studies with MLPerf Tiny v1.3.

Only included empirical and framework or hardware studies are analyzed
(B5_discard = NO and B1_paper_type in EMPIRICAL, FRAMEWORK_HW).

Dimensions
----------
1. Data type and task (per workload): the pair (D2, D4) of each workload is
   compared with the pairs of the five MLPerf Tiny workloads:
       AUDIO + MULTICLASS_CLASSIF  -> KWS
       IMAGE + BINARY_CLASSIF      -> VWW
       IMAGE + MULTICLASS_CLASSIF  -> IC
       AUDIO + ANOMALY             -> AD
       AUDIO + BINARY_CLASSIF      -> STRM
   A workload with several data types or tasks is represented if any of its
   pairs matches.
2. Dataset (per study, because datasets are recorded per study, not per
   workload): which MLPerf Tiny datasets the study uses, and whether it uses
   any dataset outside the suite. Dataset names are made canonical with the
   rules in canonical.py (variants and derived subsets count under the parent
   dataset; datasets used only for pre-training are not counted).
3. Architecture family (per study): CNN, MLP_DNN, and AUTOENCODER are the
   families used in the suite; every other family is outside it.
4. Learning paradigm (per study): OFFLINE_INFERENCE is the paradigm of the
   suite. TRANSFER_LEARNING and NAS_AUTOML happen during training, outside the
   device, and are reported separately; every other paradigm (training or
   adaptation on the device) is outside the suite.

The workload code (D0) is NOT used to decide representation: a code such as
AGRO_IMG is not one of the five MLPerf Tiny codes, but it is image
classification, the same pair as IC.

Usage
-----
  python coverage_mlperf.py extraction.csv -o results_folder/

Outputs (CSV, in the output folder)
-----------------------------------
  workloads.csv      one row per workload, with the data-type/task comparison
  studies.csv        one row per study, with dataset, architecture and paradigm
  summary.csv        counts and percentages for each dimension
  datatype_task.csv  data type x task table (for a bubble chart or heatmap)
"""

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

MLPERF_PAIRS = {
    ("AUDIO", "MULTICLASS_CLASSIF"): "KWS",
    ("IMAGE", "BINARY_CLASSIF"): "VWW",
    ("IMAGE", "MULTICLASS_CLASSIF"): "IC",
    ("AUDIO", "ANOMALY"): "AD",
    ("AUDIO", "BINARY_CLASSIF"): "STRM",
}

# Datasets of MLPerf Tiny v1.3 and the canonical dataset names are defined in
# canonical.py, shared with 03_describe_sample.py.
from canonical import MLPERF_DATASETS, is_own, is_pretraining_only, split_entries, study_datasets

SUITE_FAMILIES = {"CNN", "MLP_DNN", "AUTOENCODER"}
SUITE_PARADIGMS = {"OFFLINE_INFERENCE"}
OFF_DEVICE_PARADIGMS = {"TRANSFER_LEARNING", "NAS_AUTOML"}

EMPTY = {"", "-"}


def split(value):
    return [v.strip() for v in value.split(";") if v.strip() not in EMPTY]


def per_workload(values, n):
    """Align a ';' list with n workloads (one value may apply to all)."""
    if len(values) == n:
        return [[v] for v in values]
    if len(values) == 1:
        return [values] * n
    # Different counts: every value is considered for every workload.
    return [values] * n


def pct(part, total):
    return f"{100 * part / total:.1f}" if total else "0.0"


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", help="extraction sheet (CSV, UTF-8)")
    parser.add_argument("-o", "--output", default="coverage_results",
                        help="output folder")
    args = parser.parse_args()

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f)
                if r["B5_discard"].strip() == "NO"
                and r["B1_paper_type"].strip() in ("EMPIRICAL", "FRAMEWORK_HW")]

    workload_rows, study_rows = [], []
    pair_table = Counter()

    for r in rows:
        sid = r["ID"].strip()

        # ---- 1. data type and task, per workload ----
        codes = split(r["D0_workload_code"])
        n = len(codes)
        if n:
            dtypes = per_workload(split(r["D2_data_type"]), n)
            tasks = per_workload(split(r["D4_task"]), n)
            for i, code in enumerate(codes):
                pairs = [(d, t) for d in dtypes[i] for t in tasks[i]]
                matches = sorted({MLPERF_PAIRS[p] for p in pairs if p in MLPERF_PAIRS})
                for p in pairs:
                    pair_table[p] += 1 / len(pairs)
                workload_rows.append([
                    sid, i + 1, code, "; ".join(dtypes[i]), "; ".join(tasks[i]),
                    "YES" if matches else "NO", "; ".join(matches) or "-",
                    "YES" if code.startswith("NEW") else "NO",
                ])

        # ---- 2. datasets, per study ----
        datasets = [d for d in split_entries(r["F2_datasets"]) if not is_pretraining_only(d)]
        canon = study_datasets(datasets)
        in_suite = [name for name in MLPERF_DATASETS if name in canon]
        outside = [d for d in datasets
                   if is_own(d) or not study_datasets([d]) <= set(MLPERF_DATASETS)]

        # ---- 3. architecture families, per study ----
        fams = split(r["E1_architecture_family"])
        fams_out = [f for f in fams if f not in SUITE_FAMILIES]

        # ---- 4. learning paradigms, per study ----
        pars = split(r["E2_paradigm"])
        pars_off = [p for p in pars if p in OFF_DEVICE_PARADIGMS]
        pars_out = [p for p in pars if p not in SUITE_PARADIGMS | OFF_DEVICE_PARADIGMS]

        study_rows.append([
            sid, r["B1_paper_type"].strip(), n,
            "; ".join(in_suite) or "-", "YES" if outside else "NO",
            "; ".join(fams) or "-", "; ".join(fams_out) or "-",
            "; ".join(pars) or "-", "; ".join(pars_off) or "-", "; ".join(pars_out) or "-",
        ])

    # ---------------- write per-workload and per-study tables ----------------
    with open(out / "workloads.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Workload", "Code", "Data type", "Task",
                    "Pair in MLPerf Tiny", "Matching MLPerf workload", "New code"])
        w.writerows(workload_rows)

    with open(out / "studies.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Type", "Workloads", "MLPerf Tiny datasets used",
                    "Uses datasets outside the suite", "Architecture families",
                    "Families outside the suite", "Paradigms",
                    "Off-device paradigms", "Paradigms outside the suite"])
        w.writerows(study_rows)

    # ---------------- summary ----------------
    nw, ns = len(workload_rows), len(study_rows)
    summary = []

    def add(dimension, item, count, total, unit):
        summary.append([dimension, item, count, total, unit, pct(count, total)])

    rep = sum(1 for x in workload_rows if x[5] == "YES")
    add("Data type and task", "Pair in MLPerf Tiny", rep, nw, "workloads")
    add("Data type and task", "Pair outside MLPerf Tiny", nw - rep, nw, "workloads")
    for name, cnt in Counter(m for x in workload_rows if x[6] != "-"
                             for m in x[6].split("; ")).most_common():
        add("Data type and task", f"Matches {name}", cnt, nw, "workloads")

    # Coverage by study type: framework or hardware studies evaluate their
    # contributions on standard tasks, while empirical studies solve applications.
    type_of = {x[0]: x[1] for x in study_rows}
    type_label = {"EMPIRICAL": "empirical", "FRAMEWORK_HW": "framework or hardware"}
    for stype, label in type_label.items():
        wl = [x for x in workload_rows if type_of[x[0]] == stype]
        wl_in = [x for x in wl if x[5] == "YES"]
        add("Data type and task, by study type", f"Pair in MLPerf Tiny ({label} studies)",
            len(wl_in), len(wl), "workloads")
        for name, cnt in Counter(m for x in wl_in for m in x[6].split("; ")).most_common():
            add("Data type and task, by study type", f"Matches {name} ({label} studies)",
                cnt, len(wl), "workloads")
        st = {x[0] for x in study_rows if x[1] == stype and x[2] > 0}
        st_in = {x[0] for x in wl_in}
        add("Data type and task, by study type",
            f"Studies with at least one pair in MLPerf Tiny ({label})",
            len(st_in), len(st), "studies")

    new = sum(1 for x in workload_rows if x[7] == "YES")
    add("Workload catalog", "New code (outside the catalog)", new, nw, "workloads")

    uses_suite_ds = sum(1 for x in study_rows if x[3] != "-")
    only_suite_ds = sum(1 for x in study_rows if x[3] != "-" and x[4] == "NO")
    any_outside_ds = sum(1 for x in study_rows if x[4] == "YES")
    add("Dataset", "Uses at least one MLPerf Tiny dataset", uses_suite_ds, ns, "studies")
    add("Dataset", "Uses only MLPerf Tiny datasets", only_suite_ds, ns, "studies")
    add("Dataset", "Uses at least one dataset outside the suite", any_outside_ds, ns, "studies")
    for name, cnt in Counter(d for x in study_rows if x[3] != "-"
                             for d in x[3].split("; ")).most_common():
        add("Dataset", f"Uses {name}", cnt, ns, "studies")

    only_suite_fam = sum(1 for x in study_rows if x[5] != "-" and x[6] == "-")
    add("Architecture", "Only families used in the suite", only_suite_fam, ns, "studies")
    add("Architecture", "At least one family outside the suite", ns - only_suite_fam, ns, "studies")
    for fam, cnt in Counter(f for x in study_rows for f in x[5].split("; ") if x[5] != "-").most_common():
        add("Architecture", f"Uses {fam}", cnt, ns, "studies")

    only_offline = sum(1 for x in study_rows if x[9] == "-")
    add("Paradigm", "Only offline inference (or off-device techniques)", only_offline, ns, "studies")
    add("Paradigm", "At least one on-device paradigm outside the suite", ns - only_offline, ns, "studies")
    for par, cnt in Counter(p for x in study_rows for p in x[7].split("; ") if x[7] != "-").most_common():
        add("Paradigm", f"Uses {par}", cnt, ns, "studies")

    with open(out / "summary.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Dimension", "Item", "Count", "Total", "Unit", "Percent"])
        w.writerows(summary)

    # ---------------- data type x task table ----------------
    dts = sorted({d for d, _ in pair_table})
    tks = sorted({t for _, t in pair_table})
    with open(out / "datatype_task.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Data type"] + tks)
        for d in dts:
            w.writerow([d] + [f"{pair_table[(d, t)]:g}" if pair_table[(d, t)] else "0" for t in tks])

    # ---------------- console report ----------------
    print(f"Included empirical and framework or hardware studies: {ns}")
    print(f"Workloads: {nw}\n")
    for dim, item, cnt, tot, unit, p in summary:
        print(f"[{dim}] {item}: {cnt}/{tot} {unit} ({p}%)")
    print(f"\nTables written to {out}/")


if __name__ == "__main__":
    main()
