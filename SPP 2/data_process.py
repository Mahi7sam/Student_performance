# data_process.py
# ==========================================================
# INDUSTRIAL DATA PROCESS & ANALYTICS MODULE
# ----------------------------------------------------------
# ✔ Table Info
# ✔ Visualization
# ✔ EDA Insights
# ✔ Before vs After
# ==========================================================

import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import numpy as np
import re

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# ==========================================================
# IMPORT SHARED UTILITIES
# ==========================================================

from utility import (
    infer_role,
    count_outliers_series,
    ToolTip,
    detect_subject_columns,
    detect_register_column,
    add_bar_labels,
    apply_chart_theme,
    sanitize_text
)

# ==========================================================
# COLOR CONSTANTS
# ==========================================================

CHART_BLUE   = "#1E88E5"
CHART_GREEN  = "#2E7D32"
CHART_ORANGE = "#FB8C00"
CHART_RED    = "#C62828"

GRADE_COLORS = {
    "S":  "#2E7D32",
    "A+": "#388E3C",
    "A":  "#66BB6A",
    "B+": "#FBC02D",
    "B":  "#FB8C00",
    "C":  "#F57C00",
    "U":  "#C62828"
}

PERF_COLORS = ["#C62828", "#FB8C00", "#AF8F00", "#2E7D32"]

# ==========================================================
# MAIN ENTRY FUNCTION
# ==========================================================

def data_process_preview(main, state, theme, apply_theme):
    state["stage"] = "data_processed"
    state["last_view"] = lambda: data_process_preview(
        main=main,
        state=state,
        theme=theme,
        apply_theme=apply_theme
    )
    if state.get("df") is None:
        messagebox.showerror("No Data", "Load a dataset first.")
        return

    df = state["df"]

    for w in main.winfo_children():
        w.destroy()

    tab_bar = tk.Frame(main, bg=theme["colors"]["bg_panel"])
    tab_bar.pack(fill="x", padx=16, pady=(12, 4))

    content = tk.Frame(main, bg=theme["colors"]["bg_panel"])
    content.pack(fill="both", expand=True, padx=16, pady=12)

    def clear_content():
        for w in content.winfo_children():
            w.destroy()

    # ======================================================
    # TAB 1 : TABLE INFO
    # ======================================================

    def show_table_info():
        clear_content()

        tk.Label(
            content,
            text="TABLE INFORMATION",
            font=("Segoe UI", 18, "bold"),
            fg=theme["colors"]["text_heading"],
            bg=theme["colors"]["bg_panel"]
        ).pack(anchor="w", pady=(0, 10))

        table_frame = tk.Frame(content, bg=theme["colors"]["bg_panel"])
        table_frame.pack(fill="both", expand=True)

        columns = [
            "Column Name", "Data Type", "Role",
            "Missing %", "Unique Values",
            "Mean", "Median", "Std Dev",
            "Min", "Max", "Outliers"
        ]

        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=18)

        for col in columns:
            tree.heading(col, text=col, anchor="center")
            tree.column(col, anchor="center", width=150, stretch=True)

        v_scroll = ttk.Scrollbar(
            table_frame, orient="vertical",
            command=tree.yview, style="Dark.Vertical.TScrollbar"
        )
        h_scroll = ttk.Scrollbar(
            table_frame, orient="horizontal",
            command=tree.xview, style="Dark.Horizontal.TScrollbar"
        )

        tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ns")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        for col in df.columns:
            s = df[col]

            dtype = str(s.dtype)
            role = infer_role(col)
            missing = round(s.isnull().mean() * 100, 2)
            unique = s.nunique()

            if pd.api.types.is_numeric_dtype(s):
                mean = round(s.mean(), 2)
                median = round(s.median(), 2)
                std = round(s.std(), 2)
                min_v = round(s.min(), 2)
                max_v = round(s.max(), 2)
                outliers = count_outliers_series(s)
            else:
                mean = median = std = min_v = max_v = "-"
                outliers = "-"

            tree.insert(
                "", "end",
                values=(
                    col, dtype, role,
                    f"{missing}%",
                    unique,
                    mean, median, std,
                    min_v, max_v,
                    outliers
                )
            )

        apply_theme()

    # ======================================================
    # TAB BUTTON FACTORY
    # ======================================================

    def tab_button(parent, text, command):
        return tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 14, "bold"),
            bg=theme["colors"]["accent"],
            fg="white",
            bd=0,
            padx=28,
            pady=8,
            command=command
        )

    tab_button(tab_bar, "TABLE INFO", show_table_info).pack(side="left", padx=6)
    wire_remaining_tabs(tab_bar, content, state, theme, apply_theme)

    show_table_info()
    apply_theme()
    
# ==========================================================
# ---------------- CHART INSIGHTS ---------------------------
# ==========================================================

def insight_chart_1(subjects, scores):
    insights = []

    avg = np.mean(scores)
    low = sum(s < 60 for s in scores)
    high_sub = subjects[np.argmax(scores)]
    high_score = max(scores)

    if avg >= 75:
        insights.append("✔ Student shows strong overall performance.")
    elif avg >= 60:
        insights.append("⚠ Student performance is average and can be improved.")
    else:
        insights.append("❗ Student is academically weak and needs support.")

    insights.append(f"📘 Highest score in {high_sub} ({high_score})")

    if low > 0:
        insights.append(f"🚨 {low} subject(s) below pass mark (60).")

    return insights


def insight_chart_2(counts):
    insights = []

    fail = counts.get("U", 0)

    if fail == 0:
        insights.append("✔ No failures in this subject.")
    else:
        insights.append(f"🚨 {fail} students have failed this subject.")

    top_grade = counts.idxmax()
    insights.append(f"🏆 Most students scored grade '{top_grade}'.")

    return insights


def insight_chart_3(bins):
    insights = []

    total = sum(bins.values())
    below = bins.get("<50", 0)

    if total > 0 and (below / total) > 0.3:
        insights.append("🚨 High academic risk: More than 30% students are below pass level.")
    else:
        insights.append("✔ Majority of students are academically safe.")

    insights.append(
        f"📊 Performance split → "
        f"<50: {bins['<50']}, "
        f"50–64: {bins['50–64']}, "
        f"65–79: {bins['65–79']}, "
        f"≥80: {bins['≥80']}"
    )

    return insights

# ==========================================================
# VISUALIZATION TAB
# ==========================================================

def show_visualization_tab(content, state, theme, apply_theme):
    df = state["df"]
    for w in content.winfo_children():
        w.destroy()

    # ------------------ Scrollable Area ------------------
    canvas = tk.Canvas(content, bg=theme["colors"]["bg_panel"], highlightthickness=0)
    canvas.pack(side="left", fill="both", expand=True)
    
    vbar = ttk.Scrollbar(
        content, orient="vertical",
        command=canvas.yview,
        style="Dark.Vertical.TScrollbar"
    )
    vbar.pack(side="right", fill="y")
    
    canvas.configure(yscrollcommand=vbar.set)
    
    body = tk.Frame(canvas, bg=theme["colors"]["bg_panel"])
    canvas_window = canvas.create_window((0, 0), window=body, anchor="nw")
    
    # 🔥 THIS IS THE KEY FIX
    def resize_body(event):
        canvas.itemconfig(canvas_window, width=event.width)
    
    canvas.bind("<Configure>", resize_body)
    body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    # ------------------ Detect Columns ------------------
    mark_cols = [
        c for c in detect_subject_columns(df)
        if re.search(r"(?i)_mark(s)?$", c)
    ]
    subjects = [re.sub(r"(?i)_marks?$", "", c) for c in mark_cols]

    reg_col = detect_register_column(df)
    if not reg_col or not mark_cols:
        messagebox.showerror("Error", "Required columns not found.")
        return

    # ====================================================
    # 🔹 CHART 1 — STUDENT-WISE PERFORMANCE
    # ====================================================

    tk.Label(
        body,
        text="Chart 1: Student-wise Performance",
        font=("Segoe UI", 18, "bold"),
        fg=theme["colors"]["text_heading"],
        bg=theme["colors"]["bg_panel"]
    ).pack(anchor="w", padx=12, pady=(8, 4))

    search_frame = tk.Frame(body, bg=theme["colors"]["bg_panel"])
    search_frame.pack(anchor="w", padx=12, pady=6)

    tk.Label(
        search_frame, text="Register No:",
        font=("Segoe UI", 12),
        bg=theme["colors"]["bg_panel"],
        fg=theme["colors"]["text_primary"]
    ).pack(side="left", padx=(0, 6))

    first_reg = df[reg_col].dropna().iloc[0] if not df[reg_col].dropna().empty else ""
    student_var = tk.StringVar(value=str(first_reg))
    entry = ttk.Entry(search_frame, textvariable=student_var, width=18)
    entry.pack(side="left")

    fig1 = Figure(figsize=(11, 4))
    ax1 = fig1.add_subplot(111)
    chart1_block = tk.Frame(body, bg=theme["colors"]["bg_panel"])
    chart1_block.pack(fill="x", expand=True)   # 🔥 allow height 
    canvas1 = FigureCanvasTkAgg(fig1, chart1_block)  
    canvas1.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=6)

    def draw_chart_1():
        ax1.clear()
        apply_chart_theme(fig1, ax1, theme)
        sid = student_var.get().strip()
        if not sid.isdigit():
            return

        row = df[df[reg_col] == int(sid)]
        if row.empty:
            return

        scores = [row.iloc[0][c] for c in mark_cols]
        bars = ax1.bar(subjects, scores, color=CHART_BLUE)

        ax1.set_ylim(0, 100)
        ax1.set_title(f"Student {sid} – Subject Marks")
        ax1.tick_params(axis="x", rotation=0)

        add_bar_labels(ax1, bars)
        canvas1.draw()
        # ---------- INSIGHT (Chart 1) ----------
        if hasattr(draw_chart_1, "insight_lbl"):
            draw_chart_1.insight_lbl.destroy()
    
        insights = insight_chart_1(subjects, scores)
    
        draw_chart_1.insight_lbl = tk.Label(
            body,
            text="Insight:\n• " + "\n• ".join(insights),
            font=("Segoe UI", 12),
            fg=theme["colors"].get("text_muted", theme["colors"]["text_primary"]),
            bg=theme["colors"]["bg_panel"],
            justify="left",
            wraplength=1000
        )
        draw_chart_1.insight_lbl.pack(fill="x", padx=20, pady=(4, 12))
        
    student_var.trace_add("write", lambda *a: draw_chart_1())
    draw_chart_1()

    # ====================================================
    # 🔹 CHART 2 — SUBJECT-WISE GRADE DISTRIBUTION
    # ====================================================

    tk.Label(
        body,
        text="Chart 2: Subject-wise Grade Distribution",
        font=("Segoe UI", 18, "bold"),
        fg=theme["colors"]["text_heading"],
        bg=theme["colors"]["bg_panel"]
    ).pack(anchor="w", padx=12, pady=(16, 4))

    subject_var = tk.StringVar(value=subjects[0])
    combo = ttk.Combobox(body, textvariable=subject_var,
                         values=subjects, state="readonly", width=22)
    combo.pack(anchor="w", padx=12, pady=4)

    fig2 = Figure(figsize=(11, 4))
    ax2 = fig2.add_subplot(111)
    canvas2 = FigureCanvasTkAgg(fig2, body)
    canvas2.get_tk_widget().pack(fill="x", padx=12)

    def grade(m):
        if m == 100: return "S"
        if m >= 90: return "A+"
        if m >= 80: return "A"
        if m >= 70: return "B+"
        if m >= 60: return "B"
        if m >= 50: return "C"
        return "U"

    def draw_chart_2():
        ax2.clear()
        apply_chart_theme(fig2, ax2, theme)
        col = f"{subject_var.get()}_Mark"

        grades = df[col].dropna().apply(grade)
        counts = grades.value_counts().reindex(
            ["S","A+","A","B+","B","C","U"], fill_value=0
        )

        colors = [GRADE_COLORS[g] for g in counts.index]
        bars = ax2.bar(counts.index, counts.values, color=colors)

        ax2.set_title(f"{subject_var.get()} – Grade Distribution")
        add_bar_labels(ax2, bars)
        canvas2.draw()
        # ---------- INSIGHT (Chart 2) ----------
        if hasattr(draw_chart_2, "insight_lbl"):
            draw_chart_2.insight_lbl.destroy()
    
        insights = insight_chart_2(counts)
    
        draw_chart_2.insight_lbl = tk.Label(
            body,
            text="Insight:\n• " + "\n• ".join(insights),
            font=("Segoe UI", 12),
            fg=theme["colors"].get("text_muted", theme["colors"]["text_primary"]),
            bg=theme["colors"]["bg_panel"],
            justify="left",
            wraplength=1000
        )
        draw_chart_2.insight_lbl.pack(fill="x", padx=20, pady=(4, 12))

    subject_var.trace_add("write", lambda *a: draw_chart_2())
    draw_chart_2()

    body.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox("all"))
    
    # ====================================================
    # 🔹 CHART 3 — OVERALL PERFORMANCE DISTRIBUTION
    # ====================================================
    tk.Frame(body, height=20, bg=theme["colors"]["bg_panel"]).pack()
    tk.Label(
        body,
        text="Chart 3: Overall Performance Distribution",
        font=("Segoe UI", 18, "bold"),
        fg=theme["colors"]["text_heading"],
        bg=theme["colors"]["bg_panel"]
    ).pack(anchor="w", padx=12, pady=(16, 4))
    fig3 = Figure(figsize=(11, 4))
    ax3 = fig3.add_subplot(111)
    
    canvas3 = FigureCanvasTkAgg(fig3, body)
    canvas3.get_tk_widget().pack(fill="x", padx=12)
    
    avg = df[mark_cols].mean(axis=1)
    
    bins = {
        "<50": (avg < 50).sum(),
        "50–64": ((avg >= 50) & (avg < 65)).sum(),
        "65–79": ((avg >= 65) & (avg < 80)).sum(),
        "≥80": (avg >= 80).sum()
    }
    
    ax3.clear()
    apply_chart_theme(fig3, ax3, theme)
    
    labels = list(bins.keys())
    values = list(bins.values())
    
    # 🔥 Remove zero-value slices
    labels, values = zip(*[(l, v) for l, v in zip(labels, values) if v > 0])
    
    wedges, texts, autotexts = ax3.pie(
        values,
        labels=labels,
        autopct=lambda p: f"{p:.1f}%" if p > 0 else "",
        startangle=90,
        colors=PERF_COLORS[:len(values)],
        textprops={"color": theme["colors"]["text_primary"]}
    )
    
    ax3.set_title("Overall Student Performance")
    ax3.axis("equal")  # 🔒 keep circular
    
    canvas3.draw()
    apply_theme()
    body.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox("all"))
    # ---------- INSIGHT (Chart 3) ----------
    insights = insight_chart_3(bins)

    insight_lbl = tk.Label(
        body,
        text="Insight:\n• " + "\n• ".join(insights),
        font=("Segoe UI", 12),
        fg=theme["colors"].get("text_muted", theme["colors"]["text_primary"]),
        bg=theme["colors"]["bg_panel"],
        justify="left",
        wraplength=1000
    )
    insight_lbl.pack(fill="x", padx=20, pady=(6, 18))
    # ✅ FIX 2 — force scrollregion AFTER all charts render
    body.update_idletasks()
    canvas.after(
        50,
        lambda: canvas.configure(scrollregion=canvas.bbox("all"))
    )

# ==========================================================
# EDA + BEFORE/AFTER (UNCHANGED LOGIC)
# ==========================================================

def generate_eda_insights(df):
    try:
        subject_candidates = detect_subject_columns(df)
    except Exception as e:
        return [(
            "EDA ERROR",
            [
                "Subject columns could not be detected.",
                str(e),
                "Tip: Expected columns like Maths_Mark, Physics_Marks"
            ]
        )]
    mark_cols = [
        c for c in subject_candidates
        if re.search(r"(?i)_mark(s)?$", c)
    ]
    if not mark_cols:
        return [(
            "EDA",
            ["No subject mark columns detected (_Mark / _Marks)."]
        )]
    reg_col = detect_register_column(df)
    avg_marks = df[mark_cols].mean(axis=1).rename("AVG_MARKS")

    insights = []

    insights.append((
        "A. DATA QUALITY",
        [
            f"Total Students: {len(df)}",
            f"Columns: {len(df.columns)}",
            f"Overall Missing %: {round(df.isnull().mean().mean() * 100, 2)}%",
            f"Duplicate Register Numbers: {df[reg_col].duplicated().sum() if reg_col else 0}"
        ]
    ))

    insights.append((
        "B. SUBJECT PERFORMANCE",
        [f"{sanitize_text(c)} → Avg: {df[c].mean():.2f}" for c in mark_cols]
    ))

    # ---------- OVERALL RANGE ----------
    avg = df[mark_cols].mean(axis=1)

    bins = {
        "<50": (avg < 50).sum(),
        "50–64": ((avg >= 50) & (avg < 65)).sum(),
        "65–79": ((avg >= 65) & (avg < 80)).sum(),
        "≥80": (avg >= 80).sum()
    }
    
    insights.append((
        "C. OVERALL PERFORMANCE DISTRIBUTION",
        [f"{k}: {v} students" for k, v in bins.items()]
    ))

    pass_count = (avg >= 50).sum()
    fail_count = (avg < 50).sum()
    
    insights.append((
        "D. PASS / FAIL SUMMARY",
        [
            f"Passed Students: {pass_count}",
            f"Failed Students: {fail_count}",
            f"Pass Percentage: {round((pass_count / len(df)) * 100, 2) if len(df) else 0}%"
        ]
    ))

    # ---------- DIFFICULT OF SUBJECTS ----------
    difficulty = {
        sanitize_text(c): round((df[c] < 50).mean() * 100, 2)
        for c in mark_cols
    }
    
    insights.append((
        "E. SUBJECT DIFFICULTY (FAIL %)",
        [f"{k}: {v}% failures" for k, v in difficulty.items()]
    ))

    # ---------- ATTENDANCE vs MARKS ----------
    attendance_col = next(
        (c for c in df.columns if "attendance" in c.lower()),
        None
    )
    
    if attendance_col:
        valid = df[[attendance_col]].join(avg_marks).dropna()
    
        if len(valid) >= 5:
            corr = valid[attendance_col].corr(valid["AVG_MARKS"])
            strength = (
                "Strong" if abs(corr) >= 0.7 else
                "Moderate" if abs(corr) >= 0.4 else
                "Weak"
            )
    
            insights.append((
                "F. ATTENDANCE vs PERFORMANCE",
                [
                    f"Attendance Column: {attendance_col}",
                    f"Correlation with Marks: {corr:.3f}",
                    f"Relationship Strength: {strength}",
                    "✔ Higher attendance generally improves performance"
                    if corr > 0.3 else
                    "⚠ Attendance has limited impact on marks"
                ]
            ))
    
    # ---------- STUDY HOURS vs MARKS ----------
    study_col = next(
        (c for c in df.columns if "study" in c.lower() and "hour" in c.lower()),
        None
    )
    
    if study_col:
        valid = df[[study_col]].join(avg_marks).dropna()
    
        if len(valid) >= 5:
            corr = valid[study_col].corr(valid["AVG_MARKS"])
            strength = (
                "Strong" if abs(corr) >= 0.7 else
                "Moderate" if abs(corr) >= 0.4 else
                "Weak"
            )
    
            insights.append((
                "G. STUDY HOURS vs PERFORMANCE",
                [
                    f"Study Hours Column: {study_col}",
                    f"Correlation with Marks: {corr:.3f}",
                    f"Relationship Strength: {strength}",
                    "✔ Study time strongly influences academic success"
                    if corr > 0.4 else
                    "⚠ Study time alone is not sufficient"
                ]
            ))

    return insights

def show_eda_tab(content, state, theme, apply_theme):
    for w in content.winfo_children():
        w.destroy()

    canvas = tk.Canvas(content, bg=theme["colors"]["bg_panel"], highlightthickness=0)
    canvas.pack(side="left", fill="both", expand=True)
    
    vbar = ttk.Scrollbar(
        content, orient="vertical",
        command=canvas.yview,
        style="Dark.Vertical.TScrollbar"
    )
    vbar.pack(side="right", fill="y")
    
    canvas.configure(yscrollcommand=vbar.set)
    
    body = tk.Frame(canvas, bg=theme["colors"]["bg_panel"])
    canvas_window = canvas.create_window((0, 0), window=body, anchor="nw")
    
    # 🔥 THIS IS THE KEY FIX
    def resize_body(event):
        canvas.itemconfig(canvas_window, width=event.width)
    
    canvas.bind("<Configure>", resize_body)
    body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    for title, points in generate_eda_insights(state["df"]):
        tk.Label(
            body,
            text=title,
            font=("Segoe UI", 14, "bold"),
            fg=theme["colors"]["accent"],
            bg=theme["colors"]["bg_panel"]
        ).pack(anchor="w", pady=6)

        for p in points:
            tk.Label(
                body,
                text="• " + p,
                font=("Segoe UI", 12),
                fg=theme["colors"]["text_primary"],
                bg=theme["colors"]["bg_panel"]
            ).pack(anchor="w", padx=20)
    if not body.winfo_children():
        tk.Label(
            body,
            text="No EDA insights available for this dataset.",
            font=("Segoe UI", 13),
            fg=theme["colors"].get("text_muted", theme["colors"]["text_primary"]),
            bg=theme["colors"]["bg_panel"]
        ).pack(pady=20)
    # ✅ FIX 3 — force EDA canvas refresh
    body.update_idletasks()
    canvas.after(
        50,
        lambda: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    apply_theme()

def show_before_after_tab(content, state, theme, apply_theme):
    for w in content.winfo_children():
        w.destroy()

    if state.get("raw_df") is None:
        messagebox.showinfo("Info", "No preprocessing history available.")
        return

    before = state["raw_df"]
    after = state["df"]

    def summary(df):
        reg = detect_register_column(df)
        return {
            "Rows": len(df),
            "Columns": len(df.columns),
            "Missing %": round(df.isnull().mean().mean() * 100, 2),
            "Duplicates": df[reg].duplicated().sum() if reg else 0
        }

    b = summary(before)
    a = summary(after)

    tree = ttk.Treeview(
        content,
        columns=("Metric", "Before", "After"),
        show="headings",
        height=4
    )

    for c in ("Metric", "Before", "After"):
        tree.heading(c, text=c)
        tree.column(c, anchor="center", width=220)

    for k in b:
        tree.insert("", "end", values=(k, b[k], a[k]))

    tree.pack(fill="x", padx=20, pady=10)
    apply_theme()


def wire_remaining_tabs(tab_bar, content, state, theme, apply_theme):

    def tab_button(text, cmd):
        return tk.Button(
            tab_bar,
            text=text,
            font=("Segoe UI", 14, "bold"),
            bg=theme["colors"]["accent"],
            fg="white",
            bd=0,
            padx=28,
            pady=8,
            command=cmd
        )

    def open_visualization():
        state["last_view"] = lambda: show_visualization_tab(
            content, state, theme, apply_theme
        )
        show_visualization_tab(content, state, theme, apply_theme)
    
    tab_button(
        "VISUALIZATION",
        open_visualization
    ).pack(side="left", padx=6)

    tab_button(
        "EDA",
        lambda: show_eda_tab(content, state, theme, apply_theme)
    ).pack(side="left", padx=6)

    tab_button(
        "BEFORE vs AFTER",
        lambda: show_before_after_tab(content, state, theme, apply_theme)
    ).pack(side="left", padx=6)
