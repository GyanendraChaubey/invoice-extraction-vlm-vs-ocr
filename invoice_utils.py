"""Shared utilities for invoice extraction scripts."""

import csv
import glob
import os
import sys

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

CSV_COLUMNS = [
    "filename",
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

FIELD_ALIASES = """
Field aliases to recognise:
- seller_name: company/person name at top of invoice, "From", "Sold by", "Supplier", "Vendor"
- seller_tax_id: seller's tax/VAT number — "VAT No", "Tax ID", "NIP", "CIF", "SIRET", "ABN", "GST No", "EIN" (belonging to seller)
- client_name: "Bill to", "Buyer", "Customer", "Client", "Invoice to", "Ship to"
- client_tax_id: buyer's/client's tax/VAT number (same label types as above but for the buyer)
- invoice_number: "Invoice #", "Inv No", "Invoice No", "Reference No", "Document No", "Folio"
- invoice_date: "Date", "Invoice Date", "Issue Date", "Issued on"
- net_worth: amount BEFORE tax — "Subtotal", "Net", "Net Amount", "Amount before VAT", "Taxable Amount"
- vat: tax amount only — "VAT", "Tax", "GST", "Sales Tax", "IVA"
- gross_worth: TOTAL including tax — "Total", "Grand Total", "Amount Due", "Total Due", "Total Payable"
"""

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def load_images() -> list[str]:
    """Return sorted list of invoice image paths from the local data/ folder."""
    if not os.path.isdir(DATA_DIR):
        sys.exit(f"ERROR: data/ folder not found at {DATA_DIR}\n"
                 "Please create it and add the invoice images.")

    images = sorted(glob.glob(os.path.join(DATA_DIR, "*.jpg")))

    if not images:
        sys.exit(f"ERROR: No images found in {DATA_DIR}")

    print(f"Found {len(images)} invoice images in data/")
    return images


def write_csv(rows: list[dict], output_path: str) -> None:
    """Write extracted rows to CSV."""
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            # Ensure every column exists, default to empty string
            writer.writerow({col: row.get(col, "") for col in CSV_COLUMNS})
    print(f"CSV written: {output_path}  ({len(rows)} rows)")


def empty_row(filename: str) -> dict:
    """Return a row dict with empty strings for all fields."""
    return {col: ("" if col != "filename" else filename) for col in CSV_COLUMNS}
