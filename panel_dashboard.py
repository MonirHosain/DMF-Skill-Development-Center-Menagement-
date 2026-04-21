"""
panel_dashboard.py  -  Dashboard  -  DMF Skill Development Center v3
Shows: institute name, 6 stat cards, bar chart, recent payments.
"""
import tkinter as tk
from tkinter import ttk
import theme, widgets as W, database as db

class DashboardPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._cards = {}; self._build()

    def _build(self):
        # ── Banner ────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=theme.PRIMARY); hdr.pack(fill="x")
        inner = tk.Frame(hdr, bg=theme.PRIMARY); inner.pack(fill="x", padx=theme.PAD_XL, pady=14)
        tk.Label(inner, text="🎓", font=("Segoe UI Emoji",22), bg=theme.PRIMARY, fg="white").pack(side="left", padx=(0,10))
        left_lbl = tk.Frame(inner, bg=theme.PRIMARY); left_lbl.pack(side="left")
        tk.Label(left_lbl, text=theme.INSTITUTE_NAME, font=theme.FONT_TITLE, fg="white", bg=theme.PRIMARY).pack(anchor="w")
        tk.Label(left_lbl, text="Dashboard Overview", font=theme.FONT_SMALL, fg=theme.HEADER_SUB, bg=theme.PRIMARY).pack(anchor="w")

        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True)

        # ── Stat cards: row 1 (4 cols) + row 2 (3 cols) ─────────────────
        cw = tk.Frame(body, bg=theme.BG); cw.pack(fill="x", padx=20, pady=14)
        for i in range(4): cw.columnconfigure(i, weight=1, uniform="dc")

        stat_row1 = [
            ("total_students",  "Total Students",   "👩‍🎓", theme.PRIMARY),
            ("active_students", "Active Students",  "✅",   theme.SUCCESS),
            ("total_courses",   "Active Courses",   "📚",   theme.ACCENT2),
            ("total_collected", "Collected (৳)",    "💰",   theme.SUCCESS),
        ]
        for col_i, (key, lbl, icon, color) in enumerate(stat_row1):
            padx = (0 if col_i==0 else 6, 6 if col_i<3 else 0)
            c = W.StatCard(cw, lbl, "—", icon=icon, color=color)
            c.grid(row=0, column=col_i, sticky="ew", padx=padx, pady=(0,8))
            self._cards[key] = c

        cw2 = tk.Frame(body, bg=theme.BG); cw2.pack(fill="x", padx=20, pady=(0,8))
        for i in range(3): cw2.columnconfigure(i, weight=1, uniform="dc2")

        stat_row2 = [
            ("total_due",       "Total Due (৳)",    "⚠️",   theme.DANGER),
            ("fully_paid",      "Fully Paid",       "✔",    theme.SUCCESS),
            ("total_employees", "Staff Members",    "👤",   theme.INFO),
        ]
        for col_i, (key, lbl, icon, color) in enumerate(stat_row2):
            padx = (0 if col_i==0 else 6, 6 if col_i<2 else 0)
            c = W.StatCard(cw2, lbl, "—", icon=icon, color=color)
            c.grid(row=0, column=col_i, sticky="ew", padx=padx)
            self._cards[key] = c

        # ── Cost summary section ──────────────────────────────────────
        cost_cw = tk.Frame(body, bg=theme.BG); cost_cw.pack(fill="x", padx=20, pady=(0,14))
        for i in range(3): cost_cw.columnconfigure(i, weight=1, uniform="cc")

        cost_defs = [
            ("cost_total",  "Total Costs (৳)", "💵", theme.PRIMARY),
            ("cost_paid",   "Paid Costs (৳)",  "✓",   theme.SUCCESS),
            ("cost_unpaid", "Unpaid Costs (৳)", "⚠️", theme.WARNING),
        ]
        for idx, (key, lbl, icon, color) in enumerate(cost_defs):
            padx  = (0 if idx==0 else 6, 6 if idx<2 else 0)
            c = W.StatCard(cost_cw, lbl, "—", icon=icon, color=color)
            c.grid(row=0, column=idx, sticky="ew", padx=padx, pady=0)
            self._cards[key] = c

        # ── Mid: chart + recent payments ──────────────────────────────────
        mid = tk.Frame(body, bg=theme.BG); mid.pack(fill="both", expand=True, padx=20, pady=(0,16))
        mid.columnconfigure(0, weight=3); mid.columnconfigure(1, weight=2); mid.rowconfigure(0, weight=1)

        chart_card = W.Card(mid, title="Monthly Fee Collection (৳)")
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        self._chart_frame = tk.Frame(chart_card, bg=theme.CARD_BG)
        self._chart_frame.pack(fill="both", expand=True, padx=12, pady=8)

        rec_card = W.Card(mid, title="Recent Payments")
        rec_card.grid(row=0, column=1, sticky="nsew")
        rb = tk.Frame(rec_card, bg=theme.CARD_BG); rb.pack(fill="both", expand=True, padx=8, pady=8)
        rb.rowconfigure(0, weight=1); rb.columnconfigure(0, weight=1)
        self._rec_tbl = W.StyledTable(rb, columns=("Student","Amount","Month","Date"))
        self._rec_tbl.column("Student", width=130, anchor="w")
        self._rec_tbl.column("Amount",  width=80,  anchor="e")
        self._rec_tbl.column("Month",   width=80,  anchor="center")
        self._rec_tbl.column("Date",    width=90,  anchor="center")
        sb_rec = ttk.Scrollbar(rb, orient="vertical", command=self._rec_tbl.yview)
        self._rec_tbl.configure(yscrollcommand=sb_rec.set)
        self._rec_tbl.grid(row=0, column=0, sticky="nsew"); sb_rec.grid(row=0, column=1, sticky="ns")
        self.refresh()

    def refresh(self):
        stats = db.get_dashboard_stats()
        self._cards["total_students"].update_value(stats["total_students"])
        self._cards["active_students"].update_value(stats["active_students"])
        self._cards["total_courses"].update_value(stats["total_courses"])
        self._cards["total_employees"].update_value(stats["total_employees"])
        self._cards["fully_paid"].update_value(stats["fully_paid"])
        self._cards["total_collected"].update_value(f"৳{stats['total_collected']:,.0f}")
        self._cards["total_due"].update_value(f"৳{stats['total_due']:,.0f}")
        
        # Update cost summary cards
        cost_summary = db.get_cost_summary()
        self._cards["cost_total"].update_value(f"৳{cost_summary['total_costs']:,.0f}")
        self._cards["cost_paid"].update_value(f"৳{cost_summary['total_paid']:,.0f}")
        self._cards["cost_unpaid"].update_value(f"৳{cost_summary['total_unpaid']:,.0f}")
        
        self._draw_chart(); self._load_recent()

    def _load_recent(self):
        self._rec_tbl.clear()
        for r in db.get_recent_payments(12):
            self._rec_tbl.add_row((r["student_name"],f"৳{r['amount']:,.0f}",r["month"],r["date"]))

    def _draw_chart(self):
        for w in self._chart_frame.winfo_children(): w.destroy()
        data = db.get_monthly_collection()
        if not data:
            tk.Label(self._chart_frame, text="No payment data yet.",
                     font=theme.FONT_BODY, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG).pack(expand=True); return
        max_val = max(r["total"] for r in data) or 1
        bar_w=34; gap=12; pad_l=52; pad_b=32; chart_h=160
        total_w = pad_l + len(data)*(bar_w+gap)+gap+10
        cv = tk.Canvas(self._chart_frame, bg=theme.CARD_BG, height=chart_h+pad_b+16,
                       width=max(total_w,320), highlightthickness=0)
        cv.pack(fill="both", expand=True)
        for pct in [0.25,0.5,0.75,1.0]:
            y = chart_h - int(chart_h*pct)
            cv.create_line(pad_l,y,total_w,y, fill=theme.DIVIDER, dash=(3,4))
            cv.create_text(pad_l-4,y, text=f"৳{int(max_val*pct//1000)}k" if max_val*pct>=1000 else str(int(max_val*pct)),
                           font=("Segoe UI",7), fill=theme.TEXT_LIGHT, anchor="e")
        bar_colors=[theme.PRIMARY,theme.ACCENT2,theme.SUCCESS,theme.WARNING,theme.INFO]
        for i,row in enumerate(data):
            x0=pad_l+i*(bar_w+gap); x1=x0+bar_w
            bh=max(2,int((row["total"]/max_val)*chart_h)); y0=chart_h-bh; color=bar_colors[i%len(bar_colors)]
            cv.create_rectangle(x0+2,y0+2,x1+2,chart_h+2, fill="#d0dbe8", outline="")
            cv.create_rectangle(x0,y0,x1,chart_h, fill=color, outline="")
            lbl=f"৳{int(row['total']//1000)}k" if row["total"]>=1000 else str(int(row["total"]))
            cv.create_text(x0+bar_w//2,y0-7, text=lbl, font=("Segoe UI",7,"bold"), fill=theme.TEXT_MID)
            cv.create_text(x0+bar_w//2,chart_h+14, text=str(row["month"])[-7:], font=("Segoe UI",7), fill=theme.TEXT_LIGHT)
