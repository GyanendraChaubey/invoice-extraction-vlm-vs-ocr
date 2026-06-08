"""
Compare OCR+LLM vs VLM extraction results side-by-side.

Usage:
    python3 compare_report.py

Outputs:
    - Console summary table
    - comparison_report.html  (detailed per-invoice, per-field diff)
"""

import csv
import html
import os
import re

OCR_CSV = os.path.join(os.path.dirname(__file__), "output_ocr.csv")
VLM_CSV = os.path.join(os.path.dirname(__file__), "output_vlm.csv")
REPORT_HTML = os.path.join(os.path.dirname(__file__), "comparison_report.html")

FIELDS = [
    "seller_name",
    "seller_tax_id",
    "client_name",
    "client_tax_id",
    "invoice_number",
    "invoice_date",
    "net_worth",
    "vat",
    "gross_worth",
]

MONETARY_FIELDS = {"net_worth", "vat", "gross_worth"}


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------

def normalise_text(value: str) -> str:
    """Lower-case, collapse whitespace."""
    return re.sub(r"\s+", " ", value.strip().lower())


def normalise_monetary(value: str) -> str:
    """Strip currency symbols/spaces, normalise decimal separator to '.'."""
    v = value.strip()
    # Remove known currency symbols and surrounding spaces
    v = re.sub(r"[$€£¥₹\s]", "", v)
    # European format: replace comma used as decimal separator
    # Heuristic: if there's a comma followed by exactly 2 digits at end → decimal
    if re.search(r",\d{2}$", v):
        v = v.replace(".", "").replace(",", ".")
    else:
        v = v.replace(",", "")
    return v.strip()


def fields_match(field: str, ocr_val: str, vlm_val: str) -> bool:
    if field in MONETARY_FIELDS:
        return normalise_monetary(ocr_val) == normalise_monetary(vlm_val)
    return normalise_text(ocr_val) == normalise_text(vlm_val)


# ---------------------------------------------------------------------------
# Load CSVs
# ---------------------------------------------------------------------------

def load_csv(path: str) -> dict[str, dict]:
    rows = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["filename"]] = row
    return rows


# ---------------------------------------------------------------------------
# Comparison logic
# ---------------------------------------------------------------------------

def compare(ocr_rows: dict, vlm_rows: dict):
    filenames = sorted(set(ocr_rows) | set(vlm_rows))
    results = []

    for fname in filenames:
        ocr = ocr_rows.get(fname, {})
        vlm = vlm_rows.get(fname, {})
        field_results = {}
        for f in FIELDS:
            o = ocr.get(f, "")
            v = vlm.get(f, "")
            match = fields_match(f, o, v)
            field_results[f] = {"ocr": o, "vlm": v, "match": match}
        results.append({"filename": fname, "fields": field_results})

    return results


# ---------------------------------------------------------------------------
# Console summary
# ---------------------------------------------------------------------------

def print_summary(results):
    total_invoices = len(results)
    field_match_counts = {f: 0 for f in FIELDS}
    field_missing_ocr = {f: 0 for f in FIELDS}
    field_missing_vlm = {f: 0 for f in FIELDS}

    for r in results:
        for f in FIELDS:
            fr = r["fields"][f]
            if fr["match"]:
                field_match_counts[f] += 1
            if not fr["ocr"]:
                field_missing_ocr[f] += 1
            if not fr["vlm"]:
                field_missing_vlm[f] += 1

    col_w = max(len(f) for f in FIELDS) + 2
    print("\n" + "=" * 70)
    print("  OCR+LLM  vs  VLM  —  Extraction Comparison Report")
    print(f"  Invoices compared: {total_invoices}")
    print("=" * 70)
    header = f"{'Field':<{col_w}} {'Agreement':>10}  {'OCR missing':>11}  {'VLM missing':>11}"
    print(header)
    print("-" * 70)
    for f in FIELDS:
        pct = field_match_counts[f] / total_invoices * 100
        print(
            f"{f:<{col_w}} {field_match_counts[f]:>5}/{total_invoices}"
            f"  ({pct:5.1f}%)"
            f"  OCR miss:{field_missing_ocr[f]:>3}"
            f"  VLM miss:{field_missing_vlm[f]:>3}"
        )
    print("-" * 70)
    overall_cells = total_invoices * len(FIELDS)
    overall_match = sum(field_match_counts.values())
    print(
        f"{'OVERALL':<{col_w}} {overall_match:>5}/{overall_cells}"
        f"  ({overall_match / overall_cells * 100:5.1f}%)"
    )
    print("=" * 70 + "\n")


# ---------------------------------------------------------------------------
# HTML report
# ---------------------------------------------------------------------------

_CSS = """
body { font-family: Arial, sans-serif; font-size: 13px; background: #f5f5f5; margin: 0; padding: 16px; }
h1 { font-size: 20px; margin-bottom: 4px; }
.subtitle { color: #555; margin-bottom: 20px; }
.summary-table, .detail-table { border-collapse: collapse; width: 100%; margin-bottom: 24px; background: #fff; }
.summary-table th, .summary-table td,
.detail-table th, .detail-table td { border: 1px solid #ddd; padding: 6px 10px; text-align: left; }
.summary-table th, .detail-table th { background: #2c3e50; color: #fff; }
.summary-table tr:nth-child(even) { background: #f9f9f9; }
.match { background: #d4edda; }
.mismatch { background: #f8d7da; }
.missing { color: #999; font-style: italic; }
.pct-high { color: #27ae60; font-weight: bold; }
.pct-mid  { color: #e67e22; font-weight: bold; }
.pct-low  { color: #c0392b; font-weight: bold; }
.invoice-header { background: #2c3e50; color: #fff; font-weight: bold; padding: 6px 10px;
                  margin-top: 16px; border-radius: 4px 4px 0 0; }
details > summary { cursor: pointer; }
details > summary::-webkit-details-marker { display: none; }
"""


def pct_class(pct: float) -> str:
    if pct >= 80:
        return "pct-high"
    if pct >= 50:
        return "pct-mid"
    return "pct-low"


def val_cell(val: str) -> str:
    if not val:
        return '<span class="missing">(empty)</span>'
    return html.escape(val)


def build_html(results) -> str:
    total = len(results)
    field_match_counts = {f: 0 for f in FIELDS}
    for r in results:
        for f in FIELDS:
            if r["fields"][f]["match"]:
                field_match_counts[f] += 1

    # Summary table
    summary_rows = ""
    for f in FIELDS:
        cnt = field_match_counts[f]
        pct = cnt / total * 100
        cls = pct_class(pct)
        summary_rows += (
            f"<tr><td>{html.escape(f)}</td>"
            f"<td>{cnt}/{total}</td>"
            f"<td class='{cls}'>{pct:.1f}%</td></tr>\n"
        )
    overall_cells = total * len(FIELDS)
    overall_match = sum(field_match_counts.values())
    overall_pct = overall_match / overall_cells * 100
    summary_rows += (
        f"<tr style='font-weight:bold'><td>OVERALL</td>"
        f"<td>{overall_match}/{overall_cells}</td>"
        f"<td class='{pct_class(overall_pct)}'>{overall_pct:.1f}%</td></tr>\n"
    )

    summary_html = f"""
<h2>Summary — Field Agreement</h2>
<table class="summary-table">
<tr><th>Field</th><th>Matching invoices</th><th>Agreement %</th></tr>
{summary_rows}
</table>
"""

    # Detail section
    detail_html = "<h2>Per-Invoice Detail</h2>\n"
    for r in results:
        fname = html.escape(r["filename"])
        matches = sum(1 for f in FIELDS if r["fields"][f]["match"])
        total_f = len(FIELDS)
        inv_pct = matches / total_f * 100
        cls = pct_class(inv_pct)
        rows_html = ""
        for f in FIELDS:
            fr = r["fields"][f]
            row_cls = "match" if fr["match"] else "mismatch"
            icon = "✓" if fr["match"] else "✗"
            rows_html += (
                f"<tr class='{row_cls}'>"
                f"<td>{html.escape(f)}</td>"
                f"<td>{icon}</td>"
                f"<td>{val_cell(fr['ocr'])}</td>"
                f"<td>{val_cell(fr['vlm'])}</td>"
                f"</tr>\n"
            )
        detail_html += f"""
<details>
<summary class="invoice-header">
  {fname} &nbsp;—&nbsp; <span class="{cls}">{matches}/{total_f} fields match ({inv_pct:.0f}%)</span>
</summary>
<table class="detail-table">
<tr><th>Field</th><th></th><th>OCR + LLM</th><th>VLM</th></tr>
{rows_html}
</table>
</details>
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>OCR+LLM vs VLM — Invoice Extraction Comparison</title>
<style>{_CSS}</style>
</head>
<body>
<h1>OCR+LLM vs VLM — Invoice Extraction Comparison</h1>
<p class="subtitle">{total} invoices &nbsp;|&nbsp; {len(FIELDS)} fields each</p>
{summary_html}
{detail_html}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ocr_rows = load_csv(OCR_CSV)
    vlm_rows = load_csv(VLM_CSV)

    results = compare(ocr_rows, vlm_rows)
    print_summary(results)

    report = build_html(results)
    with open(REPORT_HTML, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"HTML report written: {REPORT_HTML}")


if __name__ == "__main__":
    main()
