"""
panel_payments.py  -  Payment Management  -  DMF v3
Record payments, shows due/installment status, prevents overpayment,
generates PDF receipts with employee signature.
"""
import os, tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import theme, widgets as W, database as db, pdf_gen

MONTHS = ["January","February","March","April","May","June",
          "July","August","September","October","November","December"]

class PaymentsPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._sel_pay_id = None
        self._found_student = None    # enriched student dict
        self._build()

    def _build(self):
        W.SectionHeader(self,"💰  Payments","Record fee payments and view history").pack(fill="x")
        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=1); body.columnconfigure(1, weight=2); body.rowconfigure(0, weight=1)

        # ── Left: form ────────────────────────────────────────────────────
        form_card = W.Card(body, title="Record New Payment")
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        self._build_form(form_card.inner)

        # ── Right: table ──────────────────────────────────────────────────
        tbl_card = W.Card(body); tbl_card.grid(row=0, column=1, sticky="nsew")
        tbl_card.inner.rowconfigure(1, weight=1); tbl_card.inner.columnconfigure(0, weight=1)

        tb = W.Toolbar(tbl_card.inner, search_cmd=self._filter_table, search_hint="Filter by name or ID…")
        tb.grid(row=0, column=0, sticky="ew")
        tb.add_btn("Receipt PDF", self._gen_pdf,    color="#7c3aed", icon="📄")
        tb.add_btn("Delete",      self._delete_pay, color=theme.DANGER, icon="🗑")

        cols = ("Receipt No.","Student","Course","Inst#","Amount","Date","Month","Note")
        self._table = W.StyledTable(tbl_card.inner, columns=cols)
        for c,w in zip(cols,[125,140,110,50,80,90,90,100]):
            self._table.column(c, width=w, anchor="center" if c not in ("Student","Course","Note") else "w")
        sb2 = ttk.Scrollbar(tbl_card.inner, orient="vertical", command=self._table.yview)
        self._table.configure(yscrollcommand=sb2.set)
        self._table.grid(row=1, column=0, sticky="nsew", padx=(8,0), pady=8)
        sb2.grid(row=1, column=1, sticky="ns", pady=8)
        self._table.bind("<<TreeviewSelect>>", self._on_select)
        self._filter_query = ""
        self._load_table()

    def _build_form(self, parent):
        sf = W.ScrollFrame(parent, bg=theme.CARD_BG); sf.pack(fill="both", expand=True)
        f  = sf.inner

        # Student lookup
        tk.Label(f, text="Student ID *", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(12,2))
        sid_row = tk.Frame(f, bg=theme.CARD_BG); sid_row.pack(fill="x", padx=14, pady=(0,4))
        self._sid_var = tk.StringVar()
        tk.Entry(sid_row, textvariable=self._sid_var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                 relief="solid", bd=1).pack(side="left", fill="x", expand=True, ipady=4)
        W.make_btn(sid_row, "Find", self._lookup, icon="🔍", color=theme.ACCENT2).pack(side="left", padx=(6,0))

        self._student_info = tk.Label(f, text="", font=theme.FONT_SMALL, fg=theme.ACCENT, bg=theme.CARD_BG, anchor="w", wraplength=250)
        self._student_info.pack(fill="x", padx=14, pady=(0,2))

        # Due info box
        self._due_fr = tk.Frame(f, bg=theme.WARNING_LIGHT); self._due_fr.pack(fill="x", padx=14, pady=2)
        self._due_lbl = tk.Label(self._due_fr, text="", font=theme.FONT_SMALL_B, fg=theme.WARNING, bg=theme.WARNING_LIGHT, anchor="w")
        self._due_lbl.pack(fill="x", padx=8, pady=4)
        self._due_fr.pack_forget()

        # Installment selector
        self._inst_frame = tk.Frame(f, bg=theme.CARD_BG); self._inst_frame.pack(fill="x", padx=14, pady=2)
        self._inst_frame.pack_forget()
        tk.Label(self._inst_frame, text="Apply to Installment", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", pady=(0,2))
        self._inst_var = tk.StringVar(value="— Manual (no specific installment) —")
        self._inst_combo = ttk.Combobox(self._inst_frame, textvariable=self._inst_var, font=theme.FONT_BODY, state="readonly")
        self._inst_combo.pack(fill="x")
        self._inst_combo.bind("<<ComboboxSelected>>", self._on_inst_select)

        # Amount
        tk.Label(f, text="Amount (৳) *", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(10,2))
        self._amount_var = tk.StringVar()
        self._amount_entry = tk.Entry(f, textvariable=self._amount_var, font=theme.FONT_BODY,
                                       bg=theme.INPUT_BG, relief="solid", bd=1)
        self._amount_entry.pack(fill="x", padx=14, ipady=4)

        # Date
        tk.Label(f, text="Date *", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(8,2))
        self._date_var = tk.StringVar(value=str(date.today()))
        tk.Entry(f, textvariable=self._date_var, font=theme.FONT_BODY, bg=theme.INPUT_BG, relief="solid", bd=1).pack(fill="x", padx=14, ipady=4)

        # Month
        tk.Label(f, text="Payment Month *", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(8,2))
        self._month_var = tk.StringVar(value=MONTHS[date.today().month-1])
        ttk.Combobox(f, textvariable=self._month_var, values=MONTHS, font=theme.FONT_BODY, state="readonly").pack(fill="x", padx=14, pady=(0,4))

        # Employee
        tk.Label(f, text="Authorized By", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(8,2))
        self._emp_var = tk.StringVar(value="— None —")
        self._emp_combo = ttk.Combobox(f, textvariable=self._emp_var, font=theme.FONT_BODY, state="readonly")
        self._emp_combo.pack(fill="x", padx=14, pady=(0,4))
        self._reload_employees()

        # Note
        tk.Label(f, text="Note", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(8,2))
        self._note_var = tk.StringVar()
        tk.Entry(f, textvariable=self._note_var, font=theme.FONT_BODY, bg=theme.INPUT_BG, relief="solid", bd=1).pack(fill="x", padx=14, ipady=4)

        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", padx=14, pady=10)
        W.make_btn(f, "Record Payment", self._add_payment, icon="✔", color=theme.SUCCESS).pack(fill="x", padx=14, pady=(0,12))

    def _reload_employees(self):
        emps = db.get_employee_names()
        self._emp_map = {f"{n} ({r})": eid for eid,n,r in emps}
        self._emp_combo["values"] = ["— None —"] + list(self._emp_map.keys())

    def _lookup(self):
        sid = self._sid_var.get().strip()
        if not sid: messagebox.showwarning("Input","Enter a Student ID.", parent=self); return
        row = db.get_student_by_student_id(sid)
        if row:
            self._found_student = row
            display_name = row['course_name'] if row.get('student_type') != 'class' else 'Monthly Class'
            self._student_info.config(
                text=f"✔  {row['name']}  |  {display_name}", fg=theme.SUCCESS)
            fee_label = "Monthly Fee" if row.get('student_type') == 'class' else "Course Fee"
            self._due_lbl.config(
                text=f"{fee_label}: ৳{row['course_fee']:,.0f}  |  Discount: ৳{row['discount']:,.0f}  |  Final: ৳{row['final_amount']:,.0f}\n"
                     f"Total Paid: ৳{row['total_paid']:,.0f}  |  Due: ৳{row['due_amount']:,.0f}",
                fg=theme.DANGER if row["due_amount"]>0 else theme.SUCCESS)
            self._due_fr.pack(fill="x", padx=14, pady=2)
            # Load installments
            insts = db.get_student_installments(row["id"])
            if insts:
                options = ["— Manual (no specific installment) —"]
                self._inst_options = [None]
                for ins in insts:
                    status_icon = "✔" if ins["status"]=="paid" else ("⬤" if ins["status"]=="partial" else "○")
                    remaining   = float(ins["amount"]) - float(ins.get("paid_amount",0))
                    options.append(f"{status_icon} #{ins['installment_no']} {ins['label']} — ৳{remaining:,.0f} remaining")
                    self._inst_options.append(ins)
                self._inst_combo["values"] = options
                self._inst_var.set(options[0])
                self._inst_frame.pack(fill="x", padx=14, pady=2)
            else:
                self._inst_frame.pack_forget()
                self._inst_options = [None]
            # Pre-fill amount if due exists
            if row["due_amount"] > 0 and not self._amount_var.get():
                self._amount_var.set(str(int(row["due_amount"])))
        else:
            self._found_student = None
            self._student_info.config(text="✖  Student not found", fg=theme.DANGER)
            self._due_fr.pack_forget(); self._inst_frame.pack_forget()

    def _on_inst_select(self, event=None):
        idx = self._inst_combo.current()
        if idx <= 0 or not hasattr(self,"_inst_options"): return
        ins = self._inst_options[idx]
        if ins:
            remaining = float(ins["amount"]) - float(ins.get("paid_amount",0))
            self._amount_var.set(str(int(remaining)))

    def _add_payment(self):
        if not self._found_student:
            messagebox.showwarning("No Student","Find a student first.", parent=self); return
        try:
            amount = float(self._amount_var.get())
            if amount <= 0: raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid","Enter a valid positive amount.", parent=self); return
        if not self._date_var.get():
            messagebox.showwarning("Missing","Date is required.", parent=self); return

        # Overpayment check
        due = self._found_student.get("due_amount", 0)
        if due > 0 and amount > due + 0.01:
            if not messagebox.askyesno("Overpayment Warning",
                f"Amount ৳{amount:,.0f} exceeds remaining due ৳{due:,.0f}.\nContinue?", parent=self):
                return

        # Installment assignment
        inst_no = None
        if hasattr(self,"_inst_options") and self._inst_combo.current() > 0:
            ins = self._inst_options[self._inst_combo.current()]
            if ins: inst_no = ins["installment_no"]

        # Employee
        emp_key = self._emp_var.get()
        emp_id  = self._emp_map.get(emp_key) if emp_key != "— None —" else None

        data = {
            "student_id":    self._found_student["id"],
            "amount":        amount,
            "date":          self._date_var.get(),
            "month":         self._month_var.get(),
            "note":          self._note_var.get(),
            "employee_id":   emp_id,
            "installment_no": inst_no,
        }
        rno = db.add_payment(data)
        self._sb.show(f"Payment recorded. Receipt: {rno}")
        # Refresh student info in form
        refreshed = db.get_student_by_student_id(self._found_student["student_id"])
        if refreshed:
            self._found_student = refreshed
            self._due_lbl.config(
                text=f"Course Fee: ৳{refreshed['course_fee']:,.0f}  |  Discount: ৳{refreshed['discount']:,.0f}  |  Final: ৳{refreshed['final_amount']:,.0f}\n"
                     f"Total Paid: ৳{refreshed['total_paid']:,.0f}  |  Due: ৳{refreshed['due_amount']:,.0f}",
                fg=theme.SUCCESS if refreshed["due_amount"]==0 else theme.DANGER)
        self._amount_var.set(""); self._note_var.set("")
        self._load_table()

    def _on_select(self, event=None):
        vals = self._table.get_selected_values()
        if vals: self._sel_pay_id = vals[0]

    def _delete_pay(self):
        if not self._sel_pay_id:
            messagebox.showwarning("No Selection","Select a payment to delete.", parent=self); return
        if messagebox.askyesno("Confirm","Delete this payment record?", parent=self):
            row = db.get_payment_by_receipt(str(self._sel_pay_id))
            if row: db.delete_payment(row["id"])
            self._sel_pay_id = None; self._load_table()
            self._sb.show("Payment deleted.", color=theme.DANGER)

    def _gen_pdf(self):
        if not self._sel_pay_id:
            messagebox.showwarning("No Selection","Select a payment first.", parent=self); return
        row = db.get_payment_by_receipt(str(self._sel_pay_id))
        if not row: return
        emp = {"emp_name":row["emp_name"],"emp_role":row["emp_role"],"sig_path":row["sig_path"]}
        try:
            path = pdf_gen.generate_payment_receipt(dict(row), dict(row), employee=emp)
            if messagebox.askyesno("PDF Ready",f"Saved:\n{path}\n\nOpen?", parent=self):
                os.startfile(path)
            self._sb.show("Receipt PDF generated.")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e), parent=self)

    def _filter_table(self, query):
        self._filter_query = query; self._load_table()

    def _load_table(self):
        self._table.clear()
        q = self._filter_query if hasattr(self,"_filter_query") else ""
        for r in db.get_all_payments():
            if q and q.lower() not in (r["student_name"] or "").lower() \
               and q.lower() not in (r["sid"] or "").lower(): continue
            inst_no = str(r.get("installment_no") or "—")
            self._table.add_row((r["receipt_no"],r["student_name"],r["course_name"],
                                  inst_no,f"৳{r['amount']:,.0f}",r["date"],r["month"],r.get("note","") or ""))

    def refresh(self):
        self._reload_employees(); self._load_table()
