"""
panel_employees.py  -  Employee & Signature Management  -  DMF v3
Add/Edit/Delete employees with signature image upload and live preview.
"""
import os, shutil, tkinter as tk
from tkinter import ttk, messagebox, filedialog
import theme, widgets as W, database as db

SIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signatures")

class EmployeesPanel(tk.Frame):
    def __init__(self, parent, status_bar):
        super().__init__(parent, bg=theme.BG)
        self._sb = status_bar; self._sel_id = None; self._sig_path = None
        self._build()

    def _build(self):
        W.SectionHeader(self,"👤  Employees & Signatures","Manage staff and receipt signatures").pack(fill="x")
        body = tk.Frame(self, bg=theme.BG); body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=2); body.columnconfigure(1, weight=3); body.rowconfigure(0, weight=1)

        # ── Left: form ────────────────────────────────────────────────────
        fc = W.Card(body, title="Employee Details"); fc.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        f  = tk.Frame(fc.inner, bg=theme.CARD_BG, padx=16, pady=12); f.pack(fill="both", expand=True)

        self._name_f = W.FormField(f, "Full Name", required=True); self._name_f.pack(fill="x", pady=4)
        self._role_f = W.FormField(f, "Role / Designation", required=True); self._role_f.pack(fill="x", pady=4)

        # Signature upload
        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=8)
        tk.Label(f, text="Signature Image", font=theme.FONT_H3, fg=theme.PRIMARY, bg=theme.CARD_BG).pack(anchor="w", pady=(0,4))
        tk.Label(f, text="Upload a clear signature image (PNG/JPG with transparent or white background).",
                 font=("Segoe UI",8), fg=theme.TEXT_HINT, bg=theme.CARD_BG, wraplength=260, justify="left").pack(anchor="w", pady=(0,8))

        # Preview box
        self._preview_lbl = tk.Label(f, text="No signature", font=theme.FONT_SMALL,
                                      fg=theme.TEXT_HINT, bg=theme.BG_ALT, relief="solid", bd=1,
                                      width=28, height=4, anchor="center")
        self._preview_lbl.pack(pady=(0,8))

        sig_row = tk.Frame(f, bg=theme.CARD_BG); sig_row.pack(fill="x")
        self._sig_lbl = tk.Label(sig_row, text="No file chosen", font=("Segoe UI",8),
                                  fg=theme.TEXT_HINT, bg=theme.CARD_BG, anchor="w")
        self._sig_lbl.pack(side="left", fill="x", expand=True)
        W.make_btn(sig_row, "Upload", self._pick_sig, icon="📷", color=theme.ACCENT2, small=True).pack(side="right")
        W.make_btn(sig_row, "Clear",  self._clear_sig, color=theme.TEXT_LIGHT, small=True).pack(side="right", padx=(0,4))

        tk.Frame(f, bg=theme.DIVIDER, height=1).pack(fill="x", pady=10)
        btn_fr = tk.Frame(f, bg=theme.CARD_BG); btn_fr.pack(fill="x")
        W.make_btn(btn_fr, "Save Employee", self._save, icon="💾", color=theme.SUCCESS).pack(side="left")
        W.make_btn(btn_fr, "Clear Form",    self._clear_form, color=theme.TEXT_LIGHT).pack(side="left", padx=(8,0))
        self._mode_lbl = tk.Label(f, text="Mode: Add New", font=theme.FONT_SMALL, fg=theme.TEXT_LIGHT, bg=theme.CARD_BG)
        self._mode_lbl.pack(anchor="w", pady=(8,0))

        # ── Right: table ──────────────────────────────────────────────────
        tc = W.Card(body); tc.grid(row=0, column=1, sticky="nsew")
        tc.inner.rowconfigure(1, weight=1); tc.inner.columnconfigure(0, weight=1)
        tb = W.Toolbar(tc.inner, search_cmd=self._search, search_hint="Search employees…")
        tb.grid(row=0, column=0, sticky="ew")
        tb.add_btn("Edit",   self._edit,   color=theme.ACCENT2, icon="✏️")
        tb.add_btn("Delete", self._delete, color=theme.DANGER,  icon="🗑")

        cols = ("#","Name","Role","Signature")
        self._table = W.StyledTable(tc.inner, columns=cols)
        for c,w in zip(cols,[40,180,150,100]):
            self._table.column(c, width=w, anchor="center" if c in ("#","Signature") else "w")
        sb2 = ttk.Scrollbar(tc.inner, orient="vertical", command=self._table.yview)
        self._table.configure(yscrollcommand=sb2.set)
        self._table.grid(row=1, column=0, sticky="nsew", padx=(8,0), pady=8)
        sb2.grid(row=1, column=1, sticky="ns", pady=8)
        self._table.bind("<<TreeviewSelect>>", self._on_select)
        self._load_table()

    def _pick_sig(self):
        path = filedialog.askopenfilename(title="Select Signature Image",
               filetypes=[("Image files","*.png *.jpg *.jpeg *.bmp")])
        if path:
            self._sig_path = path
            self._sig_lbl.config(text=os.path.basename(path), fg=theme.TEXT_DARK)
            self._show_preview(path)

    def _show_preview(self, path):
        try:
            from PIL import Image, ImageTk
            img = Image.open(path).convert("RGBA").resize((200,60), Image.LANCZOS)
            bg  = Image.new("RGB", img.size, (240,244,248))
            bg.paste(img, mask=img.split()[3] if img.mode=="RGBA" else None)
            ph  = ImageTk.PhotoImage(bg)
            self._preview_lbl.config(image=ph, text=""); self._preview_lbl._img = ph
        except Exception:
            self._preview_lbl.config(text="Preview not available", image="")

    def _clear_sig(self):
        self._sig_path = None
        self._sig_lbl.config(text="No file chosen", fg=theme.TEXT_HINT)
        self._preview_lbl.config(text="No signature", image="")

    def _save(self):
        name = self._name_f.get(); role = self._role_f.get()
        if not name: messagebox.showwarning("Validation","Name is required.", parent=self); return
        if not role: messagebox.showwarning("Validation","Role is required.", parent=self); return
        stored = self._sig_path
        if self._sig_path and os.path.exists(self._sig_path):
            os.makedirs(SIG_DIR, exist_ok=True)
            ext  = os.path.splitext(self._sig_path)[1]
            dest = os.path.join(SIG_DIR, name.replace(" ","_")+ext)
            if self._sig_path != dest: shutil.copy2(self._sig_path, dest)
            stored = dest
        elif self._sel_id:
            # Keep existing sig if not changed
            row = db.get_employee_by_id(self._sel_id)
            if row: stored = row.get("signature_path")
        data = {"name":name,"role":role,"signature_path":stored}
        try:
            if self._sel_id: db.update_employee(self._sel_id, data); self._sb.show(f"Employee '{name}' updated.")
            else:            db.add_employee(data);                   self._sb.show(f"Employee '{name}' added.")
            self._clear_form(); self._load_table()
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)

    def _edit(self):
        if not self._sel_id: messagebox.showwarning("No Selection","Select an employee.", parent=self); return
        row = db.get_employee_by_id(self._sel_id)
        if not row: return
        self._name_f.set(row["name"]); self._role_f.set(row["role"])
        sig = row.get("signature_path","")
        if sig and os.path.exists(sig):
            self._sig_path = sig; self._sig_lbl.config(text=os.path.basename(sig), fg=theme.TEXT_DARK)
            self._show_preview(sig)
        self._mode_lbl.config(text=f"Mode: Editing — {row['name']}")

    def _delete(self):
        if not self._sel_id: messagebox.showwarning("No Selection","Select an employee.", parent=self); return
        row = db.get_employee_by_id(self._sel_id)
        if messagebox.askyesno("Confirm Delete",f"Delete employee '{row['name']}'?", parent=self):
            db.delete_employee(self._sel_id); self._clear_form(); self._load_table()
            self._sb.show(f"Employee deleted.", color=theme.DANGER)

    def _on_select(self, event=None):
        vals = self._table.get_selected_values()
        if vals:
            for r in db.get_all_employees():
                if r["name"] == vals[1]: self._sel_id = r["id"]; break

    def _clear_form(self):
        self._name_f.clear(); self._role_f.clear(); self._clear_sig()
        self._sel_id = None; self._mode_lbl.config(text="Mode: Add New")

    def _search(self, query): self._load_table(query)

    def _load_table(self, query=""):
        self._table.clear()
        for i, r in enumerate(db.get_all_employees(), 1):
            if query and query.lower() not in r["name"].lower() and query.lower() not in r["role"].lower(): continue
            sig_status = "✔ Uploaded" if r.get("signature_path") and os.path.exists(r.get("signature_path","")) else "✗ None"
            self._table.add_row((i, r["name"], r["role"], sig_status))

    def refresh(self): self._load_table()
