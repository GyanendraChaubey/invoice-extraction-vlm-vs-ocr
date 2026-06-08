# Invoice Data Extraction

Extracts 9 structured fields from invoice images using two approaches and writes the results to CSV files for comparison.

## Approaches

| Script | Method | Output |
|---|---|---|
| `extract_vlm.py` | Image sent directly to **Groq Llama 4 Scout Vision** (no OCR) | `output_vlm.csv` |
| `extract_ocr.py` | **pytesseract** → EasyOCR fallback → **Groq Llama 3.3** text parsing | `output_ocr.csv` |

## Extracted Fields

| Field | Description |
|---|---|
| `filename` | Source image filename |
| `seller_name` | Company/person issuing the invoice |
| `seller_tax_id` | Seller's VAT/Tax ID (NIP, CIF, EIN, etc.) |
| `client_name` | Bill-to / buyer name |
| `client_tax_id` | Buyer's VAT/Tax ID |
| `invoice_number` | Invoice / reference number |
| `invoice_date` | Issue date |
| `net_worth` | Amount before tax (Subtotal) |
| `vat` | Tax amount only |
| `gross_worth` | Total including tax (Grand Total) |

## Dataset

51 invoice images from the Kaggle dataset  
[`osamahosamabdellatif/high-quality-invoice-images-for-ocr`](https://www.kaggle.com/datasets/osamahosamabdellatif/high-quality-invoice-images-for-ocr)  
(batch1-0331 to batch1-0381, placed in the `data/` folder)

## Comparison Report

Run `compare_report.py` to generate a side-by-side comparison of both outputs:

```bash
python3 compare_report.py
```

This produces a console summary and a detailed `comparison_report.html` with per-invoice, per-field diffs.

### Results (51 invoices × 9 fields)

| Field | OCR+LLM vs VLM Agreement |
|---|---|
| `seller_tax_id` | 51/51 — **100.0%** |
| `client_tax_id` | 51/51 — **100.0%** |
| `invoice_number` | 51/51 — **100.0%** |
| `invoice_date` | 51/51 — **100.0%** |
| `vat` | 51/51 — **100.0%** |
| `gross_worth` | 51/51 — **100.0%** |
| `net_worth` | 50/51 — 98.0% |
| `seller_name` | 48/51 — 94.1% |
| `client_name` | 47/51 — 92.2% |
| **Overall** | **451/459 — 98.3%** |

Both approaches agree on **98.3%** of all extracted values. Minor disagreements in `seller_name` and `client_name` are typically formatting differences (comma placement in multi-word company names). Monetary fields are normalised before comparison — currency symbols and European vs US number formats are handled transparently.

## Project Structure

```
.
├── data/                  # 51 invoice images (batch1-0331.jpg … batch1-0381.jpg)
├── extract_vlm.py         # Version 1: Pure VLM extraction
├── extract_ocr.py         # Version 2: OCR + LLM extraction
├── invoice_utils.py       # Shared utilities (image loader, CSV writer, constants)
├── compare_report.py      # Side-by-side comparison of both outputs
├── .env                   # API keys (not committed)
├── output_vlm.csv         # Output from extract_vlm.py
├── output_ocr.csv         # Output from extract_ocr.py
└── comparison_report.html # Generated HTML comparison report
```

## Setup

**1. Install dependencies**
```bash
pip3 install groq python-dotenv pytesseract easyocr opencv-python
```

Tesseract must also be installed on your system:
```bash
brew install tesseract   # macOS
```

**2. Configure API keys**

Edit `.env` in the project root:
```
GROQ_API_KEY=gsk_...
```
Get a free key at [console.groq.com](https://console.groq.com).

**3. Add invoice images**

Place your invoice JPG images in the `data/` folder.

## Usage

```bash
# Pure VLM — no OCR step, image sent directly to vision model
python3 extract_vlm.py

# Hybrid OCR + LLM — pytesseract extracts text, LLM parses fields
python3 extract_ocr.py
```

Both scripts produce a CSV with 51 rows (one per invoice) at ~2 seconds per image due to the Groq free-tier rate limit.

## Requirements

- Python 3.11+
- macOS / Linux
- Groq API key (free)
