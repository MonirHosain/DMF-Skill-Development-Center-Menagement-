"""
widgets.py  -  Reusable UI components  -  DMF Skill Development Center v3
StyledTable (sortable), Card, StatCard, FormField, FormCombo,
Toolbar, StatusBar, buttons, ScrollFrame, SectionHeader, Divider
"""
import tkinter as tk
from tkinter import ttk
import theme

# ── ttk Style bootstrap ──────────────────────────────────────────────────────
def apply_styles():
    style = ttk.Style(); style.theme_use("clam")
    style.configure("Treeview", background=theme.TBL_ROW_ODD, foreground=theme.TEXT_DARK,
                    rowheight=theme.TBL_ROW_HEIGHT, fieldbackground=theme.TBL_ROW_ODD,
                    font=theme.FONT_BODY, borderwidth=0, relief="flat")
    style.configure("Treeview.Heading", background=theme.TBL_HEAD_BG, foreground=theme.TBL_HEAD_FG,
                    font=theme.FONT_BODY_B, relief="flat", padding=(8,6))
    style.map("Treeview",
              background=[("selected", theme.TBL_SEL_BG)],
              foreground=[("selected", theme.TBL_SEL_FG)])
    style.map("Treeview.Heading",
              background=[("active", theme.PRIMARY_LIGHT)],
              foreground=[("active","#ffffff")])
    style.configure("Vertical.TScrollbar", background=theme.BG_ALT, troughcolor=theme.BG,
                    arrowcolor=theme.TEXT_LIGHT, borderwidth=0, width=10)
    style.configure("TCombobox", fieldbackground=theme.INPUT_BG, background=theme.INPUT_BG,
                    foreground=theme.TEXT_DARK, borderwidth=1, relief="solid", padding=(6,4))
    style.map("TCombobox", fieldbackground=[("readonly",theme.INPUT_BG)],
              foreground=[("readonly",theme.TEXT_DARK)])
    style.configure("TSeparator", background=theme.DIVIDER)
    style.configure("TNotebook", background=theme.BG, borderwidth=0)
    style.configure("TNotebook.Tab", background=theme.BG_ALT, foreground=theme.TEXT_MID,
                    padding=(14,6), font=theme.FONT_BODY_B)
    style.map("TNotebook.Tab", background=[("selected",theme.CARD_BG)],
              foreground=[("selected",theme.PRIMARY)])

# ── StyledTable (sortable treeview) ─────────────────────────────────────────
class StyledTable(ttk.Treeview):
    def __init__(self, parent, columns, show="headings", **kw):
        super().__init__(parent, columns=columns, show=show, **kw)
        self._sort_col = None; self._sort_asc = True
        self.tag_configure("odd",  background=theme.TBL_ROW_ODD)
        self.tag_configure("even", background=theme.TBL_ROW_EVEN)
        self.tag_configure("due",  background="#fff3e0", foreground="#b71c1c")
        self.tag_configure("paid", background="#e8f5e9", foreground="#1b5e20")
        for col in columns:
            self.heading(col, text=col, command=lambda c=col: self._sort_by(c))
            self.column(col, anchor="center", minwidth=50)

    def _sort_by(self, col):
        if self._sort_col == col: self._sort_asc = not self._sort_asc
        else: self._sort_col = col; self._sort_asc = True
        data = [(self.set(k,col), k) for k in self.get_children("")]
        try:
            data.sort(key=lambda x: float(x[0].replace(",","").replace("৳","").replace(" ","")), reverse=not self._sort_asc)
        except ValueError:
            data.sort(key=lambda x: x[0].lower(), reverse=not self._sort_asc)
        for idx,(_, k) in enumerate(data): self.move(k,"",idx)
        self.recolor()
        for c in self["columns"]:
            base = c.rstrip(" ▲▼")
            self.heading(c, text=(c + (" ▲" if self._sort_asc else " ▼")) if c==col or base==col else c)

    def recolor(self):
        for i, iid in enumerate(self.get_children()):
            if "due" not in self.item(iid,"tags") and "paid" not in self.item(iid,"tags"):
                self.item(iid, tags=("even" if i%2==0 else "odd",))

    def clear(self): self.delete(*self.get_children())

    def add_row(self, values, tag=None, iid=None):
        tags = (tag,) if tag else ()
        item_id = self.insert("","end", iid=iid, values=values, tags=tags)
        if not tag: self.recolor()
        return item_id

    def get_selected_values(self):
        sel = self.selection()
        return self.item(sel[0])["values"] if sel else None

    def get_selected_tags(self):
        sel = self.selection()
        return self.item(sel[0])["tags"] if sel else ()

# ── Card ─────────────────────────────────────────────────────────────────────
class Card(tk.Frame):
    def __init__(self, parent, title=None, title_color=None, **kw):
        kw.setdefault("bg", theme.CARD_BG)
        super().__init__(parent, highlightthickness=1,
                         highlightbackground=theme.CARD_BORDER, bd=0, relief="flat", **kw)
        if title:
            hdr = tk.Frame(self, bg=theme.CARD_BG)
            hdr.pack(fill="x", padx=theme.PAD_MD, pady=(theme.PAD_MD,0))
            tk.Label(hdr, text=title, font=theme.FONT_H2,
                     fg=title_color or theme.PRIMARY, bg=theme.CARD_BG).pack(side="left", anchor="w")
            ttk.Separator(self, orient="horizontal").pack(fill="x", padx=theme.PAD_MD, pady=(theme.PAD_SM,0))
        self.inner = tk.Frame(self, bg=theme.CARD_BG)
        self.inner.pack(fill="both", expand=True, padx=theme.PAD_MD if not title else 0, pady=theme.PAD_MD if not title else 0)

# ── StatCard ─────────────────────────────────────────────────────────────────
class StatCard(tk.Frame):
    def __init__(self, parent, label, value="—", icon="", color=None, **kw):
        color = color or theme.ACCENT
        super().__init__(parent, bg=theme.CARD_BG, highlightthickness=1,
                         highlightbackground=theme.CARD_BORDER, **kw)
        tk.Frame(self, bg=color, width=5).pack(side="left", fill="y")
        inner = tk.Frame(self, bg=theme.CARD_BG)
        inner.pack(side="left", fill="both", expand=True, padx=theme.PAD_LG, pady=theme.PAD_MD)
        top = tk.Frame(inner, bg=theme.CARD_BG); top.pack(anchor="w")
        if icon: tk.Label(top, text=icon, font=("Segoe UI Emoji",13), bg=theme.CARD_BG, fg=color).pack(side="left", padx=(0,5))
        tk.Label(top, text=label, font=theme.FONT_STAT_LBL, fg=theme.TEXT_MID, bg=theme.CARD_BG).pack(side="left")
        self._val_var = tk.StringVar(value=str(value))
        tk.Label(inner, textvariable=self._val_var, font=theme.FONT_STAT_NUM, fg=color, bg=theme.CARD_BG).pack(anchor="w", pady=(2,0))

    def update_value(self, v): self._val_var.set(str(v))

# ── SectionHeader ─────────────────────────────────────────────────────────────
class SectionHeader(tk.Frame):
    def __init__(self, parent, title, subtitle=""):
        super().__init__(parent, bg=theme.HEADER_BG)
        inner = tk.Frame(self, bg=theme.HEADER_BG); inner.pack(fill="x", padx=theme.PAD_XL, pady=theme.PAD_MD)
        tk.Label(inner, text=title, font=theme.FONT_TITLE, fg=theme.HEADER_FG, bg=theme.HEADER_BG).pack(side="left")
        if subtitle:
            tk.Label(inner, text=f"  {subtitle}", font=theme.FONT_SMALL, fg=theme.HEADER_SUB, bg=theme.HEADER_BG).pack(side="left", pady=(4,0))

# ── Form fields ───────────────────────────────────────────────────────────────
class FormField(tk.Frame):
    def __init__(self, parent, label, required=False, width=None, **kw):
        super().__init__(parent, bg=theme.CARD_BG)
        tk.Label(self, text=label+(" *" if required else ""), font=theme.FONT_SMALL_B,
                 fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", pady=(0,2))
        self.var = tk.StringVar()
        opts = dict(textvariable=self.var, font=theme.FONT_BODY, bg=theme.INPUT_BG,
                    fg=theme.TEXT_DARK, relief="solid", bd=1, insertbackground=theme.ACCENT)
        if width: opts["width"] = width
        self.entry = tk.Entry(self, **opts, **kw)
        self.entry.pack(fill="x", ipady=5)

    def get(self): return self.var.get().strip()
    def set(self, v): self.var.set(v)
    def clear(self): self.var.set("")
    def focus(self): self.entry.focus_set()

class FormCombo(tk.Frame):
    def __init__(self, parent, label, values=(), required=False):
        super().__init__(parent, bg=theme.CARD_BG)
        tk.Label(self, text=label+(" *" if required else ""), font=theme.FONT_SMALL_B,
                 fg=theme.TEXT_MID, bg=theme.CARD_BG, anchor="w").pack(fill="x", pady=(0,2))
        self.var = tk.StringVar()
        self.combo = ttk.Combobox(self, textvariable=self.var, values=list(values),
                                   font=theme.FONT_BODY, state="readonly")
        self.combo.pack(fill="x")

    def get(self): return self.var.get().strip()
    def set(self, v): self.var.set(v)
    def set_values(self, vals): self.combo["values"] = list(vals)
    def bind_change(self, fn): self.combo.bind("<<ComboboxSelected>>", fn)

# ── Buttons ───────────────────────────────────────────────────────────────────
def _darken(h, f=0.82):
    h = h.lstrip("#"); r,g,b = int(h[0:2],16),int(h[2:4],16),int(h[4:6],16)
    return "#{:02x}{:02x}{:02x}".format(int(r*f),int(g*f),int(b*f))

def make_btn(parent, text, cmd, color=None, fg="white", icon="", small=False, **kw):
    color = color or theme.ACCENT
    label = f"{icon}  {text}".strip() if icon else text
    fs,py,px = (9,4,10) if small else (10,7,16)
    btn = tk.Button(parent, text=label, command=cmd, bg=color, fg=fg,
                    font=(theme.FONT_FAMILY,fs,"bold"), relief="flat", bd=0,
                    padx=px, pady=py, cursor="hand2",
                    activebackground=_darken(color), activeforeground=fg, **kw)
    btn.bind("<Enter>", lambda e,b=btn,c=color: b.config(bg=_darken(c)))
    btn.bind("<Leave>", lambda e,b=btn,c=color: b.config(bg=c))
    return btn

# ── Toolbar ───────────────────────────────────────────────────────────────────
class Toolbar(tk.Frame):
    def __init__(self, parent, search_cmd=None, search_hint="Search…"):
        super().__init__(parent, bg=theme.CARD_BG, pady=theme.PAD_SM, padx=theme.PAD_MD)
        self._search_var = tk.StringVar()
        self._search_hint = search_hint
        self._ignore_search_trace = False
        if search_cmd is not None:
            self._search_cmd = search_cmd
            sf = tk.Frame(self, bg=theme.CARD_BG, highlightthickness=1, highlightbackground=theme.INPUT_BORDER)
            sf.pack(side="left")
            tk.Label(sf, text="🔍", font=("Segoe UI Emoji",10), bg=theme.CARD_BG, fg=theme.TEXT_LIGHT, padx=6).pack(side="left")
            e = tk.Entry(sf, textvariable=self._search_var, font=theme.FONT_BODY, bg=theme.CARD_BG,
                         fg=theme.TEXT_DARK, relief="flat", bd=0, width=22)
            e.insert(0, search_hint); e.config(fg=theme.TEXT_HINT)
            e.bind("<FocusIn>",  self._on_search_focus_in)
            e.bind("<FocusOut>", self._on_search_focus_out)
            e.pack(side="left", ipady=5, pady=2, padx=(0,6))
            self._search_var.trace_add("write", lambda *_: self._on_search_change())
        self._right = tk.Frame(self, bg=theme.CARD_BG); self._right.pack(side="right")

    def add_btn(self, text, cmd, color=None, icon="", small=False):
        btn = make_btn(self._right, text, cmd, color=color, icon=icon, small=small)
        btn.pack(side="left", padx=3, pady=2); return btn

    def _on_search_focus_in(self, event):
        entry = event.widget
        if entry.get() == self._search_hint:
            self._ignore_search_trace = True
            entry.delete(0, "end")
            entry.config(fg=theme.TEXT_DARK)
            self._ignore_search_trace = False

    def _on_search_focus_out(self, event):
        entry = event.widget
        if not entry.get():
            self._ignore_search_trace = True
            entry.insert(0, self._search_hint)
            entry.config(fg=theme.TEXT_HINT)
            self._ignore_search_trace = False

    def _on_search_change(self):
        if not self._ignore_search_trace and hasattr(self, "_search_cmd"):
            self._search_cmd(self.get_search())

    def get_search(self):
        v = self._search_var.get()
        return "" if v in ("", self._search_hint) else v

# ── StatusBar ─────────────────────────────────────────────────────────────────
class StatusBar(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=theme.BG, height=28); self.pack_propagate(False)
        self._var = tk.StringVar()
        self._dot = tk.Label(self, text="●", font=("Segoe UI",8), bg=theme.BG, fg=theme.SUCCESS)
        self._dot.pack(side="left", padx=(12,4))
        tk.Label(self, textvariable=self._var, font=theme.FONT_SMALL, fg=theme.TEXT_MID, bg=theme.BG, anchor="w").pack(side="left")
        self._after = None

    def show(self, msg, color=None):
        color = color or theme.SUCCESS
        if self._after: self.after_cancel(self._after)
        self._dot.config(fg=color); self._var.set(msg)
        self._after = self.after(5000, lambda: (self._var.set(""), self._dot.config(fg=theme.SUCCESS)))

    def error(self, msg): self.show(f"✖  {msg}", color=theme.DANGER)

# ── ScrollFrame ───────────────────────────────────────────────────────────────
class ScrollFrame(tk.Frame):
    def __init__(self, parent, bg=None, **kw):
        bg = bg or theme.CARD_BG; super().__init__(parent, bg=bg, **kw)
        canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.inner = tk.Frame(canvas, bg=bg)
        self.inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=self.inner, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1*(e.delta//120),"units"))

# Backwards-compat aliases kept from v1/v2
def make_button(parent, text, cmd, color=None, fg="white", icon="", **kw):
    return make_btn(parent, text, cmd, color=color, fg=fg, icon=icon, **kw)

class LabeledEntry(FormField):
    pass

class LabeledCombo(FormCombo):
    pass
