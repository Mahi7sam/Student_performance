# download.py
# ==========================================================
# DOWNLOAD CENTER — EXPORT MODULE (FINAL)
# ==========================================================

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from matplotlib.figure import Figure
import pandas as pd
import numpy as np
import os
import re
import unicodedata
import tempfile
from fpdf import FPDF

# ----------------- SHARED UTILITIES -----------------
from utility import (
    detect_name_column,
    detect_gender_column,
    detect_attendance_column,
    detect_register_column,
    detect_subject_columns,
    sanitize_text,
    sanitize_for_fpdf,
    generate_subject_remark,
    performance_band,
    safe_value
)

from result_analysis import (generate_overall_remark, generate_suggestions) 

from data_process import (generate_eda_insights,insight_chart_1,insight_chart_2,insight_chart_3)


# ==========================================================
# MAIN ENTRY
# ==========================================================

def show_download_page(parent,state,theme,executor=None,status_lbl=None,root=None):

    if state.get("df") is None:
        messagebox.showerror("No Data", "Load and preprocess data first.")
        return

    df = state["df"]
    state["stage"] = "downloaded"

    t = theme["colors"]
    try:
        parent.unbind_all("<MouseWheel>")
        parent.unbind_all("<Button-4>")
        parent.unbind_all("<Button-5>")
    except Exception:
        pass
    for w in parent.winfo_children():
        w.destroy()

    # --------------------------------------------------
    # SCROLLABLE CANVAS (MOUSE WHEEL ONLY)
    # --------------------------------------------------
    canvas = tk.Canvas(
        parent,
        bg=t["bg_panel"],
        highlightthickness=0
    )
    canvas.pack(fill="both", expand=True)
    
    scroll_frame = tk.Frame(canvas, bg=t["bg_panel"])
    window_id = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    
    def on_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))
    
    scroll_frame.bind("<Configure>", on_configure)
    
    def resize_canvas(event):
        canvas.itemconfig(window_id, width=event.width)
    
    canvas.bind("<Configure>", resize_canvas)
    
    container = scroll_frame   # 👈 IMPORTANT: reuse your existing code

    a_lbl=tk.Label(
        container,
        text="Download Center",
        font=("Segoe UI", 26, "bold"),
        fg=t["text_heading"],
        bg=t["bg_panel"]
    )
    a_lbl.pack(anchor="w", pady=(0, 16))

    # --------------------------------------------------
    # CARD FACTORY
    # --------------------------------------------------
    def card(title, desc, color, action):
        frame = tk.Frame(container, bg=color, padx=20, pady=16)
        frame.is_card = True
        frame.pack(fill="x", pady=8)

        tk.Label(
            frame, text=title,
            font=("Segoe UI", 16, "bold"),
            fg="white", bg=color
        ).pack(anchor="w")

        tk.Label(
            frame, text=desc,
            font=("Segoe UI", 11),
            fg="white", bg=color
        ).pack(anchor="w", pady=(4, 8))

        tk.Button(
            frame, text="Download",
            font=("Segoe UI", 12, "bold"),
            bg="white", fg=color,
            bd=0, padx=16, pady=6,
            command=action
        ).pack(anchor="e")

    # --------------------------------------------------
    # CARDS
    # --------------------------------------------------
    card(
        "Download Cleaned Dataset",
        "Exports dataset after preprocessing",
        "#1E88E5",
        lambda: export_cleaned_csv(df, status_lbl)
    )

    card(
        "Download Student Wise Subject Performance",
        "Chart-1 : Individual student marks",
        "#43A047",
        lambda: export_student_chart(df, parent, status_lbl)
    )
    
    card(
        "Download Subject Wise Student Performance",
        "Chart-2 : Subject grade distribution",
        "#FB8C00",
        lambda: export_subject_chart(df, parent, status_lbl)
    )
    
    card(
        "Download Performance Distribution",
        "Chart-3 : Overall performance distribution",
        "#8E24AA",
        lambda: export_overall_chart(df, status_lbl)
    )

    card(
        "Download EDA Insights",
        "Exports EDA analytical report",
        "#546E7A",
        lambda: export_eda_pdf(df)
    )

    card(
        "Download Result Analysis",
        "Complete student result analysis report",
        "#C62828",
        lambda: export_result_analysis(df, parent)
    )
    
    # tell GUI how to redraw this page on theme toggle
    state["last_view"] = lambda: show_download_page(
        parent=parent,
        state=state,
        theme=theme,
        executor=executor,
        status_lbl=status_lbl,
        root=root
    )

    # --------------------------------------------------
    # MOUSE WHEEL SCROLL (NO SCROLLBAR)
    # --------------------------------------------------
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    canvas.bind_all("<MouseWheel>", _on_mousewheel)        # Windows
    canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))  # Linux
    canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))   # Linux

    # --------------------------------------------------
    # APPLY CURRENT THEME (SAFE HOOK)
    # --------------------------------------------------
    if parent.master and hasattr(parent.master, "apply_theme"):
        try:
            parent.master.apply_theme()
        except Exception:
            pass
            
# ==========================================================
# EXPORT FUNCTIONS
# ==========================================================

def export_cleaned_csv(df, status_lbl=None):
    path = filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV File", "*.csv")])
    if not path:
        return

    df.to_csv(path, index=False)
    set_status(status_lbl, "Cleaned dataset downloaded")
    messagebox.showinfo("Success", "CSV downloaded successfully")

# ----------------------------------------------------------

def export_student_chart(df, parent, status_lbl=None):
    reg_col = detect_register_column(df)
    mark_cols = detect_subject_columns(df)

    reg = simple_input(parent, "Enter Register Number")
    if not reg or not reg.isdigit():
        return

    row = df[df[reg_col] == int(reg)]
    if row.empty:
        messagebox.showerror("Not Found", "Student not found")
        return

    fig = Figure(figsize=(10, 4))
    ax = fig.add_subplot(111)

    labels = [sanitize_text(c.replace("_Mark", "")) for c in mark_cols]
    values = [row.iloc[0][c] for c in mark_cols]

    ax.bar(labels, values)
    ax.set_ylim(0, 100)
    ax.set_title(f"Student {reg} – Subject Performance")

    save_chart(fig, status_lbl)

# ----------------------------------------------------------

def export_subject_chart(df, parent, status_lbl=None):
    mark_cols = detect_subject_columns(df)

    subjects = [sanitize_text(c.replace("_Mark", "")) for c in mark_cols]
    subject = simple_dropdown(parent, "Select Subject", subjects)
    if not subject:
        return

    col = next(c for c in mark_cols
        if sanitize_text(c.replace("_Mark", "")).lower() == subject.lower())

    fig = Figure(figsize=(8, 4))
    ax = fig.add_subplot(111)

    df[col].value_counts().sort_index().plot(kind="bar", ax=ax)
    ax.set_title(f"{subject} – Distribution")

    save_chart(fig, status_lbl)

# ----------------------------------------------------------

def export_overall_chart(df, status_lbl=None):
    mark_cols = detect_subject_columns(df)
    avg = df[mark_cols].mean(axis=1)

    fig = Figure(figsize=(8, 4))
    ax = fig.add_subplot(111)
    avg.plot(kind="hist", bins=10, ax=ax)
    ax.set_title("Overall Performance Distribution")

    save_chart(fig, status_lbl)

# ----------------------------------------------------------

def export_eda_pdf(df):
    path = filedialog.asksaveasfilename(
        defaultextension=".pdf",
        filetypes=[("PDF File", "*.pdf")]
    )
    if not path:
        return

    pdf = FPDF()
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # ======================================================
    # TITLE
    # ======================================================
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, "EXPLORATORY DATA ANALYSIS (EDA)", ln=True, align="C")
    pdf.ln(6)

    # ======================================================
    # TEXTUAL INSIGHTS (FROM UI LOGIC)
    # ======================================================
    pdf.set_font("Helvetica", size=12)

    for section, points in generate_eda_insights(df):
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, sanitize_for_fpdf(section), ln=True)
        pdf.set_font("Helvetica", size=12)

        for p in points:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(
                0, 8,
                sanitize_for_fpdf("- " + str(p))
            )

        pdf.ln(3)

    # ======================================================
    # CHART 1 — STUDENT-WISE PERFORMANCE (SAMPLE STUDENT)
    # ======================================================
    mark_cols = detect_subject_columns(df)
    reg_col = detect_register_column(df)

    if mark_cols and reg_col:
        sid = df[reg_col].dropna().iloc[0]
        row = df[df[reg_col] == sid].iloc[0]
        subjects = [
            sanitize_text(c.replace("_Mark", "").replace("_Marks", ""))
            for c in mark_cols
        ]
        scores = [row[c] for c in mark_cols]
        
        avg_score = round(sum(scores) / len(scores), 2)
        
        fig = Figure(figsize=(6, 3))
        ax = fig.add_subplot(111)
        
        bars = ax.bar(subjects, scores)
        
        ax.set_ylim(0, 110)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.set_title(f"Student-wise Performance (Avg: {avg_score})")
        ax.tick_params(axis="x", rotation=90)
        
        # ✅ Value above bar
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                h + 2,
                f"{int(h)}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold"
            )

        tmp = os.path.join(tempfile.gettempdir(), "eda_chart_1.png")
        fig.savefig(tmp, dpi=200, bbox_inches="tight")

        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, "Chart 1: Student-wise Mean Performance Distribution", ln=True)
        pdf.image(tmp, x=15, w=180)
        os.remove(tmp)

        insights = insight_chart_1(subjects, scores)
        pdf.ln(2)
        pdf.set_font("Helvetica", size=12)
        for i in insights:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(
                0, 8,
                sanitize_for_fpdf("- " + str(i))
            )

    # ======================================================
    # CHART 2 — SUBJECT-WISE GRADE DISTRIBUTION
    # ======================================================
    subject = sanitize_text(mark_cols[0])

    def grade(m):
        if m == 100: return "S"
        if m >= 90: return "A+"
        if m >= 80: return "A"
        if m >= 70: return "B+"
        if m >= 60: return "B"
        if m >= 50: return "C"
        return "U"

    grades = df[mark_cols[0]].dropna().apply(grade)
    counts = grades.value_counts()
    avg_grade = round(counts.sum() / 11, 2)

    fig = Figure(figsize=(6, 3))
    ax = fig.add_subplot(111)
    ax.bar(counts.index, counts.values)
    ax.set_title(f"Grade Distribution (Avg: {avg_grade})")
    bars = ax.bar(counts.index, counts.values)

    for bar in bars:
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + 0.1,
            f"{int(h)}",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold"
        )

    tmp = os.path.join(tempfile.gettempdir(), "eda_chart_2.png")
    fig.savefig(tmp, dpi=200, bbox_inches="tight")

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Chart 2: Subject-wise Mean Grade Distribution", ln=True)
    pdf.image(tmp, x=15, w=180)
    os.remove(tmp)

    insights = insight_chart_2(counts)
    pdf.ln(2)
    pdf.set_font("Helvetica", size=12)
    for i in insights:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(
            0, 8,
            sanitize_for_fpdf("- " + str(i))
        )

    # ======================================================
    # CHART 3 — OVERALL PERFORMANCE DISTRIBUTION
    # ======================================================
    avg = df[mark_cols].mean(axis=1)
    bins = {
        "<50": (avg < 50).sum(),
        "50–64": ((avg >= 50) & (avg < 65)).sum(),
        "65–79": ((avg >= 65) & (avg < 80)).sum(),
        "≥80": (avg >= 80).sum()
    }

    fig = Figure(figsize=(6, 3))
    ax = fig.add_subplot(111)
    ax.pie(
        [v for v in bins.values() if v > 0],
        labels=[k for k, v in bins.items() if v > 0],
        autopct="%1.1f%%",
        startangle=90
    )
    ax.set_title("Overall Performance Distribution")

    tmp = os.path.join(tempfile.gettempdir(), "eda_chart_3.png")
    fig.savefig(tmp, dpi=200, bbox_inches="tight")

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Chart 3: Overall Performance Distribution", ln=True)
    pdf.image(tmp, x=25, w=160)
    os.remove(tmp)

    insights = insight_chart_3(bins)
    pdf.ln(2)
    pdf.set_font("Helvetica", size=12)
    for i in insights:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(
            0, 8,
            sanitize_for_fpdf("- " + str(i))
        )

    # ======================================================
    # SAVE
    # ======================================================
    pdf.output(path)
    messagebox.showinfo("Success", "EDA report downloaded successfully")

# ----------------------------------------------------------
# HELPER FOR RESULT ANALYSIS EXPORT
def get_multicell_height(pdf, w, h, txt):
    """
    Calculate required height for a multicell WITHOUT rendering it.
    """
    if not txt:
        return h

    # Available width
    max_width = w if w > 0 else (pdf.w - pdf.l_margin - pdf.r_margin)

    words = txt.split(" ")
    line = ""
    lines = 1

    for word in words:
        test = line + word + " "
        if pdf.get_string_width(test) <= max_width:
            line = test
        else:
            lines += 1
            line = word + " "

    return lines * h

def export_result_analysis(df, parent):
    reg_col = detect_register_column(df)
    name_col = detect_name_column(df)
    gender_col = detect_gender_column(df)
    attendance_col = detect_attendance_column(df)
    mark_cols = detect_subject_columns(df)

    reg = simple_input(parent, "Enter Register Number")
    if not reg or not reg.isdigit():
        return

    row_df = df[df[reg_col] == int(reg)]
    if row_df.empty:
        messagebox.showerror("Not Found", "Student not found")
        return

    row = row_df.iloc[0]

    path = filedialog.asksaveasfilename(defaultextension=".pdf",filetypes=[("PDF File", "*.pdf")])
    if not path:
        return

    # ======================================================
    # PDF SETUP
    # ======================================================
    pdf = FPDF()
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # ======================================================
    # HEADING
    # ======================================================
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, "RESULT ANALYSIS", ln=True, align="C")
    pdf.ln(6)

    # ======================================================
    # PROFILE
    # ======================================================
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Student Profile", ln=True)
    pdf.ln(2)

    pdf.set_font("Helvetica", size=12)

    marks = [safe_value(row, c, 0) for c in mark_cols]
    avg = np.mean(marks)
    spi = safe_value(row, "SPI", None)
    attendance = safe_value(row, attendance_col, None) if attendance_col else None

    pdf.cell(0, 8, sanitize_for_fpdf(
        f"Name            : {safe_value(row, name_col, 'Student')}"
    ), ln=True)
    
    pdf.cell(0, 8, sanitize_for_fpdf(
        f"Register No     : {row[reg_col]}"
    ), ln=True)
    
    pdf.cell(0, 8, sanitize_for_fpdf(
        f"Gender          : {safe_value(row, gender_col, 'N/A')}"
    ), ln=True)
    
    if attendance is not None:
        pdf.cell(0, 8, sanitize_for_fpdf(
            f"Attendance      : {attendance:.2f}%"
        ), ln=True)
    
    if spi is not None:
        pdf.cell(0, 8, sanitize_for_fpdf(
            f"SPI             : {spi:.2f}"
        ), ln=True)
    
    pdf.cell(0, 8, sanitize_for_fpdf(
        f"Performance     : {performance_band(avg)}"
    ), ln=True)

    pdf.ln(6)

    # ======================================================
    # SUBJECT PERFORMANCE TABLE
    # ======================================================
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Subject Performance", ln=True)
    pdf.ln(2)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(70, 8, "Subject", border=1)
    pdf.cell(25, 8, "Marks", border=1)
    pdf.cell(0, 8, "Remark", border=1, ln=True)

    pdf.set_font("Helvetica", size=11)

    for c in mark_cols:
        subject = sanitize_for_fpdf(
            sanitize_text(c.replace("_Mark", "").replace("_Marks", ""))
        )
        mark = sanitize_for_fpdf(str(safe_value(row, c, 0)))
        remark = sanitize_for_fpdf(generate_subject_remark(c, safe_value(row, c, 0)))
    
        # --- calculate required row height ---
        h_subject = get_multicell_height(pdf, 70, 8, subject)
        h_mark    = get_multicell_height(pdf, 25, 8, mark)
        h_remark  = get_multicell_height(pdf, pdf.w - pdf.l_margin - pdf.r_margin - 95, 8, remark)
    
        row_height = max(h_subject, h_mark, h_remark)
    
        # --- check page break ---
        if pdf.get_y() + row_height > pdf.page_break_trigger:
            pdf.add_page()
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(70, 8, "Subject", border=1)
            pdf.cell(25, 8, "Marks", border=1)
            pdf.cell(0, 8, "Remark", border=1, ln=True)
            pdf.set_font("Helvetica", size=11)
    
        x, y = pdf.get_x(), pdf.get_y()
    
        # --- draw row ---
        pdf.multi_cell(70, 8, subject, border=1)
        pdf.set_xy(x + 70, y)
        pdf.multi_cell(25, 8, mark, border=1)
        pdf.set_xy(x + 95, y)
        pdf.multi_cell(0, 8, remark, border=1)
    
        pdf.set_y(y + row_height)

    pdf.ln(6)

    # ======================================================
    # PERFORMANCE SUMMARY
    # ======================================================
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Performance Summary", ln=True)
    pdf.ln(2)

    highest = mark_cols[np.argmax(marks)]
    lowest = mark_cols[np.argmin(marks)]
    risk = "High" if avg < 55 else "Medium" if avg < 70 else "Low"

    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 8, sanitize_for_fpdf(
        f"Average Marks : {avg:.2f}"
    ), ln=True)
    
    pdf.cell(0, 8, sanitize_for_fpdf(
        f"Highest Score : {sanitize_text(highest)} ({max(marks)})"
    ), ln=True)
    
    pdf.cell(0, 8, sanitize_for_fpdf(
        f"Lowest Score  : {sanitize_text(lowest)} ({min(marks)})"
    ), ln=True)
    
    pdf.cell(0, 8, sanitize_for_fpdf(
        f"Risk Level    : {risk}"
    ), ln=True)

    pdf.ln(6)

    # ======================================================
    # OVERALL REMARKS
    # ======================================================
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Overall Remarks", ln=True)
    pdf.ln(2)

    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(
        0, 8,
        sanitize_for_fpdf(
            generate_overall_remark(
                marks=marks,
                attendance=attendance,
                spi=spi
            )
        )
    )

    # ======================================================
    # SUGGESTIONS
    # ======================================================
    
    # 🔑 FORCE cursor back to left margin
    pdf.set_xy(pdf.l_margin, pdf.get_y())    
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Suggestions", ln=True)
    pdf.ln(2)    
    subjects_clean = [
        c.replace("_Mark", "").replace("_Marks", "")
        for c in mark_cols
    ]    
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(
        0, 8,
        sanitize_for_fpdf(
            generate_suggestions(
                marks=marks,
                subjects=subjects_clean,
                attendance=attendance
            )
        )
    )

    # ======================================================
    # CHART PAGE
    # ======================================================
    try:
        from matplotlib.figure import Figure

        fig = Figure(figsize=(6, 3))
        ax = fig.add_subplot(111)

        bars = ax.bar(subjects_clean, marks)
        
        # 1️⃣ Y-axis limit and ticks
        ax.set_ylim(0, 110)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        
        ax.set_title("Subject-wise Performance")
        ax.tick_params(axis="x", rotation=90)
        
        # 2️⃣ Show value above each bar
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + 2,                 # small gap above bar
                f"{int(height)}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold"
            )

        tmp_img = os.path.join(
            tempfile.gettempdir(),
            f"result_chart_{reg}.png"
        )
        fig.savefig(tmp_img, dpi=200, bbox_inches="tight")

        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, "Performance Chart", ln=True)
        pdf.image(tmp_img, x=15, w=180)

        os.remove(tmp_img)
    except Exception:
        pass

    # ======================================================
    # SAVE
    # ======================================================
    pdf.output(path)
    messagebox.showinfo("Success", "Result analysis report downloaded")

# ==========================================================
# HELPERS
# ==========================================================

def set_status(status_lbl, text):
    if status_lbl:
        try:
            status_lbl.config(text=text)
            status_lbl.update_idletasks()
        except Exception:
            pass

def save_chart(fig, status_lbl=None):
    path = filedialog.asksaveasfilename(defaultextension=".jpg",
        filetypes=[("JPEG Image", "*.jpg"), ("JPEG Image", "*.jpeg")]
    )
    if not path:
        return
    fig.savefig(path,dpi=300,bbox_inches="tight",facecolor="white",format="jpg")
    set_status(status_lbl, "Chart downloaded")
    messagebox.showinfo("Saved", "Chart downloaded successfully")

def simple_input(parent, title):
    win = tk.Toplevel(parent)
    win.title(title)
    win.geometry("280x140")
    win.grab_set()

    var = tk.StringVar()
    tk.Label(win, text=title).pack(pady=6)
    tk.Entry(win, textvariable=var).pack()

    result = {"v": None}
    tk.Button(win, text="OK", command=lambda: (result.update(v=var.get()), win.destroy())).pack(pady=6)
    parent.wait_window(win)
    return result["v"]

def simple_dropdown(parent, title, options):
    win = tk.Toplevel(parent)
    win.title(title)
    win.geometry("300x150")
    win.grab_set()

    var = tk.StringVar(value=options[0])
    tk.Label(win, text=title).pack(pady=6)
    ttk.Combobox(win, values=options, textvariable=var, state="readonly").pack()

    result = {"v": None}
    tk.Button(win, text="OK", command=lambda: (result.update(v=var.get()), win.destroy())).pack(pady=6)
    parent.wait_window(win)
    return result["v"]
