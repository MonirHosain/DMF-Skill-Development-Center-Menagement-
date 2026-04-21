"""
panel_students.py  -  Student Management  -  DMF v3
Add/Edit/Delete, course assignment, installment plan per student,
discount+final_amount, photo, due/paid shown in profile & table.
"""
import os, shutil, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import theme, widgets as W, database as db, pdf_gen

PHOTOS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "photos")

class StudentsPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._sel_id = None; self._build()

    def _build(self):
        W.SectionHeader(self,"👩‍🎓  Students","Manage student records, courses, and fees").pack(fill="x")
        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=3); body.columnconfigure(1, weight=2); body.rowconfigure(0, weight=1)

        # ── Left: table ────────────────────────────────────────────────────
        left = W.Card(body); left.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        left.inner.rowconfigure(1, weight=1); left.inner.columnconfigure(0, weight=1)

        tb = W.Toolbar(left.inner, search_cmd=self._search, search_hint="Search by name, ID, course…")
        tb.grid(row=0, column=0, sticky="ew")
        tb.add_btn("Add Student",    self._open_add,          icon="➕")
        tb.add_btn("Edit",           self._open_edit,         icon="✏️", color=theme.ACCENT2)
        tb.add_btn("Delete",         self._delete_student,    icon="🗑",  color=theme.DANGER)
        tb.add_btn("Admission PDF",  self._gen_admission_pdf, icon="📄",  color="#7c3aed")
        tb.add_btn("Toggle Active",  self._toggle_active,     icon="🔄",  color=theme.WARNING)

        cols = ("ID","Name","Course","Phone","Admission","Course Fee","Paid","Due","Status")
        self._table = W.StyledTable(left.inner, columns=cols)
        for c,w,anch in zip(cols,[90,160,120,100,100,90,80,80,70],
                            ["center","w","w","center","center","e","e","e","center"]):
            self._table.column(c, width=w, anchor=anch)
        sb2 = ttk.Scrollbar(left.inner, orient="vertical", command=self._table.yview)
        self._table.configure(yscrollcommand=sb2.set)
        self._table.grid(row=1, column=0, sticky="nsew")
        sb2.grid(row=1, column=1, sticky="ns")
        self._table.bind("<<TreeviewSelect>>", self._on_select)
        self._table.bind("<Double-1>", lambda e: self._open_profile())

        # ── Right: profile card ────────────────────────────────────────────
        right = W.Card(body, title="Student Profile"); right.grid(row=0, column=1, sticky="nsew")
        self._profile_frame = tk.Frame(right.inner, bg=theme.CARD_BG)
        self._profile_frame.pack(fill="both", expand=True, padx=12, pady=8)
        self._show_empty_profile()
        self._load_table()

    # ── Table ─────────────────────────────────────────────────────────────
    def _load_table(self, rows=None):
        self._table.clear()
        rows = rows or db.get_all_students()
        for r in rows:
            due = r.get("due_amount", 0)
            is_active = r.get("is_active", 1)
            status_text = "Active" if is_active else "Inactive"
            tag = "paid" if due <= 0 and r["final_amount"]>0 else ("due" if due > 0 else None)
            self._table.add_row((
                r["student_id"], r["name"], r["course_name"], r["phone"] or "",
                r["admission_date"], f"৳{r['course_fee']:,.0f}",
                f"৳{r['total_paid']:,.0f}", f"৳{due:,.0f}", status_text,
            ), tag=tag)

    def _search(self, query):
        rows = db.search_students(query) if query else db.get_all_students()
        self._load_table(rows)

    # ── Profile ───────────────────────────────────────────────────────────
    def _on_select(self, event=None):
        vals = self._table.get_selected_values()
        if not vals: return
        row = db.get_student_by_student_id(str(vals[0]))
        if row: self._sel_id = row["id"]; self._show_profile(row)

    def _show_empty_profile(self):
        for w in self._profile_frame.winfo_children(): w.destroy()
        tk.Label(self._profile_frame, text="Select a student\nto view profile",
                 font=theme.FONT_BODY, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, justify="center").pack(expand=True)

    def _show_profile(self, row):
        for w in self._profile_frame.winfo_children(): w.destroy()
        sf = W.ScrollFrame(self._profile_frame, bg=theme.CARD_BG); sf.pack(fill="both", expand=True)
        f  = sf.inner

        # Photo
        photo_lbl = tk.Label(f, bg=theme.CARD_BG); photo_lbl.pack(pady=(8,4))
        self._display_photo(photo_lbl, row.get("photo_path"))

        tk.Label(f, text=row["name"], font=theme.FONT_H2, fg=theme.PRIMARY, bg=theme.CARD_BG).pack()
        tk.Label(f, text=f"ID: {row['student_id']}  |  {row['course_name']}", font=theme.FONT_SMALL,
                 fg=theme.TEXT_LIGHT, bg=theme.CARD_BG).pack(pady=(0,4))

        # Active/Inactive badge + toggle button
        is_active = row.get("is_active", 1)
        status_fr = tk.Frame(f, bg=theme.CARD_BG); status_fr.pack(pady=(0,4))
        badge_bg = theme.SUCCESS if is_active else theme.DANGER
        badge_text = "● Active" if is_active else "● Inactive"
        tk.Label(status_fr, text=badge_text, font=theme.FONT_SMALL_B, fg="white",
                 bg=badge_bg, padx=8, pady=2).pack(side="left", padx=(0,8))
        toggle_text = "Set Inactive" if is_active else "Set Active"
        toggle_color = theme.DANGER if is_active else theme.SUCCESS
        W.make_btn(status_fr, toggle_text, lambda r=row: self._toggle_active_from_profile(r),
                   color=toggle_color, small=True).pack(side="left")

        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=4)

        # Fee summary (highlighted)
        fee_fr = tk.Frame(f, bg=theme.INFO_LIGHT, padx=10, pady=8); fee_fr.pack(fill="x", pady=4)
        for lbl, val, color in [
            ("Course Fee",    f"৳{row['course_fee']:,.2f}",     theme.TEXT_DARK),
            ("Discount",      f"৳{row['discount']:,.2f}",       theme.ACCENT2),
            ("Final Amount",  f"৳{row['final_amount']:,.2f}",   theme.PRIMARY),
            ("Total Paid",    f"৳{row['total_paid']:,.2f}",     theme.SUCCESS),
            ("Due Amount",    f"৳{row['due_amount']:,.2f}",     theme.DANGER if row["due_amount"]>0 else theme.SUCCESS),
        ]:
            rw = tk.Frame(fee_fr, bg=theme.INFO_LIGHT); rw.pack(fill="x", pady=1)
            tk.Label(rw, text=lbl+":", font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.INFO_LIGHT, width=14, anchor="w").pack(side="left")
            tk.Label(rw, text=val, font=theme.FONT_SMALL_B, fg=color, bg=theme.INFO_LIGHT).pack(side="left")

        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=4)

        for lbl, val in [("Phone", row["phone"] or "—"), ("Address", row["address"] or "—"),
                          ("Admission", row["admission_date"]), ("Duration", row["course_duration"])]:
            rw = tk.Frame(f, bg=theme.CARD_BG); rw.pack(fill="x", pady=2, padx=4)
            tk.Label(rw, text=lbl+":", font=theme.FONT_SMALL, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, width=10, anchor="w").pack(side="left")
            tk.Label(rw, text=val, font=theme.FONT_SMALL_B, fg=theme.TEXT_DARK, bg=theme.CARD_BG, wraplength=170, justify="left").pack(side="left")

        # Installments
        insts = db.get_student_installments(row["id"])
        if insts:
            tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=4)
            tk.Label(f, text="Installment Plan", font=theme.FONT_SMALL_B, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w", padx=4)
            for ins in insts:
                icon  = "✔" if ins["status"]=="paid" else ("⬤" if ins["status"]=="partial" else "○")
                color = theme.SUCCESS if ins["status"]=="paid" else (theme.WARNING if ins["status"]=="partial" else theme.TEXT_HINT)
                irw   = tk.Frame(f, bg=theme.CARD_BG); irw.pack(fill="x", padx=8, pady=1)
                tk.Label(irw, text=f"{icon} {ins['label']}", font=theme.FONT_SMALL, fg=color, bg=theme.CARD_BG, width=18, anchor="w").pack(side="left")
                tk.Label(irw, text=f"৳{ins['amount']:,.0f}", font=theme.FONT_SMALL, fg=theme.TEXT_DARK, bg=theme.CARD_BG).pack(side="right")

        # Recent payments
        payments = db.get_payments_for_student(row["id"])
        if payments:
            tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=4)
            tk.Label(f, text="Recent Payments", font=theme.FONT_SMALL_B, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w", padx=4)
            for p in payments[:5]:
                prw = tk.Frame(f, bg=theme.CARD_BG); prw.pack(fill="x", padx=8, pady=1)
                tk.Label(prw, text=p["date"], font=("Segoe UI",8), fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, width=12, anchor="w").pack(side="left")
                tk.Label(prw, text=f"৳{p['amount']:,.0f}", font=("Segoe UI",9,"bold"), fg=theme.SUCCESS, bg=theme.CARD_BG).pack(side="right")

    def _display_photo(self, lbl, path):
        try:
            from PIL import Image, ImageTk, ImageOps
            img = Image.open(path).convert("RGB") if path and os.path.exists(path) else Image.new("RGB",(90,90),"#d0dde8")
            img = ImageOps.fit(img, (90,90))
            ph  = ImageTk.PhotoImage(img); lbl.configure(image=ph); lbl._img_ref = ph
        except Exception:
            lbl.configure(text="👤", font=("Segoe UI Emoji",34), fg=theme.TEXT_LIGHT)

    def _open_profile(self):
        if self._sel_id is None: return
        row = db.get_student_by_id(self._sel_id)
        if row: _ProfileDialog(self, row)

    # ── Add / Edit ────────────────────────────────────────────────────────
    def _open_add(self):
        _StudentFormDialog(self, mode="add", on_save=self._after_save)

    def _open_edit(self):
        if self._sel_id is None:
            messagebox.showwarning("No Selection","Select a student first.", parent=self); return
        row = db.get_student_by_id(self._sel_id)
        _StudentFormDialog(self, mode="edit", row=row, on_save=self._after_save)

    def _after_save(self):
        self._load_table(); self._show_empty_profile(); self._sel_id = None
        self._sb.show("Student record saved.")

    def _delete_student(self):
        if self._sel_id is None:
            messagebox.showwarning("No Selection","Select a student to delete.", parent=self); return
        row = db.get_student_by_id(self._sel_id)
        if messagebox.askyesno("Confirm Delete",f"Delete '{row['name']}'? All payments will be deleted too.", parent=self):
            db.delete_student(self._sel_id); self._sel_id = None
            self._load_table(); self._show_empty_profile()
            self._sb.show("Student deleted.", color=theme.DANGER)

    def _gen_admission_pdf(self):
        if self._sel_id is None:
            messagebox.showwarning("No Selection","Select a student first.", parent=self); return
        row   = db.get_student_by_id(self._sel_id)
        insts = db.get_student_installments(self._sel_id)
        emps  = db.get_employee_names()
        emp   = {}
        if emps:
            emp_row = db.get_employee_by_id(emps[0][0])
            emp = {"emp_name":emp_row["name"],"emp_role":emp_row["role"],"sig_path":emp_row.get("signature_path","")}
        try:
            path = pdf_gen.generate_admission_receipt(dict(row), installments=insts, employee=emp)
            if messagebox.askyesno("PDF Ready",f"Saved:\n{path}\n\nOpen?", parent=self):
                os.startfile(path)
            self._sb.show("Admission PDF generated.")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e), parent=self)

    def _toggle_active(self):
        if self._sel_id is None:
            messagebox.showwarning("No Selection", "Select a student first.", parent=self); return
        row = db.get_student_by_id(self._sel_id)
        is_active = row.get("is_active", 1)
        new_state = 0 if is_active else 1
        label = "deactivate" if is_active else "activate"
        if messagebox.askyesno("Confirm", f"Do you want to {label} '{row['name']}'?", parent=self):
            db.set_student_active(self._sel_id, new_state)
            self._load_table()
            updated = db.get_student_by_id(self._sel_id)
            self._show_profile(updated)
            self._sb.show(f"Student {'activated' if new_state else 'deactivated'}.",
                          color=theme.SUCCESS if new_state else theme.DANGER)

    def _toggle_active_from_profile(self, row):
        self._sel_id = row["id"]
        self._toggle_active()

    def refresh(self): self._load_table()


# ── Student Form Dialog ────────────────────────────────────────────────────────
class _StudentFormDialog(tk.Toplevel):
    def __init__(self, parent, mode="add", row=None, on_save=None):
        super().__init__(parent)
        self.title("Add Student" if mode=="add" else "Edit Student")
        self.resizable(False, False); self.configure(bg=theme.CARD_BG)
        self._mode = mode; self._row = row; self._on_save = on_save
        self._photo_path = (row.get("photo_path") if row else None)
        self._inst_rows  = []   # [(label_var, amount_var, frame)]
        self._build(); self.grab_set(); self._center()

    def _center(self):
        self.update_idletasks(); w,h = 560,680
        self.geometry(f"{w}x{h}+{(self.winfo_screenwidth()-w)//2}+{(self.winfo_screenheight()-h)//2}")

    def _build(self):
        tk.Label(self, text="Add Student" if self._mode=="add" else "Edit Student",
                 font=theme.FONT_TITLE, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(padx=20, pady=(16,4), anchor="w")
        tk.Frame(self, bg=theme.DIVIDER, height=1).pack(fill="x", padx=20)

        sf = W.ScrollFrame(self, bg=theme.CARD_BG); sf.pack(fill="both", expand=True, padx=4)
        f  = sf.inner

        # Basic fields
        row_data = self._row or {}
        self._flds = {}
        for lbl, key, req in [
            ("Student ID",     "student_id",     True),
            ("Full Name",      "name",           True),
            ("Phone",          "phone",          False),
            ("Address",        "address",        False),
            ("Admission Date", "admission_date", True),
        ]:
            fld = W.FormField(f, lbl, required=req); fld.pack(fill="x", padx=16, pady=3)
            if key == "student_id" and self._mode == "add":
                # Auto-generate student ID in add mode
                next_id = db.get_next_student_id()
                fld.set(next_id)
                fld.entry.config(state="readonly")  # Make read-only
            else:
                fld.set(str(row_data.get(key,"") or ""))
            self._flds[key] = fld
        self._flds["admission_date"].set(row_data.get("admission_date","") or str(date.today()))

        # Student type
        self._student_type_combo = W.FormCombo(f, "Student Type", required=True)
        self._student_type_combo.pack(fill="x", padx=16, pady=3)
        self._student_type_map = {
            "Course Based": "course",
            "Class Based (Monthly)": "class",
        }
        self._student_type_combo.set_values(list(self._student_type_map.keys()))
        self._student_type_combo.bind_change(self._on_student_type_change)
        self._student_type_combo.set("Course Based")

        # Course combo
        self._course_combo = W.FormCombo(f, "Course", required=False)
        self._course_combo.pack(fill="x", padx=16, pady=3)
        courses = db.get_course_names()
        self._course_map   = {name:(cid,fee) for cid,name,fee in courses}
        self._course_combo.set_values(["— None —"] + [n for _,n,_ in courses])
        self._course_combo.bind_change(self._on_course_change)

        # Fee fields
        fee_fr = tk.Frame(f, bg=theme.CARD_BG); fee_fr.pack(fill="x", padx=16, pady=3)
        fee_fr.columnconfigure(0, weight=1); fee_fr.columnconfigure(1, weight=1)
        self._course_fee_f = W.FormField(fee_fr, "Course Fee (৳)", required=True)
        self._course_fee_f.grid(row=0, column=0, sticky="ew", padx=(0,4))
        self._discount_f   = W.FormField(fee_fr, "Discount (৳)")
        self._discount_f.grid(row=0, column=1, sticky="ew", padx=(4,0))
        self._course_fee_f.entry.bind("<FocusOut>", lambda e: self._calc_final())
        self._discount_f.entry.bind("<FocusOut>",   lambda e: self._calc_final())

        final_fr = tk.Frame(f, bg=theme.SUCCESS_LIGHT, padx=10, pady=6); final_fr.pack(fill="x", padx=16, pady=2)
        tk.Label(final_fr, text="Final Payable Amount:", font=theme.FONT_SMALL_B, fg=theme.TEXT_DARK, bg=theme.SUCCESS_LIGHT).pack(side="left")
        self._final_lbl = tk.Label(final_fr, text="৳ 0.00", font=theme.FONT_H2, fg=theme.SUCCESS, bg=theme.SUCCESS_LIGHT)
        self._final_lbl.pack(side="right")

        # Installment plan (auto-loaded from course, editable)
        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", padx=16, pady=8)
        inst_hdr = tk.Frame(f, bg=theme.CARD_BG); inst_hdr.pack(fill="x", padx=16)
        tk.Label(inst_hdr, text="Installment Plan", font=theme.FONT_H3, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(side="left")
        W.make_btn(inst_hdr, "Add Row", self._add_inst_row, color=theme.ACCENT2, icon="➕", small=True).pack(side="right")
        tk.Label(f, text="Auto-loaded from course. You can edit amounts.", font=("Segoe UI",8),
                 fg=theme.TEXT_HINT, bg=theme.CARD_BG).pack(anchor="w", padx=16)
        self._inst_frame = tk.Frame(f, bg=theme.CARD_BG); self._inst_frame.pack(fill="x", padx=16, pady=4)
        self._inst_total_lbl = tk.Label(f, text="", font=theme.FONT_SMALL, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG)
        self._inst_total_lbl.pack(anchor="e", padx=16)

        # Photo
        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", padx=16, pady=8)
        photo_fr = tk.Frame(f, bg=theme.CARD_BG); photo_fr.pack(fill="x", padx=16, pady=3)
        tk.Label(photo_fr, text="Photo", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, width=14, anchor="w").pack(side="left")
        self._photo_lbl = tk.Label(photo_fr, text="No photo selected", font=theme.FONT_SMALL, fg=theme.TEXT_HINT, bg=theme.CARD_BG)
        self._photo_lbl.pack(side="left", expand=True, anchor="w")
        if self._photo_path: self._photo_lbl.config(text=os.path.basename(self._photo_path))
        W.make_btn(photo_fr, "Browse", self._pick_photo, color=theme.TEXT_LIGHT, icon="📷").pack(side="right")

        # Prefill edit mode
        if self._row:
            self._course_fee_f.set(str(int(self._row.get("course_fee",0) or 0)))
            self._discount_f.set(str(int(self._row.get("discount",0) or 0)))
            self._student_type_combo.set(
                "Class Based (Monthly)" if self._row.get("student_type") == "class" else "Course Based"
            )
            self._calc_final()
            course_name = self._row.get("course_name", "")
            if course_name and course_name != "—":
                self._course_combo.set(course_name)
                self._load_installments_from_student()
            else:
                self._course_combo.set("— None —")
                self._load_installments_from_course(None)

        # Buttons
        btn_fr = tk.Frame(self, bg=theme.CARD_BG, padx=20, pady=12); btn_fr.pack(fill="x")
        W.make_btn(btn_fr, "Save Student", self._save, icon="💾").pack(side="right", padx=4)
        W.make_btn(btn_fr, "Cancel", self.destroy, color=theme.TEXT_LIGHT).pack(side="right")

    def _on_student_type_change(self, event=None):
        selected = self._student_type_combo.get()
        if selected == "Class Based (Monthly)":
            self._course_combo.set("— None —")
        self._load_installments_from_course(None)

    def _on_course_change(self, event=None):
        name = self._course_combo.get()
        if name in self._course_map:
            cid, fee = self._course_map[name]
            self._course_fee_f.set(str(int(fee)))
            self._calc_final()
            self._load_installments_from_course(cid)

    def _load_installments_from_course(self, course_id):
        for _, _, fr in self._inst_rows: fr.destroy()
        self._inst_rows.clear()
        if not course_id: self._sync_inst_total(); return
        course = db.get_course_by_id(course_id)
        for inst in (course.get("installment_plan") or []):
            self._add_inst_row(inst.get("label",""), inst.get("amount",0))
        self._sync_inst_total()

    def _load_installments_from_student(self):
        for _, _, fr in self._inst_rows: fr.destroy()
        self._inst_rows.clear()
        for inst in db.get_student_installments(self._row["id"]):
            self._add_inst_row(inst["label"], inst["amount"])
        self._sync_inst_total()

    def _add_inst_row(self, label="", amount=""):
        fr = tk.Frame(self._inst_frame, bg=theme.CARD_BG); fr.pack(fill="x", pady=2)
        lv = tk.StringVar(value=str(label)); av = tk.StringVar(value=str(amount))
        idx = len(self._inst_rows)+1
        tk.Label(fr, text=f"{idx}.", font=theme.FONT_SMALL, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, width=3).pack(side="left")
        le = tk.Entry(fr, textvariable=lv, font=theme.FONT_BODY, bg=theme.INPUT_BG, relief="solid", bd=1, width=18); le.pack(side="left", ipady=4, padx=(0,4))
        if not label: le.insert(0, f"Installment {idx}")
        ae = tk.Entry(fr, textvariable=av, font=theme.FONT_BODY, bg=theme.INPUT_BG, relief="solid", bd=1, width=10); ae.pack(side="left", ipady=4)
        ae.bind("<FocusOut>", lambda e: self._sync_inst_total())
        rec = (lv, av, fr); self._inst_rows.append(rec)
        W.make_btn(fr,"✕",lambda r=rec,f=fr:(f.destroy(),self._inst_rows.remove(r),self._sync_inst_total()),color=theme.DANGER,small=True).pack(side="left", padx=(4,0))

    def _sync_inst_total(self):
        total = sum(float(av.get() or 0) for _,av,_ in self._inst_rows if av.get())
        try: final = float(self._course_fee_f.get()) - float(self._discount_f.get() or 0)
        except: final = 0
        diff = final - total
        self._inst_total_lbl.config(
            text=f"Installment total: ৳{total:,.0f}  (diff: ৳{diff:+,.0f})" if abs(diff)>0.01 else f"✔ ৳{total:,.0f} matches final amount",
            fg=theme.SUCCESS if abs(diff)<0.01 else theme.WARNING)

    def _calc_final(self):
        try:
            fee  = float(self._course_fee_f.get() or 0)
            disc = float(self._discount_f.get() or 0)
            self._final_lbl.config(text=f"৳ {max(0,fee-disc):,.2f}")
        except: self._final_lbl.config(text="৳ 0.00")

    def _pick_photo(self):
        path = filedialog.askopenfilename(title="Select Photo",
               filetypes=[("Image files","*.jpg *.jpeg *.png *.bmp")])
        if path: self._photo_path = path; self._photo_lbl.config(text=os.path.basename(path))

    def _save(self):
        for key in ["student_id","name","admission_date"]:
            if not self._flds[key].get():
                messagebox.showwarning("Missing",f"'{key.replace('_',' ').title()}' is required.", parent=self); return
        student_type = self._student_type_map.get(self._student_type_combo.get(), "course")
        if student_type == "course" and (not self._course_combo.get() or self._course_combo.get() == "— None —"):
            messagebox.showwarning("Missing","Please select a course.", parent=self); return
        try:
            course_fee = float(self._course_fee_f.get() or 0)
            discount   = float(self._discount_f.get() or 0)
            if discount < 0 or course_fee < 0: raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid","Fee/Discount must be non-negative numbers.", parent=self); return

        final_amount = max(0.0, course_fee - discount)

        # Validate installments
        plan = []
        for lv, av, _ in self._inst_rows:
            lbl = lv.get().strip()
            try: amt = float(av.get())
            except: amt = 0.0
            if amt > 0: plan.append({"label":lbl or "Installment","amount":amt})
        if plan:
            plan_total = sum(p["amount"] for p in plan)
            if abs(plan_total - final_amount) > 0.01:
                if not messagebox.askyesno("Mismatch",
                    f"Installment total (৳{plan_total:,.0f}) ≠ Final amount (৳{final_amount:,.0f}).\nSave anyway?", parent=self):
                    return

        # Copy photo
        stored_path = self._photo_path
        if self._photo_path and os.path.exists(self._photo_path):
            os.makedirs(PHOTOS_DIR, exist_ok=True)
            ext  = os.path.splitext(self._photo_path)[1]
            dest = os.path.join(PHOTOS_DIR, self._flds["student_id"].get()+ext)
            if self._photo_path != dest: shutil.copy2(self._photo_path, dest)
            stored_path = dest

        course_id = None
        name = self._course_combo.get()
        if name in self._course_map: course_id = self._course_map[name][0]

        data = {
            "student_id":     self._flds["student_id"].get(),
            "name":           self._flds["name"].get(),
            "course_id":      course_id,
            "student_type":   student_type,
            "phone":          self._flds["phone"].get(),
            "address":        self._flds["address"].get(),
            "admission_date": self._flds["admission_date"].get(),
            "photo_path":     stored_path,
            "monthly_fee":    course_fee,
            "discount":       discount,
            "final_amount":   final_amount,
        }
        try:
            if self._mode == "add":
                sid = db.add_student(data)
                if plan: db.save_student_installments(sid, plan)
            else:
                db.update_student(self._row["id"], data)
                db.save_student_installments(self._row["id"], plan)
            if self._on_save: self._on_save()
            self.destroy()
        except Exception as e:
            messagebox.showerror("Database Error", str(e), parent=self)


# ── Full Profile Dialog ────────────────────────────────────────────────────────
class _ProfileDialog(tk.Toplevel):
    def __init__(self, parent, row):
        super().__init__(parent); self.title(f"Profile – {row['name']}")
        self.configure(bg=theme.CARD_BG)
        self.update_idletasks(); w,h=480,560
        self.geometry(f"{w}x{h}+{(self.winfo_screenwidth()-w)//2}+{(self.winfo_screenheight()-h)//2}")
        self._build(row)

    def _build(self, row):
        tk.Label(self, text=row["name"], font=theme.FONT_TITLE, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(pady=(18,2))
        tk.Label(self, text=f"ID: {row['student_id']}  |  {row['course_name']}", font=theme.FONT_SMALL, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG).pack()
        tk.Frame(self, bg=theme.DIVIDER, height=1).pack(fill="x", padx=20, pady=8)

        sf = W.ScrollFrame(self, bg=theme.CARD_BG); sf.pack(fill="both", expand=True, padx=8)
        f  = sf.inner

        # Financial summary banner
        fee_fr = tk.Frame(f, bg=theme.INFO_LIGHT, padx=14, pady=10); fee_fr.pack(fill="x", pady=4)
        tk.Label(fee_fr, text="Financial Summary", font=theme.FONT_SMALL_B, fg=theme.PRIMARY, bg=theme.INFO_LIGHT).pack(anchor="w", pady=(0,4))
        for lbl, val, color in [
            ("Course Fee",   f"৳{row['course_fee']:,.2f}",   theme.TEXT_DARK),
            ("Discount",     f"৳{row['discount']:,.2f}",     theme.ACCENT2),
            ("Final Amount", f"৳{row['final_amount']:,.2f}", theme.PRIMARY),
            ("Total Paid",   f"৳{row['total_paid']:,.2f}",   theme.SUCCESS),
            ("Due Amount",   f"৳{row['due_amount']:,.2f}",   theme.DANGER if row["due_amount"]>0 else theme.SUCCESS),
        ]:
            rw = tk.Frame(fee_fr, bg=theme.INFO_LIGHT); rw.pack(fill="x", pady=1)
            tk.Label(rw, text=lbl+":", font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.INFO_LIGHT, width=14, anchor="w").pack(side="left")
            tk.Label(rw, text=val, font=theme.FONT_SMALL_B, fg=color, bg=theme.INFO_LIGHT).pack(side="left")

        # Details
        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=6)
        for lbl, val in [("Phone",row["phone"] or "—"),("Address",row["address"] or "—"),
                          ("Admission",row["admission_date"]),("Duration",row["course_duration"])]:
            rw = tk.Frame(f, bg=theme.CARD_BG); rw.pack(fill="x", pady=2)
            tk.Label(rw,text=lbl+":",font=theme.FONT_SMALL,fg=theme.TEXT_LIGHT,bg=theme.CARD_BG,width=12,anchor="w").pack(side="left")
            tk.Label(rw,text=val,font=theme.FONT_SMALL_B,fg=theme.TEXT_DARK,bg=theme.CARD_BG,wraplength=300).pack(side="left")

        # Installments
        insts = db.get_student_installments(row["id"])
        if insts:
            tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=6)
            tk.Label(f, text="Installment Plan", font=theme.FONT_H3, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w")
            tbl = W.StyledTable(f, columns=("#","Label","Amount","Paid","Status"))
            tbl.column("#",      width=30,  anchor="center")
            tbl.column("Label",  width=130, anchor="w")
            tbl.column("Amount", width=80,  anchor="e")
            tbl.column("Paid",   width=80,  anchor="e")
            tbl.column("Status", width=70,  anchor="center")
            tbl.pack(fill="x", pady=4)
            for ins in insts:
                tag = "paid" if ins["status"]=="paid" else ("due" if ins["status"]=="pending" and float(ins.get("paid_amount",0))==0 else None)
                tbl.add_row((ins["installment_no"],ins["label"],f"৳{ins['amount']:,.0f}",
                             f"৳{ins.get('paid_amount',0):,.0f}",ins["status"].title()), tag=tag)

        # Payment history
        payments = db.get_payments_for_student(row["id"])
        if payments:
            tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=6)
            tk.Label(f, text="Payment History", font=theme.FONT_H3, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w")
            tbl2 = W.StyledTable(f, columns=("Date","Month","Amount","Receipt"))
            tbl2.column("Date",    width=90, anchor="center")
            tbl2.column("Month",   width=80, anchor="center")
            tbl2.column("Amount",  width=80, anchor="e")
            tbl2.column("Receipt", width=130, anchor="center")
            tbl2.pack(fill="both", expand=True, pady=4)
            for p in payments:
                tbl2.add_row((p["date"],p["month"],f"৳{p['amount']:,.0f}",p["receipt_no"]))
