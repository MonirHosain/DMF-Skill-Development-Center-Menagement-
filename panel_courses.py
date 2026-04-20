"""
panel_courses.py  -  Course Management with Installment Plan Builder  -  v3
Courses have: name, duration, total_fee, and a JSON installment plan.
"""
import json, tkinter as tk
from tkinter import ttk, messagebox
import theme, widgets as W, database as db

class CoursesPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._sel_id = None
        self._inst_rows = []   # list of (label_var, amount_var, frame)
        self._build()

    def _build(self):
        W.SectionHeader(self, "📚  Course Management", "Courses & installment plans").pack(fill="x")
        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=2); body.columnconfigure(1, weight=3); body.rowconfigure(0, weight=1)

        # ── Left: form ────────────────────────────────────────────────────
        form_card = W.Card(body, title="Course Details"); form_card.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        self._build_form(form_card.inner)

        # ── Right: table ──────────────────────────────────────────────────
        tbl_card = W.Card(body); tbl_card.grid(row=0, column=1, sticky="nsew")
        tbl_card.inner.rowconfigure(1, weight=1); tbl_card.inner.columnconfigure(0, weight=1)
        tb = W.Toolbar(tbl_card.inner, search_cmd=self._search, search_hint="Search courses…")
        tb.grid(row=0, column=0, sticky="ew")
        tb.add_btn("Edit",   self._edit,   color=theme.ACCENT2, icon="✏️")
        tb.add_btn("Delete", self._delete, color=theme.DANGER,  icon="🗑")
        cols = ("#","Course Name","Duration","Total Fee","Installments","Students")
        self._table = W.StyledTable(tbl_card.inner, columns=cols)
        for c,w in zip(cols,[40,170,110,100,90,70]):
            self._table.column(c, width=w, anchor="center" if c!="Course Name" else "w")
        sb2 = ttk.Scrollbar(tbl_card.inner, orient="vertical", command=self._table.yview)
        self._table.configure(yscrollcommand=sb2.set)
        self._table.grid(row=1, column=0, sticky="nsew", padx=(8,0), pady=8)
        sb2.grid(row=1, column=1, sticky="ns", pady=8)
        self._table.bind("<<TreeviewSelect>>", self._on_select)
        self._load_table()

    def _build_form(self, parent):
        # Scrollable inner area
        sf = W.ScrollFrame(parent, bg=theme.CARD_BG); sf.pack(fill="both", expand=True)
        f  = sf.inner

        self._name_f = W.FormField(f, "Course Name", required=True); self._name_f.pack(fill="x", padx=14, pady=4)
        self._dur_f  = W.FormField(f, "Duration (e.g. 3 months)", required=True); self._dur_f.pack(fill="x", padx=14, pady=4)
        self._fee_f  = W.FormField(f, "Total Course Fee (৳)", required=True); self._fee_f.pack(fill="x", padx=14, pady=4)
        self._fee_f.entry.bind("<FocusOut>", lambda e: self._sync_installment_total())

        # Installment plan builder
        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", padx=14, pady=8)
        hdr2 = tk.Frame(f, bg=theme.CARD_BG); hdr2.pack(fill="x", padx=14)
        tk.Label(hdr2, text="Installment Plan", font=theme.FONT_H3, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(side="left")
        W.make_btn(hdr2, "Add Row", self._add_inst_row, color=theme.ACCENT2, icon="➕", small=True).pack(side="right")
        tk.Label(f, text="Leave empty for no installment plan.", font=("Segoe UI",8),
                 fg=theme.TEXT_HINT, bg=theme.CARD_BG).pack(anchor="w", padx=14)

        self._inst_container = tk.Frame(f, bg=theme.CARD_BG); self._inst_container.pack(fill="x", padx=14, pady=4)
        self._total_lbl = tk.Label(f, text="", font=theme.FONT_SMALL_B, fg=theme.ACCENT2, bg=theme.CARD_BG)
        self._total_lbl.pack(anchor="e", padx=14)

        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", padx=14, pady=8)
        btn_fr = tk.Frame(f, bg=theme.CARD_BG); btn_fr.pack(fill="x", padx=14, pady=(0,12))
        W.make_btn(btn_fr, "Save Course", self._save, icon="💾", color=theme.SUCCESS).pack(side="left")
        W.make_btn(btn_fr, "Clear",       self._clear, color=theme.TEXT_LIGHT).pack(side="left", padx=(8,0))
        self._mode_lbl = tk.Label(f, text="Mode: Add New", font=theme.FONT_SMALL,
                                   fg=theme.TEXT_LIGHT, bg=theme.CARD_BG)
        self._mode_lbl.pack(anchor="w", padx=14, pady=(0,8))

    def _add_inst_row(self, label="", amount=""):
        row_fr = tk.Frame(self._inst_container, bg=theme.CARD_BG); row_fr.pack(fill="x", pady=2)
        lv = tk.StringVar(value=label); av = tk.StringVar(value=str(amount))
        idx = len(self._inst_rows)+1
        tk.Label(row_fr, text=f"{idx}.", font=theme.FONT_SMALL, fg=theme.TEXT_LIGHT,
                 bg=theme.CARD_BG, width=3).pack(side="left")
        le = tk.Entry(row_fr, textvariable=lv, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                      relief="solid", bd=1, width=16); le.pack(side="left", ipady=4, padx=(0,4))
        le.insert(0, label or f"Installment {idx}")
        ae = tk.Entry(row_fr, textvariable=av, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                      relief="solid", bd=1, width=10); ae.pack(side="left", ipady=4)
        ae.bind("<FocusOut>", lambda e: self._sync_installment_total())
        def remove(fr=row_fr, r=(lv,av,row_fr)):
            fr.destroy(); self._inst_rows.remove(r); self._reindex_rows(); self._sync_installment_total()
        W.make_btn(row_fr, "✕", remove, color=theme.DANGER, small=True).pack(side="left", padx=(4,0))
        record = (lv, av, row_fr); self._inst_rows.append(record)
        self._sync_installment_total()

    def _reindex_rows(self):
        for i, (lv, av, fr) in enumerate(self._inst_rows, 1):
            for w in fr.winfo_children():
                if isinstance(w, tk.Label) and w.cget("width")==3:
                    w.config(text=f"{i}.")

    def _sync_installment_total(self):
        total = 0.0
        for lv, av, fr in self._inst_rows:
            try: total += float(av.get()); 
            except: pass
        try: course_fee = float(self._fee_f.get())
        except: course_fee = 0.0
        diff = course_fee - total
        if abs(diff) < 0.01:
            self._total_lbl.config(text=f"✔ Installment total: ৳{total:,.0f} = Course fee", fg=theme.SUCCESS)
        else:
            self._total_lbl.config(text=f"Installment total: ৳{total:,.0f}  (diff: ৳{diff:+,.0f} from course fee)", fg=theme.WARNING)

    def _get_plan(self):
        plan = []
        for lv, av, fr in self._inst_rows:
            lbl = lv.get().strip() or f"Installment {len(plan)+1}"
            try: amt = float(av.get())
            except: amt = 0.0
            if amt > 0: plan.append({"label": lbl, "amount": amt})
        return plan

    def _save(self):
        name = self._name_f.get(); dur = self._dur_f.get()
        if not name: messagebox.showwarning("Validation","Course Name is required.", parent=self); return
        if not dur:  messagebox.showwarning("Validation","Duration is required.", parent=self); return
        try:
            fee = float(self._fee_f.get()) if self._fee_f.get() else 0.0
            if fee < 0: raise ValueError
        except ValueError:
            messagebox.showwarning("Validation","Fee must be a non-negative number.", parent=self); return
        plan = self._get_plan()
        if plan:
            plan_total = sum(p["amount"] for p in plan)
            if abs(plan_total - fee) > 0.01:
                if not messagebox.askyesno("Mismatch",
                    f"Installment total (৳{plan_total:,.0f}) ≠ Course fee (৳{fee:,.0f}).\nSave anyway?", parent=self):
                    return
        data = {"name":name,"duration":dur,"total_fee":fee,"installment_plan":plan}
        try:
            if self._sel_id: db.update_course(self._sel_id, data); self._sb.show(f"Course '{name}' updated.")
            else:            db.add_course(data);                   self._sb.show(f"Course '{name}' added.")
            self._clear(); self._load_table()
        except Exception as e:
            messagebox.showerror("Error", f"Could not save:\n{e}", parent=self)

    def _edit(self):
        vals = self._table.get_selected_values()
        if not vals: messagebox.showwarning("No Selection","Select a course to edit.", parent=self); return
        r = db.get_course_by_id(self._sel_id)
        if not r: return
        self._name_f.set(r["name"]); self._dur_f.set(r["duration"]); self._fee_f.set(str(int(r["total_fee"])))
        # Clear and rebuild installment rows
        for _, _, fr in self._inst_rows: fr.destroy()
        self._inst_rows.clear()
        for inst in (r.get("installment_plan") or []):
            self._add_inst_row(inst.get("label",""), inst.get("amount",0))
        self._mode_lbl.config(text=f"Mode: Editing — {r['name']}")
        self._sync_installment_total()

    def _delete(self):
        vals = self._table.get_selected_values()
        if not vals: messagebox.showwarning("No Selection","Select a course to delete.", parent=self); return
        name = vals[1]
        if messagebox.askyesno("Confirm Delete", f"Delete course '{name}'?\nStudents will be unlinked.", parent=self):
            db.delete_course(self._sel_id); self._clear(); self._load_table()
            self._sb.show(f"Course '{name}' deleted.", color=theme.DANGER)

    def _on_select(self, event=None):
        vals = self._table.get_selected_values()
        if vals:
            for r in db.get_all_courses():
                if r["name"] == vals[1]: self._sel_id = r["id"]; break

    def _clear(self):
        self._name_f.clear(); self._dur_f.clear(); self._fee_f.clear()
        for _, _, fr in self._inst_rows: fr.destroy()
        self._inst_rows.clear(); self._sel_id = None
        self._mode_lbl.config(text="Mode: Add New"); self._total_lbl.config(text="")

    def _search(self, query):  self._load_table(query)

    def _load_table(self, query=""):
        self._table.clear()
        conn = db.get_connection()
        for i, r in enumerate(db.get_all_courses(), 1):
            if query and query.lower() not in r["name"].lower(): continue
            count = conn.execute("SELECT COUNT(*) FROM students WHERE course_id=?", (r["id"],)).fetchone()[0]
            plan  = r.get("installment_plan") or []
            self._table.add_row((i, r["name"], r["duration"], f"৳{r['total_fee']:,.0f}", len(plan), count))
        conn.close()

    def refresh(self): self._load_table()
