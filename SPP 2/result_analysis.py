# result_analysis.py
# ==========================================================
# STUDENT RESULT ANALYSIS — UI MODULE (FINAL)
# ----------------------------------------------------------
# ✔ Backward compatible
# ✔ Utility-driven
# ✔ Main-GUI safe
# ✔ Complete dashboard (as per sketch)
# ==========================================================

import tkinter as tk
import os
from tkinter import ttk, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Wedge
from PIL import Image, ImageTk
import pandas as pd
import numpy as np

from utility import (
    detect_register_column,
    detect_name_column,
    detect_gender_column,
    detect_attendance_column,
    detect_subject_columns,
    safe_value,
    generate_subject_remark,
    performance_band,
    safe_open_image,
    resource_path
)

GREEN = "#2E7D32"
ORANGE = "#FB8C00"
RED = "#C62828"

MALE_IMG = resource_path(os.path.join("images", "male.png"))
FEMALE_IMG = resource_path(os.path.join("images", "female.jpg"))

def optional_field(row, label, *possible_cols):
    for c in possible_cols:
        if c in row and pd.notna(row[c]):
            return f"{label}: {row[c]}"
    return f"{label}: N/A"

def subject_color_palette(n):
    """
    Deterministic color palette for subjects
    """
    base_colors = [
        "#42A5F5",  # Blue
        "#66BB6A",  # Green
        "#FFA726",  # Orange
        "#AB47BC",  # Purple
        "#EF5350",  # Red
        "#26C6DA",  # Cyan
        "#FFCA28",  # Yellow
        "#8D6E63",  # Brown
        "#78909C",  # Grey
        "#EC407A",  # Pink
        "#7E57C2",  # Deep Purple
        "#26A69A"   # Teal
    ]
    return [base_colors[i % len(base_colors)] for i in range(n)]

def generate_suggestions(marks, subjects, attendance=None, pass_mark=50):
    """
    Rule-based academic suggestions generator
    Uses marks + attendance
    Deterministic, explainable, safe
    """

    suggestions = []

    # Clean marks
    valid = [(s, m) for s, m in zip(subjects, marks) if pd.notna(m)]
    if not valid:
        return "• Insufficient data to generate suggestions."

    values = [m for _, m in valid]
    avg = np.mean(values)

    # ---------------- Weak subjects ----------------
    weak = [s for s, m in valid if m < pass_mark]
    if weak:
        subjects_txt = ", ".join(weak[:3])
        suggestions.append(
            f"• Focus on improving fundamentals in {subjects_txt}."
        )

    # ---------------- Overall performance ----------------
    if avg < 55:
        suggestions.append(
            "• Daily revision and concept reinforcement is strongly recommended."
        )
    elif avg < 70:
        suggestions.append(
            "• Regular practice and weekly self-assessment will improve consistency."
        )
    else:
        suggestions.append(
            "• Maintain current study approach and attempt advanced problems."
        )

    # ---------------- Attendance ----------------
    if attendance is not None:
        if attendance < 75:
            suggestions.append(
                "• Attendance below 75% may impact performance — improve class participation."
            )
        elif attendance < 85:
            suggestions.append(
                "• Increasing attendance can further strengthen academic outcomes."
            )

    # ---------------- Consistency ----------------
    if max(values) - min(values) > 30:
        suggestions.append(
            "• Large variation across subjects detected — balance study time evenly."
        )

    return "\n".join(suggestions)

def generate_overall_remark(marks, attendance=None, spi=None, pass_mark=50):
    """
    Deterministic overall academic remark generator
    (No ML, explainable, production-safe)
    """

    marks = [m for m in marks if pd.notna(m)]
    if not marks:
        return "• Insufficient academic data to generate remarks."

    avg = np.mean(marks)
    fails = sum(1 for m in marks if m < pass_mark)
    spread = max(marks) - min(marks)

    lines = []

    # ---------------- Academic performance ----------------
    if avg >= 80:
        lines.append("• The student demonstrates strong overall academic performance.")
    elif avg >= 60:
        lines.append("• The student shows satisfactory academic performance.")
    else:
        lines.append("• The student’s academic performance requires improvement.")

    # ---------------- Failures ----------------
    if fails == 0:
        lines.append("• No subject failures are observed.")
    elif fails <= 2:
        lines.append(f"• {fails} subject(s) require focused academic attention.")
    else:
        lines.append("• Multiple subjects show weak performance and need immediate intervention.")

    # ---------------- Consistency ----------------
    if spread <= 15:
        lines.append("• Performance is consistent across subjects.")
    elif spread <= 30:
        lines.append("• Moderate variation is observed across subjects.")
    else:
        lines.append("• Significant variation in subject-wise performance is observed.")

    # ---------------- Attendance ----------------
    if attendance is not None:
        if attendance >= 85:
            lines.append("• Attendance is excellent and supports academic progress.")
        elif attendance >= 75:
            lines.append("• Attendance is satisfactory.")
        else:
            lines.append("• Low attendance may be impacting academic performance.")

    # ---------------- SPI ----------------
    if spi is not None:
        if spi >= 0.75:
            lines.append("• Overall academic index indicates strong standing.")
        elif spi >= 0.6:
            lines.append("• Academic index indicates average standing.")
        else:
            lines.append("• Academic index indicates elevated academic risk.")

    return "\n".join(lines)

# ==========================================================
def show_result_analysis(parent, state, theme, on_back=None):

    if state.get("df") is None:
        messagebox.showerror("No Data", "Load and preprocess data first.")
        return

    df = state["df"]
    state["stage"] = "analyzed"

    t = theme["colors"]

    reg_col = detect_register_column(df)
    name_col = detect_name_column(df)
    gender_col = detect_gender_column(df)
    attendance_col = detect_attendance_column(df)
    mark_cols = detect_subject_columns(df)

    if not reg_col or not mark_cols:
        messagebox.showerror("Invalid Data", "Required academic columns missing.")
        return

    for w in parent.winfo_children():
        w.destroy()

    root = tk.Frame(parent, bg=t["bg_panel"])
    root.pack(fill="both", expand=True, padx=16, pady=16)

    # ======================================================
    # HEADER
    # ======================================================
    header = tk.Frame(root, bg=t["bg_panel"])
    header.pack(fill="x", pady=(0, 12))

    h_lbl=tk.Label(
        header,
        text="Student Result Analysis",
        font=("Segoe UI", 22, "bold"),
        fg=t["text_heading"],
        bg=t["bg_panel"]
    )
    h_lbl.is_accent = True
    h_lbl.pack(side="left")

    search_var = tk.StringVar()

    ttk.Entry(header, textvariable=search_var,
              width=18, font=("Segoe UI", 12)).pack(side="right", padx=6)

    ttk.Button(header, text="Search",
               command=lambda: search_student()).pack(side="right")

    # ======================================================
    # GRID
    # ======================================================
    grid = tk.Frame(root, bg=t["bg_panel"])
    grid.pack(fill="both", expand=True)

    grid.columnconfigure(0, weight=1)   # Profile
    grid.columnconfigure(1, weight=2)   # Chart (left half)
    grid.columnconfigure(2, weight=2)   # Chart (right half)
    grid.columnconfigure(3, weight=1)   # Overall / SPI

    grid.rowconfigure((0, 1), weight=1)

    cards = []   # ADD near top of function
    
    def card(r, c, colspan=1):
        f = tk.Frame(grid, bg=t["bg_button"], padx=16, pady=16)
        f.grid(row=r, column=c, columnspan=colspan, sticky="nsew", padx=8, pady=8)
        cards.append(f) 
        return f

    def force_card_backgrounds():
        for f in cards:
            f.configure(bg=t["bg_button"])
            for child in f.winfo_children():
                try:
                    child.configure(bg=t["bg_button"])
                except:
                    pass
    
    # 🔥 run AFTER full UI + matplotlib is ready
    parent.after_idle(force_card_backgrounds)

    # =============================
    # DYNAMIC WRAPPED LABEL HELPER
    # =============================
    def make_wrapped_label(parent, text, font, pady=2):
        lbl = tk.Label(
            parent,
            text=text,
            bg=t["bg_button"],
            fg=t["text_primary"],
            justify="left",
            anchor="w",
            font=font
        )
        lbl.pack(anchor="w", pady=pady, fill="x")
    
        # 🔥 auto-wrap based on card width
        parent.bind(
            "<Configure>",
            lambda e: lbl.config(wraplength=max(e.width - 24, 100))
        )
        return lbl

    profile_card = card(0, 0)
    chart_card   = card(0, 1, colspan=2)
    overall_card = card(0, 3)
    summary_card = card(1, 0)
    remark_card  = card(1, 1)
    remarks_card = card(1, 2)
    suggest_card = card(1, 3)
    grid.rowconfigure(2, weight=1)

    # ======================================================
    # PROFILE
    # ======================================================
    p_lbl=tk.Label(profile_card, text="PROFILE",
             font=("Segoe UI", 14, "bold"),
             fg=t["accent"], bg=t["bg_button"])
    p_lbl.is_accent = True
    p_lbl.pack(anchor="w")

    img_lbl = tk.Label(profile_card, bg=t["bg_button"])
    img_lbl.pack(pady=8)

    name_lbl = tk.Label(profile_card,
                        font=("Segoe UI", 14, "bold"),
                        fg=t["text_heading"],
                        bg=t["bg_button"])
    name_lbl.pack(anchor="w")

    info_lbl = tk.Label(profile_card,
                        font=("Segoe UI", 12),
                        fg=t["text_muted"],
                        bg=t["bg_button"],
                        justify="left")
    info_lbl.pack(anchor="w")

    # ======================================================
    # SUBJECT MARKS CHART
    # ======================================================

    lbl=tk.Label(
        chart_card,
        text="SUBJECT-WISE MARKS",
        font=("Segoe UI", 14, "bold"),
        fg=t["accent"],
        bg=t["bg_button"]
    )
    lbl.is_accent = True
    lbl.pack(anchor="w", pady=(0, 6))
    fig = Figure(figsize=(8, 4), dpi=100)
    ax = fig.add_subplot(111)
    fig.subplots_adjust(left=0.08,right=0.98,top=0.90,bottom=0.25)
    fig.patch.set_facecolor(t["bg_button"])
    ax.set_facecolor(t["bg_panel"])
    canvas = FigureCanvasTkAgg(fig, chart_card)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.pack(fill="both", expand=True)
    canvas_widget.configure(bg=t["bg_button"])

    # ======================================================
    # SPI + ATTENDANCE
    # ======================================================
    spi_fig = Figure(figsize=(4, 2.0), facecolor=t["bg_button"])
    spi_ax = spi_fig.add_subplot(111)
    spi_ax.axis("off")
    spi_ax.set_facecolor(t["bg_button"])

    spi_canvas = FigureCanvasTkAgg(spi_fig, overall_card)
    spi_title = tk.Label(
        overall_card,
        text="ACADEMIC INDEX (SPI)",
        font=("Segoe UI", 14, "bold"),
        fg=t["accent"],
        bg=t["bg_button"]
    )
    spi_title.is_accent = True
    spi_title.pack(anchor="w", pady=(0, 6))
    spi_canvas.get_tk_widget().pack()

    spi_lbl = tk.Label(overall_card, font=("Segoe UI", 13, "bold"),
                       bg=t["bg_button"])
    spi_lbl.pack()

    attendance_lbl = tk.Label(overall_card, font=("Segoe UI", 11),
                              fg=t["text_muted"], bg=t["bg_button"])
    attendance_lbl.pack()

    # ======================================================
    # SUMMARY
    # ======================================================
    s_lbl=tk.Label(summary_card, text="SUMMARY",
             font=("Segoe UI", 14, "bold"),
             fg=t["accent"], bg=t["bg_button"])
    s_lbl.is_accent = True
    s_lbl.pack(anchor="w")

    perf_lbl = tk.Label(
        summary_card,
        bg=t["bg_button"],
        fg=t["text_primary"],      
        font=("Segoe UI", 12, "bold")
    )
    perf_lbl.is_accent = True
    perf_lbl.pack(anchor="w", pady=(6, 2))
    
    risk_lbl = tk.Label(
        summary_card,
        bg=t["bg_button"],
        fg=t["text_muted"],        
        font=("Segoe UI", 11)
    )
    risk_lbl.is_accent = True
    risk_lbl.pack(anchor="w")
    risk_fig = Figure(figsize=(3.8, 2.0), facecolor=t["bg_button"])
    risk_ax = risk_fig.add_subplot(111)
    risk_ax.axis("off")
    risk_ax.set_facecolor(t["bg_button"])

    risk_canvas = FigureCanvasTkAgg(risk_fig, summary_card)
    risk_canvas.get_tk_widget().pack(pady=6)

    # ======================================================
    # SUBJECT WISE REMARKS
    # ======================================================
    sr_lbl=tk.Label(remark_card, text="SUBJECT REMARKS",
             font=("Segoe UI", 14, "bold"),
             fg=t["accent"], bg=t["bg_button"])
    sr_lbl.is_accent = True
    sr_lbl.pack(anchor="w")

    # ======================================================
    # OVERALL REMARKS
    # ======================================================
    or_lbl=tk.Label(remarks_card, text="REMARKS",
         font=("Segoe UI", 14, "bold"),
         fg=t["accent"], bg=t["bg_button"])
    or_lbl.is_accent = True
    or_lbl.pack(anchor="w")
    
    remarks_box = make_wrapped_label(
        remarks_card,
        "",
        font=("Segoe UI", 12),
        pady=6
    )

    # ======================================================
    # SUGGESTIONS
    # ======================================================
    su_lbl=tk.Label(suggest_card, text="SUGGESTIONS",
             font=("Segoe UI", 14, "bold"),
             fg=t["accent"], bg=t["bg_button"])
    su_lbl.is_accent = True
    su_lbl.pack(anchor="w")

    suggest_box = make_wrapped_label(
        suggest_card,
        "",
        font=("Segoe UI", 12),
        pady=6
    )

    # ======================================================
    # DRAW SPI GAUGE
    # ======================================================
    def draw_spi(value):
        spi_ax.clear()
        spi_ax.axis("off")
    
        spi_ax.set_xlim(0, 1)
        spi_ax.set_ylim(0, 1)
    
        # -----------------------------------
        # Normalize SPI (expects 0–100 input)
        # -----------------------------------
        try:
            spi_val = float(value)
        except Exception:
            spi_val = 0.0
    
        spi_val = max(0.0, min(spi_val, 100.0))
        v = spi_val / 100.0                 # normalized 0–1
        total_angle = 180 * v
    
        # -----------------------------------
        # Dark theme base
        # -----------------------------------
        bg_arc_color = "#2E2E2E"
    
        center = (0.5, 0.12)
        radius = 0.45
        width = 0.075
    
        # -----------------------------------
        # Background arc
        # -----------------------------------
        spi_ax.add_patch(
            Wedge(
                center=center,
                r=radius,
                theta1=0,
                theta2=180,
                width=width,
                facecolor=bg_arc_color,
                edgecolor="none"
            )
        )
    
        # -----------------------------------
        # Gradient foreground arc
        # Red → Orange → Green
        # -----------------------------------
        segments = 60  # smoother = higher
        step = total_angle / segments if segments else 0
    
        for i in range(segments):
            start = 180 - (i + 1) * step
            end = 180 - i * step
    
            ratio = i / max(segments - 1, 1)
    
            # Gradient logic
            if ratio < 0.5:
                # Red → Orange
                r = 198 + int((251 - 198) * (ratio / 0.5))
                g = 40 + int((140 - 40) * (ratio / 0.5))
                b = 40
            else:
                # Orange → Green
                r = 251 - int((251 - 46) * ((ratio - 0.5) / 0.5))
                g = 140 + int((125 - 140) * ((ratio - 0.5) / 0.5))
                b = 40
    
            color = f"#{r:02x}{g:02x}{b:02x}"
    
            spi_ax.add_patch(
                Wedge(
                    center=center,
                    r=radius,
                    theta1=start,
                    theta2=end,
                    width=width,
                    facecolor=color,
                    edgecolor="none"
                )
            )
    
        # -----------------------------------
        # Text labels
        # -----------------------------------
        spi_ax.text(
            0.5, 0.35,
            f"{spi_val:.2f}",
            ha="center",
            va="center",
            fontsize=22,
            fontweight="bold",
            color=t["text_primary"]
        )
    
        spi_ax.text(
            0.5, 0.18,
            "SPI",
            ha="center",
            va="center",
            fontsize=11,
            color=t["text_muted"]
        )
    
        spi_canvas.draw_idle()

    # ======================================================
    # DRAW RISK GAUGE
    # ======================================================
    def draw_risk(level):
        risk_ax.clear()
        risk_ax.axis("off")
    
        risk_ax.set_xlim(0, 1)
        risk_ax.set_ylim(0, 1)
    
        color_map = {
            "No Risk": GREEN,
            "Low": GREEN,
            "Medium": ORANGE,
            "High": RED
        }
        angle_map = {
            "No Risk": 40,
            "Low": 60,
            "Medium": 110,
            "High": 160
        }
    
        bg_arc_color = "#2E2E2E"
        fg_color = color_map.get(level, GREEN)
        angle = angle_map.get(level, 60)
    
        # Background arc
        risk_ax.add_patch(
            Wedge(
                center=(0.5, 0.12),
                r=0.45,
                theta1=0,
                theta2=180,
                width=0.075,
                facecolor=bg_arc_color,
                edgecolor="none"
            )
        )
    
        # Foreground arc
        risk_ax.add_patch(
            Wedge(
                center=(0.5, 0.12),
                r=0.45,
                theta1=180 - angle,
                theta2=180,
                width=0.075,
                facecolor=fg_color,
                edgecolor="none"
            )
        )
    
        # Labels
        risk_ax.text(
            0.12, 0.04,
            "Low",
            fontsize=10,
            color=t["text_muted"]
        )
        risk_ax.text(
            0.88, 0.04,
            "High",
            fontsize=10,
            ha="right",
            color=t["text_muted"]
        )
    
        risk_ax.text(
            0.5, 0.35,
            level,
            ha="center",
            va="center",
            fontsize=17,
            fontweight="bold",
            color=t["text_primary"]
        )
    
        risk_ax.text(
            0.5, 0.18,
            "Risk Level",
            ha="center",
            va="center",
            fontsize=11,
            color=t["text_muted"]
        )
    
        risk_canvas.draw_idle()

    # ======================================================
    # RENDER STUDENT
    # ======================================================
    def render(row):
        gender = str(safe_value(row, gender_col, "")).lower()
        img_path = MALE_IMG if gender == "male" else FEMALE_IMG if gender == "female" else None

        img = safe_open_image(img_path)
        if img:
            img = img.resize((90, 110), Image.LANCZOS)
            tk_img = ImageTk.PhotoImage(img)
            img_lbl.config(image=tk_img)
            img_lbl.image = tk_img

        name_lbl.config(text=safe_value(row, name_col, "Student"))

        info_lbl.config(
            text=
                f"Register No: {row[reg_col]}\n"
                f"Gender: {safe_value(row, gender_col, 'N/A')}\n"
                f"{optional_field(row, 'Past Performance', 'Past_Performance')}\n"
                f"{optional_field(row, 'Extra Coaching', 'Extra_Coaching')}\n"
                f"{optional_field(row, 'Family Income', 'Family_Income', 'Family Income Level', 'Family_Income_Level')}\n"
                f"{optional_field(row, 'Parents Education', 'Parents_Education', 'Parental Education', 'Parental_Education')}"
        )

        # ----- Chart -----
        ax.clear()
        labels = [c.replace("_Mark", "").replace("_Marks", "") for c in mark_cols]
        values = [safe_value(row, c, 0) for c in mark_cols]
        colors = subject_color_palette(len(values))
        ax.bar(
            labels,
            values,
            color=colors,
            edgecolor="#1E1E1E",
            linewidth=0.6,
            width=0.7
        )
        ax.set_ylim(0, 100)
        ax.tick_params(axis="x", rotation=30)
        ax.tick_params(colors=t["text_primary"], labelsize=11)
        ax.yaxis.label.set_color(t["text_primary"])
        ax.spines["bottom"].set_color("#444444")
        ax.spines["left"].set_color("#444444")
        canvas.draw()
        canvas.draw_idle()

        # ----- SPI -----
        if "Predicted_SPI" in row and pd.notna(row["Predicted_SPI"]):
            spi = row["Predicted_SPI"]
            draw_spi(spi)
            spi_lbl.config(text=f"Predicted SPI: {spi:.2f}")
        else:
            spi = safe_value(row, "SPI", 0)
            draw_spi(spi)
            spi_lbl.config(text=f"SPI: {spi:.2f}")

        # ----- Attendance -----
        if attendance_col:
            attendance_lbl.config(
                text=f"Attendance: {safe_value(row, attendance_col, 0):.2f}%"
            )

        # ----- Summary -----
        avg = np.mean(values)
        perf_lbl.config(text=f"Performance Level: {performance_band(avg)}")
        
        # Risk Logic
        if "Predicted_Risk" in row and pd.notna(row["Predicted_Risk"]):
            risk = row["Predicted_Risk"]
            risk_lbl.config(text=f"Predicted Risk: {risk}")
            draw_risk(risk)
        else:
            # Fallback to rule-based risk
            risk = "High" if avg < 55 else "Medium" if avg < 70 else "Low"
            risk_lbl.config(text=f"Risk Level: {risk}")
            draw_risk(risk)

        # ----- Remarks -----
        for w in remark_card.winfo_children()[1:]:
            w.destroy()
            
        for c in mark_cols:
            make_wrapped_label(
                remark_card,
                "• " + generate_subject_remark(c, row[c]),
                font=("Segoe UI", 12)
            )

        # ----- Overall Remarks (DYNAMIC) -----
        attendance_val = (
            safe_value(row, attendance_col, None)
            if attendance_col else None
        )
        
        remarks_box.config(
            text=generate_overall_remark(
                marks=values,
                attendance=attendance_val,
                spi=spi
            )
        )

        # ----- Suggestions -----
        subjects_clean = [
            c.replace("_Mark", "").replace("_Marks", "")
            for c in mark_cols
        ]
        
        suggest_box.config(
            text=generate_suggestions(
                marks=values,
                subjects=subjects_clean,
                attendance=attendance_val
            )
        )

    # ======================================================
    # SEARCH
    # ======================================================
    def search_student():
        if not search_var.get().isdigit():
            messagebox.showerror("Invalid Input", "Enter Register Number")
            return

        reg = int(search_var.get())
        row = df[df[reg_col] == reg]

        if row.empty:
            messagebox.showerror("Not Found", "Student not found")
            return

        render(row.iloc[0])

    parent.after(50, lambda: render(df.iloc[0]))
    parent.update_idletasks()
    parent.update()
