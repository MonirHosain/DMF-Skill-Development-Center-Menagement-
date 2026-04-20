"""
panel_due.py  -  Due Management  -  DMF v3
Shows students with outstanding dues. Color-coded table.
Filters by course, min due amount. Course-wise analysis chart.
"""
import csv, os, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import theme, widgets as W, database as db

class DuePanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._build()

    def _build(self):
        W.SectionHeader(self,"⚠️  Due Management","Track and manage outstanding fees").pack(fill="x")
        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=1); body.rowconfigure(1, weight=1)

        # ── Summary stats ─────────────────────────────────────────────────
        stats_row = tk.Frame(body, bg=theme.BG); stats_row.grid(row=0, column=0, sticky="ew", pady=(0,10))
        for i in range(4): stats_row.columnconfigure(i, weight=1, uniform="ds")
        self._cards = {}
        defs = [("due_students","Students with Due","👤",theme.DANGER),
                ("total_due","Total Due (৳)","💸",theme.WARNING),
                ("total_final","Total Expected (৳)","📋",theme.PRIMARY),
                ("collection_pct","Collection %","📊",theme.SUCCESS)]
        for i,(key,lbl,icon,color) in enumerate(defs):
            c = W.StatCard(stats_row, lbl, "—", icon=icon, color=color)
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i==0 else 5,5 if i<3 else 0))
            self._cards[key] = c

        # ── Tabs: student list | course analysis ──────────────────────────
        nb = ttk.Notebook(body); nb.grid(row=1, column=0, sticky="nsew")

        # Tab 1: Due students list
        tab1 = tk.Frame(nb, bg=theme.BG); nb.add(tab1, text="  👩‍🎓  Due Students List  ")
        tab1.rowconfigure(1, weight=1); tab1.columnconfigure(0, weight=1)
        self._build_student_tab(tab1)

        # Tab 2: Course analysis
        tab2 = tk.Frame(nb, bg=theme.BG); nb.add(tab2, text="  📚  Course-wise Analysis  ")
        tab2.rowconfigure(0, weight=1); tab2.columnconfigure(0, weight=1)
        self._build_course_tab(tab2)

        self.refresh()

    def _build_student_tab(self, parent):
        # Filter bar
        fb = tk.Frame(parent, bg=theme.CARD_BG, padx=12, pady=8,
                      highlightthickness=1, highlightbackground=theme.CARD_BORDER)
        fb.grid(row=0, column=0, sticky="ew", pady=(0,8))

        tk.Label(fb, text="Filter by Course:", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG).pack(side="left")
        self._course_var = tk.StringVar(value="All Courses")
        self._course_filter = ttk.Combobox(fb, textvariable=self._course_var, font=theme.FONT_BODY,
                                            state="readonly", width=20)
        self._course_filter.pack(side="left", padx=(6,16))
        self._course_filter.bind("<<ComboboxSelected>>", lambda e: self._apply_filters())

        tk.Label(fb, text="Min Due (৳):", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG).pack(side="left")
        self._min_due_var = tk.StringVar(value="1")
        tk.Entry(fb, textvariable=self._min_due_var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                 relief="solid", bd=1, width=10).pack(side="left", padx=(6,16), ipady=3)

        W.make_btn(fb, "Apply Filters", self._apply_filters, icon="🔍").pack(side="left", padx=4)
        W.make_btn(fb, "Show All",      self._show_all,      color=theme.TEXT_LIGHT).pack(side="left")
        W.make_btn(fb, "Export CSV",    self._export_csv,    color=theme.ACCENT2, icon="📥").pack(side="right")

        # Table
        tbl_card = W.Card(parent); tbl_card.grid(row=1, column=0, sticky="nsew")
        tbl_card.inner.rowconfigure(0, weight=1); tbl_card.inner.columnconfigure(0, weight=1)
        cols = ("Student ID","Name","Course","Course Fee","Discount","Final Amount","Total Paid","Due Amount","Status")
        self._due_table = W.StyledTable(tbl_card.inner, columns=cols)
        for c,w in zip(cols,[90,160,130,90,70,90,80,90,70]):
            self._due_table.column(c, width=w, anchor="center" if c not in ("Name","Course") else "w")
        sb2 = ttk.Scrollbar(tbl_card.inner, orient="vertical", command=self._due_table.yview)
        self._due_table.configure(yscrollcommand=sb2.set)
        self._due_table.grid(row=0, column=0, sticky="nsew", padx=(8,0), pady=8)
        sb2.grid(row=0, column=1, sticky="ns", pady=8)

    def _build_course_tab(self, parent):
        tbl_card = W.Card(parent, title="Due by Course"); tbl_card.grid(row=0, column=0, sticky="nsew")
        tbl_card.inner.rowconfigure(0, weight=1); tbl_card.inner.columnconfigure(0, weight=1)
        cols = ("Course","Students","Total Expected","Total Paid","Total Due","Collection %")
        self._course_tbl = W.StyledTable(tbl_card.inner, columns=cols)
        for c,w in zip(cols,[180,80,120,100,100,90]):
            self._course_tbl.column(c, width=w, anchor="center" if c!="Course" else "w")
        sb3 = ttk.Scrollbar(tbl_card.inner, orient="vertical", command=self._course_tbl.yview)
        self._course_tbl.configure(yscrollcommand=sb3.set)
        self._course_tbl.grid(row=0, column=0, sticky="nsew", padx=(8,0), pady=8)
        sb3.grid(row=0, column=1, sticky="ns", pady=8)

    # ── Data loading ──────────────────────────────────────────────────────

    def _apply_filters(self):
        course_name = self._course_var.get()
        course_id   = self._course_id_map.get(course_name)
        try:    min_due = float(self._min_due_var.get() or 1)
        except: min_due = 1
        rows = db.get_due_students(min_due=min_due, course_id=course_id)
        self._load_student_table(rows)

    def _show_all(self):
        self._course_var.set("All Courses"); self._min_due_var.set("1"); self._apply_filters()

    def _load_student_table(self, rows):
        self._due_table.clear()
        self._current_rows = rows
        for r in rows:
            due    = r["due_amount"]
            status = "Fully Paid" if due <= 0 else ("High Due" if due > r["final_amount"]*0.5 else "Partial Due")
            tag    = "paid" if due <= 0 else "due"
            self._due_table.add_row((
                r["student_id"], r["name"], r["course_name"],
                f"৳{r['course_fee']:,.0f}", f"৳{r['discount']:,.0f}",
                f"৳{r['final_amount']:,.0f}", f"৳{r['total_paid']:,.0f}",
                f"৳{due:,.0f}", status,
            ), tag=tag)

    def _load_course_table(self):
        self._course_tbl.clear()
        for r in db.get_course_due_analysis():
            pct = (r["total_paid"]/r["total_final"]*100) if r["total_final"]>0 else 0
            tag = "paid" if r["total_due"]<=0 else ("due" if pct < 50 else None)
            self._course_tbl.add_row((
                r["course_name"], r["student_count"],
                f"৳{r['total_final']:,.0f}", f"৳{r['total_paid']:,.0f}",
                f"৳{r['total_due']:,.0f}", f"{pct:.1f}%",
            ), tag=tag)

    def _export_csv(self):
        rows = getattr(self, "_current_rows", [])
        if not rows: messagebox.showinfo("No Data","No data to export.", parent=self); return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
               filetypes=[("CSV","*.csv")], initialfile=f"due_report_{date.today()}.csv")
        if not path: return
        with open(path,"w",newline="",encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["Student ID","Name","Course","Course Fee","Discount","Final Amount","Total Paid","Due Amount"])
            for r in rows:
                w.writerow([r["student_id"],r["name"],r["course_name"],r["course_fee"],
                             r["discount"],r["final_amount"],r["total_paid"],r["due_amount"]])
        self._sb.show(f"Exported {len(rows)} records.")
        if messagebox.askyesno("Exported",f"Saved:\n{path}\n\nOpen?", parent=self):
            os.startfile(path)

    def refresh(self):
        # Reload course filter
        courses = db.get_all_courses()
        self._course_id_map = {"All Courses": None}
        for c in courses: self._course_id_map[c["name"]] = c["id"]
        self._course_filter["values"] = list(self._course_id_map.keys())

        # Load due students
        try: min_due = float(self._min_due_var.get() or 1)
        except: min_due = 1
        due_rows = db.get_due_students(min_due=min_due)
        self._load_student_table(due_rows)
        self._load_course_table()

        # Update summary stats
        stats       = db.get_dashboard_stats()
        total_due   = stats["total_due"]
        total_final = stats["total_final"]
        pct         = (stats["total_collected"]/total_final*100) if total_final>0 else 0
        self._cards["due_students"].update_value(len(due_rows))
        self._cards["total_due"].update_value(f"৳{total_due:,.0f}")
        self._cards["total_final"].update_value(f"৳{total_final:,.0f}")
        self._cards["collection_pct"].update_value(f"{pct:.1f}%")
