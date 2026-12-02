#!/usr/bin/env python3
"""
Descriptive counts for the results section (RQ1 to RQ7).

Inputs
------
  extraction.csv      the data extraction sheet (one row per study)
  study_databases.csv the source database(s) of each study (columns ID,
                      Databases; several databases separated by "; ")

Usage
-----
  python3 03_describe_sample.py extraction.csv study_databases.csv -o sample_description

Every output file states its unit (studies, workloads, or ideas) in its name or
first column. Dataset names and core classes follow the rules in canonical.py;
rq5_cores_by_study.csv lists the core classes inferred for each study, for a
manual check.

Only the Python standard library is needed.
"""

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from canonical import cores_of, is_own, platforms_of, split_entries, study_datasets

EMPTY = {"", "-"}
YEARS = ["2021", "2022", "2023", "2024", "2025", "2026"]
TYPES = ["EMPIRICAL", "FRAMEWORK_HW", "SURVEY", "THEORETICAL"]
APPLIED = {"EMPIRICAL", "FRAMEWORK_HW"}
DATABASES = ["Google Scholar", "Scopus", "IEEE Xplore"]

MLPERF_PAIRS = {
    ("AUDIO", "MULTICLASS_CLASSIF"), ("IMAGE", "BINARY_CLASSIF"),
    ("IMAGE", "MULTICLASS_CLASSIF"), ("AUDIO", "ANOMALY"), ("AUDIO", "BINARY_CLASSIF"),
}
MLPERF_MODELS = {"DS-CNN", "MobileNetV1", "ResNet-8", "Autoencoder"}
NEURAL = {"CNN", "MLP_DNN", "AUTOENCODER", "RNN", "TCN", "TRANSFORMER_ATTENTION",
          "GNN", "KAN", "BNN_TSETLIN", "SNN"}

PUBLISHERS = {
    "10.1109": "IEEE", "10.1016": "Elsevier", "10.3390": "MDPI", "10.1145": "ACM",
    "10.1007": "Springer", "10.1038": "Springer Nature", "10.1002": "Wiley",
    "10.1155": "Hindawi (Wiley)", "10.1049": "IET", "10.1162": "MIT Press",
    "10.1126": "AAAS", "10.32604": "Tech Science Press",
}

# Core classes are inferred from the hardware field (F3) by canonical.cores_of(),
# from core names, part numbers, or boards. Check rq5_cores_by_study.csv manually.
VENDORS = {
    "STM32 (STMicroelectronics)": r"stm32|nucleo|discovery",
    "nRF52/nRF53 (Nordic)": r"nrf5",
    "Arduino boards": r"arduino",
    "ESP32/ESP8266 (Espressif)": r"esp ?32|esp ?8266",
    "Raspberry Pi RP2040/RP2350": r"rp2040|rp2350|pico",
    "Ambiq Apollo": r"apollo",
    "Microchip SAMD/PIC/AVR": r"samd|atsam|pic\d|pic |atmega|avr",
    "Analog Devices MAX78000/2": r"max7800",
    "GreenWaves GAP8/GAP9": r"gap ?[89]",
    "Sony Spresense": r"spresense",
    "FPGA": r"fpga",
}


def split(value):
    return [v.strip() for v in value.split(";") if v.strip() not in EMPTY]


def per_workload(values, n):
    if len(values) == n:
        return [[v] for v in values]
    return [values] * n


def pct(part, total):
    return round(100 * part / total, 1) if total else 0.0


class Writer:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.files = []

    def table(self, name, header, rows):
        with open(self.folder / name, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        self.files.append(name)

    def counter(self, name, label, counter, total, unit):
        rows = [[k, v, total, pct(v, total)] for k, v in counter.most_common()]
        self.table(name, [label, f"Count ({unit})", "Total", "Percent"], rows)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("extraction")
    p.add_argument("databases")
    p.add_argument("-o", "--output", default="sample_description")
    args = p.parse_args()

    with open(args.extraction, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(args.databases, encoding="utf-8-sig", newline="") as f:
        db_of = {r["ID"].strip(): split(r["Databases"]) for r in csv.DictReader(f)}

    for r in rows:
        r["_type"] = r["B1_paper_type"].strip()
        r["_inc"] = r["B5_discard"].strip() == "NO"
        r["_year"] = r["A0_year"].strip()
        r["_dbs"] = db_of.get(r["ID"].strip(), [])
    missing_db = [r["ID"] for r in rows if not r["_dbs"]]

    out = Writer(args.output)
    report = []
    applied_inc = [r for r in rows if r["_inc"] and r["_type"] in APPLIED]
    n_ai = len(applied_inc)

    # ============================ RQ1 ============================
    year_type = Counter((r["_year"], r["_type"] if r["_type"] in TYPES else "NOT_CLASSIFIED")
                        for r in rows)
    cols = TYPES + ["NOT_CLASSIFIED"]
    out.table("rq1_year_by_type_studies.csv", ["Year"] + cols + ["Total"],
              [[y] + [year_type[(y, t)] for t in cols] + [sum(year_type[(y, t)] for t in cols)]
               for y in YEARS])
    out.table("rq1_year_by_inclusion_studies.csv", ["Year", "Included", "Excluded", "Total"],
              [[y, sum(1 for r in rows if r["_year"] == y and r["_inc"]),
                sum(1 for r in rows if r["_year"] == y and not r["_inc"]),
                sum(1 for r in rows if r["_year"] == y)] for y in YEARS])

    def publisher(doi):
        doi = doi.strip()
        if doi in EMPTY:
            return "No DOI"
        return PUBLISHERS.get(doi.split("/")[0], "Other")

    for r in rows:
        r["_pub"] = publisher(r["A4_doi"])
    out.counter("rq1_publishers_studies.csv", "Publisher",
                Counter(r["_pub"] for r in rows), len(rows), "studies")

    def venue(v):
        v = re.split(r",\s*(vol\.|no\.|pp\.|art\.)", v)[0]
        return re.sub(r"\s*\(early access\)", "", v).strip()
    out.counter("rq1_venues_studies.csv", "Venue",
                Counter(venue(r["A3_venue"]) for r in rows), len(rows), "studies")

    db_rows = []
    for db in DATABASES:
        sub = [r for r in rows if db in r["_dbs"]]
        inc = sum(1 for r in sub if r["_inc"])
        types = Counter(r["_type"] for r in sub)
        pubs = Counter(r["_pub"] for r in sub).most_common(3)
        db_rows.append([db, len(sub), inc, pct(inc, len(sub))]
                       + [types[t] for t in TYPES]
                       + ["; ".join(f"{k} ({v})" for k, v in pubs)])
    out.table("rq1_by_database_studies.csv",
              ["Database", "Sampled", "Included", "Included (%)"] + TYPES + ["Top publishers"],
              db_rows)
    out.counter("rq1_database_overlap_studies.csv", "Combination of databases",
                Counter(" + ".join(r["_dbs"]) for r in rows if r["_dbs"]), len(rows), "studies")

    # ============================ RQ2 ============================
    applied = [r for r in rows if r["_type"] in APPLIED]
    n_ap = len(applied)
    out.counter("rq2_decision_studies.csv", "Decision",
                Counter("Included" if r["_inc"] else "Excluded" for r in applied), n_ap, "studies")
    out.counter("rq2_evidence_level_studies.csv", "Evidence level (included)",
                Counter(r["F5_tiny_evidence_level"].strip() for r in applied if r["_inc"]),
                n_ai, "studies")
    excl = [r for r in applied if not r["_inc"]]
    out.counter("rq2_exclusion_reasons_studies.csv", "Exclusion reason",
                Counter(r["B6_discard_reason"].strip() for r in excl), len(excl), "studies")
    out.table("rq2_exclusion_reasons_by_type_studies.csv",
              ["Reason", "EMPIRICAL", "FRAMEWORK_HW"],
              [[reason] + [sum(1 for r in excl if r["B6_discard_reason"].strip() == reason
                               and r["_type"] == t) for t in ("EMPIRICAL", "FRAMEWORK_HW")]
               for reason in sorted({r["B6_discard_reason"].strip() for r in excl})])

    # ============================ RQ3 ============================
    workloads = []
    for r in applied_inc:
        codes = split(r["D0_workload_code"])
        n = len(codes)
        dts = per_workload(split(r["D2_data_type"]), n)
        tks = per_workload(split(r["D4_task"]), n)
        dms = per_workload(split(r["D5_domain"]), n)
        for i, c in enumerate(codes):
            workloads.append({"id": r["ID"], "year": r["_year"], "code": c,
                              "dtypes": dts[i] if n else [], "tasks": tks[i] if n else [],
                              "domains": dms[i] if n else []})
    nw = len(workloads)
    out.counter("rq3_workload_codes_workloads.csv", "Workload code",
                Counter("NEW (outside the catalog)" if w["code"].startswith("NEW") else w["code"]
                        for w in workloads), nw, "workloads")
    out.counter("rq3_workload_codes_studies.csv", "Workload code",
                Counter(c for r in applied_inc for c in {"NEW (outside the catalog)" if x.startswith("NEW")
                                                          else x for x in split(r["D0_workload_code"])}),
                n_ai, "studies")
    out.counter("rq3_domains_workloads.csv", "Domain",
                Counter(d for w in workloads for d in w["domains"]), nw, "workloads")
    out.counter("rq3_data_types_workloads.csv", "Data type",
                Counter(d for w in workloads for d in w["dtypes"]), nw, "workloads")

    dt_year = Counter((d, w["year"]) for w in workloads for d in w["dtypes"])
    all_dt = sorted({d for d, _ in dt_year})
    out.table("rq3_data_type_by_year_workloads.csv", ["Data type"] + YEARS + ["Total"],
              [[d] + [dt_year[(d, y)] for y in YEARS] + [sum(dt_year[(d, y)] for y in YEARS)]
               for d in all_dt])

    ds_counter = Counter()
    own = 0
    for r in applied_inc:
        names = split_entries(r["F2_datasets"])
        own += any(is_own(n) for n in names)
        ds_counter.update(study_datasets(names))
    out.table("rq3_datasets_studies.csv", ["Dataset", "Count (studies)", "Total", "Percent"],
              [[k, v, n_ai, pct(v, n_ai)] for k, v in ds_counter.most_common()])
    report.append(f"[RQ3] Studies that create their own dataset: {own}/{n_ai} ({pct(own, n_ai)}%)")

    # ============================ RQ4 ============================
    models = Counter()
    for r in applied_inc:
        names = set()  # each study counts once per model, even if listed twice
        for m in split(r["F1_models"]):
            fam, _, name = m.partition(":")
            name = name.strip() or fam.strip()
            if name.lower() in ("custom", "customizada", "customized"):
                name = f"custom {fam.strip()}"
            names.add(name)
        models.update(names)
    out.table("rq4_models_studies.csv",
              ["Model", "Count (studies)", "Total", "Percent", "MLPerf Tiny reference model"],
              [[m, v, n_ai, pct(v, n_ai), "YES" if m in MLPERF_MODELS else "NO"]
               for m, v in models.most_common()])
    ref = sum(1 for r in applied_inc
              if any(m.split(":", 1)[-1].strip() in MLPERF_MODELS for m in split(r["F1_models"])))
    report.append(f"[RQ4] Studies using at least one MLPerf Tiny reference model: "
                  f"{ref}/{n_ai} ({pct(ref, n_ai)}%)")

    # ============================ RQ5 ============================
    def reported(r, field):
        v = r[field].strip()
        if field == "F3_tiny_hardware":
            return v not in EMPTY and not v.lower().startswith(("none", "nenhum"))
        return v not in EMPTY
    fields = [("Tiny hardware", "F3_tiny_hardware"), ("Latency", "G4_latency"),
              ("Model size", "G2_model_size"), ("Runtime", "G6_runtime"),
              ("Numeric format", "G1_numeric_format"), ("Peak RAM", "G3_peak_ram"),
              ("Energy", "G5_energy"), ("On-device preprocessing", "G7_on_device_preproc")]
    out.table("rq5_reporting_completeness_studies.csv",
              ["Resource", "Studies reporting", "Total", "Percent"],
              sorted([[name, sum(reported(r, f) for r in applied_inc), n_ai,
                       pct(sum(reported(r, f) for r in applied_inc), n_ai)]
                      for name, f in fields], key=lambda x: -x[1]))
    deployed = [r for r in applied_inc if reported(r, "F3_tiny_hardware")]
    cores = Counter()
    by_study = []
    for r in deployed:
        found = cores_of(r["F3_tiny_hardware"])
        cores.update(found)
        by_study.append([r["ID"], r["F3_tiny_hardware"], "; ".join(found) or "NOT CLASSIFIED"])
    out.counter("rq5_cores_studies.csv", "Core class", cores, len(deployed), "studies")
    platforms = Counter(p for r in deployed for p in platforms_of(r["F3_tiny_hardware"]))
    out.counter("rq5_platforms_studies.csv", "Platform", platforms, len(deployed), "studies")
    out.table("rq5_cores_by_study.csv", ["ID", "Tiny hardware (F3)", "Core classes inferred"], by_study)
    unclassified = [x[0] for x in by_study if x[2] == "NOT CLASSIFIED"]
    if unclassified:
        report.append(f"[RQ5] Hardware with no core class inferred: IDs {', '.join(unclassified)}")
    vendors = Counter()
    for r in deployed:
        text = r["F3_tiny_hardware"].lower()
        for label, rx in VENDORS.items():
            if re.search(rx, text):
                vendors[label] += 1
    out.counter("rq5_vendors_studies.csv", "Vendor (pattern-based)", vendors, len(deployed), "studies")
    out.counter("rq5_numeric_format_studies.csv", "Numeric format",
                Counter(v for r in applied_inc for v in split(r["G1_numeric_format"])), n_ai, "studies")
    out.counter("rq5_runtime_studies.csv", "Runtime",
                Counter(v for r in applied_inc for v in split(r["G6_runtime"])), n_ai, "studies")
    out.counter("rq5_preprocessing_studies.csv", "On-device preprocessing",
                Counter(v for r in applied_inc for v in split(r["G7_on_device_preproc"])), n_ai, "studies")
    out.counter("rq5_non_tiny_also_studies.csv", "Inference also on non-tiny hardware",
                Counter(r["F4_also_non_tiny_hardware"].strip() for r in applied_inc), n_ai, "studies")
    rt_kind = defaultdict(Counter)
    for r in applied_inc:
        fams = set(split(r["E1_architecture_family"]))
        kind = "Neural only" if fams and fams <= NEURAL else ("Non-neural only" if fams and not fams & NEURAL else "Both")
        for rt in split(r["G6_runtime"]) or ["NOT REPORTED"]:
            rt_kind[rt][kind] += 1
    kinds = ["Neural only", "Non-neural only", "Both"]
    out.table("rq5_runtime_by_model_kind_studies.csv", ["Runtime"] + kinds,
              [[rt] + [rt_kind[rt][k] for k in kinds] for rt in sorted(rt_kind)])

    # ============================ RQ6 ============================
    included = [r for r in rows if r["_inc"]]
    rq6 = []
    for t in TYPES:
        sub = [r for r in included if r["_type"] == t]
        rq6.append([t, len(sub),
                    sum(r["C1_mentions_mlperf_tiny"].strip() == "YES" for r in sub),
                    sum(r["C2_uses_mlperf_workload"].strip() == "YES" for r in sub),
                    sum(r["C3_mentions_limitation"].strip() == "YES" for r in sub)])
    rq6.append(["ALL", len(included)] + [sum(x[i] for x in rq6) for i in (2, 3, 4)])
    out.table("rq6_mlperf_by_type_studies.csv",
              ["Study type", "Included", "Mention", "Use a workload", "Report limitations"], rq6)
    out.counter("rq6_workloads_used_studies.csv", "MLPerf Tiny workload used",
                Counter(w for r in included for w in split(r["C2_which"])), len(included), "studies")
    out.counter("rq6_limitation_categories_studies.csv", "Limitation category",
                Counter(c for r in included for c in split(r["C3_category"])), len(included), "studies")
    with_pair = {w["id"] for w in workloads
                 if any((d, t) in MLPERF_PAIRS for d in w["dtypes"] for t in w["tasks"])}
    uses = {r["ID"] for r in applied_inc if r["C2_uses_mlperf_workload"].strip() == "YES"}
    report.append(f"[RQ6] Studies with a workload whose data type and task match the suite: "
                  f"{len(with_pair)}; of these, {len(with_pair & uses)} use an MLPerf Tiny workload")

    # ============================ RQ7 ============================
    idea_rows, idea_pairs = [], Counter()
    impl_pairs = {(d, dm) for w in workloads for d in w["dtypes"] for dm in w["domains"]}
    impl_dtypes = {d for w in workloads for d in w["dtypes"]}
    for r in included:
        if r["_type"] in APPLIED:
            continue
        for item in split(r["H2_workload_ideas"]):
            parts = [x.strip() for x in item.split("|")]
            if len(parts) < 3:
                continue
            app, dtype, domain = parts[0], parts[1], parts[2]
            idea_pairs[(dtype, domain)] += 1
            if dtype == "UNSPECIFIED":
                # the study does not state the data type: not compared with RQ3
                idea_rows.append([r["ID"], app, dtype, domain, "NOT COMPARED", "NOT COMPARED"])
                continue
            idea_rows.append([r["ID"], app, dtype, domain,
                              "YES" if (dtype, domain) in impl_pairs else "NO",
                              "YES" if dtype in impl_dtypes else "NO"])
    ni = len(idea_rows)
    out.table("rq7_ideas.csv", ["ID", "Application", "Data type", "Domain",
                                "Data type and domain among implemented workloads",
                                "Data type among implemented workloads"], idea_rows)
    out.table("rq7_ideas_by_datatype_domain.csv",
              ["Data type", "Domain", "Ideas", "Among implemented workloads (RQ3)"],
              [[d, dm, v, "NOT COMPARED" if d == "UNSPECIFIED" else ("YES" if (d, dm) in impl_pairs else "NO")]
               for (d, dm), v in idea_pairs.most_common()])
    absent = sum(1 for x in idea_rows if x[4] == "NO")
    unspec = sum(1 for x in idea_rows if x[4] == "NOT COMPARED")
    compared = ni - unspec
    report.append(f"[RQ7] Ideas: {ni} from {len({x[0] for x in idea_rows})} studies; "
                  f"{unspec} with unspecified data type (not compared); of the {compared} compared, "
                  f"{absent} ({pct(absent, compared)}%) have a data type and domain pair that does not "
                  f"appear among the implemented workloads")

    # ============================ report ============================
    print(f"Studies: {len(rows)} sampled, {len(included)} included, "
          f"{n_ai} included empirical or framework/hardware; workloads: {nw}")
    if missing_db:
        print(f"WARNING: no database found for IDs {', '.join(missing_db)}")
    for line in report:
        print(line)
    print(f"\n{len(out.files)} tables written to {out.folder}/")


if __name__ == "__main__":
    main()
