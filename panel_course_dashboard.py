"""
panel_course_dashboard.py  -  Course-Based Dashboard  -  DMF Skill Development Center v3
Shows: course statistics, enrollment chart, course performance table.
"""
import tkinter as tk
from tkinter import ttk
import theme, widgets as W, database as db

class CourseDashboardPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._cards = {}; self._build()

    def _build(self):
        # ── Banner ────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=theme.PRIMARY); hdr.pack(fill="x")
        inner = tk.Frame(hdr, bg=theme.PRIMARY); inner.pack(fill="x", padx=theme.PAD_XL, pady=14)
        tk.Label(inner, text="📚", font=("Segoe UI Emoji",22), bg=theme.PRIMARY, fg="white").pack(side="left", padx=(0,10))
        left_lbl = tk.Frame(inner, bg=theme.PRIMARY); left_lbl.pack(side="left")
        tk.Label(left_lbl, text="Course Dashboard", font=theme.FONT_TITLE, fg="white", bg=theme.PRIMARY).pack(anchor="w")
        tk.Label(left_lbl, text="Course performance & enrollment overview", font=theme.FONT_SMALL, fg=theme.HEADER_SUB, bg=theme.PRIMARY).pack(anchor="w")

        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True)

        # ── Stat cards (2 rows of 3) ──────────────────────────────────────
        cw = tk.Frame(body, bg=theme.BG); cw.pack(fill="x", padx=20, pady=14)
        for i in range(3): cw.columnconfigure(i, weight=1, uniform="dc")

        stat_defs = [
            ("total_courses",     "Total Courses",     "📚", theme.PRIMARY),
            ("total_enrolled",    "Total Enrolled",    "👩‍🎓", theme.ACCENT2),
            ("total_revenue",     "Total Revenue (৳)", "💰", theme.SUCCESS),
            ("total_course_due",  "Total Due (৳)",     "⚠️", theme.DANGER),
            ("avg_fee",           "Avg Course Fee (৳)","📊", theme.INFO),
            ("most_popular",      "Most Popular",      "🏆", theme.WARNING),
        ]
        for idx, (key, lbl, icon, color) in enumerate(stat_defs):
            row_i = idx // 3; col_i = idx % 3
            padx  = (0 if col_i==0 else 6, 6 if col_i<2 else 0)
            pady  = (0, 8) if row_i==0 else (0,0)
            c = W.StatCard(cw, lbl, "—", icon=icon, color=color)
            c.grid(row=row_i, column=col_i, sticky="ew", padx=padx, pady=pady)
            self._cards[key] = c

        # ── Mid: chart + course table ─────────────────────────────────────
        mid = tk.Frame(body, bg=theme.BG); mid.pack(fill="both", expand=True, padx=20, pady=(0,16))
        mid.columnconfigure(0, weight=3); mid.columnconfigure(1, weight=2); mid.rowconfigure(0, weight=1)

        chart_card = W.Card(mid, title="Course Enrollment")
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        self._chart_frame = tk.Frame(chart_card, bg=theme.CARD_BG)
        self._chart_frame.pack(fill="both", expand=True, padx=12, pady=8)

        tbl_card = W.Card(mid, title="Course Performance")
        tbl_card.grid(row=0, column=1, sticky="nsew")
        tb = tk.Frame(tbl_card, bg=theme.CARD_BG); tb.pack(fill="both", expand=True, padx=8, pady=8)
        tb.rowconfigure(0, weight=1); tb.columnconfigure(0, weight=1)
        cols = ("Course","Enrolled","Revenue","Due")
        self._course_tbl = W.StyledTable(tb, columns=cols)
        self._course_tbl.column("Course", width=120, anchor="w")
        self._course_tbl.column("Enrolled", width=70, anchor="center")
        self._course_tbl.column("Revenue", width=80, anchor="e")
        self._course_tbl.column("Due", width=80, anchor="e")
        sb = ttk.Scrollbar(tb, orient="vertical", command=self._course_tbl.yview)
        self._course_tbl.configure(yscrollcommand=sb.set)
        self._course_tbl.grid(row=0, column=0, sticky="nsew"); sb.grid(row=0, column=1, sticky="ns")
        self.refresh()

    def refresh(self):
        stats = self._get_course_stats()
        self._cards["total_courses"].update_value(stats["total_courses"])
        self._cards["total_enrolled"].update_value(stats["total_enrolled"])
        self._cards["total_revenue"].update_value(f"৳{stats['total_revenue']:,.0f}")
        self._cards["total_course_due"].update_value(f"৳{stats['total_course_due']:,.0f}")
        self._cards["avg_fee"].update_value(f"৳{stats['avg_fee']:,.0f}")
        self._cards["most_popular"].update_value(stats["most_popular"])
        self._draw_chart(); self._load_course_table()

    def _get_course_stats(self):
        conn = db.get_connection()
        total_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
        total_enrolled = conn.execute("SELECT COUNT(*) FROM students WHERE course_id IS NOT NULL").fetchone()[0]
        total_revenue = float(conn.execute("SELECT COALESCE(SUM(final_amount),0) FROM students").fetchone()[0])
        total_course_due = float(conn.execute("SELECT COALESCE(SUM(final_amount),0) - COALESCE((SELECT SUM(amount) FROM payments),0) FROM students").fetchone()[0])
        avg_fee = float(conn.execute("SELECT COALESCE(AVG(total_fee),0) FROM courses").fetchone()[0])
        most_popular_row = conn.execute("SELECT c.name, COUNT(s.id) AS cnt FROM courses c LEFT JOIN students s ON s.course_id=c.id GROUP BY c.id ORDER BY cnt DESC LIMIT 1").fetchone()
        most_popular = most_popular_row["name"] if most_popular_row and most_popular_row["cnt"] > 0 else "None"
        conn.close()
        return {
            "total_courses": total_courses,
            "total_enrolled": total_enrolled,
            "total_revenue": total_revenue,
            "total_course_due": max(0, total_course_due),
            "avg_fee": avg_fee,
            "most_popular": most_popular
        }

    def _load_course_table(self):
        self._course_tbl.clear()
        for r in db.get_course_due_analysis():
            self._course_tbl.add_row((
                r["course_name"],
                r["student_count"],
                f"৳{r['total_final']:,.0f}",
                f"৳{r['total_due']:,.0f}"
            ))

    def _draw_chart(self):
        for w in self._chart_frame.winfo_children(): w.destroy()
        data = db.get_course_due_analysis()
        if not data:
            tk.Label(self._chart_frame, text="No course data yet.",
                     font=theme.FONT_BODY, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG).pack(expand=True); return
        # Simple bar chart for enrollment
        max_val = max((r["student_count"] for r in data), default=1)
        bar_w=40; gap=8; pad_l=60; pad_b=40; chart_h=160
        total_w = pad_l + len(data)*(bar_w+gap)+gap+10
        cv = tk.Canvas(self._chart_frame, bg=theme.CARD_BG, height=chart_h+pad_b+16,
                       width=max(total_w,320), highlightthickness=0)
        cv.pack(fill="both", expand=True)
        for pct in [0.25,0.5,0.75,1.0]:
            y = chart_h - int(chart_h*pct)
            cv.create_line(pad_l,y,total_w,y, fill=theme.DIVIDER, dash=(3,4))
            cv.create_text(pad_l-4,y, text=str(int(max_val*pct)), font=("Segoe UI",7), fill=theme.TEXT_LIGHT, anchor="e")
        bar_colors = [theme.PRIMARY, theme.ACCENT2, theme.SUCCESS, theme.WARNING, theme.INFO]
        for i, r in enumerate(data):
            h = int((r["student_count"] / max_val) * chart_h) if max_val > 0 else 0
            x1 = pad_l + i*(bar_w+gap) + gap
            x2 = x1 + bar_w
            y1 = chart_h - h
            y2 = chart_h
            color = bar_colors[i % len(bar_colors)]
            cv.create_rectangle(x1, y1, x2, y2, fill=color, outline="")
            # Label
            cv.create_text(x1 + bar_w/2, chart_h + 12, text=r["course_name"][:10], font=("Segoe UI",7), fill=theme.TEXT_LIGHT, anchor="center")
            # Value on top
            if h > 20:
                cv.create_text(x1 + bar_w/2, y1 - 6, text=str(r["student_count"]), font=("Segoe UI",8,"bold"), fill="white", anchor="center")