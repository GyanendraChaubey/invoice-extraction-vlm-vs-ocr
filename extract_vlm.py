"""
Version 2 — Pure VLM: invoice image sent directly to Groq Llama 3.2 Vision → JSON fields.
No OCR step — the model reads the image like a human would.

Usage:
    export GROQ_API_KEY="gsk_..."
    python3 extract_vlm.py
"""

import base64
import json
import os
import sys
import time

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from invoice_utils import (
    FIELD_ALIASES,
    CSV_COLUMNS,
    load_images,
    empty_row,
    write_csv,
)

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "output_vlm.csv")

VLM_PROMPT = f"""You are a precise invoice data extraction assistant.
Look at this invoice image carefully and extract exactly the 9 fields listed below.
Return ONLY a valid JSON object — no markdown, no explanation, no code fences.
If a field is not visible in the image, use an empty string "".
Do NOT guess or fabricate values.

{FIELD_ALIASES}

IMPORTANT for monetary fields (net_worth, vat, gross_worth):
- Always include the currency symbol exactly as printed on the invoice (e.g. "$", "€", "£").
- Preserve the exact number format shown (e.g. "$ 1,026.72" or "$ 1 026,72").
- Never strip the currency symbol or reformat the number.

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


def encode_image(image_path: str) -> tuple[str, str]:
    """Return (base64_string, mime_type) for the image."""
    ext = image_path.rsplit(".", 1)[-1].lower()
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return b64, mime


def extract_fields_vlm(image_path: str, groq_client) -> dict:
    try:
        b64, mime = encode_image(image_path)
        response = groq_client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            response_format={"type": "json_object"},
            temperature=0.0,
            max_tokens=512,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime};base64,{b64}"
                            },
                        },
                        {
                            "type": "text",
                            "text": VLM_PROMPT,
                        },
                    ],
                }
            ],
        )
        raw = response.choices[0].message.content
        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"  [VLM] JSON parse error: {e}")
        return {}
    except Exception as e:
        print(f"  [VLM] API error: {e}")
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

        fields = extract_fields_vlm(img_path, groq_client)

        row = {"filename": filename}
        for col in CSV_COLUMNS[1:]:
            row[col] = str(fields.get(col, "")).strip()
        rows.append(row)

        # Stay within Groq free-tier rate limit (~30 req/min)
        time.sleep(2.0)

    write_csv(rows, OUTPUT_PATH)


if __name__ == "__main__":
    main()
