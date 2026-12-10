#!/usr/bin/env python3
"""
Measure how much the manual review changed the records extracted by the
language model.

Compares the original records of the model (in Portuguese, final round) with
the final reviewed records (in English) in the 23 closed fields of the
protocol, for the studies that the model extracted (the D7 studies, which were
not extracted, are left out).

A cell is counted when it is filled in at least one of the two versions.
Multiple values are compared as sets. Portuguese codes are translated to the
English codes of the final sheet (see protocol/extraction_protocol_en.md).
Workload codes created by the model (NEW:...) are compared only as "NEW",
because their free-text names were translated during the review.

Usage
-----
  python 05_compare_model_vs_final.py data/model_output/round2_claude/claude_output.csv \\
      data/extraction.csv -o results/model_vs_final

Outputs
-------
  changed_cells.csv   one row per changed cell (ID, field, model value, final value)
  summary.csv         cells compared, cells changed, changes per field,
                      eligibility agreement and Cohen's kappa

Only the Python standard library is needed.
"""

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

FIELDS = [
    ("B1_tipo_paper", "B1_paper_type"), ("B2_desenvolve_modelo", "B2_develops_model"),
    ("B3_modelo_tiny", "B3_tiny_model"), ("B4_survey_ideia_workload", "B4_survey_workload_ideas"),
    ("B5_descartar", "B5_discard"), ("B6_motivo_descarte", "B6_discard_reason"),
    ("C1_menciona_mlperf_tiny", "C1_mentions_mlperf_tiny"), ("C2_usa_workload_mlperf", "C2_uses_mlperf_workload"),
    ("C2_quais", "C2_which"), ("C3_menciona_limitacao", "C3_mentions_limitation"),
    ("C3_categoria", "C3_category"), ("D0_workload_codigo", "D0_workload_code"),
    ("D2_tipo_dado", "D2_data_type"), ("D4_tarefa", "D4_task"), ("D5_dominio", "D5_domain"),
    ("E1_familia_arquitetura", "E1_architecture_family"), ("E2_paradigma", "E2_paradigm"),
    ("F4_hardware_nao_tiny_tambem", "F4_also_non_tiny_hardware"),
    ("F5_nivel_evidencia_tiny", "F5_tiny_evidence_level"), ("G1_formato_numerico", "G1_numeric_format"),
    ("G6_runtime", "G6_runtime"), ("G7_preproc_no_dispositivo", "G7_on_device_preproc"),
    ("G7_incluido_na_medida", "G7_included_in_measurement"),
]

PT_TO_EN = {
    "SIM": "YES", "NAO": "NO", "NÃO": "NO", "EMPIRICO": "EMPIRICAL", "TEORICO": "THEORETICAL",
    "ESCOPO_TAREFAS": "TASK_SCOPE", "MEDICAO_ENERGIA_LATENCIA": "ENERGY_LATENCY_MEASUREMENT",
    "MATURIDADE_EVOLUCAO": "MATURITY_EVOLUTION", "OUTRA": "OTHER", "OUTRO": "OTHER",
    "IMAGEM": "IMAGE", "SERIE_TEMPORAL": "TIME_SERIES", "NUVEM_PONTOS_3D": "POINT_CLOUD_3D",
    "SINAL_RF_RADAR": "RF_RADAR_SIGNAL", "TEXTO": "TEXT", "CLASSIF_BINARIA": "BINARY_CLASSIF",
    "CLASSIF_MULTICLASSE": "MULTICLASS_CLASSIF", "REGRESSAO_PREVISAO": "REGRESSION_FORECAST",
    "ANOMALIA": "ANOMALY", "DETECCAO_OBJETOS": "OBJECT_DETECTION", "SEGMENTACAO": "SEGMENTATION",
    "CONTROLE_PLANEJAMENTO": "CONTROL_PLANNING", "COMPRESSAO_DADOS": "DATA_COMPRESSION",
    "SAUDE": "HEALTH", "HUMANO_WEARABLE": "HUMAN_WEARABLE", "INDUSTRIA": "INDUSTRY",
    "AGRO_AMBIENTE": "AGRI_ENVIRONMENT", "ENERGIA": "ENERGY", "TRANSPORTE": "TRANSPORT",
    "SEGURANCA": "SECURITY", "COMUNICACAO": "COMMUNICATION", "GENERICO": "GENERIC",
    "TRANSFORMER_ATENCAO": "TRANSFORMER_ATTENTION", "ARVORES_ENSEMBLE": "TREES_ENSEMBLE",
    "CLASSICO_NAO_ARVORE": "CLASSIC_NON_TREE", "INFERENCIA_OFFLINE": "OFFLINE_INFERENCE",
    "FEDERADO": "FEDERATED", "CONTINUO_ON_DEVICE": "CONTINUAL_ON_DEVICE", "REFORCO": "REINFORCEMENT",
    "BINARIO": "BINARY", "MISTO": "MIXED", "C_CUSTOMIZADO": "CUSTOM_C", "FILTRAGEM": "FILTERING",
    "EXTRACAO_FEATURES": "FEATURE_EXTRACTION",
    "NORMALIZACAO_REDIMENSIONAMENTO": "NORMALIZATION_RESIZING", "NENHUM": "NONE",
}


def normalize(value):
    out = set()
    for item in value.split(";"):
        item = item.strip()
        item = re.sub(r"^W\d+(?:\s*[–-]\s*W?\d+)?:\s*", "", item)   # "W1: IMAGEM", "W1–W3: ..."
        item = re.sub(r"\s*\(.*?\)\s*$", "", item)                 # "A (ver obs)"
        if item.startswith(("NOVO:", "NEW:")):
            item = "NEW"
        item = PT_TO_EN.get(item, item)
        if item not in ("", "-"):
            out.add(item)
    return frozenset(out)


def title_key(text):
    return re.sub(r"[^a-z]", "", text.lower())[:60]


def load(model_csv, final_csv):
    with open(final_csv, encoding="utf-8-sig", newline="") as f:
        final = {r["ID"].strip(): r for r in csv.DictReader(f)}
    with open(model_csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    header = rows[1] if rows[0][0] != "ID" else rows[0]       # first row may hold block names
    data = rows[2:] if rows[0][0] != "ID" else rows[1:]
    by_title = {title_key(r["A2_title"]): i for i, r in final.items()}
    model, fixed = {}, []
    for raw in data:
        if not raw or not raw[0].strip():
            continue
        row = dict(zip(header, raw))
        sid = raw[0].strip()
        if sid.isdigit():                  # the model records use plain numbers; IDs are S1 to S266
            sid = f"S{sid}"
        # repair IDs that do not match the title (e.g., a repeated ID in the last row)
        if sid in model or (sid in final and title_key(final[sid]["A2_title"]) != title_key(row["A2_titulo"])):
            match = by_title.get(title_key(row["A2_titulo"]))
            if match and match != sid:
                fixed.append((sid, match))
                sid = match
        model[sid] = row
    return model, final, fixed


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("model_csv")
    p.add_argument("final_csv")
    p.add_argument("-o", "--output", default="model_vs_final")
    args = p.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    model, final, fixed = load(args.model_csv, args.final_csv)
    ids = [i for i in final if final[i]["B6_discard_reason"].strip() != "D7" and i in model]

    cells, changes, per_field = 0, [], Counter()
    for sid in ids:
        for pt, en in FIELDS:
            a, b = normalize(model[sid].get(pt, "")), normalize(final[sid].get(en, ""))
            if not a and not b:
                continue
            cells += 1
            if a != b:
                changes.append([sid, en, "; ".join(sorted(a)) or "-", "; ".join(sorted(b)) or "-"])
                per_field[en] += 1

    m = ["YES" if normalize(model[i]["B5_descartar"]) == {"YES"} else "NO" for i in ids]
    f = [final[i]["B5_discard"].strip() for i in ids]
    n = len(ids)
    agree = sum(x == y for x, y in zip(m, f))
    po = agree / n
    pe = sum((m.count(k) / n) * (f.count(k) / n) for k in ("YES", "NO"))
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0

    with open(out / "changed_cells.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ID", "Field", "Model value", "Final value"])
        w.writerows(changes)
    with open(out / "summary.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Measure", "Value"])
        w.writerow(["Studies compared", n])
        w.writerow(["Cells compared (filled in at least one version)", cells])
        w.writerow(["Cells changed", len(changes)])
        w.writerow(["Cells changed (%)", round(100 * len(changes) / cells, 1) if cells else 0])
        w.writerow(["Eligibility decisions kept", f"{agree} of {n}"])
        w.writerow(["Cohen's kappa (eligibility)", round(kappa, 3)])
        for field, c in per_field.most_common():
            w.writerow([f"Changes in {field}", c])

    if fixed:
        print("Repaired IDs (by title):", ", ".join(f"{a}->{b}" for a, b in fixed))
    print(f"Studies: {n}; cells compared: {cells}; cells changed: {len(changes)} "
          f"({100 * len(changes) / cells:.1f}%)")
    print(f"Eligibility kept in {agree} of {n} studies; Cohen's kappa = {kappa:.3f}")
    for field, c in per_field.most_common():
        print(f"  {field}: {c}")
    print(f"Tables written to {out}/")


if __name__ == "__main__":
    main()
