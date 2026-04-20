"""
login.py  -  Admin Login Dialog  -  DMF Skill Development Center v3
"""
import tkinter as tk
from tkinter import messagebox
import theme, database as db

class LoginWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("DMF Skill Development Center — Login")
        self.resizable(False, False)
        self.configure(bg=theme.PRIMARY)
        self.success = False; self.username = ""
        self._build(); self.grab_set(); self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.update_idletasks()
        w,h = 420,500
        self.geometry(f"{w}x{h}+{(self.winfo_screenwidth()-w)//2}+{(self.winfo_screenheight()-h)//2}")

    def _build(self):
        # Top banner
        banner = tk.Frame(self, bg=theme.PRIMARY); banner.pack(fill="x", pady=(24,0))
        tk.Label(banner, text="🎓", font=("Segoe UI Emoji",42), bg=theme.PRIMARY, fg="white").pack()
        tk.Label(banner, text=theme.INSTITUTE_NAME, font=(theme.FONT_FAMILY,13,"bold"),
                 bg=theme.PRIMARY, fg="white", wraplength=360, justify="center").pack(pady=(6,2))
        tk.Label(banner, text="Student Management System  ·  Admin Portal",
                 font=theme.FONT_SMALL, bg=theme.PRIMARY, fg=theme.HEADER_SUB).pack(pady=(0,20))

        # White card
        card = tk.Frame(self, bg="white", padx=36, pady=32); card.pack(fill="both", expand=True, padx=24, pady=(0,24))

        def _entry(lbl, show=None):
            tk.Label(card, text=lbl, font=theme.FONT_SMALL_B, fg=theme.TEXT_MID, bg="white", anchor="w").pack(fill="x", pady=(10,2))
            var = tk.StringVar()
            e   = tk.Entry(card, textvariable=var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                           fg=theme.TEXT_DARK, relief="solid", bd=1, insertbackground=theme.ACCENT)
            if show: e.configure(show=show)
            e.pack(fill="x", ipady=6); return var, e

        self._user_var, ue = _entry("Username")
        self._pass_var, pe = _entry("Password", show="●")
        ue.focus_set(); pe.bind("<Return>", lambda e: self._login())

        tk.Frame(card, bg="white", height=6).pack()
        btn = tk.Button(card, text="  Login  ", command=self._login,
                        bg=theme.PRIMARY, fg="white", font=theme.FONT_BODY_B,
                        relief="flat", padx=0, pady=10, cursor="hand2",
                        activebackground=theme.PRIMARY_DARK, activeforeground="white")
        btn.pack(fill="x")

        self._err = tk.Label(card, text="", font=theme.FONT_SMALL, fg=theme.DANGER, bg="white")
        self._err.pack(pady=(8,0))
        tk.Label(card, text="Default: admin / admin123", font=("Segoe UI",8), fg=theme.TEXT_HINT, bg="white").pack(pady=(16,0))

    def _login(self):
        u,p = self._user_var.get().strip(), self._pass_var.get()
        if not u or not p: self._err.config(text="Please enter username and password."); return
        if db.verify_login(u, p):
            self.success = True; self.username = u; self.destroy()
        else:
            self._err.config(text="Invalid credentials. Please try again."); self._pass_var.set("")

    def _on_close(self): self.success = False; self.destroy()
