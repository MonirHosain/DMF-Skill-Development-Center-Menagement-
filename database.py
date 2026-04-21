"""
database.py  -  DMF Skill Development Center  -  v3
Schema: courses(+total_fee,+installment_plan), students(+discount,+final_amount),
        payments(+installment_no), NEW installment_plans table.
Due formula: due = final_amount - SUM(payments.amount)
"""
import sqlite3, hashlib, json, os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "data", "school.db")
RESET_INVESTOR_AND_COST_DATA = False

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection(); c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL, role TEXT DEFAULT 'admin',
        created TEXT DEFAULT (datetime('now','localtime')))""")

    c.execute("""CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL,
        duration TEXT NOT NULL, total_fee REAL DEFAULT 0, fee REAL DEFAULT 0,
        installment_plan TEXT DEFAULT '[]',
        created TEXT DEFAULT (datetime('now','localtime')))""")

    c.execute("""CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
        role TEXT NOT NULL, signature_path TEXT,
        created TEXT DEFAULT (datetime('now','localtime')))""")

    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL, course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL,
        student_type TEXT DEFAULT 'course',
        phone TEXT, address TEXT, admission_date TEXT NOT NULL,
        photo_path TEXT, monthly_fee REAL DEFAULT 0,
        discount REAL DEFAULT 0, final_amount REAL DEFAULT 0,
        created TEXT DEFAULT (datetime('now','localtime')))""")

    c.execute("""CREATE TABLE IF NOT EXISTS installment_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
        installment_no INTEGER NOT NULL, label TEXT NOT NULL,
        amount REAL NOT NULL, paid_amount REAL DEFAULT 0,
        status TEXT DEFAULT 'pending', due_date TEXT,
        updated TEXT DEFAULT (datetime('now','localtime')))""")

    c.execute("""CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
        amount REAL NOT NULL, discount REAL DEFAULT 0,
        date TEXT NOT NULL, month TEXT NOT NULL, note TEXT,
        receipt_no TEXT UNIQUE, employee_id INTEGER REFERENCES employees(id) ON DELETE SET NULL,
        receipt_type TEXT DEFAULT 'payment', installment_no INTEGER,
        created TEXT DEFAULT (datetime('now','localtime')))""")

    c.execute("""CREATE TABLE IF NOT EXISTS costs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cost_type TEXT NOT NULL,
        course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL,
        description TEXT NOT NULL, amount REAL NOT NULL,
        paid_amount REAL DEFAULT 0, paid_date TEXT,
        employee_id INTEGER REFERENCES employees(id) ON DELETE SET NULL,
        paid_by TEXT, note TEXT,
        created TEXT DEFAULT (datetime('now','localtime')))""")

    _run_migrations(c)
    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        c.execute("INSERT INTO users (username,password) VALUES (?,?)",
                  ("admin", hash_password("admin123")))

    if RESET_INVESTOR_AND_COST_DATA:
        c.execute("DELETE FROM costs")
        c.execute("DELETE FROM investments")
        c.execute("DELETE FROM investor_payouts")

    conn.commit(); conn.close()

def _run_migrations(c):
    for table, col, defn in [
        ("courses",  "total_fee",        "REAL DEFAULT 0"),
        ("courses",  "installment_plan", "TEXT DEFAULT '[]'"),
        ("students", "discount",         "REAL DEFAULT 0"),
        ("students", "final_amount",     "REAL DEFAULT 0"),
        ("students", "course_id",        "INTEGER"),
        ("students", "student_type",     "TEXT DEFAULT 'course'"),
        ("students", "is_active",        "INTEGER DEFAULT 1"),
        ("payments", "discount",         "REAL DEFAULT 0"),
        ("payments", "employee_id",      "INTEGER"),
        ("payments", "receipt_type",     "TEXT DEFAULT 'payment'"),
        ("payments", "installment_no",   "INTEGER"),
        ("costs",    "investor",         "TEXT"),
    ]:
        try:
            cols = [r[1] for r in c.execute(f"PRAGMA table_info({table})").fetchall()]
            if col not in cols:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {defn}")
        except Exception:
            pass
    
    # Create costs table if it doesn't exist
    try:
        c.execute("""CREATE TABLE IF NOT EXISTS costs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cost_type TEXT NOT NULL,
            course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL,
            description TEXT NOT NULL, amount REAL NOT NULL,
            paid_amount REAL DEFAULT 0, paid_date TEXT,
            employee_id INTEGER REFERENCES employees(id) ON DELETE SET NULL,
            paid_by TEXT, note TEXT, investor TEXT,
            created TEXT DEFAULT (datetime('now','localtime')))""")
    except Exception:
        pass
    
    # Create investor_payouts table for tracking manager/investor withdrawals
    try:
        c.execute("""CREATE TABLE IF NOT EXISTS investor_payouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investor_name TEXT NOT NULL,
            amount REAL NOT NULL,
            payout_date TEXT NOT NULL,
            notes TEXT,
            created TEXT DEFAULT (datetime('now','localtime')))""")
    except Exception:
        pass

    # Create cost bearers registry table
    try:
        c.execute("""CREATE TABLE IF NOT EXISTS cost_bearers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bearer_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            phone TEXT,
            notes TEXT,
            created TEXT DEFAULT (datetime('now','localtime')))""")
    except Exception:
        pass

    # Create investors registry table
    try:
        c.execute("""CREATE TABLE IF NOT EXISTS investors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investor_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            phone TEXT,
            notes TEXT,
            created TEXT DEFAULT (datetime('now','localtime')))""")
    except Exception:
        pass

    # Create permanent investments table for investor contributions
    try:
        c.execute("""CREATE TABLE IF NOT EXISTS investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investor_name TEXT NOT NULL,
            amount REAL NOT NULL,
            invest_date TEXT NOT NULL,
            notes TEXT,
            student_db_id INTEGER,
            student_name TEXT,
            burned_by TEXT,
            created TEXT DEFAULT (datetime('now','localtime')))""")
    except Exception:
        pass

    # Migrate existing investments table to add columns if missing
    try:
        existing_cols = [row[1] for row in c.execute("PRAGMA table_info(investments)").fetchall()]
        if "student_db_id" not in existing_cols:
            c.execute("ALTER TABLE investments ADD COLUMN student_db_id INTEGER")
        if "student_name" not in existing_cols:
            c.execute("ALTER TABLE investments ADD COLUMN student_name TEXT")
        if "burned_by" not in existing_cols:
            c.execute("ALTER TABLE investments ADD COLUMN burned_by TEXT")
    except Exception:
        pass

# ── Auth ─────────────────────────────────────────────────────────────────────
def hash_password(pw): return hashlib.sha256(pw.encode()).hexdigest()

def verify_login(username, password):
    conn = get_connection()
    row  = conn.execute("SELECT * FROM users WHERE username=? AND password=?",
                        (username, hash_password(password))).fetchone()
    conn.close(); return row

def change_password(username, new_pw):
    conn = get_connection()
    conn.execute("UPDATE users SET password=? WHERE username=?",
                 (hash_password(new_pw), username))
    conn.commit(); conn.close()

# ── Courses ───────────────────────────────────────────────────────────────────
def _plan_to_json(plan):
    return json.dumps(plan) if isinstance(plan, list) else (plan or "[]")

def add_course(data):
    data.setdefault("total_fee", data.get("fee", 0))
    data["fee"] = data["total_fee"]
    data["installment_plan"] = _plan_to_json(data.get("installment_plan", []))
    conn = get_connection()
    conn.execute("INSERT INTO courses (name,duration,total_fee,fee,installment_plan) VALUES (:name,:duration,:total_fee,:fee,:installment_plan)", data)
    conn.commit(); conn.close()

def update_course(cid, data):
    data.setdefault("total_fee", data.get("fee", 0))
    data["fee"] = data["total_fee"]
    data["installment_plan"] = _plan_to_json(data.get("installment_plan", []))
    data["id"] = cid; conn = get_connection()
    conn.execute("UPDATE courses SET name=:name,duration=:duration,total_fee=:total_fee,fee=:fee,installment_plan=:installment_plan WHERE id=:id", data)
    conn.commit(); conn.close()

def delete_course(cid):
    conn = get_connection(); conn.execute("DELETE FROM courses WHERE id=?", (cid,)); conn.commit(); conn.close()

def get_all_courses():
    conn = get_connection(); rows = conn.execute("SELECT * FROM courses ORDER BY name COLLATE NOCASE").fetchall(); conn.close()
    out = []
    for r in rows:
        d = dict(r)
        try: d["installment_plan"] = json.loads(d.get("installment_plan") or "[]")
        except: d["installment_plan"] = []
        out.append(d)
    return out

def get_course_by_id(cid):
    conn = get_connection(); r = conn.execute("SELECT * FROM courses WHERE id=?", (cid,)).fetchone(); conn.close()
    if not r: return None
    d = dict(r)
    try: d["installment_plan"] = json.loads(d.get("installment_plan") or "[]")
    except: d["installment_plan"] = []
    return d

def get_course_names():
    conn = get_connection(); rows = conn.execute("SELECT id,name,total_fee FROM courses ORDER BY name").fetchall(); conn.close()
    return [(r["id"], r["name"], r["total_fee"]) for r in rows]

# ── Employees ─────────────────────────────────────────────────────────────────
def add_employee(data):
    conn = get_connection(); conn.execute("INSERT INTO employees (name,role,signature_path) VALUES (:name,:role,:signature_path)", data); conn.commit(); conn.close()

def update_employee(eid, data):
    data["id"] = eid; conn = get_connection()
    conn.execute("UPDATE employees SET name=:name,role=:role,signature_path=:signature_path WHERE id=:id", data); conn.commit(); conn.close()

def delete_employee(eid):
    conn = get_connection(); conn.execute("DELETE FROM employees WHERE id=?", (eid,)); conn.commit(); conn.close()

def get_all_employees():
    conn = get_connection(); rows = conn.execute("SELECT * FROM employees ORDER BY name COLLATE NOCASE").fetchall(); conn.close(); return [dict(r) for r in rows]

def get_employee_by_id(eid):
    conn = get_connection(); r = conn.execute("SELECT * FROM employees WHERE id=?", (eid,)).fetchone(); conn.close(); return dict(r) if r else None

def get_employee_names():
    conn = get_connection(); rows = conn.execute("SELECT id,name,role FROM employees ORDER BY name").fetchall(); conn.close(); return [(r["id"],r["name"],r["role"]) for r in rows]

# ── Students ──────────────────────────────────────────────────────────────────
_STUDENT_SQL = """
    SELECT s.*,
           COALESCE(c.name,'—')              AS course_name,
           COALESCE(c.total_fee,0)           AS course_fee,
           COALESCE(c.duration,'')           AS course_duration,
           COALESCE(c.installment_plan,'[]') AS course_installment_plan,
           COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.student_id=s.id),0) AS total_paid
    FROM students s LEFT JOIN courses c ON s.course_id=c.id
"""

def _enrich(row):
    if row is None: return None
    d = dict(row)
    try: d["course_installment_plan"] = json.loads(d.get("course_installment_plan") or "[]")
    except: d["course_installment_plan"] = []
    d["total_paid"]   = float(d.get("total_paid") or 0)
    d["final_amount"] = float(d.get("final_amount") or 0)
    d["discount"]     = float(d.get("discount") or 0)
    d["student_type"] = d.get("student_type") or "course"
    d["is_active"]    = int(d.get("is_active") if d.get("is_active") is not None else 1)
    d["due_amount"]   = max(0.0, d["final_amount"] - d["total_paid"])
    return d

def get_next_student_id():
    """Generate next student ID (STU0001, STU0002, etc.)"""
    conn = get_connection()
    row = conn.execute("SELECT student_id FROM students ORDER BY CAST(SUBSTR(student_id, 4) AS INTEGER) DESC LIMIT 1").fetchone()
    conn.close()
    if row and row[0]:
        try:
            num = int(row[0][3:])  # Extract number from STU0001
            return f"STU{num+1:04d}"
        except:
            pass
    return "STU0001"

def add_student(data):
    data.setdefault("student_type", "course")
    conn = get_connection()
    conn.execute("""INSERT INTO students
        (student_id,name,course_id,student_type,phone,address,admission_date,photo_path,monthly_fee,discount,final_amount)
        VALUES (:student_id,:name,:course_id,:student_type,:phone,:address,:admission_date,:photo_path,:monthly_fee,:discount,:final_amount)""", data)
    last_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.commit(); conn.close(); return last_id

def update_student(sid, data):
    data.setdefault("student_type", "course")
    data["id"] = sid; conn = get_connection()
    conn.execute("""UPDATE students SET student_id=:student_id,name=:name,course_id=:course_id,
        student_type=:student_type,phone=:phone,address=:address,admission_date=:admission_date,photo_path=:photo_path,
        monthly_fee=:monthly_fee,discount=:discount,final_amount=:final_amount WHERE id=:id""", data)
    conn.commit(); conn.close()

def delete_student(sid):
    conn = get_connection(); conn.execute("DELETE FROM students WHERE id=?", (sid,)); conn.commit(); conn.close()

def set_student_active(sid, is_active):
    conn = get_connection()
    conn.execute("UPDATE students SET is_active=? WHERE id=?", (1 if is_active else 0, sid))
    conn.commit(); conn.close()

def get_all_students(course_id=None):
    conn = get_connection(); sql = _STUDENT_SQL + " WHERE 1=1"; params=[]
    if course_id: sql += " AND s.course_id=?"; params.append(course_id)
    sql += " ORDER BY s.name COLLATE NOCASE"
    rows = conn.execute(sql, params).fetchall(); conn.close(); return [_enrich(r) for r in rows]

def search_students(query):
    q = f"%{query}%"; conn = get_connection()
    rows = conn.execute(_STUDENT_SQL + " WHERE s.name LIKE ? OR s.student_id LIKE ? OR c.name LIKE ? ORDER BY s.name COLLATE NOCASE", (q,q,q)).fetchall()
    conn.close(); return [_enrich(r) for r in rows]

def get_student_by_id(sid):
    conn = get_connection(); r = conn.execute(_STUDENT_SQL + " WHERE s.id=?", (sid,)).fetchone(); conn.close(); return _enrich(r)

def get_student_by_student_id(student_id):
    conn = get_connection()
    # Try exact match
    r = conn.execute(_STUDENT_SQL + " WHERE s.student_id=?", (student_id,)).fetchone()
    if not r and student_id.isdigit():
        # Try with STU prefix
        r = conn.execute(_STUDENT_SQL + " WHERE s.student_id=?", ("STU" + student_id,)).fetchone()
    conn.close()
    return _enrich(r)

def get_due_students(min_due=0.01, course_id=None):
    rows = get_all_students(course_id=course_id)
    return sorted([r for r in rows if r["due_amount"] >= min_due], key=lambda r: r["due_amount"], reverse=True)

# ── Installment Plans ─────────────────────────────────────────────────────────
def save_student_installments(student_db_id, plan):
    conn = get_connection()
    conn.execute("DELETE FROM installment_plans WHERE student_id=?", (student_db_id,))
    for i, slot in enumerate(plan, 1):
        conn.execute("INSERT INTO installment_plans (student_id,installment_no,label,amount,due_date) VALUES (?,?,?,?,?)",
                     (student_db_id, i, slot.get("label",""), slot.get("amount",0), slot.get("due_date","")))
    conn.commit(); conn.close()

def get_student_installments(student_db_id):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM installment_plans WHERE student_id=? ORDER BY installment_no", (student_db_id,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def refresh_installment_status(student_db_id):
    conn = get_connection()
    slots = conn.execute("SELECT * FROM installment_plans WHERE student_id=? ORDER BY installment_no", (student_db_id,)).fetchall()
    if not slots: conn.close(); return
    total_paid = float(conn.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE student_id=?", (student_db_id,)).fetchone()[0])
    remaining = total_paid
    for slot in slots:
        slot_amt = float(slot["amount"]); paid_for = min(remaining, slot_amt); remaining -= paid_for
        status = "paid" if paid_for >= slot_amt else ("partial" if paid_for > 0 else "pending")
        conn.execute("UPDATE installment_plans SET paid_amount=?,status=?,updated=datetime('now','localtime') WHERE id=?",
                     (paid_for, status, slot["id"]))
    conn.commit(); conn.close()

# ── Payments ──────────────────────────────────────────────────────────────────
def _gen_receipt_no():
    import uuid
    return "RCP-" + datetime.now().strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:4].upper()

_PAY_SQL = """
    SELECT p.*,
           s.name AS student_name, s.student_id AS sid,
           s.student_type AS student_type,
           s.final_amount AS student_final_amount,
           s.discount AS student_discount,
           COALESCE(c.name,'—') AS course_name,
           s.phone, s.address,
           COALESCE(e.name,'') AS emp_name, COALESCE(e.role,'') AS emp_role,
           COALESCE(e.signature_path,'') AS sig_path,
           COALESCE((SELECT SUM(p2.amount) FROM payments p2 WHERE p2.student_id=s.id),0) AS student_total_paid
    FROM payments p
    JOIN students s ON p.student_id=s.id
    LEFT JOIN courses c ON s.course_id=c.id
    LEFT JOIN employees e ON p.employee_id=e.id
"""

def add_payment(data):
    data.setdefault("receipt_no",    _gen_receipt_no())
    data.setdefault("discount",      0)
    data.setdefault("employee_id",   None)
    data.setdefault("receipt_type",  "payment")
    data.setdefault("installment_no", None)
    conn = get_connection()
    conn.execute("""INSERT INTO payments (student_id,amount,discount,date,month,note,receipt_no,employee_id,receipt_type,installment_no)
        VALUES (:student_id,:amount,:discount,:date,:month,:note,:receipt_no,:employee_id,:receipt_type,:installment_no)""", data)
    conn.commit(); conn.close()
    refresh_installment_status(data["student_id"])
    return data["receipt_no"]

def delete_payment(pid):
    conn = get_connection()
    row = conn.execute("SELECT student_id FROM payments WHERE id=?", (pid,)).fetchone()
    conn.execute("DELETE FROM payments WHERE id=?", (pid,)); conn.commit(); conn.close()
    if row: refresh_installment_status(row["student_id"])

def get_payments_for_student(student_db_id):
    conn = get_connection()
    rows = conn.execute(_PAY_SQL + " WHERE p.student_id=? ORDER BY p.date DESC, p.id DESC", (student_db_id,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_all_payments(start_date=None, end_date=None, month=None, course_name=None):
    conn = get_connection(); sql = _PAY_SQL + " WHERE 1=1"; params = []
    if start_date: sql += " AND p.date>=?"; params.append(start_date)
    if end_date:   sql += " AND p.date<=?"; params.append(end_date)
    if month:      sql += " AND p.month=?"; params.append(month)
    if course_name:sql += " AND c.name=?";  params.append(course_name)
    sql += " ORDER BY p.date DESC, p.id DESC"
    rows = conn.execute(sql, params).fetchall(); conn.close(); return [dict(r) for r in rows]

# ── Costs / Expenses ───────────────────────────────────────────────────────────
def add_cost(data):
    """Add a new cost entry (course-wise or general)"""
    data.setdefault("cost_type", "general")    # "course-wise" or "general"
    data.setdefault("paid_amount", 0)
    data.setdefault("course_id", None)
    data.setdefault("paid_date", None)
    data.setdefault("note", "")
    data.setdefault("paid_by", None)
    data.setdefault("investor", None)
    conn = get_connection()
    conn.execute("""INSERT INTO costs (cost_type,course_id,description,amount,paid_amount,paid_by,paid_date,note,investor)
        VALUES (:cost_type,:course_id,:description,:amount,:paid_amount,:paid_by,:paid_date,:note,:investor)""", data)
    conn.commit(); cost_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]; conn.close(); return cost_id

def update_cost(cid, data):
    """Update a cost entry"""
    data["id"] = cid; conn = get_connection()
    conn.execute("""UPDATE costs SET cost_type=:cost_type,course_id=:course_id,description=:description,amount=:amount,
        paid_amount=:paid_amount,paid_by=:paid_by,paid_date=:paid_date,note=:note,investor=:investor WHERE id=:id""", data)
    conn.commit(); conn.close()

def delete_cost(cid):
    """Delete a cost entry"""
    conn = get_connection(); conn.execute("DELETE FROM costs WHERE id=?", (cid,)); conn.commit(); conn.close()

def get_all_costs():
    """Get all costs with course and employee details"""
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.*, COALESCE(cr.name,'—') AS course_name, COALESCE(e.name,'') AS employee_name
        FROM costs c
        LEFT JOIN courses cr ON c.course_id=cr.id
        LEFT JOIN employees e ON c.employee_id=e.id
        ORDER BY c.created DESC
    """).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_costs_by_type(cost_type):
    """Get costs filtered by type (course-wise or general)"""
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.*, COALESCE(cr.name,'—') AS course_name, COALESCE(e.name,'') AS employee_name
        FROM costs c
        LEFT JOIN courses cr ON c.course_id=cr.id
        LEFT JOIN employees e ON c.employee_id=e.id
        WHERE c.cost_type=?
        ORDER BY c.created DESC
    """, (cost_type,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_costs_for_course(course_id):
    """Get all costs for a specific course"""
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.*, COALESCE(cr.name,'—') AS course_name, COALESCE(e.name,'') AS employee_name
        FROM costs c
        LEFT JOIN courses cr ON c.course_id=cr.id
        LEFT JOIN employees e ON c.employee_id=e.id
        WHERE c.course_id=?
        ORDER BY c.created DESC
    """, (course_id,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_cost_summary():
    """Get summary of all costs"""
    conn = get_connection()
    total_costs = conn.execute("SELECT COALESCE(SUM(amount),0) FROM costs").fetchone()[0]
    total_paid = conn.execute("SELECT COALESCE(SUM(paid_amount),0) FROM costs").fetchone()[0]
    total_unpaid = conn.execute("SELECT COALESCE(SUM(amount - paid_amount),0) FROM costs").fetchone()[0]

    summary = {
        "total_costs": float(total_costs),
        "total_paid": float(total_paid),
        "total_unpaid": float(total_unpaid),
        "remaining": max(0.0, float(total_costs) - float(total_paid))
    }

    # Costs by type
    by_type = conn.execute("SELECT cost_type, SUM(amount) AS total FROM costs GROUP BY cost_type").fetchall()
    summary["by_type"] = {dict(r)["cost_type"]: float(dict(r)["total"]) for r in by_type}

    # Unpaid cost items count
    unpaid_count = conn.execute("SELECT COUNT(*) FROM costs WHERE COALESCE(paid_amount,0) < amount").fetchone()[0]
    summary["unpaid_count"] = int(unpaid_count)

    conn.close(); return summary


def get_cost_bearer_totals():
    """Get summary totals grouped by cost bearer."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT paid_by AS bearer, COUNT(*) AS cost_count,
               SUM(amount) AS total_cost,
               SUM(paid_amount) AS total_paid,
               SUM(amount - paid_amount) AS remaining
        FROM costs
        WHERE paid_by IS NOT NULL AND TRIM(paid_by) != ''
        GROUP BY paid_by
        ORDER BY total_cost DESC
    """).fetchall()
    conn.close(); return [dict(r) for r in rows]


def get_costs_by_bearer(bearer_name):
    """Get all cost entries for a specific bearer."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.*, COALESCE(cr.name,'—') AS course_name, COALESCE(e.name,'') AS employee_name
        FROM costs c
        LEFT JOIN courses cr ON c.course_id=cr.id
        LEFT JOIN employees e ON c.employee_id=e.id
        WHERE c.paid_by = ?
        ORDER BY c.created DESC
    """, (bearer_name,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_investor_wise_costs():
    """Get cost summary breakdown by investor/manager with separate payout tracking"""
    conn = get_connection()
    
    # Get investments by investor
    rows = conn.execute("""
        SELECT investor, COUNT(*) AS cost_count,
               SUM(amount) AS total_investment
        FROM costs
        WHERE investor IS NOT NULL AND investor != ''
        GROUP BY investor
        ORDER BY total_investment DESC
    """).fetchall()
    
    result = []
    for r in rows:
        r_dict = dict(r)
        investor_name = r_dict["investor"]
        total_investment = float(r_dict.get("total_investment", 0))
        cost_count = r_dict.get("cost_count", 0)
        
        # Get payouts for this investor
        payout_row = conn.execute("""
            SELECT COALESCE(SUM(amount), 0) AS total_payouts
            FROM investor_payouts
            WHERE investor_name = ?
        """, (investor_name,)).fetchone()
        
        payout_dict = dict(payout_row) if payout_row else {}
        total_paid = float(payout_dict.get("total_payouts", 0))
        remaining = total_investment - total_paid
        
        result.append({
            "investor": investor_name,
            "cost_count": cost_count,
            "total_investment": total_investment,
            "total_paid": total_paid,
            "remaining": remaining
        })
    
    conn.close()
    return result

def get_costs_by_investor(investor_name):
    """Get all costs for a specific investor"""
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.*, COALESCE(cr.name,'—') AS course_name, COALESCE(e.name,'') AS employee_name
        FROM costs c
        LEFT JOIN courses cr ON c.course_id=cr.id
        LEFT JOIN employees e ON c.employee_id=e.id
        WHERE c.investor=?
        ORDER BY c.created DESC
    """, (investor_name,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

# ── Permanent Investments ─────────────────────────────────────────────────────
def add_investment(data):
    """Record a permanent investment from a person"""
    data.setdefault("investor_name", "")
    data.setdefault("amount", 0)
    data.setdefault("invest_date", datetime.now().strftime("%Y-%m-%d"))
    data.setdefault("notes", "")
    data.setdefault("student_db_id", None)
    data.setdefault("student_name", None)
    data.setdefault("burned_by", None)
    conn = get_connection()
    conn.execute("""INSERT INTO investments (investor_name,amount,invest_date,notes,student_db_id,student_name,burned_by)
        VALUES (:investor_name,:amount,:invest_date,:notes,:student_db_id,:student_name,:burned_by)""", data)
    conn.commit(); investment_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]; conn.close(); return investment_id

def get_investment_by_id(investment_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM investments WHERE id=?", (investment_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def get_student_names_list():
    """Returns list of (id, student_id, name) for all students for dropdowns."""
    conn = get_connection()
    rows = conn.execute("SELECT id, student_id, name FROM students ORDER BY name COLLATE NOCASE").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_investment_summary():
    conn = get_connection()
    total = conn.execute("SELECT COALESCE(SUM(amount),0) FROM investments").fetchone()[0]
    investor_count = conn.execute("SELECT COUNT(DISTINCT investor_name) FROM investments").fetchone()[0]
    transaction_count = conn.execute("SELECT COUNT(*) FROM investments").fetchone()[0]
    conn.close()
    return {
        "total_invested": float(total),
        "investor_count": int(investor_count),
        "transaction_count": int(transaction_count)
    }

def get_investor_totals():
    conn = get_connection()
    rows = conn.execute("""
        SELECT investor_name, COUNT(*) AS contributions,
               SUM(amount) AS total_invested,
               MAX(invest_date) AS last_invest_date
        FROM investments
        GROUP BY investor_name
        ORDER BY total_invested DESC
    """).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_investments_by_investor(investor_name):
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM investments
        WHERE investor_name = ?
        ORDER BY invest_date DESC, id DESC
    """, (investor_name,)).fetchall()
    conn.close(); return [dict(r) for r in rows]


def get_all_investments():
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM investments
        ORDER BY invest_date DESC, id DESC
    """).fetchall()
    conn.close(); return [dict(r) for r in rows]


def get_investor_previous_total(investor_name, invest_date, investment_id):
    conn = get_connection()
    row = conn.execute("""
        SELECT COALESCE(SUM(amount),0) FROM investments
        WHERE investor_name = ?
          AND (invest_date < ? OR (invest_date = ? AND id < ?))
    """, (investor_name, invest_date, invest_date, investment_id)).fetchone()
    conn.close()
    return float(row[0] or 0)


# ── Cost Bearer Registry ──────────────────────────────────────────────────────
def _generate_bearer_id(conn):
    row = conn.execute("SELECT COUNT(*) FROM cost_bearers").fetchone()
    next_num = (row[0] or 0) + 1
    candidate = f"bearers_{next_num:03d}"
    while conn.execute("SELECT 1 FROM cost_bearers WHERE bearer_id=?", (candidate,)).fetchone():
        next_num += 1
        candidate = f"bearers_{next_num:03d}"
    return candidate

def add_cost_bearer(data):
    """Register a new cost bearer with an auto-generated bearer_id."""
    conn = get_connection()
    bearer_id = _generate_bearer_id(conn)
    conn.execute(
        "INSERT INTO cost_bearers (bearer_id, name, phone, notes) VALUES (?, ?, ?, ?)",
        (bearer_id, data.get("name", ""), data.get("phone", "") or "", data.get("notes", "") or "")
    )
    conn.commit()
    conn.close()
    return bearer_id

def get_all_cost_bearers():
    """Return all registered cost bearers ordered by name."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM cost_bearers ORDER BY name COLLATE NOCASE").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_cost_bearer_names():
    """Return list of registered cost bearer names for autocomplete."""
    conn = get_connection()
    rows = conn.execute("SELECT name FROM cost_bearers ORDER BY name COLLATE NOCASE").fetchall()
    conn.close()
    return [r[0] for r in rows]


# ── Investor Registry ─────────────────────────────────────────────────────────
def _generate_investor_id(conn):
    row = conn.execute("SELECT COUNT(*) FROM investors").fetchone()
    next_num = (row[0] or 0) + 1
    candidate = f"investor_{next_num:03d}"
    while conn.execute("SELECT 1 FROM investors WHERE investor_id=?", (candidate,)).fetchone():
        next_num += 1
        candidate = f"investor_{next_num:03d}"
    return candidate

def add_investor(data):
    """Register a new named investor with an auto-generated investor_id."""
    conn = get_connection()
    investor_id = _generate_investor_id(conn)
    conn.execute(
        "INSERT INTO investors (investor_id, name, phone, notes) VALUES (?, ?, ?, ?)",
        (investor_id, data.get("name", ""), data.get("phone", "") or "", data.get("notes", "") or "")
    )
    conn.commit()
    conn.close()
    return investor_id

def get_all_investors():
    """Return all registered investors ordered by name."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM investors ORDER BY name COLLATE NOCASE").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_investor_names():
    """Return a list of registered investor names for autocomplete."""
    conn = get_connection()
    rows = conn.execute("SELECT name FROM investors ORDER BY name COLLATE NOCASE").fetchall()
    conn.close()
    return [r[0] for r in rows]


def record_cost_payment(cost_id, paid_amount, employee_id=None, paid_by=None):
    """Record a payment for a cost"""
    conn = get_connection()
    conn.execute("UPDATE costs SET paid_amount=paid_amount+?, paid_date=datetime('now','localtime'), employee_id=?, paid_by=? WHERE id=?",
                 (paid_amount, employee_id, paid_by, cost_id))
    conn.commit(); conn.close()

# ── Investor Payouts (Withdrawals) ────────────────────────────────────────────
def add_investor_payout(investor_name, amount, payout_date=None, notes=""):
    """Record a payout/withdrawal to an investor/manager"""
    if not payout_date:
        payout_date = datetime.now().strftime("%Y-%m-%d")
    
    conn = get_connection()
    conn.execute("""INSERT INTO investor_payouts (investor_name, amount, payout_date, notes)
        VALUES (?, ?, ?, ?)""", (investor_name, amount, payout_date, notes))
    conn.commit(); payout_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]; conn.close()
    return payout_id

def get_investor_payouts(investor_name):
    """Get all payouts for a specific investor"""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM investor_payouts
        WHERE investor_name = ?
        ORDER BY payout_date DESC
    """, (investor_name,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_all_investor_payouts():
    """Get all investor payouts"""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM investor_payouts
        ORDER BY payout_date DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_investor_payout(payout_id):
    """Delete an investor payout record"""
    conn = get_connection()
    conn.execute("DELETE FROM investor_payouts WHERE id=?", (payout_id,))
    conn.commit(); conn.close()

def get_cost_by_id(cid):
    """Get a specific cost entry"""
    conn = get_connection()
    r = conn.execute("""
        SELECT c.*, COALESCE(cr.name,'—') AS course_name, COALESCE(e.name,'') AS employee_name
        FROM costs c
        LEFT JOIN courses cr ON c.course_id=cr.id
        LEFT JOIN employees e ON c.employee_id=e.id
        WHERE c.id=?
    """, (cid,)).fetchone()
    conn.close(); return dict(r) if r else None
    conn = get_connection(); sql = _PAY_SQL + " WHERE 1=1"; params = []
    if start_date: sql += " AND p.date>=?"; params.append(start_date)
    if end_date:   sql += " AND p.date<=?"; params.append(end_date)
    if month:      sql += " AND p.month=?"; params.append(month)
    if course_name:sql += " AND c.name=?";  params.append(course_name)
    sql += " ORDER BY p.date DESC, p.id DESC"
    rows = conn.execute(sql, params).fetchall(); conn.close(); return [dict(r) for r in rows]

def get_payment_by_receipt(receipt_no):
    conn = get_connection(); r = conn.execute(_PAY_SQL + " WHERE p.receipt_no=?", (receipt_no,)).fetchone(); conn.close(); return dict(r) if r else None

def get_payment_by_id(pid):
    conn = get_connection(); r = conn.execute(_PAY_SQL + " WHERE p.id=?", (pid,)).fetchone(); conn.close(); return dict(r) if r else None

def get_total_paid_for_student(sid):
    conn = get_connection(); v = conn.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE student_id=?", (sid,)).fetchone()[0]; conn.close(); return float(v)

def get_due_amount_for_student(sid):
    s = get_student_by_id(sid)
    return max(0.0, float(s["final_amount"]) - get_total_paid_for_student(sid)) if s else 0.0

# ── Dashboard / Reports ───────────────────────────────────────────────────────
def get_dashboard_stats():
    conn = get_connection()
    total_students  = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    active_students = conn.execute("SELECT COUNT(*) FROM students WHERE is_active=1").fetchone()[0]
    total_courses   = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    total_employees = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
    total_collected = float(conn.execute("SELECT COALESCE(SUM(amount),0) FROM payments").fetchone()[0])
    total_final     = float(conn.execute("SELECT COALESCE(SUM(final_amount),0) FROM students").fetchone()[0])
    total_due       = max(0.0, total_final - total_collected)
    fully_paid      = conn.execute("SELECT COUNT(*) FROM students s WHERE s.final_amount > 0 AND s.final_amount <= (SELECT COALESCE(SUM(p.amount),0) FROM payments p WHERE p.student_id=s.id)").fetchone()[0]
    conn.close()
    return {"total_students":total_students,"active_students":active_students,"total_courses":total_courses,
            "total_employees":total_employees,"total_collected":total_collected,"total_due":total_due,
            "total_final":total_final,"fully_paid":fully_paid}

def get_monthly_collection():
    conn = get_connection(); rows = conn.execute("SELECT month, SUM(amount) AS total FROM payments GROUP BY month ORDER BY month").fetchall(); conn.close(); return [dict(r) for r in rows]

def get_recent_payments(limit=10):
    conn = get_connection()
    rows = conn.execute("SELECT p.receipt_no,p.amount,p.date,p.month,s.name AS student_name FROM payments p JOIN students s ON p.student_id=s.id ORDER BY p.id DESC LIMIT ?", (limit,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_course_due_analysis():
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.name AS course_name, COUNT(s.id) AS student_count,
               COALESCE(SUM(s.final_amount),0) AS total_final,
               COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.student_id IN (SELECT id FROM students WHERE course_id=c.id)),0) AS total_paid
        FROM courses c LEFT JOIN students s ON s.course_id=c.id
        GROUP BY c.id,c.name ORDER BY total_final DESC
    """).fetchall(); conn.close()
    out = []
    for r in rows:
        d = dict(r); d["total_due"] = max(0.0, d["total_final"]-d["total_paid"]); out.append(d)
    return out
