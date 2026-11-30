import json
import os
import base64
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# استخدام الموديل الجديد اللي جوجل طلبته
model = genai.GenerativeModel("gemini-3.8-flash")

PROMPT = """أنت مساعد محاسبي خبير. استخرج البيانات من النص التالي وأرجعها كـ JSON فقط بدون أي شرح إضافي.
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
تجاهل أي صفوف لا تحتوي على بيانات مالية حقيقية (زي عناوين الحسابات أو الإجماليات)."""

def parse_excel(file) -> list[dict]:
    try:
        # قراءة الإكسيل وتحويله لنص
        df = pd.read_excel(file, engine='openpyxl' if file.name.endswith('.xlsx') else 'xlrd', header=None)
        
        # تحويل الجدول لنص CSV عشان الذكاء الاصطناعي يفهمه
        csv_text = df.to_csv(index=False, header=False)
        
        # نطلب من الموديل يقرأ ويستخرج
        prompt = PROMPT + "\n\nهذا هو محتوى ملف الإكسيل:\n" + csv_text
        response = model.generate_content(
            [prompt],
            generation_config={"response_mime_type": "application/json"},
        )
        result = json.loads(response.text)
        return result.get("rows", [])
    except Exception as e:
        raise Exception(f"فشل في قراءة الإكسيل بواسطة AI: {e}")

def parse_with_gemini(content: bytes, file_name: str) -> dict:
    try:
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
    except Exception as e:
        raise Exception(f"فشل في قراءة الملف بواسطة AI: {e}")
