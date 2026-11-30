import streamlit as st
import pandas as pd
from db import get_conn
from ai_parser import parse_excel, parse_with_gemini

st.title("⬆️ رفع الملفات وتحديث البيانات")

upload_type = st.selectbox("نوع البيانات", [
    "كشف حساب بنكي", "مبيعات", "فاتورة مورد", "دفعة مورد", "مخزون"
])
file = st.file_uploader(
    "ارفع الملف (Excel / PDF / صورة)",
    type=["xlsx", "xls", "csv", "pdf", "png", "jpg", "jpeg"],
)

if file and st.button("🔍 تحليل الملف", type="primary"):
    with st.spinner("جارٍ التحليل... (لو الملف كبير هياخد دقيقة)"):
        try:
            # محاولة القراءة كإكسيل أولاً
            if file.name.lower().endswith((".xlsx", ".xls", ".csv")):
                rows = parse_excel(file)
                st.session_state["parsed_rows"] = rows
                st.session_state["parsed_type"] = upload_type
                st.success(f"تم قراءة {len(rows)} سجلاً (Excel، بدون استهلاك حصة AI)")
            else:
                # لو صورة أو PDF، استخدم الذكاء الاصطناعي
                result = parse_with_gemini(file.read(), file.name)
                st.session_state["parsed_rows"] = result.get("rows", [])
                st.session_state["parsed_type"] = result.get("type", upload_type)
                st.success(f"استخرج Gemini {len(result.get('rows', []))} سجلاً")

            if st.session_state.get("parsed_rows"):
                st.subheader("📋 معاينة البيانات (يرجى التأكد قبل الحفظ)")
                st.dataframe(
                    pd.DataFrame(st.session_state["parsed_rows"]),
                    use_container_width=True,
                )
        except Exception as e:
            st.error(f"فشل التحليل: {e}")

# --- تأكيد الحفظ ---
if st.session_state.get("parsed_rows"):
    if st.button("✅ تأكيد الحفظ في قاعدة البيانات", type="primary"):
        rows = st.session_state["parsed_rows"]
        t = st.session_state["parsed_type"]
        conn = get_conn()
        cur = conn.cursor()

        try:
            if "بنك" in t or t == "bank":
                for r in rows:
                    cur.execute(
                        "INSERT INTO bank_transactions (date, description, debit, credit, balance, source_file) VALUES (?,?,?,?,?,?)",
                        (r.get("date"), r.get("description", ""),
                         r.get("debit", 0), r.get("credit", 0),
                         r.get("balance", 0), file.name),
                    )

            elif "مبيعات" in t or t == "sales":
                for r in rows:
                    cur.execute(
                        "INSERT INTO sales (date, revenue, cost) VALUES (?,?,?)",
                        (r.get("date"), r.get("revenue", 0), r.get("cost", 0)),
                    )

            elif "فاتورة" in t or t == "supplier_invoice":
                for r in rows:
                    name = r.get("supplier_name", "غير معروف")
                    cur.execute("INSERT OR IGNORE INTO suppliers (name) VALUES (?)", (name,))
                    cur.execute("SELECT id FROM suppliers WHERE name = ?", (name,))
                    sid = cur.fetchone()[0]
                    cur.execute(
                        "INSERT INTO supplier_invoices (supplier_id, invoice_no, invoice_date, due_date, amount, paid) VALUES (?,?,?,?,?,?)",
                        (sid, r.get("invoice_no"), r.get("invoice_date"),
                         r.get("due_date"), r.get("amount", 0), 0),
                    )

            elif "دفعة" in t or t == "supplier_payment":
                for r in rows:
                    name = r.get("supplier_name", "غير معروف")
                    cur.execute("INSERT OR IGNORE INTO suppliers (name) VALUES (?)", (name,))
                    cur.execute("SELECT id FROM suppliers WHERE name = ?", (name,))
                    sid = cur.fetchone()[0]
                    cur.execute(
                        "INSERT INTO supplier_payments (supplier_id, invoice_id, payment_date, amount, method) VALUES (?,?,?,?,?)",
                        (sid, r.get("invoice_id"), r.get("payment_date"),
                         r.get("amount", 0), r.get("method", "")),
                    )
                    if r.get("invoice_no"):
                        cur.execute(
                            "UPDATE supplier_invoices SET paid = paid + ? WHERE invoice_no = ? AND supplier_id = ?",
                            (r.get("amount", 0), r.get("invoice_no"), sid),
                        )

            elif "مخزون" in t or t == "inventory":
                for r in rows:
                    cur.execute(
                        "INSERT INTO inventory (item_name, qty, unit_cost, as_of_date) VALUES (?,?,?,?)",
                        (r.get("item_name"), r.get("qty", 0),
                         r.get("unit_cost", 0), str(pd.Timestamp.today().date())),
                    )

            conn.commit()
            st.success("تم الحفظ بنجاح")
            st.session_state.pop("parsed_rows", None)
            st.session_state.pop("parsed_type", None)
        except Exception as e:
            conn.rollback()
            st.error(f"فشل الحفظ: {e}")
        finally:
            conn.close()
