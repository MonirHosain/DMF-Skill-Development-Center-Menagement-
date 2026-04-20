"""
panel_costs.py  -  Cost Management & Calculation  -  DMF v3
Manage course-wise costs and general expenses, track who paid for them,
view cost summaries and payment history.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import theme, widgets as W, database as db, pdf_gen

COST_TYPES = ["Course-wise", "General"]

class CostsPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar
        self._sel_cost_id = None
        self._sel_cost_bearer = None
        self._current_section = "records"
        self._current_tab = "course-wise"  # Track which cost type tab is active
        self._build()

    def _build(self):
        W.SectionHeader(self, "💵  Cost Calculation", "Manage course-wise and general costs").pack(fill="x")
        
        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        # ── Left: form & stats ────────────────────────────────────────────
        left = tk.Frame(body, bg=theme.BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        form_card = W.Card(left, title="Add Cost Entry")
        form_card.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self._build_form(form_card.inner)

        stats_card = W.Card(left, title="Cost Summary")
        stats_card.grid(row=1, column=0, sticky="nsew")
        self._build_stats(stats_card.inner)

        # ── Right: table ──────────────────────────────────────────────────
        right = W.Card(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.inner.rowconfigure(2, weight=1)
        right.inner.columnconfigure(0, weight=1)

        # Tabs for cost type
        tab_frame = tk.Frame(right.inner, bg=theme.CARD_BG)
        tab_frame.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 0))
        self._tab_buttons = {}
        for i, tab_type in enumerate(["course-wise", "general", "all"]):
            btn = tk.Button(
                tab_frame,
                text=("Course-wise" if tab_type == "course-wise" else ("General" if tab_type == "general" else "All Costs")),
                font=theme.FONT_BODY_B,
                bg=theme.ACCENT if tab_type == "course-wise" else theme.BG_ALT,
                fg="white" if tab_type == "course-wise" else theme.TEXT_MID,
                relief="flat",
                padx=12,
                pady=6,
                command=lambda t=tab_type: self._switch_tab(t)
            )
            btn.pack(side="left", padx=2)
            self._tab_buttons[tab_type] = btn

        section_frame = tk.Frame(right.inner, bg=theme.CARD_BG)
        section_frame.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 0))
        self._section_buttons = {}
        for section, label in [("records", "Cost Records"), ("bearers", "Cost Bearers")]:
            btn = tk.Button(
                section_frame,
                text=label,
                font=theme.FONT_BODY_B,
                bg=theme.ACCENT if section == self._current_section else theme.BG_ALT,
                fg="white" if section == self._current_section else theme.TEXT_MID,
                relief="flat",
                padx=12,
                pady=6,
                command=lambda s=section: self._switch_section(s)
            )
            btn.pack(side="left", padx=2)
            self._section_buttons[section] = btn

        tab_frame = tk.Frame(right.inner, bg=theme.CARD_BG)
        tab_frame.grid(row=1, column=0, sticky="ew", padx=12, pady=(12, 0))
        self._tab_frame = tab_frame
        self._tab_buttons = {}
        for i, tab_type in enumerate(["course-wise", "general", "all"]):
            btn = tk.Button(
                tab_frame,
                text=("Course-wise" if tab_type == "course-wise" else ("General" if tab_type == "general" else "All Costs")),
                font=theme.FONT_BODY_B,
                bg=theme.ACCENT if tab_type == "course-wise" else theme.BG_ALT,
                fg="white" if tab_type == "course-wise" else theme.TEXT_MID,
                relief="flat",
                padx=12,
                pady=6,
                command=lambda t=tab_type: self._switch_tab(t)
            )
            btn.pack(side="left", padx=2)
            self._tab_buttons[tab_type] = btn

        tb = W.Toolbar(right.inner, search_cmd=self._filter_table, search_hint="Filter by description, bearer, or investor…")
        tb.grid(row=2, column=0, sticky="ew", padx=8, pady=(8, 4))
        tb.add_btn("Mark Paid", self._mark_paid, color=theme.SUCCESS, icon="✓")
        tb.add_btn("Receipt", self._gen_cost_receipt, color="#7c3aed", icon="📄")
        tb.add_btn("Details", self._view_cost_details, color=theme.ACCENT2, icon="👁")
        tb.add_btn("Edit", self._edit_cost, color=theme.ACCENT2, icon="✏️")

        cols = ("Type", "Description", "Course", "Investor", "Bearer", "Amount", "Paid", "Remaining", "Date")
        self._table = W.StyledTable(right.inner, columns=cols)
        self._configure_table_columns(cols, [60, 140, 120, 120, 120, 80, 80, 80, 90],
                                      anchors={"Description":"w","Course":"w","Investor":"w","Bearer":"w"})

        sb = ttk.Scrollbar(right.inner, orient="vertical", command=self._table.yview)
        self._table.configure(yscrollcommand=sb.set)
        self._table.grid(row=3, column=0, sticky="nsew", padx=8, pady=8)
        sb.grid(row=3, column=1, sticky="ns", pady=8)
        self._table.bind("<<TreeviewSelect>>", self._on_table_select)

        self._filter_query = ""
        self._load_table()

    def _build_form(self, parent):
        sf = W.ScrollFrame(parent, bg=theme.CARD_BG)
        sf.pack(fill="both", expand=True)
        f = sf.inner

        # Cost type selector
        tk.Label(f, text="Cost Type *", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID,
                 bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(12, 2))
        self._type_var = tk.StringVar(value="Course-wise")
        type_combo = ttk.Combobox(f, textvariable=self._type_var, values=COST_TYPES, state="readonly", font=theme.FONT_BODY)
        type_combo.pack(fill="x", padx=14, pady=(0, 8))
        type_combo.bind("<<ComboboxSelected>>", self._on_type_change)

        # Course selector (hidden for General)
        tk.Label(f, text="Course (for course-wise costs)", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID,
                 bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(0, 2))
        self._course_var = tk.StringVar(value="")
        self._course_combo = ttk.Combobox(f, textvariable=self._course_var, state="readonly", font=theme.FONT_BODY)
        self._course_combo.pack(fill="x", padx=14, pady=(0, 8))
        self._load_courses()

        # Description
        self._desc_field = W.FormField(f, "Description *", required=True)
        self._desc_field.pack(fill="x", padx=14, pady=4)

        # Amount
        self._amount_field = W.FormField(f, "Amount (৳) *", required=True)
        self._amount_field.pack(fill="x", padx=14, pady=4)

        # Paid amount
        tk.Label(f, text="Paid Amount (৳)", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID,
                 bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(12, 2))
        self._paid_amount_var = tk.StringVar(value="0")
        tk.Entry(f, textvariable=self._paid_amount_var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                 relief="solid", bd=1).pack(fill="x", padx=14, pady=(0, 8), ipady=4)

        # Amount borne by
        tk.Label(f, text="Amount Borne By", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID,
                 bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(0, 2))
        self._bearer_var = tk.StringVar(value="")
        tk.Entry(f, textvariable=self._bearer_var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                 relief="solid", bd=1).pack(fill="x", padx=14, pady=(0, 8), ipady=4)

        # Investor / Manager
        tk.Label(f, text="Investor / Manager", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID,
                 bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(0, 2))
        self._investor_var = tk.StringVar(value="")
        tk.Entry(f, textvariable=self._investor_var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                 relief="solid", bd=1).pack(fill="x", padx=14, pady=(0, 8), ipady=4)

        # Notes
        tk.Label(f, text="Notes", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID,
                 bg=theme.CARD_BG, anchor="w").pack(fill="x", padx=14, pady=(0, 2))
        self._note_var = tk.StringVar()
        note_entry = tk.Entry(f, textvariable=self._note_var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                              relief="solid", bd=1)
        note_entry.pack(fill="x", padx=14, pady=(0, 12), ipady=4)

        # Buttons
        btn_frame = tk.Frame(f, bg=theme.CARD_BG)
        btn_frame.pack(fill="x", padx=14, pady=(0, 12))
        W.make_btn(btn_frame, "Save Cost", self._save_cost, icon="💾", color=theme.SUCCESS).pack(side="left")
        W.make_btn(btn_frame, "Clear", self._clear_form, color=theme.TEXT_LIGHT).pack(side="left", padx=(8, 0))

        self._mode_label = tk.Label(f, text="Mode: Add New", font=theme.FONT_SMALL,
                                     fg=theme.TEXT_LIGHT, bg=theme.CARD_BG)
        self._mode_label.pack(anchor="w", padx=14, pady=(0, 8))

    def _build_stats(self, parent):
        self._stats_frame = tk.Frame(parent, bg=theme.CARD_BG)
        self._stats_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self._refresh_stats()

    def _load_courses(self):
        courses = db.get_course_names()
        course_names = [f"{c[1]} (৳{c[2]:,.0f})" for c in courses]
        self._course_combo['values'] = course_names
        self._course_map = {f"{c[1]} (৳{c[2]:,.0f})": c[0] for c in courses}

    def _load_employees(self):
        employees = db.get_employee_names()
        emp_names = [e[1] for e in employees]
        self._employee_combo['values'] = emp_names
        self._employee_map = {e[1]: e[0] for e in employees}

    def _on_type_change(self, *args):
        cost_type = self._type_var.get()
        if cost_type == "General":
            self._course_combo.set("")
            self._course_combo.config(state="disabled")
        else:
            self._course_combo.config(state="readonly")

    def _configure_table_columns(self, columns, widths, anchors=None):
        self._table.config(columns=columns)
        for col, width in zip(columns, widths):
            anchor = anchors.get(col, "center") if anchors else ("center" if col in ("Type", "Amount", "Paid", "Remaining", "Date") else "w")
            self._table.heading(col, text=col, command=lambda c=col: self._table._sort_by(c))
            self._table.column(col, width=width, anchor=anchor)

    def _switch_section(self, section):
        if self._current_section == section:
            return
        self._current_section = section
        self._sel_cost_id = None
        self._sel_cost_bearer = None

        for name, btn in self._section_buttons.items():
            btn.config(bg=theme.ACCENT if name == section else theme.BG_ALT,
                       fg="white" if name == section else theme.TEXT_MID)

        if section == "records":
            self._tab_frame.grid()
        else:
            self._tab_frame.grid_remove()

        self._load_table()
        self._sb.show(f"Switched to {section.replace('_', ' ')}.")

    def _switch_tab(self, tab_type):
        self._current_tab = tab_type
        # Update button colors
        for t, btn in self._tab_buttons.items():
            if t == tab_type:
                btn.config(bg=theme.ACCENT, fg="white")
            else:
                btn.config(bg=theme.BG_ALT, fg=theme.TEXT_MID)
        self._load_table()

    def _filter_table(self, query):
        self._filter_query = query
        self._load_table()

    def _save_cost(self):
        cost_type = self._type_var.get()
        description = self._desc_field.get().strip()
        
        if not description:
            messagebox.showwarning("Validation", "Description is required.", parent=self)
            return

        try:
            amount = float(self._amount_field.get())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Validation", "Amount must be a positive number.", parent=self)
            return

        try:
            paid_amount = float(self._paid_amount_var.get() or "0")
            if paid_amount < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Validation", "Paid amount must be non-negative.", parent=self)
            return

        course_id = None
        if cost_type == "Course-wise":
            course_sel = self._course_var.get()
            if not course_sel:
                messagebox.showwarning("Validation", "Select a course for course-wise costs.", parent=self)
                return
            course_id = self._course_map.get(course_sel)

        bearer_name = self._bearer_var.get().strip() or None
        cost_type_key = "general" if cost_type == "General" else "course-wise"
        
        data = {
            "cost_type": cost_type_key,
            "course_id": course_id,
            "description": description,
            "amount": amount,
            "paid_amount": paid_amount,
            "paid_by": bearer_name,
            "paid_date": date.today().isoformat() if paid_amount > 0 else None,
            "note": self._note_var.get().strip() or None,
            "investor": self._investor_var.get().strip() or None,
        }

        try:
            if self._sel_cost_id:
                db.update_cost(self._sel_cost_id, data)
                self._sb.show(f"Cost '{description}' updated.")
            else:
                db.add_cost(data)
                self._sb.show(f"Cost '{description}' added.")
            self._clear_form()
            self._load_table()
            self._refresh_stats()
        except Exception as e:
            messagebox.showerror("Error", f"Could not save cost:\n{e}", parent=self)

    def _mark_paid(self):
        if not self._sel_cost_id:
            messagebox.showwarning("No Selection", "Select a cost to mark as paid.", parent=self)
            return

        cost = db.get_cost_by_id(self._sel_cost_id)
        if not cost:
            return

        remaining = float(cost.get("amount", 0)) - float(cost.get("paid_amount", 0))
        if remaining <= 0:
            messagebox.showinfo("Already Paid", "This cost has already been fully paid.", parent=self)
            return

        # Create dialog to enter payment amount
        dialog = tk.Toplevel(self)
        dialog.title("Mark as Paid")
        dialog.geometry("300x150")
        dialog.transient(self)
        dialog.grab_set()

        tk.Label(dialog, text=f"Remaining: ৳{remaining:,.2f}", font=theme.FONT_BODY, fg=theme.PRIMARY).pack(pady=10)
        tk.Label(dialog, text="Payment Amount (৳):", font=theme.FONT_SMALL_B).pack(pady=(0, 5))
        
        amount_var = tk.StringVar(value=str(remaining))
        amount_entry = tk.Entry(dialog, textvariable=amount_var, font=theme.FONT_BODY, width=15)
        amount_entry.pack(pady=5, ipady=4)
        amount_entry.focus()

        def confirm():
            try:
                pay_amount = float(amount_var.get())
                if pay_amount <= 0 or pay_amount > remaining:
                    messagebox.showwarning("Invalid Amount", f"Enter amount between 0 and ৳{remaining:,.2f}", parent=dialog)
                    return
                
                db.record_cost_payment(self._sel_cost_id, pay_amount, employee_id=None, paid_by=cost.get("paid_by"))
                self._sb.show(f"Payment of ৳{pay_amount:,.2f} recorded.")
                dialog.destroy()
                self._load_table()
                self._refresh_stats()
            except ValueError:
                messagebox.showwarning("Invalid Input", "Enter a valid amount.", parent=dialog)

        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Confirm", command=confirm, bg=theme.SUCCESS, fg="white",
                  relief="flat", padx=20, pady=6, font=theme.FONT_BODY_B).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Cancel", command=dialog.destroy, bg=theme.TEXT_LIGHT,
                  relief="flat", padx=20, pady=6, font=theme.FONT_BODY_B).pack(side="left")

    def _edit_cost(self):
        if not self._sel_cost_id:
            messagebox.showwarning("No Selection", "Select a cost to edit.", parent=self)
            return

        cost = db.get_cost_by_id(self._sel_cost_id)
        if not cost:
            return

        cost_type = "Course-wise" if cost["cost_type"] == "course-wise" else "General"
        self._type_var.set(cost_type)
        self._on_type_change()

        if cost["course_id"] and cost["course_name"] != "—":
            course_display = f"{cost['course_name']}"
            # Find matching entry in combo
            for key in self._course_map:
                if cost["course_name"] in key:
                    self._course_var.set(key)
                    break

        self._desc_field.set(cost.get("description", ""))
        self._amount_field.set(str(int(cost.get("amount", 0))))
        self._paid_amount_var.set(str(int(cost.get("paid_amount", 0))))
        self._bearer_var.set(cost.get("paid_by", ""))
        self._investor_var.set(cost.get("investor", ""))
        self._note_var.set(cost.get("note", ""))
        self._mode_label.config(text=f"Mode: Editing — {cost['description']}")

    def _delete_cost(self):
        if not self._sel_cost_id:
            messagebox.showwarning("No Selection", "Select a cost to delete.", parent=self)
            return

        cost = db.get_cost_by_id(self._sel_cost_id)
        if not cost:
            return

        if messagebox.askyesno("Confirm Delete", f"Delete cost '{cost['description']}'?", parent=self):
            db.delete_cost(self._sel_cost_id)
            self._sb.show("Cost deleted.", color=theme.DANGER)
            self._clear_form()
            self._load_table()
            self._refresh_stats()

    def _on_table_select(self, event=None):
        sel = self._table.selection()
        self._sel_cost_id = None
        self._sel_cost_bearer = None
        if sel:
            selected = sel[0]
            if self._current_section == "bearers":
                self._sel_cost_bearer = selected
            else:
                try:
                    self._sel_cost_id = int(selected)
                except ValueError:
                    self._sel_cost_id = None

    def _clear_form(self):
        self._type_var.set("Course-wise")
        self._on_type_change()
        self._course_var.set("")
        self._desc_field.clear()
        self._amount_field.clear()
        self._paid_amount_var.set("0")
        self._bearer_var.set("")
        self._investor_var.set("")
        self._note_var.set("")
        self._sel_cost_id = None
        self._mode_label.config(text="Mode: Add New")

    def _refresh_stats(self):
        # Clear previous stats
        for widget in self._stats_frame.winfo_children():
            widget.destroy()

        summary = db.get_cost_summary()

        if self._current_section == "bearers" and self._sel_cost_bearer:
            bearer_costs = db.get_costs_by_bearer(self._sel_cost_bearer)
            total_cost = sum(float(cost.get("amount", 0)) for cost in bearer_costs)
            total_paid = sum(float(cost.get("paid_amount", 0)) for cost in bearer_costs)
            total_remaining = total_cost - total_paid

            tk.Label(self._stats_frame, text=f"Bearer: {self._sel_cost_bearer}",
                     font=theme.FONT_H2, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w", pady=(0,8))
            detail_rows = [
                ("Total Cost", f"৳{total_cost:,.0f}", theme.PRIMARY),
                ("Paid", f"৳{total_paid:,.0f}", theme.SUCCESS),
                ("Remaining", f"৳{total_remaining:,.0f}", theme.WARNING if total_remaining > 0 else theme.SUCCESS),
                ("Cost Entries", f"{len(bearer_costs)}", theme.ACCENT2),
            ]
            for label, value, color in detail_rows:
                row = tk.Frame(self._stats_frame, bg=theme.CARD_BG)
                row.pack(fill="x", pady=4)
                tk.Label(row, text=label, font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(side="left", expand=True)
                tk.Label(row, text=value, font=theme.FONT_BODY_B, fg=color, bg=theme.CARD_BG).pack(side="right")

            if bearer_costs:
                tk.Frame(self._stats_frame, bg=theme.DIVIDER, height=1).pack(fill="x", pady=8)
                tk.Label(self._stats_frame, text="Recent Cost Entries", font=theme.FONT_SMALL_B,
                         fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w", pady=(4, 8))
                for cost in bearer_costs[:4]:
                    amt = float(cost.get("amount", 0))
                    paid = float(cost.get("paid_amount", 0))
                    item = tk.Frame(self._stats_frame, bg=theme.CARD_BG)
                    item.pack(fill="x", pady=2)
                    tk.Label(item, text=cost.get("created", "")[:10] if cost.get("created") else "", font=theme.FONT_SMALL,
                             fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, width=12, anchor="w").pack(side="left")
                    tk.Label(item, text=cost.get("description", ""), font=theme.FONT_SMALL_B,
                             fg=theme.TEXT_DARK, bg=theme.CARD_BG).pack(side="left")
                    tk.Label(item, text=f"৳{amt-paid:,.0f} remaining", font=theme.FONT_SMALL,
                             fg=theme.TEXT_MID, bg=theme.CARD_BG).pack(side="right")
            return

        # Create main stat display
        stat_rows = [
            ("Total Costs", f"৳{summary['total_costs']:,.0f}", theme.PRIMARY),
            ("Total Paid", f"৳{summary['total_paid']:,.0f}", theme.SUCCESS),
            ("Remaining", f"৳{summary['remaining']:,.0f}", theme.WARNING if summary['remaining'] > 0 else theme.SUCCESS),
            ("Unpaid Items", f"{summary['unpaid_count']}", theme.DANGER if summary['unpaid_count'] > 0 else theme.SUCCESS),
        ]

        for label, value, color in stat_rows:
            row = tk.Frame(self._stats_frame, bg=theme.CARD_BG)
            row.pack(fill="x", pady=4)
            tk.Label(row, text=label, font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(side="left", expand=True)
            tk.Label(row, text=value, font=theme.FONT_BODY_B, fg=color, bg=theme.CARD_BG).pack(side="right")


    def _load_table(self):
        self._table.clear()

        query = self._filter_query.lower().strip()
        if self._current_section == "bearers":
            self._configure_table_columns(
                ("Bearer", "Total Cost", "Paid", "Remaining", "Entries"),
                [160, 110, 110, 110, 100],
                anchors={"Bearer":"w"}
            )
            bearers = db.get_cost_bearer_totals()
            for bearer in bearers:
                if query and query not in (bearer.get("bearer", "") or "").lower():
                    continue
                self._table.add_row((
                    bearer.get("bearer", "—") or "—",
                    f"৳{float(bearer.get('total_cost',0)):,.0f}",
                    f"৳{float(bearer.get('total_paid',0)):,.0f}",
                    f"৳{float(bearer.get('remaining',0)):,.0f}",
                    str(int(bearer.get('cost_count',0))),
                ), iid=bearer.get("bearer", ""))
        else:
            self._configure_table_columns(
                ("Type", "Description", "Course", "Investor", "Bearer", "Amount", "Paid", "Remaining", "Date"),
                [60, 140, 120, 120, 120, 80, 80, 80, 90],
                anchors={"Description":"w","Course":"w","Investor":"w","Bearer":"w"}
            )

            if self._current_tab == "course-wise":
                costs = db.get_costs_by_type("course-wise")
            elif self._current_tab == "general":
                costs = db.get_costs_by_type("general")
            else:
                costs = db.get_all_costs()

            for cost in costs:
                if query:
                    if query not in cost.get("description", "").lower() and \
                       query not in (cost.get("paid_by", "") or "").lower() and \
                       query not in (cost.get("investor", "") or "").lower() and \
                       query not in (cost.get("course_name", "") or "").lower():
                        continue

                cost_type = "Course-wise" if cost["cost_type"] == "course-wise" else "General"
                course_name = cost.get("course_name", "—")
                amount = float(cost.get("amount", 0))
                paid = float(cost.get("paid_amount", 0))
                remaining = amount - paid
                bearer = cost.get("paid_by", "—")

                self._table.add_row((
                    cost_type,
                    cost.get("description", ""),
                    course_name,
                    cost.get("investor", "—") or "—",
                    bearer if bearer else "—",
                    f"৳{amount:,.0f}",
                    f"৳{paid:,.0f}",
                    f"৳{remaining:,.0f}",
                    cost.get("created", "")[:10] if cost.get("created") else "",
                ), iid=str(cost.get("id")))

    def _view_cost_details(self):
        if self._current_section == "bearers":
            if not self._sel_cost_bearer:
                messagebox.showwarning("No Selection", "Select a cost bearer to view details.", parent=self)
                return
            bearer_name = self._sel_cost_bearer
            costs = db.get_costs_by_bearer(bearer_name)
            detail_win = tk.Toplevel(self)
            detail_win.title(f"Bearer Details — {bearer_name}")
            detail_win.geometry("840x520")
            detail_win.transient(self)
            detail_win.grab_set()

            header = tk.Frame(detail_win, bg=theme.HEADER_BG)
            header.pack(fill="x", padx=16, pady=12)
            tk.Label(header, text=bearer_name, font=theme.FONT_H2, fg=theme.HEADER_FG, bg=theme.HEADER_BG).pack(anchor="w")
            total_cost = sum(float(cost.get("amount", 0)) for cost in costs)
            total_paid = sum(float(cost.get("paid_amount", 0)) for cost in costs)
            total_remaining = total_cost - total_paid
            tk.Label(header, text=f"Total Cost: ৳{total_cost:,.0f} | Paid: ৳{total_paid:,.0f} | Remaining: ৳{total_remaining:,.0f}",
                     font=theme.FONT_BODY, fg=theme.HEADER_SUB, bg=theme.HEADER_BG).pack(anchor="w", pady=(4,0))

            body = tk.Frame(detail_win, bg=theme.BG)
            body.pack(fill="both", expand=True, padx=16, pady=8)
            body.columnconfigure(0, weight=1); body.rowconfigure(0, weight=1)

            info_frame = tk.Frame(body, bg=theme.CARD_BG)
            info_frame.pack(fill="x", pady=(0,12))
            for label, value in [
                ("Bearer", bearer_name),
                ("Total Cost", f"৳{total_cost:,.0f}"),
                ("Total Paid", f"৳{total_paid:,.0f}"),
                ("Remaining", f"৳{total_remaining:,.0f}"),
            ]:
                row = tk.Frame(info_frame, bg=theme.CARD_BG)
                row.pack(fill="x", pady=2)
                tk.Label(row, text=label + ":", font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.CARD_BG, width=14, anchor="w").pack(side="left")
                tk.Label(row, text=value, font=theme.FONT_SMALL_B, fg=theme.TEXT_DARK, bg=theme.CARD_BG).pack(side="left")

            table_frame = tk.Frame(body, bg=theme.CARD_BG)
            table_frame.pack(fill="both", expand=True)
            cost_table = W.StyledTable(table_frame, columns=("Date", "Type", "Description", "Course", "Amount", "Paid", "Remaining"))
            for col, width, anchor in [("Date", 90, "center"), ("Type", 90, "center"), ("Description", 180, "w"),
                                       ("Course", 120, "w"), ("Amount", 90, "center"), ("Paid", 90, "center"), ("Remaining", 90, "center")]:
                cost_table.column(col, width=width, anchor=anchor)
            cost_table.pack(fill="both", expand=True, padx=10, pady=4)
            for c in costs:
                amount = float(c.get("amount", 0))
                paid = float(c.get("paid_amount", 0))
                remaining = amount - paid
                cost_table.add_row((
                    c.get("created", "")[:10] if c.get("created") else "",
                    "Course-wise" if c["cost_type"] == "course-wise" else "General",
                    c.get("description", ""),
                    c.get("course_name", "—") or "—",
                    f"৳{amount:,.0f}",
                    f"৳{paid:,.0f}",
                    f"৳{remaining:,.0f}",
                ))

            tk.Button(detail_win, text="Close", command=detail_win.destroy, bg=theme.TEXT_LIGHT,
                      relief="flat", padx=18, pady=8, font=theme.FONT_BODY_B).pack(pady=12)
            return

        if not self._sel_cost_id:
            messagebox.showwarning("No Selection", "Select a cost to view details.", parent=self)
            return

        cost = db.get_cost_by_id(self._sel_cost_id)
        if not cost:
            messagebox.showerror("Not Found", "Selected cost record could not be loaded.", parent=self)
            return

        detail_win = tk.Toplevel(self)
        detail_win.title(f"Cost Details — {cost.get('description','')}")
        detail_win.geometry("520x420")
        detail_win.transient(self)
        detail_win.grab_set()

        header = tk.Frame(detail_win, bg=theme.HEADER_BG)
        header.pack(fill="x", padx=16, pady=12)
        tk.Label(header, text="Cost Details", font=theme.FONT_H2, fg=theme.HEADER_FG, bg=theme.HEADER_BG).pack(anchor="w")
        tk.Label(header, text=cost.get("description", ""), font=theme.FONT_BODY, fg=theme.HEADER_SUB, bg=theme.HEADER_BG).pack(anchor="w", pady=(4,0))

        body = tk.Frame(detail_win, bg=theme.CARD_BG)
        body.pack(fill="both", expand=True, padx=16, pady=8)

        info_rows = [
            ("Type", "Course-wise" if cost["cost_type"] == "course-wise" else "General"),
            ("Course", cost.get("course_name", "—") or "—"),
            ("Investor", cost.get("investor", "—") or "—"),
            ("Bearer", cost.get("paid_by", "—") or "—"),
            ("Amount", f"৳{float(cost.get('amount', 0)):,.2f}"),
            ("Paid", f"৳{float(cost.get('paid_amount', 0)):,.2f}"),
            ("Remaining", f"৳{float(cost.get('amount', 0) or 0) - float(cost.get('paid_amount', 0) or 0):,.2f}"),
            ("Paid Date", cost.get("paid_date", "—") or "—"),
            ("Created", cost.get("created", "—")[:10] if cost.get("created") else "—"),
            ("Note", cost.get("note", "—") or "—"),
        ]

        for label, value in info_rows:
            row = tk.Frame(body, bg=theme.CARD_BG)
            row.pack(fill="x", pady=4)
            tk.Label(row, text=label + ":", font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.CARD_BG, width=14, anchor="w").pack(side="left")
            tk.Label(row, text=value, font=theme.FONT_SMALL_B, fg=theme.TEXT_DARK, bg=theme.CARD_BG, wraplength=340, justify="left").pack(side="left")

        tk.Button(detail_win, text="Close", command=detail_win.destroy, bg=theme.TEXT_LIGHT,
                  relief="flat", padx=18, pady=8, font=theme.FONT_BODY_B).pack(pady=12)

    def _gen_cost_receipt(self):
        if self._current_section != "records":
            messagebox.showwarning("Invalid Action", "Generate receipts from Cost Records view.", parent=self)
            return
        if not self._sel_cost_id:
            messagebox.showwarning("No Selection", "Select a cost record to generate receipt.", parent=self)
            return
        cost = db.get_cost_by_id(self._sel_cost_id)
        if not cost:
            messagebox.showerror("Not Found", "Selected cost could not be loaded.", parent=self)
            return
        try:
            path = pdf_gen.generate_cost_receipt(cost)
            if messagebox.askyesno("PDF Ready", f"Saved:\n{path}\n\nOpen?", parent=self):
                import os
                os.startfile(path)
            self._sb.show("Cost receipt generated.")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e), parent=self)

    def refresh(self):
        self._load_table()
        self._refresh_stats()
        self._load_courses()
