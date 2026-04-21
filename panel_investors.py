"""
panel_investors.py  -  Investor Management & Tracking  -  DMF v3
Track manager/investor investments, view breakdown of who invested what,
calculate profit distribution and withdrawal history.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import theme, widgets as W, database as db, pdf_gen

class InvestorsPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar
        self._sel_investor = None
        self._sel_investment_id = None
        self._current_section = "summary"
        self._build()

    def _build(self):
        W.SectionHeader(self, "💼  Permanent Investments", "Track ongoing investor contributions and totals.").pack(fill="x")
        
        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        # ── Left: Summary & Stats ──────────────────────────────────────────
        left = tk.Frame(body, bg=theme.BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        summary_card = W.Card(left, title="Investment Summary")
        summary_card.grid(row=0, column=0, sticky="nsew")
        self._summary_frame = tk.Frame(summary_card.inner, bg=theme.CARD_BG)
        self._summary_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self._refresh_summary()

        profile_card = W.Card(left, title="Investor Profile")
        profile_card.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        self._profile_frame = tk.Frame(profile_card.inner, bg=theme.CARD_BG)
        self._profile_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self._show_empty_profile()

        # ── Right: Investment Table ────────────────────────────────────────
        right = W.Card(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.inner.rowconfigure(2, weight=1)
        right.inner.columnconfigure(0, weight=1)

        section_frame = tk.Frame(right.inner, bg=theme.CARD_BG)
        section_frame.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 0))
        self._section_buttons = {}
        for section, label in [("summary", "Investor Summary"), ("records", "Investment Records")]:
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

        tb = W.Toolbar(right.inner, search_cmd=self._filter_table, search_hint="Filter by investor name…")
        tb.grid(row=1, column=0, sticky="ew", padx=8, pady=(8, 4))
        tb.add_btn("Add Investor", self._add_investor, color=theme.ACCENT2, icon="👤")
        tb.add_btn("Add Investment", self._add_investment, color=theme.SUCCESS, icon="➕")
        tb.add_btn("Receipt PDF", self._gen_pdf, color="#7c3aed", icon="📄")
        tb.add_btn("View Profile", self._view_profile, color=theme.ACCENT2, icon="👤")
        tb.add_btn("View Details", self._view_details, color=theme.ACCENT2, icon="👁")
        tb.add_btn("Refresh", self._refresh_all, color=theme.ACCENT, icon="🔄")

        summary_cols = ("Investor", "Total Invested", "Contributions", "Latest Investment")
        self._summary_table = W.StyledTable(right.inner, columns=summary_cols)
        for c, w in zip(summary_cols, [180, 140, 110, 140]):
            anch = "center" if c != "Investor" else "w"
            self._summary_table.column(c, width=w, anchor=anch)

        self._summary_scroll = ttk.Scrollbar(right.inner, orient="vertical", command=self._summary_table.yview)
        self._summary_table.configure(yscrollcommand=self._summary_scroll.set)
        self._summary_table.grid(row=2, column=0, sticky="nsew", padx=8, pady=8)
        self._summary_scroll.grid(row=2, column=1, sticky="ns", pady=8)
        self._summary_table.bind("<<TreeviewSelect>>", self._on_select)

        record_cols = ("Date", "Investor", "Amount", "Burned by", "Notes")
        self._records_table = W.StyledTable(right.inner, columns=record_cols)
        for c, w in zip(record_cols, [100, 160, 100, 140, 180]):
            anch = "center" if c in ("Date", "Amount") else "w"
            self._records_table.column(c, width=w, anchor=anch)

        self._records_scroll = ttk.Scrollbar(right.inner, orient="vertical", command=self._records_table.yview)
        self._records_table.configure(yscrollcommand=self._records_scroll.set)
        self._records_table.grid(row=2, column=0, sticky="nsew", padx=8, pady=8)
        self._records_scroll.grid(row=2, column=1, sticky="ns", pady=8)
        self._records_table.bind("<<TreeviewSelect>>", self._on_select)
        self._records_table.grid_remove()
        self._records_scroll.grid_remove()

        self._filter_query = ""
        self._load_table()

    def _refresh_summary(self):
        """Update the investment summary statistics"""
        for widget in self._summary_frame.winfo_children():
            widget.destroy()

        summary = db.get_investment_summary()
        investor_totals = db.get_investor_totals()
        
        if not investor_totals:
            tk.Label(self._summary_frame, text="No permanent investments recorded yet",
                     font=theme.FONT_BODY, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG).pack(pady=20)
            return

        header_stats = [
            ("Total Invested", f"৳{summary['total_invested']:,.0f}", theme.PRIMARY),
            ("Investor Count", f"{summary['investor_count']}", theme.ACCENT2),
            ("Contributions", f"{summary['transaction_count']}", theme.SUCCESS),
        ]

        for label, value, color in header_stats:
            row = tk.Frame(self._summary_frame, bg=theme.CARD_BG)
            row.pack(fill="x", pady=4)
            tk.Label(row, text=label, font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(side="left", expand=True)
            tk.Label(row, text=value, font=theme.FONT_BODY_B, fg=color, bg=theme.CARD_BG).pack(side="right")

        ttk.Separator(self._summary_frame, orient="horizontal").pack(fill="x", pady=8)

        tk.Label(self._summary_frame, text="Investor Breakdown", font=theme.FONT_SMALL_B,
                 fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w", pady=(4, 8))

        for inv in investor_totals:
            inv_name = inv.get("investor_name", "Unknown")
            total = float(inv.get("total_invested", 0))
            contributions = int(inv.get("contributions", 0))
            last_date = inv.get("last_invest_date", "—")

            inv_frame = tk.Frame(self._summary_frame, bg=theme.BG_ALT, relief="solid", bd=1)
            inv_frame.pack(fill="x", pady=3, padx=2)
            content_frame = tk.Frame(inv_frame, bg=theme.BG_ALT)
            content_frame.pack(fill="both", expand=True, padx=8, pady=6)

            tk.Label(content_frame, text=inv_name, font=theme.FONT_BODY_B,
                     fg=theme.TEXT_DARK, bg=theme.BG_ALT, anchor="w").pack(anchor="w")
            tk.Label(content_frame, text=f"Total: ৳{total:,.0f} | Contributions: {contributions} | Last: {last_date}",
                     font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.BG_ALT).pack(anchor="w")

    def _filter_table(self, query):
        self._filter_query = query
        self._load_table()

    def _switch_section(self, section):
        if self._current_section == section:
            return
        self._current_section = section
        self._sel_investment_id = None
        for name, btn in self._section_buttons.items():
            btn.config(bg=theme.ACCENT if name == section else theme.BG_ALT,
                       fg="white" if name == section else theme.TEXT_MID)
        if section == "summary":
            self._summary_table.grid()
            self._summary_scroll.grid()
            self._records_table.grid_remove()
            self._records_scroll.grid_remove()
        else:
            self._summary_table.grid_remove()
            self._summary_scroll.grid_remove()
            self._records_table.grid()
            self._records_scroll.grid()
        self._load_table()
        self._sb.show(f"Switched to {section.replace('_', ' ')} view.")

    def _show_empty_profile(self):
        for widget in self._profile_frame.winfo_children():
            widget.destroy()
        tk.Label(self._profile_frame, text="Select an investor to view profile details",
                 font=theme.FONT_BODY, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, justify="center").pack(expand=True)

    def _load_profile(self):
        if not self._sel_investor:
            self._show_empty_profile()
            return

        for widget in self._profile_frame.winfo_children():
            widget.destroy()

        investments = db.get_investments_by_investor(self._sel_investor)
        payouts = db.get_investor_payouts(self._sel_investor)
        total_invested = sum(float(inv.get("amount", 0)) for inv in investments)
        total_paid_out = sum(float(p.get("amount", 0)) for p in payouts)
        contributions = len(investments)
        last_date = investments[0]["invest_date"] if investments else "—"
        remaining = total_invested - total_paid_out

        tk.Label(self._profile_frame, text=self._sel_investor, font=theme.FONT_H3,
                 fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w")

        summary_rows = [
            ("Total Invested", f"৳{total_invested:,.0f}", theme.PRIMARY),
            ("Contributions", str(contributions), theme.ACCENT2),
            ("Latest Investment", last_date, theme.SUCCESS),
            ("Payouts", f"৳{total_paid_out:,.0f}", theme.DANGER),
            ("Remaining", f"৳{remaining:,.0f}", theme.WARNING if remaining > 0 else theme.SUCCESS),
        ]

        for label, value, color in summary_rows:
            row = tk.Frame(self._profile_frame, bg=theme.CARD_BG)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label+":", font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.CARD_BG, width=14, anchor="w").pack(side="left")
            tk.Label(row, text=value, font=theme.FONT_SMALL_B, fg=color, bg=theme.CARD_BG).pack(side="left")

        if investments:
            tk.Frame(self._profile_frame, bg=theme.DIVIDER, height=1).pack(fill="x", pady=8)
            tk.Label(self._profile_frame, text="Recent Investments", font=theme.FONT_SMALL_B,
                     fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w")
            for inv in investments[:4]:
                item = tk.Frame(self._profile_frame, bg=theme.CARD_BG)
                item.pack(fill="x", padx=6, pady=1)
                tk.Label(item, text=inv["invest_date"], font=theme.FONT_SMALL,
                         fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, width=12, anchor="w").pack(side="left")
                tk.Label(item, text=f"৳{float(inv['amount']):,.0f}", font=theme.FONT_SMALL_B,
                         fg=theme.SUCCESS, bg=theme.CARD_BG).pack(side="left")
                tk.Label(item, text=inv.get("notes", ""), font=theme.FONT_SMALL,
                         fg=theme.TEXT_DARK, bg=theme.CARD_BG).pack(side="left", padx=(8,0))

        if payouts:
            tk.Frame(self._profile_frame, bg=theme.DIVIDER, height=1).pack(fill="x", pady=8)
            tk.Label(self._profile_frame, text="Recent Payouts", font=theme.FONT_SMALL_B,
                     fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w")
            for p in payouts[:4]:
                item = tk.Frame(self._profile_frame, bg=theme.CARD_BG)
                item.pack(fill="x", padx=6, pady=1)
                tk.Label(item, text=p["payout_date"], font=theme.FONT_SMALL,
                         fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, width=12, anchor="w").pack(side="left")
                tk.Label(item, text=f"৳{float(p['amount']):,.0f}", font=theme.FONT_SMALL_B,
                         fg=theme.DANGER, bg=theme.CARD_BG).pack(side="left")
                tk.Label(item, text=p.get("notes", ""), font=theme.FONT_SMALL,
                         fg=theme.TEXT_DARK, bg=theme.CARD_BG).pack(side="left", padx=(8,0))

    def _view_profile(self):
        if self._current_section == "records":
            if not self._sel_investment_id:
                messagebox.showwarning("No Selection", "Select an investment to view the investor profile.", parent=self)
                return
            inv = db.get_investment_by_id(self._sel_investment_id)
            self._sel_investor = inv["investor_name"] if inv else None
        if not self._sel_investor:
            messagebox.showwarning("No Selection", "Select an investor to view profile.", parent=self)
            return
        self._load_profile()

    def _view_details(self):
        investor_name = self._sel_investor
        if self._current_section == "records":
            if not self._sel_investment_id:
                messagebox.showwarning("No Selection", "Select an investment to view details.", parent=self)
                return
            inv = db.get_investment_by_id(self._sel_investment_id)
            investor_name = inv["investor_name"] if inv else None
        if not investor_name:
            messagebox.showwarning("No Selection", "Select an investor to view details.", parent=self)
            return
        self._sel_investor = investor_name

        investments = db.get_investments_by_investor(self._sel_investor)
        payouts = db.get_investor_payouts(self._sel_investor)
        total_invested = sum(float(inv.get("amount", 0)) for inv in investments)
        total_paid_out = sum(float(p.get("amount", 0)) for p in payouts)
        remaining = total_invested - total_paid_out

        detail_win = tk.Toplevel(self)
        detail_win.title(f"Investor Details — {self._sel_investor}")
        detail_win.geometry("760x520")
        detail_win.transient(self)
        detail_win.grab_set()

        header = tk.Frame(detail_win, bg=theme.HEADER_BG)
        header.pack(fill="x", padx=16, pady=12)
        tk.Label(header, text=self._sel_investor, font=theme.FONT_H2, fg=theme.HEADER_FG, bg=theme.HEADER_BG).pack(anchor="w")
        tk.Label(header, text=f"Total Invested: ৳{total_invested:,.0f} | Payouts: ৳{total_paid_out:,.0f} | Remaining: ৳{remaining:,.0f}",
                 font=theme.FONT_BODY, fg=theme.HEADER_SUB, bg=theme.HEADER_BG).pack(anchor="w", pady=(4,0))

        body = tk.Frame(detail_win, bg=theme.BG)
        body.pack(fill="both", expand=True, padx=16, pady=8)
        body.columnconfigure(0, weight=1); body.columnconfigure(1, weight=1); body.rowconfigure(0, weight=1)

        inv_frame = tk.Frame(body, bg=theme.CARD_BG)
        inv_frame.grid(row=0, column=0, sticky="nsew", padx=(0,8), pady=(0,8))
        pay_frame = tk.Frame(body, bg=theme.CARD_BG)
        pay_frame.grid(row=0, column=1, sticky="nsew", padx=(8,0), pady=(0,8))

        tk.Label(inv_frame, text="Investments", font=theme.FONT_SMALL_B, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w", padx=10, pady=(10,4))
        inv_table = W.StyledTable(inv_frame, columns=("Date","Amount","Notes"))
        inv_table.column("Date", width=100, anchor="center")
        inv_table.column("Amount", width=100, anchor="center")
        inv_table.column("Notes", width=200, anchor="w")
        inv_table.pack(fill="both", expand=True, padx=10, pady=(0,4))
        inv_ids = []
        for inv in investments:
            inv_table.add_row((inv["invest_date"], f"৳{float(inv['amount']):,.0f}", inv.get("notes", "")))
            inv_ids.append(inv["id"])

        def _print_inv_receipt():
            import pdf_gen
            sel = inv_table.get_selected_values()
            if not sel:
                messagebox.showwarning("No Selection", "Select an investment row to print receipt.", parent=detail_win)
                return
            sel_items = inv_table.selection()
            if not sel_items:
                return
            idx = inv_table.index(sel_items[0])
            inv_id = inv_ids[idx]
            inv_data = db.get_investment_by_id(inv_id)
            try:
                path = pdf_gen.generate_investment_receipt(inv_data)
                import os, subprocess
                os.startfile(path) if hasattr(os, "startfile") else subprocess.Popen(["xdg-open", path])
            except Exception as e:
                messagebox.showerror("PDF Error", str(e), parent=detail_win)

        tk.Button(inv_frame, text="🖨 Print Receipt for Selected", command=_print_inv_receipt,
                  bg=theme.ACCENT2, fg="white", relief="flat", padx=10, pady=6,
                  font=theme.FONT_SMALL_B).pack(padx=10, pady=(0,10), anchor="w")

        tk.Label(pay_frame, text="Payouts", font=theme.FONT_SMALL_B, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w", padx=10, pady=(10,4))
        pay_table = W.StyledTable(pay_frame, columns=("Date","Amount","Notes"))
        pay_table.column("Date", width=100, anchor="center")
        pay_table.column("Amount", width=100, anchor="center")
        pay_table.column("Notes", width=320, anchor="w")
        pay_table.pack(fill="both", expand=True, padx=10, pady=(0,10))
        for p in payouts:
            pay_table.add_row((p["payout_date"], f"৳{float(p['amount']):,.0f}", p.get("notes", "")))

        tk.Button(detail_win, text="Close", command=detail_win.destroy, bg=theme.TEXT_LIGHT,
                  relief="flat", padx=18, pady=8, font=theme.FONT_BODY_B).pack(pady=10)

    def _gen_pdf(self):
        if self._current_section != "records":
            messagebox.showwarning("No Investment Selected", "Switch to Investment Records and select a transaction first.", parent=self)
            return
        if not self._sel_investment_id:
            messagebox.showwarning("No Selection", "Select an investment record to generate a receipt.", parent=self)
            return

        inv = db.get_investment_by_id(self._sel_investment_id)
        if not inv:
            messagebox.showerror("Not Found", "Unable to load selected investment.", parent=self)
            return

        previous_total = db.get_investor_previous_total(inv["investor_name"], inv["invest_date"], inv["id"])
        all_investments = db.get_investments_by_investor(inv["investor_name"])
        total_invested = sum(float(x.get("amount", 0)) for x in all_investments)

        try:
            path = pdf_gen.generate_investment_receipt(inv, previous_total=previous_total, total_invested=total_invested)
            if messagebox.askyesno("PDF Ready", f"Saved:\n{path}\n\nOpen?", parent=self):
                import os
                os.startfile(path)
            self._sb.show("Investment receipt generated.")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e), parent=self)

    def _refresh_all(self):
        """Refresh all data"""
        self._refresh_summary()
        self._load_table()
        self._load_profile()
        self._sb.show("Investment data refreshed.")

    def _load_table(self):
        """Load the active investor section table."""
        if self._current_section == "summary":
            self._load_summary_table()
        else:
            self._load_records_table()

    def _load_summary_table(self):
        self._summary_table.clear()
        investor_totals = db.get_investor_totals()

        for inv in investor_totals:
            name = inv.get("investor_name", "—")
            if self._filter_query and self._filter_query.lower() not in name.lower():
                continue

            total = float(inv.get("total_invested", 0))
            contributions = int(inv.get("contributions", 0))
            last_date = inv.get("last_invest_date", "—")

            self._summary_table.add_row((
                name,
                f"৳{total:,.0f}",
                str(contributions),
                last_date,
            ))

    def _load_records_table(self):
        self._records_table.clear()
        investments = db.get_all_investments()

        for inv in investments:
            if self._filter_query and self._filter_query.lower() not in (
                    inv.get("investor_name", "").lower() + inv.get("burned_by", "").lower() + str(inv.get("amount", ""))):
                continue

            self._records_table.add_row((
                inv.get("invest_date", ""),
                inv.get("investor_name", ""),
                f"৳{float(inv.get('amount', 0)):,.0f}",
                inv.get("burned_by", "—") or "—",
                inv.get("notes", ""),
            ), iid=str(inv.get("id")))

    def _on_select(self, event=None):
        widget = event.widget if event else self._summary_table
        if widget == self._summary_table:
            vals = self._summary_table.get_selected_values()
            self._sel_investment_id = None
            if vals:
                self._sel_investor = vals[0]
                self._load_profile()
        else:
            sel = widget.selection()
            self._sel_investor = None
            if sel:
                try:
                    self._sel_investment_id = int(sel[0])
                except ValueError:
                    self._sel_investment_id = None

    def _add_investor(self):
        """Open dialog to register a new investor with an auto-generated investor_id."""
        dialog = tk.Toplevel(self)
        dialog.title("Add Investor")
        dialog.geometry("400x320")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        form = tk.Frame(dialog, bg=theme.BG)
        form.pack(fill="both", expand=True, padx=18, pady=14)

        def _lbl(text, required=False):
            row = tk.Frame(form, bg=theme.BG)
            row.pack(fill="x", pady=(8, 2))
            tk.Label(row, text=text, font=theme.FONT_SMALL_B, bg=theme.BG, fg=theme.TEXT_DARK).pack(side="left")
            if required:
                tk.Label(row, text=" *", font=theme.FONT_SMALL_B, bg=theme.BG, fg=theme.DANGER).pack(side="left")

        def _entry(var):
            e = tk.Entry(form, textvariable=var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                         relief="solid", bd=1)
            e.pack(fill="x", pady=(0, 2), ipady=6)
            return e

        # Show a preview of the auto-generated ID
        preview_frame = tk.Frame(form, bg=theme.BG_ALT, relief="solid", bd=1)
        preview_frame.pack(fill="x", pady=(0, 6))
        tk.Label(preview_frame, text="Investor ID will be auto-generated (e.g. investor_001)",
                 font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.BG_ALT).pack(padx=8, pady=6)

        _lbl("Investor Name", required=True)
        name_var = tk.StringVar()
        name_e = _entry(name_var)
        name_e.focus_set()

        _lbl("Phone (optional)")
        phone_var = tk.StringVar()
        _entry(phone_var)

        _lbl("Notes (optional)")
        notes_var = tk.StringVar()
        _entry(notes_var)

        tk.Label(form, text="* Required fields", font=theme.FONT_SMALL,
                 fg=theme.DANGER, bg=theme.BG).pack(anchor="w", pady=(6, 0))

        def confirm():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Validation", "Investor name is required.", parent=dialog)
                return
            investor_id = db.add_investor({
                "name": name,
                "phone": phone_var.get().strip(),
                "notes": notes_var.get().strip(),
            })
            messagebox.showinfo("Investor Added",
                                f"Investor registered!\n\nName: {name}\nID: {investor_id}", parent=dialog)
            self._sb.show(f"Investor '{name}' registered as {investor_id}.")
            dialog.destroy()
            self._refresh_all()

        btn_frame = tk.Frame(dialog, bg=theme.BG)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Save", command=confirm, bg=theme.SUCCESS, fg="white",
                  relief="flat", padx=24, pady=8, font=theme.FONT_BODY_B).pack(side="left", padx=6)
        tk.Button(btn_frame, text="Cancel", command=dialog.destroy, bg=theme.TEXT_LIGHT,
                  relief="flat", padx=24, pady=8, font=theme.FONT_BODY_B).pack(side="left", padx=6)

    def _add_investment(self):
        import pdf_gen
        dialog = tk.Toplevel(self)
        dialog.title("Add Investment")
        dialog.geometry("420x460")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        form = tk.Frame(dialog, bg=theme.BG)
        form.pack(fill="both", expand=True, padx=18, pady=14)

        def _lbl(text, required=False):
            row = tk.Frame(form, bg=theme.BG)
            row.pack(fill="x", pady=(8, 2))
            tk.Label(row, text=text, font=theme.FONT_SMALL_B, bg=theme.BG, fg=theme.TEXT_DARK).pack(side="left")
            if required:
                tk.Label(row, text=" *", font=theme.FONT_SMALL_B, bg=theme.BG, fg=theme.DANGER).pack(side="left")

        def _entry(var):
            e = tk.Entry(form, textvariable=var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                         relief="solid", bd=1)
            e.pack(fill="x", pady=(0, 2), ipady=6)
            return e

        # ── Investor Name with autocomplete ──────────────────────────────────
        _lbl("Investor Name", required=True)
        name_var = tk.StringVar()
        name_entry = tk.Entry(form, textvariable=name_var, font=theme.FONT_BODY,
                              bg=theme.INPUT_BG, relief="solid", bd=1)
        name_entry.pack(fill="x", pady=(0, 2), ipady=6)
        name_entry.focus_set()

        investor_names = db.get_investor_names()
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
            name_entry.update_idletasks()
            x = name_entry.winfo_rootx()
            y = name_entry.winfo_rooty() + name_entry.winfo_height()
            w = name_entry.winfo_width()
            row_h = 24
            win.geometry(f"{w}x{min(len(matches) * row_h, 144)}+{x}+{y}")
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
                    name_var.set(lb.get(sel[0]))
                    _hide_ac()
                    name_entry.icursor("end")

            lb.bind("<ButtonRelease-1>", _pick)
            lb.bind("<Return>", _pick)
            _ac_win[0] = win

        def _on_name_change(*_):
            q = name_var.get().strip().lower()
            if not q:
                _hide_ac()
                return
            _show_ac([n for n in investor_names if q in n.lower()])

        name_var.trace_add("write", _on_name_change)
        name_entry.bind("<Escape>", _hide_ac)
        name_entry.bind("<FocusOut>", lambda e: dialog.after(180, _hide_ac))
        dialog.bind("<Destroy>", _hide_ac)

        # ── Rest of the form ─────────────────────────────────────────────────
        _lbl("Amount (৳)", required=True)
        amount_var = tk.StringVar()
        _entry(amount_var)

        _lbl("Investment Date", required=True)
        date_var = tk.StringVar(value=date.today().isoformat())
        _entry(date_var)

        _lbl("Burned by (optional)")
        burned_by_var = tk.StringVar()
        _entry(burned_by_var)

        _lbl("Notes")
        notes_var = tk.StringVar()
        _entry(notes_var)

        tk.Label(form, text="* Required fields", font=theme.FONT_SMALL,
                 fg=theme.DANGER, bg=theme.BG).pack(anchor="w", pady=(6, 0))

        def confirm():
            _hide_ac()
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Validation", "Investor name is required.", parent=dialog)
                return
            try:
                amount = float(amount_var.get())
                if amount <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Validation", "Enter a valid positive amount.", parent=dialog)
                return
            invest_date = date_var.get().strip()
            if not invest_date:
                messagebox.showwarning("Validation", "Investment date is required.", parent=dialog)
                return

            burned_by = burned_by_var.get().strip() or None
            inv_id = db.add_investment({
                "investor_name": name,
                "amount": amount,
                "invest_date": invest_date,
                "notes": notes_var.get().strip(),
                "student_db_id": None,
                "student_name": None,
                "burned_by": burned_by,
            })
            self._sb.show(f"Investment of ৳{amount:,.0f} added for {name}.")
            dialog.destroy()
            self._refresh_all()

            if messagebox.askyesno("Receipt", "Generate investment receipt PDF?", parent=self):
                try:
                    inv_data = db.get_investment_by_id(inv_id)
                    path = pdf_gen.generate_investment_receipt(inv_data)
                    import os, subprocess
                    os.startfile(path) if hasattr(os, "startfile") else subprocess.Popen(["xdg-open", path])
                    self._sb.show(f"Receipt saved: {os.path.basename(path)}")
                except Exception as e:
                    messagebox.showerror("PDF Error", str(e), parent=self)

        btn_frame = tk.Frame(dialog, bg=theme.BG)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Save", command=confirm, bg=theme.SUCCESS, fg="white",
                  relief="flat", padx=24, pady=8, font=theme.FONT_BODY_B).pack(side="left", padx=6)
        tk.Button(btn_frame, text="Cancel", command=dialog.destroy, bg=theme.TEXT_LIGHT,
                  relief="flat", padx=24, pady=8, font=theme.FONT_BODY_B).pack(side="left", padx=6)

    def _refresh_all(self):
        """Refresh all data"""
        self._refresh_summary()
        self._load_table()
        self._sb.show("Investment data refreshed.")

    def refresh(self):
        self._refresh_all()
