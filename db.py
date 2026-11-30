import sqlite3
from pathlib import Path

DB_PATH = Path("data/pharmacy.db")
DB_PATH.parent.mkdir(exist_ok=True)

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS bank_transactions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      date TEXT, description TEXT,
      debit REAL DEFAULT 0, credit REAL DEFAULT 0,
      balance REAL, source_file TEXT
    );
    CREATE TABLE IF NOT EXISTS suppliers (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT UNIQUE, phone TEXT
    );
    CREATE TABLE IF NOT EXISTS supplier_invoices (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      supplier_id INTEGER, invoice_no TEXT,
      invoice_date TEXT, due_date TEXT,
      amount REAL, paid REAL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS supplier_payments (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      supplier_id INTEGER, invoice_id INTEGER,
      payment_date TEXT, amount REAL, method TEXT
    );
    CREATE TABLE IF NOT EXISTS sales (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      date TEXT, revenue REAL, cost REAL
    );
    CREATE TABLE IF NOT EXISTS inventory (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      item_name TEXT, qty REAL, unit_cost REAL, as_of_date TEXT
    );
    """)
    conn.commit()
    conn.close()
def get_bank_balance(conn, as_of_date):
    """حساب رصيد البنك الحقيقي حتى تاريخ معين"""
    cur = conn.cursor()
    # بنجمع كل الإيداعات ونطرح كل السحوبات اللي قبل التاريخ ده
    cur.execute("""
        SELECT 
            SUM(credit) - SUM(debit) 
        FROM bank_transactions 
        WHERE date <= ?
    """, (as_of_date,))
    result = cur.fetchone()[0]
    return result if result else 0.0

def get_supplier_totals(conn):
    """حساب إجمالي مستحقات الموردين"""
    cur = conn.cursor()
    cur.execute("""
        SELECT SUM(amount - paid) 
        FROM supplier_invoices
    """)
    result = cur.fetchone()[0]
    return result if result else 0.0
