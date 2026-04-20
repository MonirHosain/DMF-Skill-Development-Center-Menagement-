"""
panel_reports.py  -  Reports & Analytics  -  DMF v3
Date/month/course filters, payment history, due report, CSV export.
"""
import csv, os, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import theme, widgets as W, database as db

MONTHS = ["January","February","March","April","May","June",
          "July","August","September","October","November","December"]

class ReportsPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._current_rows = []
        self._build()

    def _build(self):
        W.SectionHeader(self,"📋  Reports","Filter, analyze and export data").pack(fill="x")
        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=1); body.rowconfigure(1, weight=1)

        # ── Filters ───────────────────────────────────────────────────────
        fc = W.Card(body, title="Filters & Export"); fc.grid(row=0, column=0, sticky="ew", pady=(0,10))
        frow = tk.Frame(fc, bg=theme.CARD_BG, padx=12, pady=10); frow.pack(fill="x")

        for lbl, attr, w_ in [("From (YYYY-MM-DD)","_from_var",14),("To (YYYY-MM-DD)","_to_var",14)]:
            tk.Label(frow, text=lbl+":", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG).pack(side="left", padx=(0,4))
            var = tk.StringVar(); setattr(self, attr, var)
            tk.Entry(frow, textvariable=var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                     relief="solid", bd=1, width=w_).pack(side="left", padx=(0,14), ipady=3)

        tk.Label(frow, text="Month:", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG).pack(side="left")
        self._month_var = tk.StringVar(value="All")
        ttk.Combobox(frow, textvariable=self._month_var, values=["All"]+MONTHS,
                     font=theme.FONT_BODY, state="readonly", width=12).pack(side="left", padx=(4,14))

        tk.Label(frow, text="Course:", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG).pack(side="left")
        self._course_var = tk.StringVar(value="All")
        self._course_cb = ttk.Combobox(frow, textvariable=self._course_var, font=theme.FONT_BODY, state="readonly", width=16)
        self._course_cb.pack(side="left", padx=(4,14))

        W.make_btn(frow, "Apply",      self._run,         icon="🔍").pack(side="left", padx=3)
        W.make_btn(frow, "Clear",      self._clear,       color=theme.TEXT_LIGHT).pack(side="left", padx=2)
        W.make_btn(frow, "Export CSV", self._export_csv,  color=theme.ACCENT2, icon="📥").pack(side="right", padx=3)

        # ── Summary stats ─────────────────────────────────────────────────
        self._summary_fr = tk.Frame(body, bg=theme.BG); self._summary_fr.grid(row=1, column=0, sticky="ew")
        self._stat_row   = tk.Frame(self._summary_fr, bg=theme.BG); self._stat_row.pack(fill="x", pady=(0,8))
        for i in range(3): self._stat_row.columnconfigure(i, weight=1, uniform="rs")
        self._s_count = W.StatCard(self._stat_row,"Records Found","—","📄",theme.ACCENT)
        self._s_count.grid(row=0,column=0,sticky="ew",padx=(0,6))
        self._s_total = W.StatCard(self._stat_row,"Total Collected","—","💰",theme.SUCCESS)
        self._s_total.grid(row=0,column=1,sticky="ew",padx=3)
        self._s_avg   = W.StatCard(self._stat_row,"Average Payment","—","📊",theme.ACCENT2)
        self._s_avg.grid(row=0,column=2,sticky="ew",padx=(6,0))

        # ── Payments table ────────────────────────────────────────────────
        tbl_card = W.Card(self._summary_fr); tbl_card.pack(fill="both", expand=True)
        tbl_card.pack_propagate(True)
        cols = ("Receipt No.","Student","Course","Month","Amount","Date","Note")
        self._table = W.StyledTable(tbl_card.inner, columns=cols)
        for c,w in zip(cols,[130,150,120,90,90,100,120]):
            self._table.column(c, width=w, anchor="center" if c not in ("Student","Course","Note") else "w")
        sb2 = ttk.Scrollbar(tbl_card.inner, orient="vertical", command=self._table.yview)
        self._table.configure(yscrollcommand=sb2.set)
        self._table.pack(side="left", fill="both", expand=True, padx=(8,0), pady=8)
        sb2.pack(side="right", fill="y", pady=8)

        self._run()

    def _run(self):
        start  = self._from_var.get().strip() or None
        end    = self._to_var.get().strip() or None
        month  = self._month_var.get() if self._month_var.get()!="All" else None
        course = self._course_var.get() if self._course_var.get()!="All" else None
        self._current_rows = db.get_all_payments(start_date=start, end_date=end,
                                                   month=month, course_name=course)
        self._table.clear()
        for r in self._current_rows:
            self._table.add_row((r["receipt_no"],r["student_name"],r["course_name"],
                                  r["month"],f"৳{r['amount']:,.0f}",r["date"],r.get("note","") or ""))
        total = sum(r["amount"] for r in self._current_rows)
        count = len(self._current_rows)
        avg   = total/count if count else 0
        self._s_count.update_value(count)
        self._s_total.update_value(f"৳{total:,.2f}")
        self._s_avg.update_value(f"৳{avg:,.2f}")

    def _clear(self):
        self._from_var.set(""); self._to_var.set("")
        self._month_var.set("All"); self._course_var.set("All"); self._run()

    def _export_csv(self):
        if not self._current_rows:
            messagebox.showinfo("No Data","No data to export.", parent=self); return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
               filetypes=[("CSV","*.csv")], initialfile=f"report_{date.today()}.csv")
        if not path: return
        with open(path,"w",newline="",encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["Receipt No.","Student Name","Student ID","Course","Month","Amount","Date","Note"])
            for r in self._current_rows:
                w.writerow([r["receipt_no"],r["student_name"],r["sid"],r["course_name"],
                             r["month"],r["amount"],r["date"],r.get("note","") or ""])
        self._sb.show(f"Exported {len(self._current_rows)} records.")
        if messagebox.askyesno("Exported",f"Saved:\n{path}\n\nOpen?", parent=self):
            os.startfile(path)

    def refresh(self):
        courses = db.get_all_courses()
        self._course_cb["values"] = ["All"] + [c["name"] for c in courses]
        self._run()
