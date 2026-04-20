# DMF Skill Development Center — Student Management System v3

## Features

### Core

- **Student Management** — Add/edit/delete with photo upload
- **Course System** — Full CRUD with installment plan builder
- **Employee & Signatures** — Upload signature images used in PDF receipts
- **Payment Recording** — Linked to installments, overpayment prevention
- **Due Management** — Track outstanding fees per student and course
- **PDF Receipts** — Professional admission + payment receipts with signature
- **Reports** — Filter by date, month, course; CSV export
- **Backup & Restore** — One-click timestamped database backups

### Due Fees System (v3)

- Formula: **Due = Final Amount − Total Paid**
- Final Amount = Course Fee − Discount
- Students color-coded: 🔴 Red = has due, 🟢 Green = fully paid
- Due Management page shows all outstanding dues with course filter
- Course-wise collection analysis with percentage

### Installment System (v3)

- Each course has a default installment plan (JSON stored in DB)
- On student admission: plan auto-loads, editable per student
- Payments can be applied to specific installments
- Installment status: ✔ Paid / ⬤ Partial / ○ Pending

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run
python main.py

# OR double-click run.bat on Windows
```

> If a local virtual environment exists, `run.bat` will use `.venv\Scripts\python.exe` automatically.

Default login: **admin / admin123**

---

## Project Structure

```
SchoolManager/
├── main.py              # Entry point & navigation
├── database.py          # All SQLite CRUD & queries
├── theme.py             # Colors, fonts, constants
├── widgets.py           # Reusable UI components
├── login.py             # Login dialog
├── pdf_gen.py           # PDF receipt generation
├── panel_dashboard.py   # Dashboard with stats & chart
├── panel_students.py    # Student management
├── panel_courses.py     # Course + installment builder
├── panel_payments.py    # Payment recording
├── panel_due.py         # Due management & analysis
├── panel_reports.py     # Reports & CSV export
├── panel_employees.py   # Employee & signature mgmt
├── panel_settings.py    # Backup/restore/password
├── data/school.db       # SQLite database (auto-created)
├── exports/             # PDF receipts
├── backups/             # Database backups
├── photos/              # Student photos
└── signatures/          # Employee signature images
```

---

## Database Schema (v3)

### `courses`

| Column           | Type        | Description                |
| ---------------- | ----------- | -------------------------- |
| id               | INTEGER PK  | Auto                       |
| name             | TEXT UNIQUE | Course name                |
| duration         | TEXT        | e.g. "6 months"            |
| total_fee        | REAL        | Full course fee            |
| fee              | REAL        | Same as total_fee (compat) |
| installment_plan | TEXT        | JSON array of installments |

### `students`

| Column         | Type        | Description           |
| -------------- | ----------- | --------------------- |
| id             | INTEGER PK  | Auto                  |
| student_id     | TEXT UNIQUE | e.g. STU001           |
| name           | TEXT        | Full name             |
| course_id      | INTEGER FK  | → courses.id          |
| phone          | TEXT        | Contact               |
| address        | TEXT        | Address               |
| admission_date | TEXT        | YYYY-MM-DD            |
| photo_path     | TEXT        | Path to photo         |
| discount       | REAL        | One-time discount     |
| final_amount   | REAL        | course_fee − discount |

### `installment_plans`

| Column         | Type       | Description           |
| -------------- | ---------- | --------------------- |
| id             | INTEGER PK | Auto                  |
| student_id     | INTEGER FK | → students.id CASCADE |
| installment_no | INTEGER    | 1, 2, 3…              |
| label          | TEXT       | "1st Installment"     |
| amount         | REAL       | Amount for this slot  |
| paid_amount    | REAL       | Auto-calculated       |
| status         | TEXT       | pending/partial/paid  |

### `payments`

| Column         | Type        | Description              |
| -------------- | ----------- | ------------------------ |
| id             | INTEGER PK  | Auto                     |
| student_id     | INTEGER FK  | → students.id CASCADE    |
| amount         | REAL        | Amount paid              |
| discount       | REAL        | Discount on this payment |
| date           | TEXT        | Payment date             |
| month          | TEXT        | Month label              |
| receipt_no     | TEXT UNIQUE | Auto-generated           |
| employee_id    | INTEGER FK  | → employees.id           |
| installment_no | INTEGER     | Which installment        |

### `employees`

| Column         | Description             |
| -------------- | ----------------------- |
| id, name, role | Basic info              |
| signature_path | Path to signature image |

---

## Building .EXE with PyInstaller

```bash
pip install pyinstaller

pyinstaller ^
  --onefile ^
  --windowed ^
  --name "DMF_School_Manager" ^
  --add-data "data;data" ^
  --add-data "exports;exports" ^
  --add-data "backups;backups" ^
  --add-data "photos;photos" ^
  --add-data "signatures;signatures" ^
  main.py
```

The `.exe` will be in the `dist/` folder.

> **Note:** After first run the `data/school.db` is created next to the .exe.

---

## Upgrade Notes (v1 → v2 → v3)

The schema migrates automatically on first run via `_run_migrations()`.
No manual SQL needed for existing databases.

| Version | What changed                                                                                                                  |
| ------- | ----------------------------------------------------------------------------------------------------------------------------- |
| v1      | Basic students + payments with "class" field                                                                                  |
| v2      | Added courses, employees, signatures, PDF receipts                                                                            |
| v3      | installment_plans table, discount/final_amount on students, installment_no on payments, due management panel, course analysis |
