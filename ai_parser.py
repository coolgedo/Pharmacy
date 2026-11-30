import json
import os
import base64
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-2.5-flash")

PROMPT = """أنت مساعد محاسبي. استخرج البيانات من المستند التالي وأرجعها كـ JSON فقط بدون أي شرح إضافي.
الشكل المطلوب:
{
  "type": "bank|sales|supplier_invoice|supplier_payment|inventory",
  "rows": [ {...}, {...} ]
}
الحقول المتوقعة لكل نوع:
- bank: date (YYYY-MM-DD), description, debit (رقم), credit (رقم), balance (رقم)
- sales: date, revenue (رقم), cost (رقم)
- supplier_invoice: supplier_name, invoice_no, invoice_date, due_date, amount (رقم)
- supplier_payment: supplier_name, invoice_no, payment_date, amount (رقم), method
- inventory: item_name, qty (رقم), unit_cost (رقم)
إذا لم يكن هناك تاريخ استحقاق، ضعه null."""

def parse_excel(file) -> list[dict]:
    df = pd.read_excel(file)
    return df.to_dict(orient="records")

def parse_with_gemini(content: bytes, file_name: str) -> dict:
    if file_name.lower().endswith(".pdf"):
        import PyPDF2, io
        reader = PyPDF2.PdfReader(io.BytesIO(content))
        text = "\n".join(p.extract_text() or "" for p in reader.pages)
        response = model.generate_content(
            [PROMPT, text],
            generation_config={"response_mime_type": "application/json"},
        )
    else:
        mime = "image/png" if file_name.lower().endswith(".png") else "image/jpeg"
        b64 = base64.b64encode(content).decode()
        response = model.generate_content(
            [
                PROMPT,
                {"mime_type": mime, "data": b64},
            ],
            generation_config={"response_mime_type": "application/json"},
        )
    return json.loads(response.text)
