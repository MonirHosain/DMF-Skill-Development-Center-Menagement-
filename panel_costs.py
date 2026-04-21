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

        # ── Left: stats only ─────────────────────────────────────────────
        left = tk.Frame(body, bg=theme.BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)

        stats_card = W.Card(left, title="Cost Summary")
        stats_card.grid(row=0, column=0, sticky="nsew")
        self._build_stats(stats_card.inner)

        # ── Right: table ──────────────────────────────────────────────────
        right = W.Card(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.inner.rowconfigure(3, weight=1)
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
        tb.add_btn("Add Cost Bearer", self._add_cost_bearer, color=theme.ACCENT2, icon="👤")
        tb.add_btn("Add Cost", self._add_cost, color=theme.SUCCESS, icon="➕")
        tb.add_btn("Edit", self._edit_cost, color=theme.ACCENT2, icon="✏️")
        tb.add_btn("Mark Paid", self._mark_paid, color=theme.SUCCESS, icon="✓")
        tb.add_btn("Receipt", self._gen_cost_receipt, color="#7c3aed", icon="📄")
        tb.add_btn("Details", self._view_cost_details, color=theme.ACCENT2, icon="👁")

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


    def _build_stats(self, parent):
        self._stats_frame = tk.Frame(parent, bg=theme.CARD_BG)
        self._stats_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self._refresh_stats()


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
        self._add_cost(prefill=cost)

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
            self._sel_cost_id = None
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

    def _add_cost_bearer(self):
        """Open dialog to register a new cost bearer with auto-generated bearer_id."""
        dialog = tk.Toplevel(self)
        dialog.title("Add Cost Bearer")
        dialog.geometry("420x360")
        dialog.minsize(360, 300)
        dialog.resizable(True, True)
        dialog.transient(self)
        dialog.grab_set()

        # Buttons pinned to bottom first so they're never hidden
        btn_bar = tk.Frame(dialog, bg=theme.BG)
        btn_bar.pack(side="bottom", fill="x", padx=18, pady=12)
        tk.Frame(dialog, bg=theme.DIVIDER, height=1).pack(side="bottom", fill="x")

        form = tk.Frame(dialog, bg=theme.BG)
        form.pack(fill="both", expand=True, padx=18, pady=(14, 4))

        def _lbl(text, required=False):
            row = tk.Frame(form, bg=theme.BG)
            row.pack(fill="x", pady=(10, 2))
            tk.Label(row, text=text, font=theme.FONT_SMALL_B, bg=theme.BG, fg=theme.TEXT_DARK).pack(side="left")
            if required:
                tk.Label(row, text=" *", font=theme.FONT_SMALL_B, bg=theme.BG, fg=theme.DANGER).pack(side="left")

        def _entry(var):
            e = tk.Entry(form, textvariable=var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                         relief="solid", bd=1)
            e.pack(fill="x", pady=(0, 2), ipady=7)
            return e

        info = tk.Frame(form, bg="#eef4ff", relief="solid", bd=1)
        info.pack(fill="x", pady=(0, 8))
        tk.Label(info, text="Bearer ID will be auto-generated  (e.g. bearers_001)",
                 font=theme.FONT_SMALL, fg=theme.ACCENT, bg="#eef4ff").pack(padx=10, pady=7, anchor="w")

        _lbl("Bearer Name", required=True)
        name_var = tk.StringVar()
        name_e = _entry(name_var)
        name_e.focus_set()

        _lbl("Phone (optional)")
        phone_var = tk.StringVar()
        _entry(phone_var)

        _lbl("Notes (optional)")
        notes_var = tk.StringVar()
        _entry(notes_var)

        tk.Label(form, text="* Required field", font=theme.FONT_SMALL,
                 fg=theme.DANGER, bg=theme.BG).pack(anchor="w", pady=(8, 0))

        def confirm():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Validation", "Bearer name is required.", parent=dialog)
                return
            bearer_id = db.add_cost_bearer({
                "name": name,
                "phone": phone_var.get().strip(),
                "notes": notes_var.get().strip(),
            })
            messagebox.showinfo("Bearer Added",
                                f"Cost bearer registered!\n\nName: {name}\nID: {bearer_id}", parent=dialog)
            self._sb.show(f"Cost bearer '{name}' registered as {bearer_id}.")
            dialog.destroy()
            self._load_table()
            self._refresh_stats()

        tk.Button(btn_bar, text="Save", command=confirm, bg=theme.SUCCESS, fg="white",
                  relief="flat", padx=28, pady=9, font=theme.FONT_BODY_B, cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(btn_bar, text="Cancel", command=dialog.destroy, bg=theme.BG_ALT, fg=theme.TEXT_DARK,
                  relief="flat", padx=28, pady=9, font=theme.FONT_BODY_B, cursor="hand2").pack(side="left")

    def _add_cost(self, prefill=None):
        """Open dialog to add a new cost, or edit an existing one (prefill=cost dict)."""
        editing = prefill is not None
        dialog = tk.Toplevel(self)
        dialog.title("Edit Cost" if editing else "Add Cost")
        dialog.geometry("460x580")
        dialog.minsize(400, 480)
        dialog.resizable(True, True)
        dialog.transient(self)
        dialog.grab_set()

        # Button bar pinned to bottom — packed first so it's never clipped
        btn_bar = tk.Frame(dialog, bg=theme.BG)
        btn_bar.pack(side="bottom", fill="x", padx=18, pady=12)
        tk.Frame(dialog, bg=theme.DIVIDER, height=1).pack(side="bottom", fill="x")

        form = tk.Frame(dialog, bg=theme.BG)
        form.pack(fill="both", expand=True, padx=18, pady=(14, 4))

        def _lbl(text, required=False):
            row = tk.Frame(form, bg=theme.BG)
            row.pack(fill="x", pady=(8, 1))
            tk.Label(row, text=text, font=theme.FONT_SMALL_B, bg=theme.BG, fg=theme.TEXT_DARK).pack(side="left")
            if required:
                tk.Label(row, text=" *", font=theme.FONT_SMALL_B, bg=theme.BG, fg=theme.DANGER).pack(side="left")

        def _entry(var):
            e = tk.Entry(form, textvariable=var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                         relief="solid", bd=1)
            e.pack(fill="x", pady=(0, 2), ipady=6)
            return e

        # Cost type
        _lbl("Cost Type", required=True)
        type_var = tk.StringVar(value=("Course-wise" if not editing else
                                       ("Course-wise" if prefill.get("cost_type") == "course-wise" else "General")))
        type_combo = ttk.Combobox(form, textvariable=type_var, values=COST_TYPES,
                                   state="readonly", font=theme.FONT_BODY)
        type_combo.pack(fill="x", pady=(0, 2))

        # Course selector
        _lbl("Course (for course-wise costs)")
        courses = db.get_course_names()
        course_map = {f"{c[1]} (৳{c[2]:,.0f})": c[0] for c in courses}
        course_var = tk.StringVar()
        course_combo = ttk.Combobox(form, textvariable=course_var, values=list(course_map.keys()),
                                     state="readonly", font=theme.FONT_BODY)
        course_combo.pack(fill="x", pady=(0, 2))

        def _on_type_change(*_):
            if type_var.get() == "General":
                course_var.set("")
                course_combo.config(state="disabled")
            else:
                course_combo.config(state="readonly")

        type_combo.bind("<<ComboboxSelected>>", _on_type_change)
        _on_type_change()

        if editing and prefill.get("cost_type") == "course-wise":
            for key in course_map:
                if prefill.get("course_name", "") in key:
                    course_var.set(key)
                    break

        # Description
        _lbl("Description", required=True)
        desc_var = tk.StringVar(value=prefill.get("description", "") if editing else "")
        _entry(desc_var)

        # Amount
        _lbl("Amount (৳)", required=True)
        amount_var = tk.StringVar(value=str(int(prefill.get("amount", 0))) if editing else "")
        _entry(amount_var)

        # Paid amount
        _lbl("Paid Amount (৳)")
        paid_var = tk.StringVar(value=str(int(prefill.get("paid_amount", 0))) if editing else "0")
        _entry(paid_var)

        # ── Cost Bearer with autocomplete (required) ──────────────────────────
        _lbl("Cost Bearer", required=True)
        bearer_names = db.get_cost_bearer_names()
        bearer_var = tk.StringVar(value=prefill.get("paid_by", "") or "" if editing else "")
        bearer_entry = tk.Entry(form, textvariable=bearer_var, font=theme.FONT_BODY,
                                bg=theme.INPUT_BG, relief="solid", bd=1)
        bearer_entry.pack(fill="x", pady=(0, 2), ipady=6)

        _ac_win = [None]

        def _hide_ac(*_):
            if _ac_win[0]:
                try:
                    _ac_win[0].destroy()
                except Exception:
                    pass
                _ac_win[0] = None

        def _show_ac(matches):
            _hide_ac()
            if not matches:
                return
            win = tk.Toplevel(dialog)
            win.wm_overrideredirect(True)
            win.wm_attributes("-topmost", True)
            bearer_entry.update_idletasks()
            x = bearer_entry.winfo_rootx()
            y = bearer_entry.winfo_rooty() + bearer_entry.winfo_height()
            w = bearer_entry.winfo_width()
            win.geometry(f"{w}x{min(len(matches) * 26, 150)}+{x}+{y}")
            lb = tk.Listbox(win, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                            fg=theme.TEXT_DARK, selectbackground=theme.ACCENT,
                            selectforeground="white", relief="solid", bd=1,
                            activestyle="none")
            lb.pack(fill="both", expand=True)
            for m in matches:
                lb.insert("end", m)

            def _pick(event=None):
                sel = lb.curselection()
                if sel:
                    bearer_var.set(lb.get(sel[0]))
                    _hide_ac()
                    bearer_entry.icursor("end")

            lb.bind("<ButtonRelease-1>", _pick)
            lb.bind("<Return>", _pick)
            _ac_win[0] = win

        def _on_bearer_change(*_):
            q = bearer_var.get().strip().lower()
            _show_ac([n for n in bearer_names if q in n.lower()]) if q else _hide_ac()

        bearer_var.trace_add("write", _on_bearer_change)
        bearer_entry.bind("<Escape>", _hide_ac)
        bearer_entry.bind("<FocusOut>", lambda e: dialog.after(180, _hide_ac))
        dialog.bind("<Destroy>", _hide_ac)

        # Notes
        _lbl("Notes (optional)")
        note_var = tk.StringVar(value=prefill.get("note", "") or "" if editing else "")
        _entry(note_var)

        tk.Label(form, text="* Required fields", font=theme.FONT_SMALL,
                 fg=theme.DANGER, bg=theme.BG).pack(anchor="w", pady=(8, 0))

        def confirm():
            _hide_ac()
            description = desc_var.get().strip()
            if not description:
                messagebox.showwarning("Validation", "Description is required.", parent=dialog)
                return
            try:
                amount = float(amount_var.get())
                if amount <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Validation", "Amount must be a positive number.", parent=dialog)
                return
            try:
                paid_amount = float(paid_var.get() or "0")
                if paid_amount < 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Validation", "Paid amount must be non-negative.", parent=dialog)
                return
            bearer = bearer_var.get().strip()
            if not bearer:
                messagebox.showwarning("Validation", "Cost Bearer is required.", parent=dialog)
                return

            cost_type_val = type_var.get()
            course_id = None
            if cost_type_val == "Course-wise":
                if not course_var.get():
                    messagebox.showwarning("Validation", "Select a course for course-wise costs.", parent=dialog)
                    return
                course_id = course_map.get(course_var.get())

            data = {
                "cost_type": "general" if cost_type_val == "General" else "course-wise",
                "course_id": course_id,
                "description": description,
                "amount": amount,
                "paid_amount": paid_amount,
                "paid_by": bearer,
                "paid_date": date.today().isoformat() if paid_amount > 0 else None,
                "note": note_var.get().strip() or None,
                "investor": prefill.get("investor") if editing else None,
            }

            try:
                if editing:
                    db.update_cost(self._sel_cost_id, data)
                    self._sb.show(f"Cost '{description}' updated.")
                else:
                    db.add_cost(data)
                    self._sb.show(f"Cost '{description}' added.")
                dialog.destroy()
                self._load_table()
                self._refresh_stats()
            except Exception as e:
                messagebox.showerror("Error", f"Could not save cost:\n{e}", parent=dialog)

        tk.Button(btn_bar, text="Save", command=confirm, bg=theme.SUCCESS, fg="white",
                  relief="flat", padx=28, pady=9, font=theme.FONT_BODY_B, cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(btn_bar, text="Cancel", command=dialog.destroy, bg=theme.BG_ALT, fg=theme.TEXT_DARK,
                  relief="flat", padx=28, pady=9, font=theme.FONT_BODY_B, cursor="hand2").pack(side="left")

    def refresh(self):
        self._load_table()
        self._refresh_stats()
