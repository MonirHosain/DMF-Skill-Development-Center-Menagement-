"""
main.py  -  DMF Skill Development Center  -  v3
Entry point. Sidebar navigation, panel switching, login.

Run:  python main.py
"""
import tkinter as tk
from tkinter import messagebox
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import database as db
import theme
import widgets as W

from login            import LoginWindow
from panel_dashboard  import DashboardPanel
from panel_course_dashboard import CourseDashboardPanel
from panel_students   import StudentsPanel
from panel_courses    import CoursesPanel
from panel_payments   import PaymentsPanel
from panel_costs      import CostsPanel
from panel_investors  import InvestorsPanel
from panel_due        import DuePanel
from panel_reports    import ReportsPanel
from panel_employees  import EmployeesPanel
from panel_settings   import SettingsPanel


class App(tk.Tk):
    """Main application window with sidebar navigation."""

    NAV_ITEMS = [
        ("📊", "Dashboard",      "dashboard"),
        ("�", "Course Dashboard","course_dashboard"),
        ("�👩‍🎓", "Students",       "students"),
        ("📚", "Courses",        "courses"),
        ("💰", "Payments",       "payments"),
        ("💵", "Costs",          "costs"),        ("💼", "Investors",      "investors"),        ("⚠️", "Due Management", "due"),
        ("📋", "Reports",        "reports"),
        ("👤", "Employees",      "employees"),
        ("⚙️", "Settings",       "settings"),
    ]

    def __init__(self, username="admin"):
        super().__init__()
        self._username   = username
        self._active_key = None
        self._panels     = {}
        self._nav_btns   = {}

        self.title(f"DMF Skill Development Center  —  Student Management System")
        self.configure(bg=theme.BG)
        self.minsize(1120, 680)

        W.apply_styles()

        self.update_idletasks()
        W_px, H_px = 1280, 740
        x = (self.winfo_screenwidth()  - W_px) // 2
        y = (self.winfo_screenheight() - H_px) // 2
        self.geometry(f"{W_px}x{H_px}+{x}+{y}")

        self._build()
        self._switch("dashboard")

    # ── Layout ───────────────────────────────────────────────────────────────

    def _build(self):
        outer = tk.Frame(self, bg=theme.BG); outer.pack(fill="both", expand=True)
        outer.columnconfigure(1, weight=1); outer.rowconfigure(0, weight=1)

        # Sidebar
        sidebar = tk.Frame(outer, bg=theme.SIDEBAR_BG, width=210)
        sidebar.grid(row=0, column=0, sticky="ns"); sidebar.pack_propagate(False)
        self._build_sidebar(sidebar)

        # Content area
        cw = tk.Frame(outer, bg=theme.BG); cw.grid(row=0, column=1, sticky="nsew")
        cw.rowconfigure(0, weight=1); cw.columnconfigure(0, weight=1)

        self._status = W.StatusBar(cw); self._status.grid(row=1, column=0, sticky="ew")
        self._content = tk.Frame(cw, bg=theme.BG); self._content.grid(row=0, column=0, sticky="nsew")
        self._content.rowconfigure(0, weight=1); self._content.columnconfigure(0, weight=1)

        self._panels = {
            "dashboard": DashboardPanel(self._content, self._status),
            "course_dashboard": CourseDashboardPanel(self._content, self._status),
            "students":  StudentsPanel(self._content,  self._status),
            "courses":   CoursesPanel(self._content,   self._status),
            "payments":  PaymentsPanel(self._content,  self._status),
            "costs":     CostsPanel(self._content,     self._status),
            "investors": InvestorsPanel(self._content, self._status),
            "due":       DuePanel(self._content,       self._status),
            "reports":   ReportsPanel(self._content,   self._status),
            "employees": EmployeesPanel(self._content, self._status),
            "settings":  SettingsPanel(self._content,  self._status, username=self._username),
        }
        for panel in self._panels.values():
            panel.grid(row=0, column=0, sticky="nsew")

    def _build_sidebar(self, sidebar):
        # Logo
        logo = tk.Frame(sidebar, bg=theme.SIDEBAR_BG, pady=20); logo.pack(fill="x")
        tk.Label(logo, text="🎓", font=("Segoe UI Emoji",30), bg=theme.SIDEBAR_BG, fg="white").pack()
        tk.Label(logo, text="DMF Skill Center", font=(theme.FONT_FAMILY,11,"bold"),
                 bg=theme.SIDEBAR_BG, fg="white").pack(pady=(4,0))
        tk.Label(logo, text=f"@{self._username}", font=theme.FONT_SMALL,
                 bg=theme.SIDEBAR_BG, fg=theme.SIDEBAR_FG).pack(pady=(2,0))

        tk.Frame(sidebar, bg="#1e5a94", height=1).pack(fill="x", padx=16, pady=10)

        # Nav buttons
        for icon, label, key in self.NAV_ITEMS:
            btn = tk.Button(
                sidebar, text=f"  {icon}   {label}",
                font=theme.FONT_BODY_B,
                bg=theme.SIDEBAR_BG, fg=theme.SIDEBAR_FG,
                activebackground=theme.SIDEBAR_SEL,
                activeforeground="white",
                relief="flat", anchor="w",
                padx=14, pady=11, cursor="hand2",
                command=lambda k=key: self._switch(k),
            )
            btn.pack(fill="x")
            btn.bind("<Enter>", lambda e,b=btn,k=key: b.config(bg=theme.SIDEBAR_HOVER) if k!=self._active_key else None)
            btn.bind("<Leave>", lambda e,b=btn,k=key: b.config(bg=theme.SIDEBAR_SEL if k==self._active_key else theme.SIDEBAR_BG))
            self._nav_btns[key] = btn

        # Logout at bottom
        tk.Frame(sidebar, bg="#1e5a94", height=1).pack(fill="x", padx=16, pady=10, side="bottom")
        tk.Button(sidebar, text="  🚪   Logout",
                  font=theme.FONT_BODY, bg=theme.SIDEBAR_BG, fg=theme.SIDEBAR_FG,
                  activebackground=theme.DANGER, activeforeground="white",
                  relief="flat", anchor="w", padx=14, pady=9, cursor="hand2",
                  command=self._logout).pack(side="bottom", fill="x")

    # ── Navigation ────────────────────────────────────────────────────────────

    def _switch(self, key: str):
        if self._active_key == key: return
        if self._active_key and self._active_key in self._nav_btns:
            self._nav_btns[self._active_key].configure(bg=theme.SIDEBAR_BG, fg=theme.SIDEBAR_FG)
        self._nav_btns[key].configure(bg=theme.SIDEBAR_SEL, fg="white")
        self._panels[key].tkraise()
        self._active_key = key
        panel = self._panels[key]
        if hasattr(panel, "refresh"): panel.refresh()

    def _logout(self):
        if messagebox.askyesno("Logout", "Log out and return to login screen?", parent=self):
            self.destroy(); _run()


# ── Bootstrap ─────────────────────────────────────────────────────────────────

def _run():
    db.init_db()
    root = tk.Tk(); root.withdraw()
    login = LoginWindow(root)
    root.wait_window(login)
    if login.success:
        root.destroy()
        App(username=login.username).mainloop()
    else:
        root.destroy(); sys.exit(0)


if __name__ == "__main__":
    _run()
