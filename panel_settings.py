"""
panel_settings.py  -  Settings  -  DMF v3
Backup/restore, password change, app info.
"""
import os, shutil, tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime
import theme, widgets as W, database as db

BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")
DB_PATH    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "school.db")

class SettingsPanel(tk.Frame):
    def __init__(self, parent, status_bar, username="admin"):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._username = username; self._build()

    def _build(self):
        W.SectionHeader(self,"⚙️  Settings","Backup, restore, password, and app info").pack(fill="x")
        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True, padx=20, pady=16)
        body.columnconfigure(0, weight=1); body.columnconfigure(1, weight=1)

        # ── Backup & Restore ──────────────────────────────────────────────
        bk = W.Card(body, title="💾  Database Backup & Restore"); bk.grid(row=0, column=0, sticky="nsew", padx=(0,8), pady=(0,12))
        f1 = tk.Frame(bk.inner, bg=theme.CARD_BG); f1.pack(fill="both", expand=True, padx=16, pady=12)
        tk.Label(f1, text="Create timestamped backups or restore from a previous backup file.",
                 font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.CARD_BG, wraplength=280, justify="left").pack(anchor="w", pady=(0,12))
        W.make_btn(f1, "Create Backup Now", self._backup, icon="💾", color=theme.ACCENT).pack(anchor="w", pady=3)
        W.make_btn(f1, "Restore from File", self._restore, icon="📂", color=theme.ACCENT2).pack(anchor="w", pady=3)
        tk.Label(f1, text=f"Backup folder:\n{BACKUP_DIR}", font=("Segoe UI",8), fg=theme.TEXT_HINT, bg=theme.CARD_BG).pack(anchor="w", pady=(10,6))
        tk.Label(f1, text="Recent Backups:", font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG).pack(anchor="w", pady=(4,2))
        self._bk_list = tk.Listbox(f1, font=("Segoe UI",8), height=5, bg=theme.INPUT_BG,
                                    relief="solid", bd=1, selectbackground=theme.TBL_SEL_BG)
        self._bk_list.pack(fill="x")
        self._refresh_backup_list()

        # ── Password ──────────────────────────────────────────────────────
        pw = W.Card(body, title="🔒  Change Password"); pw.grid(row=0, column=1, sticky="nsew", pady=(0,12))
        f2 = tk.Frame(pw.inner, bg=theme.CARD_BG); f2.pack(fill="both", expand=True, padx=16, pady=12)
        tk.Label(f2, text=f"Logged in as: {self._username}", font=theme.FONT_BODY_B, fg=theme.ACCENT, bg=theme.CARD_BG).pack(anchor="w", pady=(0,12))
        self._pw_vars = {}
        for lbl in ["Current Password","New Password","Confirm New Password"]:
            key = lbl.lower().replace(" ","_")
            tk.Label(f2, text=lbl, font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", pady=(6,2))
            var = tk.StringVar(); self._pw_vars[key] = var
            tk.Entry(f2, textvariable=var, show="●", font=theme.FONT_BODY, bg=theme.INPUT_BG, relief="solid", bd=1).pack(fill="x", ipady=4)
        W.make_btn(f2, "Change Password", self._change_pw, icon="🔑", color=theme.ACCENT).pack(anchor="w", pady=(14,0))

        # ── About ─────────────────────────────────────────────────────────
        ab = W.Card(body, title="ℹ️  About Application"); ab.grid(row=1, column=0, columnspan=2, sticky="ew")
        f3 = tk.Frame(ab.inner, bg=theme.CARD_BG); f3.pack(fill="x", padx=16, pady=10)
        tk.Label(f3, text=f"{theme.INSTITUTE_NAME}", font=theme.FONT_H3, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w")
        tk.Label(f3, text="Student Management System v3.0  ·  Python + Tkinter + SQLite  ·  PDF: ReportLab",
                 font=theme.FONT_SMALL, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG).pack(anchor="w", pady=4)
        tk.Label(f3, text="Features: Course & installment management, due tracking, receipt PDF generation, backup & restore.",
                 font=theme.FONT_SMALL, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG, wraplength=700, justify="left").pack(anchor="w")

    def _backup(self):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = os.path.join(BACKUP_DIR, f"dmf_backup_{ts}.db")
        shutil.copy2(DB_PATH, dest)
        self._sb.show(f"Backup created: {os.path.basename(dest)}")
        self._refresh_backup_list()

    def _restore(self):
        path = filedialog.askopenfilename(title="Select Backup", initialdir=BACKUP_DIR,
               filetypes=[("SQLite DB","*.db"),("All","*.*")])
        if not path: return
        if not messagebox.askyesno("Confirm Restore",
            "⚠️  This will OVERWRITE the current database!\nCreate a backup first if needed. Continue?",
            parent=self): return
        shutil.copy2(path, DB_PATH)
        self._sb.show("Database restored. Please restart the application.", color=theme.WARNING)
        messagebox.showinfo("Restored","Database restored.\nPlease restart the application.", parent=self)

    def _refresh_backup_list(self):
        self._bk_list.delete(0,"end")
        if not os.path.isdir(BACKUP_DIR): return
        files = sorted([f for f in os.listdir(BACKUP_DIR) if f.endswith(".db")], reverse=True)
        for f in files[:10]: self._bk_list.insert("end", f)

    def _change_pw(self):
        cur  = self._pw_vars["current_password"].get()
        new  = self._pw_vars["new_password"].get()
        conf = self._pw_vars["confirm_new_password"].get()
        if not db.verify_login(self._username, cur):
            messagebox.showerror("Error","Current password is incorrect.", parent=self); return
        if len(new) < 6:
            messagebox.showwarning("Weak","Password must be at least 6 characters.", parent=self); return
        if new != conf:
            messagebox.showwarning("Mismatch","New passwords do not match.", parent=self); return
        db.change_password(self._username, new)
        for v in self._pw_vars.values(): v.set("")
        self._sb.show("Password changed successfully.")
