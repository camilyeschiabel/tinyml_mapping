#!/usr/bin/env python3
"""
Check whether the literal evidence excerpts of the extraction sheet appear in
the full text of the corresponding studies.

For each study, the script reads the evidence fields (B7, C1, C2, C3), takes
the text between quotation marks, and searches for it in the PDF text. The
comparison ignores case, punctuation, quotation marks, dash types, hyphenation
and line breaks. Excerpts with an ellipsis ("...", "[...]") are split into
fragments, and every fragment must be found.

Each excerpt receives one status:
  FOUND        all fragments found after normalization
  FUZZY        not found exactly, but a very similar passage exists
               (similarity >= --fuzzy-threshold); check manually
  NOT_FOUND    not found; check manually
  NO_QUOTE     the field has no text between quotation marks
  NO_PDF       no PDF found for the study ID
  NO_TEXT      the PDF has (almost) no extractable text (scanned or broken
               encoding); check manually

Usage:
  python check_excerpts.py extraction.csv pdf_folder/ -o report.csv

PDF files must start with the study ID followed by "_" (e.g., "145_Title.pdf").

Requires: pip install pypdf
"""

import argparse
import csv
import difflib
import re
import sys
import unicodedata
from pathlib import Path

from pypdf import PdfReader

EVIDENCE_FIELDS = [
    "B7_discard_evidence",
    "C1_evidence",
    "C2_evidence",
    "C3_evidence",
]

# Text between straight or curly quotes (double or single curly).
QUOTE_RE = re.compile(r'[“"‘]([^“”"‘’]{8,}?)[”"’](?=\s*\(|\s*$|\s*;|\s*\.)')
ELLIPSIS_RE = re.compile(r"\s*(?:\[\s*(?:\.\.\.|…)\s*\]|\.\.\.|…)\s*")


def normalize(text: str) -> str:
    """Lowercase, remove accents, hyphenation, punctuation and spaces."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("\u00ad", "")                  # soft hyphen
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)  # hyphenation at line end
    text = text.lower()
    text = text.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ﬀ", "ff")
    return re.sub(r"[^a-z0-9]", "", text)              # keep letters and digits


def pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def find_pdf(folder: Path, study_id: str):
    """Find '<number>_*.pdf' in the folder or any subfolder (e.g., one per year).

    Study IDs are written as S1 to S266; the PDFs are named with the number only."""
    number = study_id.lstrip("Ss")
    matches = sorted(p for p in folder.rglob(f"{number}_*")
                     if p.suffix.lower() == ".pdf")
    return matches[0] if matches else None


def extract_quotes(field: str):
    # A curly apostrophe between letters (e.g., "Pi’s") is not a closing quote.
    field = re.sub(r"(\w)’(\w)", r"\1'\2", field)
    quotes = QUOTE_RE.findall(field)
    if not quotes:
        # Fallback 1: a field that is only a quotation without a location.
        m = re.match(r'^\s*[“"‘](.+)[”"’]\s*$', field)
        quotes = [m.group(1)] if m else []
    if not quotes:
        # Fallback 2: excerpt written without quotation marks, followed by its
        # location in parentheses, e.g. "We deploy ... (Sec. 3, p. 3)".
        m = re.match(r'^\s*(.+?)\s*\([^()]*(?:Sec\.|Section|p\.|pp\.|Abstract|Table|Fig\.)[^()]*\)\s*\.?\s*$',
                     field, flags=re.IGNORECASE)
        if m and len(m.group(1)) >= 8:
            quotes = [m.group(1).strip(' "“”')]
    return quotes


def best_similarity(fragment: str, text: str) -> float:
    """Highest similarity between the fragment and any window of the text."""
    n = len(fragment)
    if n == 0 or len(text) < n:
        return 0.0
    matcher = difflib.SequenceMatcher(None, autojunk=False)
    matcher.set_seq2(fragment)
    best = 0.0
    step = max(1, n // 4)
    for start in range(0, len(text) - n + 1, step):
        window = text[start:start + n]
        matcher.set_seq1(window)
        if matcher.real_quick_ratio() < best:
            continue
        ratio = matcher.ratio()
        if ratio > best:
            best = ratio
    return best


def check_quote(quote: str, norm_text: str, fuzzy_threshold: float):
    fragments = [f for f in ELLIPSIS_RE.split(quote) if normalize(f)]
    statuses, scores = [], []
    for frag in fragments:
        nf = normalize(frag)
        if nf in norm_text:
            statuses.append("FOUND")
            scores.append(1.0)
        else:
            score = best_similarity(nf, norm_text)
            scores.append(score)
            statuses.append("FUZZY" if score >= fuzzy_threshold else "NOT_FOUND")
    if all(s == "FOUND" for s in statuses):
        return "FOUND", 1.0
    if "NOT_FOUND" in statuses:
        return "NOT_FOUND", min(scores)
    return "FUZZY", min(scores)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", help="extraction sheet (CSV, UTF-8)")
    parser.add_argument("pdfs", help="folder with the PDFs named '<number>_*.pdf' (for example, 145_*.pdf for S145)")
    parser.add_argument("-o", "--output", default="excerpt_check_report.csv")
    parser.add_argument("--fuzzy-threshold", type=float, default=0.90)
    parser.add_argument("--min-chars", type=int, default=2000,
                        help="below this many characters, the PDF is NO_TEXT")
    args = parser.parse_args()

    folder = Path(args.pdfs)
    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    report = []
    cache = {}
    for row in rows:
        sid = row["ID"].strip()
        fields = [(k, row.get(k, "").strip()) for k in EVIDENCE_FIELDS]
        fields = [(k, v) for k, v in fields if v and v != "-"]
        if not fields:
            continue

        pdf = find_pdf(folder, sid)
        if pdf is None:
            for k, v in fields:
                report.append([sid, k, v, "NO_PDF", ""])
            continue
        if sid not in cache:
            try:
                raw = pdf_text(pdf)
            except Exception as exc:  # unreadable or encrypted PDF
                print(f"[{sid}] could not read {pdf.name}: {exc}", file=sys.stderr)
                raw = ""
            cache[sid] = (len(raw), normalize(raw))
        n_chars, norm_text = cache[sid]

        for k, v in fields:
            quotes = extract_quotes(v)
            if not quotes:
                report.append([sid, k, v, "NO_QUOTE", ""])
                continue
            for q in quotes:
                if n_chars < args.min_chars:
                    report.append([sid, k, q, "NO_TEXT", ""])
                    continue
                status, score = check_quote(q, norm_text, args.fuzzy_threshold)
                report.append([sid, k, q, status, f"{score:.2f}"])

    with open(args.output, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Field", "Excerpt", "Status", "Similarity"])
        writer.writerows(report)

    counts = {}
    for r in report:
        counts[r[3]] = counts.get(r[3], 0) + 1
    print(f"Checked {len(report)} excerpts from {len(rows)} studies.")
    for status in ["FOUND", "FUZZY", "NOT_FOUND", "NO_QUOTE", "NO_PDF", "NO_TEXT"]:
        if status in counts:
            print(f"  {status:10s} {counts[status]}")
    print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
