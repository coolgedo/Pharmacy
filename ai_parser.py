import json
import os
import base64
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# استخدام الموديل الجديد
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
تجاهل أي صفوف لا تحتوي على بيانات مالية حقيقية."""

def parse_excel(file) -> list[dict]:
    """
    هذه الدالة تقرأ الإكسيل مباشرة (سريعة جداً) وتستخرج الأعمدة الصحيحة 
    بناءً على أسماء العناوين داخل الملف. (بدون ذكاء اصطناعي)
    """
    try:
        engine = 'openpyxl' if file.name.endswith('.xlsx') else 'xlrd'
        df = pd.read_excel(file, engine=engine, header=None)
        
        # البحث عن الصف اللي فيه أسماء الأعمدة (Date, Description, Debit, Credit, Balance)
        header_row = None
        for i, row in df.iterrows():
            row_str = " ".join(str(val).lower() for val in row.values if pd.notna(val))
            if 'date' in row_str and ('balance' in row_str or 'debit' in row_str or 'credit' in row_str):
                header_row = i
                break
        
        if header_row is None:
            raise Exception("لم يتم العثور على صف العناوين في الملف.")

        # قراءة الجدول بدءاً من صف العناوين
        df = pd.read_excel(file, engine=engine, header=header_row)
        df.columns = [str(c).strip().lower() for c in df.columns]
        
        rows = []
        for _, row in df.iterrows():
            if pd.isna(row.get('date')):
                continue
            
            date_val = pd.to_datetime(row['date'], errors='coerce')
            if pd.isna(date_val):
                continue
                
            rows.append({
                "date": date_val.strftime('%Y-%m-%d'),
                "description": str(row.get('description', '')),
                "debit": float(row.get('debit', 0) or 0),
                "credit": float(row.get('credit', 0) or 0),
                "balance": float(row.get('balance', 0) or 0)
            })
        return rows
    except Exception as e:
        raise Exception(f"فشل في قراءة الإكسيل: {e}")

def parse_with_gemini(content: bytes, file_name: str) -> dict:
    """يستخدم هذا الجزء للصور والـ PDF فقط"""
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
