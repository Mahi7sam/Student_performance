

# In[1]:


#GUI

# =============================
# STANDARD LIBRARY
# =============================
import os
import sys
import re
import warnings

# =============================
# THIRD-PARTY
# =============================
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from rapidfuzz import fuzz

# =============================
# TKINTER
# =============================
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

# =============================
# IMAGING
# =============================
from PIL import Image, ImageTk, ImageOps

# =============================
# MATPLOTLIB
# =============================
from matplotlib.figure import Figure
from matplotlib.patches import Wedge
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# =============================
# PROJECT MODULES
# =============================
from utility import (
    detect_register_column,
    detect_subject_columns,
    safe_open_image,
    generate_subject_remark,
    assign_grade,
    performance_band,
    natural_key,
    classify_range,
    require_columns
)

from preprocess import preprocess_dataframe
from result_analysis import show_result_analysis
from download import show_download_page
from predict import run_risk_prediction

from dark_mode import LIGHT_THEME, DARK_THEME
from splash import show_splash
from home import show_home
from data_process import data_process_preview

# =============================
# ML
# =============================
from ml_spi_model import train_spi_model, predict_spi
from ml_risk_model import train_risk_model

# Run this cell in Jupyter. The GUI will open in a separate window.

if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
    WORK_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    WORK_DIR = BASE_DIR

MODEL_DIR = os.path.join(WORK_DIR, "models")
os.makedirs(MODEL_DIR, exist_ok=True)

# Application icon and logo image location globally declared
APP_ICON = os.path.join(BASE_DIR, "images", "logo.ico")
LOGO_PATH = os.path.join(BASE_DIR, "images", "logo.jpg")
MALE_IMG = os.path.join(BASE_DIR, "images", "male.png")
FEMALE_IMG = os.path.join(BASE_DIR, "images", "female.jpg")

# ----------------------------
# SUPPRESS NON-CRITICAL WARNINGS
# ----------------------------
warnings.filterwarnings("ignore", category=UserWarning)

# =============================
# THEME DEFINITIONS
# =============================

PRIMARY = "#0F4C81"
PRIMARY_DEEP = "#09355A"
PRIMARY_LIGHT = "#DFE8F2"
PRIMARY_FADE = "#EAF0F7"
ACCENT = "#D4AF37"
TEXT = "#0D1B2A"
TEXT_HEADING = "#0F4C81"
MUTED = "#4A5968"
WHITE = "#FFFFFF"
TITLE_BG = "#EAF2FB"      # light blue
TITLE_BORDER = "#9EC5E5" # soft blue border

current_theme = {"mode": "dark", "colors": DARK_THEME}

def apply_theme_recursive(widget, t):
    for child in widget.winfo_children():

        # 🔥 FIX: DO NOT TOUCH MATPLOTLIB CANVAS
        if isinstance(child, FigureCanvasTkAgg):
            continue

        if isinstance(child, (tk.Frame, tk.Canvas)):
            # 🔥 DO NOT override card backgrounds
            if getattr(child, "is_card", False):
                child.configure(bg=t["bg_button"])
            else:
                child.configure(bg=t["bg_panel"])

        elif isinstance(child, tk.Label):
            # 🔥 Respect card backgrounds
            parent = child.master
            if getattr(parent, "is_card", False):
                child.configure(bg=t["bg_button"])
            else:
                child.configure(bg=t["bg_panel"])
        
            if not getattr(child, "is_accent", False):
                child.configure(fg=t["text_primary"])

        elif isinstance(child, tk.Button):
            child.configure(
                bg=t["bg_button"],
                fg=t["text_primary"],
                activebackground=t["bg_button_hover"],
                activeforeground=t["text_primary"]
            )

        apply_theme_recursive(child, t)

def insight_colors():
    if current_theme["mode"] == "dark":
        return "#1A1A1A", "#E0E0E0"
    else:
        return WHITE, TEXT

CHART_BLUE   = "#1E88E5"
CHART_GREEN  = "#2E7D32"
CHART_ORANGE = "#FB8C00"
CHART_RED    = "#C62828"
CHART_PURPLE = "#6A1B9A"
CHART_GRAY   = "#546E7A"

GRADE_COLORS = {
    "S":  "#2E7D32",
    "A+": "#388E3C",
    "A":  "#66BB6A",
    "B+": "#FBC02D",
    "B":  "#FB8C00",
    "C":  "#F57C00",
    "U":  "#C62828"
}

PERF_COLORS = ["#C62828", "#F9A825", "#2E7D32"]

executor = ThreadPoolExecutor(max_workers=3)   #For thread balancing

# NEW SIZES (resized gallery images)
BASE_W, BASE_H = 300, 180   # smaller/balanced gallery size
HOVER_SCALE = 1.12

# ----------------------------
# MAIN APP (runs in thread)
# ----------------------------
def run_app(root):

    # ----------------------------
    # FORCE WINDOWS ICON (TASKBAR + TITLE)
    # ----------------------------
    
    if os.path.exists(APP_ICON):
        try:
            root.iconbitmap(APP_ICON)
        except Exception:
            pass

    root.title("Student Performance Analysis")

    
    # ==============================
    # FULL SCREEN + TOP MOST
    # ==============================
    root.attributes("-fullscreen", True)
    root.attributes("-topmost", True)

    # ==============================
    # FULLSCREEN TOGGLE (Ctrl + F)
    # ==============================
    def toggle_fullscreen(event=None):
        root.attributes("-fullscreen", not root.attributes("-fullscreen"))
    
    root.bind("<Control-f>", toggle_fullscreen)
    root.bind("<Control-F>", toggle_fullscreen)

    
    # Optional: remove topmost after 1 second (recommended UX)
    root.after(1000, lambda: root.attributes("-topmost", False))

    try:
        root.tk.call('tk', 'scaling', 1.0)
    except Exception:
        pass
    def exit_fullscreen(event=None):
        # Exit true fullscreen
        root.attributes("-fullscreen", False)
        root.state("zoomed")   # windowed fullscreen
    
        # 🔥 redraw AFTER resize is complete
        def redraw_after_resize():
            if state.get("last_view"):
                state["last_view"]()
    
        root.after_idle(redraw_after_resize)

    root.bind("<Escape>", exit_fullscreen)

    # App state
    state = {
        "raw_df": None,
        "df": None,
        "df_file": None,
        "tree": None,
        "home_frame": None,
        "gallery_pils": [],
        "gallery_labels": [],
        "last_view": None,
        "outcome_open": False,
        "current_register_no": None,
        "current_subject": None,
        "preprocessed": False,
        "stage": "idle"
    }

    PIPELINE = [
        "idle",
        "loaded",
        "preprocessed",
        "data_processed",
        "trained",
        "predicted",
        "analyzed",
        "downloaded"
    ]

    #----------------------------------
    # For Light/Dark Mode
    #----------------------------------
    def apply_theme():
        t = current_theme["colors"]
    
        # Root & layout
        root.configure(bg=t["bg_panel"])
        container.configure(bg=t["bg_main"])
        sidebar.configure(bg=t["bg_sidebar"])
        main.configure(bg=t["bg_panel"])
        topbar.configure(bg=t["bg_panel"])
        status_bar.configure(bg=t["bg_panel"])
    
        # ---------- TOPBAR ----------
        for w in topbar.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=t["bg_panel"], fg=t["text_heading"])
    
        # ---------- SIDEBAR ----------
        for w in sidebar.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=t["bg_sidebar"], fg=t["text_heading"])
    
            if isinstance(w, tk.Button):
                w.configure(
                    bg=t["bg_button"],
                    fg=t["text_primary"],
                    activebackground=t["bg_button_hover"]
                )
                w.bind("<Enter>", lambda e, b=w: b.config(bg=t["bg_button_hover"]))
                w.bind("<Leave>", lambda e, b=w: b.config(bg=t["bg_button"]))
        # ---------- SIDEBAR FOOTER STATS ----------
        stats_frame.configure(bg=t["bg_panel"])
        
        rows_lbl.configure(
            bg=t["bg_panel"],
            fg=t["text_muted"]
        )
        
        cols_lbl.configure(
            bg=t["bg_panel"],
            fg=t["text_muted"]
        )

        # ---------- MAIN (🔥 FULL TRANSFORMATION) ----------
        apply_theme_recursive(main, t)
        apply_ttk_theme()
        fix_combobox_dropdown_colors()
    
        # ---------- STATUS BAR ----------
        for w in status_bar.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=t["bg_panel"], fg=t["text_muted"])

        # ---------- STATUS BAR ----------
        status_bar.configure(bg=t["bg_panel"])
        status_lbl.configure(
            bg=t["bg_panel"],
            fg=t["text_muted"]
        )
        style.configure(
            "Dark.Treeview",
            background=t["bg_panel"],
            fieldbackground=t["bg_panel"],
            foreground=t["text_primary"]
        )
        
        style.configure(
            "Dark.Treeview.Heading",
            background=t["accent"],
            foreground="white"
        )

    def apply_ttk_theme():
        t = current_theme["colors"]
        style.theme_use("clam")

        # =========================================
        # GLOBAL SCROLLBAR COLORS (ALL SCROLLBARS)
        # =========================================
        
        SCROLLBAR_NORMAL = "#3A3A3A" if current_theme["mode"] == "dark" else "#C0C0C0"
        SCROLLBAR_HOVER  = "#4A4A4A" if current_theme["mode"] == "dark" else "#A8A8A8"
        
        # -------- VERTICAL SCROLLBAR --------
        # Vertical
        style.configure(
            "Dark.Vertical.TScrollbar",
            background=SCROLLBAR_NORMAL,
            troughcolor=t["bg_panel"],
            bordercolor=t["bg_panel"],
            arrowcolor=t["bg_panel"],
            relief="flat",
            borderwidth=0
        )
        
        style.map(
            "Dark.Vertical.TScrollbar",
            background=[
                ("active", SCROLLBAR_HOVER),
                ("!active", SCROLLBAR_NORMAL)
            ]
        )
        
        # Horizontal
        style.configure(
            "Dark.Horizontal.TScrollbar",
            background=SCROLLBAR_NORMAL,
            troughcolor=t["bg_panel"],
            bordercolor=t["bg_panel"],
            arrowcolor=t["bg_panel"],
            relief="flat",
            borderwidth=0
        )
        
        style.map(
            "Dark.Horizontal.TScrollbar",
            background=[
                ("active", SCROLLBAR_HOVER),
                ("!active", SCROLLBAR_NORMAL)
            ]
        )
        
        # -----------------------------
        # ENTRY (Search box)
        # -----------------------------
        style.configure(
            "Dark.TEntry",
            fieldbackground=t["bg_panel"],
            background=t["bg_panel"],
            foreground=t["text_primary"],
            insertcolor=t["text_primary"]
        )
    
        # -----------------------------
        # COMBOBOX (Dropdown)
        # -----------------------------
        style.configure(
            "Dark.TCombobox",
            fieldbackground=t["bg_panel"],
            background=t["bg_panel"],
            foreground=t["text_primary"],
            arrowcolor=t["text_primary"]
        )
    
        style.map(
            "Dark.TCombobox",
            fieldbackground=[
                ("readonly", t["bg_panel"]),
                ("!disabled", t["bg_panel"])
            ],
            background=[
                ("readonly", t["bg_panel"]),
                ("!disabled", t["bg_panel"])
            ],
            foreground=[
                ("readonly", t["text_primary"])
            ]
        )
    
        # Dropdown list
        root.option_add("*TCombobox*Listbox.background", t["bg_panel"])
        root.option_add("*TCombobox*Listbox.foreground", t["text_primary"])
        root.option_add("*TCombobox*Listbox.selectBackground", t["accent"])
        root.option_add("*TCombobox*Listbox.selectForeground", "white")
        root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 13))
        # -----------------------------
        # SCROLLBAR
        # -----------------------------
        style.configure(
            "Dark.Vertical.TScrollbar",
            background=t["bg_button"],
            troughcolor=t["bg_panel"],
            bordercolor=t["bg_panel"],
            arrowcolor=t["bg_panel"],
            relief="flat",
            borderwidth=0
        )

        # =========================================
        # HORIZONTAL SCROLLBAR — SAME LOOK AS VERTICAL
        # =========================================
        style.configure(
            "Dark.Horizontal.TScrollbar",
            background=t["bg_button"],          # SAME
            troughcolor=t["bg_panel"],          # SAME
            bordercolor=t["bg_panel"],          # SAME
            arrowcolor=t["bg_panel"],           # SAME
            relief="flat",
            borderwidth=0
        )
        
        # Match thickness exactly
        style.configure("Dark.Horizontal.TScrollbar", thickness=12)

        # =====================================================
        # TREEVIEW — DEFAULT (AUTO APPLIED EVERYWHERE)
        # =====================================================
        style.configure(
            "Treeview",
            background=t["bg_panel"],
            fieldbackground=t["bg_panel"],
            foreground=t["text_primary"],
            rowheight=28
        )
        
        style.configure(
            "Treeview.Heading",
            background=t["accent"],
            foreground="white",
            font=("Segoe UI", 11, "bold")
        )
        
        style.map(
            "Treeview",
            background=[("selected", t["accent"])],
            foreground=[("selected", "white")]
        )

        # -----------------------------
        # TREEVIEW
        # -----------------------------
        style.configure(
            "Dark.Treeview",
            background=t["bg_panel"],
            fieldbackground=t["bg_panel"],
            foreground=t["text_primary"],
            rowheight=28
        )

        # 🔥 REMOVE HOVER / ACTIVE EFFECT ON TREEVIEW HEADERS
        style.map(
            "Treeview.Heading",
            background=[
                ("active", current_theme["colors"]["accent"]),
                ("!active", current_theme["colors"]["accent"])
            ],
            foreground=[
                ("active", "white"),
                ("!active", "white")
            ],
            relief=[
                ("active", "flat"),
                ("!active", "flat")
            ]
        )

        style.configure(
            "Dark.Treeview.Heading",
            background=t["accent"],
            foreground="white",
            font=("Segoe UI", 11, "bold")
        )

        style.map(
            "Dark.Treeview.Heading",
            background=[
                ("active", current_theme["colors"]["accent"]),
                ("!active", current_theme["colors"]["accent"])
            ],
            foreground=[
                ("active", "white"),
                ("!active", "white")
            ],
            relief=[
                ("active", "flat"),
                ("!active", "flat")
            ]
        )

        style.configure(
            "Thin.Horizontal.TScrollbar",
            gripcount=0,
            background=current_theme["colors"]["accent"],
            darkcolor=current_theme["colors"]["accent"],
            lightcolor=current_theme["colors"]["accent"],
            troughcolor=current_theme["colors"]["bg_panel"],
            bordercolor=current_theme["colors"]["bg_panel"],
            arrowcolor=current_theme["colors"]["bg_panel"],
            relief="flat",
            borderwidth=0
        )
        
        style.layout(
            "Dark.Horizontal.TScrollbar",
            [
                (
                    "Horizontal.Scrollbar.trough",
                    {
                        "children": [
                            (
                                "Horizontal.Scrollbar.thumb",
                                {"expand": "1", "sticky": "nswe"}
                            )
                        ],
                        "sticky": "nswe"
                    }
                )
            ]
        )

        style.configure("Thin.Horizontal.TScrollbar", thickness=7)

    def fix_combobox_dropdown_colors():
        t = current_theme["colors"]
    
        # 🔥 FORCE dropdown (listbox) colors
        root.option_add("*TCombobox*Listbox.background", t["bg_panel"])
        root.option_add("*TCombobox*Listbox.foreground", t["text_primary"])
        root.option_add("*TCombobox*Listbox.selectBackground", t["accent"])
        root.option_add("*TCombobox*Listbox.selectForeground", "white")
        root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 13))

    def toggle_theme():
        if current_theme["mode"] == "light":
            current_theme["mode"] = "dark"
            current_theme["colors"] = DARK_THEME
            theme_btn.config(text="🌞 Light Mode")
        else:
            current_theme["mode"] = "light"
            current_theme["colors"] = LIGHT_THEME
            theme_btn.config(text="🌙 Dark Mode")
    
        # Theme toggled
        apply_theme()
        
        # 🔄 Notify children (Outcome)
        for w in root.winfo_children():
            if isinstance(w, tk.Toplevel):
                try:
                    w.event_generate("<<ThemeChanged>>")
                except Exception:
                    pass

    # ----------------------------
    # Utility helpers
    # ----------------------------

    def scrollable_area(parent):
        bg = current_theme["colors"]["bg_panel"]
    
        canvas = tk.Canvas(
            parent,
            bg=bg,
            highlightthickness=0,
            xscrollcommand=lambda *args: None   # 🔥 DISABLE HORIZONTAL SCROLL
        )
    
        v_scroll = ttk.Scrollbar(
            parent,
            orient="vertical",
            command=canvas.yview,
            style="Dark.Vertical.TScrollbar"
        )
    
        scroll_frame = tk.Frame(canvas, bg=bg)
    
        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
    
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    
        canvas.configure(yscrollcommand=v_scroll.set)
    
        canvas.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")
    
        return scroll_frame

    def make_button(parent, text, cmd, width=None):
        b = tk.Button(parent, text=text, command=cmd,
                      bg=PRIMARY, fg=WHITE, bd=0, relief="flat",
                      activebackground=PRIMARY_DEEP,
                      font=("Segoe UI", 10, "bold"))
        b.bind("<Enter>", lambda e: b.config(bg=PRIMARY_DEEP))
        b.bind("<Leave>", lambda e: b.config(bg=PRIMARY))
        if width:
            b.config(width=width)
        return b

    def show_info(title, msg):
        messagebox.showinfo(title, msg)

    # ----------------------------
    # Topbar
    # ----------------------------
    topbar = tk.Frame(root, bg=current_theme["colors"]["bg_panel"], height=72)
    topbar.pack(side="top", fill="x")

    tk.Label(topbar, text="Student Performance Dashboard",
             font=("Calibri", 22, "bold"), fg=PRIMARY, bg=current_theme["colors"]["bg_panel"]).pack(side="left", padx=20)

    status_file_lbl = tk.Label(topbar, text="No file loaded", font=("Segoe UI", 10), fg=MUTED, bg=current_theme["colors"]["bg_panel"])
    status_file_lbl.pack(side="right", padx=18)

    # =============================
    # ROOT BODY (ABOVE STATUS/UNDO)
    # =============================
    body = tk.Frame(root, bg=PRIMARY_FADE)
    body.pack(side="top", fill="both", expand=True)
    
    container = tk.Frame(body, bg=PRIMARY_FADE)
    container.pack(fill="both", expand=True, padx=0, pady=0)

    def require_stage(required_stage, action_name):
        current = state.get("stage", "idle")
    
        if PIPELINE.index(current) < PIPELINE.index(required_stage):
            messagebox.showwarning(
                "Pipeline Order Required",
                f"Please complete '{required_stage.replace('_',' ').title()}' "
                f"before '{action_name}'."
            )
            return False
        return True

    # Sidebar
    sidebar = tk.Frame(container, bg=current_theme["colors"]["bg_panel"], width=240)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    tk.Label(sidebar, text="☰ MENU", font=("Segoe UI", 14, "bold"), bg=current_theme["colors"]["bg_panel"], fg=PRIMARY).pack(anchor="w", padx=18, pady=(18,8))

    # Sidebar Buttons
    def sb_button(text, cmd):
        b = tk.Button(sidebar, text=text, command=cmd, anchor="w",
                      bg=PRIMARY_FADE, fg=TEXT, bd=0, padx=16, pady=8,
                      font=("Segoe UI", 11))
        b.pack(fill="x", pady=4, padx=8)
        b.bind("<Enter>", lambda e: b.config(bg=PRIMARY_LIGHT))
        b.bind("<Leave>", lambda e: b.config(bg=PRIMARY_FADE))
        return b



    # =============================
    # THEME SWITCH BUTTON (BOTTOM)
    # =============================
    theme_btn = tk.Button(
        sidebar,
        text="🌙 Dark Mode",
        font=("Segoe UI", 11, "bold"),
        bg=PRIMARY_FADE,
        fg=TEXT,
        bd=0,
        padx=12,
        pady=8,
        command=toggle_theme,
        cursor="hand2"
    )
    
    theme_btn.pack(side="bottom", fill="x", padx=12, pady=(6, 10))

    # Sidebar footer stats
    stats_frame = tk.Frame(sidebar, bg=current_theme["colors"]["bg_panel"])
    stats_frame.pack(side="bottom", fill="x", pady=12, padx=10)
    rows_lbl = tk.Label(stats_frame, text="Rows: 0", bg=current_theme["colors"]["bg_panel"], fg=MUTED, font=("Segoe UI", 10))
    rows_lbl.pack(anchor="w")
    cols_lbl = tk.Label(stats_frame, text="Columns: 0", bg=current_theme["colors"]["bg_panel"], fg=MUTED, font=("Segoe UI", 10))
    cols_lbl.pack(anchor="w")

    def update_stats():
        df = state["df"]
        if df is None:
            rows_lbl.config(text="Rows: 0")
            cols_lbl.config(text="Columns: 0")
        else:
            rows_lbl.config(text=f"Rows: {len(df)}")
            cols_lbl.config(text=f"Columns: {len(df.columns)}")

    # Main display area
    main = tk.Frame(container, bg=current_theme["colors"]["bg_panel"])
    main.pack(side="left", fill="both", expand=True, padx=(12,0))

    # Status bar at bottom
    status_bar = tk.Frame(root, height=28)
    status_bar.pack(side="bottom", fill="x", padx=0, pady=0)
    status_lbl = tk.Label(status_bar, text="Ready", font=("Segoe UI", 10))
    status_lbl.pack(side="left", padx=10)
    status_lbl.config(text="Tip: Press Ctrl + F to toggle fullscreen | Esc to exit")
    
    # ----------------------------
    # TREEVIEW TABLE (FIXED)
    # ----------------------------
    def create_table():
        for w in main.winfo_children():
            w.destroy()
    
        table_frame = tk.Frame(main, bg=current_theme["colors"]["bg_panel"])
        table_frame.pack(fill="both", expand=True)
    
        tv = ttk.Treeview(table_frame, show="headings")
        tv.grid(row=0, column=0, sticky="nsew")
    
        v_scroll = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=tv.yview,
            style="Dark.Vertical.TScrollbar"
        )
        v_scroll.grid(row=0, column=1, sticky="ns")
    
        hh_scroll = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=tv.xview,
            style="Dark.Horizontal.TScrollbar"
        )
        hh_scroll.grid(row=1, column=0, sticky="ew")
    
        tv.configure(
            yscrollcommand=v_scroll.set,
            xscrollcommand=hh_scroll.set
        )
    
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        table_frame.columnconfigure(1, weight=0)
    
        state["tree"] = tv

    # ----------------------------
    # DISPLAY DATAFRAME
    # ----------------------------
    def display_dataframe(df):
        create_table()
        tv = state["tree"]
        t = current_theme["colors"]
        tv["columns"] = list(df.columns)

        for col in df.columns:
            tv.heading(col, text=col)
            tv.column(col, anchor="center", width=160, stretch=True)

        # Gender text highlight styles

        tv.tag_configure("male", foreground=t["male_color"], font=("Segoe UI", 10, "bold"))
        tv.tag_configure("female", foreground=t["female_color"], font=("Segoe UI", 10, "bold"))
        tv.tag_configure("other", foreground=t["text_primary"])

        # Detect Gender column index
        gender_index = None
        for i, col in enumerate(df.columns):
            if col.lower() == "gender":
                gender_index = i
                break

        for _, row in df.iterrows():
            values = list(row)
            tag = "other"
 
            if gender_index is not None:
                val = str(row.iloc[gender_index]).strip().lower()
                if val == "male":
                    tag = "male"
                elif val == "female":
                    tag = "female"

            tv.insert("", "end", values=values, tags=(tag,))
        apply_theme()

    #================================
    # TRAIN ML MODEL
    #================================
    def train_ml_models():
        if state["df"] is None:
            messagebox.showerror(
                "No Data",
                "Please load and preprocess a dataset before training the model."
            )
            return
        required = ["Attendance_Percentage", "Study_Hours"]
        missing = [c for c in required if c not in state["df"].columns]
        
        if missing:
            messagebox.showerror(
                "Missing Columns",
                "Risk model requires:\n" + "\n".join(missing)
            )
            return
            
        if "Risk_level" not in state["df"].columns:
            messagebox.showerror(
                "Missing Label",
                "Training requires 'Risk_level' column in dataset."
            )
            return

        status_lbl.config(text="Training ML models… please wait")
        executor.submit(_train_ml_worker)

    def _train_ml_worker():
        try:
            df = state["df"].copy()
    
            # ✅ 1. Train SPI model (auto-saves internally)
            _, _, spi_metrics = train_spi_model(df)
    
            # ✅ 2. Add SPI for risk training
            df["SPI"] = predict_spi(df)
    
            # ✅ 3. Train Risk model (auto-saves internally)
            _, risk_metrics = train_risk_model(df)
    
            root.after(0, lambda: (
                show_ml_results(spi_metrics, risk_metrics),
                status_lbl.config(text="ML Training completed successfully"),
                state.__setitem__("stage", "trained")
            ))
    
        except Exception as e:
            root.after(0, lambda: (
                messagebox.showerror("Training Failed", str(e)),
                status_lbl.config(text="ML Training failed")
            ))

    def show_ml_results(spi_metrics, risk_metrics):
        state["last_view"] = lambda: show_ml_results(spi_metrics, risk_metrics)
    
        for w in main.winfo_children():
            w.destroy()
    
        frame = tk.Frame(main, bg=current_theme["colors"]["bg_panel"])
        frame.pack(fill="both", expand=True, padx=30, pady=30)
    
        tk.Label(
            frame,
            text="Machine Learning Training Results",
            font=("Segoe UI", 26, "bold"),
            fg=PRIMARY,
            bg=current_theme["colors"]["bg_panel"]
        ).pack(anchor="w", pady=(0, 25))
    
        box = tk.Frame(frame, bg=PRIMARY_FADE, padx=30, pady=25)
        box.pack(anchor="w", fill="x")
    
        header = ("Segoe UI", 14, "bold")
        value  = ("Segoe UI", 13)
    
        def section(title, rows):
            tk.Label(box, text=title, font=header, fg=PRIMARY, bg=PRIMARY_FADE)\
                .pack(anchor="w", pady=(12, 4))
            for r in rows:
                tk.Label(box, text=r, font=value, fg=TEXT, bg=PRIMARY_FADE)\
                    .pack(anchor="w", padx=20)
    
        section(
            "• LINEAR REGRESSION",
            [
                f"R² Score : {spi_metrics['lr_r2']:.4f}",
                f"MSE      : {spi_metrics['lr_mse']:.4f}"
            ]
        )
    
        section(
            "• RANDOM FOREST CLASSIFICATION",
            [
                f"Accuracy : {risk_metrics['accuracy']:.2f}%"
            ]
        )
        apply_theme()

    def get_student_row(df, reg_no):
        row = df[df["Register_No"] == reg_no]
        return None if row.empty else row.iloc[0]

    def detect_class_like_column(row):
        for col in ["Class", "Department", "Branch", "Section", "Course"]:
            if col in row and pd.notna(row[col]):
                return row[col]
        return "N/A"

    # ----------------------------
    # animate zoom helper (smooth)
    # ----------------------------
    def animate_zoom(label, pil_img, target_w, target_h):
        if not hasattr(label, "current_size"):
            label.current_size = pil_img.size
        w, h = label.current_size
        if (w, h) == (target_w, target_h):
            return
        step = 12
        new_w = w + step if target_w > w else w - step
        new_h = h + step if target_h > h else h - step
        if (target_w > w and new_w > target_w) or (target_w < w and new_w < target_w):
            new_w = target_w
        if (target_h > h and new_h > target_h) or (target_h < h and new_h < target_h):
            new_h = target_h
        try:
            resized = pil_img.resize((int(new_w), int(new_h)), Image.LANCZOS)
            tk_img = ImageTk.PhotoImage(resized)
            label.configure(image=tk_img)
            label.image = tk_img
            label.current_size = (int(new_w), int(new_h))
        except Exception:
            return
        if (new_w, new_h) != (target_w, target_h):
            label.after(16, lambda: animate_zoom(label, pil_img, target_w, target_h))

    # ----------------------------
    # File loading & export
    # ----------------------------
    def load_file():
        file = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv"), ("Excel Files", "*.xlsx")])
        if not file:
            return
        try:
            if file.lower().endswith(".csv"):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
        except Exception as e:
            messagebox.showerror("Error", f"Could not load file:\n{e}")
            return
        reg_col = detect_register_column(df)
        if reg_col and reg_col != "Register_No":
            df.rename(columns={reg_col: "Register_No"}, inplace=True)
        state["df"] = df
        state["raw_df"] = None
        state["preprocessed"] = False
        state["df_file"] = file
        state["stage"] = "loaded"

        status_file_lbl.config(text=os.path.basename(file))
        display_dataframe(df)
        update_stats()         

    # ----------------------------
    # BIG DROPDOWN STYLE
    # ----------------------------
    style = ttk.Style()
    style.configure(
        "Big.TCombobox",
        font=("Segoe UI", 12)   # 👈 increase size (try 13 or 14 if needed)
    )

    # Dropdown list font (VERY IMPORTANT)
    root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 14))

    # ----------------------------
    # Preprocess & Data Process
    # ----------------------------

    def get_eda_columns(df):
        """
        Returns columns suitable for EDA by excluding ID-like columns.
        """
        exclude_cols = []
        for col in df.columns:
            c = col.lower()
            if c.endswith("id") or c.startswith("roll") or c.startswith("admission"):
                exclude_cols.append(col)

        eda_cols = [c for c in df.columns if c not in exclude_cols]
        return eda_cols

    def spi_model_available():
        return os.path.exists(os.path.join(MODEL_DIR, "spi_lr_model.pkl"))
    
    def risk_model_available():
        return os.path.exists(os.path.join(MODEL_DIR, "risk_rf_model.pkl"))

    def preprocess_data(state):
        if state["df"] is None:
            messagebox.showerror("No data", "Load a dataset first.")
            return
    
        if state["raw_df"] is None:
            state["raw_df"] = state["df"].copy()
    
        try:
            df = preprocess_dataframe(state["df"])
        except Exception as e:
            messagebox.showerror("Preprocess Error", str(e))
            return
    
        state["df"] = df
        state["preprocessed"] = True
        state["stage"] = "preprocessed"
        display_dataframe(df)
        update_stats()
    
        messagebox.showinfo(
            "Preprocessing Complete",
            "✔ Dataset cleaned\n"
            "✔ Missing values handled\n"
            "✔ Duplicates removed"
        )

    def tab_button(parent, text, command):
        return tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 14, "bold"),
            bg=PRIMARY,
            fg=WHITE,
            bd=0,
            padx=30,
            pady=10,
            activebackground=PRIMARY_DEEP,
            command=command
        )
    # ----------------------------
    # Clear view
    # ----------------------------
    def clear_view():
        # ----------------------------
        # DROP LOADED DATA COMPLETELY
        # ----------------------------
        state["df"] = None
        state["raw_df"] = None
        state["preprocessed"] = False
        state["stage"] = "idle"
        state["df_file"] = None
    
        # Clear table reference
        state["tree"] = None
    
        # Reset UI labels
        status_file_lbl.config(text="No file loaded")
        status_lbl.config(text="Cleared view — no dataset loaded")
    
        # Update sidebar stats
        update_stats()
    
        # Go back to Home screen
        show_home(main=main, current_theme=current_theme, update_stats=update_stats)
        apply_theme()
        
    # Home then Load File directly under Home as requested
    sb_button("Home", lambda: show_home(main=main, current_theme=current_theme, update_stats=update_stats))
    sb_button("Load File", load_file)  # <-- moved here below Home
    def open_preprocess():
        if not require_stage("loaded", "Preprocess Data"):
            return
        preprocess_data(state)
    
    sb_button("Preprocess Data", open_preprocess)
    
    def open_data_process():
        if not require_stage("preprocessed", "Data Process"):
            return
    
        data_process_preview(
            main=main,
            state=state,
            theme=current_theme,
            apply_theme=apply_theme
        )
    
    sb_button("Data Process", open_data_process)

    tk.Label(sidebar, text="</> DEVELOPER TOOLS", font=("Segoe UI", 13, "bold"), bg=current_theme["colors"]["bg_panel"], fg=PRIMARY).pack(anchor="w", padx=18, pady=(14,6))

    def open_train_model():
        if not require_stage("data_processed", "Train Model"):
            return
        train_ml_models()
    
    sb_button("Train Model", open_train_model)

    def open_predict():
        if not require_stage("trained", "Predict"):
            return    
        run_risk_prediction(
            root=root,
            state=state,
            display_dataframe=display_dataframe,
            update_stats=update_stats,
            apply_theme=apply_theme,
            status_lbl=status_lbl,
            current_theme=current_theme
        )
    
        state["stage"] = "predicted"
    
    sb_button("Predict SPI & Risk", open_predict)

    def open_results():
        if not require_stage("predicted", "Result Analysis"):
            return
    
        state["stage"] = "analyzed"
    
        state["last_view"] = lambda: show_result_analysis(
            parent=main,
            state=state,
            theme=current_theme,
            on_back=apply_theme
        )
    
        show_result_analysis(
            parent=main,
            state=state,
            theme=current_theme,
            on_back=apply_theme
        )
        
    sb_button("Results Analysis", open_results)

    tk.Label(sidebar, text="⬇️ DOWNLOAD", font=("Segoe UI", 13, "bold"), bg=current_theme["colors"]["bg_panel"], fg=PRIMARY).pack(anchor="w", padx=18, pady=(14,6))

    def open_download():
        if not require_stage("analyzed", "Download File"):
            return
    
        show_download_page(
            parent=main,
            state=state,
            theme=current_theme,
            executor=executor,
            status_lbl=status_lbl,
            root=root
        )
        state["stage"] = "downloaded"
    
    sb_button("Download File", open_download)

    tk.Label(sidebar, text="🗑️ CLEAR DATASET", font=("Segoe UI", 13, "bold"), bg=current_theme["colors"]["bg_panel"], fg=PRIMARY).pack(anchor="w", padx=18, pady=(14,6))

    sb_button("Unload File", clear_view)
        
    # ----------------------------
    # SAFE APP SHUTDOWN
    # ----------------------------
    def on_close():
        try:
            executor.shutdown(wait=True)   # stop background threads
        except Exception:
            pass
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_close)

    # ----------------------------
    # Start
    # ----------------------------
    apply_theme()

    show_home(main=main,current_theme=current_theme,update_stats=update_stats)

def start_app():
    root = tk.Tk()
    root.withdraw()   # hide main window first

    # 🔹 SET ICON AS EARLY AS POSSIBLE
    if os.path.exists(APP_ICON):
        try:
            root.iconbitmap(APP_ICON)
        except Exception:
            pass

    # 🔹 Show splash, then start app
    show_splash(parent=root,icon_path=APP_ICON,logo_path=LOGO_PATH,on_close=lambda: run_app(root),duration=2500)

    root.mainloop()

start_app()


# In[ ]:




