import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import csv
import json
from collections import defaultdict
import queue
import re
# ─── Color Palette ────────────────────────────────────────────────────────────
BG_DARK    = "#0D1117"
BG_CARD    = "#161B22"
BG_INPUT   = "#21262D"
BORDER     = "#30363D"
ACCENT     = "#58A6FF"
ACCENT2    = "#3FB950"
WARN       = "#D29922"
ERROR      = "#F85149"
TEXT_PRI   = "#E6EDF3"
TEXT_SEC   = "#8B949E"
TEXT_MONO  = "#79C0FF"
FONT_UI    = ("Segoe UI", 10)
FONT_MONO  = ("Consolas", 9)
FONT_HEAD  = ("Segoe UI", 12, "bold")
FONT_TITLE = ("Segoe UI", 18, "bold")
class SEOAuditor:
    def __init__(self, root):
        self.root = root
        self.root.title("SEO Auditor")
        self.root.geometry("1200x820")
        self.root.configure(bg=BG_DARK)
        self.root.minsize(900, 600)
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (SEOAuditor/1.0; +https://github.com/seo-auditor)"
        })
        self.queue = queue.Queue()
        self.is_running = False
        self.visited_urls = set()
        self.all_issues = []
        self.pages_data = []
        self.redirects_data = []
        self.link_source_map = {}
        self._apply_styles()
        self._build_ui()
        self._poll_queue()
    # ── Styles ────────────────────────────────────────────────────────────────
    def _apply_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BG_DARK)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure("TLabel", background=BG_DARK, foreground=TEXT_PRI, font=FONT_UI)
        style.configure("Card.TLabel", background=BG_CARD, foreground=TEXT_PRI, font=FONT_UI)
        style.configure("Muted.TLabel", background=BG_CARD, foreground=TEXT_SEC, font=FONT_UI)
        style.configure("Accent.TLabel", background=BG_CARD, foreground=ACCENT, font=FONT_HEAD)
        style.configure("TButton", background=ACCENT, foreground="#0D1117",
                        font=("Segoe UI", 10, "bold"), borderwidth=0, focuscolor="none")
        style.map("TButton",
                  background=[("active", "#79C0FF"), ("disabled", BG_INPUT)],
                  foreground=[("disabled", TEXT_SEC)])
        style.configure("Stop.TButton", background=ERROR, foreground="white",
                        font=("Segoe UI", 10, "bold"), borderwidth=0, focuscolor="none")
        style.map("Stop.TButton", background=[("active", "#FF6B6B")])
        style.configure("Export.TButton", background=BG_INPUT, foreground=TEXT_PRI,
                        font=FONT_UI, borderwidth=1, focuscolor="none")
        style.map("Export.TButton", background=[("active", BORDER)])
        style.configure("Treeview", background=BG_CARD, foreground=TEXT_PRI,
                        fieldbackground=BG_CARD, borderwidth=0, rowheight=26, font=FONT_UI)
        style.configure("Treeview.Heading", background=BG_INPUT, foreground=TEXT_SEC,
                        borderwidth=0, font=("Segoe UI", 9, "bold"))
        style.map("Treeview",
                  background=[("selected", "#1F3A5F")],
                  foreground=[("selected", TEXT_PRI)])
        style.configure("TProgressbar", background=ACCENT, troughcolor=BG_INPUT, borderwidth=0)
        style.configure("TNotebook", background=BG_DARK, borderwidth=0)
        style.configure("TNotebook.Tab", background=BG_INPUT, foreground=TEXT_SEC,
                        padding=[14, 6], font=FONT_UI, borderwidth=0)
        style.map("TNotebook.Tab",
                  background=[("selected", BG_CARD)],
                  foreground=[("selected", TEXT_PRI)])
        style.configure("TCheckbutton", background=BG_CARD, foreground=TEXT_PRI, font=FONT_UI)
        style.configure("TSpinbox", background=BG_INPUT, foreground=TEXT_PRI,
                        fieldbackground=BG_INPUT, borderwidth=1)
        style.configure("TCombobox", background=BG_INPUT, foreground=TEXT_PRI,
                        fieldbackground=BG_INPUT, selectbackground=BG_INPUT,
                        selectforeground=TEXT_PRI)
    # ── UI Build ───────────────────────────────────────────────────────────────
    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG_DARK, pady=16)
        header.pack(fill="x", padx=24)
        tk.Label(header, text="⬡  SEO Auditor", bg=BG_DARK, fg=TEXT_PRI,
                 font=FONT_TITLE).pack(side="left")
        tk.Label(header, text="v1.0", bg=BG_DARK, fg=TEXT_SEC,
                 font=("Segoe UI", 9)).pack(side="left", padx=(6, 0), pady=(6, 0))
        url_card = tk.Frame(self.root, bg=BG_CARD, bd=1, relief="flat",
                            highlightbackground=BORDER, highlightthickness=1)
        url_card.pack(fill="x", padx=24, pady=(0, 12))
        url_inner = tk.Frame(url_card, bg=BG_CARD, pady=14, padx=18)
        url_inner.pack(fill="x")
        tk.Label(url_inner, text="Target URL", bg=BG_CARD, fg=TEXT_SEC,
                 font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 4))
        url_frame = tk.Frame(url_inner, bg=BG_CARD)
        url_frame.grid(row=1, column=0, sticky="ew")
        url_inner.columnconfigure(0, weight=1)
        self.url_var = tk.StringVar(value="https://")
        url_entry = tk.Entry(url_frame, textvariable=self.url_var, bg=BG_INPUT, fg=TEXT_PRI,
                             insertbackground=ACCENT, relief="flat", font=("Consolas", 11),
                             bd=0, highlightthickness=1, highlightbackground=BORDER,
                             highlightcolor=ACCENT)
        url_entry.pack(side="left", fill="x", expand=True, ipady=8, ipadx=10)
        url_entry.bind("<Return>", lambda e: self._start_audit())
        self.audit_btn = ttk.Button(url_frame, text="Run Audit", command=self._start_audit)
        self.audit_btn.pack(side="left", padx=(8, 0), ipady=4, ipadx=8)
        self.stop_btn = ttk.Button(url_frame, text="Stop", command=self._stop_audit,
                                   style="Stop.TButton", state="disabled")
        self.stop_btn.pack(side="left", padx=(6, 0), ipady=4, ipadx=8)
        opts = tk.Frame(url_inner, bg=BG_CARD)
        opts.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        tk.Label(opts, text="Depth:", bg=BG_CARD, fg=TEXT_SEC, font=FONT_UI).pack(side="left")
        self.depth_var = tk.IntVar(value=3)
        tk.Spinbox(opts, from_=1, to=10, textvariable=self.depth_var, width=4,
                   bg=BG_INPUT, fg=TEXT_PRI, insertbackground=ACCENT, relief="flat",
                   buttonbackground=BG_INPUT, font=FONT_UI).pack(side="left", padx=(4, 16))
        tk.Label(opts, text="Max pages:", bg=BG_CARD, fg=TEXT_SEC, font=FONT_UI).pack(side="left")
        self.max_pages_var = tk.IntVar(value=50)
        tk.Spinbox(opts, from_=1, to=500, textvariable=self.max_pages_var, width=5,
                   bg=BG_INPUT, fg=TEXT_PRI, insertbackground=ACCENT, relief="flat",
                   buttonbackground=BG_INPUT, font=FONT_UI).pack(side="left", padx=(4, 16))
        tk.Label(opts, text="Timeout (s):", bg=BG_CARD, fg=TEXT_SEC, font=FONT_UI).pack(side="left")
        self.timeout_var = tk.IntVar(value=10)
        tk.Spinbox(opts, from_=3, to=60, textvariable=self.timeout_var, width=4,
                   bg=BG_INPUT, fg=TEXT_PRI, insertbackground=ACCENT, relief="flat",
                   buttonbackground=BG_INPUT, font=FONT_UI).pack(side="left", padx=(4, 16))
        self.follow_external = tk.BooleanVar(value=False)
        tk.Checkbutton(opts, text="Check external links", variable=self.follow_external,
                       bg=BG_CARD, fg=TEXT_SEC, selectcolor=BG_INPUT,
                       activebackground=BG_CARD, font=FONT_UI).pack(side="left")
        prog_frame = tk.Frame(self.root, bg=BG_DARK, pady=0)
        prog_frame.pack(fill="x", padx=24)
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(prog_frame, variable=self.progress_var,
                                            maximum=100, mode="indeterminate")
        self.progress_bar.pack(fill="x")
        self.status_var = tk.StringVar(value="Ready — enter a URL and click Run Audit")
        tk.Label(self.root, textvariable=self.status_var, bg=BG_DARK, fg=TEXT_SEC,
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=24, pady=(4, 0))
        stats_frame = tk.Frame(self.root, bg=BG_DARK)
        stats_frame.pack(fill="x", padx=24, pady=8)
        self.stat_widgets = {}
        stats = [
            ("pages",     "Pages Crawled",  "0", ACCENT),
            ("issues",    "Total Issues",   "0", ERROR),
            ("warnings",  "Warnings",       "0", WARN),
            ("broken",    "Broken Links",   "0", ERROR),
            ("redirects", "Redirects",      "0", TEXT_MONO),
            ("score",     "SEO Score",      "—", ACCENT2),
        ]
        for key, label, val, color in stats:
            card = tk.Frame(stats_frame, bg=BG_CARD, bd=1, relief="flat",
                            highlightbackground=BORDER, highlightthickness=1)
            card.pack(side="left", padx=(0, 8), ipadx=14, ipady=10)
            num = tk.Label(card, text=val, bg=BG_CARD, fg=color,
                           font=("Segoe UI", 20, "bold"))
            num.pack()
            tk.Label(card, text=label, bg=BG_CARD, fg=TEXT_SEC,
                     font=("Segoe UI", 8)).pack()
            self.stat_widgets[key] = num
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=24, pady=(0, 12))
        self._build_issues_tab()
        self._build_pages_tab()
        self._build_redirects_tab()
        self._build_log_tab()
        export_bar = tk.Frame(self.root, bg=BG_DARK)
        export_bar.pack(fill="x", padx=24, pady=(0, 14))
        ttk.Button(export_bar, text="Export CSV", style="Export.TButton",
                   command=lambda: self._export("csv")).pack(side="left", padx=(0, 8))
        ttk.Button(export_bar, text="Export JSON", style="Export.TButton",
                   command=lambda: self._export("json")).pack(side="left")
        tk.Label(export_bar, text="© SEO Auditor — desktop edition", bg=BG_DARK,
                 fg=TEXT_SEC, font=("Segoe UI", 8)).pack(side="right")
    def _build_issues_tab(self):
        frame = ttk.Frame(self.notebook, style="Card.TFrame")
        self.notebook.add(frame, text="  Issues  ")
        # Filter bar
        filter_bar = tk.Frame(frame, bg=BG_CARD, pady=8)
        filter_bar.pack(fill="x", padx=12)
        tk.Label(filter_bar, text="Filter:", bg=BG_CARD, fg=TEXT_SEC, font=FONT_UI).pack(side="left")
        self.filter_var = tk.StringVar()
        self.filter_var.trace_add("write", self._filter_issues)
        filter_entry = tk.Entry(filter_bar, textvariable=self.filter_var, bg=BG_INPUT,
                                fg=TEXT_PRI, insertbackground=ACCENT, relief="flat",
                                font=FONT_UI, bd=0, highlightthickness=1,
                                highlightbackground=BORDER, highlightcolor=ACCENT, width=30)
        filter_entry.pack(side="left", padx=(6, 16), ipady=4, ipadx=6)
        self.severity_var = tk.StringVar(value="All")
        sev_combo = ttk.Combobox(filter_bar, textvariable=self.severity_var,
                                 values=["All", "Error", "Warning", "Info"],
                                 state="readonly", width=10)
        sev_combo.pack(side="left")
        sev_combo.bind("<<ComboboxSelected>>", self._filter_issues)
        # Hint label
        tk.Label(filter_bar,
                 text="  Right-click a broken link row to copy URL / source page",
                 bg=BG_CARD, fg=TEXT_SEC, font=("Segoe UI", 8)).pack(side="right", padx=8)
        # Treeview — added "source" column
        cols = ("severity", "type", "url", "detail", "source")
        self.issues_tree = ttk.Treeview(frame, columns=cols, show="headings",
                                        selectmode="extended")
        self.issues_tree.heading("severity", text="Severity")
        self.issues_tree.heading("type",     text="Issue Type")
        self.issues_tree.heading("url",      text="URL")
        self.issues_tree.heading("detail",   text="Details")
        self.issues_tree.heading("source",   text="Found On (Source Page)")
        self.issues_tree.column("severity", width=80,  minwidth=70,  stretch=False)
        self.issues_tree.column("type",     width=180, minwidth=140, stretch=False)
        self.issues_tree.column("url",      width=320, minwidth=200)
        self.issues_tree.column("detail",   width=220, minwidth=120)
        self.issues_tree.column("source",   width=280, minwidth=140)
        self.issues_tree.tag_configure("error",   foreground=ERROR)
        self.issues_tree.tag_configure("warning", foreground=WARN)
        self.issues_tree.tag_configure("info",    foreground=ACCENT)
        # Right-click context menu
        self._issues_menu = tk.Menu(self.root, tearoff=0, bg=BG_INPUT, fg=TEXT_PRI,
                                    activebackground=ACCENT, activeforeground=BG_DARK,
                                    font=FONT_UI, bd=0, relief="flat")
        self._issues_menu.add_command(label="⧉  Copy Broken Link URL",
                                      command=lambda: self._copy_issue_field("url"))
        self._issues_menu.add_command(label="⧉  Copy Source Page URL",
                                      command=lambda: self._copy_issue_field("source"))
        self._issues_menu.add_separator()
        self._issues_menu.add_command(label="⧉  Copy Both (tab-separated)",
                                      command=lambda: self._copy_issue_field("both"))
        self.issues_tree.bind("<Button-3>", self._on_issues_right_click)
        # Status bar for copy feedback
        detail_frame = tk.Frame(frame, bg=BG_INPUT, pady=6, padx=10)
        detail_frame.pack(fill="x", padx=12, pady=(4, 8))
        tk.Label(detail_frame, text="⧉", bg=BG_INPUT, fg=ACCENT,
                 font=("Segoe UI", 11)).pack(side="left")
        tk.Label(detail_frame, text=" Right-click any row to copy",
                 bg=BG_INPUT, fg=TEXT_SEC,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self.issues_copy_var = tk.StringVar(value="")
        self.issues_copy_lbl = tk.Label(detail_frame, textvariable=self.issues_copy_var,
                                        bg=BG_INPUT, fg=ACCENT2, font=FONT_MONO)
        self.issues_copy_lbl.pack(side="left", padx=(16, 0))
        vsb = ttk.Scrollbar(frame, orient="vertical",   command=self.issues_tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.issues_tree.xview)
        self.issues_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        hsb.pack(side="bottom", fill="x", padx=12)
        vsb.pack(side="right",  fill="y", pady=(0, 0))
        self.issues_tree.pack(fill="both", expand=True, padx=(12, 0))
    def _on_issues_right_click(self, event):
        row_id = self.issues_tree.identify_row(event.y)
        if not row_id:
            return
        self.issues_tree.selection_set(row_id)
        self._issues_menu.tk_popup(event.x_root, event.y_root)
    def _copy_issue_field(self, field):
        selected = self.issues_tree.selection()
        if not selected:
            return
        vals = self.issues_tree.item(selected[0], "values")
        # cols: severity(0), type(1), url(2), detail(3), source(4)
        broken_url = vals[2] if len(vals) > 2 else ""
        source_url = vals[4] if len(vals) > 4 else ""
        if field == "url":
            text  = broken_url
            label = "Broken Link URL"
        elif field == "source":
            text  = source_url
            label = "Source Page URL"
        else:  # both
            text  = f"{broken_url}\t{source_url}"
            label = "Both URLs"
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        short = text if len(text) <= 90 else text[:87] + "…"
        self.issues_copy_var.set(f"⧉ Copied [{label}]  {short}")
        self.issues_copy_lbl.config(fg=ACCENT2)
        self.root.after(2500, lambda: self.issues_copy_var.set(""))
    def _build_pages_tab(self):
        frame = ttk.Frame(self.notebook, style="Card.TFrame")
        self.notebook.add(frame, text="  Pages  ")
        cols = ("url", "status", "load_time", "title", "meta_desc", "canonical", "h1")
        self.pages_tree = ttk.Treeview(frame, columns=cols, show="headings",
                                       selectmode="browse")
        widths = [380, 70, 90, 180, 120, 200, 140]
        labels = ["URL", "Status", "Load (ms)", "Title", "Meta Desc", "Canonical", "H1 Count"]
        for col, lbl, w in zip(cols, labels, widths):
            self.pages_tree.heading(col, text=lbl)
            self.pages_tree.column(col, width=w, minwidth=60)
        self.pages_tree.tag_configure("ok",   foreground=ACCENT2)
        self.pages_tree.tag_configure("warn", foreground=WARN)
        self.pages_tree.tag_configure("err",  foreground=ERROR)
        vsb = ttk.Scrollbar(frame, orient="vertical",   command=self.pages_tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.pages_tree.xview)
        self.pages_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        hsb.pack(side="bottom", fill="x", padx=12)
        vsb.pack(side="right",  fill="y")
        self.pages_tree.pack(fill="both", expand=True, padx=(12, 0))
    def _build_redirects_tab(self):
        frame = ttk.Frame(self.notebook, style="Card.TFrame")
        self.notebook.add(frame, text="  Redirects  ")
        redir_filter_bar = tk.Frame(frame, bg=BG_CARD, pady=8)
        redir_filter_bar.pack(fill="x", padx=12)
        tk.Label(redir_filter_bar, text="Filter:", bg=BG_CARD, fg=TEXT_SEC,
                 font=FONT_UI).pack(side="left")
        self.redir_filter_var = tk.StringVar()
        self.redir_filter_var.trace_add("write", self._filter_redirects)
        redir_entry = tk.Entry(redir_filter_bar, textvariable=self.redir_filter_var,
                               bg=BG_INPUT, fg=TEXT_PRI, insertbackground=ACCENT,
                               relief="flat", font=FONT_UI, bd=0, highlightthickness=1,
                               highlightbackground=BORDER, highlightcolor=ACCENT, width=30)
        redir_entry.pack(side="left", padx=(6, 16), ipady=4, ipadx=6)
        self.redir_type_var = tk.StringVar(value="All")
        redir_combo = ttk.Combobox(redir_filter_bar, textvariable=self.redir_type_var,
                                   values=["All", "301", "302", "307", "308", "Chain (2+)"],
                                   state="readonly", width=12)
        redir_combo.pack(side="left")
        redir_combo.bind("<<ComboboxSelected>>", self._filter_redirects)
        tk.Label(redir_filter_bar,
                 text="  ⧉ = click cell to copy   "
                      "●  301=Permanent  ●  302/307=Temporary  ●  Chain=multiple hops",
                 bg=BG_CARD, fg=TEXT_SEC, font=("Segoe UI", 8)).pack(side="right", padx=8)
        self._redir_cols = [
            ("orig_url",  "Original URL  ⧉",        280),
            ("status",    "Code  ⧉",                  55),
            ("final_url", "Final URL  ⧉",            280),
            ("hops",      "Hops",                      45),
            ("chain",     "Redirect Chain  ⧉",        300),
            ("found_on",  "Found On (Source Page)  ⧉",280),
        ]
        cols = [c[0] for c in self._redir_cols]
        self.redirects_tree = ttk.Treeview(frame, columns=cols, show="headings",
                                           selectmode="browse")
        for col, hdr, w in self._redir_cols:
            self.redirects_tree.heading(col, text=hdr)
            self.redirects_tree.column(col, width=w, minwidth=50)
        self.redirects_tree.tag_configure("perm",  foreground=ACCENT2)
        self.redirects_tree.tag_configure("temp",  foreground=WARN)
        self.redirects_tree.tag_configure("chain", foreground=ERROR)
        self.redirects_tree.bind("<ButtonRelease-1>", self._on_redirect_cell_click)
        vsb = ttk.Scrollbar(frame, orient="vertical",   command=self.redirects_tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.redirects_tree.xview)
        self.redirects_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        hsb.pack(side="bottom", fill="x", padx=12)
        vsb.pack(side="right",  fill="y")
        self.redirects_tree.pack(fill="both", expand=True, padx=(12, 0))
        detail_frame = tk.Frame(frame, bg=BG_INPUT, pady=6, padx=10)
        detail_frame.pack(fill="x", padx=12, pady=(4, 8))
        tk.Label(detail_frame, text="⧉", bg=BG_INPUT, fg=ACCENT,
                 font=("Segoe UI", 11)).pack(side="left")
        tk.Label(detail_frame, text=" Click any cell to copy its value",
                 bg=BG_INPUT, fg=TEXT_SEC,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self.redir_detail_var = tk.StringVar(value="")
        self.redir_detail_lbl = tk.Label(detail_frame, textvariable=self.redir_detail_var,
                                         bg=BG_INPUT, fg=ACCENT2, font=FONT_MONO)
        self.redir_detail_lbl.pack(side="left", padx=(16, 0))
    def _on_redirect_cell_click(self, event):
        tree = self.redirects_tree
        row_id = tree.identify_row(event.y)
        col_id = tree.identify_column(event.x)
        if not row_id or not col_id:
            return
        col_idx = int(col_id.lstrip("#")) - 1
        cols    = [c[0] for c in self._redir_cols]
        if col_idx < 0 or col_idx >= len(cols):
            return
        vals = tree.item(row_id, "values")
        if not vals or col_idx >= len(vals):
            return
        value = vals[col_idx]
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        col_label = self._redir_cols[col_idx][1].replace("  ⧉", "")
        short = value if len(value) <= 80 else value[:77] + "…"
        self.redir_detail_var.set(f"⧉ Copied [{col_label}]  {short}")
        self.redir_detail_lbl.config(fg=ACCENT2)
        self.root.after(2500, lambda: self.redir_detail_var.set(""))
    def _build_log_tab(self):
        frame = ttk.Frame(self.notebook, style="Card.TFrame")
        self.notebook.add(frame, text="  Log  ")
        self.log_text = scrolledtext.ScrolledText(
            frame, bg=BG_DARK, fg=TEXT_SEC, insertbackground=ACCENT,
            font=FONT_MONO, relief="flat", borderwidth=0, wrap="none",
            state="disabled"
        )
        self.log_text.pack(fill="both", expand=True, padx=12, pady=8)
        self.log_text.tag_configure("ok",    foreground=ACCENT2)
        self.log_text.tag_configure("error", foreground=ERROR)
        self.log_text.tag_configure("warn",  foreground=WARN)
        self.log_text.tag_configure("info",  foreground=ACCENT)
        self.log_text.tag_configure("dim",   foreground=TEXT_SEC)
    # ── Audit Engine ──────────────────────────────────────────────────────────
    def _start_audit(self):
        url = self.url_var.get().strip()
        if not url or url == "https://":
            messagebox.showwarning("No URL", "Please enter a target URL.")
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
            self.url_var.set(url)
        self._reset_ui()
        self.is_running = True
        self.audit_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.progress_bar.config(mode="indeterminate")
        self.progress_bar.start(12)
        thread = threading.Thread(target=self._run_audit, args=(url,), daemon=True)
        thread.start()
    def _stop_audit(self):
        self.is_running = False
        self._log("Audit stopped by user.", "warn")
    def _reset_ui(self):
        self.all_issues.clear()
        self.pages_data.clear()
        self.redirects_data.clear()
        self.link_source_map.clear()
        self.visited_urls.clear()
        for tree in (self.issues_tree, self.pages_tree, self.redirects_tree):
            tree.delete(*tree.get_children())
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")
        for key in self.stat_widgets:
            self.stat_widgets[key].config(text="0" if key != "score" else "—")
    def _run_audit(self, start_url):
        parsed = urlparse(start_url)
        base_domain = parsed.netloc
        max_depth   = self.depth_var.get()
        max_pages   = self.max_pages_var.get()
        timeout     = self.timeout_var.get()
        check_ext   = self.follow_external.get()
        to_visit  = [(start_url, 0, "")]
        titles_seen    = defaultdict(list)
        meta_desc_seen = defaultdict(list)
        page_count = 0
        self._log(f"Starting audit → {start_url}", "info")
        self._log(f"Depth:{max_depth}  MaxPages:{max_pages}  Timeout:{timeout}s", "dim")
        while to_visit and self.is_running and page_count < max_pages:
            url, depth, found_on = to_visit.pop(0)
            if url in self.visited_urls:
                continue
            self.visited_urls.add(url)
            is_external = urlparse(url).netloc != base_domain
            if is_external and not check_ext:
                self._check_link_only(url, timeout, found_on)
                continue
            self.queue.put(("status", f"Crawling [{page_count+1}]  {url}"))
            page_data, page_issues, links = self._audit_page(url, base_domain, timeout, found_on)
            page_count += 1
            if page_data:
                self.pages_data.append(page_data)
                self.queue.put(("page", page_data))
                t = page_data["title"]
                m = page_data["meta_desc"]
                if t:   titles_seen[t].append(url)
                if m:   meta_desc_seen[m].append(url)
            for issue in page_issues:
                self.all_issues.append(issue)
                self.queue.put(("issue", issue))
            if depth < max_depth:
                for link in links:
                    if link not in self.visited_urls:
                        if link not in self.link_source_map:
                            self.link_source_map[link] = url
                        to_visit.append((link, depth + 1, url))
            self.queue.put(("stats_update", page_count))
        for title, urls in titles_seen.items():
            if len(urls) > 1:
                url_list = ", ".join(urls)
                issue = ("warning", "Duplicate Title", urls[0],
                         f"'{title[:60]}' used on {len(urls)} pages [{url_list}]", "")
                self.all_issues.append(issue)
                self.queue.put(("issue", issue))
        for desc, urls in meta_desc_seen.items():
            if len(urls) > 1:
                url_list = ", ".join(urls)
                issue = ("warning", "Duplicate Meta Desc", urls[0],
                         f"Same description on {len(urls)} pages [{url_list}]", "")
                self.all_issues.append(issue)
                self.queue.put(("issue", issue))
        self.queue.put(("done", page_count))
    def _audit_page(self, url, base_domain, timeout, found_on=""):
        issues = []
        links  = []
        page_data = None
        try:
            redirect_chain = []
            current_url    = url
            final_code     = None
            resp           = None
            max_hops       = 10
            t0             = time.time()
            for hop in range(max_hops):
                r = self.session.get(current_url, timeout=timeout, allow_redirects=False)
                if r.status_code in (301, 302, 303, 307, 308):
                    location = r.headers.get("Location", "")
                    if not location:
                        break
                    next_url = urljoin(current_url, location).split("#")[0]
                    redirect_chain.append((current_url, r.status_code, next_url))
                    current_url = next_url
                else:
                    resp       = r
                    final_code = r.status_code
                    break
            else:
                issues.append(("error", "Redirect Loop", url,
                               f">{max_hops} hops", found_on))
                self._log(f"✗ REDIRECT_LOOP  {url}", "error")
                return None, issues, []
            ms = int((time.time() - t0) * 1000)
            if redirect_chain:
                first_status = redirect_chain[0][1]
                final_url    = current_url
                chain_str    = " → ".join(
                    f"{u} [{c}]" for u, c, _ in redirect_chain
                ) + f" → {final_url}"
                hops = len(redirect_chain)
                redir_rec = {
                    "url":      url,
                    "final":    final_url,
                    "status":   first_status,
                    "hops":     hops,
                    "chain":    chain_str,
                    "found_on": found_on or "(start)",
                }
                self.redirects_data.append(redir_rec)
                self.queue.put(("redirect", redir_rec))
                if hops >= 2:
                    issues.append(("warning", "Redirect Chain",
                                   url, f"{hops} hops → {final_url[:60]}", found_on))
                if first_status in (302, 307):
                    issues.append(("warning", "Temporary Redirect",
                                   url, f"HTTP {first_status} → {final_url[:60]}", found_on))
                self._log(
                    f"↪ {first_status}×{hops}  {url[:50]} → {final_url[:50]}", "warn"
                )
            if resp is None:
                return None, issues, []
            if resp.status_code >= 400:
                # ── Broken link: include found_on in detail AND as 5th tuple element ──
                source_label = found_on or "(start)"
                issues.append(("error", "Broken Link",
                               url,
                               f"HTTP {resp.status_code} — found on: {source_label}",
                               source_label))
                self._log(f"✗ {resp.status_code}  {url}  (src: {source_label[:60]})", "error")
                return None, issues, []
            content_type = resp.headers.get("content-type", "")
            if "text/html" not in content_type:
                return None, issues, []
            soup = BeautifulSoup(resp.text, "html.parser")
            title_tag = soup.find("title")
            title     = title_tag.get_text(strip=True) if title_tag else ""
            meta_desc_tag = soup.find("meta", attrs={"name": re.compile("description", re.I)})
            meta_desc     = meta_desc_tag.get("content", "").strip() if meta_desc_tag else ""
            canonical_tag = soup.find("link", rel=lambda r: r and "canonical" in r)
            canonical     = canonical_tag.get("href", "").strip() if canonical_tag else ""
            robots_tag = soup.find("meta", attrs={"name": re.compile("robots", re.I)})
            robots     = robots_tag.get("content", "").lower() if robots_tag else ""
            h1_tags  = soup.find_all("h1")
            imgs     = soup.find_all("img")
            # Non-broken-link issues carry empty source (they're about the page itself)
            src = ""
            if not title:
                issues.append(("error", "Missing Title", url, "No <title> tag found", src))
            elif len(title) < 10:
                issues.append(("warning", "Title Too Short", url, f"'{title}' ({len(title)} chars)", src))
            elif len(title) > 60:
                issues.append(("warning", "Title Too Long", url, f"{len(title)} chars (60 recommended)", src))
            if not meta_desc:
                issues.append(("error", "Missing Meta Desc", url, "No meta description", src))
            elif len(meta_desc) < 50:
                issues.append(("warning", "Meta Desc Too Short", url,
                               f"{len(meta_desc)} chars (50+ recommended)", src))
            elif len(meta_desc) > 160:
                issues.append(("warning", "Meta Desc Too Long", url,
                               f"{len(meta_desc)} chars (160 max)", src))
            if not canonical:
                issues.append(("warning", "Missing Canonical", url, "No canonical tag", src))
            elif canonical.rstrip("/") != current_url.rstrip("/"):
                issues.append(("info", "Canonical Mismatch", url,
                               f"Points to: {canonical[:80]}", src))
            if len(h1_tags) == 0:
                issues.append(("error", "Missing H1", url, "No H1 tag found", src))
            elif len(h1_tags) > 1:
                issues.append(("warning", "Multiple H1s", url,
                               f"{len(h1_tags)} H1 tags found", src))
            if ms > 3000:
                issues.append(("error", "Slow Page", url, f"{ms}ms (3000ms threshold)", src))
            elif ms > 1500:
                issues.append(("warning", "Slow Page", url, f"{ms}ms (1500ms threshold)", src))
            if "noindex" in robots:
                issues.append(("warning", "Noindex", url, f"robots meta: {robots}", src))
            if "nofollow" in robots:
                issues.append(("info", "Nofollow", url, f"robots meta: {robots}", src))
            missing_alt = [
                img.get("src", "?")[:60]
                for img in imgs
                if not img.get("alt")
            ]
            if missing_alt:
                issues.append(("warning", "Missing Alt Text", url,
                               f"{len(missing_alt)} image(s) missing alt", src))
            for a in soup.find_all("a", href=True):
                href = urljoin(current_url, a["href"]).split("#")[0].split("?")[0]
                if href.startswith("http"):
                    link_domain = urlparse(href).netloc
                    if link_domain == base_domain or self.follow_external.get():
                        links.append(href)
            tag = "ok"
            if any(i[0] == "error" for i in issues):     tag = "err"
            elif any(i[0] == "warning" for i in issues):  tag = "warn"
            page_data = {
                "url":       url,
                "status":    resp.status_code,
                "load_ms":   ms,
                "title":     title,
                "meta_desc": meta_desc,
                "canonical": canonical,
                "h1_count":  len(h1_tags),
                "tag":       tag,
            }
            icon = "✓" if tag == "ok" else ("✗" if tag == "err" else "!")
            self._log(f"{icon} {ms:>5}ms  {url}", "ok" if tag == "ok" else "warn")
        except requests.exceptions.Timeout:
            issues.append(("error", "Timeout", url, f">{timeout}s", found_on))
            self._log(f"✗ TIMEOUT  {url}", "error")
        except requests.exceptions.TooManyRedirects:
            issues.append(("error", "Redirect Loop", url, "Too many redirects", found_on))
            self._log(f"✗ REDIRECT_LOOP  {url}", "error")
        except requests.exceptions.ConnectionError:
            issues.append(("error", "Connection Error", url, "Failed to connect", found_on))
            self._log(f"✗ CONN_ERR  {url}", "error")
        except Exception as e:
            issues.append(("error", "Unexpected Error", url, str(e)[:80], found_on))
        return page_data, issues, list(set(links))
    def _check_link_only(self, url, timeout, found_on=""):
        try:
            redirect_chain = []
            current_url    = url
            for _ in range(10):
                r = self.session.head(current_url, timeout=timeout, allow_redirects=False)
                if r.status_code in (301, 302, 303, 307, 308):
                    location = r.headers.get("Location", "")
                    if not location:
                        break
                    next_url = urljoin(current_url, location).split("#")[0]
                    redirect_chain.append((current_url, r.status_code, next_url))
                    current_url = next_url
                else:
                    if r.status_code >= 400:
                        source_label = found_on or "(start)"
                        issue = ("error", "Broken External Link", url,
                                 f"HTTP {r.status_code} — found on: {source_label}",
                                 source_label)
                        self.all_issues.append(issue)
                        self.queue.put(("issue", issue))
                        self._log(f"✗ {r.status_code} (ext)  {url}  (src: {source_label[:60]})", "error")
                    break
            if redirect_chain:
                final_url   = current_url
                first_code  = redirect_chain[0][1]
                chain_str   = " → ".join(
                    f"{u} [{c}]" for u, c, _ in redirect_chain
                ) + f" → {final_url}"
                redir_rec = {
                    "url":      url,
                    "final":    final_url,
                    "status":   first_code,
                    "hops":     len(redirect_chain),
                    "chain":    chain_str,
                    "found_on": found_on or "(start)",
                }
                self.redirects_data.append(redir_rec)
                self.queue.put(("redirect", redir_rec))
        except Exception:
            pass
    # ── Queue Consumer ────────────────────────────────────────────────────────
    def _poll_queue(self):
        try:
            while True:
                msg = self.queue.get_nowait()
                kind = msg[0]
                if kind == "status":
                    self.status_var.set(msg[1])
                elif kind == "issue":
                    # issue tuple: (severity, type, url, detail, source)
                    issue = msg[1]
                    sev, itype, url, detail = issue[0], issue[1], issue[2], issue[3]
                    source = issue[4] if len(issue) > 4 else ""
                    tag  = sev
                    icon = {"error": "✗", "warning": "!", "info": "ℹ"}.get(sev, "·")
                    self.issues_tree.insert("", "end",
                                            values=(f"{icon} {sev.title()}", itype,
                                                    url, detail, source),
                                            tags=(tag,))
                elif kind == "page":
                    pd = msg[1]
                    tag = pd["tag"]
                    self.pages_tree.insert("", "end", values=(
                        pd["url"], pd["status"], f"{pd['load_ms']}ms",
                        pd["title"][:50] if pd["title"] else "—",
                        "✓" if pd["meta_desc"] else "✗",
                        pd["canonical"][:40] if pd["canonical"] else "—",
                        pd["h1_count"],
                    ), tags=(tag,))
                elif kind == "redirect":
                    rd  = msg[1]
                    tag = "chain" if rd["hops"] >= 2 else (
                          "temp" if rd["status"] in (302, 307) else "perm")
                    self.redirects_tree.insert("", "end", values=(
                        rd["url"],
                        rd["status"],
                        rd["final"],
                        rd["hops"],
                        rd["chain"],
                        rd["found_on"] or "(start)",
                    ), tags=(tag,))
                elif kind == "stats_update":
                    page_count = msg[1]
                    issue_count   = len(self.all_issues)
                    warn_count    = sum(1 for i in self.all_issues if i[0] == "warning")
                    broken        = sum(1 for i in self.all_issues if i[1] in
                                        ("Broken Link", "Broken External Link"))
                    redir_count   = len(self.redirects_data)
                    self.stat_widgets["pages"].config(text=str(page_count))
                    self.stat_widgets["issues"].config(text=str(issue_count))
                    self.stat_widgets["warnings"].config(text=str(warn_count))
                    self.stat_widgets["broken"].config(text=str(broken))
                    self.stat_widgets["redirects"].config(text=str(redir_count))
                elif kind == "done":
                    self._audit_complete(msg[1])
        except queue.Empty:
            pass
        self.root.after(80, self._poll_queue)
    def _audit_complete(self, page_count):
        self.is_running = False
        self.progress_bar.stop()
        self.progress_bar.config(mode="determinate")
        self.progress_var.set(100)
        self.audit_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        issue_count = len(self.all_issues)
        error_count = sum(1 for i in self.all_issues if i[0] == "error")
        score = max(0, 100 - (error_count * 10) - (issue_count - error_count) * 3)
        score = min(100, score)
        color = ACCENT2 if score >= 70 else (WARN if score >= 40 else ERROR)
        self.stat_widgets["score"].config(text=str(score), fg=color)
        self.status_var.set(
            f"Audit complete — {page_count} pages, {issue_count} issues found (score: {score}/100)"
        )
        self._log(f"\n{'─'*60}", "dim")
        self._log(f"Done  pages={page_count}  issues={issue_count}  score={score}/100", "ok")
    # ── Filtering ─────────────────────────────────────────────────────────────
    def _filter_issues(self, *_):
        query = self.filter_var.get().lower()
        sev   = self.severity_var.get()
        self.issues_tree.delete(*self.issues_tree.get_children())
        for issue in self.all_issues:
            s, itype, url, detail = issue[0], issue[1], issue[2], issue[3]
            source = issue[4] if len(issue) > 4 else ""
            if sev != "All" and s.lower() != sev.lower():
                continue
            if query and query not in url.lower() and query not in itype.lower() \
                     and query not in detail.lower() and query not in source.lower():
                continue
            icon = {"error": "✗", "warning": "!", "info": "ℹ"}.get(s, "·")
            self.issues_tree.insert("", "end",
                                    values=(f"{icon} {s.title()}", itype, url, detail, source),
                                    tags=(s,))
    def _filter_redirects(self, *_):
        query    = self.redir_filter_var.get().lower()
        rtype    = self.redir_type_var.get()
        self.redirects_tree.delete(*self.redirects_tree.get_children())
        for rd in self.redirects_data:
            code_str = str(rd["status"])
            if rtype == "Chain (2+)" and rd["hops"] < 2:
                continue
            if rtype not in ("All", "Chain (2+)") and code_str != rtype:
                continue
            if query and not any(
                query in str(rd.get(k, "")).lower()
                for k in ("url", "final", "found_on", "chain")
            ):
                continue
            tag = "chain" if rd["hops"] >= 2 else (
                  "temp" if rd["status"] in (302, 307) else "perm")
            self.redirects_tree.insert("", "end", values=(
                rd["url"], rd["status"], rd["final"],
                rd["hops"], rd["chain"], rd["found_on"] or "(start)",
            ), tags=(tag,))
    # ── Logging ───────────────────────────────────────────────────────────────
    def _log(self, msg, tag="dim"):
        def _write():
            self.log_text.config(state="normal")
            ts = time.strftime("%H:%M:%S")
            self.log_text.insert("end", f"[{ts}] ", "dim")
            self.log_text.insert("end", msg + "\n", tag)
            self.log_text.see("end")
            self.log_text.config(state="disabled")
        self.root.after(0, _write)
    # ── Export ────────────────────────────────────────────────────────────────
    def _export(self, fmt):
        if not self.all_issues and not self.pages_data:
            messagebox.showinfo("No data", "Run an audit first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=f".{fmt}",
            filetypes=[(fmt.upper(), f"*.{fmt}")],
            initialfile=f"seo_audit_{int(time.time())}.{fmt}"
        )
        if not path:
            return
        if fmt == "csv":
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["Severity", "Type", "URL", "Detail", "Source Page"])
                for i in self.all_issues:
                    w.writerow([i[0], i[1], i[2], i[3], i[4] if len(i) > 4 else ""])
                if self.redirects_data:
                    w.writerow([])
                    w.writerow(["--- REDIRECTS ---"])
                    w.writerow(["Original URL", "Status", "Final URL", "Hops", "Chain", "Found On"])
                    for rd in self.redirects_data:
                        w.writerow([rd["url"], rd["status"], rd["final"],
                                    rd["hops"], rd["chain"], rd["found_on"]])
        else:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({
                    "issues": [
                        {"severity": i[0], "type": i[1], "url": i[2],
                         "detail": i[3], "source_page": i[4] if len(i) > 4 else ""}
                        for i in self.all_issues
                    ],
                    "redirects": self.redirects_data,
                    "pages": self.pages_data,
                }, f, indent=2)
        messagebox.showinfo("Exported", f"Saved to:\n{path}")
# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = SEOAuditor(root)
    root.mainloop()
