#!/usr/bin/env python3
"""
Evidence from the mapping for each item of the proposed extension of
MLPerf Tiny (discussion section).

Each candidate item is defined by a group of workload codes (D0), and
optionally by a task (D4), an architecture family (E1), a learning paradigm
(E2), and a dataset (F2). For each item, the script reports how many
workloads and studies the mapping contains, how many of these studies deploy
on tiny hardware (evidence level A), which families, paradigms, datasets, and
platforms they use, and which studies match the reference pair proposed for
the item (workload + model family, and dataset when one is proposed).

The script also reports the evidence for the measurement rule (preprocessing
measured together with inference for time-domain workloads) and for the
reference platforms.

Only included empirical and framework or hardware studies are analyzed.
Workload codes, data types, and tasks are recorded per workload; families,
paradigms, datasets, and hardware are recorded per study. A study with several
workloads therefore contributes all its families and datasets to every item
it belongs to; the per-study table (item_studies.csv) allows checking this.

Usage
-----
  python3 06_suite_evidence.py extraction.csv -o suite_evidence

Outputs (CSV, in the output folder)
-----------------------------------
  items.csv           one row per item, with the counts used in the text
  item_studies.csv    one row per item and study, for traceability
  preprocessing.csv   reporting of on-device preprocessing in studies with
                      time-domain workloads (audio or time series)
  platforms.csv       platforms and core classes used to choose the
                      reference platforms

Only the Python standard library is needed.
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

from canonical import cores_of, is_own, platforms_of, split_entries, study_datasets

EMPTY = {"", "-"}
APPLIED = {"EMPIRICAL", "FRAMEWORK_HW"}
ON_DEVICE = {"CONTINUAL_ON_DEVICE", "ONLINE_STREAMING", "FEDERATED", "META_LEARNING",
             "REINFORCEMENT"}

# Candidate items of the extended suite. Fields:
#   codes    workload codes (D0) that define the item
#   task     substring of the task (D4) required for a workload to count (optional)
#   family   architecture family (E1) of the reference model (optional)
#   paradigm learning paradigms (E2) of the item (optional)
#   datasets canonical datasets proposed for the item (optional)
ITEMS = [
    {"id": "E1", "name": "Activity, gestures, and falls from inertial data",
     "codes": {"HAR", "GEST_IMU", "FALL"}, "family": "CNN", "datasets": {"UCI-HAR"}},
    {"id": "E2a", "name": "Network intrusion detection, inference",
     "codes": {"IDS"}, "family": "TREES_ENSEMBLE", "datasets": {"TON_IoT"}},
    {"id": "E2b", "name": "Network intrusion detection, on-device training",
     "codes": {"IDS"}, "paradigm": ON_DEVICE, "datasets": {"TON_IoT"}},
    {"id": "E3", "name": "ECG classification",
     "codes": {"ECG"}, "family": "TRANSFORMER_ATTENTION", "datasets": {"MIT-BIH Arrhythmia"}},
    {"id": "E4", "name": "Anomaly detection from vibration",
     "codes": {"VIB"}, "datasets": {"CWRU Bearing", "IMS Bearing"}},
    {"id": "E5", "name": "Photovoltaic power forecasting",
     "codes": {"PVF"}, "task": "REGRESSION", "family": "RNN"},
    {"id": "E6", "name": "Object and face detection",
     "codes": {"OD"}, "family": "CNN", "datasets": {"WIDER FACE", "Pascal VOC"}},
]


def split(value):
    return [v.strip() for v in value.split(";") if v.strip() not in EMPTY]


def per_workload(values, n):
    if len(values) == n:
        return [[v] for v in values]
    return [values] * n


def fmt(counter, top=6):
    return "; ".join(f"{k} ({v})" for k, v in counter.most_common(top))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("extraction")
    p.add_argument("-o", "--output", default="suite_evidence")
    args = p.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    with open(args.extraction, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f)
                if r["B5_discard"].strip() == "NO" and r["B1_paper_type"].strip() in APPLIED]

    # workloads with their data types and tasks
    workloads = []
    for r in rows:
        codes = split(r["D0_workload_code"])
        n = len(codes)
        dts = per_workload(split(r["D2_data_type"]), n)
        tks = per_workload(split(r["D4_task"]), n)
        for i, c in enumerate(codes):
            workloads.append({"id": r["ID"], "code": c, "dtypes": dts[i], "tasks": tks[i]})
    by_id = {r["ID"]: r for r in rows}

    def deployed(r):
        hw = r["F3_tiny_hardware"].strip()
        return hw not in EMPTY and not hw.lower().startswith(("none", "nenhum"))

    item_rows, study_rows = [], []
    summary = []
    for it in ITEMS:
        wls = [w for w in workloads if w["code"] in it["codes"]
               and (not it.get("task") or any(it["task"] in t for t in w["tasks"]))]
        ids = sorted({w["id"] for w in wls}, key=lambda s: int(s.lstrip("S")))
        studies = [by_id[i] for i in ids]
        lvl_a = [r for r in studies if r["F5_tiny_evidence_level"].strip() == "A"]
        fams, pars, dsets, plats = Counter(), Counter(), Counter(), Counter()
        own = 0
        pair, pair_ds = [], []
        for r in studies:
            f = set(split(r["E1_architecture_family"]))
            pa = set(split(r["E2_paradigm"]))
            entries = split_entries(r["F2_datasets"])
            ds = study_datasets(entries)
            own += any(is_own(e) for e in entries)
            fams.update(f)
            pars.update(pa)
            dsets.update(ds)
            if deployed(r):
                plats.update(platforms_of(r["F3_tiny_hardware"]))
            fam_ok = not it.get("family") or it["family"] in f
            par_ok = not it.get("paradigm") or bool(pa & it["paradigm"])
            ds_ok = not it.get("datasets") or bool(ds & it["datasets"])
            if fam_ok and par_ok:
                pair.append(r["ID"])
                if ds_ok:
                    pair_ds.append(r["ID"])
            study_rows.append([it["id"], r["ID"], r["F5_tiny_evidence_level"].strip(),
                               "; ".join(sorted(f)), "; ".join(sorted(pa)),
                               "; ".join(sorted(ds)) or "-",
                               "; ".join(platforms_of(r["F3_tiny_hardware"])) or "-",
                               r["G1_numeric_format"].strip(),
                               r["G7_on_device_preproc"].strip(),
                               r["G7_included_in_measurement"].strip(),
                               "YES" if r["ID"] in pair else "NO",
                               "YES" if r["ID"] in pair_ds else "NO"])
        public = Counter({k: v for k, v in dsets.items()})
        item_rows.append([
            it["id"], it["name"], len(wls), len(studies), len(lvl_a),
            fmt(fams), fmt(pars), fmt(public), own, fmt(plats, 4),
            it.get("family", "-"), "; ".join(sorted(it.get("paradigm", []))) or "-",
            "; ".join(sorted(it.get("datasets", []))) or "-",
            len(pair), "; ".join(pair) or "-", len(pair_ds), "; ".join(pair_ds) or "-",
        ])
        summary.append(f"[{it['id']}] {it['name']}: {len(wls)} workloads in {len(studies)} studies "
                       f"({len(lvl_a)} deployed); reference pair in {len(pair)} studies "
                       f"({', '.join(pair) or '-'}); "
                       + (f"with a proposed dataset in {len(pair_ds)} "
                          f"({', '.join(pair_ds) or '-'})" if it.get("datasets")
                          else "no dataset proposed"))

    with open(out / "items.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Name", "Workloads", "Studies", "Studies deployed (level A)",
                    "Families (studies)", "Paradigms (studies)", "Datasets (studies)",
                    "Studies with own dataset", "Platforms (studies)",
                    "Reference family", "Reference paradigms", "Proposed datasets",
                    "Studies with the reference pair", "IDs",
                    "Studies with the pair and a proposed dataset", "IDs"])
        w.writerows(item_rows)
    with open(out / "item_studies.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Item", "ID", "Evidence level", "Families", "Paradigms", "Datasets",
                    "Platforms", "Numeric format", "On-device preprocessing",
                    "Preprocessing included in measurements", "Reference pair",
                    "Reference pair and proposed dataset"])
        w.writerows(study_rows)

    # ---------------- regression and families outside the suite ----------------
    reg = sum(sum(1 for t in w["tasks"] if "REGRESSION" in t) / len(w["tasks"])
              for w in workloads if w["tasks"])
    reg_studies = {w["id"] for w in workloads if any("REGRESSION" in t for t in w["tasks"])}
    fam_studies = Counter(f for r in rows for f in set(split(r["E1_architecture_family"])))
    summary.append(f"[Regression] {reg:g} workloads (fractional, as in the heatmap) "
                   f"in {len(reg_studies)} studies")
    summary.append(f"[Families] transformer/attention in {fam_studies['TRANSFORMER_ATTENTION']} "
                   f"studies, RNN in {fam_studies['RNN']}, trees in {fam_studies['TREES_ENSEMBLE']}")
    od_ram = [r["ID"] for r in rows if any(w["code"] == "OD" for w in workloads if w["id"] == r["ID"])
              and r["G3_peak_ram"].strip() not in EMPTY]
    summary.append(f"[E6] object-detection studies that report peak RAM: {len(od_ram)}")

    # ---------------- preprocessing rule ----------------
    td_ids = sorted({w["id"] for w in workloads
                     if any(d in ("AUDIO", "TIME_SERIES") for d in w["dtypes"])}, key=lambda s: int(s.lstrip("S")))
    td = [by_id[i] for i in td_ids]
    rep = [r for r in td if r["G7_on_device_preproc"].strip() not in EMPTY
           and r["G7_on_device_preproc"].strip() != "NONE"]
    none = [r for r in td if r["G7_on_device_preproc"].strip() == "NONE"]
    inc = Counter(r["G7_included_in_measurement"].strip() for r in rep)
    with open(out / "preprocessing.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ID", "On-device preprocessing", "Included in measurements", "Latency (G4)"])
        for r in td:
            w.writerow([r["ID"], r["G7_on_device_preproc"].strip(),
                        r["G7_included_in_measurement"].strip(), r["G4_latency"].strip()])
    summary.append(f"[Preprocessing] {len(td)} studies with time-domain workloads; "
                   f"{len(rep)} report on-device preprocessing, {len(none)} state that there is none, "
                   f"{len(td) - len(rep) - len(none)} do not report it; of the {len(rep)}, "
                   f"included in the measurements: YES {inc['YES']}, NO {inc['NO']}, "
                   f"not stated {inc['-'] + inc['']}")

    # ---------------- platforms ----------------
    dep = [r for r in rows if deployed(r)]
    plats = Counter(p for r in dep for p in platforms_of(r["F3_tiny_hardware"]))
    cores = Counter(c for r in dep for c in cores_of(r["F3_tiny_hardware"]))
    with open(out / "platforms.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Kind", "Name", "Studies", "Total"])
        w.writerows([["Platform", k, v, len(dep)] for k, v in plats.most_common()])
        w.writerows([["Core class", k, v, len(dep)] for k, v in cores.most_common()])
    summary.append(f"[Platforms] {len(dep)} studies with tiny hardware; " + fmt(plats, 6))
    summary.append("[Cores] " + fmt(cores, 10))

    for line in summary:
        print(line)
    print(f"\nTables written to {out}/")


if __name__ == "__main__":
    main()
