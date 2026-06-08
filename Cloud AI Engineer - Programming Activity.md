# Engineer – Cloud & AI

**Dataset:**
Kaggle: https://www.kaggle.com/datasets/osamahosamabdellatif/high-quality-invoice-images-for-ocr?
Images from folder:
batch_1 > batch_1 > batch1_1 > batch1-0331 to batch1-0381 (50 Images)

**Problem Statement:**
Build a Python solution that extracts key fields from invoice images (fixed layout) and produces a clean output file.
Invoices follow a fixed layout. Avoid hardcoding pixel coordinates; use labels/structure so the solution generalizes within the template family.
You may use OCR engines, LLMs, prebuilt document models, rule-based parsing, or any combination of these. Hybrid approaches are encouraged.

**Required Fields**

- Seller Name
- Seller Tax ID
- Client Name
- Client Tax ID
- Invoice Number
- Invoice Date
- Net Worth
- VAT
- Gross Worth

**Deliverables**

- `output.csv` (final extracted fields)
