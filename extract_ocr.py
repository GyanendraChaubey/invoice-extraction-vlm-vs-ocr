"""
Version 1 — Hybrid: GPU OCR (pytesseract + EasyOCR fallback) → Groq Llama 3.3 text parsing.

Usage:
    export GROQ_API_KEY="gsk_..."
    python3 extract_ocr.py
"""

import json
import os
import sys
import time

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

import cv2
import pytesseract
from PIL import Image
import numpy as np

from invoice_utils import (
    FIELD_ALIASES,
    CSV_COLUMNS,
    load_images,
    empty_row,
    write_csv,
)

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "output_ocr.csv")

SYSTEM_PROMPT = f"""You are a precise invoice data extraction assistant.
You will receive raw OCR text from an invoice image.
Extract exactly the 9 fields listed below and return ONLY a valid JSON object — no markdown, no explanation.
If a field is not present in the text, use an empty string "".
Do NOT guess or fabricate values.

{FIELD_ALIASES}

Return this exact JSON structure:
{{
  "seller_name": "",
  "seller_tax_id": "",
  "client_name": "",
  "client_tax_id": "",
  "invoice_number": "",
  "invoice_date": "",
  "net_worth": "",
  "vat": "",
  "gross_worth": ""
}}
"""

_easyocr_reader = None


def get_easyocr_reader():
    global _easyocr_reader
    if _easyocr_reader is None:
        import easyocr
        import torch
        use_gpu = torch.backends.mps.is_available() or torch.cuda.is_available()
        print(f"  [EasyOCR] Initialising reader (gpu={use_gpu}) ...")
        _easyocr_reader = easyocr.Reader(["en"], gpu=use_gpu)
    return _easyocr_reader


def ocr_with_tesseract(image_path: str) -> str:
    img = cv2.imread(image_path)
    if img is None:
        return ""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    pil_img = Image.fromarray(thresh)
    config = "--psm 3 --oem 1"
    return pytesseract.image_to_string(pil_img, lang="eng", config=config).strip()


def ocr_with_easyocr(image_path: str) -> str:
    reader = get_easyocr_reader()
    results = reader.readtext(image_path)
    # Sort by top-left y coordinate to preserve reading order
    results_sorted = sorted(results, key=lambda r: r[0][0][1])
    return "\n".join(item[1] for item in results_sorted)


def ocr_image(image_path: str) -> str:
    try:
        text = ocr_with_tesseract(image_path)
        if len(text.strip()) >= 50:
            return text
        print("  [tesseract] Short output, falling back to EasyOCR ...")
        return ocr_with_easyocr(image_path)
    except Exception as e:
        print(f"  [OCR] Error: {e}")
        try:
            return ocr_with_easyocr(image_path)
        except Exception as e2:
            print(f"  [EasyOCR] Error: {e2}")
            return ""


def extract_fields(ocr_text: str, groq_client) -> dict:
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            response_format={"type": "json_object"},
            temperature=0.0,
            max_tokens=512,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": ocr_text[:6000]},
            ],
        )
        raw = response.choices[0].message.content
        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"  [LLM] JSON parse error: {e}")
        return {}
    except Exception as e:
        print(f"  [LLM] API error: {e}")
        return {}


def main():
    if not os.environ.get("GROQ_API_KEY"):
        sys.exit("ERROR: GROQ_API_KEY environment variable not set.\n"
                 "Get a free key at https://console.groq.com and run:\n"
                 "  export GROQ_API_KEY='gsk_...'")

    from groq import Groq
    groq_client = Groq()

    images = load_images()

    rows = []
    for idx, img_path in enumerate(images):
        filename = os.path.basename(img_path)
        print(f"[{idx + 1}/{len(images)}] {filename}")

        ocr_text = ocr_image(img_path)
        if not ocr_text.strip():
            print("  [skip] No OCR text extracted.")
            rows.append(empty_row(filename))
            continue

        fields = extract_fields(ocr_text, groq_client)

        row = {"filename": filename}
        for col in CSV_COLUMNS[1:]:
            row[col] = str(fields.get(col, "")).strip()
        rows.append(row)

        # Stay within Groq free-tier rate limit (~30 req/min)
        time.sleep(2.0)

    write_csv(rows, OUTPUT_PATH)


if __name__ == "__main__":
    main()
